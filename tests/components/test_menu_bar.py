"""验证菜单栏的布局、键盘导航和原生数据投影。"""

import pytest
from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt
from PySide6.QtGui import QIcon, QKeyEvent, QPixmap
from PySide6.QtWidgets import QApplication, QLineEdit, QMenu, QVBoxLayout, QWidget

from hero_side_ui import Button, MenuBar, MenuBarGroup, Window
from hero_side_ui._shared.overlays import bounds
from hero_side_ui.components.menu_bar import menu_bar as menu_bar_module
from hero_side_ui.components.menu_bar._native import NativeMenuBar


def _groups():
    """构造含禁用项和子菜单的分类。

    Returns:
        测试使用的菜单分类。
    """
    return [
        MenuBarGroup("file", "文件", [("open", "打开")], access_key="f"),
        MenuBarGroup("inactive", "禁用", ["不可用"], enabled=False),
        MenuBarGroup(
            "edit",
            "编辑",
            [{"key": "format", "content": "格式", "children": [("bold", "加粗")]}],
            access_key="E",
        ),
    ]


@pytest.fixture
def inline_backend(monkeypatch):
    """在任意测试宿主上选择窗口内渲染路径。"""
    monkeypatch.setattr(menu_bar_module, "_uses_native_menu", lambda: False)


@pytest.fixture
def mounted(qtbot, inline_backend):
    """在独立窗口里挂载菜单栏和编辑框。

    Args:
        qtbot: Qt 测试助手。
        inline_backend: 固定选择窗口内渲染路径。

    Returns:
        窗口、菜单栏和编辑框。
    """
    window = QWidget()
    window.resize(720, 300)
    qtbot.addWidget(window)
    layout = QVBoxLayout(window)
    bar = MenuBar(_groups(), disable_animation=True)
    editor = QLineEdit("需要保持的选区")
    layout.addWidget(bar)
    layout.addWidget(editor)
    window.show()
    window.activateWindow()
    editor.setFocus()
    qtbot.waitUntil(editor.hasFocus)
    return window, bar, editor


def test_set_groups_validates_before_reusing_menus(qtbot):
    """分类和树的校验失败时保留原有数据。"""
    bar = MenuBar(_groups())
    qtbot.addWidget(bar)
    file = bar.menu("file")
    with pytest.raises(ValueError, match="duplicate"):
        bar.set_groups([MenuBarGroup("file", "改名", access_key="e"), _groups()[-1]])
    with pytest.raises(ValueError, match="duplicate menu key"):
        bar.set_groups([MenuBarGroup("file", "改名", ["重复", "重复"])])
    assert file.item_by_key("open") is not None
    bar.set_groups([MenuBarGroup("file", "新文件", ["新建"])])
    assert bar.menu("file") is file
    assert file.item_by_key("新建") is not None


def test_switch_submenu_and_emit_leaf_key(qtbot, mounted):
    """在分类间切换时连续发送分类，并转发子菜单的叶子键。"""
    _, bar, _ = mounted
    states, actions = [], []
    bar.active_menu_changed.connect(states.append)
    bar.action.connect(lambda *keys: actions.append(keys))
    assert bar.open_menu("file")
    root = bar.menu("file")._chain.root()
    anchor = bar._strip.buttons["file"]
    assert root._body_global().left() == anchor.mapToGlobal(anchor.rect().topLeft()).x()
    bar._strip.buttons["edit"].hovered.emit()
    assert states == ["file", "edit"]
    menu = bar.menu("edit")
    menu._activate("format")
    assert len(menu._chain.stack) == 2
    menu._activate("bold")
    assert actions == [("edit", "bold")]
    assert states == ["file", "edit", None]


def test_menu_and_submenu_can_extend_past_the_window(mounted, monkeypatch):
    """小窗口中的分类菜单仍对齐入口，子菜单在窗口外按首选方向展开。"""
    window, bar, _ = mounted
    window.resize(240, 140)
    screen = QRect(window.mapToGlobal(QPoint(-40, -40)), QSize(860, 500))
    monkeypatch.setattr(bounds, "screen_rect_at", lambda pos, fallback: screen)
    menu = bar.menu("edit")
    menu.set_min_width(260)
    assert bar.open_menu("edit")
    menu._activate("format")
    root, child = menu._chain.stack
    anchor = bar._strip.anchor("edit")
    assert root._body_global().left() == anchor.mapToGlobal(QPoint()).x()
    assert child.side == "right"
    assert child._body_global().left() > window.mapToGlobal(window.rect().topRight()).x()
    for layer in (root, child):
        assert screen.contains(layer._body_global())
        assert layer.mask().isEmpty()


