"""验证统一文本右键菜单的路由、编辑语义与生命周期。"""

import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QContextMenuEvent, QFocusEvent
from PySide6.QtWidgets import (
    QApplication,
    QLineEdit,
    QPlainTextEdit,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import delete, isValid

from hero_side_ui import (
    Autocomplete,
    CodeBlock,
    CodeEditor,
    ContextMenu,
    ContextMenuProvider,
    HeroSideUIProvider,
    Input,
    Markdown,
    NumberInput,
    Select,
    Text,
    Textarea,
)
from tests._waits import flush


@pytest.fixture
def host(qtbot):
    """启用自动菜单并在用例结束时释放全局设施。

    Args:
        qtbot: Qt 测试夹具。

    Yields:
        用于容纳文本组件的可见宿主。
    """
    HeroSideUIProvider.setup(filter_libpng_warnings=False)
    widget = QWidget()
    widget.resize(640, 480)
    QVBoxLayout(widget)
    qtbot.addWidget(widget)
    widget.show()
    yield widget
    HeroSideUIProvider.teardown()
    flush(qtbot)


def open_menu(widget, host):
    """经真实 Qt 菜单事件触发自动路由。

    Args:
        widget: 目标编辑器或标签。
        host: 测试宿主。

    Returns:
        当前统一菜单控制器。
    """
    if widget.parentWidget() is None:
        host.layout().addWidget(widget)
    widget.setFocus()
    receiver = widget.viewport() if hasattr(widget, "viewport") else widget
    local = QPoint(8, 8)
    event = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, local, receiver.mapToGlobal(local))
    QApplication.sendEvent(receiver, event)
    router = ContextMenuProvider._instance
    assert router._renderer is not None
    assert router._renderer.menu.is_open()
    return router._renderer.menu


def activate(menu, key):
    """通过菜单行的激活信号执行动作。

    Args:
        menu: 已打开的统一菜单。
        key: 目标动作键。
    """
    menu.item_by_key(key).activated.emit(key)


@pytest.mark.parametrize("kind", [Input, Textarea, CodeEditor])
def test_editors_copy_cut_paste_undo_redo(kind, host):
    """三类编辑器共享菜单，操作仍由 Qt 原控件执行。"""
    component = kind(value="hello")
    host.layout().addWidget(component)
    editor = (
        component.findChild(QLineEdit)
        if kind is Input
        else component.findChild(QTextEdit if kind is Textarea else QPlainTextEdit)
    )
    editor.selectAll()
    menu = open_menu(editor, host)
    activate(menu, "edit-copy")
    assert QApplication.clipboard().text() == "hello"
    menu = open_menu(editor, host)
    activate(menu, "edit-cut")
    text = editor.text if kind is Input else editor.toPlainText
    assert text() == ""
    menu = open_menu(editor, host)
    assert menu.item_by_key("edit-undo").isEnabled()
    activate(menu, "edit-undo")
    assert text() == "hello"
    menu = open_menu(editor, host)
    activate(menu, "edit-redo")
    assert text() == ""
    QApplication.clipboard().setText("world")
    menu = open_menu(editor, host)
    activate(menu, "edit-paste")
    assert text() == "world"
    menu = open_menu(editor, host)
    activate(menu, "select-all")
    menu = open_menu(editor, host)
    activate(menu, "edit-delete")
    assert text() == ""


def test_action_states_refresh_from_selection_and_clipboard(host):
    """每次打开重新读取选区和剪贴板。"""
    field = Input(value="hello")
    host.layout().addWidget(field)
    QApplication.clipboard().clear()
    menu = open_menu(field.line_edit, host)
    assert not menu.item_by_key("edit-copy").isEnabled()
    assert not menu.item_by_key("edit-paste").isEnabled()
    menu.close()
    field.line_edit.selectAll()
    QApplication.clipboard().setText("new")
    menu = open_menu(field.line_edit, host)
    assert menu.item_by_key("edit-copy").isEnabled()
    assert menu.item_by_key("edit-paste").isEnabled()


@pytest.mark.parametrize("kind", [Input, Textarea, CodeEditor])
def test_standard_action_order(kind, host):
    """中间编辑动作固定按复制、粘贴、剪切排列。"""
    component = kind(value="hello")
    host.layout().addWidget(component)
    editor = (
        component.findChild(QLineEdit)
        or component.findChild(QTextEdit)
        or component.findChild(QPlainTextEdit)
    )
    menu = open_menu(editor, host)
    assert [item.key() for item in menu.items()] == [
        "edit-undo",
        "edit-redo",
        "edit-copy",
        "edit-paste",
        "edit-cut",
        "edit-delete",
        "select-all",
    ]
    assert "Delete" in [
        label.text() for label in menu.item_by_key("edit-delete").findChildren(Text)
    ]


