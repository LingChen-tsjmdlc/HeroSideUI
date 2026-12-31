"""验证复用 Popover 的组件可以超出窗口，并避让屏幕四角。"""

import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtWidgets import QWidget

from hero_side_ui import Autocomplete, Button, DatePicker, DateRangePicker, Dropdown, Select, Window
from hero_side_ui._shared.overlays.bounds import popup_area
from tests._waits import flush, popup_ready, until

COMPONENTS = ("dropdown", "select", "autocomplete", "date_picker", "date_range_picker")
CORNERS = ("top-left", "top-right", "bottom-left", "bottom-right")
LIST_CASES = [(name, count) for name in COMPONENTS[:3] for count in (3, 40)]
CASES = [*LIST_CASES, ("date_picker", 0), ("date_range_picker", 0)]


def _make_host(qtbot, host_kind, corner=None):
    """创建普通窗口或库内窗口，将指定角落贴近屏幕同一角。

    Args:
        qtbot: pytest-qt 交互夹具。
        host_kind: plain 使用普通窗口，window 使用库内 Window。
        corner: 要贴近的屏幕角落，省略时使用下方空间充足的小窗口。

    Returns:
        tuple[QWidget, QWidget]: 顶层窗口和用于放置触发器的容器。
    """
    host = Window(width=640, height=600) if host_kind == "window" else QWidget()
    width, height = (640, 600) if corner else (360, 160)
    host.resize(width, height)
    host.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    qtbot.addWidget(host)
    if host_kind == "window":
        panel = QWidget()
        host.set_content(panel)
    else:
        panel = host
    host.show()
    screen = host.screen().availableGeometry()
    frame = host.frameGeometry()
    frame.moveTopLeft(screen.topLeft())
    if corner is None:
        # 小窗口仅验证越过宿主下沿，左右留足阴影空间，避免触发横向避让。
        frame.moveLeft(screen.left() + (screen.width() - frame.width()) // 2)
    if corner and corner.endswith("right"):
        frame.moveRight(screen.right())
    if corner and corner.startswith("bottom"):
        frame.moveBottom(screen.bottom())
    host.move(frame.topLeft())
    host.activateWindow()
    host.setFocus()
    flush(qtbot)
    return host, panel


def _make_control(name, count=3, placement="bottom-start"):
    """创建复用组件并返回实际点击目标和定位锚点。

    Args:
        name: 组件名称。
        count: 列表项数量；日期组件忽略。
        placement: Dropdown 和日期组件的首选方位。

    Returns:
        tuple: 组件、展开按钮、内部 Popover 与定位锚点。
    """
    items = [(f"item-{index}", f"选项 {index}") for index in range(count)]
    if name == "dropdown":
        control = Dropdown(
            trigger=Button("操作"), items=items, placement=placement, disable_animation=True
        )
        button = anchor = control.trigger_widget()
    elif name in ("select", "autocomplete"):
        factory = Select if name == "select" else Autocomplete
        options = {"menu_trigger": "manual"} if name == "autocomplete" else {"full_width": False}
        control = factory(items=items, disable_animation=True, **options)
        button, anchor = control._end.selector_btn, control._input
    else:
        factory = DatePicker if name == "date_picker" else DateRangePicker
        control = factory(full_width=False, popover_placement=placement, disable_animation=True)
        button, anchor = control._selector_btn, control
    return control, button, control._popover, anchor


def _place_control(qtbot, panel, control, corner, name):
    """将组件放在指定角落并等待内部布局完成。

    Args:
        qtbot: pytest-qt 交互夹具。
        panel: 宿主内容容器。
        control: 需要定位的组件。
        corner: top-left、top-right、bottom-left 或 bottom-right。
        name: 组件名称，用于选择内容宽度。
    """
    control.setParent(panel)
    width = 96 if name == "dropdown" else max(260, control.sizeHint().width())
    control.setFixedWidth(min(width, panel.width() - 8))
    control.adjustSize()
    x = 4 if corner.endswith("left") else panel.width() - control.width() - 4
    y = 4 if corner.startswith("top") else panel.height() - control.height() - 4
    control.move(x, y)
    control.show()
    flush(qtbot)


def _assert_popup_inside(qtbot, button, popover, anchor, placement, corner=None):
    """点击触发器并核对展开方向、主体边界和内容可见性。

    Args:
        qtbot: pytest-qt 交互夹具。
        button: 组件实际使用的展开按钮。
        popover: 组件复用的弹层。
        anchor: 弹层使用的定位锚点。
        placement: 配置的首选方位。
        corner: 触发器所在屏幕角落，省略时应保持首选方位。
    """
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    until(qtbot, lambda: popup_ready(popover))
    flush(qtbot)
    area, body = anchor.screen().availableGeometry(), popover._body_global()
    detail = f"{corner=} {placement=} actual={popover._actual_placement} {area=} {body=}"
    assert area.contains(body), detail
    assert not body.intersects(QRect(anchor.mapToGlobal(QPoint()), anchor.size())), detail
    if corner is None:
        expected = placement
    elif placement.startswith(("top", "bottom")):
        expected = "bottom" if corner.startswith("top") else "top"
    else:
        expected = "right" if corner.endswith("left") else "left"
    assert popover._actual_placement.startswith(expected), detail
    assert popover.content().isVisible(), detail


@pytest.mark.parametrize("host_kind", ("plain", "window"))
@pytest.mark.parametrize("corner", CORNERS)
@pytest.mark.parametrize("name,count", CASES, ids=[f"{name}-{count}" for name, count in CASES])
def test_consumers_open_inside_all_corners(qtbot, host_kind, corner, name, count):
    """各复用组件的短列表、长列表与日期面板均应在屏幕四角完整避让。

    Args:
        qtbot: Qt 交互夹具。
        host_kind: 普通窗口或库内 Window。
        corner: 触发器所在的屏幕角落。
        name: 复用弹层的组件名称。
        count: 列表项数量，日期组件忽略。
    """
    host, panel = _make_host(qtbot, host_kind, corner)
    control, button, popover, anchor = _make_control(name, count)
    qtbot.addWidget(popover)
    _place_control(qtbot, panel, control, corner, name)
    _assert_popup_inside(qtbot, button, popover, anchor, "bottom-start", corner)
    if name in COMPONENTS[:3]:
        assert control._listbox.items()[-1].isVisible()
        if count == 40:
            assert control._scroll.verticalScrollBar().maximum() > 0
            control._scroll.ensureWidgetVisible(control._listbox.items()[-1])
            flush(qtbot)
            assert popover.is_open()
            assert popup_area(anchor).contains(popover._body_global())
    popover.close()
    host.close()


@pytest.mark.parametrize("host_kind", ("plain", "window"))
@pytest.mark.parametrize("name", COMPONENTS)
def test_consumers_open_below_small_window(qtbot, host_kind, name):
    """窗口下沿不应使列表缩短、日期面板翻转或弹层被裁剪。

    Args:
        qtbot: Qt 交互夹具。
        host_kind: 普通窗口或库内 Window。
        name: 复用弹层的组件名称。
    """
    host, panel = _make_host(qtbot, host_kind)
    control, button, popover, anchor = _make_control(name, count=40)
    qtbot.addWidget(popover)
    _place_control(qtbot, panel, control, "bottom-right", name)
    _assert_popup_inside(qtbot, button, popover, anchor, "bottom-start")
    assert popover._body_global().bottom() > host.geometry().bottom()
    assert popover.mask().isEmpty()
    if name in ("select", "autocomplete"):
        assert control._scroll.height() == control._popover_max_height()
    popover.close()
    host.close()


@pytest.mark.parametrize("corner", CORNERS)
@pytest.mark.parametrize("placement", Dropdown.VALID_PLACEMENTS)
def test_dropdown_all_placements_avoid_corners(qtbot, corner, placement):
    """Dropdown 的十二种首选方位均应在屏幕四角完成避让。

    Args:
        qtbot: Qt 交互夹具。
        corner: 触发器所在的屏幕角落。
        placement: 菜单的首选方位。
    """
    host, panel = _make_host(qtbot, "window", corner)
    control, button, popover, anchor = _make_control("dropdown", placement=placement)
    qtbot.addWidget(popover)
    _place_control(qtbot, panel, control, corner, "dropdown")
    _assert_popup_inside(qtbot, button, popover, anchor, placement, corner)
    popover.close()
    host.close()
