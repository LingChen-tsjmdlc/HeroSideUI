"""验证树的数据、界面交互、状态和生命周期。"""

import pytest
from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt
from PySide6.QtGui import QContextMenuEvent, QKeySequence
from PySide6.QtWidgets import QApplication, QProxyStyle, QStyle, QVBoxLayout, QWidget
from shiboken6 import delete

from hero_side_ui import Button, Chip, ContextMenu, HeroSideUIProvider, Tree, TreeItem
from tests._waits import flush, until

LEFT = Qt.MouseButton.LeftButton
CTRL = Qt.KeyboardModifier.ControlModifier
SHIFT = Qt.KeyboardModifier.ShiftModifier
KEY = Qt.Key


def sample():
    """返回带禁用分支、分类项和多层子项的样例。"""
    return [
        TreeItem(
            "Source",
            "src",
            (
                TreeItem("Alpha", "a"),
                TreeItem("Blocked", "blocked", (TreeItem("Locked", "locked"),), is_disabled=True),
                TreeItem("Beta", "b"),
                TreeItem("Nested", "nested", (TreeItem("Gamma", "c"),), is_selectable=False),
            ),
        ),
        TreeItem("README", "readme"),
    ]


@pytest.fixture
def make_tree(qtbot):
    """创建已显示且由测试夹具管理的树。"""
    HeroSideUIProvider.setup(filter_libpng_warnings=False)
    windows = []

    def build(items=None, **options):
        """使用指定节点和选项创建窗口内的树。"""
        window = QWidget()
        windows.append(window)
        window.resize(430, 460)
        qtbot.addWidget(window)
        layout = QVBoxLayout(window)
        layout.addWidget(Button("前一个"))
        tree = Tree(sample() if items is None else items, **options)
        layout.addWidget(tree)
        layout.addWidget(Button("后一个"))
        window.show()
        window.activateWindow()
        flush(qtbot)
        return tree

    yield build
    HeroSideUIProvider.teardown()
    flush(qtbot)


def row(tree, key):
    """取指定节点的实际输入控件。"""
    return tree._views[key].row


@pytest.mark.parametrize("items", [[], [TreeItem("节点", "node")]])
def test_default_height_fills_parent_layout(make_tree, qtbot, items):
    """空树和短树均吸收父布局的额外高度。"""
    tree = make_tree(items)
    window = tree.window()
    old_height = tree.height()
    assert old_height > tree.sizeHint().height()
    window.resize(window.width(), window.height() + 100)
    until(qtbot, lambda: tree.height() == old_height + 100)
    assert tree._scroll.height() == tree.height()


def test_faded_selection_indicator_is_opt_in(make_tree):
    """默认选中行用 faded 样式，行尾勾和复选框数据各自独立。"""
    tree = make_tree(show_checkboxes=True, default_selected_keys={"src"})
    entry = row(tree, "src")
    assert entry._variant == "faded"
    assert entry.is_selected() and entry._check_slot.isHidden()
    assert not entry.checkbox.isChecked()
    tree.set_appearance(hide_selected_icon=False)
    assert entry._check_slot.isVisible() and not entry.checkbox.isChecked()


def test_empty_branch_rotates_without_adding_a_row(make_tree, qtbot):
    """空分支的展开状态和箭头可正常开合，同级行位置保持不变。"""
    tree = make_tree([TreeItem("空目录", "folder", is_branch=True), TreeItem("文件", "file")])
    viewport = tree._scroll.viewport()
    following_position = row(tree, "file").mapTo(viewport, QPoint())
    arrow = row(tree, "folder").disclosure
    qtbot.mouseClick(arrow, LEFT)
    assert tree.expanded_keys() == {"folder"}
    assert arrow._angle_anim_runner is not None
    until(qtbot, lambda: arrow.angle() == 90)
    assert tree.visible_keys() == ("folder", "file")
    assert tree._views["folder"].wrapper is None
    assert row(tree, "file").mapTo(viewport, QPoint()) == following_position
    qtbot.keyClick(row(tree, "folder"), KEY.Key_Left)
    assert not tree.expanded_keys()
    until(qtbot, lambda: arrow.angle() == 0)
    assert row(tree, "file").mapTo(viewport, QPoint()) == following_position


@pytest.mark.parametrize(
    "empty_item", ["自定义空态", lambda: Chip("自定义空态")], ids=["text", "widget"]
)
def test_empty_item_can_render_custom_content(make_tree, empty_item):
    """自定义空态只在没有实际子项且展开时显示。"""
    tree = make_tree([TreeItem("目录", "folder", empty_item=empty_item)], disable_animation=True)
    assert not tree._views["folder"].empty_widget.isVisible()
    assert tree.set_item_expanded("folder", True)
    placeholder = tree._views["folder"].empty_widget
    assert placeholder.isVisible() and placeholder.text() == "自定义空态"
    assert tree.visible_keys() == ("folder",) and not tree.item_by_key("folder").children

    tree.add_item(TreeItem("文件", "file"), parent_key="folder")
    assert tree.visible_keys() == ("folder", "file")
    assert tree._views["folder"].empty_widget is None
    tree.remove_item("file")
    assert tree._views["folder"].empty_widget.isVisible()
    assert tree.set_item_expanded("folder", False)
    assert not tree._views["folder"].empty_widget.isVisible()