def test_delete_key_uses_editor_behavior(host, qtbot):
    """删除键会删除选区并保留撤销能力。"""
    field = Input(value="hello")
    host.layout().addWidget(field)
    field.line_edit.setSelection(1, 3)
    qtbot.keyClick(field.line_edit, Qt.Key.Key_Delete)
    assert field.line_edit.text() == "ho"
    menu = open_menu(field.line_edit, host)
    activate(menu, "edit-undo")
    assert field.line_edit.text() == "hello"


@pytest.mark.parametrize("kind", [Input, Textarea, CodeEditor])
def test_readonly_keeps_copy_without_editing(kind, host):
    """只读组件保留复制并沿用 Qt 的动作裁剪。"""
    component = kind(value="readonly")
    host.layout().addWidget(component)
    editor = (
        component.findChild(QLineEdit)
        or component.findChild(QTextEdit)
        or component.findChild(QPlainTextEdit)
    )
    editor.setReadOnly(True)
    editor.selectAll()
    menu = open_menu(editor, host)
    assert menu.item_by_key("edit-copy").isEnabled()
    assert menu.item_by_key("edit-cut") is None
    assert menu.item_by_key("edit-paste") is None
    activate(menu, "edit-copy")
    assert QApplication.clipboard().text() == "readonly"


@pytest.mark.parametrize(
    "mode",
    [QLineEdit.EchoMode.Password, QLineEdit.EchoMode.NoEcho, QLineEdit.EchoMode.PasswordEchoOnEdit],
)
def test_password_cannot_copy_or_cut(mode, host):
    """密码模式遵循 Qt 的复制与剪切限制。"""
    field = Input(value="secret")
    host.layout().addWidget(field)
    field.line_edit.setEchoMode(mode)
    field.line_edit.selectAll()
    QApplication.clipboard().setText("keep")
    menu = open_menu(field.line_edit, host)
    for key in ("edit-copy", "edit-cut"):
        assert not menu.item_by_key(key).isEnabled()
        activate(menu, key)
    assert QApplication.clipboard().text() == "keep"
    assert field.line_edit.text() == "secret"


@pytest.mark.parametrize(
    "text,rich,expected",
    [
        ("你好😀 world", False, "你好😀 world"),
        ("<b>你好😀</b> &amp; 世界", True, "你好😀 & 世界"),
        ("literal &amp; plain", False, "literal &amp; plain"),
    ],
)
def test_text_select_all_and_copy_plain_text(text, rich, expected, host):
    """全选正确处理富文本、实体和 UTF-16 字符。"""
    label = Text(text, rich_text=rich)
    menu = open_menu(label, host)
    assert not menu.item_by_key("edit-copy").isEnabled()
    activate(menu, "select-all")
    assert label.selectedText() == expected
    menu = open_menu(label, host)
    QApplication.sendEvent(
        label, QFocusEvent(QEvent.Type.FocusOut, Qt.FocusReason.ActiveWindowFocusReason)
    )
    assert label.selectedText() == expected
    activate(menu, "edit-copy")
    assert QApplication.clipboard().text() == expected


def test_right_button_preserves_text_selection(host, qtbot):
    """右键按下不会先清掉标签已选内容。"""
    label = Text("selected text")
    host.layout().addWidget(label)
    label.setSelection(0, 8)
    qtbot.mousePress(label, Qt.MouseButton.RightButton)
    qtbot.mouseRelease(label, Qt.MouseButton.RightButton)
    assert label.selectedText() == "selected"
    menu = open_menu(label, host)
    activate(menu, "edit-copy")
    assert QApplication.clipboard().text() == "selected"


@pytest.mark.parametrize("kind", [NumberInput, Autocomplete, CodeBlock, Markdown])
def test_composite_components_reuse_registered_leaves(kind, host):
    """复合组件通过内部编辑器或 Text 自动接入。"""
    component = kind() if kind in (NumberInput, Autocomplete) else kind("example")
    host.layout().addWidget(component)
    candidates = component.findChildren(QLineEdit) + component.findChildren(Text)
    source = next(
        w
        for w in candidates
        if w in ContextMenuProvider._targets
        and (
            isinstance(w, QLineEdit)
            or w.textInteractionFlags() & Qt.TextInteractionFlag.TextSelectableByMouse
        )
    )
    open_menu(source, host)


