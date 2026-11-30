"""验证菜单滚动关闭策略、最大宽度与横向溢出。"""

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication, QLineEdit, QScrollArea, QVBoxLayout, QWidget
from shiboken6 import delete

from hero_side_ui import Text
from tests._waits import flush, until
from tests.components._context_menu_fixtures import host as host
from tests.components._context_menu_fixtures import make_menu as make_menu
from tests.components._context_menu_fixtures import show_menu


def wheel(widget, *, horizontal=False, pixels=None):
    """发送滚轮或触控板像素滚动事件。

    Args:
        widget: 事件接收控件。
        horizontal: 是否发送横向角度增量。
        pixels: 可选的触控板像素增量。
    """
    local = QPointF(widget.rect().center())
    event = QWheelEvent(
        local,
        QPointF(widget.mapToGlobal(local.toPoint())),
        QPoint() if pixels is None else pixels,
        QPoint(-120, 0) if horizontal else QPoint(0, -120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(widget, event)


@pytest.fixture
def scroller(host):
    """创建包含触发控件的双向可滚动测试区域。

    Args:
        host: 测试宿主控件。

    Returns:
        滚动区域与触发输入框。
    """
    area = QScrollArea(host)
    area.setGeometry(0, 0, 550, 400)
    area.setWidgetResizable(True)
    content = QWidget()
    content.setMinimumSize(1100, 1400)
    layout = QVBoxLayout(content)
    source = QLineEdit("Right click here")
    layout.addWidget(source)
    layout.addStretch()
    area.setWidget(content)
    area.show()
    return area, source


class TestExternalScrolling:
    """验证外部滚动的关闭策略与内部滚动规则。"""

    @pytest.mark.parametrize("close_on_scroll", (True, False))
    @pytest.mark.parametrize("horizontal", (True, False))
    def test_external_wheel_obeys_policy_and_still_reaches_page(
        self, make_menu, host, scroller, qtbot, close_on_scroll, horizontal
    ):
        area, source = scroller
        menu = make_menu(items=["A"], close_on_scroll=close_on_scroll)
        menu.popup(host.mapToGlobal(QPoint(600, 100)), source=source)
        bar = area.horizontalScrollBar() if horizontal else area.verticalScrollBar()
        wheel(area.viewport(), horizontal=horizontal)
        until(qtbot, lambda: bar.value() > 0)
        assert menu.is_open() is not close_on_scroll

    @pytest.mark.parametrize("horizontal", (True, False))
    def test_ancestor_scrollbar_closes_by_default(self, make_menu, host, scroller, horizontal):
        area, source = scroller
        menu = make_menu(items=[dict(content="More", children=["Child"])])
        assert menu.close_on_scroll() is True
        menu.popup(host.mapToGlobal(QPoint(600, 100)), source=source)
        menu._chain.open_child(menu.item_by_key("More"))
        closed = []
        menu.closed.connect(lambda: closed.append(True))
        bar = area.horizontalScrollBar() if horizontal else area.verticalScrollBar()
        bar.setValue(30)
        assert not menu.is_open() and closed == [True]
        assert not menu._chain._scroll_bars

    def test_policy_can_change_while_open_and_listeners_are_released(
        self, make_menu, host, scroller
    ):
        area, source = scroller
        menu = make_menu(items=["A"], close_on_scroll=False)
        menu.popup(host.mapToGlobal(QPoint(600, 100)), source=source)
        rect = menu.menu().window_owner._body_global()
        area.verticalScrollBar().setValue(20)
        assert menu.is_open() and menu.menu().window_owner._body_global() == rect
        menu.set_close_on_scroll(True)
        area.verticalScrollBar().setValue(40)
        assert not menu.is_open()
        menu.popup(host.mapToGlobal(QPoint(600, 100)), source=source)
        delete(menu)
        area.verticalScrollBar().setValue(60)

    def test_internal_wheel_keeps_root_and_closes_descendants(self, make_menu, host, qtbot):
        menu = make_menu(
            max_height=120,
            items=[
                dict(key=str(i), content=f"Row {i}", children=[f"Child {i}"]) for i in range(20)
            ],
        )
        root = show_menu(menu, host)
        menu._chain.open_child(menu.item_by_key("0"))
        wheel(root.scroll.viewport())
        until(qtbot, lambda: root.scroll.verticalScrollBar().value() > 0)
        assert menu.is_open() and menu._chain.stack == [root]
        assert root.scroll.verticalScrollBar().value() > 0


class TestWidthOverflow:
    """验证限宽、截断与每项独立横向滚动。"""

    def test_touchpad_pixels_scroll_precisely_and_clamp_at_the_end(self, make_menu, host):
        menu = make_menu(max_width=260, items=["Long content " * 30])
        show_menu(menu, host)
        row = menu.items()[0]
        wheel(row, pixels=QPoint(0, -7))
        assert row._horizontal_offset == 7
        wheel(row, pixels=QPoint(-11, 0))
        assert row._horizontal_offset == 18
        wheel(row, pixels=QPoint(0, -100000))
        assert row._horizontal_offset == row.horizontal_maximum()
        wheel(row, pixels=QPoint(0, 100000))
        assert row._horizontal_offset == 0

    @pytest.mark.parametrize("overflow", ("scroll", "truncate"))
    @pytest.mark.parametrize("nested", (False, True))
    def test_maximum_width_applies_to_every_level(self, make_menu, host, qtbot, overflow, nested):
        row = dict(key="long", content="Very long title " * 30, description="Description " * 30)
        items = [dict(content="More", children=[row])] if nested else [row]
        menu = make_menu(items=items, min_width=800, max_width=260, overflow=overflow)
        root = show_menu(menu, host)
        if nested:
            menu._chain.open_child(menu.item_by_key("More"))
        window = menu._chain.stack[-1]
        flush(qtbot)
        assert window._body_global().width() == 260
        assert menu._chain.area.contains(window._body_global())
        bar = window.scroll.horizontalScrollBar()
        assert bar.maximum() == 0 and not bar.isVisible()
        row = menu.item_by_key("long")
        assert (row.horizontal_maximum() > 0) == (overflow == "scroll")
        assert window.scroll.verticalScrollBar().maximum() == 0
        texts = menu.item_by_key("long")._regions["content"].findChildren(Text)
        if overflow == "truncate":
            assert all(text.width() < text.sizeHint().width() for text in texts)
        else:
            assert all(text.width() >= text.sizeHint().width() for text in texts)
            assert row._horizontal_offset == 0
            wheel(row)
            assert row._horizontal_offset > 0
            assert menu.is_open() and window in menu._chain.stack
        assert root in menu._chain.stack

    def test_default_scroll_and_live_width_and_overflow_updates(self, make_menu, host, qtbot):
        menu = make_menu(items=[dict(key="long", content="Long content " * 30)], max_width=280)
        assert menu.max_width() == 280 and menu.overflow() == "scroll"
        window = show_menu(menu, host)
        row = menu.item_by_key("long")
        wheel(row)
        assert row._horizontal_offset > 0
        menu.set_overflow("truncate")
        flush(qtbot)
        assert row.horizontal_maximum() == 0 and window.view.width() == 280
        menu.set_max_width(350)
        assert menu.is_open() and window._body_global().width() == 350
        menu.set_overflow("scroll")
        flush(qtbot)
        assert row.horizontal_maximum() > 0
        menu.set_max_width(None)
        flush(qtbot)
        assert window._body_global().width() > 350
        assert menu._chain.area.contains(window._body_global())
        menu.set_overflow("invalid")
        assert menu.overflow() == "scroll"

    def test_horizontal_scroll_closes_children_and_reopening_starts_at_left(
        self, make_menu, host, qtbot
    ):
        menu = make_menu(
            max_width=260,
            items=[dict(content="Very long parent " * 20, key="More", children=["Child"])],
        )
        root = show_menu(menu, host)
        menu._chain.open_child(menu.item_by_key("More"))
        child = menu._chain.stack[-1]
        assert child.side == "right"
        assert child._body_global().left() == root.row_rect(menu.item_by_key("More")).right() + 1
        wheel(menu.item_by_key("More"))
        assert menu.is_open() and menu._chain.stack == [root]
        menu.close()
        show_menu(menu, host)
        assert menu.item_by_key("More")._horizontal_offset == 0

    def test_short_content_needs_no_scrollbar_or_extra_height(self, make_menu, host, qtbot):
        menu = make_menu(items=["A"], max_width=300)
        window = show_menu(menu, host)
        flush(qtbot)
        assert not window.scroll.horizontalScrollBar().isVisible()
        assert window._body_global().height() == window.view.content_size().height()

    def test_custom_controls_are_clipped_in_truncate_and_reachable_in_scroll(
        self, make_menu, host, qtbot
    ):
        edit = QLineEdit("Wide custom control")
        edit.setFixedWidth(600)
        menu = make_menu(
            items=[dict(key="edit", content=edit), dict(key="long", content="Long title " * 80)],
            max_width=250,
            overflow="truncate",
        )
        window = show_menu(menu, host)
        assert window._body_global().width() == 250
        assert window.scroll.horizontalScrollBar().maximum() == 0
        menu.set_overflow("scroll")
        flush(qtbot)
        bar = window.scroll.horizontalScrollBar()
        assert bar.maximum() == 0
        row = menu.item_by_key("edit")
        assert row.horizontal_maximum() > 0
        assert (
            0
            <= edit.mapTo(window.scroll.viewport(), QPoint()).x()
            < window.scroll.viewport().width()
        )
        wheel(row)
        assert row._horizontal_offset > 0
        assert menu.is_open() and edit.isEnabled()

    def test_wheel_scrolls_only_the_hovered_row(self, make_menu, host):
        menu = make_menu(
            max_width=260,
            items=[
                dict(key="a", content="First long row " * 30),
                dict(key="b", content="Second long row " * 30),
                "Short",
            ],
        )
        window = show_menu(menu, host)
        a, b = menu.item_by_key("a"), menu.item_by_key("b")
        wheel(a)
        assert a._horizontal_offset > 0 and b._horizontal_offset == 0
        before = a._horizontal_offset
        wheel(b)
        assert a._horizontal_offset == before and b._horizontal_offset > 0
        assert window.scroll.horizontalScrollBar().maximum() == 0
        assert not window.scroll.horizontalScrollBar().isVisible()

    def test_short_row_wheel_still_scrolls_vertically(self, make_menu, host, qtbot):
        menu = make_menu(
            max_width=260,
            max_height=120,
            items=[dict(key="long", content="Long row " * 40), *[f"Short {i}" for i in range(20)]],
        )
        window = show_menu(menu, host)
        wheel(menu.item_by_key("Short 0"))
        until(qtbot, lambda: window.scroll.verticalScrollBar().value() > 0)
        assert menu.item_by_key("long")._horizontal_offset == 0 and menu.is_open()
