"""验证右键菜单的所有权、选择、会话与区域交互。"""

from __future__ import annotations

import gc
import os
import subprocess
import sys
import weakref
from itertools import pairwise
from pathlib import Path

import pytest
from PySide6.QtCore import QAbstractAnimation, QPoint, QPointF, QRect, QSize, Qt
from PySide6.QtGui import QContextMenuEvent, QEnterEvent
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QLineEdit,
    QPushButton,
    QStyleFactory,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from shiboken6 import delete, isValid

from hero_side_ui import (
    ContextMenu,
    ContextMenuItem,
    HeroSideUIProvider,
    Icon,
    Kbd,
    Popover,
    Text,
    ThemeProvider,
)
from hero_side_ui.components.context_menu._geometry import child_rect, root_rect
from tests._waits import flush, until
from tests.components._context_menu_fixtures import host as host
from tests.components._context_menu_fixtures import make_menu as make_menu
from tests.components._context_menu_fixtures import show_menu


class TestDataAndOwnership:
    """验证菜单树输入、区域更新与控件所有权。"""

    def test_custom_region_appearance_is_preserved(self, make_menu, host):
        text = Text("Custom", size=23, color="#ff0000", theme="light")
        icon = Icon("lucide--copy", size=32, color="#ff0000", theme="light")
        keys = Kbd(keys=["command", "S"], size="lg", radius="full", theme="dark")
        menu = make_menu(
            items=[
                dict(
                    key="custom",
                    start_widget=icon,
                    content=text,
                    end_widget=keys,
                    shortcut=["command", "C"],
                )
            ],
            size="sm",
            theme="dark",
        )
        show_menu(menu, host)
        menu.set_size("md")
        menu.set_theme("light")
        assert text.font().pixelSize() == 23
        assert text.palette().color(text.foregroundRole()).name() == "#ff0000"
        assert icon.width() == 32 and icon._hero_theme_mode == "light"
        assert keys._size == "lg" and keys._theme_mode == "dark"
        assert menu.item_by_key("custom")._regions["shortcut"]._size == "md"

    def test_section_rejection_does_not_take_widget_ownership(self, make_menu):
        menu = make_menu(items=["Existing"])
        section = menu.add_section("Group")
        widget = Text("Still owned by caller")
        try:
            with pytest.raises(ValueError):
                section.add_item(widget, key="Existing")
            assert widget.parent() is None and not section.items()
        finally:
            delete(widget)

    def test_open_menu_does_not_keep_top_level_target_alive(self, make_menu, qtbot):
        target = QWidget()
        target.show()
        menu = make_menu(target=target, items=["A"])
        menu.popup(QPoint(100, 100), source=target)
        reference = weakref.ref(target)
        del target
        gc.collect()
        assert reference() is None and not menu.is_open()

    def test_item_forms_and_recursive_lookup(self, make_menu):
        menu = make_menu(
            items=["Copy", ("paste", "Paste"), {"label": "More", "children": ["Child"]}]
        )
        assert [item.key() for item in menu.items()] == ["Copy", "paste", "More"]
        assert menu.item_by_key("Child").key() == "Child"
        assert menu.item_by_key("missing") is None

    def test_validation_is_atomic(self, make_menu):
        menu = make_menu(items=[("copy", "Copy")])
        original = menu.item_by_key("copy")
        for values in (
            ["same", {"content": "More", "children": ["same"]}],
            [{"key": "bad", "content": "Bad", "shortcut": ["Ctrl", 5]}],
        ):
            with pytest.raises((TypeError, ValueError)):
                menu.set_items(values)
            assert menu.item_by_key("copy") is original

    @pytest.mark.parametrize(
        "fields",
        [
            dict(icon=QWidget),
            dict(start_widget="text"),
            dict(end_widget=["Ctrl"]),
            dict(content=42),
            dict(shortcut=("Ctrl", "C")),
        ],
    )
    def test_bad_region_types(self, make_menu, fields):
        with pytest.raises(TypeError):
            make_menu(items=[dict(key="bad", **fields)])

    def test_widget_content_requires_key(self, make_menu):
        with pytest.raises(ValueError):
            make_menu(items=[dict(content=Text("Widget"))])

    def test_shortcut_labels_toggle_rebuilds_kbd(self, make_menu):
        """菜单级 shortcut_labels 下发到每行 Kbd，切换时立即重建。"""
        from hero_side_ui.components.context_menu.item import ContextMenuItem
        from hero_side_ui.components.kbd.kbd import _KbdIconLabel

        item = ContextMenuItem(key="x", content="打开", shortcut=["ctrl", "O"])
        menu = make_menu(items=[item])
        row = menu.item_by_key("x")
        kbd = row._regions["shortcut"]
        assert kbd.use_label() is False
        assert isinstance(kbd._slots[0], _KbdIconLabel)  # ctrl → 图标
        assert kbd._slots[1].text() == "O"
        menu.set_shortcut_labels(True)
        assert row._shortcut_labels is True
        assert menu.shortcut_labels() is True
        assert [w.text() for w in kbd._slots] == ["Ctrl+O"]
        menu.set_shortcut_labels(False)
        assert isinstance(kbd._slots[0], _KbdIconLabel)
        assert kbd._slots[1].text() == "O"

    def test_preview_rejects_invalid_type(self, make_menu):
        """preview 只接受字符串或控件，其他类型抛 TypeError。"""
        with pytest.raises(TypeError):
            make_menu(items=[dict(key="bad", content="Bad", preview=42)])

    def test_preview_popup_implies_hit_through_contract(self, make_menu, host, qtbot):
        """PreviewPopup 必须实现 _body_global 且主体不含阴影留白。

        缺实现时每条 WM_NCHITTEST 消息抛 NotImplementedError；把整窗
        当主体时留白区抢走下层窗口（如托盘图标）的鼠标事件。
        """
        from hero_side_ui.components.context_menu._preview import PreviewPopup
        from hero_side_ui.core import ThemeProvider
        from hero_side_ui.core.shadow_paint import shadow_margin, layers_for

        class _Owner:
            _theme = ThemeProvider.instance().current_theme
            _radius = "md"
            _shadow = "md"

        popup = PreviewPopup(_Owner(), "文字预览")
        popup.resize(200, 120)
        qtbot.addWidget(popup)
        margin = shadow_margin(layers_for("md", popup._theme))
        body = popup._body_global()
        # 主体矩形四周留出阴影留白，不与整窗矩形重合
        assert body.width() <= popup.width() - 2 * margin
        assert body.height() <= popup.height() - 2 * margin

    def test_hover_preview_lifecycle(self, make_menu, host, qtbot):
        """悬停带预览的行弹出浮层，移开或收起菜单时关闭。"""
        from hero_side_ui.components.context_menu._preview import PreviewPopup

        menu = make_menu(
            items=[
                dict(key="a", content="带预览", preview="文字预览"),
                dict(key="b", content="控件预览", preview=Text("控件")),
                "普通项",
            ]
        )
        show_menu(menu, host, QPoint(300, 200))
        chain = menu._chain
        item = menu.item_by_key("a")
        item._hover = True
        chain.hover(item)
        assert chain._preview_timer.isActive()
        until(qtbot, lambda: chain._preview_ref is not None)
        popup = chain._preview_ref
        assert isinstance(popup, PreviewPopup) and popup.isVisible()
        # 悬停到普通行：预览立即关闭
        plain = menu.item_by_key("普通项")
        plain._hover = True
        chain.hover(plain)
        assert chain._preview_ref is None
        # 再次悬停后整体关闭菜单：预览一并清理
        item2 = menu.item_by_key("b")
        item2._hover = True
        chain.hover(item2)
        until(qtbot, lambda: chain._preview_ref is not None)
        menu.close()
        assert chain._preview_ref is None

    def test_five_regions_update_independently(self, make_menu, qtbot):
        start, end = Text("Team"), Text("Internal")
        menu = make_menu(
            items=[
                dict(
                    key="share",
                    icon="lucide--copy",
                    start_widget=start,
                    content="Share",
                    end_widget=end,
                    shortcut=["command", "S"],
                )
            ]
        )
        item = menu.item_by_key("share")
        assert isinstance(item._regions["icon"], Icon)
        assert isinstance(item._regions["shortcut"], Kbd)
        original = dict(item._regions)
        item.set_end_widget(Text("Changed"))
        flush(qtbot)
        assert not isValid(end)
        for name in ("icon", "start_widget", "content", "shortcut"):
            assert item._regions[name] is original[name]
        item.set_start_widget(start)
        flush(qtbot)
        assert isValid(start)
        item.set_shortcut([])
        item.set_icon(None)
        assert item._regions["shortcut"] is None and item._regions["icon"] is None

    def test_no_shared_widgets_or_rows(self, make_menu):
        widget = Text("Owned")
        first = make_menu(items=[dict(key="a", content=widget)])
        with pytest.raises(ValueError):
            first.item_by_key("a").set_end_widget(widget)
        with pytest.raises(ValueError):
            make_menu(items=[first.item_by_key("a")])
        second = Text("Second")
        with pytest.raises(ValueError):
            first.set_items([dict(key="b", content=second), dict(key="c", end_widget=second)])
        assert second.parent() is None
        delete(second)

    def test_reused_items_survive_rebuild_and_close(self, make_menu, host, qtbot):
        menu = make_menu(items=["Keep", "Remove"])
        keep, remove = menu.items()
        show_menu(menu, host)
        menu.set_items([keep, ("new", "New")])
        flush(qtbot)
        assert isValid(keep) and not isValid(remove)
        assert menu.is_open()
        menu.close()
        assert isValid(keep)
        show_menu(menu, host)
        assert menu.item_by_key("Keep") is keep

    def test_sections_update_attached_menu(self, make_menu):
        menu = make_menu(items=["Root"])
        section = menu.add_section("Arrange", show_divider=True)
        item = section.add_item("Front", key="front", color="danger")
        assert menu.item_by_key("front") is item
        assert item in menu.items()
        with pytest.raises(ValueError):
            section.add_item("Duplicate", key="Root")
        assert len(section.items()) == 1

    def test_destroying_menu_releases_regions_but_borrows_target(self, make_menu, host, qtbot):
        widget = QPushButton("Owned")
        menu = make_menu(target=host, items=[dict(key="button", content=widget)])
        show_menu(menu, host)
        storage = menu._chain.storage
        delete(menu)
        flush(qtbot)
        assert not isValid(storage) and not isValid(widget)
        assert isValid(host)