@pytest.mark.parametrize("policy", ["native", "disabled"])
def test_policy_inherits_and_resets_without_changing_qt_policy(policy, host):
    """复合组件策略向下继承，auto 恢复默认行为。"""
    field = Input()
    host.layout().addWidget(field)
    editor = field.line_edit
    ContextMenuProvider.set_policy(field, policy)
    assert ContextMenuProvider.policy(editor) == policy
    event = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, QPoint(), QPoint())
    assert ContextMenuProvider._instance.eventFilter(editor, event) == (policy == "disabled")
    assert editor.contextMenuPolicy() == Qt.ContextMenuPolicy.DefaultContextMenu
    ContextMenuProvider.set_policy(field)
    assert ContextMenuProvider.policy(editor) == "auto"
    open_menu(editor, host)


@pytest.mark.parametrize(
    "policy",
    [
        Qt.ContextMenuPolicy.NoContextMenu,
        Qt.ContextMenuPolicy.PreventContextMenu,
        Qt.ContextMenuPolicy.CustomContextMenu,
    ],
)
def test_existing_qt_context_policy_has_priority(policy, host):
    """尊重 Qt 已有的禁用与自定义策略。"""
    field = Input()
    host.layout().addWidget(field)
    field.line_edit.setContextMenuPolicy(policy)
    event = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, QPoint(), QPoint())
    assert not ContextMenuProvider._instance.eventFilter(field.line_edit, event)


def test_select_intentionally_disables_editor_menu(host):
    """Select 的展示输入框继续保持原有禁用策略。"""
    select = Select(items=[("one", "One")])
    host.layout().addWidget(select)
    editor = select.findChild(QLineEdit)
    event = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, QPoint(), QPoint())
    assert not ContextMenuProvider._instance.eventFilter(editor, event)


def test_explicit_menu_wins_and_detach_restores_default(host):
    """手动挂接优先于自动菜单，解除后立即恢复。"""
    field = Input()
    host.layout().addWidget(field)
    custom = ContextMenu(target=field, items=[("custom", "自定义")], parent=field)
    local = QPoint(4, 4)
    QApplication.sendEvent(
        field.line_edit,
        QContextMenuEvent(
            QContextMenuEvent.Reason.Mouse, local, field.line_edit.mapToGlobal(local)
        ),
    )
    assert custom.is_open()
    custom.close()
    custom.detach(field)
    open_menu(field.line_edit, host)
    custom.attach(field)
    delete(custom)
    open_menu(field.line_edit, host)


@pytest.mark.parametrize(
    "key,modifiers",
    [
        (Qt.Key.Key_Menu, Qt.KeyboardModifier.NoModifier),
        (Qt.Key.Key_F10, Qt.KeyboardModifier.ShiftModifier),
    ],
)
def test_keyboard_deduplicates_followup_context_event(key, modifiers, host, qtbot):
    """菜单快捷键与平台补发事件只打开一次。"""
    field = Input(value="cursor")
    host.layout().addWidget(field)
    field.line_edit.setFocus()
    qtbot.keyClick(field.line_edit, key, modifiers)
    renderer = ContextMenuProvider._instance._renderer
    assert renderer.menu.is_open()
    opened = []
    renderer.menu.opened.connect(lambda: opened.append(True))
    QApplication.sendEvent(
        field.line_edit, QContextMenuEvent(QContextMenuEvent.Reason.Keyboard, QPoint(), QPoint())
    )
    assert opened == []


def test_unregistered_native_widget_is_untouched(host):
    """原生控件需主动登记，避免影响宿主其他界面。"""
    editor = QLineEdit(host)
    event = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, QPoint(), QPoint())
    router = ContextMenuProvider._instance
    assert not router.eventFilter(editor, event)
    ContextMenuProvider.register(editor)
    open_menu(editor, host)
    ContextMenuProvider.unregister(editor)
    assert not router.eventFilter(editor, event)


def test_nonselectable_text_is_untouched(host):
    """不可选择标签不产生无用菜单。"""
    label = Text("label", selectable=False, parent=host)
    event = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, QPoint(), QPoint())
    assert not ContextMenuProvider._instance.eventFilter(label, event)


def test_teardown_reenable_and_source_destruction(host, qtbot):
    """关闭设施与销毁来源后不再访问失效 Qt 对象。"""
    label = Text("hello")
    menu = open_menu(label, host)
    delete(label)
    assert not menu.is_open()
    flush(qtbot)
    HeroSideUIProvider.teardown()
    flush(qtbot)
    assert not isValid(menu)
    HeroSideUIProvider.setup(context_menu=False, filter_libpng_warnings=False)
    assert not ContextMenuProvider._instance._enabled
    field = Input(parent=host)
    ContextMenuProvider.apply_global()
    open_menu(field.line_edit, host)


