"""覆盖音频播放器公开状态、追加插槽和每格独立滚动。"""

import wave
from dataclasses import replace

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QEnterEvent, QWheelEvent
from PySide6.QtTest import QSignalSpy
from PySide6.QtWidgets import QWidget

from hero_side_ui import AudioPlayer, AudioTrack, Button, Text
from hero_side_ui.components.media_player._audio_slots import SlotRow
from hero_side_ui.components.media_player._rolling_time import RollingTimeLabel

from .test_elastic_slider import _mouse


@pytest.fixture
def player(qtbot):
    """创建使用真实 Qt 后端的播放器。

    Args:
        qtbot: 界面测试的生命周期管理器。

    Yields:
        测试中的播放器。
    """
    pytest.importorskip("PySide6.QtMultimedia")
    widget = AudioPlayer(width=420, disable_animation=True)
    qtbot.addWidget(widget)
    yield widget
    widget.set_source(None)


def _write_audio(path, duration_ms):
    """生成可供 Qt 后端播放的静音样本。

    Args:
        path: WAV 文件的输出路径。
        duration_ms: 音频长度，单位为毫秒。
    """
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(duration_ms * 16))


@pytest.fixture
def tracks(tmp_path):
    """准备三首具有独立键和本地来源的音频。

    Returns:
        三首可用的本地曲目。
    """
    result = tuple(AudioTrack(key, tmp_path / f"{key}.wav", title=key) for key in "abc")
    for track in result:
        _write_audio(track.source, 1500)
    return result


def test_playlist_selection_and_manual_navigation(player, tracks):
    """列表驱动内置按钮，单源模式继承旧的外部按钮契约。"""
    changed = QSignalSpy(player.current_track_changed)
    navigation = QSignalSpy(player.navigation_changed)
    manual_next = QSignalSpy(player.next_requested)
    player.set_navigation_enabled(next=True)
    player.set_playlist(tracks, start_key="b")
    assert player.current_track() == tracks[1]
    assert player.current_track_index() == 1
    assert navigation.at(navigation.count() - 1) == [True, True]

    player._controls.next.click()
    assert changed.at(changed.count() - 1) == [tracks[2]]
    assert player.source().toLocalFile() == tracks[2].source.as_posix()
    assert not player.next_track()
    assert not player._controls.next.isEnabled()
    assert manual_next.count() == 0
    player.set_repeat_playlist(True)
    assert player.next_track() and player.current_track() == tracks[0]
    assert player.previous_track() and player.current_track() == tracks[2]
    assert not player.is_playing()

    player.set_source(tracks[0].source)
    assert player.playlist() == () and player.current_track() is None
    assert changed.at(changed.count() - 1) == [None]
    assert player.can_go_next() and not player.can_go_previous()
    player._controls.next.click()
    assert manual_next.count() == 1


def test_playlist_edits_preserve_current_position_and_validate_before_commit(player, tracks, qtbot):
    """同键同源时保留进度，校验失败不会部分提交。"""
    first, second, third = tracks
    player.set_playlist(iter((first, second)), start_key="b")
    qtbot.waitUntil(player.is_seekable)
    player.seek(600)
    qtbot.waitUntil(lambda: player.position() == 600)
    source = QSignalSpy(player.source_changed)
    changed = QSignalSpy(player.playlist_changed)
    player.add_track(third, index=0)
    player.move_track(second.key, 0)
    updated = replace(second, title="新标题")
    player.set_playlist((updated, third, first))
    player.select_track(second.key)
    assert player.playlist() == (updated, third, first)
    assert player.current_track() == updated
    assert player.position() == 600 and source.count() == 0 and changed.count() == 3

    with pytest.raises(ValueError, match="重复"):
        player.add_track(updated)
    with pytest.raises(ValueError, match="来源"):
        player.set_playlist((first, AudioTrack("invalid", "")))
    with pytest.raises(TypeError, match="标题"):
        player.set_playlist((replace(first, title=42),))
    with pytest.raises(KeyError):
        player.set_playlist((first,), start_key="b")
    with pytest.raises(IndexError):
        player.move_track(second.key, 3)
    assert changed.count() == 3 and player.current_track() == updated and player.position() == 600

    assert player.remove_track(second.key) == updated
    assert player.current_track() == third
    player.select_track(first.key)
    player.remove_track(first.key)
    assert player.current_track() == third
    player.remove_track(third.key)
    assert player.source().isEmpty() and player.current_track_index() is None


