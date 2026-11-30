"""验证按钮组的继承、拼接布局与控件所有权。"""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QHBoxLayout, QPushButton, QVBoxLayout, QWidget
from shiboken6 import delete, isValid

from hero_side_ui import Button, ButtonGroup, ThemeProvider
from tests._waits import flush, until


@pytest.fixture
def make_group(qtbot):
    """提供由测试夹具清理的按钮组工厂。

    Args:
        qtbot: pytest-qt 交互夹具。

    Returns:
        Callable: 创建并显示按钮组的函数。
    """

    def make(buttons=None, **options):
        """构造并显示待测按钮组。

        Args:
            buttons: 初始按钮；None 时使用三项文字按钮。
            **options: 按钮组构造参数。

        Returns:
            ButtonGroup: 已显示的按钮组。
        """
        group = ButtonGroup(
            [Button("第一项"), Button("第二项"), Button("第三项")] if buttons is None else buttons,
            **options,
        )
        qtbot.addWidget(group)
        group.show()
        flush(qtbot)
        return group

    return make


def test_inheritance_explicit_defaults_and_runtime_override(make_group):
    """显式写出的默认值也应覆盖组级配置。"""
    inherited, explicit = (
        Button("继承"),
        Button("覆盖", color="primary", size="md", full_width=False),
    )
    group = make_group([inherited, explicit], color="success", size="lg", full_width=True)
    assert inherited.effective_options()["color"] == "success"
    assert inherited.effective_options()["size"] == "lg"
    assert explicit.effective_options()["color"] == "primary"
    assert explicit.effective_options()["size"] == "md"
    group.set_color("secondary")
    assert inherited.effective_options()["color"] == "secondary"
    explicit.set_color("danger")
    group.set_color("warning")
    assert explicit.effective_options()["color"] == "danger"
    explicit.reset_group_override("color")
    assert explicit.effective_options()["color"] == "warning"


@pytest.mark.parametrize("variant", Button.VALID_VARIANTS)
def test_variants_keep_items_adjacent(make_group, variant):
    """所有变体都应连续排列且只有外侧保留圆角。"""
    group = make_group(variant=variant, radius="lg")
    first, middle, last = group.buttons()
    overlap = first.border_width()
    assert first.geometry().right() + 1 - overlap == middle.x()
    assert middle.geometry().right() + 1 - overlap == last.x()
    assert first.corner_radii() == (14, 0, 0, 14)
    assert middle.corner_radii() == (0, 0, 0, 0)
    assert last.corner_radii() == (0, 14, 14, 0)


@pytest.mark.parametrize("size", ["sm", "md", "lg", "xl"])
def test_size_and_full_radius_follow_button_tokens(make_group, size):
    """胶囊圆角应跟随项目既有尺寸预设。"""
    group = make_group(size=size, radius="full")
    first = group.buttons()[0]
    assert first.corner_radii()[0] == first.height() // 2
    assert len({button.height() for button in group.buttons()}) == 1


def test_hidden_items_and_single_item_recompute_corners(make_group, qtbot):
    """首尾项隐藏后应按可见顺序重算圆角。"""
    group = make_group(radius="md")
    first, middle, last = group.buttons()
    first.hide()
    last.hide()
    flush(qtbot)
    assert middle.corner_radii() == (8, 8, 8, 8)
    first.show()
    flush(qtbot)
    assert first.corner_radii() == (8, 0, 0, 8)
    assert middle.corner_radii() == (0, 8, 8, 0)


def test_explicit_hidden_button_stays_hidden(make_group):
    """加入分组前主动隐藏的按钮应保持隐藏。"""
    hidden = Button("隐藏")
    hidden.hide()
    group = make_group([Button("可见"), hidden], radius="sm")
    assert hidden.isHidden()
    assert group.buttons()[0].corner_radii() == (4, 4, 4, 4)


def test_rtl_reverses_geometry_and_shared_edge(make_group, qtbot):
    """从右向左排列时应交换首尾外侧与共享边框。"""
    group = make_group(variant="bordered", radius="md")
    group.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    flush(qtbot)
    first, middle, last = group.buttons()
    assert first.x() > middle.x() > last.x()
    assert first.corner_radii() == (0, 8, 8, 0)
    assert last.corner_radii() == (8, 0, 0, 8)
    assert middle.geometry().right() == first.x()


@pytest.mark.parametrize("rtl", [False, True])
def test_mixed_heights_share_full_borders_and_relayout_is_stable(make_group, rtl):
    """混合高度应保留完整描边，重复布局不能累计偏移。"""
    short, tall = Button("小", size="sm"), Button("大", size="xl")
    group = make_group([short, tall], variant="bordered")
    group.setLayoutDirection(
        Qt.LayoutDirection.RightToLeft if rtl else Qt.LayoutDirection.LeftToRight
    )
    group.layout().setGeometry(group.rect())
    before = [button.geometry() for button in group.buttons()]
    for _ in range(3):
        group.layout().setGeometry(group.rect())
        assert [button.geometry() for button in group.buttons()] == before
    assert short.height() < tall.height()
    assert "border-left-width: 0px" not in tall.styleSheet()
    assert "border-right-width: 0px" not in tall.styleSheet()
    assert (tall.geometry().right() == short.x()) if rtl else (short.geometry().right() == tall.x())