def test_clicking_current_category_closes_and_restores_focus(qtbot, mounted):
    """同一分类的第二次点击收起菜单，保留编辑器选区。"""
    _, bar, editor = mounted
    editor.selectAll()
    anchor = bar._strip.buttons["file"]
    qtbot.mouseClick(anchor, Qt.MouseButton.LeftButton)
    assert bar.active_menu_key() == "file"
    qtbot.mouseClick(anchor, Qt.MouseButton.LeftButton)
    assert bar.active_menu_key() is None
    qtbot.waitUntil(editor.hasFocus)
    assert editor.selectedText() == editor.text()


def test_keyboard_navigation_skips_disabled_and_restores_focus(qtbot, mounted):
    """用 F10、方向键和 Esc 穿过分类与子菜单，再回到文本框。"""
    _, bar, editor = mounted
    qtbot.keyClick(editor, Qt.Key.Key_F10)
    qtbot.waitUntil(bar._strip.buttons["file"].hasFocus)
    qtbot.keyClick(bar._strip.buttons["file"], Qt.Key.Key_Right)
    assert bar._strip.buttons["edit"].hasFocus()
    qtbot.keyClick(bar._strip.buttons["edit"], Qt.Key.Key_Down)
    assert bar.active_menu_key() == "edit"
    menu = bar.menu("edit")
    qtbot.waitUntil(lambda: menu._chain.belongs(QApplication.focusWidget()))
    qtbot.keyClick(QApplication.focusWidget(), Qt.Key.Key_Right)
    assert len(menu._chain.stack) == 2
    qtbot.keyClick(QApplication.focusWidget(), Qt.Key.Key_Escape)
    assert menu.is_open()
    qtbot.waitUntil(lambda: menu._chain.belongs(QApplication.focusWidget()))
    qtbot.keyClick(QApplication.focusWidget(), Qt.Key.Key_Escape)
    assert bar.active_menu_key() is None
    qtbot.waitUntil(editor.hasFocus)


def test_access_key_opens_hidden_category(qtbot, mounted):
    """被收进溢出列表的分类仍可通过访问键直接打开。"""
    _, bar, editor = mounted
    bar.setFixedWidth(48)
    qtbot.waitUntil(lambda: "edit" in bar._strip.hidden_keys)
    assert bar._strip.overflow.isVisible()
    qtbot.keyClick(editor, Qt.Key.Key_E, Qt.KeyboardModifier.AltModifier)
    assert bar.active_menu_key() == "edit"
    bar.set_group_enabled("edit", False)
    assert bar.active_menu_key() is None
    assert not bar.open_menu("edit")


def test_holding_alt_shows_access_keys_without_moving_categories(qtbot, mounted):
    """按住 Alt 时在按钮下方显示键帽，松开后收起。"""
    window, bar, editor = mounted
    bar.set_group_enabled("edit", False)
    file = bar._strip.buttons["file"]
    geometry = file.geometry()
    qtbot.keyPress(editor, Qt.Key.Key_Alt)
    hints = bar._access_key_hints
    assert hints.isVisible()
    assert set(hints._badges) == {"F"}
    assert hints._badges["F"].isVisible()
    assert hints._badges["F"].y() >= file.mapTo(window, file.rect().bottomLeft()).y()
    assert file.geometry() == geometry
    qtbot.keyRelease(editor, Qt.Key.Key_Alt)
    assert bar._access_key_hints is None
    assert hints.isHidden()
    assert file.hasFocus()


