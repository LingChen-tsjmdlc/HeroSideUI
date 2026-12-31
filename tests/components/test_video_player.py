"""验证 VideoPlayer 的公开 API、默认布局和真实解码。"""

from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QCoreApplication, QEvent, QPointF, QRect, QSize, Qt
from PySide6.QtGui import QColor, QEnterEvent, QHelpEvent, QImage, QKeySequence, QPainter
from PySide6.QtTest import QSignalSpy
from PySide6.QtWidgets import QApplication, QLabel, QToolTip, QVBoxLayout, QWidget

from hero_side_ui import Button, Popover, Switch, ThemeProvider, Tooltip, VideoPlayer, Window
from hero_side_ui.components.media_player._video_controls import PIP_CONTROLS, VIDEO_SLOTS
from hero_side_ui.themes.theme_values import get_background

_SAMPLE = Path(__file__).resolve().parents[2] / "examples/video_player/assets/mountain-sunrise.mkv"


@pytest.fixture
def player(qtbot):
    """创建隔离的播放器，并释放媒体占用。

    Yields:
        测试中的视频播放器。
    """
    pytest.importorskip("PySide6.QtMultimedia")
    widget = VideoPlayer(disable_animation=True)
    qtbot.addWidget(widget)
    yield widget
    widget.set_source(None)


def test_default_controls_and_complete_order(player):
    """默认只显示三个右侧操作，全部启用时顺序固定。"""
    controls = player._controls
    right = (
        ("volume", controls._mute),
        ("rate", controls._rate),
        ("subtitles", controls.subtitles),
        ("settings", controls.settings_button),
        ("picture_in_picture", controls.picture_in_picture),
        ("software_fullscreen", controls.software_fullscreen),
        ("fullscreen", controls.fullscreen),
    )
    layout = controls._right.layout()
    assert [layout.itemAt(i).widget() for i in range(layout.count())] == [
        controls._mute,
        controls._rate,
        controls.fullscreen,
    ]
    assert [key for key, widget in right if not widget.isHidden()] == [
        "volume",
        "rate",
        "fullscreen",
    ]
    assert list(controls._extras) == []
    assert controls.row.areas[0].content().layout().itemAt(0).widget() is controls._play
    assert controls.row.areas[0].content().layout().itemAt(1).widget() is controls._time
    assert controls.row.areas[1].content().layout().count() == 0
    for name, widget in right:
        player.set_control_visible(name, True)
        assert not widget.isHidden()
    assert [layout.itemAt(i).widget() for i in range(layout.count())] == [
        widget for _, widget in right
    ]
    for button in (
        controls._play,
        controls._time,
        controls._mute,
        controls._rate_button,
        controls.subtitles,
        controls.settings_button,
        controls.picture_in_picture,
        controls.software_fullscreen,
        controls.fullscreen,
    ):
        assert (button._variant, button._color) == ("flat", "default")
    assert controls.picture_in_picture._glyph.iconName() == "lucide:picture-in-picture-2"
    assert controls.software_fullscreen._glyph.iconName() == "lucide:app-window"
    assert controls.fullscreen._glyph.iconName() == "lucide:maximize"


def test_slots_do_not_replace_builtin_controls(player, qtbot):
    """左、中、右各能追加独立控件，重复挂载会被拒绝。"""
    widgets = [Button("自定义操作") for _ in VIDEO_SLOTS]
    for name, widget, area in zip(VIDEO_SLOTS, widgets, player._controls.row.areas, strict=True):
        player.set_slot(name, widget)
        assert area.content().isAncestorOf(widget)

    with pytest.raises(ValueError, match="重复"):
        player.set_slot("controls_right", widgets[0])
    with pytest.raises(ValueError, match="插槽"):
        player.set_slot("header_left", None)
    with pytest.raises(ValueError, match="控件"):
        player.set_control_visible("unknown", True)

    player.set_controls_stretch((1, 1, 2))
    for name, widget in zip(VIDEO_SLOTS, widgets, strict=True):
        player.set_slot(name, None)
        assert widget.parentWidget() is None and widget.isHidden()
        qtbot.addWidget(widget)
    assert not player._controls._play.isHidden()
    assert not player._controls.fullscreen.isHidden()


