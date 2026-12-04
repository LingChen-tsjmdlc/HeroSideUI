"""验证横排菜单、两种触发入口及选区焦点。"""

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QSize, Qt
from PySide6.QtGui import QContextMenuEvent, QMouseEvent, QTextCursor, QWheelEvent
from PySide6.QtWidgets import QApplication, QLabel, QLineEdit, QTextEdit

from hero_side_ui._shared.overlays.bounds import popup_area_at
from tests._waits import LIMIT_MS, flush, until
from tests.components._context_menu_fixtures import click_visible_item
from tests.components._context_menu_fixtures import host as host
from tests.components._context_menu_fixtures import make_menu as make_menu


def _editor(host, qtbot, kind=QLineEdit):
    """建立拥有焦点的可选文本宿主。

    Args:
        host: 已显示的测试窗口。
        qtbot: pytest-qt 夹具。
        kind: 原生文本控件类型。

    Returns:
        已显示并获得焦点的控件。
    """
    editor = kind("Alpha bravo charlie delta", host)
    editor.setGeometry(100, 150, 340, 100 if kind is QTextEdit else 44)
    editor.setContextMenuPolicy(Qt.ContextMenuPolicy.PreventContextMenu)
    if kind is QLabel:
        editor.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
    editor.show()
    host.activateWindow()
    editor.setFocus()
    until(qtbot, editor.hasFocus)
    return editor


