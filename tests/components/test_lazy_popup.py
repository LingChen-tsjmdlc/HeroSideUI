"""字段和菜单的弹层按需构建测试。"""

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget

from hero_side_ui import Autocomplete, ListboxItem, ScrollShadow, Select

ITEMS = [{"key": str(i), "label": f"素材 {i}"} for i in range(12)]


def test_narrow_popup_keeps_left_edge_and_selected_row_visible(qtbot, cls):
    """窄弹层压缩长文案，重开后只滚动纵轴。"""
    label = "环境_废弃信号塔_夜间_雨水积水面反光_最终交付版"
    items = [*ITEMS, {"key": "long", "label": label, "shortcut": "Ctrl+Shift+F12"}]
    selection = (
        {"default_selected_keys": ["long"]}
        if cls is Select
        else {"default_selected_key": "long", "default_filter": lambda *_: True}
    )
    host = QWidget()
    qtbot.addWidget(host)
    host.resize(500, 420)
    layout = QVBoxLayout(host)
    field = cls(items=items, disable_animation=True, **selection)
    layout.addWidget(field)
    layout.addStretch()
    field.setFixedWidth(122)
    host.show()

    for _ in range(2):
        field.open()
        qtbot.waitUntil(field.is_open)
        scroll = field._scroll
        item = field.item_by_key("long")
        viewport = scroll.viewport()
        assert scroll.horizontalScrollBar().maximum() == 0
        vertical = scroll.verticalScrollBar()
        qtbot.waitUntil(lambda vertical=vertical: vertical.value() > 0)
        position = item.mapTo(viewport, QPoint())
        assert position.x() >= 0 and position.x() + item.width() <= viewport.width()
        assert position.y() >= 0 and position.y() + item.height() <= viewport.height()
        assert item.title() == label
        assert 0 < item._title_label.width() < item._title_label.sizeHint().width()
        assert item._shortcut_label.isHidden()
        field.close()
        vertical.setValue(0)

    field.setFixedWidth(380)
    field.open()
    qtbot.waitUntil(lambda: not item._shortcut_label.isHidden())
    field.close()


def test_select_trigger_elision_does_not_follow_text_cursor(qtbot):
    """只读触发器保留完整值，改变光标位置不会改变显示内容。"""
    label = "环境_废弃信号塔_夜间_雨水积水面反光_最终交付版"
    field = Select(items=[("long", label)], default_selected_keys=["long"], size="sm")
    qtbot.addWidget(field)
    field.setFixedWidth(122)
    field.show()
    edit = field._input.line_edit
    assert edit.fontMetrics().horizontalAdvance(label) > edit.width()
    edit.setCursorPosition(0)
    at_start = edit.grab().toImage()
    edit.end(False)
    assert edit.text() == label
    assert edit.grab().toImage() == at_start


def test_scrolling_trigger_refreshes_after_text_and_selection_change(qtbot, cls):
    """带阴影的容器会复用触发器绘制，子控件修改后必须重画。"""
    pane = ScrollShadow(visibility="both")
    qtbot.addWidget(pane)
    options = [("short", "AAA"), ("long", "WWWWWW")]
    if cls is Select:
        field = cls(items=options, default_selected_keys=["short"])
    else:
        field = cls(items=options, default_selected_key="short", menu_trigger="manual")
    field._input.line_edit.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    pane.add_widget(field)
    pane.resize(280, 180)
    pane.show()

    effect = field._input.graphicsEffect()
    assert effect is not None
    field.grab()
    before = field.grab().toImage()
    field.set_selected_key("long")
    assert field._input.line_edit.text() == "WWWWWW"
    qtbot.waitUntil(lambda: field.grab().toImage() != before)
    current = field.grab().toImage()

    # Compare the ink geometry; alpha compositing can round edge colors
    # by one unit when the same text is drawn through a transparent pixmap.
    effect.setEnabled(False)
    direct = field.grab().toImage()
    assert current.size() == direct.size()
    for y in range(current.height()):
        for x in range(current.width()):
            cached = current.pixelColor(x, y).getRgb()
            expected = direct.pixelColor(x, y).getRgb()
            assert max(abs(a - b) for a, b in zip(cached, expected, strict=True)) <= 1

    effect.setEnabled(True)
    field.set_theme("dark")
    assert field._input.graphicsEffect() is effect
    field.set_is_disabled(True)
    assert field._input.graphicsEffect().opacity() == 0.5
    field.set_is_disabled(False)
    assert type(field._input.graphicsEffect()) is type(effect)


