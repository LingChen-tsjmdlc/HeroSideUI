"""验证横排工具条示例真实编辑文档并展示各菜单项区域。"""

import runpy
import sys
from itertools import pairwise
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QKeySequence, QTextCursor, QTextListFormat, QWheelEvent
from PySide6.QtWidgets import QApplication
from pyside_iconify.network import client as iconify_network

from hero_side_ui import Button, Switch, Textarea
from tests._waits import LIMIT_MS, flush, until
from tests.components._context_menu_fixtures import click_visible_item


@pytest.fixture
def context_menu_demo(qtbot, monkeypatch):
    """显示由夹具负责清理的 ContextMenu 示例。

    Args:
        qtbot: Qt 交互夹具。
        monkeypatch: 隔离示例导入路径和图标加载客户端。

    Yields:
        已完成布局的示例窗口。
    """
    path = Path(__file__).resolve().parents[2] / "examples" / "context_menu" / "demo.py"
    icon_client = iconify_network.IconifyClient(offline=True)
    monkeypatch.setattr(iconify_network, "default_client", lambda: icon_client)
    with monkeypatch.context() as import_scope:
        import_scope.setattr(sys, "path", sys.path.copy())
        demo = runpy.run_path(str(path), run_name="context_menu_demo")["ContextMenuDemo"]()
    qtbot.addWidget(demo)
    demo.show()
    qtbot.waitExposed(demo, timeout=LIMIT_MS)
    flush(qtbot)
    yield demo
    demo.close()
    flush(qtbot)


def _char_style(edit, position):
    """读取指定字符的粗体、斜体和下划线状态。

    Args:
        edit: 持有文本的编辑器。
        position: 指定字符在文档中的起始位置。

    Returns:
        三个布尔值，顺序为粗体、斜体、下划线。
    """
    cursor = QTextCursor(edit.document())
    cursor.setPosition(position + 1)
    style = cursor.charFormat()
    return style.fontWeight() >= QFont.Weight.Bold, style.fontItalic(), style.fontUnderline()