def test_alt_chord_keeps_hints_until_release(qtbot, mounted):
    """访问键打开菜单后仍按 Alt 的物理释放时机收起提示。"""
    _, bar, editor = mounted
    qtbot.keyPress(editor, Qt.Key.Key_Alt)
    event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_E, Qt.KeyboardModifier.AltModifier, "e")
    QApplication.sendEvent(editor, event)
    assert bar.active_menu_key() == "edit"
    assert bar._access_key_hints.isVisible()
    menu = bar.menu("edit")
    qtbot.waitUntil(lambda: menu._chain.belongs(QApplication.focusWidget()))
    qtbot.keyRelease(QApplication.focusWidget(), Qt.Key.Key_Alt)
    assert bar._access_key_hints is None
    assert menu.is_open()


def test_alt_hints_follow_overflow_and_clear_on_deactivation(qtbot, mounted):
    """窄窗口把访问键放进溢出列表，应用失活后清除。"""
    _, bar, editor = mounted
    qtbot.keyPress(editor, Qt.Key.Key_Alt)
    assert "E" in bar._access_key_hints._badges
    bar.setFixedWidth(48)
    qtbot.waitUntil(lambda: "edit" in bar._strip.hidden_keys)
    assert "E" not in bar._access_key_hints._badges
    item = bar._overflow_menu.item_by_key("edit")
    assert item._values["shortcut"] == "E"
    bar.eventFilter(QApplication.instance(), QEvent(QEvent.Type.ApplicationDeactivate))
    assert bar._access_key_hints is None
    assert item._values["shortcut"] is None


def test_top_level_categories_measure_their_labels(qtbot, mounted):
    """短分类按标题文字收窄，长分类可以自然增长。"""
    _, bar, _ = mounted
    standard = Button("文件", size="md", color="default", variant="flat")
    qtbot.addWidget(standard)
    short = bar._strip.buttons["file"]
    assert short.font().pixelSize() == standard.font().pixelSize()
    assert short.width() < standard.sizeHint().width()
    assert short.height() < standard.sizeHint().height()
    bar.set_groups([MenuBarGroup("file", "更长的文件分类", ["打开"])])
    assert bar._strip.buttons["file"].width() > short.width()


def test_extension_widgets_can_be_reused(qtbot, mounted):
    """移除附加控件后，调用方可重新把它加到其他布局。"""
    _, bar, _ = mounted
    control = QLineEdit()
    bar.set_leading(control)
    with pytest.raises(ValueError, match="position"):
        bar.set_trailing(control)
    bar.set_leading(None)
    assert control.parentWidget() is None
    assert not control.isVisible()
    bar.set_trailing(control)
    assert bar.isAncestorOf(control)


def test_window_places_menu_for_configured_system(qtbot, inline_backend):
    """检查 Windows 与 Linux 样式的菜单槽布局。

    Args:
        qtbot: Qt 测试助手。
        inline_backend: 固定选择窗口内渲染路径。
    """
    window = Window(system="windows", width=440)
    qtbot.addWidget(window)
    bar = MenuBar(_groups())
    window.set_menu_bar(bar)
    window.setWindowTitle("用于验证省略和图标空间的窗口标题")
    icon = QPixmap(16, 16)
    icon.fill(Qt.GlobalColor.blue)
    window.setWindowIcon(QIcon(icon))
    window.show()
    qtbot.waitUntil(bar.isVisible)
    title = window._title_bar
    assert window.menu_bar_widget() is bar
    assert title.slot("menu").content() is bar
    assert title.slot("left").geometry().right() < title.slot("menu").x()
    assert title.slot("menu").geometry().right() < title.controls().x()
    assert not window._menu_row.isVisible()
    window.set_title_text_visible(False)
    assert window.windowTitle()
    assert window._default_title._text.isHidden()
    assert not window._default_title._icon_label.isHidden()
    window.set_system("linux")
    assert window._menu_row.content() is bar
    assert window._menu_row.y() == title.geometry().bottom() + 1
    assert title.slot("menu").content() is None
    window.set_menu_bar(None)
    assert window.menu_bar_widget() is None
    assert window._menu_row.isHidden()