@pytest.fixture(params=[Select, Autocomplete])
def cls(request):
    """提供当前参数化的字段类。

    Returns:
        当前字段类。
    """
    return request.param


class TestClosedStateIsLight:
    """检查字段闭合时的状态操作。"""

    def test_construct_does_not_build_popup(self, qtbot, cls):
        """验证构造时不创建弹层。"""
        w = cls(label="x", items=ITEMS)
        qtbot.addWidget(w)
        assert w._popup_built is False

    def test_setters_and_data_api_keep_popup_closed(self, qtbot, cls):
        """验证闭合时设置数据和样式无需创建弹层。"""
        w = cls(label="x", items=ITEMS)
        qtbot.addWidget(w)
        w.set_size("lg")
        w.set_color("primary")
        w.set_theme("dark")
        w.set_disabled_keys({"1"})
        w.set_empty_content("无")
        w.set_items(ITEMS[:5])
        assert w._popup_built is False

    def test_trigger_text_readable_without_popup(self, qtbot):
        """验证无需打开弹层即可读取初始显示值。"""
        sel = Select(items=ITEMS, default_selected_keys=["3"])
        qtbot.addWidget(sel)
        assert sel._input.text() == "素材 3"
        assert sel._popup_built is False
        ac = Autocomplete(items=ITEMS, default_selected_key="4")
        qtbot.addWidget(ac)
        assert ac.input_value() == "素材 4" and ac._popup_built is False

    def test_selection_change_while_closed_updates_text(self, qtbot):
        """验证闭合时更新选中项会刷新触发器。"""
        sel = Select(items=ITEMS)
        qtbot.addWidget(sel)
        got = []
        sel.selection_changed.connect(got.append)
        sel.set_selected_keys({"2"})
        assert sel._input.text() == "素材 2" and got == ["2"] and sel._popup_built is False


class TestMaterializeOnAccess:
    """检查首次访问时创建弹层和条目。"""

    def test_items_access_materializes_once_with_stable_objects(self, qtbot, cls):
        """验证访问条目创建弹层，并返回稳定实例。"""
        w = cls(label="x", items=ITEMS)
        qtbot.addWidget(w)
        first = w.items()
        assert len(first) == 12 and w._popup_built is True
        assert w.items()[0] is first[0] and w.item_by_key("5") is first[5]

    def test_open_materializes_and_reopen_reuses(self, qtbot):
        """验证首次打开与后续重开的弹层身份。"""
        sel = Select(items=ITEMS)
        qtbot.addWidget(sel)
        sel.open()
        built = sel._popup_parts
        sel.close()
        sel.open()
        assert sel._popup_parts is built

    def test_selection_and_disabled_applied_on_materialize(self, qtbot):
        """验证创建弹层时同步选中和禁用状态。"""
        sel = Select(items=ITEMS, default_selected_keys=["1"], disabled_keys=["2"])
        qtbot.addWidget(sel)
        assert sel.item_by_key("1").is_selected() is True
        assert sel.item_by_key("2").is_disabled() is True

    def test_setters_before_materialize_reach_listbox(self, qtbot, cls):
        """验证闭合时设置的样式进入新建列表。"""
        w = cls(label="x", items=ITEMS)
        qtbot.addWidget(w)
        w.set_size("lg")
        w.set_color("primary")
        assert w._listbox._size == "lg"
        assert w._listbox.item_by_key("0")._size == "lg"

    def test_caller_supplied_item_keeps_identity(self, qtbot, cls):
        """验证调用方传入的列表项保留身份。"""
        mine = ListboxItem("自带", key="mine")
        w = cls(label="x", items=[mine, *ITEMS])
        qtbot.addWidget(w)
        assert w.item_by_key("mine") is mine

    def test_set_items_after_materialize_rebuilds(self, qtbot, cls):
        """验证创建弹层后仍可替换列表数据。"""
        w = cls(label="x", items=ITEMS)
        qtbot.addWidget(w)
        w.items()
        w.set_items(ITEMS[:3])
        assert len(w.items()) == 3

    def test_reusing_an_item_does_not_delete_it_after_update(self, qtbot, cls):
        """替换数据后保留再次传入的项及其子控件。"""
        from PySide6.QtCore import QCoreApplication, QEvent

        mine = ListboxItem("保留", key="mine")
        w = cls(items=[mine, *ITEMS])
        qtbot.addWidget(w)
        assert w.item_by_key("mine") is mine

        w.set_items([*ITEMS[:2], mine])
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

        assert w.items()[-1] is mine
        assert mine.parentWidget() is not None

    def test_autocomplete_filter_applies_on_materialize(self, qtbot):
        """验证首次创建列表时应用当前过滤词。"""
        ac = Autocomplete(items=ITEMS, default_input_value="素材 1")
        qtbot.addWidget(ac)
        hidden = [it for it in ac.items() if it.isHidden()]
        assert 0 < len(hidden) < 12


