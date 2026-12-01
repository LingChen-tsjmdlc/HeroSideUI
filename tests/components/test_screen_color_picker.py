"""验证屏幕取色的采样、格式与会话管理。"""

from __future__ import annotations

import os
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage
from PySide6.QtWidgets import QWidget

from hero_side_ui import (
    ScreenColorPicker,
)
from hero_side_ui.components.screen_color_picker import screen_color_picker as screen_module
from tests.components._color_selection_helpers import _host


@pytest.mark.parametrize("show_trigger", [True, False])
def test_screen_picker_maps_physical_pixels_and_cleans_up(qtbot, monkeypatch, show_trigger):
    image = QImage(8, 8, QImage.Format.Format_RGB32)
    image.fill(QColor("#000000"))
    image.setPixelColor(5, 3, QColor("#3C96E8"))
    frame = screen_module._DesktopFrame(QGuiApplication.primaryScreen(), QRect(0, 0, 4, 4), image)
    assert frame.color_at(QPointF(2.6, 1.7)).name() == "#3c96e8"
    monkeypatch.setattr(screen_module, "_capture_desktop", lambda: [frame])
    monkeypatch.setattr(screen_module, "QCursor", SimpleNamespace(pos=lambda: QPoint(-1, -1)))
    if show_trigger:
        picker = ScreenColorPicker()
        host = _host(qtbot, picker)
        assert picker.trigger_widget()._variant == "flat"
        picker.trigger_widget().click()
    else:
        host = _host(qtbot)
        picker = ScreenColorPicker(show_trigger=False, parent=host)
        assert picker.trigger_widget() is None
        assert not picker.isVisible()
        picker.set_theme("dark")
        assert picker.start()

    assert picker.is_active()
    overlay = picker._overlays[0]
    assert overlay.isVisible()
    values = []
    selected = []
    picker.value_changed.connect(values.append)
    picker.color_selected.connect(selected.append)
    overlay.show_sample(QPointF(2.6, 1.7))
    overlay.show_sample(QPointF(2.6, 1.7))
    assert values == ["#FF3C96E8"]
    assert picker.value() == QColor("#006FEE")
    with qtbot.waitSignal(picker.canceled):
        qtbot.keyClick(overlay, Qt.Key.Key_Escape)
    assert not overlay.isVisible()
    assert not picker.is_active()
    assert picker.value().name() == "#006fee"
    assert values[-1].to_qcolor() == picker.value()
    assert not selected
    assert picker.start()
    with qtbot.waitSignal(picker.color_selected) as signal:
        picker._overlays[0].chosen.emit(frame.color_at(QPointF(2.6, 1.7)))
    assert signal.args[0].get_HEX("rgb") == "#3C96E8"
    assert not picker.is_active()
    assert picker.start()
    picker._overlays[0].confirm_at(QPointF(2.6, 1.7))
    assert selected == ["#FF3C96E8"] * 2
    assert len(values) == 3
    assert picker.start()
    with qtbot.waitSignal(picker.canceled):
        host.hide()
    assert not picker.is_active()
    host.show()
    monkeypatch.setattr(screen_module, "_capture_desktop", list)
    with qtbot.waitSignal(picker.failed):
        assert not picker.start()
    assert picker.value().name() == "#3c96e8"


@pytest.mark.parametrize("live", [False, True])
def test_screen_picker_samples_a_separate_visible_window(qtbot, live):
    if os.environ.get("HERO_TEST_DESKTOP") != "1":
        pytest.skip("实际桌面像素用例在有可用桌面的会话中启用")
    if QGuiApplication.platformName() not in ("windows", "xcb", "cocoa"):
        pytest.skip("当前显示后端无桌面采集能力")
    picker = ScreenColorPicker(live=live)
    _host(qtbot, picker)
    marker = QWidget()
    qtbot.addWidget(marker)
    marker.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
    marker.setStyleSheet("background: #198B55")
    marker.resize(150, 104)
    marker.show()
    marker.raise_()
    point = marker.mapToGlobal(marker.rect().center())
    screen = marker.screen()

    def desktop_has_marker() -> bool:
        image = screen.grabWindow(0).toImage()
        if image.isNull():
            return False
        frame = screen_module._DesktopFrame(screen, screen.geometry(), image)
        return frame.color_at(QPointF(point - frame.geometry.topLeft())).name() == "#198b55"

    qtbot.waitUntil(desktop_has_marker, timeout=3000)
    assert picker.start()
    overlay = next(window for window in picker._overlays if window.frame.geometry.contains(point))
    local = point - overlay.frame.geometry.topLeft()
    assert overlay.frame.color_at(QPointF(local)).name() == "#198b55"
    marker.setStyleSheet("background: #ad392d")
    expected = "#ad392d" if live else "#198b55"
    qtbot.waitUntil(lambda: overlay.frame.color_at(QPointF(local)).name() == expected)
    with qtbot.waitSignal(picker.color_selected) as signal:
        qtbot.mouseClick(overlay, Qt.MouseButton.LeftButton, pos=QPoint(local))
    assert signal.args[0].get_HEX("rgb") == expected.upper()
    assert not picker.is_active()


