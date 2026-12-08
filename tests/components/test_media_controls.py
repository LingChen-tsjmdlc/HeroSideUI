"""覆盖共享播放状态、控制条和图标形变。"""

import wave

import pytest
from PySide6.QtCore import QEvent, QPointF, QUrl
from PySide6.QtTest import QSignalSpy

from hero_side_ui._shared.media import MediaController
from hero_side_ui._shared.media.controller import _source_url
from hero_side_ui.components.media_player import MediaControls

from .test_elastic_slider import _mouse


@pytest.fixture
def media(qapp, tmp_path):
    """使用 Qt 真正读取 WAV，不依赖默认音频设备。

    Args:
        qapp: 当前应用，保证先于多媒体实例创建。
        tmp_path: 本地样本目录。

    Yields:
        已连接缓冲输出的媒体控制器、缓冲输出和样本路径。
    """
    qt_media = pytest.importorskip("PySide6.QtMultimedia")
    path = tmp_path / "本地音频 #1.wav"
    rate = 8000
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(4 * rate * 2))
    controller = MediaController(qapp)
    player = controller._player
    probe = qt_media.QAudioBufferOutput(player)
    player.setAudioOutput(None)
    player.setAudioBufferOutput(probe)
    yield controller, probe, path
    controller.set_source(None)
    controller.deleteLater()


def test_source_url_local_path_and_http_url(tmp_path):
    """本地文件名中的空格和井号不会被当作 URL 片段。"""
    path = tmp_path / "录音 #1.wav"
    assert _source_url(path).toLocalFile() == QUrl.fromLocalFile(str(path)).toLocalFile()
    assert _source_url(str(path)).fragment() == ""
    assert _source_url("https://example.com/media.wav?format=pcm").query() == "format=pcm"
    assert _source_url(str(path.as_uri())).isLocalFile()
    assert _source_url(None).isEmpty()


def test_media_reads_and_seeks_with_qt_multimedia(media, qtbot):
    """真实后端可以从本地解码并在暂停时更新位置。"""
    controller, sample_output, path = media
    bar = MediaControls(controller, disable_animation=True)
    qtbot.addWidget(bar)
    duration = QSignalSpy(controller.duration_changed)
    controller.set_source(path)
    qtbot.waitUntil(lambda: controller.is_seekable() and controller.duration() > 0)
    assert controller.duration() == 4000
    assert duration.count() > 0
    with qtbot.waitSignal(sample_output.audioBufferReceived, timeout=5000):
        bar._play.click()
    assert controller.is_playing()
    assert bar._play.accessibleName() == "暂停"
    bar._play.click()
    qtbot.waitUntil(lambda: not controller.is_playing())
    assert bar._play.accessibleName() == "播放"
    controller.seek(2000)
    qtbot.waitUntil(lambda: controller.position() == 2000)
    controller.set_source(None)
    assert controller.source().isEmpty()


def test_media_controls_keep_preview_until_release(media, qapp, qtbot):
    """拖动期间保留预览，只在松手时通知后端定位。"""
    controller, _, path = media
    bar = MediaControls(controller, disable_animation=True)
    qtbot.addWidget(bar)
    bar.resize(640, bar.sizeHint().height())
    bar.show()
    assert not bar._play.isEnabled()
    controller.set_source(path)
    qtbot.waitUntil(bar._timeline.isEnabled)
    slider = bar._timeline
    track = slider._track_bounds()
    target = QPointF(track.left() + track.width() * 0.75, track.center().y())
    _mouse(qapp, slider, QEvent.Type.MouseButtonPress, target)
    assert controller.position() == 0
    controller.position_changed.emit(200)
    assert slider.value() == 3000
    assert bar._position_label.text() == "0:03 / 0:04"
    _mouse(qapp, slider, QEvent.Type.MouseButtonRelease, target)
    qtbot.waitUntil(lambda: controller.position() == 3000)

    _mouse(qapp, slider, QEvent.Type.MouseButtonPress, target)
    controller.set_source(None)
    _mouse(qapp, slider, QEvent.Type.MouseButtonRelease, target)
    assert not bar._scrubbing
    assert not slider.isEnabled()
    assert bar._position_label.text() == "0:00 / —"


def test_media_controls_follow_volume_and_rate(media, qtbot):
    """音量与倍速可双向同步，静音后恢复原音量。"""
    controller, _, _ = media
    bar = MediaControls(controller, disable_animation=True)
    qtbot.addWidget(bar)
    controller.set_volume(0.42)
    assert bar._volume.value() == 42
    bar._mute.click()
    assert controller.is_muted()
    assert bar._mute.accessibleName() == "取消静音"
    bar._mute.click()
    assert not controller.is_muted()
    assert controller.volume() == pytest.approx(0.42)
    bar._volume.set_value(21)
    assert controller.volume() == pytest.approx(0.21)
    bar._rate.selection_changed.emit("1.5")
    assert controller.rate() == 1.5
    controller.set_rate(1.25)
    assert bar._rate_button.text() == "1.25×"
    assert bar._rate.selected_key() == "1.25"


def test_play_pause_icon_morphs_and_can_reverse(qapp, qtbot):
    """快切时从当前轮廓继续，最终还原为完整播放图标。"""
    from hero_side_ui.components.media_player._play_pause_button import PlayPauseButton

    button = PlayPauseButton()
    qtbot.addWidget(button)
    button.show()
    qapp.processEvents()
    original = button.icon().pixmap(button.iconSize()).toImage()
    assert button.accessibleName() == "播放"
    button.set_playing(True)
    morph = button._icon_morph
    morph.setCurrentTime(90)
    fraction = button._pause_fraction
    assert 0 < fraction < 1
    assert button.icon().pixmap(button.iconSize()).toImage() != original
    assert button.accessibleName() == "暂停"
    button.set_playing(False)
    assert button._pause_fraction == pytest.approx(fraction)
    reverse = button._icon_morph
    reverse.setCurrentTime(reverse.duration())
    assert button.icon().pixmap(button.iconSize()).toImage() == original
    assert button.accessibleName() == "播放"