def test_node_icon_uses_same_rendered_foreground_as_title(make_tree, qtbot):
    """节点图标随行标题切换主题色和选中色。"""
    tree = make_tree(
        [TreeItem("节点", "node", icon="heroicons--information-circle-solid")],
        theme="dark",
        variant="solid",
        color="primary",
        disable_animation=True,
    )
    entry = row(tree, "node")
    entry.clearFocus()
    QApplication.sendEvent(entry, QEvent(QEvent.Type.Leave))
    colors = []
    for theme, selection in (("dark", ()), ("light", ()), ("light", "node")):
        tree.set_theme(theme)
        tree.set_selected_keys(selection)
        flush(qtbot)
        expected = entry.foreground_color()
        colors.append(expected)
        image = entry.node_icon.grab().toImage()
        assert any(
            image.pixelColor(x, y) == expected
            for x in range(image.width())
            for y in range(image.height())
        )
    assert len({color.name() for color in colors}) == 3


@pytest.mark.parametrize(
    "options, initial", [({}, "none"), ({"show_scroll_shadow": True}, "bottom")]
)
def test_scroll_shadow_is_independent_of_height_limit_and_scrollbar(make_tree, options, initial):
    """高度受限时照常滚动，渐变按选项单独启用。"""
    items = [TreeItem(f"节点 {index}", f"node-{index}") for index in range(20)]
    tree = make_tree(items, max_height=150, **options)
    scroll = tree._scroll
    bar = scroll.verticalScrollBar()
    assert tree.height() == 150
    assert bar.isVisible() and bar.maximum() > 0
    assert scroll.effective_visibility == initial
    tree.set_show_scroll_shadow(True)
    assert scroll.effective_visibility == "bottom"
    bar.setValue(bar.maximum())
    assert scroll.effective_visibility == "top"
    tree.set_show_scroll_shadow(False)
    assert scroll.effective_visibility == "none"
    assert bar.isVisible() and bar.value() == bar.maximum()


@pytest.mark.parametrize("hide_scrollbar", [False, True])
def test_collapse_and_expand_keep_viewport_and_row_widths(make_tree, qtbot, hide_scrollbar):
    """折叠与展开跨过滚动临界点时，视口和根节点行宽保持稳定。"""
    children = [TreeItem(f"节点 {index}", f"node-{index}") for index in range(20)]
    tree = make_tree(
        [TreeItem("根节点", "root", children)],
        max_height=150,
        default_expanded_keys="root",
        hide_scrollbar=hide_scrollbar,
    )
    scroll = tree._scroll
    viewport = scroll.viewport()
    bar = scroll.verticalScrollBar()
    entry = row(tree, "root")
    viewport_width = viewport.width()
    row_width = entry.width()
    resized_widths = []

    class WidthRecorder(QObject):
        """收集过渡过程中实际发生的尺寸变化。"""

        def eventFilter(self, watched, event):
            """记录视口与根节点行收到的宽度。"""
            if event.type() == QEvent.Type.Resize:
                width = viewport_width if watched is viewport else row_width
                resized_widths.append((width, event.size().width()))
            return False

    recorder = WidthRecorder(tree)
    viewport.installEventFilter(recorder)
    entry.installEventFilter(recorder)
    assert bar.maximum() > bar.minimum()
    if hide_scrollbar:
        assert viewport_width == scroll.contentsRect().width()
    assert bar.isVisible() == (not hide_scrollbar)

    branch = tree._views["root"]
    for expanded in (False, True):
        with qtbot.waitSignal(branch.effect.finished):
            tree.set_item_expanded("root", expanded)
        until(qtbot, lambda expected=expanded: (bar.maximum() > bar.minimum()) == expected)
        assert viewport.width() == viewport_width
        assert entry.width() == row_width
        assert bar.isVisible() == (expanded and not hide_scrollbar)
    assert all(expected == actual for expected, actual in resized_widths)


@pytest.mark.parametrize(
    "direction", [Qt.LayoutDirection.LeftToRight, Qt.LayoutDirection.RightToLeft]
)
def test_overlay_scrollbar_keeps_its_own_space(make_tree, qtbot, direction):
    """系统覆盖式滚动条也保留槽位，避免盖住树行。"""

    class OverlayScrollStyle(QProxyStyle):
        """模拟覆盖在视口上的系统滚动条样式。"""

        def pixelMetric(self, metric, option=None, widget=None):
            """报告滚动条会覆盖视口内容。"""
            if metric == QStyle.PixelMetric.PM_ScrollView_ScrollBarOverlap:
                return super().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent, option, widget)
            return super().pixelMetric(metric, option, widget)

        def styleHint(self, hint, option=None, widget=None, returnData=None):
            """使用随滚动范围显隐的覆盖式滚动条。"""
            if hint == QStyle.StyleHint.SH_ScrollBar_Transient:
                return 1
            return super().styleHint(hint, option, widget, returnData)

    children = [TreeItem(f"节点 {index}", f"node-{index}") for index in range(12)]
    tree = make_tree(
        [TreeItem("根节点", "root", children)],
        max_height=150,
        default_expanded_keys="root",
        disable_animation=True,
    )
    bar = tree._scroll.verticalScrollBar()
    style = OverlayScrollStyle("Fusion")
    style.setParent(bar)
    bar.setStyle(style)
    tree.setLayoutDirection(direction)
    QApplication.sendEvent(tree, QEvent(QEvent.Type.StyleChange))
    flush(qtbot)
    entry = row(tree, "root")
    before = QRect(entry.mapToGlobal(QPoint()), entry.size())
    bar_rect = QRect(bar.mapToGlobal(QPoint()), bar.size())
    assert bar.isVisible()
    assert not before.intersects(bar_rect)
    tree.collapse_all()
    flush(qtbot)
    assert QRect(entry.mapToGlobal(QPoint()), entry.size()) == before
    assert not bar.isVisible()