class TestDropdownLazy:
    """检查 Dropdown 按需构建后的公共行为。"""

    def _make(self, qtbot, **kw):
        """构造带测试数据和单项配色的菜单。

        Args:
            qtbot: Qt 测试夹具。
            **kw: 传给菜单的配置。

        Returns:
            本次测试使用的菜单。
        """
        from hero_side_ui import Dropdown

        dd = Dropdown(items=[*ITEMS, {"key": "red", "label": "红", "color": "danger"}], **kw)
        qtbot.addWidget(dd)
        return dd

    def test_construct_keeps_popup_closed(self, qtbot):
        """验证构造菜单不创建浮层。"""
        dd = self._make(qtbot)
        assert dd._popup_built is False

    def test_setters_before_open_reach_listbox(self, qtbot):
        """验证打开前更新的样式进入新建浮层。"""
        dd = self._make(qtbot)
        dd.set_size("lg")
        dd.set_color("primary")
        dd.set_empty_content("无")
        dd.set_shadow("lg")
        dd.set_backdrop("opaque")
        assert dd._popup_built is False
        assert dd._listbox._size == "lg" and dd._listbox._color == "primary"
        assert dd._shadow == "lg" and dd._backdrop == "opaque"

    def test_per_item_color_applies_after_materialize(self, qtbot):
        """验证单项配色在创建时应用。"""
        dd = self._make(qtbot)
        assert dd.item_by_key("red")._color == "danger"

    def test_selection_while_closed_emits_signal_and_applies_later(self, qtbot):
        """验证闭合时选择信号及后续列表同步。"""
        dd = self._make(qtbot, selection_mode="single")
        got = []
        dd.selection_changed.connect(got.append)
        dd.set_selected_keys({"3"})
        assert got == ["3"] and dd._popup_built is False
        assert dd.selected_keys() == {"3"}
        assert dd.item_by_key("3").is_selected() is True

    def test_open_then_reopen_reuses_popup(self, qtbot):
        """验证下拉菜单重开复用弹层。"""
        dd = self._make(qtbot)
        dd.open()
        built = dd._popup_parts
        dd.close()
        dd.open()
        assert dd._popup_parts is built

    def test_add_item_materializes_and_returns_real_item(self, qtbot):
        """验证追加条目时返回真实的列表项。"""
        dd = self._make(qtbot)
        it = dd.add_item("新增", key="n")
        assert it.key() == "n" and dd._popup_built is True
        assert dd.item_by_key("0") is not None

    def test_set_trigger_before_build_attaches_new_trigger(self, qtbot):
        """验证创建浮层前可以替换触发器。"""
        from PySide6.QtWidgets import QPushButton

        dd = self._make(qtbot)
        mine = QPushButton("自定义")
        dd.set_trigger(mine)
        dd.open()
        assert dd.trigger_widget() is mine
        assert dd._popover._trigger is mine