def _select_text(window, qtbot):
    """通过键盘划选示例中的文字并等待工具条弹出。

    Args:
        window: ContextMenu 示例窗口。
        qtbot: Qt 交互夹具。

    Returns:
        当前编辑器与格式菜单。
    """
    editor = window.findChild(Textarea, "富文本格式工具条")
    menu = next(current for current in window.menus if current.item_by_key("bold"))
    edit = editor.text_edit
    window.activateWindow()
    edit.setFocus()
    until(qtbot, edit.hasFocus)
    cursor = edit.textCursor()
    cursor.setPosition(0)
    edit.setTextCursor(cursor)
    assert not menu.is_open()
    with qtbot.waitSignal(menu.opened, timeout=LIMIT_MS):
        for _ in range(5):
            qtbot.keyClick(edit, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
    return edit, menu


def _roll(widget, pixels):
    """对菜单视口内边距发送滚轮事件。

    Args:
        widget: 菜单滚动视口。
        pixels: 有符号的滚动像素数。
    """
    point = QPoint(1, 1)
    event = QWheelEvent(
        QPointF(point),
        QPointF(widget.mapToGlobal(point)),
        QPoint(0, pixels),
        QPoint(),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(widget, event)


def _click_path(qtbot, menu, *keys):
    """沿菜单路径逐项点击。

    Args:
        qtbot: Qt 交互夹具。
        menu: 当前打开的格式菜单。
        *keys: 从根入口到目标项依次经过的键。
    """
    for key in keys:
        click_visible_item(qtbot, menu, key)


def test_rich_text_toolbar_formats_only_the_selection(qtbot, context_menu_demo):
    """纯图标可连续切换字符格式，且焦点与选区保持不动。"""
    edit, menu = _select_text(context_menu_demo, qtbot)
    original = edit.toPlainText()
    for key, label in (("bold", "加粗"), ("italic", "斜体"), ("underline", "下划线")):
        item = menu.item_by_key(key)
        assert item.accessibleName() == item.toolTip() == label
        assert item._regions["icon"].isVisible() and item._regions["content"].isHidden()
        click_visible_item(qtbot, menu, key)

    assert menu.selected_keys() == {"bold", "italic", "underline"}
    assert _char_style(edit, 0) == _char_style(edit, 4) == (True, True, True)
    assert _char_style(edit, 5) == (False, False, False)
    assert edit.toPlainText() == original
    assert edit.textCursor().selectedText() == original[:5]
    assert edit.hasFocus() and menu.is_open()

    click_visible_item(qtbot, menu, "bold")
    assert _char_style(edit, 0) == (False, True, True)
    assert menu.selected_keys() == {"italic", "underline"}
    qtbot.keySequence(edit, QKeySequence(QKeySequence.StandardKey.SelectAll))
    assert menu.selected_keys() == set()
    click_visible_item(qtbot, menu, "italic")
    assert _char_style(edit, 0) == (False, True, True)
    assert _char_style(edit, original.index("也")) == (False, True, False)
    assert menu.selected_keys() == {"italic"}


def test_demo_scrolls_to_last_icon(qtbot, context_menu_demo):
    """宽度开关打开后，滚轮可以触达末项并保留选区。"""
    compact = context_menu_demo.findChild(Switch, "限制格式工具条宽度")
    qtbot.mouseClick(compact, Qt.MouseButton.LeftButton)
    assert compact.is_selected()
    edit, menu = _select_text(context_menu_demo, qtbot)
    root = menu._chain.stack[0]
    bar = root.scroll.horizontalScrollBar()
    assert root._body_global().width() <= 280
    assert bar.maximum() > 0 and not bar.isVisible()
    copy = menu.item_by_key("copy-selection")
    assert not root.row_rect(copy).isValid()
    _roll(root.scroll.viewport(), -bar.maximum())
    assert bar.value() == bar.maximum() and root.row_rect(copy).isValid()
    assert edit.hasFocus() and edit.textCursor().hasSelection()
    _roll(root.scroll.viewport(), bar.maximum())
    assert bar.value() == 0


def test_demo_applies_nested_character_and_paragraph_formats(qtbot, context_menu_demo):
    """逐级展开后，菜单指令确实修改选区字符与所属段落。"""
    edit, menu = _select_text(context_menu_demo, qtbot)
    _click_path(qtbot, menu, "list-style", "list-bullets")
    block = edit.document().begin()
    assert block.textList().format().style() == QTextListFormat.Style.ListDisc
    _click_path(qtbot, menu, "list-style", "list-none")
    assert block.textList() is None

    _click_path(qtbot, menu, "text-color", "color-families", "color-blue", "color-blue-dark")
    assert len(menu._chain.stack) == 5
    _click_path(qtbot, menu, "color-indigo")
    cursor = QTextCursor(edit.document())
    cursor.setPosition(1)
    assert cursor.charFormat().foreground().color() == QColor("#756CEF")
    assert edit.hasFocus() and edit.textCursor().selectedText() == "这段文字可"
    assert menu.is_open()

    for depth in (4, 3, 2):
        qtbot.keyClick(edit, Qt.Key.Key_Escape)
        assert len(menu._chain.stack) == depth
    _click_path(qtbot, menu, "text-color", "color-default")
    assert cursor.charFormat().foreground().style() == Qt.BrushStyle.NoBrush
    _click_path(qtbot, menu, "alignment", "align-center")
    _click_path(qtbot, menu, "indentation", "indent-two")
    assert block.blockFormat().alignment() == Qt.AlignmentFlag.AlignHCenter
    assert block.blockFormat().indent() == 2

    _click_path(qtbot, menu, "strike", "inline-code")
    assert cursor.charFormat().fontStrikeOut() and cursor.charFormat().fontFixedPitch()
    _click_path(qtbot, menu, "clear-characters")
    assert not cursor.charFormat().fontStrikeOut() and not cursor.charFormat().fontFixedPitch()
    assert block.blockFormat().indent() == 2


def test_demo_compares_compact_and_fully_populated_items(qtbot, context_menu_demo):
    """在一个横排菜单中展示五个区域及其相对占用宽度。"""
    window = context_menu_demo
    trigger = next(
        button for button in window.findChildren(Button) if button.text() == "对照纯图标与五区域"
    )
    menu = next(current for current in window.menus if current.item_by_key("all-regions"))
    with qtbot.waitSignal(menu.opened, timeout=LIMIT_MS):
        qtbot.mouseClick(trigger, Qt.MouseButton.LeftButton)
    compact, full = menu.items()
    cells = [
        full._regions[name]
        for name in ("icon", "start_widget", "content", "end_widget", "shortcut")
    ]
    assert all(cell.isVisible() for cell in cells)
    assert all(left.geometry().right() < right.x() for left, right in pairwise(cells))
    assert compact.x() < full.x() and compact.y() == full.y()
    assert full.width() > compact.width()