def test_model_validates_before_replacing_and_indexes_snapshots(make_tree):
    """节点校验失败时保留现有行、数据和选中集合。"""
    children = [{"key": "child", "title": "孩子"}]
    tree = make_tree(
        [{"key": "root", "title": "父级", "children": children}],
        default_expanded_keys="root",
        default_selected_keys="child",
    )
    children.clear()
    assert tree.items()[0].children == (TreeItem("孩子", "child"),)
    original_row = row(tree, "child")
    with pytest.raises(ValueError, match="重复"):
        tree.add_item({"key": "child", "title": "重复"}, parent_key="root")
    cycle = {"key": "loop", "title": "循环"}
    cycle["children"] = [cycle]
    with pytest.raises(ValueError, match="循环"):
        tree.set_items([cycle])
    repeated = TreeItem("重复引用", "duplicate")
    with pytest.raises(ValueError, match="重复挂接"):
        tree.set_items([TreeItem("分支", "branch", (repeated,)), repeated])
    with pytest.raises(ValueError, match="非空"):
        tree.set_items([TreeItem("没有键", "")])
    assert row(tree, "child") is original_row
    assert tree.selected_keys() == {"child"}


def test_invalid_slot_factory_leaves_tree_and_expansion_intact(make_tree):
    """内容工厂失败后保留原节点、展开集合和界面。"""
    broken = TreeItem("错误内容", "broken", end_content=lambda: None)
    tree = make_tree([TreeItem("原节点", "root", (broken,))], default_selected_keys="root")
    original_row = row(tree, "root")
    with pytest.raises(TypeError, match="内容工厂"):
        tree.add_item(TreeItem("错误内容", "invalid", end_content=broken.end_content))
    with pytest.raises(TypeError, match="内容工厂"):
        tree.set_item_expanded("root", True)
    assert tree.visible_keys() == ("root",)
    assert not tree.expanded_keys()
    assert tree.selected_keys() == {"root"}
    assert row(tree, "root") is original_row


def test_dynamic_operations_preserve_keys_and_recover_focus(make_tree, qtbot):
    """增删分支后保留有效状态并恢复到最近可见祖先。"""
    tree = make_tree(
        default_expanded_keys={"src", "nested"},
        default_selected_keys="c",
        default_checked_keys="c",
        disable_animation=True,
    )
    tree.focus_item("c")
    until(qtbot, lambda: tree.focused_key() == "c")
    tree.add_item(TreeItem("新增", "new"), parent_key="nested", index=0)
    assert tree.visible_keys()[-3:] == ("new", "c", "readme")
    tree.update_item("c", title="重命名", data=23)
    assert tree.item_by_key("c").title == "重命名"
    assert tree.item_by_key("c").data == 23
    assert tree.focused_key() == "c"
    assert tree.selected_keys() == tree.checked_keys() == {"c"}
    assert tree.remove_item("nested").key == "nested"
    assert tree.item_by_key("c") is None
    assert tree.expanded_keys() == {"src"}
    assert not tree.selected_keys() and not tree.checked_keys()
    assert tree.focused_key() == "src"


def test_click_arrow_checkbox_and_title_are_independent(make_tree, qtbot):
    """点击箭头、复选框和标题分别改变对应状态。"""
    tree = make_tree(show_checkboxes=True, disable_animation=True)
    root = row(tree, "src")
    qtbot.mouseClick(root.disclosure, LEFT)
    assert tree.expanded_keys() == {"src"}
    assert not tree.selected_keys()
    qtbot.mouseClick(row(tree, "a").checkbox, LEFT)
    assert tree.checked_keys() == {"a"}
    assert not tree.selected_keys()
    qtbot.mouseClick(row(tree, "a"), LEFT)
    assert tree.selected_keys() == tree.checked_keys() == {"a"}
    qtbot.mouseDClick(row(tree, "src"), LEFT)
    assert tree.visible_keys() == ("src", "readme")
    assert tree.selected_keys() == tree.checked_keys() == {"a"}


def test_cascade_skips_disabled_subtrees_and_updates_mixed(make_tree, qtbot):
    """已折叠子树也参与级联，禁用分支独立保留。"""
    tree = make_tree(
        show_checkboxes=True,
        check_behavior="cascade",
        default_expanded_keys="src",
        default_checked_keys={"a", "locked"},
        disable_animation=True,
    )
    assert tree.indeterminate_keys() == {"src"}
    assert row(tree, "src").checkbox.is_selected() is False
    qtbot.mouseClick(row(tree, "src").checkbox, LEFT)
    assert tree.checked_keys() == {"src", "a", "b", "nested", "c", "locked", "blocked"}
    assert not tree.indeterminate_keys()
    qtbot.mouseClick(row(tree, "b").checkbox, LEFT)
    assert tree.indeterminate_keys() == {"src"}
    assert "nested" in tree.checked_keys()
    qtbot.mouseClick(row(tree, "src").checkbox, LEFT)
    qtbot.mouseClick(row(tree, "src").checkbox, LEFT)
    assert tree.checked_keys() == {"locked", "blocked"}