def test_playlist_duplicate_source_restarts_for_a_different_key(player, tracks, qtbot):
    """同一个文件在列表中可以出现多次，切换曲目时从头开始。"""
    track = tracks[0]
    duplicate = replace(track, key="copy")
    player.set_playlist((track, duplicate))
    qtbot.waitUntil(player.is_seekable)
    player.seek(600)
    qtbot.waitUntil(lambda: player.position() == 600)
    assert player.next_track()
    assert player.current_track() == duplicate
    qtbot.waitUntil(lambda: player.position() == 0)


@pytest.mark.parametrize("auto_advance, repeat", [(True, False), (False, False), (True, True)])
def test_playlist_natural_end_uses_playback_policy(player, qtbot, tmp_path, auto_advance, repeat):
    """用真实音频验证自动续播、结束信号及循环策略。"""
    from PySide6.QtMultimedia import QAudioBufferOutput

    first = AudioTrack("first", tmp_path / "first.wav")
    last = AudioTrack("last", tmp_path / "last.wav")
    _write_audio(first.source, 1500 if repeat else 240)
    _write_audio(last.source, 240)
    backend = player._controller._player
    backend.setAudioOutput(None)
    backend.setAudioBufferOutput(QAudioBufferOutput(backend))
    player.set_auto_advance(auto_advance)
    player.set_repeat_playlist(repeat)
    player.set_playlist((first, last), start_key="last" if repeat else None)
    ended_keys = []
    player.ended.connect(lambda: ended_keys.append(player.current_track().key))
    finished = QSignalSpy(player.playlist_finished)

    if repeat:
        with qtbot.waitSignal(player.current_track_changed, timeout=5000):
            player.play()
        assert player.current_track() == first
        qtbot.waitUntil(player.is_playing)
        assert ended_keys == ["last"] and finished.count() == 0
    elif auto_advance:
        with qtbot.waitSignal(player.playlist_finished, timeout=5000):
            player.play()
        assert ended_keys == ["first", "last"] and finished.count() == 1
        assert player.current_track() == last and not player.is_playing()
    else:
        with qtbot.waitSignal(player.ended, timeout=5000):
            player.play()
        assert player.current_track() == first and not player.is_playing()
        assert ended_keys == ["first"] and finished.count() == 0


def test_single_track_playlist_repeats_without_an_available_next_track(player, qtbot, tmp_path):
    """单曲列表可自然续播，且不会虚构上一首或下一首。"""
    from PySide6.QtMultimedia import QAudioBufferOutput

    track = AudioTrack("single", tmp_path / "single.wav")
    _write_audio(track.source, 240)
    backend = player._controller._player
    backend.setAudioOutput(None)
    backend.setAudioBufferOutput(QAudioBufferOutput(backend))
    player.set_playlist((track,))
    player.set_repeat_playlist(True)
    ended = QSignalSpy(player.ended)
    finished = QSignalSpy(player.playlist_finished)
    assert not player.can_go_previous() and not player.can_go_next()
    player.play()
    qtbot.waitUntil(lambda: ended.count() >= 2, timeout=5000)
    assert player.current_track() == track and finished.count() == 0


