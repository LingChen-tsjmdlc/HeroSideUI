"""验证快捷键输入、信号、焦点和异常录制状态。"""

import sys

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QAction, QKeyEvent, QKeySequence, QWheelEvent
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

from hero_side_ui import Button, Card, ShortcutBinding, ShortcutEditor

CTRL = Qt.KeyboardModifier.ControlModifier


def _host(qtbot, editor):
    """显示编辑器和可接收焦点的同窗按钮。"""
    host = QWidget()
    qtbot.addWidget(host)
    layout = QVBoxLayout(host)
    layout.addWidget(editor)
    next_button = Button("下一项")
    layout.addWidget(next_button)
    host.resize(650, 230)
    host.show()
    QApplication.setActiveWindow(host)
    return host, next_button


def test_recorder_click_enter_and_repeat_confirmation(qtbot):
    editor = ShortcutEditor("Ctrl+O", label="打开文件", allow_multi_step=True)
    _window, _ = _host(qtbot, editor)
    field = editor.focusProxy()
    changes, accepted, states = [], [], []
    editor.value_changed.connect(changes.append)
    editor.shortcut_accepted.connect(accepted.append)
    editor.recording_changed.connect(states.append)

    qtbot.mouseClick(field, Qt.MouseButton.LeftButton)
    assert editor.is_recording()
    assert editor.draft_value() is None
    assert editor.value() == "Ctrl+O"
    qtbot.keyClick(field, Qt.Key.Key_K, CTRL)
    qtbot.keyClick(field, Qt.Key.Key_C, CTRL)
    assert editor.value() == "Ctrl+O"
    assert editor.draft_value() == "Ctrl+K, Ctrl+C"
    assert accepted == []
    qtbot.keyClick(field, Qt.Key.Key_Return)
    assert editor.value() == "Ctrl+K, Ctrl+C"
    assert editor.key_sequence() == QKeySequence("Ctrl+K, Ctrl+C")
    assert editor.display_text() == editor.key_sequence().toString(
        QKeySequence.SequenceFormat.NativeText
    )

    qtbot.keyClick(field, Qt.Key.Key_Space)
    qtbot.keyClick(field, Qt.Key.Key_K, CTRL)
    qtbot.keyClick(field, Qt.Key.Key_C, CTRL)
    qtbot.keyClick(field, Qt.Key.Key_Return)
    assert accepted == ["Ctrl+K, Ctrl+C", "Ctrl+K, Ctrl+C"]
    assert changes == [None, "Ctrl+K", "Ctrl+K, Ctrl+C"] * 2
    assert states == [True, False, True, False]


@pytest.mark.parametrize("use_enter", [True, False])
def test_saving_without_recording_a_key_unbinds_the_shortcut(qtbot, use_enter):
    editor = ShortcutEditor("Ctrl+S") if use_enter else ShortcutEditor("Ctrl+S", allow_clear=False)
    _window, _ = _host(qtbot, editor)
    field = editor.focusProxy()
    accepted = []
    editor.shortcut_accepted.connect(accepted.append)

    qtbot.mouseClick(editor._record, Qt.MouseButton.LeftButton)
    assert editor._summary.text() == "按键…"
    assert editor.draft_value() is None and editor.value() == "Ctrl+S"
    qtbot.keyClick(field, Qt.Key.Key_Escape)
    assert editor.draft_value() == editor.value() == "Ctrl+S"
    assert accepted == []

    qtbot.mouseClick(editor._record, Qt.MouseButton.LeftButton)
    assert editor._accept.isEnabled()
    if use_enter:
        qtbot.keyClick(field, Qt.Key.Key_Return)
    else:
        assert editor._clear.isHidden()
        qtbot.mouseClick(editor._accept, Qt.MouseButton.LeftButton)
    assert not editor.is_recording()
    assert editor.value() is None
    assert editor.key_sequence().isEmpty()
    assert editor.display_text() == ""
    assert editor._summary.text() == "未绑定"
    assert accepted == [None]