def select_all_with_keyboard(qtbot, entry):
    """使用 Qt 为当前系统配置的全选快捷键。"""
    shortcut = QKeySequence(QKeySequence.StandardKey.SelectAll)[0]
    qtbot.keyClick(entry, shortcut.key(), shortcut.keyboardModifiers())


@pytest.mark.parametrize("behavior", ["independent", "cascade"])
def test_space_after_select_all_toggles_the_whole_group(make_tree, qtbot, behavior):
    """混合勾选补齐整组，再按一次清除，跳过禁用节点。"""
    tree = make_tree(
        selection_mode="multiple",
        show_checkboxes=True,
        check_behavior=behavior,
        default_expanded_keys={"src"},
        default_selected_keys={"c"},
        default_checked_keys={"a", "c", "locked", "blocked"},
        disable_animation=True,
    )
    focus = "a" if behavior == "cascade" else "nested"
    assert tree.focus_item(focus)
    until(qtbot, lambda: tree.focused_key() == focus)
    entry = row(tree, focus)
    selected = {"src", "a", "b", "readme"}
    select_all_with_keyboard(qtbot, entry)
    assert tree.selected_keys() == selected | {"c"}

    qtbot.keyClick(entry, KEY.Key_Space)
    untouched = {"locked", "blocked"}
    if behavior == "cascade":
        assert tree.checked_keys() == selected | untouched | {"nested", "c"}
    else:
        untouched.add("c")
        assert tree.checked_keys() == selected | untouched
    assert all(row(tree, key).checkbox.isChecked() for key in selected)

    qtbot.keyClick(entry, KEY.Key_Space)
    assert tree.checked_keys() == untouched
    assert all(not row(tree, key).checkbox.isChecked() for key in selected)
    assert tree.selected_keys() == selected | {"c"}
    qtbot.mouseClick(row(tree, "readme").checkbox, LEFT)
    assert tree.checked_keys() == untouched | {"readme"}


def test_controlled_group_check_emits_one_candidate_per_space(make_tree, qtbot):
    """受控勾选逐次提交整组候选，等待外部回填。"""
    tree = make_tree(
        selection_mode="multiple",
        show_checkboxes=True,
        checked_keys={"a"},
        default_expanded_keys={"src"},
        disable_animation=True,
    )
    assert tree.focus_item("a")
    until(qtbot, lambda: tree.focused_key() == "a")
    entry = row(tree, "a")
    select_all_with_keyboard(qtbot, entry)
    requests = []
    tree.checked_changed.connect(requests.append)

    qtbot.keyClick(entry, KEY.Key_Space)
    full = {"src", "a", "b", "readme"}
    assert requests == [full] and tree.checked_keys() == {"a"}
    assert not row(tree, "b").checkbox.isChecked()
    tree.set_checked_keys(requests[0])
    qtbot.keyClick(entry, KEY.Key_Space)
    assert requests == [full, set()] and tree.checked_keys() == full


def test_tree_checkbox_preserves_check_draw_during_other_updates(make_tree, qtbot):
    """勾选播放描边动画，选中行不会让对勾跳到终态。"""
    tree = make_tree(show_checkboxes=True)
    entry = row(tree, "readme")
    qtbot.mouseClick(entry.checkbox, LEFT)
    assert entry.checkbox.isChecked()
    assert entry.checkbox.check_draw < 1
    tree.set_selected_keys("readme")
    assert entry.checkbox.check_draw < 1
    until(qtbot, lambda: entry.checkbox.check_draw == 1)


def test_row_geometry_contains_checkbox_and_tall_custom_content(make_tree):
    """单行标题给复选框和更高的自定义控件预留完整空间。"""

    def tall_content():
        """创建高度大于默认文字行高的后置按钮。"""
        button = Button("操作")
        button.setFixedHeight(56)
        return button

    tree = make_tree([TreeItem("一行", "one", end_content=tall_content)], show_checkboxes=True)
    entry = row(tree, "one")
    checkbox = entry.checkbox
    end = next(button for button in entry.findChildren(Button) if button.text() == "操作")
    assert entry.leading.rect().contains(checkbox.geometry())
    assert entry.rect().contains(end.geometry())
    assert entry.height() > end.height()


def test_multiple_replace_range_and_toggle_skip_unavailable_nodes(make_tree, qtbot):
    """鼠标修饰键按可见顺序取范围，跳过禁用和不可选节点。"""
    tree = make_tree(
        selection_mode="multiple", default_expanded_keys={"src", "nested"}, disable_animation=True
    )
    qtbot.mouseClick(row(tree, "readme"), LEFT)
    qtbot.mouseClick(row(tree, "a"), LEFT, CTRL)
    assert tree.selected_keys() == {"a", "readme"}
    qtbot.mouseClick(row(tree, "c"), LEFT, SHIFT)
    assert tree.selected_keys() == {"a", "b", "c"}
    qtbot.mouseClick(row(tree, "nested"), LEFT)
    assert tree.selected_keys() == {"a", "b", "c"}
    qtbot.mouseClick(row(tree, "c"), LEFT, CTRL)
    assert tree.selected_keys() == {"a", "b"}


