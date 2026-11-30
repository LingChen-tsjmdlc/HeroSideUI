"""验证滚动后鼠标不动时的子菜单悬停展开。"""

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt, QTimer
from PySide6.QtGui import QCursor, QWheelEvent
from PySide6.QtWidgets import QApplication, QLineEdit, QWidget
from shiboken6 import delete

from tests._waits import flush, until
from tests.components._context_menu_fixtures import host as host
from tests.components._context_menu_fixtures import make_menu as make_menu
from tests.components._context_menu_fixtures import show_menu


@pytest.fixture
def cursor(monkeypatch):
    """提供不移动系统指针的测试光标。

    Args:
        monkeypatch: 用于替换光标坐标读取的测试夹具。

    Returns:
        设置模拟全局坐标的函数。
    """
    position = QPoint(-10000, -10000)
    monkeypatch.setattr(QCursor, "pos", lambda: QPoint(position))

    def place(widget):
        """将测试光标定位到目标控件内部。

        Args:
            widget: 需要模拟悬停的控件。

        Returns:
            本次模拟光标的全局坐标。
        """
        nonlocal position
        position = widget.mapToGlobal(QPoint(12, widget.height() // 2))
        return QPoint(position)

    return place


def scrolling_menu(make_menu, host, *, nested=False, rows=None):
    """创建根层或子层可滚动的测试菜单。

    Args:
        make_menu: 自动清理菜单的构造夹具。
        host: 测试宿主。
        nested: 是否在子菜单层构造滚动列表。
        rows: 自定义菜单项；None 表示使用默认嵌套项。

    Returns:
        菜单控制器与当前滚动层窗口。
    """
    if rows is None:
        rows = [
            dict(key=f"row-{i}", content=f"Row {i}", children=[f"Child {i}"]) for i in range(30)
        ]
    menu = make_menu(
        items=[dict(content="Top", children=rows)] if nested else rows,
        max_height=150,
        disable_animation=True,
    )
    show_menu(menu, host)
    if nested:
        menu._chain.open_child(menu.item_by_key("Top"), keyboard=False)
    return menu, menu._chain.stack[-1]


def row_at(window, pos):
    """按全局坐标读取当前可见菜单项。

    Args:
        window: 需要检查的菜单层。
        pos: 测试光标的全局坐标。

    Returns:
        坐标命中的可见菜单项。

    Raises:
        StopIteration: 坐标未命中任何可见菜单项。
    """
    return next(row for row in window.view.items() if window.row_rect(row).contains(pos))


def wheel_at(row, point):
    """在指定全局坐标向菜单行发送滚轮事件。

    Args:
        row: 接收事件的菜单行。
        point: 事件使用的全局坐标。
    """
    event = QWheelEvent(
        QPointF(row.mapFromGlobal(point)),
        QPointF(point),
        QPoint(),
        QPoint(0, -120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(row, event)


@pytest.mark.parametrize("nested", (False, True))
def test_stationary_pointer_opens_the_new_row_after_scrolling(
    make_menu, host, qtbot, cursor, nested
):
    menu, window = scrolling_menu(make_menu, host, nested=nested)
    depth = len(menu._chain.stack)
    first = menu.item_by_key("row-0")
    point = cursor(first)
    menu._chain.open_child(first, keyboard=False)
    window.scroll.verticalScrollBar().setValue(64)
    assert len(menu._chain.stack) == depth
    expected = row_at(window, point)
    assert expected is not first
    until(qtbot, lambda: len(menu._chain.stack) == depth + 1)
    assert QCursor.pos() == point
    assert menu._chain.stack[-1].parent_item is expected
    assert window.view.focus_item() is expected
    assert expected._hover and not first._hover


def test_continuous_scrolling_restarts_hover_delay(make_menu, host, qtbot, cursor):
    menu, window = scrolling_menu(make_menu, host)
    point = cursor(menu.item_by_key("row-0"))
    window.scroll.verticalScrollBar().setValue(10)
    snapshots = []
    timer = QTimer(window)
    timer.setInterval(menu._chain._hover_timer.interval() // 3)

    def step():
        snapshots.append(len(menu._chain.stack))
        bar = window.scroll.verticalScrollBar()
        bar.setValue(bar.value() + 10)
        if len(snapshots) == 5:
            timer.stop()

    timer.timeout.connect(step)
    timer.start()
    until(qtbot, lambda: not timer.isActive())
    assert snapshots == [1] * 5
    expected = row_at(window, point)
    until(qtbot, lambda: len(menu._chain.stack) == 2)
    assert menu._chain.stack[-1].parent_item is expected and QCursor.pos() == point


def test_vertical_wheel_scroll_expands_under_a_stationary_pointer(make_menu, host, qtbot, cursor):
    menu, window = scrolling_menu(make_menu, host)
    point = cursor(menu.item_by_key("row-0"))
    wheel_at(menu.item_by_key("row-0"), point)
    until(qtbot, lambda: window.scroll.verticalScrollBar().value() > 0)
    until(qtbot, lambda: len(menu._chain.stack) == 2)
    assert menu._chain.stack[-1].parent_item is row_at(window, point)
    assert QCursor.pos() == point


def test_horizontal_row_scroll_also_resumes_hover(make_menu, host, qtbot, cursor):
    menu = make_menu(
        items=[dict(key="more", content="A long parent " * 30, children=["Child"])],
        max_width=260,
        disable_animation=True,
    )
    window = show_menu(menu, host)
    row = menu.item_by_key("more")
    point = cursor(row)
    menu._chain.open_child(row, keyboard=False)
    wheel_at(row, point)
    assert row._horizontal_offset > 0 and menu._chain.stack == [window]
    until(qtbot, lambda: len(menu._chain.stack) == 2)
    assert menu._chain.stack[-1].parent_item is row


def test_a_widget_covering_the_row_blocks_hover_resumption(make_menu, host, qtbot, cursor):
    menu, window = scrolling_menu(make_menu, host)
    cursor(menu.item_by_key("row-0"))
    window.scroll.verticalScrollBar().setValue(60)
    overlay = QWidget(window.scroll.viewport())
    overlay.setGeometry(window.scroll.viewport().rect())
    overlay.show()
    until(qtbot, lambda: not menu._chain._hover_timer.isActive())
    assert menu._chain.stack == [window]


def test_pointer_leaving_during_settling_does_not_open_a_child(make_menu, host, qtbot, cursor):
    menu, window = scrolling_menu(make_menu, host)
    cursor(menu.item_by_key("row-0"))
    window.scroll.verticalScrollBar().setValue(60)
    cursor(host)
    until(qtbot, lambda: not menu._chain._hover_timer.isActive())
    assert menu._chain.stack == [window]


@pytest.mark.parametrize("disabled", (False, True))
def test_leaf_or_disabled_row_under_pointer_does_not_open_a_child(
    make_menu, host, qtbot, cursor, disabled
):
    rows = (
        None
        if disabled
        else [
            dict(key="row-0", content="More", children=["Child"]),
            *[f"Leaf {i}" for i in range(30)],
        ]
    )
    menu, window = scrolling_menu(make_menu, host, rows=rows)
    point = cursor(menu.item_by_key("row-0"))
    menu._chain.open_child(menu.item_by_key("row-0"), keyboard=False)
    window.scroll.verticalScrollBar().setValue(64)
    expected = row_at(window, point)
    if disabled:
        menu.set_disabled_keys({expected.key()})
    until(qtbot, lambda: not menu._chain._hover_timer.isActive())
    assert menu._chain.stack == [window]
    if not disabled:
        assert window.view.focus_item() is expected


@pytest.mark.parametrize("operation", ("close", "replace", "delete"))
def test_pending_scroll_hover_is_cancelled_by_session_changes(
    make_menu, host, qtbot, cursor, operation
):
    menu, window = scrolling_menu(make_menu, host)
    cursor(menu.item_by_key("row-0"))
    window.scroll.verticalScrollBar().setValue(60)
    chain = menu._chain
    if operation == "close":
        menu.close()
    elif operation == "replace":
        menu.set_items(["Replacement"])
    else:
        delete(menu)
    assert chain._pending is None
    flush(qtbot)
    if operation != "delete":
        chain._open_pending()
        assert len(chain.stack) == (1 if operation == "replace" else 0)


def test_keyboard_scrolling_cancels_pointer_hover_without_stealing_focus(
    make_menu, host, qtbot, cursor
):
    menu, window = scrolling_menu(make_menu, host)
    cursor(menu.item_by_key("row-0"))
    flush(qtbot)
    window.scroll.verticalScrollBar().setValue(40)
    qtbot.keyClick(window.view, Qt.Key.Key_End)
    flush(qtbot)
    assert window.view.focus_item() is menu.item_by_key("row-29")
    assert not menu._chain._hover_timer.isActive()
    menu._chain._open_pending()
    assert menu._chain.stack == [window]


def test_scrolling_with_child_focused_preserves_the_new_scroll_position(
    make_menu, host, qtbot, cursor
):
    menu, window = scrolling_menu(make_menu, host)
    cursor(menu.item_by_key("row-0"))
    menu._chain.open_child(menu.item_by_key("row-0"), keyboard=True)
    window.scroll.verticalScrollBar().setValue(64)
    assert menu._chain.stack == [window]
    assert window.scroll.verticalScrollBar().value() == 64
    assert window.view.hasFocus()


def test_tab_into_a_control_cancels_scroll_hover(make_menu, host, qtbot, cursor):
    edit = QLineEdit()
    rows = [dict(key=f"row-{i}", content=f"Row {i}", children=[f"Child {i}"]) for i in range(30)]
    menu, window = scrolling_menu(make_menu, host, rows=[*rows, dict(key="edit", content=edit)])
    cursor(menu.item_by_key("row-0"))
    window.scroll.verticalScrollBar().setValue(40)
    qtbot.keyClick(window.view, Qt.Key.Key_Tab)
    flush(qtbot)
    assert edit.hasFocus()
    assert not menu._chain._hover_timer.isActive()
    menu._chain._open_pending()
    assert menu._chain.stack == [window]