class TestSelection:
    """验证受控与非受控菜单的选择规则。"""

    def test_uncontrolled_signal_order_and_programmatic_setters(self, make_menu):
        menu = make_menu(items=["A", "B"], selection_mode="multiple", close_on_select=False)
        events = []
        menu.selection_changed.connect(
            lambda keys: events.append(("selection", keys, menu.selected_keys()))
        )
        menu.action.connect(lambda key: events.append(("action", key)))
        menu._activate("A")
        assert events == [("selection", {"A"}, {"A"}), ("action", "A")]
        menu.set_selected_keys({"B"})
        assert len(events) == 2

    def test_controlled_selection_requires_confirmation(self, make_menu):
        menu = make_menu(items=["A", "B"], selection_mode="multiple", selected_keys=set())
        candidates = []
        menu.selection_changed.connect(candidates.append)
        menu._activate("A")
        assert candidates == [{"A"}] and menu.selected_keys() == set()
        menu.set_selected_keys(candidates[0])
        menu._activate("B")
        assert candidates[-1] == {"A", "B"} and menu.selected_keys() == {"A"}

    def test_single_order_leaf_filtering_modes_and_empty_guard(self, make_menu):
        menu = make_menu(
            items=["A", "B", dict(content="More", children=["Child"])],
            selection_mode="single",
            selected_keys={"B", "A", "More", "missing"},
        )
        assert menu.selected_key() == "A"
        menu.set_selection_mode("multiple")
        menu.set_selected_keys({"Child", "B"})
        menu.set_selection_mode("single")
        assert menu.selected_key() == "B"
        menu.set_selection_mode("none")
        assert menu.selected_keys() == set()
        other = make_menu(
            items=["A"],
            selection_mode="multiple",
            default_selected_keys={"A"},
            disallow_empty_selection=True,
        )
        values, actions = [], []
        other.selection_changed.connect(values.append)
        other.action.connect(actions.append)
        other._activate("A")
        assert values == [] and actions == ["A"] and other.selected_keys() == {"A"}
        other.set_selected_keys([])
        assert not other.selected_keys()

    def test_global_selection_in_submenu_and_disabled_selection(self, make_menu, host):
        menu = make_menu(
            items=[dict(content="More", children=["A", "B"])],
            selection_mode="multiple",
            default_selected_keys={"A"},
            disabled_keys={"A"},
            close_on_select=False,
        )
        show_menu(menu, host)
        menu._chain.open_child(menu.item_by_key("More"))
        menu._activate("A")
        menu._activate("B")
        assert menu.selected_keys() == {"A", "B"} and len(menu._chain.stack) == 2
        menu.set_items(["B"])
        assert menu.selected_keys() == {"B"} and len(menu._chain.stack) == 1