def test_each_slot_keeps_its_own_width_and_wheel_position(qapp, qtbot):
    """同一行的溢出视口按比例分配宽度，并分别接收滚轮。"""
    row = SlotRow((2, 1, 2), theme="light")
    qtbot.addWidget(row)
    for index in range(3):
        extra = QWidget()
        extra.setFixedSize(280, 20)
        row.set_extra(index, extra, None)
    row.resize(350, 28)
    row.show()
    qtbot.waitUntil(lambda: all(area.horizontalScrollBar().maximum() > 0 for area in row.areas))
    widths = [area.width() for area in row.areas]
    assert widths == [140, 70, 140]
    bars = [area.horizontalScrollBar() for area in row.areas]
    for bar in bars:
        bar.setValue(bar.minimum())

    def wheel(area, direction):
        """向指定分区发送 Qt 滚轮事件。

        Args:
            area: 目标分区。
            direction: 垂直滚轮的角度增量。

        Returns:
            事件是否被分区消费。
        """
        center = area.viewport().rect().center()
        event = QWheelEvent(
            QPointF(center),
            QPointF(area.viewport().mapToGlobal(center)),
            QPoint(),
            QPoint(0, direction),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        qapp.sendEvent(area.viewport(), event)
        return event.isAccepted()

    assert wheel(row.areas[1], -120)
    assert [bar.value() for bar in bars] == [0, 48, 0]
    assert wheel(row.areas[1], 120)
    assert not wheel(row.areas[1], 120)
    assert wheel(row.areas[2], -120)
    assert [bar.value() for bar in bars] == [0, 0, 48]
    assert [area.width() for area in row.areas] == widths


def test_six_slots_append_and_preserve_defaults(player, qtbot):
    """全部插槽可同时使用，隐藏内置控件时仍保留对应插槽。"""
    header = ("header_left", "header_center", "header_right")
    controls = ("controls_left", "controls_center", "controls_right")
    widgets = {name: Button(name, size="sm") for name in header + controls}
    cover = QWidget()
    cover.setFixedSize(36, 36)
    player.set_metadata(title="导览", description="路线说明", cover=cover)
    for name, widget in widgets.items():
        player.set_slot(name, widget)
    player.show()
    ui = player._controls
    qtbot.waitUntil(lambda: ui.header_row.isVisible() and ui.controls_row.isVisible())
    assert ui._title.isVisible() and ui._description.isVisible()
    assert cover.isVisible() and ui._mute.isVisible() and ui._play.isVisible()
    for names, row in ((header, ui.header_row), (controls, ui.controls_row)):
        for name, area in zip(names, row.areas, strict=True):
            assert area.isAncestorOf(widgets[name])
    assert widgets["header_left"].geometry().bottom() < ui._metadata.geometry().top()
    assert widgets["header_right"].geometry().right() < cover.geometry().left()
    assert widgets["controls_right"].geometry().right() < ui._options_row.geometry().left()
    player.set_control_visible("volume", False)
    assert ui._mute.isHidden() and widgets["controls_right"].isVisible()
    player.set_control_visible("cover", False)
    assert cover.isHidden() and widgets["header_right"].isVisible()
    player.set_slot("controls_right", None)
    assert widgets["controls_right"].parentWidget() is None
    with pytest.raises(ValueError, match="只能装配"):
        player.set_slot("controls_right", widgets["header_left"])


def test_middle_slots_share_row_with_timeline(qtbot):
    """中部两槽按需显示，超宽内容在各自分区内滚动。"""
    pytest.importorskip("PySide6.QtMultimedia")
    left_widget = Button("播放", size="sm")
    right_widget = QWidget()
    right_widget.setFixedSize(480, 24)
    player = AudioPlayer(width=420, middle_left=left_widget, middle_right=right_widget)
    qtbot.addWidget(player)
    player.show()
    ui = player._controls
    left, right = ui.middle_row.areas
    qtbot.waitUntil(lambda: right.horizontalScrollBar().maximum() > 0)
    assert left.isAncestorOf(left_widget) and right.isAncestorOf(right_widget)
    assert right.width() <= ui.middle_row.width() // 3
    timeline_x = ui._timeline_box.mapTo(ui.middle_row, QPoint()).x()
    assert left.geometry().right() < timeline_x
    assert timeline_x + ui._timeline_box.width() <= right.geometry().left()

    player.set_control_visible("progress", False)
    player.set_control_visible("time", False)
    assert ui._timeline_box.isHidden()
    assert left_widget.isVisible() and right_widget.isVisible()
    player.set_slot("middle_left", None)
    assert left_widget.parentWidget() is None and left.isHidden()
    assert right_widget.isVisible()
    player.set_slot("middle_right", None)
    assert ui.middle_row.isHidden()
    player.set_control_visible("time", True)
    qtbot.waitUntil(lambda: ui._timeline_box.width() == ui.middle_row.width())
    assert ui.middle_row.isVisible()


def test_time_label_rolls_digits_and_keeps_latest_update(qtbot):
    """同秒不重启动画，快速更新时接续最新读数。"""
    label = RollingTimeLabel(theme="light", disable_animation=False)
    qtbot.addWidget(label)
    label.show()
    label.set_time(58_000, animated=False)
    label.set_time(59_000)
    first = label._roll_tween
    assert first is not None
    label.set_time(59_500)
    assert label._roll_tween is first
    before = label.grab().toImage()
    first.setCurrentTime(80)
    assert label.grab().toImage() != before

    label.set_time(60_000)
    label.set_time(61_000)
    assert label.text() == "1:01" and label._target_text == "0:59"
    first.setCurrentTime(first.duration())
    second = label._roll_tween
    assert second is not None and second is not first
    assert label._delays[0] > label._delays[-1]
    second.setCurrentTime(second.duration())
    assert label._previous_text == label.text() == "1:01"

    label.set_time(59_000)
    assert label._direction == -1
    label.set_time(3_660_000, animated=False)
    assert label._roll_tween is None and label._previous_text == "1:01:00"

    label.set_time(600_000, animated=False, remaining=True)
    label.set_time(599_000, remaining=True)
    assert label._direction == -1 and label._columns()[0] == ("−", "−")


def test_drag_time_retargets_without_changing_the_roll_timing(qtbot):
    """慢拖保留原版进位节奏，密集更新延用当前动画进度。"""
    label = RollingTimeLabel(theme="light", disable_animation=False)
    qtbot.addWidget(label)
    label.show()
    label.set_time(9_000, animated=False)
    label.set_time(10_000, scrubbing=True)
    first = label._roll_tween
    assert first is not None
    assert label._elapsed == 0 and first.duration() == 173
    assert label._delays[-2:] == (18, 0)
    first.setCurrentTime(65)
    old, target = label._glyphs(3, "9", "0")

    label.set_time(11_000, scrubbing=True)
    assert label._roll_tween is first and label._elapsed == 65
    outgoing, incoming = label._glyphs(3, "9", "1")
    assert outgoing == old
    assert incoming.text == "1" and incoming.opacity == target.opacity
    assert incoming.offset == target.offset
    colon = label._glyphs(1, ":", ":")
    assert len(colon) == 1 and colon[0].offset == 0 and colon[0].opacity == 1

    label.set_time(36_000, scrubbing=True)
    label.set_time(7_000, scrubbing=True)
    label.set_time(32_000, scrubbing=True)
    assert label.text() == label._target_text == "0:32" and label._elapsed == 65
    last = label._roll_tween
    last.setCurrentTime(last.duration())
    assert label._roll_tween is None and label._previous_text == "0:32"
    label.set_time(33_000, scrubbing=True)
    assert label._roll_tween.duration() == 155 and label._elapsed == 0


def test_player_width_and_runtime_weights(player, qtbot):
    """固定宽度、上下限和两组权重可分别调节。"""
    player.set_metadata(title="录音")
    player.show()
    qtbot.waitUntil(lambda: player._controls.header_row.width() > 0)
    header = player._controls.header_row
    bottom = player._controls.controls_row
    assert player.width() == 420
    for area in header.areas:
        assert area.width() == pytest.approx(header.width() / 3, abs=1)
    assert bottom.areas[1].width() == pytest.approx(bottom.width() * 0.2, abs=1)
    player.set_header_stretch((1, 2, 1))
    player.set_controls_stretch((1, 1, 2))
    player.set_width_constraints(min_width=200, max_width=260)
    player.resize(250, player.height())
    qtbot.waitUntil(lambda: header.areas[1].width() == pytest.approx(header.width() / 2, abs=1))
    assert bottom.areas[2].width() == pytest.approx(bottom.width() / 2, abs=1)
    assert (player.width(), player.minimumWidth(), player.maximumWidth()) == (250, 200, 260)
    with pytest.raises(ValueError, match="三个正"):
        player.set_header_stretch((1, 0, 1))
    with pytest.raises(ValueError, match="min_width"):
        player.set_width_constraints(min_width=280, max_width=200)


def test_optional_metadata_does_not_move_transport_into_timeline(qtbot):
    """省略媒体信息后，播放与进度仍在各自的区域。"""
    pytest.importorskip("PySide6.QtMultimedia")
    player = AudioPlayer(show_previous=False, show_next=False, show_volume=False)
    qtbot.addWidget(player)
    player.show()
    ui = player._controls
    assert ui.header_row.isHidden()
    assert ui.controls_row.isAncestorOf(ui._play)
    assert ui._timeline_box.isAncestorOf(ui._timeline)
    player.set_slot("controls_center", Text("操作"))
    player.set_control_visible("play", False)
    assert ui.controls_row.isVisible() and ui._play.isHidden()
    player.set_slot("controls_center", None)
    assert ui.controls_row.isHidden()


def test_audio_player_decodes_and_commits_preview_on_release(player, qapp, qtbot, tmp_path):
    """通过公开入口解码真实音频并验证拖动、暂停和切源。"""
    from PySide6.QtMultimedia import QAudioBufferOutput

    path = tmp_path / "语音 #1.wav"
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(4 * 8000 * 2))
    backend = player._controller._player
    probe = QAudioBufferOutput(backend)
    backend.setAudioOutput(None)
    backend.setAudioBufferOutput(probe)
    source = QSignalSpy(player.source_changed)
    assert player.end_time_mode() == "duration"
    player.show()
    player.set_source(path, title="测试音频")
    qtbot.waitUntil(lambda: player.is_seekable() and player.duration() == 4000)
    assert source.count() == 1
    assert player.source().toLocalFile() == path.as_posix()
    ui = player._controls
    qtbot.waitUntil(lambda: ui._end_label.geometry().right() == ui._info.contentsRect().right() - 2)
    with qtbot.waitSignal(probe.audioBufferReceived, timeout=5000):
        ui._play.click()
    assert player.is_playing()
    player.pause()
    qtbot.waitUntil(lambda: not player.is_playing())
    player.seek(0)
    qtbot.waitUntil(lambda: player.position() == 0)
    slider = ui._timeline
    track = slider._track_bounds()
    target = QPointF(track.left() + track.width() * 0.75, track.center().y())
    _mouse(qapp, slider, QEvent.Type.MouseButtonPress, target)
    assert player.position() == 0
    assert ui._position_label.text() == "0:03"
    assert ui._end_label.text() == "0:04"
    _mouse(qapp, slider, QEvent.Type.MouseButtonRelease, target)
    qtbot.waitUntil(lambda: player.position() == 3000)
    player.set_source(None)
    assert source.count() == 2
    assert slider.isEnabled() is False
    assert ui._end_label.text() == "—"