def test_modifiers_repeat_and_backspace_do_not_add_unintended_steps(qtbot):
    editor = ShortcutEditor(allow_multi_step=True, max_sequence_length=2)
    _window, _ = _host(qtbot, editor)
    field = editor.focusProxy()
    editor.start_recording()
    qtbot.keyClick(field, Qt.Key.Key_Control)
    qtbot.keyClick(field, Qt.Key.Key_Shift)
    assert editor.draft_value() is None
    qtbot.keyClick(field, Qt.Key.Key_F3)
    repeat = QKeyEvent(
        QEvent.Type.KeyPress, Qt.Key.Key_F3, Qt.KeyboardModifier.NoModifier, "", True
    )
    QApplication.sendEvent(field, repeat)
    assert editor.draft_value() == "F3"
    qtbot.keyClick(field, Qt.Key.Key_S, CTRL)
    qtbot.keyClick(field, Qt.Key.Key_A, CTRL)
    assert editor.draft_value() == "F3, Ctrl+S"
    qtbot.keyClick(field, Qt.Key.Key_Backspace)
    assert editor.draft_value() == "F3"
    qtbot.keyClick(field, Qt.Key.Key_Return, CTRL)
    assert editor.draft_value() == "F3, Ctrl+Return"
    qtbot.keyClick(field, Qt.Key.Key_Escape)
    assert editor.value() is None
    assert editor.draft_value() is None


def test_default_recording_replaces_the_previous_chord_and_preserves_loaded_sequences(qtbot):
    editor = ShortcutEditor("Ctrl+K, Ctrl+C")
    _window, _ = _host(qtbot, editor)
    field = editor.focusProxy()
    assert editor.start_recording()
    qtbot.keyClick(field, Qt.Key.Key_A, CTRL)
    assert editor.draft_value() == "Ctrl+A"
    qtbot.keyClick(field, Qt.Key.Key_D, CTRL)
    assert editor.draft_value() == "Ctrl+D"
    assert editor.value() == "Ctrl+K, Ctrl+C"
    qtbot.keyClick(field, Qt.Key.Key_Escape)
    assert editor.draft_value() == "Ctrl+K, Ctrl+C"

    assert editor.start_recording()
    qtbot.keyClick(field, Qt.Key.Key_F3)
    qtbot.keyClick(field, Qt.Key.Key_F4)
    qtbot.keyClick(field, Qt.Key.Key_Return)
    assert editor.value() == "F4"


def test_existing_shortcut_is_suppressed_during_recording(qtbot):
    editor = ShortcutEditor("Ctrl+O")
    host, outside = _host(qtbot, editor)
    action = QAction("保存", host)
    action.setShortcut(QKeySequence("Ctrl+S"))
    host.addAction(action)
    triggered = []
    action.triggered.connect(lambda: triggered.append(True))
    outside.setFocus()
    qtbot.keyClick(outside, Qt.Key.Key_S, CTRL)
    assert triggered == [True]

    editor.set_bindings([ShortcutBinding("save", "保存", "Ctrl+S")])
    editor.start_recording()
    assert editor._accept.isEnabled() and editor._accept._color == "success"
    qtbot.keyClick(editor.focusProxy(), Qt.Key.Key_S, CTRL)
    assert triggered == [True]
    assert editor.draft_value() == "Ctrl+S"
    assert editor.conflicts()[0].kind == "exact"
    assert "保存" in editor._error
    assert not editor._accept.isEnabled() and editor._accept._color == "default"
    assert not editor.accept()
    qtbot.keyClick(editor.focusProxy(), Qt.Key.Key_Return)
    assert editor.is_recording()
    assert editor.value() == "Ctrl+O"

    editor.set_bindings([])
    assert editor.conflicts() == ()
    assert editor._accept.isEnabled() and editor._accept._color == "success"
    assert editor.accept()
    assert editor.value() == "Ctrl+S"


