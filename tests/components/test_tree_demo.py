"""验证实际 Tree 示例的操作链路。"""

import ctypes
import importlib
import runpy
import sys
from pathlib import Path
from threading import Event

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from hero_side_ui import Button, HeroSideUIProvider, Select, Switch
from tests._waits import flush, popup_ready, until


def _show_tree_demo(qtbot):
    """加载并显示由夹具管理的真实示例。"""
    path = Path(__file__).resolve().parents[2] / "examples" / "tree" / "demo.py"
    demo = runpy.run_path(str(path), run_name="tree_demo")["TreeDemo"]()
    qtbot.addWidget(demo)
    demo.show()
    demo.activateWindow()
    flush(qtbot)
    return demo


def test_demo_composes_controls_and_node_context_menu(qtbot, monkeypatch):
    """操作真实示例的选择器、增删节点和右键动作。"""
    HeroSideUIProvider.setup(filter_libpng_warnings=False)
    demo = _show_tree_demo(qtbot)
    try:
        popover_module = importlib.import_module("hero_side_ui.components.popover.popover")
        shown = []
        monkeypatch.setattr(popover_module, "suppress_native_frame", shown.append)
        shadow = demo.findChild(Switch)
        assert not shadow.isChecked()
        assert demo.files._scroll.effective_visibility == "none"
        demo.files.expand_all()
        until(qtbot, lambda: demo.files._scroll.verticalScrollBar().maximum() > 0)
        qtbot.mouseClick(shadow, Qt.MouseButton.LeftButton)
        assert demo.files._scroll.effective_visibility != "none"
        qtbot.mouseClick(shadow, Qt.MouseButton.LeftButton)
        assert demo.files._scroll.effective_visibility == "none"
        demo.files.set_expanded_keys({"project", "src"})
        variants = next(
            select for select in demo.findChildren(Select) if select.selected_key() == "faded"
        )
        variants.open()
        flush(qtbot)
        assert shown == [variants._popover]
        qtbot.mouseClick(variants.item_by_key("shadow"), Qt.MouseButton.LeftButton)
        assert demo.files._appearance["variant"] == "shadow"
        until(qtbot, lambda: not variants.is_open())
        project = demo.files._views["project"].row
        qtbot.keyClick(project, Qt.Key.Key_Menu)
        default_menu = demo.files._context_menu
        assert default_menu.is_open() and not demo.menu.is_open()
        assert [item.key() for item in default_menu.items()] == [
            "expand",
            "collapse",
            "expand_all",
            "collapse_all",
            "check",
        ]
        default_menu.close()
        qtbot.mouseClick(demo.custom_menu_switch, Qt.MouseButton.LeftButton)
        assert demo.custom_menu_switch.isChecked()
        add = next(button for button in demo.findChildren(Button) if button.text() == "添加文件")
        qtbot.mouseClick(add, Qt.MouseButton.LeftButton)
        assert demo.files.item_by_key("draft-1.txt") is not None
        draft = demo.files._views["draft-1.txt"].row
        qtbot.keyClick(draft, Qt.Key.Key_Menu)
        assert demo.menu.is_open()
        demo.menu.item_by_key("copy").activated.emit("copy")
        assert QApplication.clipboard().text() == "project/src/draft-1.txt"
        assert demo.files.focus_item("draft-1.txt")
        qtbot.keyClick(draft, Qt.Key.Key_Menu)
        assert demo.menu.is_open()
        demo.menu.item_by_key("remove").activated.emit("remove")
        assert demo.files.item_by_key("draft-1.txt") is None
        demo.outline.focus_item("examples")
        row = demo.outline._views["examples"].row
        qtbot.keyClick(row, Qt.Key.Key_Space)
        assert demo.outline.checked_keys() == {"chapter", "examples"}
        demo.files.set_item_expanded("widgets", True)
        demo.files.focus_item("main.py")
        qtbot.keyClick(demo.files._views["main.py"].row, Qt.Key.Key_Menu)
        assert demo.menu.is_open()
        demo.close()
        flush(qtbot)
        assert not demo.menu.is_open()
    finally:
        HeroSideUIProvider.teardown()
        flush(qtbot)