def test_end_time_mode_counts_down_during_seek_and_preview(qapp, qtbot, tmp_path):
    """倒数显示会跟随已播位置和拖动预览，支持未知时长与模式切换。"""
    pytest.importorskip("PySide6.QtMultimedia")
    path = tmp_path / "countdown.wav"
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(34_000 * 2))
    player = AudioPlayer(width=420, end_time_mode="remaining", disable_animation=True)
    qtbot.addWidget(player)
    player.show()
    ui = player._controls
    label = ui._end_label
    assert player.end_time_mode() == "remaining" and label.text() == "—"
    assert label.accessibleName() == "剩余时间"
    player.set_source(path)
    qtbot.waitUntil(lambda: player.is_seekable() and player.duration() == 4250)
    assert label.text() == "−0:05"

    player.seek(1000)
    qtbot.waitUntil(lambda: label.text() == "−0:04")
    track = ui._timeline._track_bounds()
    point = QPointF(track.left() + track.width() * 3500 / player.duration(), track.center().y())
    _mouse(qapp, ui._timeline, QEvent.Type.MouseButtonPress, point)
    assert player.position() == 1000 and label.text() == "−0:01"
    player.set_end_time_mode("duration")
    assert label.text() == "0:04" and label.accessibleName() == "总时长"
    player.set_end_time_mode("remaining")
    assert label.text() == "−0:01"
    ui._timeline.cancel_interaction()
    assert label.text() == "−0:04"

    player.seek(player.duration())
    qtbot.waitUntil(lambda: label.text() == "−0:00")
    with pytest.raises(ValueError, match="end_time_mode"):
        player.set_end_time_mode("invalid")
    player.set_source(None)
    assert label.text() == "—" and player.end_time_mode() == "remaining"