def test_tab_navigates_inside_and_leaving_cancels(qtbot):
    editor = ShortcutEditor("F3", default_value="F4")
    _window, outside = _host(qtbot, editor)
    editor.start_recording()
    field = editor.focusProxy()
    qtbot.keyClick(field, Qt.Key.Key_F5)
    qtbot.keyClick(field, Qt.Key.Key_Tab)
    qtbot.waitUntil(lambda: QApplication.focusWidget() is editor._clear)
    assert editor.is_recording()
    qtbot.keyClick(editor._clear, Qt.Key.Key_Tab, Qt.KeyboardModifier.ShiftModifier)
    qtbot.waitUntil(field.hasFocus)
    assert editor.draft_value() == "F5"
    outside.setFocus()
    qtbot.waitUntil(lambda: not editor.is_recording())
    assert editor.draft_value() == editor.value() == "F3"


def test_clear_reset_readonly_and_disable_follow_commit_rules(qtbot):
    editor = ShortcutEditor("Ctrl+O", default_value="F2")
    _window, _ = _host(qtbot, editor)
    updates, accepted = [], []
    editor.value_changed.connect(updates.append)
    editor.shortcut_accepted.connect(accepted.append)

    editor.start_recording()
    qtbot.keyClick(editor.focusProxy(), Qt.Key.Key_F5)
    qtbot.mouseClick(editor._clear, Qt.MouseButton.LeftButton)
    assert editor.draft_value() is None and editor.value() == "Ctrl+O"
    qtbot.keyClick(editor.focusProxy(), Qt.Key.Key_Escape)
    assert updates == [None, "F5", None, "Ctrl+O"]
    assert accepted == []
    editor.start_recording()
    qtbot.keyClick(editor.focusProxy(), Qt.Key.Key_F5)
    qtbot.mouseClick(editor._clear, Qt.MouseButton.LeftButton)
    editor._accept.click()
    assert editor.value() is None
    assert accepted == [None]
    assert editor.restore_default()
    assert editor.draft_value() == "F2"
    editor._accept.click()
    assert editor.value() == "F2"
    assert accepted == [None, "F2"]

    editor.start_recording()
    qtbot.keyClick(editor.focusProxy(), Qt.Key.Key_F6)
    editor.set_is_readonly(True)
    assert not editor.start_recording()
    assert not editor.is_recording()
    assert editor.draft_value() == "F2"
    editor.set_value(QKeySequence(Qt.Key.Key_F7))
    assert updates[-1] == "F7"
    assert accepted == [None, "F2"]
    editor.set_is_readonly(False)
    assert editor.start_recording()
    editor.set_is_disabled(True)
    assert not editor.start_recording()
    assert not editor.is_recording()


def test_required_binding_refuses_empty_draft_and_invalid_refill(qtbot):
    editor = ShortcutEditor("F2", allow_empty=False, max_sequence_length=1)
    _window, _ = _host(qtbot, editor)
    editor.start_recording()
    assert not editor._accept.isEnabled() and editor._accept._color == "default"
    qtbot.keyClick(editor.focusProxy(), Qt.Key.Key_Return)
    assert editor.is_recording() and editor.value() == "F2"
    assert not editor.restore_default()
    qtbot.keyClick(editor.focusProxy(), Qt.Key.Key_F6)
    assert editor._accept.isEnabled() and editor._accept._color == "success"
    qtbot.mouseClick(editor._clear, Qt.MouseButton.LeftButton)
    assert editor.draft_value() is None
    assert not editor.accept()
    assert not editor._accept.isEnabled()
    with pytest.raises(ValueError, match="最多支持 1 段"):
        editor.set_value("Ctrl+K, Ctrl+C")
    assert editor.is_recording()
    assert editor.value() == "F2"
    editor.set_value("F3")
    assert not editor.is_recording()
    assert editor.draft_value() == editor.value() == "F3"


def test_empty_default_is_restorable_and_hiding_reverts_draft(qtbot):
    editor = ShortcutEditor("F3", default_value="")
    host, _ = _host(qtbot, editor)
    assert editor.restore_default()
    assert editor.draft_value() is None and editor.value() == "F3"
    host.hide()
    assert not editor.is_recording()
    assert editor.draft_value() == editor.value() == "F3"