def test_video_poster_and_placement(player, qtbot):
    """兼容无源封面，固定模式为进度条留出独立高度。"""
    poster = QImage(80, 40, QImage.Format.Format_RGB32)
    poster.fill(QColor("#c01237"))
    player.set_poster(poster)
    player.resize(620, 398)
    player.show()
    assert player._surface.height() == player.height()
    qtbot.waitUntil(lambda: not player._surface._poster.isNull())
    qtbot.waitUntil(lambda: player._surface.picture_rect().bottom() < player.height() - 1)
    assert player._controls.geometry().bottom() == player._surface.picture_rect().bottom()
    tall_poster = QImage(180, 300, QImage.Format.Format_RGB32)
    tall_poster.fill(QColor("#c01237"))
    player.set_poster(tall_poster)
    qtbot.waitUntil(lambda: player._surface.picture_rect().left() > 0)
    assert player._surface.picture_rect().contains(player._controls.geometry())
    player.set_controls_placement("docked")
    qtbot.waitUntil(lambda: player._surface.geometry().bottom() < player._controls.y())
    player.set_fit("cover")
    assert player.fit() == "cover"
    player.set_end_time_mode("remaining")
    assert player.end_time_mode() == "remaining"
    assert player._controls._end_label.accessibleName() == "剩余时间"
    with pytest.raises(ValueError, match="fit"):
        player.set_fit("fill")
    with pytest.raises(ValueError, match="controls_placement"):
        player.set_controls_placement("top")
    with pytest.raises(ValueError, match="delay"):
        player.set_auto_hide(True, delay=-1)


@pytest.mark.parametrize("decoded", [False, True])
def test_radius_applies_to_picture_corners_inside_letterbox(qtbot, decoded):
    """等比留边时，封面和视频帧都以实际画面四角为圆角位置。"""
    pytest.importorskip("PySide6.QtMultimedia")
    from PySide6.QtMultimedia import QVideoFrame

    player = VideoPlayer(theme="dark", radius="lg", disable_animation=True)
    qtbot.addWidget(player)
    player.resize(620, 360)
    player.show()
    surface = player._surface
    source = QImage(210, 360, QImage.Format.Format_RGB32)
    source.fill(QColor("#dc5e70"))
    if decoded:
        player._sink.setVideoFrame(QVideoFrame(source))
    else:
        player.set_poster(source)
    qtbot.waitUntil(lambda: surface.picture_rect().left() > 0)

    def pixels() -> tuple[QColor, QColor]:
        """读取实际画面的圆角附近和内部像素。

        Returns:
            贴近左上角的像素以及画面内的参照像素。
        """
        image = surface.grab().toImage()
        bounds = surface.picture_rect()
        dpr = image.devicePixelRatio()
        return (
            image.pixelColor(int((bounds.left() + 1.5) * dpr), int((bounds.top() + 1.5) * dpr)),
            image.pixelColor(int((bounds.left() + 24.5) * dpr), int((bounds.top() + 24.5) * dpr)),
        )

    corner, interior = pixels()
    assert corner == QColor(get_background("dark"))
    assert interior != corner
    player.set_radius("none")
    assert player.radius() == "none"
    assert pixels() == (interior, interior)

    player.set_controls_placement("docked")
    player.set_radius("md")
    assert player.radius() == "md"
    assert pixels() == (corner, interior)
    with pytest.raises(ValueError, match="radius"):
        player.set_radius("full")


def test_real_video_decodes_subtitles_and_releases_source(player, qtbot):
    """用随 Demo 提供的真实容器验证视频帧、字幕、定位和释放。"""
    player.resize(640, 360)
    player.show()
    player._controller._player.setAudioOutput(None)
    tracks = QSignalSpy(player.subtitle_tracks_changed)
    player.set_source(_SAMPLE)
    qtbot.waitUntil(
        lambda: player.duration() > 10_000 and bool(player.subtitle_tracks()), timeout=8000
    )
    assert tracks.count() > 0 and len(player.subtitle_tracks()) == 1
    assert player.subtitle_track() == -1
    player.set_control_visible("subtitles", True)
    player._controls.subtitles.click()
    assert player.subtitle_track() == 0
    player.play()
    qtbot.waitUntil(
        lambda: player._sink.videoFrame().isValid() and bool(player._sink.subtitleText()),
        timeout=8000,
    )
    assert not player._surface._caption.isHidden()
    player.pause()
    qtbot.waitUntil(lambda: not player.is_playing() and player.is_seekable())
    player.seek(7000)
    qtbot.waitUntil(lambda: abs(player.position() - 7000) <= 70)
    player.set_subtitle_track(-1)
    assert player._surface._caption.isHidden()
    player.set_source(None)
    qtbot.waitUntil(lambda: not player._sink.videoFrame().isValid())
    assert player.source().isEmpty()