def test_full_width_keeps_icon_square_and_distributes_space(qtbot):
    """满宽分配应保留图标按钮的固定边长。"""
    host = QWidget()
    qtbot.addWidget(host)
    layout = QVBoxLayout(host)
    first, second, icon = Button("短"), Button("较长的操作名称"), Button(icon_only=True)
    group = ButtonGroup([first, second, icon], full_width=True)
    layout.addWidget(group)
    host.resize(720, 100)
    host.show()
    flush(qtbot)
    widths = first.width(), second.width()
    assert icon.width() == icon.height()
    assert group.width() == layout.contentsRect().width()
    assert sum(button.width() for button in group.buttons()) == group.width()
    host.resize(900, 100)
    flush(qtbot)
    assert first.width() > widths[0] and second.width() > widths[1]
    assert icon.width() == icon.height() == 32


@pytest.mark.parametrize("rtl", [False, True])
def test_full_width_bordered_and_fixed_item_fill_exact_bounds(qtbot, rtl):
    """满宽描边组应折叠接缝并保留显式不伸展的单项。"""
    host = QWidget()
    qtbot.addWidget(host)
    layout = QVBoxLayout(host)
    first, fixed, last = Button("左"), Button("固定", full_width=False), Button("右")
    group = ButtonGroup([first, fixed, last], full_width=True, variant="bordered")
    group.setLayoutDirection(
        Qt.LayoutDirection.RightToLeft if rtl else Qt.LayoutDirection.LeftToRight
    )
    layout.addWidget(group)
    host.resize(700, 100)
    host.show()
    flush(qtbot)
    assert fixed.width() == fixed.sizeHint().width()
    assert sum(button.width() for button in group.buttons()) - 2 == group.width()
    assert min(button.x() for button in group.buttons()) == 0
    assert max(button.geometry().right() for button in group.buttons()) == group.width() - 1


def test_group_disabled_defaults_and_native_container_disable(make_group):
    """单项可覆盖组级默认禁用，容器原生禁用仍约束全部按钮。"""
    inherited, enabled, disabled = (
        Button("继承"),
        Button("启用", is_disabled=False),
        Button("禁用", is_disabled=True),
    )
    group = make_group([inherited, enabled, disabled], is_disabled=True)
    assert not inherited.isEnabled() and enabled.isEnabled() and not disabled.isEnabled()
    group.set_is_disabled(False)
    assert inherited.isEnabled() and enabled.isEnabled() and not disabled.isEnabled()
    group.setEnabled(False)
    assert not any(button.isEnabled() for button in group.buttons())
    group.setEnabled(True)
    assert inherited.isEnabled() and enabled.isEnabled() and not disabled.isEnabled()


def test_remove_and_clear_return_live_standalone_buttons(make_group, qtbot):
    """移除和清空应归还控件并恢复独立按钮配置。"""
    group = make_group(color="danger", size="xl", full_width=True, icon_only=True)
    first = group.buttons()[0]
    assert group.remove_button(first) is first
    qtbot.addWidget(first)
    assert isValid(first) and first.parentWidget() is None and first.isHidden()
    assert first.group() is None
    assert first.effective_options()["color"] == "primary"
    assert first.effective_options()["size"] == "md"
    assert not first.effective_options()["icon_only"]
    assert first.corner_radii() == (8, 8, 8, 8)
    returned = group.clear()
    for button in returned:
        qtbot.addWidget(button)
    assert len(returned) == 2 and group.buttons() == []
    assert all(isValid(button) and button.parentWidget() is None for button in returned)


def test_move_between_groups_updates_both_ends(make_group, qtbot):
    """跨组移动应解除旧组继承并更新两边的首尾圆角。"""
    source = make_group(color="success")
    target = make_group([], color="danger")
    moved = source.buttons()[0]
    target.add_button(moved)
    flush(qtbot)
    assert len(source.buttons()) == 2 and target.buttons() == [moved]
    assert moved.group() is target and moved.effective_options()["color"] == "danger"
    assert moved.corner_radii() == (8, 8, 8, 8)
    assert moved.isVisible()


def test_insert_reorder_replace_and_validation_are_atomic(make_group, qtbot):
    """重排与替换应保持对象身份，非法输入不能改动原序列。"""
    group = make_group()
    first, middle, last = group.buttons()
    group.insert_button(0, last)
    assert group.buttons() == [last, first, middle]
    with pytest.raises(ValueError):
        group.set_buttons([first, first])
    with pytest.raises(TypeError):
        group.set_buttons([first, "错误类型"])
    assert group.buttons() == [last, first, middle]
    assert group.set_buttons([middle, first]) == [last]
    qtbot.addWidget(last)
    assert last.parentWidget() is None
    assert group.buttons() == [middle, first]


