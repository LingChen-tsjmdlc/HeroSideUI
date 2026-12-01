"""验证设置页的录制、命令绑定与菜单提示同步。"""

import json
import runpy
from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QApplication

from hero_side_ui import ShortcutEditor


def _make_demo(qtbot):
    """从公开的示例入口启动窗口。"""
    demo_path = Path(__file__).resolve().parents[2] / "examples" / "shortcut_editor" / "demo.py"
    demo = runpy.run_path(str(demo_path), run_name="shortcut_editor_demo")["ShortcutEditorDemo"]()
    qtbot.addWidget(demo)
    demo.show()
    QApplication.setActiveWindow(demo)
    return demo


def test_demo_applies_shortcuts_only_after_confirmation(qtbot):
    demo = _make_demo(qtbot)
    editor = demo.editors["open"]
    comment = demo.editors["comment"]
    assert comment.value() == "Ctrl+K, Ctrl+C"
    qtbot.waitUntil(lambda: comment._keycap_scroll.horizontalScrollBar().maximum() == 0)
    assert not demo.editors["help"].start_recording()

    editor.start_recording()
    field = editor.focusProxy()
    qtbot.keyClick(field, Qt.Key.Key_S, Qt.KeyboardModifier.ControlModifier)
    assert editor.conflicts()[0].binding.action_id == "save"
    assert not editor.accept()
    assert demo.actions["open"].shortcut() == QKeySequence("Ctrl+O")
    qtbot.keyClick(field, Qt.Key.Key_Escape)
    assert editor.value() == "Ctrl+O"

    editor.start_recording()
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier
    qtbot.keyClick(field, Qt.Key.Key_O, modifiers)
    assert demo.actions["open"].shortcut() == QKeySequence("Ctrl+O")
    qtbot.keyClick(field, Qt.Key.Key_Return)
    assert demo.actions["open"].shortcut() == QKeySequence("Ctrl+Shift+O")
    assert json.loads(demo.config.text())["open"] == "Ctrl+Shift+O"
    assert demo.items["open"]._regions["shortcut"].text() == editor.display_text()

    demo.commands.setFocus()
    qtbot.keyClick(demo.commands, Qt.Key.Key_O, modifiers)
    assert demo.status.text() == "已执行「打开文件」"

    qtbot.mouseClick(editor._record, Qt.MouseButton.LeftButton)
    assert editor.draft_value() is None
    qtbot.mouseClick(editor._accept, Qt.MouseButton.LeftButton)
    assert demo.actions["open"].shortcut().isEmpty()
    assert json.loads(demo.config.text())["open"] is None
    assert demo.items["open"]._regions["shortcut"] is None
    assert editor.restore_default()
    editor._accept.click()
    assert demo.actions["open"].shortcut() == QKeySequence("Ctrl+O")


def test_demo_exposes_live_values_signals_and_conflict_configuration(qtbot):
    demo = _make_demo(qtbot)
    demo.tabs.set_selected("api", animate=False)
    page = demo.api
    field = page.editor.focusProxy()
    assert json.loads(page.snapshot.text())["conflicts()"] == []

    page.start.click()
    qtbot.keyClick(field, Qt.Key.Key_S, Qt.KeyboardModifier.ControlModifier)
    values = json.loads(page.snapshot.text())
    assert values["draft_value()"] == "Ctrl+S"
    assert values["value()"] == "F4"
    assert values["is_recording()"]
    assert values["conflicts()"][0]["kind"] == "exact"
    assert "value_changed('Ctrl+S')" in page.events.text()
    qtbot.mouseClick(page.accept, Qt.MouseButton.LeftButton)
    assert "调用 accept() → False" in page.events.text()
    qtbot.mouseClick(page.cancel, Qt.MouseButton.LeftButton)
    assert "value_changed('F4')" in page.events.text()
    assert "recording_changed(False)" in page.events.text()
    assert "shortcut_accepted" not in page.events.text()

    page.string_value.click()
    assert json.loads(page.snapshot.text())["conflicts()"][0]["kind"] == "prefix"
    qtbot.mouseClick(page.conflict_checks, Qt.MouseButton.LeftButton)
    assert json.loads(page.snapshot.text())["conflicts()"] == []
    page.start.click()
    qtbot.keyClick(field, Qt.Key.Key_F8)
    qtbot.mouseClick(page.accept, Qt.MouseButton.LeftButton)
    assert "shortcut_accepted('F8')" in page.events.text()
    assert json.loads(page.snapshot.text())["key_sequence()"]["PortableText"] == "F8"

    page.empty_value.click()
    assert json.loads(page.snapshot.text())["value()"] is None
    page.qt_value.click()
    assert json.loads(page.snapshot.text())["value()"] == "F4"
    page.readonly.set_is_selected(True)
    assert page.editor._record.isHidden()
    page.readonly.set_is_selected(False)
    page.disabled.set_is_selected(True)
    assert not page.editor.isEnabled()
    page.disabled.set_is_selected(False)
    page.theme.selection_changed.emit("dark")
    assert "调用 set_theme()" in page.events.text()
    page.empty_value.click()
    qtbot.mouseClick(page.restore, Qt.MouseButton.LeftButton)
    assert page.editor.is_recording() and page.editor.draft_value() == "F4"
    assert page.editor.value() is None
    qtbot.mouseClick(page.editor._accept, Qt.MouseButton.LeftButton)
    assert page.editor.value() == "F4"


def test_demo_constructor_page_has_constrained_and_noneditable_samples(qtbot):
    demo = _make_demo(qtbot)
    demo.tabs.set_selected("parameters", animate=False)
    page = demo.constructor_page
    editors = page.content().findChildren(
        ShortcutEditor, options=Qt.FindChildOption.FindDirectChildrenOnly
    )
    assert len(editors) == 14
    assert any(not editor.isEnabled() for editor in editors)
    assert any(editor.minimumWidth() == editor.maximumWidth() == 176 for editor in editors)
    narrow = next(editor for editor in editors if editor.maximumWidth() == 200)
    qtbot.waitUntil(lambda: narrow._keycap_scroll.horizontalScrollBar().maximum() > 0)
    for width in (800, 460, 720):
        demo.resize(width, 650)
        QApplication.processEvents()
        field = narrow.focusProxy()
        corner = field.mapTo(narrow._card, QPoint(0, field.height() - 1))
        assert narrow._card.rect().contains(corner)
        assert narrow._card.height() >= narrow._card.minimumSizeHint().height()