def test_demo_locates_node_after_expanding_the_tree(qtbot):
    """点击原生示例的定位操作，先看到分支展开，再滚入并聚焦目标。"""
    HeroSideUIProvider.setup(filter_libpng_warnings=False)
    demo = _show_tree_demo(qtbot)
    try:
        button = next(button for button in demo.findChildren(Button) if button.text() == "定位节点")
        qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
        branch = demo.files._views["widgets"]
        assert branch.effect.is_animating
        assert demo.files._scroll_anim is None
        assert demo.files.expanded_keys() == demo.files._model.branches
        until(qtbot, lambda: demo.files.focused_key() == "widget-19")
        viewport = demo.files._scroll.viewport()
        target = demo.files._views["widget-19"].row
        assert viewport.rect().contains(target.mapTo(viewport, target.rect().center()))
    finally:
        demo.close()
        HeroSideUIProvider.teardown()
        flush(qtbot)


def test_demo_bulk_collapse_keeps_rows_anchored_throughout(qtbot):
    """高窗口批量收起期间，根节点保持原位，子行按自然高度被裁剪。"""
    HeroSideUIProvider.setup(theme="dark", filter_libpng_warnings=False)
    demo = _show_tree_demo(qtbot)
    tree = demo.files
    try:
        demo.resize(958, 1438)
        buttons = {button.text(): button for button in demo.findChildren(Button)}
        qtbot.mouseClick(buttons["全部展开"], Qt.MouseButton.LeftButton)
        until(qtbot, lambda: not tree._views["widgets"].effect.is_animating)
        flush(qtbot)
        root = tree._views["project"]
        viewport = tree._scroll.viewport()
        rows = [tree._views[key].row for key in ("project", "src", "main.py", "settings.py")]

        def geometry():
            """记录从视口观察到的行位置和尺寸。"""
            return tuple((row.mapTo(viewport, QPoint()), row.size()) for row in rows)

        expected = geometry()
        qtbot.mouseClick(buttons["全部收起"], Qt.MouseButton.LeftButton)
        assert root.effect.is_animating
        animation = root.effect._height_anim
        animation.pause()
        for step in range(1, 10):
            animation.setCurrentTime(animation.duration() * step // 10)
            # 子布局可能比滚动区先收到更新，验证中间布局也不会分配多余空白。
            root.column.activate()
            assert geometry() == expected
            flush(qtbot)
            assert geometry() == expected
        animation.resume()
        animation.setCurrentTime(animation.duration())
        until(qtbot, root.wrapper.isHidden)
        assert geometry()[0] == expected[0]
    finally:
        demo.close()
        HeroSideUIProvider.teardown()
        flush(qtbot)


def test_demo_browses_real_directories_from_path_input(qtbot, tmp_path, monkeypatch):
    """路径支持家目录、键盘提交、逐层展开和从树里选择文件夹。"""
    folder = tmp_path / "带 空格的文件夹"
    folder.mkdir()
    empty_folder = tmp_path / "空目录"
    empty_folder.mkdir()
    (tmp_path / "a.txt").touch()
    HeroSideUIProvider.setup(filter_libpng_warnings=False)
    demo = _show_tree_demo(qtbot)
    release_read = Event()
    try:
        demo.tabs.set_selected("directory")
        browser = demo.directory_browser
        tree = browser.tree
        assert browser.isVisible()
        assert browser.path_input.text() == "~"
        until(qtbot, lambda: browser.directory == Path.home().resolve())

        browser.path_input.set_value(str(tmp_path))
        qtbot.keyClick(browser.path_input.line_edit, Qt.Key.Key_Return)
        folder_key = str(folder.resolve())
        until(qtbot, lambda: browser.directory == tmp_path.resolve())
        assert [node.title for node in tree.items()] == [folder.name, empty_folder.name, "a.txt"]
        empty_key = str(empty_folder.resolve())
        empty_branch = tree._views[empty_key]
        visible = tree.visible_keys()
        qtbot.mouseClick(empty_branch.row.disclosure, Qt.MouseButton.LeftButton)
        until(qtbot, lambda: empty_branch.row.disclosure.angle() == 90)
        assert tree.expanded_keys() == {empty_key}
        assert tree.visible_keys() == visible and empty_branch.wrapper is None
        qtbot.mouseClick(empty_branch.row, Qt.MouseButton.LeftButton)
        assert browser.open_selected.isEnabled()
        qtbot.mouseClick(empty_branch.row.disclosure, Qt.MouseButton.LeftButton)
        assert not tree.expanded_keys()

        child = folder / "新增文件.txt"
        child.touch()
        assert tree.item_by_key(str(child.resolve())) is None
        namespace = browser._update_expanded.__func__.__globals__
        reader = namespace["_read_directory"]

        def read(path):
            """暂停子目录读取，验证窗口能在等待期间显示 Spinner。"""
            if path == folder.resolve():
                assert release_read.wait(20)
            return reader(path)

        monkeypatch.setitem(namespace, "_read_directory", read)
        disclosure = tree._views[folder_key].row.disclosure
        qtbot.mouseClick(disclosure, Qt.MouseButton.LeftButton)
        until(qtbot, browser.loading.isVisible)
        assert not tree.expanded_keys()
        release_read.set()
        until(qtbot, lambda: tree.expanded_keys() == {folder_key})
        assert not browser.loading.isVisible()
        assert tree._views[folder_key].row.disclosure is disclosure
        assert tree.item_by_key(str(child.resolve())).title == child.name
        until(qtbot, lambda: tree._views[folder_key].row.disclosure.angle() == 90)

        qtbot.mouseClick(tree._views[folder_key].row, Qt.MouseButton.LeftButton)
        assert browser.open_selected.isEnabled()
        qtbot.mouseClick(browser.open_selected, Qt.MouseButton.LeftButton)
        until(qtbot, lambda: browser.directory == folder.resolve())
        assert browser.path_input.text() == folder_key
        assert [node.title for node in tree.items()] == [child.name]

        browser.path_input.set_value(str(folder / "不存在"))
        qtbot.keyClick(browser.path_input.line_edit, Qt.Key.Key_Return)
        until(qtbot, lambda: browser.status.text() == "目录不存在")
        assert browser.directory == folder.resolve()
        assert [node.title for node in tree.items()] == [child.name]
    finally:
        release_read.set()
        demo.close()
        HeroSideUIProvider.teardown()
        flush(qtbot)


def test_demo_directory_bulk_collapse_cancels_pending_expansion(qtbot, tmp_path, monkeypatch):
    """真实目录的批量展开限流，等待时折叠全部不会被迟到结果反向展开。"""
    root = tmp_path.resolve()
    for index in range(6):
        folder = root / f"folder-{index}"
        folder.mkdir()
        (folder / "file.txt").touch()

    HeroSideUIProvider.setup(filter_libpng_warnings=False)
    demo = _show_tree_demo(qtbot)
    release_read = Event()
    started = set()
    try:
        demo.tabs.set_selected("directory")
        browser = demo.directory_browser
        browser.path_input.set_value(str(root))
        qtbot.keyClick(browser.path_input.line_edit, Qt.Key.Key_Return)
        until(qtbot, lambda: browser.directory == root)
        namespace = browser._update_expanded.__func__.__globals__
        reader = namespace["_read_directory"]

        def read(path):
            """暂缓子目录读操作，以便观察队列和折叠操作。"""
            started.add(path)
            assert release_read.wait(20)
            return reader(path)

        monkeypatch.setitem(namespace, "_read_directory", read)
        tree = browser.tree
        first = tree._views[str(root / "folder-0")].row
        qtbot.keyClick(first, Qt.Key.Key_Menu)
        menu = tree._context_menu
        qtbot.mouseClick(menu.item_by_key("expand_all"), Qt.MouseButton.LeftButton)
        until(qtbot, browser.loading.isVisible)
        assert len(started) == 4

        qtbot.keyClick(first, Qt.Key.Key_Menu)
        qtbot.mouseClick(menu.item_by_key("collapse_all"), Qt.MouseButton.LeftButton)
        release_read.set()
        until(qtbot, lambda: not browser._pending_reads)
        assert not tree.expanded_keys()
        assert len(started) == 4
    finally:
        release_read.set()
        demo.close()
        HeroSideUIProvider.teardown()
        flush(qtbot)


def test_native_size_select_has_no_system_corners_after_each_open(qapp, qtbot):
    """实际示例首次打开和重开时都撤销系统圆角。"""
    if qapp.platformName() != "windows" or sys.getwindowsversion().build < 22000:
        pytest.skip("需要 Windows 11 原生窗口合成")
    get_attribute = ctypes.WinDLL("dwmapi").DwmGetWindowAttribute
    get_attribute.argtypes = (ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32)
    get_attribute.restype = ctypes.c_long

    HeroSideUIProvider.setup(qapp, theme="light", filter_libpng_warnings=False)
    demo = _show_tree_demo(qtbot)
    try:
        select = next(
            widget for widget in demo.findChildren(Select) if widget.selected_key() == "md"
        )
        popup = select._popover
        for _ in range(2):
            select.open()
            until(qtbot, lambda: popup_ready(popup))
            preference = ctypes.c_uint32()
            hwnd = int(popup.winId())
            assert get_attribute(hwnd, 33, ctypes.byref(preference), ctypes.sizeof(preference)) == 0
            assert preference.value == 1
            select.close()
            until(qtbot, lambda: not select.is_open())
    finally:
        demo.close()
        HeroSideUIProvider.teardown()
        flush(qtbot)
