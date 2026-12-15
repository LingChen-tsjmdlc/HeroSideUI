"""Listbox 批量装配：样式只下发给新增项，工作量随条目数线性增长。"""

from PySide6.QtWidgets import QLabel

from hero_side_ui import Listbox, ListboxItem, ListboxSection


def _count_calls(monkeypatch, cls, name):
    """包装类方法并返回调用计数字典。

    Args:
        monkeypatch: pytest monkeypatch 夹具。
        cls: 目标类。
        name: 方法名。

    Returns:
        含 ``n`` 键的计数字典。
    """
    original = getattr(cls, name)
    counter = {"n": 0}

    def wrapper(self, *args, **kwargs):
        """累计方法调用并转发参数。

        Args:
            *args: 原方法的位置参数。
            **kwargs: 原方法的关键字参数。

        Returns:
            原方法的返回值。
        """
        counter["n"] += 1
        return original(self, *args, **kwargs)

    monkeypatch.setattr(cls, name, wrapper)
    return counter


class TestBatchWorkIsLinear:
    """验证批量装配调用量随新增项增长。"""

    def test_apply_style_calls_equal_item_count(self, qtbot, monkeypatch):
        """验证每个新增项只应用一次样式。"""
        counter = _count_calls(monkeypatch, ListboxItem, "apply_style")
        lb = Listbox(selection_mode="single")
        qtbot.addWidget(lb)
        for i in range(60):
            lb.add_item(f"项 {i}", key=str(i))
        assert counter["n"] == 60

    def test_single_selection_refreshes_only_changed_rows(self, qtbot, monkeypatch):
        """选区更新只刷新旧项和新项，重复键仍同步所有对应实例。"""
        lb = Listbox(selection_mode="single", disable_animation=True)
        qtbot.addWidget(lb)
        for i in range(60):
            lb.add_item(str(i), key=str(i))
        duplicate = lb.add_item("重复", key="1")
        lb._on_item_activated("0")
        counter = _count_calls(monkeypatch, ListboxItem, "set_selected")
        lb._on_item_activated("1")
        assert counter["n"] == 3
        assert not lb.item_by_key("0").is_selected()
        assert lb.item_by_key("1").is_selected() and duplicate.is_selected()
        counter["n"] = 0
        lb._on_item_activated("2")
        assert counter["n"] == 3 and not duplicate.is_selected()
        counter["n"] = 0
        lb.set_selected_keys({"3"})
        assert counter["n"] == 2
        lb.item_by_key("4").set_selected(True)
        lb.set_selected_keys({"3"})
        assert not lb.item_by_key("4").is_selected()

    def test_doubling_items_doubles_calls(self, qtbot, monkeypatch):
        """验证条目数翻倍时调用数线性增长。"""
        counter = _count_calls(monkeypatch, ListboxItem, "apply_style")
        small = Listbox()
        qtbot.addWidget(small)
        for i in range(20):
            small.add_item(f"项 {i}", key=str(i))
        small_calls = counter["n"]
        counter["n"] = 0
        large = Listbox()
        qtbot.addWidget(large)
        for i in range(40):
            large.add_item(f"项 {i}", key=str(i))
        assert counter["n"] == small_calls * 2

    def test_add_item_does_not_rebuild_empty_widget(self, qtbot, monkeypatch):
        """验证追加条目不会重建空态控件。"""
        lb = Listbox()
        qtbot.addWidget(lb)
        counter = _count_calls(monkeypatch, Listbox, "_rebuild_empty_widget")
        for i in range(30):
            lb.add_item(f"项 {i}", key=str(i))
        assert counter["n"] == 0

    def test_add_section_styles_only_new_section(self, qtbot, monkeypatch):
        """验证追加分组只给新分组应用样式。"""
        lb = Listbox()
        qtbot.addWidget(lb)
        for i in range(10):
            lb.add_item(f"项 {i}", key=str(i))
        counter = _count_calls(monkeypatch, ListboxItem, "apply_style")
        section = ListboxSection("组")
        section.add_item("甲", key="a")
        section.add_item("乙", key="b")
        lb.add_section(section)
        assert counter["n"] == 2


class TestBatchStyleMatchesFullPropagation:
    """检查增量和全量样式传播的显示一致性。"""

    def _build(self, qtbot, *, full_propagate: bool) -> Listbox:
        """构造指定样式传播方式的对照列表。

        Args:
            qtbot: Qt 测试夹具。
            full_propagate: 是否在追加条目后全量传播样式。

        Returns:
            用于对照的列表。
        """
        lb = Listbox(
            variant="flat",
            color="primary",
            size="lg",
            radius="lg",
            selection_mode="multiple",
            theme="dark",
            selected_keys=["1"],
            disabled_keys=["2"],
        )
        qtbot.addWidget(lb)
        for i in range(6):
            lb.add_item(f"素材 {i}", key=str(i), description="说明" if i % 2 else "")
        if full_propagate:
            lb._propagate_style()
        return lb

    def test_item_attributes_match(self, qtbot):
        """验证两个列表的条目样式属性一致。"""
        fast = self._build(qtbot, full_propagate=False)
        full = self._build(qtbot, full_propagate=True)
        fields = ("_variant", "_color", "_size", "_radius", "_theme", "_selectable")
        for a, b in zip(fast.items(), full.items(), strict=True):
            assert [getattr(a, f) for f in fields] == [getattr(b, f) for f in fields]

    def test_rendering_matches(self, qtbot):
        """比较两个列表绘制的像素。"""
        fast = self._build(qtbot, full_propagate=False)
        full = self._build(qtbot, full_propagate=True)
        for lb in (fast, full):
            lb.resize(320, 420)
            lb.show()
            qtbot.waitExposed(lb)
        assert fast.grab().toImage() == full.grab().toImage()

    def test_selected_and_disabled_state_kept(self, qtbot):
        """验证批量装配保留选中与禁用状态。"""
        lb = self._build(qtbot, full_propagate=False)
        assert lb.selected_keys() == {"1"}
        assert lb.item_by_key("1").is_selected() is True
        assert lb.item_by_key("2").is_disabled() is True


