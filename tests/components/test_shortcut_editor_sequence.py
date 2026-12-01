"""覆盖快捷键格式、平台按键映射和冲突判断。"""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence

from hero_side_ui import ShortcutBinding, ShortcutConflict
from hero_side_ui.components.shortcut_editor._sequence import (
    find_conflicts,
    keycap_tokens,
    parse_sequence,
    portable_text,
    sequence_parts,
)


@pytest.mark.parametrize(
    ("value", "canonical"),
    [
        (None, None),
        ("  ", None),
        (QKeySequence(), None),
        ("ctrl+s", "Ctrl+S"),
        ("Ctrl+K,Ctrl+C", "Ctrl+K, Ctrl+C"),
        ("Ctrl++, Ctrl+,, F2, Num+1", "Ctrl++, Ctrl+,, F2, Num+1"),
        (QKeySequence(Qt.Key.Key_F5), "F5"),
    ],
)
def test_portable_sequence_roundtrip(qapp, value, canonical):
    sequence = parse_sequence(value)
    assert portable_text(sequence) == canonical
    assert parse_sequence(canonical) == sequence


@pytest.mark.parametrize(
    "value",
    ["Ctrl+", "Ctrl+K,", "Ctrl+S, NotAKey", "A, B, C, D, E", QKeySequence(Qt.Key.Key_Control)],
)
def test_sequence_rejects_incomplete_unknown_and_excess_keys(qapp, value):
    with pytest.raises(ValueError, match="快捷键"):
        parse_sequence(value)


def test_sequence_rejects_wrong_type_and_honors_limit(qapp):
    with pytest.raises(TypeError, match="快捷键"):
        parse_sequence(123)
    with pytest.raises(ValueError, match="最多支持 1 段"):
        parse_sequence("Ctrl+K, Ctrl+C", limit=1)
    with pytest.raises(ValueError, match="最多支持 1 段"):
        parse_sequence(parse_sequence("Ctrl+K, Ctrl+C"), limit=1)


@pytest.mark.parametrize(
    ("platform", "swap", "expected"),
    [
        ("win", True, ["Ctrl", "Alt", "Shift", "Win", "+"]),
        ("linux", True, ["Ctrl", "Alt", "Shift", "Meta", "+"]),
        ("mac", True, ["Cmd", "Option", "Shift", "Ctrl", "+"]),
        ("mac", False, ["Ctrl", "Option", "Shift", "Cmd", "+"]),
    ],
)
def test_keycaps_follow_platform_without_splitting_plus_key(qapp, platform, swap, expected):
    combination = sequence_parts(parse_sequence("Ctrl+Alt+Shift+Meta++"))[0]
    assert keycap_tokens(combination, platform=platform, swap_ctrl_meta=swap) == expected


def test_conflicts_include_exact_and_both_prefix_directions(qapp):
    bindings = (
        ShortcutBinding("self", "自身", "Ctrl+K"),
        ShortcutBinding("comment", "注释", "Ctrl+K, Ctrl+C"),
        ShortcutBinding("prefix", "前缀", "Ctrl+K"),
        ShortcutBinding("none", "未绑定", None),
        ShortcutBinding("other", "不同前缀", "Ctrl+O, Ctrl+C"),
    )
    assert find_conflicts(parse_sequence(None), bindings, action_id="self") == ()
    assert find_conflicts(parse_sequence("Ctrl+K"), bindings, action_id="self") == (
        ShortcutConflict(bindings[1], "prefix"),
        ShortcutConflict(bindings[2], "exact"),
    )
    assert find_conflicts(parse_sequence("Ctrl+K, Ctrl+C"), bindings, action_id="self") == (
        ShortcutConflict(bindings[1], "exact"),
        ShortcutConflict(bindings[2], "prefix"),
    )
    assert find_conflicts(parse_sequence("Ctrl+K, Ctrl+X"), bindings, action_id="self") == (
        ShortcutConflict(bindings[2], "prefix"),
    )