def test_deleted_or_reparented_button_leaves_group(make_group, qtbot):
    """外部销毁或换父控件后应清除登记并刷新剩余项。"""
    group = make_group(color="danger")
    first, middle, last = group.buttons()
    delete(first)
    flush(qtbot)
    assert group.buttons() == [middle, last]
    other = QWidget()
    qtbot.addWidget(other)
    middle.setParent(other)
    flush(qtbot)
    assert group.buttons() == [last]
    assert middle.group() is None and middle.effective_options()["color"] == "primary"
    assert last.corner_radii() == (8, 8, 8, 8)


def test_theme_inheritance_explicit_auto_and_global_changes(make_group):
    """显式主题模式应覆盖分组，自动模式继续响应全局切换。"""
    provider = ThemeProvider.instance()
    original = provider.mode
    inherited, automatic = Button("跟组"), Button("自动", theme="auto")
    group = make_group([inherited, automatic], theme="dark")
    try:
        provider.set_mode("light")
        assert inherited._theme == "dark" and automatic._theme == "light"
        group.set_theme("light")
        assert inherited._theme == "light"
        provider.set_mode("dark")
        assert automatic._theme == "dark" and inherited._theme == "light"
    finally:
        provider.set_mode(original)


@pytest.mark.parametrize("key", [Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter])
def test_keyboard_and_click_signals_remain_on_each_button(make_group, qtbot, key):
    """键盘激活应沿用原有点击信号且每次只发送一次。"""
    group = make_group()
    button = group.buttons()[0]
    button.setFocus(Qt.FocusReason.TabFocusReason)
    with qtbot.waitSignal(button.clicked):
        qtbot.keyClick(button, key)
    received = []
    button.clicked.connect(lambda: received.append(True))
    qtbot.keyClick(button, key)
    assert received == [True]


def test_tab_traversal_skips_disabled_and_hidden_items(make_group, qtbot):
    """Tab 顺序应跟随重排并跳过隐藏或禁用项。"""
    group = make_group([Button("一"), Button("二", is_disabled=True), Button("三"), Button("四")])
    first, _, third, fourth = group.buttons()
    third.hide()
    group.activateWindow()
    first.setFocus(Qt.FocusReason.TabFocusReason)
    until(qtbot, first.hasFocus)
    qtbot.keyClick(first, Qt.Key.Key_Tab)
    until(qtbot, fourth.hasFocus)
    qtbot.keyClick(fourth, Qt.Key.Key_Backtab)
    until(qtbot, first.hasFocus)


def test_tab_traversal_in_text_only_platform_focus_mode(make_group, qtbot, monkeypatch):
    """平台按钮默认仅 TabFocus 时仍能前后遍历组内成员。

    Args:
        make_group: 按钮组构造夹具。
        qtbot: Qt 交互夹具。
        monkeypatch: 模拟原生按钮初始化时的焦点策略。
    """
    native_init = QPushButton.__init__

    def init_with_platform_policy(button, *args, **kwargs):
        """模拟 macOS 原生样式设置的按钮焦点策略。

        Args:
            button: 正在初始化的按钮。
            *args: 原构造函数的位置参数。
            **kwargs: 原构造函数的关键字参数。
        """
        native_init(button, *args, **kwargs)
        button.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    monkeypatch.setattr(QPushButton, "__init__", init_with_platform_policy)
    hints = QApplication.styleHints()
    previous = hints.tabFocusBehavior()
    try:
        hints.setTabFocusBehavior(Qt.TabFocusBehavior.TabFocusTextControls)
        group = make_group(
            [Button("一"), Button("二", is_disabled=True), Button("三"), Button("四")]
        )
        first, _, third, fourth = group.buttons()
        assert first.focusPolicy() == fourth.focusPolicy() == Qt.FocusPolicy.StrongFocus
        third.hide()
        group.activateWindow()
        first.setFocus(Qt.FocusReason.TabFocusReason)
        until(qtbot, first.hasFocus)
        qtbot.keyClick(first, Qt.Key.Key_Tab)
        until(qtbot, fourth.hasFocus)
        qtbot.keyClick(fourth, Qt.Key.Key_Backtab)
        until(qtbot, first.hasFocus)
    finally:
        hints.setTabFocusBehavior(previous)


def test_parent_cycle_is_rejected_without_detaching_button(qtbot):
    """校验应阻止把按钮祖先加入其后代分组。"""
    ancestor = Button("祖先")
    qtbot.addWidget(ancestor)
    group = ButtonGroup(parent=ancestor)
    with pytest.raises(ValueError):
        group.add_button(ancestor)
    assert group.parentWidget() is ancestor and group.buttons() == []


@pytest.mark.parametrize(
    "name,value",
    [
        ("color", "unknown"),
        ("variant", "unknown"),
        ("size", "unknown"),
        ("radius", "unknown"),
        ("theme", "unknown"),
    ],
)
def test_invalid_group_options_raise(name, value, qtbot):
    """无效组级枚举应明确报错。"""
    with pytest.raises(ValueError):
        ButtonGroup(**{name: value})
    group = ButtonGroup()
    qtbot.addWidget(group)
    before = group.options()
    with pytest.raises(ValueError):
        getattr(group, f"set_{name}")(value)
    assert group.options() == before