class TestSelectionAnimation:
    """验证对勾的绘制、擦除及中断行为。"""

    @pytest.mark.parametrize("controlled", (False, True))
    def test_check_draws_and_erases_after_confirmed_selection(
        self, make_menu, host, qtbot, controlled
    ):
        menu = make_menu(
            items=["A"],
            selection_mode="multiple",
            close_on_select=False,
            selected_keys=set() if controlled else None,
        )
        show_menu(menu, host)
        item = menu.item_by_key("A")
        requests = []
        menu.selection_changed.connect(requests.append)
        qtbot.mouseClick(item, Qt.MouseButton.LeftButton)
        if controlled:
            assert item._check_anim.progress == 0 and not item._check_anim._delay_timer.isActive()
            menu.set_selected_keys(requests[-1])
        assert menu.selected_keys() == {"A"} and item._check_anim.progress < 1
        assert item._marker.isVisible()
        until(qtbot, lambda: 0 < item._check_anim.progress < 1)
        progress = item._check_anim.progress
        menu.set_color("primary")
        assert item._check_anim.progress >= progress
        until(qtbot, lambda: item._check_anim.progress == 1)
        qtbot.mouseClick(item, Qt.MouseButton.LeftButton)
        if controlled:
            assert item._check_anim.progress == 1
            menu.set_selected_keys(requests[-1])
        assert not menu.selected_keys() and item._marker.isVisible()
        until(qtbot, lambda: 0 < item._check_anim.progress < 1)
        until(qtbot, lambda: item._check_anim.progress == 0 and item._marker.isHidden())
        assert requests == [{"A"}, set()]

    @pytest.mark.parametrize(
        "options", [dict(disable_animation=True), dict(hide_selected_icon=True)]
    )
    def test_animation_opt_out_settles_immediately(self, make_menu, host, qtbot, options):
        menu = make_menu(items=["A"], selection_mode="multiple", close_on_select=False, **options)
        show_menu(menu, host)
        item = menu.item_by_key("A")
        qtbot.mouseClick(item, Qt.MouseButton.LeftButton)
        assert item._check_anim.progress == 1
        assert not item._check_anim._delay_timer.isActive()
        assert item._check_anim._anim.state() == QAbstractAnimation.State.Stopped
        assert item._marker.isHidden() == options.get("hide_selected_icon", False)

    def test_initial_and_closed_selection_do_not_schedule_animation(self, make_menu, host):
        menu = make_menu(items=["A"], selection_mode="multiple", default_selected_keys={"A"})
        item = menu.item_by_key("A")
        assert item._check_anim.progress == 1 and not item._check_anim._delay_timer.isActive()
        menu.set_selected_keys(set())
        assert item._check_anim.progress == 0
        menu.set_selected_keys({"A"})
        show_menu(menu, host)
        assert item._check_anim.progress == 1 and not item._check_anim._delay_timer.isActive()

    @pytest.mark.parametrize("nested", (False, True))
    def test_closing_layer_cancels_pending_check_animation(self, make_menu, host, qtbot, nested):
        items = [dict(content="More", children=["A"])] if nested else ["A"]
        menu = make_menu(items=items, selection_mode="multiple", close_on_select=False)
        show_menu(menu, host)
        if nested:
            menu._chain.open_child(menu.item_by_key("More"))
        item = menu.item_by_key("A")
        menu._activate("A")
        assert item._check_anim._delay_timer.isActive()
        menu._chain.close_last()
        assert not item._check_anim._delay_timer.isActive()
        assert item._check_anim._anim.state() == QAbstractAnimation.State.Stopped
        assert item._check_anim.progress == 1

    def test_rapid_toggle_cancels_pending_draw(self, make_menu, host, qtbot):
        menu = make_menu(items=["A"], selection_mode="multiple", close_on_select=False)
        show_menu(menu, host)
        item = menu.item_by_key("A")
        menu._activate("A")
        menu._activate("A")
        assert not item._check_anim._delay_timer.isActive()
        until(qtbot, lambda: item._check_anim._anim.state() == QAbstractAnimation.State.Stopped)
        assert item._check_anim.progress == 0 and item._marker.isHidden()


