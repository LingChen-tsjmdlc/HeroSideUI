"""验证 Popover 可以跨过窗口边界，并避让屏幕边界。"""

import pytest
from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QWidget

from hero_side_ui import Button, Popover
from hero_side_ui._shared.overlays import bounds
from tests._waits import flush


@pytest.mark.parametrize("vertical", ["top", "bottom"])
@pytest.mark.parametrize("horizontal", ["left", "right"])
def test_popover_keeps_outward_placement_at_window_corners(qtbot, vertical, horizontal):
    """屏幕有余量时，弹层应按首选方位跨过窗口的两条边。

    Args:
        qtbot: Qt 交互夹具。
        vertical: 窗口的上边或下边。
        horizontal: 窗口的左边或右边。
    """
    host = QWidget()
    qtbot.addWidget(host)
    screen = host.screen().availableGeometry()
    host.resize(180, 120)
    host.move(screen.center() - host.rect().center())
    trigger = Button("触发器", parent=host)
    x = 12 if horizontal == "left" else host.width() - 96 - 12
    y = 12 if vertical == "top" else host.height() - 32 - 12
    trigger.setGeometry(x, y, 96, 32)
    host.show()
    flush(qtbot)
    alignment = "end" if horizontal == "left" else "start"
    placement = f"{vertical}-{alignment}"
    popup = Popover(placement=placement, disable_animation=True)
    qtbot.addWidget(popup)
    content = QWidget()
    content.setFixedSize(200, 105)
    popup.set_content(content)
    popup.open(near=trigger)
    flush(qtbot)
    body = popup._body_global()
    window = host.geometry()
    assert popup._actual_placement == placement
    assert screen.contains(body)
    assert body.intersects(window)
    assert body.left() < window.left() if horizontal == "left" else body.right() > window.right()
    assert body.top() < window.top() if vertical == "top" else body.bottom() > window.bottom()
    assert popup.mask().isEmpty()
    popup.close()


@pytest.fixture
def offscreen_anchor(qtbot, monkeypatch):
    """创建高于 CI 屏幕的宿主，并模拟系统限制浮窗。

    Args:
        qtbot: Qt 测试夹具。
        monkeypatch: 局部替换屏幕可用区域。

    Returns:
        用于放置屏幕外触发器的宿主。
    """
    monkeypatch.setattr(bounds, "screen_rect", lambda widget: QRect(0, 31, 1024, 677))
    monkeypatch.setattr(bounds, "system_confines_windows", lambda: True)
    host = QWidget()
    host.setGeometry(0, 31, 1200, 840)
    qtbot.addWidget(host)
    host.show()
    flush(qtbot)
    return host


@pytest.mark.parametrize(
    "point",
    [QPoint(32, 720), QPoint(-90, 300), QPoint(1160, 300), QPoint(300, -90)],
    ids=["below", "left", "right", "above"],
)
@pytest.mark.parametrize("arrow", [False, True], ids=["no-arrow", "arrow"])
def test_body_fits_screen_when_trigger_is_outside(offscreen_anchor, qtbot, point, arrow):
    """翻转后仍越界时平移主体，保留阴影与箭头的空间。

    Args:
        offscreen_anchor: 超出屏幕范围的宿主。
        qtbot: Qt 交互夹具。
        point: 触发器在宿主内的位置。
        arrow: 是否显示箭头。
    """
    trigger = Button("触发器", parent=offscreen_anchor)
    trigger.setGeometry(point.x(), point.y(), 96, 32)
    trigger.show()
    popover = Popover(placement="bottom-end", arrow=arrow, disable_animation=True)
    qtbot.addWidget(popover)
    content = QWidget()
    content.setFixedSize(200, 105)
    popover.set_content(content)
    popover.open(near=trigger)
    flush(qtbot)
    area = bounds.popup_area(trigger, popover._frame_margins())
    assert area.contains(popover._body_global())
    assert bounds.screen_rect(trigger).contains(popover.geometry())
    popover.close()


def test_allow_flip_false_keeps_explicit_position(offscreen_anchor, qtbot):
    """明确关闭自动翻转时保留调用方指定的锚定方位。

    Args:
        offscreen_anchor: 超出屏幕范围的宿主。
        qtbot: Qt 交互夹具。
    """
    trigger = Button("严格锚定", parent=offscreen_anchor)
    trigger.setGeometry(32, 720, 96, 32)
    trigger.show()
    popover = Popover(
        placement="bottom-start", allow_flip=False, arrow=False, disable_animation=True
    )
    qtbot.addWidget(popover)
    content = QWidget()
    content.setFixedSize(200, 105)
    popover.set_content(content)
    position = popover._calc_position(trigger)
    assert not bounds.popup_area(trigger).contains(popover._body_at(position))
    assert popover._actual_placement == "bottom-start"