def _mouse(widget, kind, point):
    """发送合成拖选事件，保持系统鼠标位置。

    Args:
        widget: 接收事件的控件。
        kind: 左键按下、移动或松开事件。
        point: 控件内的局部位置。
    """
    left, none = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton
    event = QMouseEvent(
        kind,
        QPointF(point),
        QPointF(widget.mapToGlobal(point)),
        none if kind == QEvent.Type.MouseMove else left,
        none if kind == QEvent.Type.MouseButtonRelease else left,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(widget, event)


def _right_click(widget):
    """通过合成事件走右键菜单入口。

    Args:
        widget: 收到右键菜单请求的宿主。
    """
    point = widget.rect().center()
    QApplication.sendEvent(
        widget, QContextMenuEvent(QContextMenuEvent.Reason.Mouse, point, widget.mapToGlobal(point))
    )


def test_horizontal_context_menu_keeps_editor_focus_and_selection(host, make_menu, qtbot):
    """右键弹出和点击横排动作期间，编辑器保留焦点和范围。"""
    editor = _editor(host, qtbot)
    editor.setSelection(0, 5)
    menu = make_menu(
        editor,
        ["复制", {"content": "粗体", "show_divider": True}, "清除格式"],
        orientation="horizontal",
        close_on_select=False,
        disable_animation=True,
    )
    _right_click(editor)
    flush(qtbot)
    assert menu.is_open()
    first, second, third = menu.items()
    assert first.x() < second.x() < third.x()
    assert first.y() == second.y() == third.y()
    assert menu.source_widget() is editor
    assert editor.hasFocus() and editor.selectedText() == "Alpha"
    with qtbot.waitSignal(menu.action, timeout=LIMIT_MS) as action:
        click_visible_item(qtbot, menu, "复制")
    assert action.args == ["复制"]
    assert menu.is_open() and editor.hasFocus() and editor.selectedText() == "Alpha"
    qtbot.keyClick(editor, Qt.Key.Key_Escape)
    assert not menu.is_open()
    assert editor.selectedText() == "Alpha"


def test_drag_autopopup_waits_for_release_and_uses_selection_rect(host, make_menu, qtbot):
    """拖选过程中保持关闭，松手即贴住可见选区。"""
    editor = _editor(host, qtbot, QTextEdit)
    menu = make_menu(
        editor,
        ["复制"],
        orientation="horizontal",
        trigger_on_selection=True,
        trigger_on_context_menu=False,
        disable_animation=True,
    )
    _right_click(editor)
    assert not menu.is_open()
    cursor = editor.textCursor()
    cursor.setPosition(0)
    start = editor.cursorRect(cursor).center()
    cursor.setPosition(11)
    end = editor.cursorRect(cursor).center()
    viewport = editor.viewport()
    _mouse(viewport, QEvent.Type.MouseButtonPress, start)
    _mouse(viewport, QEvent.Type.MouseMove, end)
    until(qtbot, lambda: editor.textCursor().hasSelection())
    flush(qtbot)
    assert not menu.is_open()
    with qtbot.waitSignal(menu.opened, timeout=LIMIT_MS):
        _mouse(viewport, QEvent.Type.MouseButtonRelease, end)
    anchor = menu._chain.anchor
    assert anchor.contains(viewport.mapToGlobal(start)) and anchor.contains(
        viewport.mapToGlobal(end)
    )
    assert anchor.width() < viewport.width()
    assert menu._chain.stack[0]._body_global().bottom() < anchor.top()
    assert editor.textCursor().selectedText() == "Alpha bravo"
    assert editor.hasFocus()
    editor.moveCursor(QTextCursor.MoveOperation.End)
    until(qtbot, lambda: not menu.is_open())


@pytest.mark.parametrize("kind", [QLineEdit, QLabel])
def test_selection_anchor_tracks_current_text_without_taking_focus(host, make_menu, qtbot, kind):
    """单行输入与可选标签均可在键盘选区稳定后显示。"""
    editor = _editor(host, qtbot, kind)
    if kind is QLineEdit:
        editor.setCursorPosition(0)
    else:
        editor.setSelection(0, 2)
    menu = make_menu(
        editor,
        ["复制"],
        orientation="horizontal",
        trigger_on_selection=True,
        disable_animation=True,
    )
    with qtbot.waitSignal(menu.opened, timeout=LIMIT_MS):
        qtbot.keyClick(editor, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
    assert editor.hasFocus()
    first_anchor = menu._chain.anchor
    assert first_anchor.width() < editor.width()
    qtbot.keyClick(editor, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
    until(qtbot, lambda: menu._chain.anchor != first_anchor)
    assert editor.hasFocus() and menu.is_open()
    menu.set_trigger_on_selection(False)
    assert not menu.is_open()
    _right_click(editor)
    assert menu.is_open()
    assert menu._chain.anchor is None


def test_manual_anchor_flips_and_submenu_stays_vertical(host, make_menu, qtbot):
    """上方空间不足时根层避让，横排父项的子菜单竖着显示。"""
    editor = _editor(host, qtbot)
    menu = make_menu(
        editor,
        ["复制", {"content": "更多", "children": ["纯文本", "富文本"]}],
        orientation="horizontal",
        shadow="none",
        disable_animation=True,
    )
    area = popup_area_at(host.mapToGlobal(host.rect().center()), host)
    anchor = QRect(QPoint(area.center().x(), area.top() + 4), QSize(40, 16))
    menu.popup_near(anchor, source=editor)
    root = menu._chain.stack[0]
    assert root._body_global().top() > anchor.bottom()
    click_visible_item(qtbot, menu, "更多")
    child = menu._chain.stack[-1]
    assert child is not root
    assert child.side == "down"
    first, second = child.view.items()
    assert first.y() < second.y() and first.x() == second.x()
    assert editor.hasFocus()


def test_icon_only_item_exposes_label_and_supports_keyboard_actions(host, make_menu, qtbot):
    """纯图标项用文案作提示，键盘菜单操作仍保留选区。"""
    editor = _editor(host, qtbot)
    editor.setSelection(0, 5)
    menu = make_menu(
        editor,
        [
            {"key": "copy", "content": "复制", "icon": "lucide--copy", "icon_only": True},
            {
                "key": "more",
                "content": "更多",
                "icon": "heroicons--ellipsis-horizontal",
                "icon_only": True,
                "children": [("plain", "纯文本")],
            },
        ],
        orientation="horizontal",
        disable_animation=True,
    )
    qtbot.keyClick(editor, Qt.Key.Key_F10, Qt.KeyboardModifier.ShiftModifier)
    assert menu.is_open()
    item = menu.item_by_key("copy")
    assert item.toolTip() == item.accessibleName() == "复制"
    assert item._regions["icon"].isVisible() and item._regions["content"].isHidden()
    qtbot.keyClick(editor, Qt.Key.Key_Right)
    qtbot.keyClick(editor, Qt.Key.Key_Down)
    assert menu._chain.stack[-1].parent_item is menu.item_by_key("more")
    with qtbot.waitSignal(menu.action, timeout=LIMIT_MS) as action:
        qtbot.keyClick(editor, Qt.Key.Key_Return)
    assert action.args == ["plain"]
    assert editor.hasFocus() and editor.selectedText() == "Alpha"
    with pytest.raises(ValueError, match="icon_only"):
        menu.set_items([{"content": "缺少图标", "icon_only": True}])
    assert menu.item_by_key("copy") is item


def test_horizontal_overflow_scrolls_toolbar_without_visible_bar(host, make_menu):
    """超宽时滚轮移动整条菜单，保留同一行和隐藏的滚动条。"""
    menu = make_menu(
        items=[f"操作 {index}" for index in range(8)],
        orientation="horizontal",
        max_width=140,
        disable_animation=True,
    )
    menu.popup(host.mapToGlobal(QPoint(100, 120)), source=host)
    root = menu._chain.stack[0]
    bar = root.scroll.horizontalScrollBar()
    assert bar.maximum() > 0 and not bar.isVisible()
    item = menu.items()[0]
    visible = root.row_rect(item)
    assert visible.isValid()
    point = visible.center()
    wheel = QWheelEvent(
        QPointF(item.mapFromGlobal(point)),
        QPointF(point),
        QPoint(),
        QPoint(0, -120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(item, wheel)
    assert bar.value() > 0


def test_horizontal_root_can_navigate_twelve_nested_submenus(host, make_menu, qtbot):
    """从工具条逐层打开深菜单，叶子操作仍保留编辑器焦点。"""
    editor = _editor(host, qtbot)
    child = {"key": "final", "content": "应用格式"}
    for level in reversed(range(12)):
        child = {"key": f"level-{level}", "content": f"第 {level + 1} 层", "children": [child]}
    menu = make_menu(
        editor,
        [child],
        orientation="horizontal",
        max_width=150,
        disable_animation=True,
    )
    qtbot.keyClick(editor, Qt.Key.Key_F10, Qt.KeyboardModifier.ShiftModifier)
    qtbot.keyClick(editor, Qt.Key.Key_Down)
    for level in range(1, 12):
        item = menu.item_by_key(f"level-{level}")
        side = menu._chain.child_placement(item)[1]
        qtbot.keyClick(editor, Qt.Key.Key_Left if side == "left" else Qt.Key.Key_Right)
    assert len(menu._chain.stack) == 13
    assert all(not window.view.horizontal for window in menu._chain.stack[1:])
    assert all(menu._chain.area.contains(window._body_global()) for window in menu._chain.stack)
    with qtbot.waitSignal(menu.action, timeout=LIMIT_MS) as action:
        qtbot.keyClick(editor, Qt.Key.Key_Return)
    assert action.args == ["final"]
    assert editor.hasFocus() and not menu.is_open()