def test_keycaps_reflow_with_width_and_theme(qtbot):
    sequence = "Ctrl+Alt+Shift+F1, Ctrl+Alt+Shift+F2, Ctrl+Alt+Shift+F3, Ctrl+Alt+Shift+F4"
    editor = ShortcutEditor(sequence)
    host, _ = _host(qtbot, editor)
    host.resize(315, 220)
    scroll = editor._keycap_scroll
    viewport = scroll.viewport()
    bar = scroll.horizontalScrollBar()
    qtbot.waitUntil(lambda: bar.maximum() > 65)
    assert editor._keycaps.isVisible() and not editor._summary.isVisible()
    assert not bar.isVisible()
    modifier = "Cmd" if sys.platform == "darwin" else "Ctrl"
    option = "Option" if sys.platform == "darwin" else "Alt"
    assert editor.focusProxy().toolTip() == ", ".join(
        f"{modifier}+{option}+Shift+F{index}" for index in range(1, 5)
    )
    record_pos = editor._record.pos()
    point = viewport.rect().center()
    assert host.childAt(host.mapFromGlobal(viewport.mapToGlobal(point))) is viewport
    for pixels, angle, expected in ((0, -120, 48), (-17, 0, 65), (0, 120, 17)):
        event = QWheelEvent(
            QPointF(point),
            QPointF(viewport.mapToGlobal(point)),
            QPoint(0, pixels),
            QPoint(0, angle),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        QApplication.sendEvent(viewport, event)
        assert event.isAccepted()
        qtbot.waitUntil(lambda expected=expected: bar.value() == expected)

    assert editor._record.pos() == record_pos
    assert not editor.is_recording()
    host.resize(1000, 220)
    qtbot.waitUntil(lambda: bar.maximum() == 0 and bar.value() == 0)
    assert editor._keycaps._groups[-1][1][-1].children_text() == "F4"
    editor.set_theme("dark")
    assert editor.value() == sequence
    qtbot.mouseClick(viewport, Qt.MouseButton.LeftButton)
    QApplication.processEvents()
    assert editor.is_recording()


def test_preferred_and_bounded_width_keeps_recording_buttons_visible(qtbot):
    editor = ShortcutEditor(
        "Ctrl+Shift+A", width=160, min_width=142, max_width=165, default_value="F2"
    )
    host, _ = _host(qtbot, editor)
    assert editor.sizeHint().width() == 160
    assert editor.minimumWidth() == 142
    assert editor.maximumWidth() == editor.width() == 165
    idle_height = editor._card.height()
    editor.start_recording()
    qtbot.waitUntil(lambda: editor._clear.x() < editor._accept.x())
    assert editor._card.height() == idle_height
    for button in (editor._clear, editor._accept):
        top_left = button.mapTo(editor, QPoint())
        assert 0 <= top_left.x() < top_left.x() + button.width() <= editor.width()
        assert button.y() == editor._accept.y()
    qtbot.keyClick(editor.focusProxy(), Qt.Key.Key_A, CTRL)
    qtbot.waitUntil(editor._keycaps.isVisible)
    assert editor._card.height() == idle_height

    editor.cancel()
    host.resize(160, 220)
    qtbot.waitUntil(lambda: editor.width() < 165)
    assert editor.width() >= 142
    assert ShortcutEditor().sizeHint().width() == 280
    assert ShortcutEditor(width=320, max_width=200).sizeHint().width() == 200
    assert ShortcutEditor(width=None, min_width=140).sizeHint().width() >= 140


@pytest.mark.parametrize(
    "widths", [{"width": 0}, {"min_width": False}, {"min_width": 300, "max_width": 200}]
)
def test_invalid_editor_widths_are_rejected(qapp, widths):
    with pytest.raises(ValueError, match="width"):
        ShortcutEditor(**widths)


def test_compact_card_replaces_pencil_with_inline_recording_actions(qtbot):
    editor = ShortcutEditor("Ctrl+Shift+A", default_value="F2")
    _window, _ = _host(qtbot, editor)
    assert isinstance(editor._card, Card)
    assert editor._keycaps.isVisible()
    assert [cap.children_text() for cap in editor._keycaps._groups[0][1]] == (
        ["Cmd", "Shift", "A"] if sys.platform == "darwin" else ["Ctrl", "Shift", "A"]
    )
    assert editor._record.isVisible()
    assert editor._record.text() == ""
    assert not editor._record.icon().isNull()
    assert not any(button.isVisible() for button in (editor._clear, editor._accept))
    assert not editor._label.isVisible()
    qtbot.mouseClick(editor._record, Qt.MouseButton.LeftButton)
    assert editor.is_recording()
    assert editor._record.isHidden()
    assert editor._summary.text() == "按键…"
    assert editor._hint.parentWidget() is editor
    assert all(button._variant == "bordered" for button in editor._buttons)
    for button in (editor._clear, editor._accept):
        assert button.isVisible()
        assert not button.icon().isNull()
    qtbot.keyClick(editor.focusProxy(), Qt.Key.Key_Escape)
    assert editor._record.isVisible()


def test_clicking_non_focusable_blank_space_discards_the_draft(qtbot):
    editor = ShortcutEditor("F4", label="保存")
    window, _ = _host(qtbot, editor)
    blank = QWidget()
    blank.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    blank.setMinimumHeight(20)
    window.layout().addWidget(blank)
    field = editor.focusProxy()
    accepted = []
    editor.shortcut_accepted.connect(accepted.append)
    editor.start_recording()
    qtbot.keyClick(field, Qt.Key.Key_F6)
    assert field.hasFocus() and editor.draft_value() == "F6"
    qtbot.mouseClick(blank, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: not editor.is_recording())
    assert field.hasFocus()
    assert editor.draft_value() == editor.value() == "F4"
    assert accepted == []


def test_icon_key_display_uses_kbd_icons_and_keeps_letter_labels(qtbot):
    editor = ShortcutEditor("Ctrl+Shift+A", key_display="icon")
    _window, _ = _host(qtbot, editor)
    _, (control, shift, letter), _ = editor._keycaps._groups[0]
    assert control.keys() == (["command"] if sys.platform == "darwin" else ["ctrl"])
    assert shift.keys() == ["shift"]
    assert any(
        label.pixmap() and not label.pixmap().isNull() for label in shift.findChildren(QLabel)
    )
    assert letter.keys() == ["A"]
    assert any(label.text() == "A" for label in letter.findChildren(QLabel))
    assert editor.value() == "Ctrl+Shift+A"
    with pytest.raises(ValueError, match="key_display"):
        ShortcutEditor(key_display="invalid")


@pytest.mark.parametrize("key_display", ["text", "icon"])
def test_plus_connects_only_adjacent_visible_keys(qtbot, key_display):
    editor = ShortcutEditor("Ctrl+Shift+A, F2", key_display=key_display)
    _window, _ = _host(qtbot, editor)
    group, (control, shift, letter), (first_plus, second_plus) = editor._keycaps._groups[0]
    expected = [control, first_plus, shift, second_plus, letter]
    assert [group.layout().itemAt(index).widget() for index in range(5)] == expected
    assert [plus.text() for plus in (first_plus, second_plus)] == ["+", "+"]
    assert all(widget.isVisible() for widget in expected)
    assert editor._keycaps._separators[0].isVisible()

    editor.set_value("Ctrl++")
    assert first_plus.isVisible()
    assert editor.focusProxy().toolTip().endswith("++")
    assert not second_plus.isVisible()
    assert not editor._keycaps._separators[0].isVisible()

    editor.set_value("F1")
    assert not first_plus.isVisible()


@pytest.mark.parametrize("limit", [False, 0, 5])
def test_invalid_maximum_sequence_length_is_rejected(qapp, limit):
    with pytest.raises(ValueError, match="最大段数"):
        ShortcutEditor(max_sequence_length=limit)