@pytest.mark.parametrize("mode", ["single", "multiple"])
def test_disallow_empty_selection_applies_to_user_toggle(make_tree, qtbot, mode):
    """用户切换时保留最后一项，程序仍可清空。"""
    tree = make_tree(
        selection_mode=mode,
        selection_behavior="toggle",
        default_selected_keys="readme",
        disallow_empty_selection=True,
    )
    entry = row(tree, "readme")
    qtbot.mouseClick(entry, LEFT)
    qtbot.keyClick(entry, KEY.Key_Space)
    assert tree.selected_keys() == {"readme"}
    tree.set_selected_keys(())
    assert not tree.selected_keys()


def test_controlled_states_emit_candidates_without_changing_views(make_tree, qtbot):
    """三类状态独立受控，回填不重复发送信号。"""
    tree = make_tree(
        selected_keys=set(),
        expanded_keys=set(),
        checked_keys=set(),
        show_checkboxes=True,
        check_behavior="cascade",
        disable_animation=True,
    )
    selected, expanded, checked = [], [], []
    tree.selection_changed.connect(selected.append)
    tree.expanded_changed.connect(expanded.append)
    tree.checked_changed.connect(checked.append)
    root = row(tree, "src")
    qtbot.mouseClick(root, LEFT)
    qtbot.mouseClick(root.disclosure, LEFT)
    qtbot.mouseClick(root.checkbox, LEFT)
    assert selected == expanded == [{"src"}]
    assert checked == [{"src", "a", "b", "nested", "c"}]
    assert tree.selected_keys() == tree.expanded_keys() == tree.checked_keys() == set()
    assert not root.checkbox.isChecked() and not root.is_selected()
    tree.set_selected_keys(selected[0])
    tree.set_expanded_keys(expanded[0])
    tree.set_checked_keys(checked[0])
    assert root.is_selected() and root.checkbox.isChecked()
    assert tree.selected_keys() == tree.expanded_keys() == {"src"}
    assert tree.checked_keys() == checked[0]
    assert len(selected) == len(expanded) == len(checked) == 1


@pytest.mark.parametrize("rtl", [False, True])
def test_keyboard_hierarchy_typeahead_and_tab_boundary(make_tree, qtbot, rtl):
    """方向导航遵循布局方向，Tab 越过内部节点。"""
    tree = make_tree(disable_animation=True)
    if rtl:
        tree.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    forward = KEY.Key_Left if rtl else KEY.Key_Right
    back = KEY.Key_Right if rtl else KEY.Key_Left
    tree.focus_item("src")
    until(qtbot, lambda: tree.focused_key() == "src")
    qtbot.keyClick(row(tree, "src"), forward)
    assert "src" in tree.expanded_keys()
    qtbot.keyClick(row(tree, "src"), forward)
    assert tree.focused_key() == "a"
    qtbot.keyClick(row(tree, "a"), KEY.Key_Down)
    assert tree.focused_key() == "b"
    qtbot.keyClick(row(tree, "b"), back)
    assert tree.focused_key() == "src"
    qtbot.keyClicks(row(tree, "src"), "re")
    assert tree.focused_key() == "readme"
    with qtbot.waitSignal(tree.action) as action:
        qtbot.keyClick(row(tree, "readme"), KEY.Key_Return)
    assert action.args == ["readme"]
    qtbot.keyClick(row(tree, "readme"), KEY.Key_Home)
    assert tree.focused_key() == "src"
    qtbot.keyClick(row(tree, "src"), KEY.Key_End)
    assert tree.focused_key() == "readme"
    qtbot.keyClick(row(tree, "readme"), KEY.Key_Tab)
    assert QApplication.focusWidget().text() == "后一个"
    qtbot.keyClick(QApplication.focusWidget(), KEY.Key_Backtab)
    assert tree.focused_key() == "readme"


def test_collapse_preserves_state_and_reuses_materialized_rows(make_tree, qtbot):
    """未访问分支不创建行，折返动画期间复用已有控件。"""
    tree = make_tree(
        default_selected_keys="c", default_checked_keys="c", default_expanded_keys="nested"
    )
    assert set(tree._views) == {"src", "readme"}
    assert tree.set_item_expanded("src", True)
    branch = tree._views["src"]
    original = row(tree, "c")
    until(qtbot, lambda: not branch.effect.is_animating)
    tree.focus_item("c")
    until(qtbot, lambda: tree.focused_key() == "c")
    tree.set_item_expanded("src", False)
    assert tree.focused_key() == "src"
    tree.set_item_expanded("src", True)
    tree.set_item_expanded("src", False)
    until(qtbot, lambda: not branch.effect.is_animating)
    assert branch.wrapper.isHidden()
    assert tree.expanded_keys() == {"nested"}
    assert tree.selected_keys() == tree.checked_keys() == {"c"}
    tree.set_item_expanded("src", True)
    assert row(tree, "c") is original
    assert not tree.set_item_expanded("readme", True)
    delete(tree)
    flush(qtbot)