@pytest.mark.parametrize(
    ("color_format", "expected"),
    [
        ("HEX", "#FF0000"),
        ("rgb", "rgb(255, 0, 0)"),
        ("CMYK", "cmyk(0%, 100%, 100%, 0%)"),
        ("hsl", "hsl(0, 100%, 50%)"),
        ("hsb", "hsb(0, 100%, 100%)"),
        ("lab", "lab(54.29% 80.8 69.89)"),
        ("L*a*b*", "lab(54.29% 80.8 69.89)"),
    ],
)
def test_screen_picker_formats_and_copies_only_confirmed_samples(
    qtbot, monkeypatch, color_format, expected
):
    color = QColor("#ff0000")
    screen = QGuiApplication.primaryScreen()
    image = QImage(2, 2, QImage.Format.Format_RGB32)
    image.fill(color)
    frame = screen_module._DesktopFrame(screen, screen.geometry(), image)
    monkeypatch.setattr(screen_module, "_capture_desktop", lambda: [frame])
    copied = []
    monkeypatch.setattr(
        QGuiApplication, "clipboard", lambda: SimpleNamespace(setText=copied.append)
    )
    picker = ScreenColorPicker(color_format=color_format, copy=True)
    _host(qtbot, picker)
    picker.set_value(color)
    assert picker.trigger_widget().toolTip() == expected
    assert picker.start()
    picker.cancel()
    assert not copied
    assert picker.start()
    overlay = picker._overlays[0]
    overlay.show_sample(QPointF(10, 10))
    assert overlay._tip._label == expected
    assert overlay._tip.width() > overlay.fontMetrics().horizontalAdvance(expected)
    with qtbot.waitSignal(picker.color_selected) as signal:
        overlay.confirm_at(QPointF(10, 10))
    assert signal.args == ["#FFFF0000"]
    assert signal.args[0].get_RGBA() == (255, 0, 0, 255)
    assert copied == [expected]


def test_screen_picker_live_refreshes_stationary_pointer_and_resamples_on_confirm(
    qtbot, monkeypatch
):
    screen = QGuiApplication.primaryScreen()
    geometry = screen.geometry()
    point = geometry.center()
    monkeypatch.setattr(screen_module, "QCursor", SimpleNamespace(pos=lambda: point))
    monkeypatch.setattr(screen_module, "_exclude_windows_overlay", lambda _: True)
    color = QColor("#123456")
    monkeypatch.setattr(screen_module, "_capture_pixel", lambda *_: QColor(color))
    monkeypatch.setattr(QGuiApplication, "clipboard", lambda: pytest.fail("默认取色不访问剪贴板"))
    picker = ScreenColorPicker(live=True)
    _host(qtbot, picker)
    values = []
    picker.value_changed.connect(values.append)
    assert picker.start()
    overlay = next(window for window in picker._overlays if window.frame.geometry.contains(point))
    assert overlay.frame.image is None
    assert overlay._tip._label == "#123456"
    color = QColor("#87a1d2")
    qtbot.waitUntil(lambda: overlay._tip._label == "#87A1D2")
    assert values == ["#FF123456", "#FF87A1D2"]
    assert picker.value() == QColor("#006FEE")
    color = QColor("#378b55")
    point = overlay._tip.geometry().center()
    with qtbot.waitSignal(picker.color_selected) as signal:
        picker._choose_cursor()
        assert overlay._pending_sample
        assert not overlay._tip.isVisible()
    assert signal.args == ["#FF378B55"]
    assert values[-1].to_qcolor() == color
    assert not overlay._tip.isVisible()
    assert not picker._live_timer.isActive()


def test_screen_picker_rejects_unknown_format(qtbot):
    with pytest.raises(ValueError, match="不支持的屏幕取色格式"):
        ScreenColorPicker(color_format="xyz")


@pytest.mark.parametrize(("platform", "expected"), [("windows", (2, 3)), ("cocoa", (-1438, 183))])
def test_live_screen_picker_crops_at_the_pointer_on_secondary_displays(
    monkeypatch, platform, expected
):
    image = QImage(2, 2, QImage.Format.Format_RGB32)
    image.fill(QColor("#123456"))
    grabs = []

    def grab(*args):
        grabs.append(args)
        return SimpleNamespace(toImage=lambda: image)

    monkeypatch.setattr(QGuiApplication, "platformName", lambda: platform)
    screen = SimpleNamespace(grabWindow=grab)
    geometry = QRect(-1440, 180, 1440, 900)
    sample = screen_module._capture_pixel(screen, geometry, QPointF(2.6, 3.4))
    assert grabs == [(0, *expected, 1, 1)]
    assert sample == QColor("#123456")


def test_live_screen_picker_releases_overlays_when_capture_exclusion_fails(qtbot, monkeypatch):
    monkeypatch.setattr(screen_module, "_capture_pixel", lambda *_: QColor("#123456"))
    monkeypatch.setattr(screen_module._SamplingOverlay, "prepare_live", lambda _: False)
    picker = ScreenColorPicker(live=True)
    _host(qtbot, picker)
    with qtbot.waitSignal(picker.failed):
        assert not picker.start()
    assert not picker.is_active()
    assert not picker._live_timer.isActive()
    assert ScreenColorPicker._current is None