class TestApplicationShutdown:
    """验证菜单销毁与应用退出的资源释放。"""

    def test_clearing_host_does_not_create_a_native_handle(self, make_menu):
        menu = make_menu(items=["A"])
        window = menu.menu().window_owner
        assert window.windowHandle() is None
        menu._chain._bind_host(window, None)
        assert window.windowHandle() is None

    def test_dispose_skips_cached_windows_already_deleted_by_qt(self, make_menu, host, qtbot):
        menu = make_menu(items=[dict(content="More", children=["Child"])])
        show_menu(menu, host)
        menu._chain.open_child(menu.item_by_key("More"))
        cached = menu._chain.stack[-1]
        menu.close()
        delete(cached)
        delete(menu)
        flush(qtbot)
        assert not isValid(cached)

    @pytest.mark.parametrize("exit_mode", ("close", "quit"))
    def test_real_demo_releases_windows_before_process_exit(self, qapp, exit_mode):
        probe = Path(__file__).with_name("_context_menu_shutdown_probe.py")
        result = subprocess.run(
            [sys.executable, str(probe), exit_mode],
            cwd=probe.parents[2],
            env={**os.environ, "QT_QPA_PLATFORM": qapp.platformName()},
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        output = result.stdout + result.stderr
        assert result.returncode == 0, output[-6000:]
        assert "context-menu-shutdown-clean" in output
        assert "External WM_DESTROY" not in output
        assert "already deleted" not in output
        assert "lost sys.stderr" not in output


class TestSessionAndTargets:
    """验证会话切换、触发来源与挂接管理。"""

    def test_disabled_menu_keeps_native_menu_suppressed_until_detach(self, make_menu, host):
        class Editor(QTextEdit):
            native_requests = 0

            def contextMenuEvent(self, event):
                self.native_requests += 1

        editor = Editor(host)
        editor.show()
        menu = make_menu(target=editor, items=["A"], is_disabled=True)
        viewport = editor.viewport()
        local = QPoint(10, 10)
        event = QContextMenuEvent(
            QContextMenuEvent.Reason.Mouse, local, viewport.mapToGlobal(local)
        )
        QApplication.sendEvent(viewport, event)
        assert not menu.is_open() and editor.native_requests == 0
        menu.detach(editor)
        event = QContextMenuEvent(
            QContextMenuEvent.Reason.Mouse, local, viewport.mapToGlobal(local)
        )
        QApplication.sendEvent(viewport, event)
        assert editor.native_requests == 1

    def test_native_keyboard_context_event_does_not_duplicate_keypress_open(
        self, make_menu, host, qtbot
    ):
        menu = make_menu(target=host, items=["A"])
        opened = []
        menu.opened.connect(lambda: opened.append(True))
        qtbot.keyClick(host, Qt.Key.Key_Menu)
        event = QContextMenuEvent(
            QContextMenuEvent.Reason.Keyboard, QPoint(), host.mapToGlobal(QPoint())
        )
        QApplication.sendEvent(host, event)
        assert menu.is_open() and opened == [True]

    def test_unattached_manual_source_is_borrowed_and_watched(self, make_menu, host):
        source = QWidget(host)
        source.show()
        menu = make_menu(items=["A"])
        menu.popup(host.mapToGlobal(QPoint(100, 100)), source=source)
        assert not menu._chain.targets
        delete(source)
        assert not menu.is_open() and isValid(host)

    def test_manual_popup_without_source_does_not_reuse_previous_source(self, make_menu, host):
        menu = make_menu(items=["A"])
        show_menu(menu, host)
        menu.close()
        menu.popup(host.mapToGlobal(QPoint(100, 100)))
        assert menu.source_widget() is None

    def test_new_focus_child_is_watched_after_attachment(self, make_menu, host, qtbot):
        container = QWidget(host)
        container.setGeometry(20, 20, 300, 100)
        container.show()
        menu = make_menu(target=container, items=["A"])
        edit = QLineEdit(container)
        edit.show()
        flush(qtbot)
        local = QPoint(5, 5)
        event = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, local, edit.mapToGlobal(local))
        QApplication.sendEvent(edit, event)
        assert menu.source_widget() is container

    def test_host_movement_closes_chain(self, make_menu, host):
        menu = make_menu(items=[dict(content="More", children=["Child"])])
        show_menu(menu, host)
        menu._chain.open_child(menu.item_by_key("More"))
        host.move(host.pos() + QPoint(1, 1))
        assert not menu.is_open() and not menu._chain._filter_installed

    def test_escape_restores_previous_focus(self, make_menu, host, qtbot):
        edit = QLineEdit(host)
        edit.show()
        host.activateWindow()
        edit.setFocus()
        until(qtbot, lambda: QApplication.focusWidget() is edit)
        menu = make_menu(items=["A"])
        root = show_menu(menu, host)
        until(qtbot, lambda: QApplication.focusWidget() is root.view)
        qtbot.keyClick(root.view, Qt.Key.Key_Escape)
        until(qtbot, lambda: QApplication.focusWidget() is edit)

    def test_about_to_show_updates_before_show_and_source_resets(self, make_menu, host):
        menu = make_menu(items=["Old"])
        seen = []

        def before(pos):
            seen.append((menu.source_widget(), menu.is_open(), pos))
            menu.set_items(["New"])

        menu.about_to_show.connect(before)
        pos = host.mapToGlobal(QPoint(60, 60))
        menu.popup(pos, source=host)
        assert seen == [(host, False, pos)] and menu.item_by_key("New") is not None
        menu.close()
        assert menu.source_widget() is None

    def test_attached_text_viewport_and_detach_preserve_native_policy(self, make_menu, host, qtbot):
        editor = QTextEdit(host)
        editor.setGeometry(20, 20, 300, 180)
        editor.show()
        policy = editor.contextMenuPolicy()
        menu = make_menu(target=editor, items=["Copy"])
        menu.attach(editor)
        viewport = editor.viewport()
        local = QPoint(30, 40)
        event = QContextMenuEvent(
            QContextMenuEvent.Reason.Mouse, local, viewport.mapToGlobal(local)
        )
        QApplication.sendEvent(viewport, event)
        assert menu.is_open() and menu.source_widget() is editor
        menu.detach(editor)
        assert not menu.is_open() and editor.contextMenuPolicy() == policy

    def test_keyboard_anchor_uses_text_cursor(self, make_menu, host, qtbot):
        edit = QLineEdit("Cursor", host)
        edit.setGeometry(30, 30, 250, 30)
        edit.show()
        edit.setFocus()
        menu = make_menu(target=edit, items=["Copy"])
        positions = []
        menu.about_to_show.connect(positions.append)
        expected = menu._chain.keyboard_pos(edit)
        qtbot.keyClick(edit, Qt.Key.Key_F10, Qt.KeyboardModifier.ShiftModifier)
        assert menu.is_open() and positions == [expected]

    def test_target_destroy_and_detach_only_affect_active_source(self, make_menu, host):
        first, second = QWidget(host), QWidget(host)
        first.show()
        second.show()
        menu = make_menu(target=first, items=["A"])
        menu.attach(second)
        menu.popup(host.mapToGlobal(QPoint(100, 100)), source=first)
        delete(second)
        assert menu.is_open()
        delete(first)
        assert not menu.is_open()

    def test_outside_click_preserves_new_focus(self, make_menu, host, qtbot):
        edit = QLineEdit(host)
        edit.setGeometry(20, 20, 200, 30)
        edit.show()
        menu = make_menu(items=["A"])
        show_menu(menu, host)
        host.activateWindow()
        until(qtbot, host.isActiveWindow)
        qtbot.mouseClick(edit, Qt.MouseButton.LeftButton)
        until(qtbot, lambda: QApplication.focusWidget() is edit)
        assert not menu.is_open()

    def test_single_active_chain_and_idempotent_signals(self, make_menu, host):
        first, second = make_menu(items=["A"]), make_menu(items=["B"])
        events = []
        first.closed.connect(lambda: events.append("first closed"))
        second.opened.connect(lambda: events.append("second opened"))
        show_menu(first, host)
        show_menu(second, host)
        first.close()
        assert events == ["first closed", "second opened"]
        assert not first.is_open() and second.is_open()

    def test_action_reopening_same_menu_does_not_close_new_session(self, make_menu, host):
        menu = make_menu(items=["A"])
        show_menu(menu, host)
        menu.action.connect(lambda key: show_menu(menu, host, QPoint(200, 200)))
        menu._activate("A")
        assert menu.is_open() and menu._chain.pos == host.mapToGlobal(QPoint(200, 200))

    def test_cancel_in_about_to_show_and_teardown_can_reopen(self, make_menu, host):
        cancelled = make_menu(items=["A"])
        cancelled.about_to_show.connect(lambda pos: cancelled.close())
        show_pos = host.mapToGlobal(QPoint(100, 100))
        cancelled.popup(show_pos, source=host)
        assert not cancelled.is_open()
        menu = make_menu(target=host, items=["A"])
        show_menu(menu, host)
        HeroSideUIProvider.teardown()
        assert not menu.is_open() and not menu._chain._filter_installed
        show_menu(menu, host)
        assert menu.is_open()