@pytest.mark.parametrize("kind", [Input, Textarea, CodeEditor])
def test_editor_destroyed_while_menu_open(kind, host, qtbot):
    """来源编辑器先销毁时仍能安全释放 Qt 动作容器。"""
    component = kind(value="hello")
    host.layout().addWidget(component)
    editor = (
        component.findChild(QLineEdit)
        or component.findChild(QTextEdit)
        or component.findChild(QPlainTextEdit)
    )
    menu = open_menu(editor, host)
    delete(component)
    flush(qtbot)
    assert not menu.is_open()


def test_invalid_configuration_fails_early(host):
    """错误配置在修改策略前报错。"""
    with pytest.raises(ValueError):
        ContextMenuProvider.set_policy(host, "unknown")
    with pytest.raises(TypeError):
        ContextMenuProvider.set_policy(None)
    with pytest.raises(TypeError):
        ContextMenuProvider.register(host)


def test_global_options_reach_automatic_menus(host):
    """全局配置沿用现有菜单的外观与行为参数。"""
    options = {
        "variant": "flat",
        "color": "primary",
        "size": "lg",
        "radius": "full",
        "shadow": "lg",
        "min_width": 180,
        "max_width": 300,
        "max_height": 240,
        "overflow": "truncate",
        "close_on_scroll": False,
        "disable_animation": True,
    }
    HeroSideUIProvider.setup(context_menu_options=options, filter_libpng_warnings=False)
    menu = open_menu(Text("全局配置"), host)
    for key, value in options.items():
        assert getattr(menu, f"_{key}") == value


def test_global_options_replace_active_menu_and_reset_defaults(host, qtbot):
    """重新 setup 会结束当前会话并替换配置，不叠加旧选项。"""
    label = Text("重新配置")
    old = open_menu(label, host)
    HeroSideUIProvider.setup(
        context_menu_options={"size": "lg", "shadow": "none"}, filter_libpng_warnings=False
    )
    assert not old.is_open()
    flush(qtbot)
    assert not isValid(old)
    menu = open_menu(label, host)
    assert menu._size == "lg" and menu._shadow == "none"
    HeroSideUIProvider.setup(context_menu_options={"radius": "lg"}, filter_libpng_warnings=False)
    menu = open_menu(label, host)
    assert menu._size == "md" and menu._shadow == "md" and menu._radius == "lg"
    HeroSideUIProvider.setup(filter_libpng_warnings=False)
    assert open_menu(label, host)._radius == "md"


def test_global_options_do_not_override_manual_menu(host):
    """手动菜单继续使用实例配置，自动菜单不抢事件。"""
    HeroSideUIProvider.setup(
        context_menu_options={"size": "lg", "color": "danger"}, filter_libpng_warnings=False
    )
    label = Text("自定义", parent=host)
    menu = ContextMenu(target=label, items=["业务动作"], size="sm", parent=label)
    point = QPoint(8, 8)
    QApplication.sendEvent(
        label, QContextMenuEvent(QContextMenuEvent.Reason.Mouse, point, label.mapToGlobal(point))
    )
    assert menu.is_open() and menu._size == "sm" and menu._color == "default"


def test_global_options_invalid_config_keeps_theme_and_active_menu(host):
    """配置错误时主题与已打开的菜单均不发生变化。"""
    from hero_side_ui.themes import RADIUS

    menu = open_menu(Text("保持当前配置"), host)
    with pytest.raises(ValueError, match="context_menu_options"):
        HeroSideUIProvider.setup(
            radius={"sm": 1, "md": 2, "lg": 3}, context_menu_options={"size": "invalid"}
        )
    assert RADIUS["sm"] == "4px" and menu.is_open()
    with pytest.raises(ValueError) as error:
        HeroSideUIProvider.setup(
            radius={"sm": 9, "md": 1, "lg": 2},
            context_menu="bad",
            context_menu_options={"size": "invalid"},
        )
    assert "radius" in str(error.value) and "context_menu" in str(error.value)
    assert menu.is_open()


def test_global_options_survive_runtime_switch_and_reset_on_teardown(host):
    """运行期间开关保留配置，完整 teardown 后恢复默认。"""
    HeroSideUIProvider.setup(
        context_menu=False, context_menu_options={"size": "lg"}, filter_libpng_warnings=False
    )
    label = Text("运行时启用")
    host.layout().addWidget(label)
    ContextMenuProvider.apply_global()
    assert open_menu(label, host)._size == "lg"
    ContextMenuProvider.disable_global()
    ContextMenuProvider.apply_global()
    assert open_menu(label, host)._size == "lg"
    HeroSideUIProvider.teardown()
    ContextMenuProvider.apply_global()
    assert open_menu(label, host)._size == "md"