def test_disabling_focused_next_button_does_not_open_volume(player, qapp, qtbot):
    """切到最后一首导致按钮禁用时，音量浮层保持关闭。"""
    player.set_navigation_enabled(next=True)
    player.next_requested.connect(lambda: player.set_navigation_enabled(next=False))
    player.show()
    player.activateWindow()
    ui = player._controls
    ui.next.setFocus(Qt.FocusReason.MouseFocusReason)
    qtbot.waitUntil(ui.next.hasFocus)

    point = QPointF(ui.next.rect().center())
    _mouse(qapp, ui.next, QEvent.Type.MouseButtonPress, point)
    _mouse(qapp, ui.next, QEvent.Type.MouseButtonRelease, point)
    assert not ui.next.isEnabled()
    assert not ui._volume_popup.is_open()


def test_transport_and_volume_popup(player, qapp, qtbot):
    """导航发请求，悬停音量浮层并静音后保留原音量。"""
    player.move(player.screen().availableGeometry().center() - player.rect().center())
    player.show()
    ui = player._controls
    assert not ui.previous.isEnabled() and not ui.next.isEnabled()
    assert not ui._timeline._thumb and not ui._volume._thumb
    player.set_navigation_enabled(previous=True, next=True)
    with qtbot.waitSignal(player.previous_requested, timeout=500):
        ui.previous.click()
    with qtbot.waitSignal(player.next_requested, timeout=500):
        ui.next.click()
    assert ui._rate.isHidden()
    mute = ui._mute
    center = mute.rect().center()
    qapp.sendEvent(mute, QEnterEvent(center, center, mute.mapToGlobal(center)))
    popup = ui._volume_popup
    assert popup.is_open()
    body = popup._body_global()
    assert body.right() < mute.mapToGlobal(mute.rect().topLeft()).x()
    slider_rect = ui._volume.rect().translated(ui._volume.mapToGlobal(QPoint()))
    assert body.adjusted(8, 8, -8, -8).contains(slider_rect)
    ui._volume.grab()
    assert all(ui._volume._icon_slots)
    assert len(ui._volume._icon_cache) == 2
    assert all(pixmap is not None for pixmap in ui._volume._icon_cache.values())
    player.set_volume(0.42)
    assert ui._volume.value() == 42
    mute.click()
    assert player.is_muted()
    mute.click()
    assert not player.is_muted()
    assert player.volume() == pytest.approx(0.42)
    qtbot.keyClick(mute, Qt.Key.Key_Escape)
    assert not ui._volume_popup.is_open()
    qtbot.keyClick(mute, Qt.Key.Key_Down)
    assert ui._volume_popup.is_open()
    qtbot.waitUntil(ui._volume.hasFocus)
    qtbot.keyClick(ui._volume, Qt.Key.Key_Left)
    assert player.volume() == pytest.approx(0.41)
    qtbot.keyClick(ui._volume, Qt.Key.Key_Escape)
    assert not ui._volume_popup.is_open()
    popup.open()
    track = ui._volume._track_bounds()
    past_end = QPointF(ui._volume.width() + 15, track.center().y())
    tip = popup._value_tip
    assert not tip.isVisible()
    _mouse(qapp, ui._volume, QEvent.Type.MouseButtonPress, track.center())
    assert tip.isVisible() and tip._text == "50%"
    start = tip.geometry().center()
    _mouse(qapp, ui._volume, QEvent.Type.MouseMove, past_end)
    popup._maybe_dismiss()
    assert popup.is_open() and player.volume() == 1
    assert tip.isVisible() and tip._text == "100%"
    assert tip.geometry().center().x() > start.x()
    assert tip.geometry().center().y() < ui._volume.mapToGlobal(track.center()).y()
    _mouse(qapp, ui._volume, QEvent.Type.MouseButtonRelease, past_end)
    assert not popup._adjusting_volume
    assert not tip.isVisible()
    popup.close()
    player.set_control_visible("rate", True)
    assert not ui._rate.isHidden() and ui._volume_popup.isAncestorOf(ui._rate)
    player.set_control_visible("volume", False)
    assert ui._options_row.isAncestorOf(ui._rate) and ui._rate.isVisible()