class TestSubmenusAndControls:
    """验证多层子菜单和区域控件的独立交互。"""

    def test_native_menu_windows_are_released_without_external_destroy(
        self, make_menu, host, qtbot, qtlog
    ):
        menu = make_menu(
            items=[dict(content="More", children=[dict(content="Next", children=["Last"])])]
        )
        show_menu(menu, host)
        menu._chain.open_child(menu.item_by_key("More"))
        menu._chain.open_child(menu.item_by_key("Next"))
        windows = list(menu._chain.windows.values())
        assert all(window.parentWidget() is None for window in windows)
        delete(menu)
        flush(qtbot)
        assert all(not isValid(window) for window in windows)
        assert not [
            record.message for record in qtlog.records if "External WM_DESTROY" in record.message
        ]

    @pytest.mark.parametrize("side", ("left", "right"))
    @pytest.mark.parametrize("keyboard", (False, True))
    def test_submenu_rows_stay_inside_their_native_window(
        self, make_menu, host, qtbot, side, keyboard
    ):
        data = [dict(key="last", content="最后一层")]
        for depth in reversed(range(4)):
            data = [
                dict(key=f"level-{depth}", content=f"第 {depth} 层", children=data),
                dict(key=f"action-{depth}", content=f"第 {depth} 层的动作"),
            ]
        menu = make_menu(items=data, submenu_side=side)
        for _ in range(2):
            show_menu(menu, host, QPoint(400, 200))
            for depth in range(4):
                menu._chain.open_child(menu.item_by_key(f"level-{depth}"), keyboard=keyboard)
                flush(qtbot)
                for window in menu._chain.stack:
                    viewport = window.scroll.viewport()
                    assert window.view.mapToGlobal(QPoint()) == viewport.mapToGlobal(
                        window.view.pos()
                    )
                    for item in window.view.enabled_items():
                        row = QRect(item.mapToGlobal(QPoint()), item.size())
                        assert window._body_global().contains(row), (
                            item.key(),
                            row,
                            window._body_global(),
                        )
            menu.close()

    def test_native_control_popup_gets_first_escape(self, make_menu, host, qtbot):
        combo = QComboBox()
        # 使用 Fusion 弹层验证内部控件优先响应 Esc。
        style = QStyleFactory.create("Fusion")
        style.setParent(combo)
        combo.setStyle(style)
        combo.addItems(["One", "Two"])
        menu = make_menu(items=[dict(key="combo", content=combo)])
        show_menu(menu, host)
        combo.showPopup()
        popup = QApplication.activePopupWidget()
        assert popup is not None
        qtbot.keyClick(popup, Qt.Key.Key_Escape)
        assert menu.is_open() and QApplication.activePopupWidget() is None
        menu.close()

    def test_library_overlay_is_part_of_menu_and_closes_with_menu(self, make_menu, host, qtbot):
        trigger = QPushButton("Open inner overlay")
        menu = make_menu(items=[dict(key="popup", content=trigger)])
        show_menu(menu, host)
        inner = Popover(disable_animation=True)
        qtbot.addWidget(inner)
        inner_button = QPushButton("Inner button")
        inner.set_content(inner_button)
        inner.attach(trigger, event="manual")
        inner.open(trigger)
        flush(qtbot)
        qtbot.mouseClick(inner_button, Qt.MouseButton.LeftButton)
        assert menu.is_open() and inner.is_open()
        menu.close()
        assert not inner.is_open()

    @pytest.mark.parametrize("side", ("left", "right"))
    @pytest.mark.parametrize("keyboard", (False, True))
    def test_deep_chain_refolds_at_both_edges(self, make_menu, host, qtbot, side, keyboard):
        data = [dict(key="leaf", content="Leaf")]
        for depth in reversed(range(12)):
            data = [dict(key=f"level-{depth}", content=f"Level {depth}", children=data)]
        menu = make_menu(items=data, min_width=210, submenu_side=side)
        show_menu(menu, host, QPoint(300, 100))
        sides = []
        for depth in range(12):
            item = menu.item_by_key(f"level-{depth}")
            ancestors = [(window, window._body_global()) for window in menu._chain.stack]
            if keyboard:
                direction = menu._chain.child_placement(item)[1]
                qtbot.keyClick(
                    menu._chain.stack[-1].view,
                    Qt.Key.Key_Left if direction == "left" else Qt.Key.Key_Right,
                )
            else:
                menu._chain.open_child(item, keyboard=False)
            flush(qtbot)
            child = menu._chain.stack[-1]
            assert child.parent_item is item
            assert item._submenu_side == child.side
            assert all(window._body_global() == rect for window, rect in ancestors)
            sides.append(child.side)
        assert len(menu._chain.stack) == 13
        assert sum(before != after for before, after in pairwise(sides)) >= 2, sides
        assert all(menu._chain.area.contains(window._body_global()) for window in menu._chain.stack)
        if keyboard:
            current = menu._chain.stack[-1]
            qtbot.keyClick(
                current.view, Qt.Key.Key_Right if current.side == "left" else Qt.Key.Key_Left
            )
            assert len(menu._chain.stack) == 12
        menu.close()
        show_menu(menu, host, QPoint(300, 100))
        menu._chain.open_child(menu.item_by_key("level-0"))
        assert menu._chain.stack[-1].side == side

    def test_flipped_entry_key_matches_arrow(self, make_menu, host, qtbot):
        menu = make_menu(items=[dict(content="More", children=["Child"])])
        root = show_menu(menu, host, QPoint(800, 100))
        item = menu.item_by_key("More")
        assert item._submenu_side == "left"
        qtbot.keyClick(root.view, Qt.Key.Key_Left)
        child = menu._chain.stack[-1]
        assert child.side == "left"
        QApplication.processEvents()
        qtbot.keyClick(child.view, Qt.Key.Key_Right)
        assert len(menu._chain.stack) == 1

    def test_live_rebuild_preserves_available_focus_key(self, make_menu, host, qtbot):
        menu = make_menu(items=["A", "B", dict(content="More", children=["Child"])])
        root = show_menu(menu, host)
        root.view.set_focus_item(menu.item_by_key("B"), keyboard=True)
        menu.set_items(["B", "C"])
        assert root.view.focus_key == "B"
        menu.set_items(["C"])
        assert root.view.focus_key == "C"

    def test_direction_keys_esc_and_parent_entry_focus(self, make_menu, host, qtbot):
        menu = make_menu(
            items=[dict(content="More", children=["Child"]), "Other"], submenu_side="left"
        )
        root = show_menu(menu, host, QPoint(500, 200))
        qtbot.keyClick(root.view, Qt.Key.Key_Left)
        assert len(menu._chain.stack) == 2 and menu._chain.stack[-1].side == "left"
        child = menu._chain.stack[-1]
        qtbot.keyClick(child.view, Qt.Key.Key_Escape)
        assert len(menu._chain.stack) == 1 and root.view.focus_key == "More"
        qtbot.keyClick(root.view, Qt.Key.Key_Escape)
        assert not menu.is_open()

    def test_enter_parent_does_not_emit_action_and_subitem_override_stays_open(
        self, make_menu, host
    ):
        menu = make_menu(
            items=[dict(content="More", children=[dict(content="Stay", close_on_select=False)])]
        )
        actions = []
        menu.action.connect(actions.append)
        show_menu(menu, host)
        menu._activate("More")
        assert actions == [] and len(menu._chain.stack) == 2
        menu._activate("Stay")
        assert actions == ["Stay"] and menu.is_open()

    def test_parent_scroll_closes_descendants(self, make_menu, host, qtbot):
        menu = make_menu(
            items=[dict(content="More", children=["Child"]), *[f"Row {i}" for i in range(30)]],
            max_height=150,
        )
        root = show_menu(menu, host)
        menu._chain.open_child(menu.item_by_key("More"))
        flush(qtbot)
        root.scroll.verticalScrollBar().setValue(20)
        assert len(menu._chain.stack) == 1

    def test_hover_opens_and_close_invalidates_pending_task(self, make_menu, host, qtbot):
        menu = make_menu(items=[dict(content="More", children=["Child"])])
        show_menu(menu, host)
        item = menu.item_by_key("More")
        local = QPointF(item.rect().center())
        QApplication.sendEvent(
            item, QEnterEvent(local, local, QPointF(item.mapToGlobal(local.toPoint())))
        )
        until(qtbot, lambda: len(menu._chain.stack) == 2)
        menu.close()
        menu._chain._open_pending()
        assert not menu.is_open()

    def test_disabled_parent_closes_child_and_moves_focus(self, make_menu, host):
        menu = make_menu(items=[dict(content="More", children=["Child"]), "Other"])
        root = show_menu(menu, host)
        menu._chain.open_child(menu.item_by_key("More"))
        menu.set_disabled_keys({"More"})
        assert len(menu._chain.stack) == 1 and root.view.focus_key == "Other"
        menu.set_is_disabled(True)
        assert not menu.is_open()

    def test_embedded_button_input_tab_and_disabled_state(self, make_menu, host, qtbot):
        button, edit = QPushButton("Apply"), QLineEdit()
        menu = make_menu(
            items=[dict(key="controls", start_widget=button, content=edit), "Other"],
            selection_mode="multiple",
        )
        actions, clicks = [], []
        menu.action.connect(actions.append)
        button.clicked.connect(lambda: clicks.append(True))
        show_menu(menu, host)
        qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
        assert clicks == [True] and actions == [] and not menu.selected_keys() and menu.is_open()
        edit.setFocus()
        qtbot.keyClicks(edit, "hello")
        qtbot.keyClick(edit, Qt.Key.Key_Left)
        assert edit.text() == "hello" and edit.cursorPosition() == 4
        qtbot.keyClick(edit, Qt.Key.Key_Tab)
        assert QApplication.focusWidget() is button
        menu.set_disabled_keys({"controls"})
        assert not button.isEnabled() and not edit.isEnabled()

    def test_display_widgets_activate_row(self, make_menu, host, qtbot):
        text = Text("Custom text")
        menu = make_menu(items=[dict(key="text", content=text)])
        actions = []
        menu.action.connect(actions.append)
        show_menu(menu, host)
        qtbot.mouseClick(menu.item_by_key("text"), Qt.MouseButton.LeftButton)
        assert actions == ["text"] and not menu.is_open()