def test_fullscreen_modes_reuse_widget_and_restore_to_parent(qtbot):
    """两个全屏模式复用同一呈现面，并按原布局归还。"""
    pytest.importorskip("PySide6.QtMultimedia")
    host = QWidget()
    qtbot.addWidget(host)
    host.resize(670, 430)
    layout = QVBoxLayout(host)
    player = VideoPlayer(
        controls_placement="docked", show_software_fullscreen=True, disable_animation=True
    )
    layout.addWidget(player)
    host.show()
    modes = QSignalSpy(player.fullscreen_changed)
    view = player._presentation

    player._controls.software_fullscreen.click()
    assert player.fullscreen_mode() == "software"
    assert not host.isFullScreen() and not view.parentWidget().isWindow()
    assert view.parentWidget().geometry() == host.rect()
    host.resize(720, 470)
    qtbot.waitUntil(lambda: view.parentWidget().geometry() == host.rect())
    assert player._controls._overlay

    player.set_fullscreen(True)
    assert player.fullscreen_mode() == "system"
    qtbot.waitUntil(lambda: view.window().isFullScreen())
    assert view.mask().isEmpty()
    view.window().close()
    assert player.fullscreen_mode() == "normal"
    assert view.parentWidget() is player and player.layout().indexOf(view) >= 0
    assert not player._controls._overlay
    assert [modes.at(i)[0] for i in range(modes.count())] == ["software", "system", "normal"]
    player.set_source(None)


def test_picture_in_picture_uses_same_receiver(player, qtbot):
    """关闭置顶小窗时持续使用原播放会话。"""
    player.show()
    change = QSignalSpy(player.picture_in_picture_changed)
    player.set_picture_in_picture(True)
    window = player._pip
    assert isinstance(window, Window)
    topmost = Qt.WindowType.WindowStaysOnTopHint
    assert window.isWindow() and window.windowFlags() & topmost
    assert window.resolved_title_bar_height() == 24
    pin = window._pin
    return_button = window._return_button
    title_bar = window._title_bar
    pin_rect = pin.rect().translated(pin.mapTo(title_bar, pin.rect().topLeft()))
    return_rect = return_button.rect().translated(
        return_button.mapTo(title_bar, return_button.rect().topLeft())
    )
    assert title_bar.rect().contains(pin_rect)
    assert pin_rect.center().x() > title_bar.rect().center().x()
    assert title_bar.rect().contains(return_rect)
    assert return_rect.left() > pin_rect.right()
    assert return_button.size() == pin.size()
    assert return_button._glyph.iconName() == "tabler:picture-in-picture-off"
    assert return_button.accessibleName() == "退出画中画并返回播放器"
    for button in (pin, return_button):
        assert button.toolTip() == ""
        assert button.findChild(Tooltip) is None
    assert window.content_widget().isAncestorOf(player._pip_surface)
    surface = player._pip_surface
    assert surface._sink is player._sink
    assert player._surface._sink is player._sink
    assert player.is_picture_in_picture()
    controls = player._pip_controls
    assert controls._controller is player._controller
    assert tuple(controls._widgets) == PIP_CONTROLS
    view = player._pip_presentation
    pointer = QPointF(30, 30)
    QCoreApplication.sendEvent(view, QEvent(QEvent.Type.Leave))
    qtbot.waitUntil(controls.isHidden)
    QCoreApplication.sendEvent(view, QEnterEvent(pointer, pointer, pointer))
    assert all(widget.isVisible() for widget in controls._widgets.values())
    assert controls._overlay and surface.geometry().contains(controls.geometry())
    assert surface.geometry().bottom() == controls.geometry().bottom()
    assert controls._timeline.geometry().bottom() < controls.row.y()
    assert controls._play.width() == controls._mute.width() == 24
    assert controls._timeline.height() < player._controls._timeline.sizeHint().height()
    assert controls.layout().contentsMargins().left() < (
        player._controls.layout().contentsMargins().left()
    )
    assert controls._play.mapTo(controls, controls._play.rect().center()).x() < (
        controls._time.mapTo(controls, controls._time.rect().center()).x()
    )
    assert controls._mute.mapTo(controls, controls._mute.rect().center()).x() > controls.width() / 2
    player.set_controls_placement("docked")
    player.set_overlay_blur_radius(12)
    assert controls._overlay and not player._controls._overlay
    assert surface._glass._radius == 12

    geometry = window.geometry()
    assert pin.isChecked() and pin.accessibleName() == "取消置顶"
    for pinned, label in ((False, "置顶"), (True, "取消置顶")):
        qtbot.mouseClick(pin, Qt.MouseButton.LeftButton)
        assert pin.isChecked() == pinned
        assert pin.accessibleName() == label
        assert pin.toolTip() == ""
        assert bool(window.windowFlags() & topmost) == pinned
        assert window.isVisible() and window.geometry() == geometry
        assert player._pip is window and player._pip_surface is surface
        assert change.count() == 1

    window.close()
    assert not player.is_picture_in_picture()
    assert [change.at(i)[0] for i in range(change.count())] == [True, False]


