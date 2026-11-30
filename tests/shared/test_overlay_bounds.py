"""验证点位锚定的可用区域与浮层来源借用。"""

from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QWidget
from shiboken6 import delete

from hero_side_ui._shared.overlays import bounds


class Screen:
    """提供固定可用矩形的测试屏幕。"""

    def __init__(self, rect):
        """初始化测试屏幕的可用区域。

        Args:
            rect: 测试使用的屏幕矩形。
        """
        self.rect = rect

    def availableGeometry(self):
        """读取测试屏幕的可用矩形。

        Returns:
            可用矩形的副本。
        """
        return QRect(self.rect)


def test_global_point_screen_has_priority_over_anchor_screen(monkeypatch):
    point_screen = Screen(QRect(-1200, 0, 1200, 900))
    monkeypatch.setattr(bounds.QGuiApplication, "screenAt", lambda point: point_screen)
    assert bounds.screen_rect_at(QPoint(-500, 40)) == point_screen.rect


def test_offscreen_point_falls_back_to_source_then_primary(qtbot, monkeypatch):
    source = QWidget()
    qtbot.addWidget(source)
    monkeypatch.setattr(bounds.QGuiApplication, "screenAt", lambda point: None)
    monkeypatch.setattr(bounds, "screen_rect", lambda widget: QRect(100, 100, 800, 600))
    assert bounds.screen_rect_at(QPoint(-5000, 0), source) == QRect(100, 100, 800, 600)
    primary = Screen(QRect(0, 0, 1920, 1080))
    monkeypatch.setattr(bounds.QGuiApplication, "primaryScreen", lambda: primary)
    assert bounds.screen_rect_at(QPoint(-5000, 0)) == primary.rect


def test_point_area_intersects_visible_host_and_falls_back_when_disjoint(qtbot, monkeypatch):
    host = QWidget()
    qtbot.addWidget(host)
    monkeypatch.setattr(bounds, "screen_rect_at", lambda *args: QRect(0, 0, 1000, 700))
    monkeypatch.setattr(bounds, "system_confines_windows", lambda: False)
    monkeypatch.setattr(bounds, "host_rect", lambda widget: QRect(100, 50, 400, 300))
    assert bounds.popup_area_at(QPoint(), host) == QRect(100, 50, 400, 300)
    monkeypatch.setattr(bounds, "host_rect", lambda widget: QRect(1200, 0, 400, 300))
    assert bounds.popup_area_at(QPoint(), host) == QRect(0, 0, 1000, 700)


def test_overlay_origin_is_borrowed_while_host_resolution_stays_unchanged(qtbot):
    host, overlay = QWidget(), QWidget()
    qtbot.addWidget(host)
    qtbot.addWidget(overlay)
    anchor = QWidget(host)
    bounds.register_host(overlay, anchor)
    assert bounds.host_window(overlay) is host
    assert bounds.overlay_anchor(overlay) is anchor
    delete(anchor)
    assert bounds.overlay_anchor(overlay) is None


def test_borrowed_host_can_be_cleared_without_changing_default_registration(qtbot):
    host, overlay = QWidget(), QWidget()
    qtbot.addWidget(host)
    qtbot.addWidget(overlay)
    bounds.register_host(overlay, host, borrowed=True)
    assert bounds.host_window(overlay) is host
    bounds.unregister_host(overlay)
    assert bounds.host_window(overlay) is overlay and bounds.overlay_anchor(overlay) is None
    bounds.register_host(overlay, host)
    assert bounds.host_window(overlay) is host