class TestAppearanceAndGeometry:
    """验证菜单外观、尺寸和定位规则。"""

    @pytest.mark.parametrize("size", ("sm", "md", "lg"))
    @pytest.mark.parametrize(
        "theme,color", [("light", "primary"), ("dark", "danger"), ("light", "default")]
    )
    def test_description_uses_the_title_color_and_a_smaller_font(
        self, make_menu, host, theme, color, size
    ):
        menu = make_menu(
            items=[dict(key="row", content="Title", description="Description")],
            color=color,
            theme=theme,
            size=size,
            selection_mode="multiple",
            close_on_select=False,
        )
        show_menu(menu, host)
        row = menu.item_by_key("row")
        title, description = row._regions["content"].findChildren(Text)
        for highlighted, disabled in [(False, False), (True, False), (True, True)]:
            row.set_highlighted(highlighted)
            row.set_is_disabled(disabled)
            assert title.palette().color(title.foregroundRole()) == description.palette().color(
                description.foregroundRole()
            )
            assert description.font().pixelSize() < title.font().pixelSize()

    def test_live_content_and_width_shrink_the_native_window(self, make_menu, host):
        menu = make_menu(items=[str(index) for index in range(10)], min_width=500)
        window = show_menu(menu, host)
        menu.set_items(["A"])
        menu.set_min_width(200)
        margin = window.layout().contentsMargins().left()
        assert window.width() == window.scroll.width() + 2 * margin
        assert window.height() == window.scroll.height() + 2 * margin

    def test_child_surfaces_preserve_the_painted_window_background(self, make_menu, host):
        menu = make_menu(items=["A"])
        window = show_menu(menu, host)
        assert window.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        assert not window.scroll.viewport().testAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )
        assert not window.view.autoFillBackground()

    def test_font_change_remeasures_visible_menu(self, make_menu, host, qtbot):
        from hero_side_ui.core import FontProvider

        provider = FontProvider.instance()
        previous = provider.family
        menu = make_menu(
            items=[dict(content="A reasonably long caption", shortcut=["command", "S"])]
        )
        root = show_menu(menu, host)
        try:
            provider.set_family("Arial")
            flush(qtbot)
            text = menu.item_by_key("A reasonably long caption")._regions["content"].findChild(Text)
            assert text.font().family() == "Arial"
            assert root._body_global().height() >= text.sizeHint().height()
        finally:
            provider.set_family(previous)

    @pytest.mark.parametrize("variant", ContextMenu.VALID_VARIANTS)
    @pytest.mark.parametrize("color", ("default", "primary", "danger"))
    @pytest.mark.parametrize("size", ContextMenu.VALID_SIZES)
    def test_style_combinations(self, make_menu, host, variant, color, size):
        menu = make_menu(items=["A"], variant=variant, color=color, size=size)
        window = show_menu(menu, host)
        assert window._body_global().width() >= 200
        assert menu.item_by_key("A")._color == color

    def test_setters_live_and_submenu_preference_is_next_session_only(self, make_menu, host):
        menu = make_menu(items=[dict(content="More", children=["Child"])])
        root = show_menu(menu, host)
        menu._chain.open_child(menu.item_by_key("More"))
        side = menu._chain.stack[-1].side
        menu.set_submenu_side("left")
        assert menu._chain.stack[-1].side == side
        menu.set_variant("bordered")
        menu.set_color("danger")
        menu.set_size("lg")
        menu.set_radius("full")
        menu.set_shadow("none")
        menu.set_min_width(280)
        menu.set_max_height(120)
        assert root._radius == "lg" and root._shadow == "none"
        assert root._body_global().width() >= 280
        assert root._body_global().height() <= 120
        assert menu.item_by_key("Child")._color == "danger"

    def test_root_corners_and_repeated_submenu_reversal(self):
        area = QRect(0, 0, 600, 400)
        assert root_rect(QPoint(580, 380), QSize(200, 150), area) == QRect(380, 230, 200, 150)
        row = QRect(450, 100, 100, 30)
        rect, side = child_rect(row, QSize(200, 150), area, "right")
        assert side == "left" and area.contains(rect)
        rect, side = child_rect(QRect(10, 100, 100, 30), QSize(200, 150), area, side)
        assert side == "right" and rect.left() == 110 and area.contains(rect)
        rect, side = child_rect(QRect(480, 100, 100, 30), QSize(200, 150), area, side)
        assert side == "left" and rect.right() == 479 and area.contains(rect)

    def test_submenu_clamps_only_when_neither_side_fits(self):
        area = QRect(0, 0, 600, 400)
        rect, side = child_rect(QRect(250, 100, 100, 30), QSize(500, 150), area, "right")
        assert side == "right" and area.contains(rect)
        assert rect.intersects(QRect(250, 100, 100, 30))

    def test_width_and_height_clipped_to_host(self, make_menu, host, qtbot):
        menu = make_menu(
            items=[dict(key=str(i), content="Long label " * 30) for i in range(30)], min_width=5000
        )
        window = show_menu(menu, host, QPoint(880, 630))
        flush(qtbot)
        assert menu._chain.area.contains(window._body_global())
        assert window.scroll.verticalScrollBar().maximum() > 0
        assert menu.item_by_key("0").horizontal_maximum() > 0
        assert not window.scroll.horizontalScrollBar().isVisible()

    def test_theme_updates_rows_and_windows(self, make_menu, host):
        menu = make_menu(items=["A"])
        window = show_menu(menu, host)
        menu.set_theme("dark")
        assert menu.item_by_key("A")._theme == window._theme == "dark"
        menu.set_theme("auto")
        assert menu._theme == ThemeProvider.instance().current_theme