def test_picture_in_picture_controls_work_with_host_minimized(qtbot):
    """最小化和隐藏主窗口后，小窗仍能控制同一个播放会话。"""
    pytest.importorskip("PySide6.QtMultimedia")
    host = Window()
    qtbot.addWidget(host)
    player = VideoPlayer(disable_animation=True)
    host.set_content(player)
    host.show()
    player._controller._player.setAudioOutput(None)
    player.set_source(_SAMPLE)
    qtbot.waitUntil(lambda: player.duration() > 10_000 and player.is_seekable(), timeout=8000)
    player.set_picture_in_picture(True)
    window, controls = player._pip, player._pip_controls
    try:
        host.showMinimized()
        qtbot.waitUntil(host.isMinimized)
        assert window.parentWidget() is None and window.isVisible() and not window.isMinimized()
        pointer = QPointF(30, 30)
        QCoreApplication.sendEvent(player._pip_presentation, QEnterEvent(pointer, pointer, pointer))
        assert controls._play.isVisible()

        qtbot.mouseClick(controls._play, Qt.MouseButton.LeftButton)
        qtbot.waitUntil(
            lambda: (
                player.position() > 0 and window.isVisible() and player._sink.videoFrame().isValid()
            ),
            timeout=8000,
        )
        qtbot.mouseClick(controls._play, Qt.MouseButton.LeftButton)
        qtbot.waitUntil(lambda: not player.is_playing())

        track = controls._timeline
        qtbot.mouseClick(
            track, Qt.MouseButton.LeftButton, pos=track._track_bounds().center().toPoint()
        )
        qtbot.waitUntil(lambda: abs(player.position() - player.duration() // 2) <= 80)
        assert player._controls._position_label.text() == controls._position_label.text()

        controls._volume_popup.open()
        qtbot.waitUntil(controls._volume_popup.is_open)
        volume = controls._volume
        qtbot.mouseClick(
            volume, Qt.MouseButton.LeftButton, pos=volume._track_bounds().center().toPoint()
        )
        assert player.volume() == pytest.approx(0.5, abs=0.02)
        assert player._controls._volume.value() == volume.value()
        controls._mute.click()
        assert player.is_muted()

        host.hide()
        assert window.isVisible()
        player.play()
        qtbot.waitUntil(player.is_playing)
        qtbot.mouseClick(window._return_button, Qt.MouseButton.LeftButton)
        assert host.isVisible() and not host.isMinimized()
        assert not player.is_picture_in_picture() and not window.isVisible()
        assert player.is_playing() and player.position() >= player.duration() // 2 - 80
    finally:
        player.set_source(None)


@pytest.mark.parametrize("maximized", [False, True])
def test_return_from_picture_in_picture_restores_window_state(qtbot, monkeypatch, maximized):
    """返回按钮清除最小化状态，并只激活原播放器窗口。"""
    pytest.importorskip("PySide6.QtMultimedia")
    host = Window()
    qtbot.addWidget(host)
    player = VideoPlayer(disable_animation=True)
    host.set_content(player)
    host.show()
    if maximized:
        host.showMaximized()
        qtbot.waitUntil(host.isMaximized)
    activated = []
    monkeypatch.setattr(host, "activateWindow", lambda: activated.append(host))
    player.set_picture_in_picture(True)
    window = player._pip
    host.showMinimized()
    qtbot.waitUntil(host.isMinimized)

    qtbot.mouseClick(window._return_button, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: host.isVisible() and not host.isMinimized())
    assert host.isMaximized() == maximized
    assert activated == [host]
    assert not player.is_picture_in_picture()


def test_picture_in_picture_slots_and_visibility_are_independent(qtbot):
    """四个开关与三个追加插槽独立配置，关闭再打开后仍会应用。"""
    pytest.importorskip("PySide6.QtMultimedia")
    left, center, right = (Button(name) for name in ("片头", "章节", "循环"))
    player = VideoPlayer(
        pip_show_play=False,
        pip_show_time=False,
        pip_show_progress=False,
        pip_show_volume=False,
        pip_controls_left=left,
        pip_controls_center=center,
        pip_controls_right=right,
        auto_hide=False,
        disable_animation=True,
    )
    qtbot.addWidget(player)
    player.show()
    for widget in (left, center, right):
        qtbot.addWidget(widget)
    player.set_picture_in_picture(True)
    try:
        controls = player._pip_controls
        for name in PIP_CONTROLS:
            assert controls._widgets[name].isHidden()
            assert not player._controls._widgets[name].isHidden()
            player.set_pip_control_visible(name, True)
            assert controls._widgets[name].isVisible()
        for area, widget in zip(controls.row.areas, (left, center, right), strict=True):
            assert area.content().isAncestorOf(widget)
        player.set_end_time_mode("remaining")
        assert controls._end_label.accessibleName() == "剩余时间"
        with pytest.raises(ValueError, match="未知画中画控件"):
            player.set_pip_control_visible("rate", False)
        with pytest.raises(ValueError, match="未知画中画插槽"):
            player.set_pip_slot("header_left", None)
        with pytest.raises(ValueError, match="重复挂载"):
            player.set_slot("controls_left", center)
        with pytest.raises(ValueError, match="重复挂载"):
            player.set_pip_slot("controls_left", right)

        player.set_pip_control_visible("volume", False)
        player.set_picture_in_picture(False)
        assert all(widget.parentWidget() is None for widget in (left, center, right))
        player.set_pip_slot("controls_right", None)
        player.set_picture_in_picture(True)
        controls = player._pip_controls
        assert controls._mute.isHidden()
        assert not controls._timeline.isHidden()
        assert controls.row.areas[0].content().isAncestorOf(left)
        assert controls.row.areas[1].content().isAncestorOf(center)
        assert right.parentWidget() is None
    finally:
        player.set_picture_in_picture(False)


def test_overlay_stays_visible_only_while_hovered(player, qtbot):
    """暂停和播放遵循相同的悬停规则，固定布局保持可见。"""
    player.resize(640, 360)
    player.show()
    visible = QSignalSpy(player.controls_visible_changed)
    view = player._presentation
    QCoreApplication.sendEvent(view, QEvent(QEvent.Type.Leave))
    qtbot.waitUntil(lambda: not player.controls_visible())
    QCoreApplication.sendEvent(view, QEnterEvent(QPointF(30, 30), QPointF(30, 30), QPointF(30, 30)))
    assert player.controls_visible()
    assert not view._timer.isActive()
    QCoreApplication.sendEvent(view, QEvent(QEvent.Type.Leave))
    qtbot.waitUntil(lambda: not player.controls_visible())
    player.set_controls_placement("docked")
    assert player.controls_visible()
    assert not view._timer.isActive()
    player.set_controls_placement("overlay")
    qtbot.waitUntil(lambda: not player.controls_visible())
    assert visible.count() >= 4


def test_settings_is_a_replaceable_popover(player, qtbot):
    """设置可装入任意控件，恢复默认内容时读取播放器的状态。"""
    settings = player._controls.settings
    assert isinstance(settings, Popover)
    player.set_fit("cover")
    player.set_loop(True)
    original = player.settings_content()
    assert original.fit_select.selected_key() == "cover"
    assert original.loop_switch.isChecked()
    custom = QWidget()
    content_layout = QVBoxLayout(custom)
    content_layout.addWidget(Switch("自定义选项"))
    player.set_settings_content(custom)
    assert player.settings_content() is custom
    player.set_control_visible("settings", True)
    # 避开离屏平台的默认指针，防止弹层收起后额外的 Enter 抵消模拟的 Leave。
    player.setGeometry(40, 40, 760, 420)
    player.show()
    view = player._presentation
    QCoreApplication.sendEvent(view, QEnterEvent(QPointF(30, 30), QPointF(30, 30), QPointF(30, 30)))
    player._controls.settings_button.click()
    qtbot.waitUntil(settings.is_open)
    assert content_layout.itemAt(0).widget().isVisible()
    QCoreApplication.sendEvent(view, QEvent(QEvent.Type.Leave))
    assert player.controls_visible() and not view._timer.isActive()
    player.set_settings_content(None)
    assert not settings.is_open()
    qtbot.waitUntil(lambda: not player.controls_visible())
    assert player.settings_content().fit_select.selected_key() == "cover"
    assert player.settings_content().loop_switch.isChecked()


def test_rate_menu_is_above_trigger(player, qtbot):
    """倍速菜单固定从触发器上方展开。"""
    player.set_controls_placement("docked")
    player.resize(740, 440)
    player.show()
    rate = player._controls._rate
    rate.open()
    qtbot.waitUntil(rate.is_open)
    popup = rate._popover
    trigger = rate.trigger_widget()
    anchor_y = trigger.mapToGlobal(trigger.rect().topLeft()).y()
    assert not popup._allow_flip
    assert popup._body_global().bottom() < anchor_y


def test_player_action_tooltip_uses_component_and_updates_text(player, qtbot):
    """播放器按钮用组件提示显示动态动作说明。"""
    player.resize(640, 360)
    player.set_auto_hide(False)
    player.show()
    controls = player._controls
    button = controls._rate_button
    tip = controls._rate_tip
    assert isinstance(tip, Tooltip)
    player.set_rate(1.75)
    QCoreApplication.sendEvent(button, QEnterEvent(QPointF(), QPointF(), QPointF()))
    qtbot.waitUntil(tip.is_open)
    assert tip._content.findChild(QLabel).text() == "播放速度 1.75×"
    player.set_rate(2)
    assert tip._content.findChild(QLabel).text() == "播放速度 2×"
    center = button.rect().center()
    QCoreApplication.sendEvent(
        button, QHelpEvent(QEvent.Type.ToolTip, center, button.mapToGlobal(center))
    )
    assert not QToolTip.isVisible()
    QCoreApplication.sendEvent(button, QEvent(QEvent.Type.Leave))
    qtbot.waitUntil(lambda: not tip.is_open())


def test_play_pause_has_accessible_action_without_tooltip(player):
    """播放和暂停都保留无障碍名称，移除两种悬浮提示。"""
    play = player._controls._play
    for playing, name in ((False, "播放"), (True, "暂停")):
        play.set_playing(playing, animated=False)
        assert play.accessibleName() == name
        assert not play.toolTip()
        assert play.findChild(Tooltip) is None


def test_clock_edits_time_in_place_and_seeks_on_valid_input(player, qtbot, monkeypatch):
    """用键盘和粘贴编辑固定数位，覆盖越界、跳转和取消。"""
    player.resize(640, 360)
    player.set_auto_hide(False)
    player.show()
    player.set_source(_SAMPLE)
    controls = player._controls
    clock = controls._time
    qtbot.waitUntil(clock.isEnabled, timeout=6000)
    player.activateWindow()
    end = controls._end_label.geometry()
    qtbot.mouseClick(clock, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(clock.is_editing)
    edit = clock._field
    assert clock.isAncestorOf(edit) and edit.window() is player.window()
    assert edit.selectedText() == "00:00"
    assert controls._end_label.geometry() == end
    qtbot.keyClicks(edit, "abc")
    assert edit.selectedText() == "00:00"
    qtbot.keyClick(edit, Qt.Key.Key_Backspace)
    assert edit.displayText() == "__:__"
    qtbot.keyClicks(edit, "0099")
    assert edit.displayText() == "00:__"
    qtbot.keyClick(edit, Qt.Key.Key_Return)
    assert clock.is_editing() and "完整" in edit.accessibleDescription()

    edit.selectAll()
    qtbot.keyClicks(edit, "0100")
    assert edit.displayText() == "01:00"
    qtbot.keyClick(edit, Qt.Key.Key_Return)
    assert clock.is_editing() and "超过" in edit.accessibleDescription()
    assert player.position() == 0

    clipboard_text = "abc00:03"
    clipboard = SimpleNamespace(text=lambda: clipboard_text)
    monkeypatch.setattr(QApplication, "clipboard", lambda: clipboard)
    edit.selectAll()
    qtbot.keySequence(edit, QKeySequence(QKeySequence.StandardKey.Paste))
    assert edit.displayText() == "01:00"
    clipboard_text = "00:09"
    qtbot.keySequence(edit, QKeySequence(QKeySequence.StandardKey.Paste))
    assert edit.displayText() == "00:09"

    qtbot.keyClick(edit, Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: player.position() == 9000)
    assert not clock.is_editing()

    qtbot.keyClick(clock, Qt.Key.Key_Space)
    qtbot.waitUntil(clock.is_editing)
    qtbot.keyClicks(edit, "0002")
    qtbot.keyClick(edit, Qt.Key.Key_Escape)
    qtbot.waitUntil(lambda: not clock.is_editing())
    assert player.position() == 9000


def test_long_video_reserves_hours_even_before_first_hour(player, monkeypatch):
    """长视频在读数和输入阶段使用相同的小时位宽。"""
    monkeypatch.setattr(player._controller, "duration", lambda: 12 * 3_600_000)
    monkeypatch.setattr(player._controller, "position", lambda: 125_000)
    controls = player._controls
    controls._display_position(125_000, animated=False)
    assert controls._position_label.text() == "00:02:05"
    assert controls._end_label.text() == "12:00:00"
    controls._time.setEnabled(True)
    controls._time.click()
    edit = controls._time._field
    assert edit.displayText() == "00:02:05"
    assert edit.is_complete("01:59:59")
    assert not edit.is_complete("01:60:00")
    assert not edit.is_complete("01:00:60")
    assert not edit.is_complete("1:59:59")


def test_right_controls_fit_without_clipping_when_resized(player, qtbot):
    """常用倍速保持方形，窄画面中的每个内置按钮都能完整显示。"""
    player.set_auto_hide(False)
    for name in ("subtitles", "settings", "picture_in_picture", "software_fullscreen"):
        player.set_control_visible(name, True)
    player.set_rate(1.75)
    player.resize(460, 360)
    player.show()
    controls = player._controls
    right = controls._right
    buttons = controls._right_buttons

    def all_inside():
        """检查所有右侧入口是否完整可见。

        Returns:
            所有按钮完整位于视口内时为 True。
        """
        return all(
            controls.rect().contains(
                QRect(button.mapTo(controls, button.rect().topLeft()), button.size())
            )
            and right.rect().contains(QRect(button.pos(), button.size()))
            for button in buttons
        )

    qtbot.waitUntil(all_inside)
    assert controls._rate_button.size() == controls._mute.size() == QSize(32, 32)
    assert controls._rate_button.text() == "1.75×"
    assert len({button.y() for button in buttons}) == 1

    for width in (370, 320, 230):
        player.resize(width, 360)
        qtbot.waitUntil(all_inside)
    assert len({button.y() for button in buttons}) > 1
    assert buttons[-1].x() == max(button.x() for button in buttons)
    player.set_rate(12.123456)
    assert controls._rate_button.toolTip() == "播放速度 12.1235×"
    assert controls._rate_button.size() == QSize(32, 32)


def test_right_controls_stay_in_place_while_custom_slot_scrolls(player, qtbot):
    """右侧自定义内容滚动时，倍速菜单和其他内置按钮保持原位。"""
    player.set_auto_hide(False)
    for name in ("subtitles", "settings", "picture_in_picture", "software_fullscreen"):
        player.set_control_visible(name, True)
    custom = QWidget()
    custom.setFixedWidth(680)
    player.set_slot("controls_right", custom)
    player.resize(760, 420)
    player.show()

    controls = player._controls
    slot = controls.row.areas[2]
    scroll = slot.horizontalScrollBar()
    qtbot.waitUntil(lambda: slot.viewport().width() > 20 and scroll.maximum() > 80)
    positions = [
        button.mapTo(player, button.rect().topLeft()) for button in controls._right_buttons
    ]
    custom_x = custom.mapTo(player, custom.rect().topLeft()).x()

    controls._rate.open()
    qtbot.waitUntil(controls._rate.is_open)
    scroll.setValue(scroll.maximum() // 2)
    assert custom.mapTo(player, custom.rect().topLeft()).x() != custom_x
    assert [
        button.mapTo(player, button.rect().topLeft()) for button in controls._right_buttons
    ] == positions
    assert all(
        player.rect().contains(QRect(position, button.size()))
        for position, button in zip(positions, controls._right_buttons, strict=True)
    )
    controls._rate.close()


def test_portrait_overlay_extends_for_right_controls_without_clipping(player, qtbot):
    """竖屏画面空间不足时，控制条使用留边，保持全部按钮可操作。"""
    player.set_auto_hide(False)
    for name in ("subtitles", "settings", "picture_in_picture", "software_fullscreen"):
        player.set_control_visible(name, True)
    poster = QImage(90, 360, QImage.Format.Format_RGB32)
    poster.fill(QColor("#12344a"))
    player.set_poster(poster)
    player.resize(230, 200)
    player.show()
    controls = player._controls
    qtbot.waitUntil(lambda: not player._surface._poster.isNull())
    assert controls.width() > player._surface.picture_rect().width()
    assert player.rect().contains(controls.geometry())
    assert all(
        controls.rect().contains(
            QRect(button.mapTo(controls, button.rect().topLeft()), button.size())
        )
        for button in controls._right_buttons
    )


def test_overlay_and_decoded_frame_letterbox_follow_theme(player, qtbot):
    """同一帧的留边、浮层、文字和按钮都响应 Provider 切换。"""
    from PySide6.QtMultimedia import QVideoFrame

    provider = ThemeProvider.instance()
    previous = provider.mode
    image = QImage(140, 300, QImage.Format.Format_RGB32)
    image.fill(QColor("#a45f98"))
    player.set_auto_hide(False)
    player.resize(650, 440)
    player.show()
    player._sink.setVideoFrame(QVideoFrame(image))
    controls = player._controls
    frame_color = None
    try:
        for theme in ("light", "dark"):
            provider.set_mode(theme)
            qtbot.waitUntil(lambda expected=theme: controls._rate_button._theme == expected)
            picture = player._surface.grab().toImage()
            assert picture.pixelColor(0, picture.height() // 2) == QColor(get_background(theme))
            rendered = picture.pixelColor(picture.width() // 2, picture.height() // 4)
            assert rendered != QColor(get_background(theme))
            if frame_color is not None:
                assert rendered == frame_color
            frame_color = rendered
            overlay = player._presentation.grab().toImage()
            bounds = controls.geometry()
            x = bounds.left() + 8
            middle = bounds.center().y()
            bottom = bounds.bottom() - 3
            middle_delta = abs(overlay.pixelColor(x, middle).green() - frame_color.green())
            edge_delta = overlay.pixelColor(x, bottom).green() - frame_color.green()
            assert (edge_delta > 0) == (theme == "light")
            assert 0 < abs(edge_delta) <= 84
            assert middle_delta < abs(edge_delta) / 2
            action = controls._mute.mapTo(player._presentation, controls._mute.rect().center())
            action.setX(action.x() - 12)
            action_delta = overlay.pixelColor(action).green() - frame_color.green()
            assert abs(action_delta) > abs(edge_delta)
            assert controls.settings._theme == theme
            assert controls._volume_popup._theme == theme
    finally:
        provider.set_mode(previous)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_overlay_progress_keeps_contrast_on_video_frames(qtbot, theme):
    """在浅色、暗色和灰色画面上用填色区分轨道及已播放部分。"""
    pytest.importorskip("PySide6.QtMultimedia")
    from PySide6.QtMultimedia import QVideoFrame

    player = VideoPlayer(theme=theme, auto_hide=False, disable_animation=True)
    qtbot.addWidget(player)
    player.resize(640, 360)
    player.show()
    view = player._presentation
    timeline = player._controls._timeline
    timeline.setEnabled(True)
    timeline.set_range(0, 100)
    frame = QImage(640, 360, QImage.Format.Format_RGB32)
    bounds = timeline._track_bounds()
    origin = timeline.mapTo(view, timeline.rect().topLeft())

    def sample(image: QImage, fraction: float, y: float) -> int:
        """读取合成画面中轨道附近的亮度。

        Args:
            image: 已合成的播放器画面。
            fraction: 横向轨道内的相对位置。
            y: 滑块内的纵向坐标。

        Returns:
            合成像素的亮度。
        """
        dpr = image.devicePixelRatio()
        x = origin.x() + bounds.left() + fraction * bounds.width()
        return image.pixelColor(round(x * dpr), int((origin.y() + y) * dpr)).lightness()

    for background in ("#FFFFFF", "#000000", "#8D8D94"):
        frame.fill(QColor(background))
        player._sink.setVideoFrame(QVideoFrame(frame))
        timeline.set_value(0, animated=False)
        image = view.grab().toImage()
        center = bounds.center().y()
        rail = sample(image, 0.75, center)
        scene = sample(image, 0.75, bounds.top() - 2)
        assert abs(rail - scene) >= 16, (theme, background)

        timeline.set_value(50, animated=False)
        image = view.grab().toImage()
        assert abs(sample(image, 0.25, center) - sample(image, 0.75, center)) >= 48, (
            theme,
            background,
        )


def test_overlay_blur_is_local_and_cached_on_a_paused_frame(player, qtbot):
    """模糊只覆盖浮层，暂停时复用采样，固定布局关闭模糊。"""
    from PySide6.QtMultimedia import QVideoFrame

    player.resize(640, 360)
    player.set_auto_hide(False)
    player.show()
    frame = QImage(640, 360, QImage.Format.Format_RGB32)
    with QPainter(frame) as painter:
        for x in range(0, 640, 8):
            painter.fillRect(x, 0, 4, 360, Qt.GlobalColor.white)
            painter.fillRect(x + 4, 0, 4, 360, Qt.GlobalColor.black)
    player._sink.setVideoFrame(QVideoFrame(frame))
    surface = player._surface
    glass = surface._glass
    assert player.overlay_blur_radius() == 20.0
    player.set_overlay_blur_radius(0)
    plain = surface.grab().toImage()
    assert glass._tile.isNull()

    player.set_overlay_blur_radius(24)
    blurred = surface.grab().toImage()
    key = glass._tile.cacheKey()
    surface.grab()
    assert glass._tile.cacheKey() == key
    dpr = blurred.devicePixelRatio()
    assert blurred.pixelColor(round(82 * dpr), round(50 * dpr)) == plain.pixelColor(
        round(82 * dpr), round(50 * dpr)
    )
    sample_y = round((surface.height() - 12) * dpr)
    gray = blurred.pixelColor(round(82 * dpr), sample_y).lightness()
    assert 20 < gray < 235
    assert blurred.pixelColor(round(82 * dpr), sample_y) != plain.pixelColor(
        round(82 * dpr), sample_y
    )

    player.set_controls_placement("docked")
    qtbot.waitUntil(lambda: glass._opacity == 0)
    surface.grab()
    assert glass._tile.cacheKey() == key
    with pytest.raises(ValueError, match="overlay_blur_radius"):
        player.set_overlay_blur_radius(float("nan"))


@pytest.mark.parametrize("picture_in_picture", [False, True])
def test_overlay_fade_reverses_when_the_pointer_leaves(qtbot, picture_in_picture):
    """用中间透明度验证悬停淡入与淡出共用同一过渡。"""
    pytest.importorskip("PySide6.QtMultimedia")
    player = VideoPlayer()
    qtbot.addWidget(player)
    player.resize(640, 360)
    player.show()
    if picture_in_picture:
        player.set_picture_in_picture(True)
    view = player._pip_presentation if picture_in_picture else player._presentation
    QCoreApplication.sendEvent(view, QEvent(QEvent.Type.Leave))
    qtbot.waitUntil(view.controls.isHidden)
    QCoreApplication.sendEvent(view, QEnterEvent(QPointF(30, 30), QPointF(30, 30), QPointF(30, 30)))
    fade_in = view._video_controls_opacity
    fade_in.pause()
    fade_in.setCurrentTime(fade_in.duration() // 2)
    midway = view._opacity.opacity()
    assert 0.0 < midway < 1.0
    QCoreApplication.sendEvent(view, QEvent(QEvent.Type.Leave))
    qtbot.waitUntil(lambda: not view.controls_visible())
    fade_out = view._video_controls_opacity
    assert fade_out is not fade_in
    assert fade_out.startValue() == pytest.approx(midway)
    qtbot.waitUntil(view.controls.isHidden)