def test_native_conversion_uses_live_model_without_registering_shortcuts(qtbot):
    """把原生可表达的状态和点击回调投影为 QMenu/QAction。"""
    bar = MenuBar(_groups())
    qtbot.addWidget(bar)
    menu = bar.menu("file")
    menu.set_items(
        [
            {"key": "open", "content": "打开", "shortcut": "Ctrl+O"},
            {"key": "save", "content": "保存", "children": [("save-as", "另存为")]},
        ]
    )
    menu.set_selection_mode("multiple")
    menu.set_selected_keys(["open"])
    menu.set_disabled_keys(["save"])
    native = QMenu(bar)
    NativeMenuBar._fill(native, menu)
    first, second = native.actions()
    assert first.isCheckable() and first.isChecked()
    assert first.shortcut().isEmpty()
    assert not second.isEnabled()
    assert second.menu().actions()[0].isCheckable()
    actions = []
    bar.action.connect(lambda *keys: actions.append(keys))
    first.trigger()
    assert actions == [("file", "open")]
    assert menu.selected_keys() == set()


def test_failed_popup_keeps_existing_menu(qtbot, mounted):
    """禁用菜单时，其他分类的会话仍可正常使用。"""
    _, bar, _ = mounted
    assert bar.open_menu("file")
    assert not bar.open_menu("inactive")
    assert bar.active_menu_key() == "file"
    with pytest.raises(ValueError, match="alignment"):
        bar.menu("edit").popup_near(QRect(0, 0, 20, 20), alignment="invalid")
    bar._strip.buttons["file"].event(QEvent(QEvent.Type.Leave))
    assert bar.active_menu_key() == "file"


def test_opening_callback_can_switch_category(mounted):
    """弹出前切换分类时保留最新会话。"""
    _, bar, _ = mounted
    bar.menu("file").about_to_show.connect(lambda _: bar.open_menu("edit"))
    assert not bar.open_menu("file")
    assert bar.active_menu_key() == "edit"
    assert bar.menu("edit").is_open()


def test_native_bridge_tracks_owner_and_live_model(qtbot, monkeypatch):
    """检查原生桥接的窗口归属、动态动作和卸载。

    Args:
        qtbot: Qt 测试助手。
        monkeypatch: 其他平台上仅启用 Qt 菜单投影，用于验证桥接逻辑。
    """
    cocoa = QApplication.platformName() == "cocoa"
    if not cocoa:
        monkeypatch.setattr(menu_bar_module, "_uses_native_menu", lambda: True)
    window = Window()
    qtbot.addWidget(window)
    bar = MenuBar(_groups())
    window.set_menu_bar(bar)
    window.show()
    qtbot.waitUntil(lambda: bar._native._bar is not None)
    bridge = bar._native
    if cocoa:
        assert bridge._bar.isNativeMenuBar()
    assert bridge._bar.window() is window
    assert not bridge._bar.isVisible()
    assert [action.text() for action in bridge._bar.actions()] == ["文件", "禁用", "编辑"]
    assert bar.height() == 0

    menu = bar.menu("file")
    native = bridge._menus["file"]
    menu.about_to_show.connect(lambda _: menu.set_disabled_keys(["open"]))
    native.aboutToShow.emit()
    assert bar.active_menu_key() == "file"
    assert not native.actions()[0].isEnabled()
    native.aboutToHide.emit()
    qtbot.waitUntil(lambda: bar.active_menu_key() is None)
    window.set_menu_bar(None)
    assert bridge._bar is None


def test_window_keeps_narrow_menu_entry_inside_caption(qtbot, inline_backend):
    """窄标题栏仍保留溢出入口和完整的窗口按钮。

    Args:
        qtbot: Qt 测试助手。
        inline_backend: 固定选择窗口内渲染路径。
    """
    window = Window(system="windows", width=300, title_bar_height=24)
    qtbot.addWidget(window)
    window.setWindowTitle("很长的标题" * 12)
    bar = MenuBar([MenuBarGroup(str(i), f"很长的分类 {i}", ["命令"]) for i in range(5)], size="lg")
    window.set_menu_bar(bar)
    window.show()
    overflow = bar._strip.overflow
    qtbot.waitUntil(overflow.isVisible)
    title_bar = window._title_bar
    position = overflow.mapTo(title_bar, overflow.rect().bottomRight())
    assert title_bar.rect().contains(position)
    assert position.x() < title_bar.controls().x()
    assert bar._strip.height() <= title_bar.height()
    assert bar.open_menu("4")
    assert title_bar.rect().contains(overflow.mapTo(title_bar, overflow.rect().bottomRight()))
