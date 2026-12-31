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


def test_point_area_allows_host_overflow_and_respects_screen_margins(qtbot, monkeypatch):
    """点位菜单可跨出宿主窗口，并按平台保留外框空间。

    Args:
        qtbot: Qt 交互夹具。
        monkeypatch: 模拟屏幕与平台约束。
    """
    host = QWidget()
    qtbot.addWidget(host)
    host.setGeometry(100, 50, 400, 300)
    host.show()
    screen = QRect(0, 0, 1000, 700)
    point = QPoint(200, 90)
    monkeypatch.setattr(bounds, "screen_rect_at", lambda *args: screen)
    monkeypatch.setattr(bounds, "system_confines_windows", lambda: False)
    margins = (10, 20, 30, 40)
    assert bounds.popup_area_at(point, host, margins=margins) == screen
    monkeypatch.setattr(bounds, "system_confines_windows", lambda: True)
    assert bounds.popup_area_at(point, host, margins=margins) == QRect(10, 20, 960, 640)


def test_trigger_screen_has_priority_over_window_screen(qtbot, monkeypatch):
    """跨屏窗口按触发器中心所在的显示器展开浮层。

    Args:
        qtbot: Qt 交互夹具。
        monkeypatch: 模拟触发器所在的相邻显示器。
    """
    host = QWidget()
    qtbot.addWidget(host)
    host.show()
    field = QWidget(host)
    field.setGeometry(20, 10, 120, 40)
    center = field.mapToGlobal(field.rect().center())
    other = Screen(QRect(-1440, 24, 1440, 876))
    monkeypatch.setattr(
        bounds.QGuiApplication, "screenAt", lambda pt: other if pt == center else None
    )
    assert bounds.popup_area(field) == other.rect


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