@pytest.mark.parametrize("rtl", [False, True])
def test_branch_arrow_rotates_and_follows_animation_setting(make_tree, qtbot, rtl):
    """箭头经过中间角度，关闭动画后直接到达展开或收起方向。"""
    tree = make_tree()
    if rtl:
        tree.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    arrow = row(tree, "src").disclosure
    closed_angle = 180 if rtl else 0
    assert arrow.angle() == closed_angle
    qtbot.mouseClick(arrow, LEFT)
    animation = arrow._angle_anim_runner
    assert animation is not None
    animation.setCurrentTime(animation.duration() // 2)
    assert min(90, closed_angle) < arrow.angle() < max(90, closed_angle)
    until(qtbot, lambda: arrow.angle() == 90)
    qtbot.mouseClick(arrow, LEFT)
    assert arrow._angle_anim_runner is not None
    until(qtbot, lambda: arrow.angle() == closed_angle)
    tree.set_appearance(disable_animation=True)
    qtbot.mouseClick(arrow, LEFT)
    assert arrow.angle() == 90 and arrow._angle_anim_runner is None


def test_reveal_item_scrolls_and_unknown_keys_are_safe(make_tree, qtbot):
    """定位深层节点会展开祖先并滚入视口。"""
    nodes = tuple(TreeItem(f"文件 {i}", f"file-{i}") for i in range(30))
    tree = make_tree([TreeItem("文件夹", "folder", nodes)], max_height=150, disable_animation=True)
    assert not tree.scroll_to_item("file-29")
    assert not tree.reveal_item("missing")
    assert tree.reveal_item("file-29")
    until(qtbot, lambda: tree._scroll.verticalScrollBar().value() > 0)
    entry = row(tree, "file-29")
    viewport = tree._scroll.viewport()
    until(qtbot, lambda: viewport.rect().contains(entry.mapTo(viewport, entry.rect().center())))
    assert tree.expanded_keys() == {"folder"}


def test_expand_all_and_collapse_all_animate_visible_branches(make_tree, qtbot):
    """批量操作默认过渡外层分支，嵌套子树随父级一起展开。"""
    tree = make_tree()
    expanded_requests = []
    tree.expanded_changed.connect(expanded_requests.append)
    tree.expand_all()
    root = tree._views["src"]
    assert root.effect.is_animating
    assert not tree._views["nested"].effect.is_animating
    assert set(tree.visible_keys()) == set(tree._model.nodes)
    until(qtbot, lambda: not root.effect.is_animating)
    tree.collapse_all()
    assert root.effect.is_animating and root.wrapper.isVisible()
    assert tree.visible_keys() == ("src", "readme")
    until(qtbot, root.wrapper.isHidden)
    assert not expanded_requests


@pytest.mark.parametrize("global_opt_out", [False, True])
def test_bulk_operations_can_skip_animation(make_tree, global_opt_out):
    """全局禁用和单次禁用都直接应用展开及收起状态。"""
    tree = make_tree(disable_animation=global_opt_out)
    tree.expand_all(animate=global_opt_out)
    root = tree._views["src"]
    assert not root.effect.is_animating and root.wrapper.isVisible()
    tree.collapse_all(animate=global_opt_out)
    assert not root.effect.is_animating and root.wrapper.isHidden()


def test_collapse_finish_does_not_move_the_parent_row(make_tree, qtbot):
    """子区域收至零高后，隐藏容器不会让已滚动的父节点再向下跳。"""
    leading = [TreeItem(f"同级 {i}", f"sibling-{i}") for i in range(12)]
    children = [TreeItem(f"文件 {i}", f"file-{i}") for i in range(24)]
    tree = make_tree(
        [*leading, TreeItem("文件夹", "folder", children)],
        max_height=160,
        default_expanded_keys={"folder"},
    )
    viewport = tree._scroll.viewport()
    bar = tree._scroll.verticalScrollBar()
    bar.setValue(bar.maximum())
    tree.set_item_expanded("folder", False)
    branch = tree._views["folder"]
    animation = branch.effect._height_anim
    animation.pause()
    animation.setCurrentTime(animation.duration() - 1)
    flush(qtbot)
    assert branch.wrapper.maximumHeight() == 0 and branch.wrapper.isVisible()
    near_end = (branch.row.mapTo(viewport, QPoint()).y(), bar.maximum(), bar.value())
    animation.resume()
    animation.setCurrentTime(animation.duration())
    until(qtbot, branch.wrapper.isHidden)
    flush(qtbot)
    assert near_end == (branch.row.mapTo(viewport, QPoint()).y(), bar.maximum(), bar.value())


def test_nested_collapse_keeps_rows_steady_at_unchanged_scroll_position(make_tree, qtbot):
    """嵌套目录分页滚动后，收起时同级行不吸收暂时空出的高度。"""
    preceding = [TreeItem(f"前置 {i}", f"before-{i}") for i in range(16)]
    children = [TreeItem(f"子项 {i}", f"child-{i}") for i in range(26)]
    following = [TreeItem(f"后置 {i}", f"after-{i}") for i in range(18)]
    tree = make_tree(
        [
            TreeItem(
                "父目录", "parent", [*preceding, TreeItem("子目录", "folder", children), *following]
            )
        ],
        max_height=240,
        default_expanded_keys={"parent", "folder"},
    )
    branch = tree._views["folder"]
    parent = tree._views["parent"]
    viewport = tree._scroll.viewport()
    bar = tree._scroll.verticalScrollBar()
    bar.setValue(branch.row.mapTo(tree._host, QPoint()).y() - 100)
    position = branch.row.mapTo(viewport, QPoint())
    value = bar.value()
    qtbot.mouseClick(branch.row.disclosure, LEFT)
    animation = branch.effect._height_anim
    animation.pause()
    for step in range(1, 10):
        animation.setCurrentTime(animation.duration() * step // 10)
        parent.children_layout.activate()
        assert branch.row.mapTo(viewport, QPoint()) == position
        flush(qtbot)
        assert bar.value() == value
        assert branch.row.mapTo(viewport, QPoint()) == position
    animation.resume()
    until(qtbot, branch.wrapper.isHidden)


def test_collapse_scroll_starts_before_the_range_reaches_current_position(make_tree, qtbot):
    """旧偏移超出未来滚动范围时，收起中同步缓动到新的底部。"""
    preceding = [TreeItem(f"前置 {i}", f"before-{i}") for i in range(16)]
    children = [TreeItem(f"子项 {i}", f"child-{i}") for i in range(28)]
    tree = make_tree(
        [*preceding, TreeItem("文件夹", "folder", children)],
        max_height=210,
        default_expanded_keys={"folder"},
    )
    branch = tree._views["folder"]
    bar = tree._scroll.verticalScrollBar()
    final_limit = bar.maximum() - branch.wrapper.height()
    bar.setValue(final_limit + 140)
    start = bar.value()
    qtbot.keyClick(branch.row, KEY.Key_Menu)
    qtbot.mouseClick(tree._context_menu.item_by_key("collapse"), LEFT)
    scroll = tree._scroll_anim
    assert scroll is not None
    scroll.setCurrentTime(scroll.duration() // 3)
    assert final_limit < bar.value() < start < bar.maximum()
    # 动画完成信号先到，滚动区在处理分支隐藏产生的布局请求后才更新上限。
    until(
        qtbot,
        lambda: (
            branch.wrapper.isHidden() and tree._scroll_anim is None and bar.maximum() == final_limit
        ),
    )
    assert bar.value() == bar.maximum() == final_limit


def test_locate_item_expands_before_scrolling_and_keeps_last_target(make_tree, qtbot):
    """先等待各根分支展开，再用多帧滚动抵达最后一次请求的目标。"""
    items = [
        TreeItem(
            f"分支 {group}",
            f"group-{group}",
            [TreeItem(f"文件 {i}", f"file-{group}-{i}") for i in range(15)],
        )
        for group in range(2)
    ]
    tree = make_tree(items, max_height=160)
    bar = tree._scroll.verticalScrollBar()
    scrolled = []
    bar.valueChanged.connect(scrolled.append)
    assert not tree.locate_item("missing")
    assert not tree.expanded_keys()
    assert tree.locate_item("file-0-10")
    assert tree.locate_item("file-1-14")
    branches = [tree._views[f"group-{group}"] for group in range(2)]
    assert all(branch.effect.is_animating for branch in branches)
    flush(qtbot)
    assert not scrolled and tree._scroll_anim is None
    until(qtbot, lambda: tree._scroll_anim is not None)
    assert all(not branch.effect.is_animating for branch in branches)
    until(qtbot, lambda: tree.focused_key() == "file-1-14")
    assert any(0 < value < bar.value() for value in scrolled)
    assert tree.expanded_keys() == {"group-0", "group-1"}
    assert not tree.selected_keys() and not tree.checked_keys()


def test_locate_item_can_skip_expand_and_scroll_animations(make_tree, qtbot):
    """单次关闭动画时，布局完成后直接滚到并聚焦目标。"""
    nodes = [TreeItem(f"文件 {i}", f"file-{i}") for i in range(20)]
    tree = make_tree([TreeItem("文件夹", "folder", nodes)], max_height=160)
    assert tree.locate_item("file-19", animate=False)
    assert not tree._views["folder"].effect.is_animating
    until(qtbot, lambda: tree.focused_key() == "file-19")
    assert tree._scroll_anim is None
    assert tree._scroll.verticalScrollBar().value() > 0


@pytest.mark.parametrize("checkboxes", [False, True])
def test_default_context_menu_matches_branch_and_checkbox_state(make_tree, qtbot, checkboxes):
    """分支显示展开与收起，只有显示复选框时才提供勾选。"""
    tree = make_tree(
        show_checkboxes=checkboxes,
        default_checked_keys={"a"},
        disable_animation=True,
    )
    root = row(tree, "src")
    local = root.rect().center()
    QApplication.sendEvent(
        root, QContextMenuEvent(QContextMenuEvent.Reason.Mouse, local, root.mapToGlobal(local))
    )
    menu = tree._context_menu
    assert menu.is_open()
    expected = ["expand", "collapse", "expand_all", "collapse_all"]
    if checkboxes:
        expected.append("check")
    assert [item.key() for item in menu.items()] == expected
    assert menu.item_by_key("collapse").is_disabled()
    assert menu.item_by_key("collapse_all")._show_divider is checkboxes
    qtbot.mouseClick(menu.item_by_key("expand"), LEFT)
    assert tree.expanded_keys() == {"src"} and not menu.is_open()

    qtbot.keyClick(row(tree, "a"), KEY.Key_F10, modifier=SHIFT)
    assert menu.is_open()
    if checkboxes:
        assert menu.selected_keys() == {"check"}
        assert [item.key() for item in menu.items()] == ["expand_all", "collapse_all", "check"]
        assert not menu.item_by_key("check")._show_divider
        qtbot.mouseClick(menu.item_by_key("check"), LEFT)
        assert not tree.checked_keys()
    else:
        assert [item.key() for item in menu.items()] == ["expand_all", "collapse_all"]
        menu.close()

    qtbot.keyClick(root, KEY.Key_Menu)
    assert menu.item_by_key("expand").is_disabled()
    assert not menu.item_by_key("collapse").is_disabled()
    qtbot.mouseClick(menu.item_by_key("collapse"), LEFT)
    assert not tree.expanded_keys()


def test_default_context_menu_respects_controlled_and_cascade_state(make_tree, qtbot):
    """菜单与展开按钮、级联复选框发出相同的受控候选状态。"""
    tree = make_tree(
        show_checkboxes=True,
        check_behavior="cascade",
        expanded_keys=set(),
        checked_keys=set(),
        disable_animation=True,
    )
    expanded, checked = [], []
    tree.expanded_changed.connect(expanded.append)
    tree.checked_changed.connect(checked.append)
    root = row(tree, "src")
    qtbot.keyClick(root, KEY.Key_Menu)
    menu = tree._context_menu
    qtbot.mouseClick(menu.item_by_key("expand"), LEFT)
    assert expanded == [{"src"}] and not tree.expanded_keys()
    qtbot.keyClick(root, KEY.Key_Menu)
    qtbot.mouseClick(menu.item_by_key("check"), LEFT)
    assert checked == [{"src", "a", "b", "nested", "c"}] and not tree.checked_keys()
    tree.set_checked_keys(checked[0])
    qtbot.keyClick(root, KEY.Key_Menu)
    assert menu.selected_keys() == {"check"}
    qtbot.mouseClick(menu.item_by_key("expand_all"), LEFT)
    assert expanded[-1] == tree._model.branches and not tree.expanded_keys()
    qtbot.keyClick(root, KEY.Key_Menu)
    qtbot.mouseClick(menu.item_by_key("collapse_all"), LEFT)
    assert expanded[-1] == set()


def test_default_context_menu_actions_can_be_configured(make_tree, qtbot):
    """配置筛选后仍保持默认顺序，并可关闭内置菜单保留右键信号。"""
    tree = make_tree(
        show_checkboxes=True,
        context_menu_actions={"check", "expand"},
        disable_animation=True,
    )
    root = row(tree, "src")
    qtbot.keyClick(root, KEY.Key_Menu)
    menu = tree._context_menu
    assert [item.key() for item in menu.items()] == [
        "expand",
        "expand_all",
        "collapse_all",
        "check",
    ]
    assert menu.item_by_key("collapse_all")._show_divider
    with pytest.raises(ValueError, match="右键菜单动作"):
        tree.set_context_menu_actions({"unknown"})
    tree.set_context_menu_actions("check")
    assert not menu.is_open()
    qtbot.keyClick(root, KEY.Key_Menu)
    assert [item.key() for item in menu.items()] == ["expand_all", "collapse_all", "check"]
    tree.set_context_menu_enabled(False)
    assert not menu.is_open()
    with qtbot.waitSignal(tree.context_menu_requested) as request:
        qtbot.keyClick(root, KEY.Key_Menu)
    assert request.args[0] == "src" and not menu.is_open()


def test_tree_bulk_context_actions_are_available_on_blank_and_empty_viewports(make_tree, qtbot):
    """右键树的空白处可操作整棵树，空树也保留两个菜单项。"""
    tree = make_tree(disable_animation=True)
    viewport = tree._scroll.viewport()
    position = viewport.rect().bottomLeft() + QPoint(8, -8)

    def open_on_blank():
        """从真实滚动视口发送空白区域的鼠标右键请求。"""
        QApplication.sendEvent(
            viewport,
            QContextMenuEvent(
                QContextMenuEvent.Reason.Mouse, position, viewport.mapToGlobal(position)
            ),
        )
        menu = tree._context_menu
        assert menu.is_open()
        assert [item.key() for item in menu.items()] == ["expand_all", "collapse_all"]
        return menu

    menu = open_on_blank()
    qtbot.mouseClick(menu.item_by_key("expand_all"), LEFT)
    assert tree.expanded_keys() == tree._model.branches
    assert not tree.selected_keys()
    menu = open_on_blank()
    qtbot.mouseClick(menu.item_by_key("collapse_all"), LEFT)
    assert not tree.expanded_keys()
    tree.set_items(())
    menu = open_on_blank()
    assert all(item.is_disabled() for item in menu.items())
    menu.close()


def test_context_menu_preserves_group_and_uses_focused_row(make_tree, qtbot):
    """右键保留多选集合，键盘菜单锚定聚焦节点。"""
    tree = make_tree(
        selection_mode="multiple",
        default_expanded_keys="src",
        default_selected_keys={"a", "b"},
        context_menu=False,
        disable_animation=True,
    )
    menu = ContextMenu(items=[("open", "打开")], disable_animation=True, parent=tree)
    requests = []

    def open_menu(key, position):
        """保存请求并复用现有 ContextMenu 弹出。"""
        requests.append((key, position))
        menu.popup(position, source=tree)

    tree.context_menu_requested.connect(open_menu)
    entry = row(tree, "b")
    local = entry.rect().center()
    pos = entry.mapToGlobal(local)
    QApplication.sendEvent(entry, QContextMenuEvent(QContextMenuEvent.Reason.Mouse, local, pos))
    assert requests == [("b", pos)] and menu.is_open()
    assert tree.selected_keys() == {"a", "b"}
    menu.close()
    tree.focus_item("readme")
    entry = row(tree, "readme")
    expected = entry.mapToGlobal(entry.rect().center())
    qtbot.keyClick(entry, KEY.Key_F10, modifier=SHIFT)
    assert requests[-1] == ("readme", expected) and menu.is_open()
    assert tree.selected_keys() == {"readme"}
    menu.close()