class TestBatchSectionAndEmpty:
    """检查分组追加和空态切换。"""

    def test_item_added_to_attached_section_inherits_style(self, qtbot):
        """验证向现有分组追加条目会继承样式。"""
        lb = Listbox(variant="light", color="success", size="sm", theme="dark")
        qtbot.addWidget(lb)
        section = lb.add_section("组")
        late = section.add_item("后加", key="late")
        assert (late._variant, late._color, late._size, late._theme) == (
            "light",
            "success",
            "sm",
            "dark",
        )

    def test_empty_widget_hidden_after_first_add(self, qtbot):
        """验证加入首项时隐藏空态。"""
        lb = Listbox()
        qtbot.addWidget(lb)
        lb.set_empty_visible(True)
        lb.add_item("甲", key="a")
        assert lb._empty_widget.isHidden() is True

    def test_clear_restores_empty_state(self, qtbot):
        """验证清空列表时恢复空态。"""
        lb = Listbox()
        qtbot.addWidget(lb)
        lb.add_item("甲", key="a")
        lb.clear()
        assert lb._empty_widget.isHidden() is False

    def test_set_variant_still_restyles_every_item(self, qtbot):
        """验证切换变体仍更新已有条目。"""
        lb = Listbox()
        qtbot.addWidget(lb)
        for i in range(5):
            lb.add_item(f"项 {i}", key=str(i))
        lb.set_variant("faded")
        assert all(it._variant == "faded" for it in lb.items())


class TestLazySubWidgets:
    """检查列表项附件按使用情况创建。"""

    def test_plain_item_has_only_title_text(self, qtbot):
        """验证普通行只创建标题文字。"""
        from hero_side_ui.components.text import Text

        it = ListboxItem("甲", key="a")
        qtbot.addWidget(it)
        assert len(it.findChildren(Text)) == 1
        assert it._desc_label is None and it._shortcut_label is None
        assert it._start_label is None and it._end_label is None and it._check_slot is None

    def test_description_and_shortcut_created_on_demand(self, qtbot):
        """验证描述和快捷键按需创建。"""
        it = ListboxItem("甲", key="a")
        qtbot.addWidget(it)
        it.set_description("说明")
        it.set_shortcut("Ctrl+1")
        assert it._desc_label.text() == "说明" and it._shortcut_label.text() == "Ctrl+1"
        it.set_description("")
        it.set_shortcut("")
        assert it._desc_label.isHidden() and it._shortcut_label.isHidden()

    def test_adding_description_keeps_title_and_shortcut_order(self, qtbot):
        """运行时添加描述后，快捷键仍紧跟在标题区之后。"""
        item = ListboxItem("甲", key="a", shortcut="Ctrl+1")
        qtbot.addWidget(item)
        title = item._title_label
        shortcut = item._shortcut_label

        item.set_description("说明")

        layout = item.layout()
        title_group = layout.itemAt(0).layout()
        assert title_group.itemAt(0).widget() is title
        assert title_group.itemAt(1).widget() is item._desc_label
        assert layout.itemAt(1).widget() is shortcut

    def test_check_animation_starts_from_static_selection(self, qtbot):
        """重新开启动画后，已选中的行仍从完整对勾开始擦除。"""
        lb = Listbox(selection_mode="single", disable_animation=True)
        qtbot.addWidget(lb)
        item = lb.add_item("甲", key="a")
        lb.set_selected_keys({"a"})
        assert item.is_selected()
        assert item._check_anim is None

        lb.set_disable_animation(False)
        lb.set_selected_keys(set())
        animation = item._check_anim
        assert animation is not None
        assert animation._anim.startValue() == 1.0
        assert animation._anim.endValue() == 0.0

    def test_icon_slots_created_on_demand(self, qtbot):
        """验证图标槽位按需创建。"""
        it = ListboxItem(
            "甲", key="a", start_content="heroicons--eye-solid", end_content="heroicons--eye-solid"
        )
        qtbot.addWidget(it)
        assert it._start_label is not None and not it._start_label.isHidden()
        assert it._end_label is not None and not it._end_label.isHidden()
        it.set_start_content(None)
        assert it._start_label.isHidden()

    def test_inline_item_reserves_check_space_only_when_selectable(self, qtbot):
        """验证纯文本行的勾选占位随选中模式变化。"""
        lb = Listbox(selection_mode="single")
        qtbot.addWidget(lb)
        it = lb.add_item("甲", key="a", end_content=QLabel("尾"))
        assert it._check_slot is None
        lb.set_hide_selected_icon(False)
        plain = lb.add_item("乙", key="b")
        assert plain._h is None
        assert plain._inline_check_width > 0
        lb.set_selection_mode("none")
        assert plain._inline_check_width == 0

    def test_end_widget_replaces_check_slot(self, qtbot):
        """验证后置控件占据末尾，清除后恢复对勾占位。"""
        lb = Listbox(selection_mode="single")
        qtbot.addWidget(lb)
        it = lb.add_item("甲", key="a")
        assert it._inline_check_width > 0
        tail = QLabel("尾")
        it.set_end_content(tail)
        assert it._check_slot is None
        assert it._inline_check_width == 0
        assert it._h.indexOf(tail) == it._h.count() - 1
        it.set_end_content(None)
        assert it._h.itemAt(it._h.count() - 1).spacerItem() is it._check_slot
