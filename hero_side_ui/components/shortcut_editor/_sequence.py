"""快捷键的规范化、冲突检测与按键展示。"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Literal

from PySide6.QtCore import QKeyCombination, Qt
from PySide6.QtGui import QKeySequence

ShortcutInput = str | QKeySequence | None
_PORTABLE = QKeySequence.SequenceFormat.PortableText
_NATIVE = QKeySequence.SequenceFormat.NativeText
MAX_SEQUENCE_LENGTH = 4
IGNORED_KEYS = frozenset(
    {
        Qt.Key.Key_unknown,
        Qt.Key.Key_Shift,
        Qt.Key.Key_Control,
        Qt.Key.Key_Alt,
        Qt.Key.Key_AltGr,
        Qt.Key.Key_Meta,
        Qt.Key.Key_Super_L,
        Qt.Key.Key_Super_R,
    }
)
_KEYCAP_LABELS = {
    Qt.Key.Key_Return: "Enter",
    Qt.Key.Key_Enter: "Enter",
    Qt.Key.Key_Backtab: "Tab",
}
_KEYCAP_ICONS = {
    Qt.Key.Key_Return: "enter",
    Qt.Key.Key_Enter: "enter",
    Qt.Key.Key_Backspace: "backspace",
    Qt.Key.Key_Delete: "delete",
    Qt.Key.Key_Escape: "escape",
    Qt.Key.Key_Tab: "tab",
    Qt.Key.Key_Backtab: "tab",
    Qt.Key.Key_Left: "left",
    Qt.Key.Key_Right: "right",
    Qt.Key.Key_Up: "up",
    Qt.Key.Key_Down: "down",
    Qt.Key.Key_PageUp: "pageup",
    Qt.Key.Key_PageDown: "pagedown",
    Qt.Key.Key_Home: "home",
    Qt.Key.Key_End: "end",
    Qt.Key.Key_CapsLock: "capslock",
    Qt.Key.Key_Space: "space",
}


def _split_steps(text: str) -> Iterator[str]:
    """按 Qt 的逗号格式分段，保留作为实体按键的逗号。"""
    while text:
        comma = text.find(",")
        if comma == -1 or comma == len(text) - 1:
            yield text
            return
        if text[comma + 1] == ",":
            comma += 1
        yield text[:comma].strip()
        text = text[comma + 1 :].lstrip()


def sequence_parts(sequence: QKeySequence) -> tuple[QKeyCombination, ...]:
    """按录入顺序读取 Qt 快捷键的各段。"""
    return tuple(sequence[index] for index in range(sequence.count()))


def parse_sequence(value: ShortcutInput, *, limit: int = MAX_SEQUENCE_LENGTH) -> QKeySequence:
    """解析 Qt 快捷键对象或 PortableText，并校验每一段。

    Args:
        value: 要解析的快捷键。None 和空字符串表示未绑定。
        limit: 允许的最大段数。

    Returns:
        校验后的 QKeySequence 副本。

    Raises:
        TypeError: 输入类型不受支持。
        ValueError: 按键或段数无效。
    """
    if value is None:
        return QKeySequence()
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return QKeySequence()
        steps = tuple(_split_steps(text))
        if len(steps) > limit:
            raise ValueError(f"快捷键最多支持 {limit} 段")
        sequence = QKeySequence.fromString(text, _PORTABLE)
        if sequence.count() != len(steps):
            raise ValueError(f"无效的快捷键：{value!r}")
    elif isinstance(value, QKeySequence):
        sequence = QKeySequence(value)
    else:
        raise TypeError("快捷键必须是字符串、QKeySequence 或 None")
    if sequence.count() > limit:
        raise ValueError(f"快捷键最多支持 {limit} 段")
    if any(part.key() in IGNORED_KEYS or not part.key() for part in sequence_parts(sequence)):
        raise ValueError(f"无效的快捷键：{value!r}")
    return sequence


def portable_text(sequence: QKeySequence) -> str | None:
    """返回用于配置持久化的文本。"""
    return sequence.toString(_PORTABLE) or None


def keycap_tokens(
    combination: QKeyCombination,
    *,
    platform: str,
    swap_ctrl_meta: bool = True,
    use_icons: bool = False,
) -> list[str]:
    """把一段 Qt 组合键拆成供 Kbd 渲染的按键。

    Args:
        combination: 一段组合键。
        platform: 显示平台，mac、win 或 linux。
        swap_ctrl_meta: macOS 下是否采用 Qt 默认的 Ctrl 和 Meta 映射。
        use_icons: 是否优先返回 Kbd 的图标键名。

    Returns:
        先放修饰键，再放普通按键的展示列表。
    """
    is_mac = platform == "mac"
    ctrl, alt, shift = ("ctrl", "alt", "shift") if use_icons else ("Ctrl", "Alt", "Shift")
    meta = {"win": "win" if use_icons else "Win", "mac": "command" if use_icons else "Cmd"}.get(
        platform, "Meta"
    )
    if is_mac and not use_icons:
        alt = "Option"
    if is_mac and swap_ctrl_meta:
        ctrl, meta = meta, ctrl
    modifiers = combination.keyboardModifiers()
    tokens = [
        token
        for flag, token in (
            (Qt.KeyboardModifier.ControlModifier, ctrl),
            (Qt.KeyboardModifier.AltModifier, alt),
            (Qt.KeyboardModifier.ShiftModifier, shift),
            (Qt.KeyboardModifier.MetaModifier, meta),
            (Qt.KeyboardModifier.KeypadModifier, "Num"),
        )
        if modifiers & flag
    ]
    key = combination.key()
    labels = _KEYCAP_ICONS if use_icons else _KEYCAP_LABELS
    format_ = _NATIVE if use_icons else _PORTABLE
    token = labels.get(key) or QKeySequence(QKeyCombination(key)).toString(format_)
    return [*tokens, token]


@dataclass(frozen=True, slots=True)
class ShortcutBinding:
    """一个参与冲突检测的命令绑定。

    Attributes:
        action_id: 命令 ID，编辑同一命令时用它排除自身。
        label: 用于错误提示的命令名称。
        shortcut: 快捷键或未绑定的 None，构造后以 PortableText 表示。
    """

    action_id: str
    label: str
    shortcut: ShortcutInput

    def __post_init__(self) -> None:
        object.__setattr__(self, "shortcut", portable_text(parse_sequence(self.shortcut)))


@dataclass(frozen=True, slots=True)
class ShortcutConflict:
    """一个重复或前缀重叠的绑定。

    Attributes:
        binding: 与当前候选快捷键发生冲突的命令绑定。
        kind: exact 表示完全重复，prefix 表示前缀重叠。
    """

    binding: ShortcutBinding
    kind: Literal["exact", "prefix"]


def find_conflicts(
    sequence: QKeySequence, bindings: Iterable[ShortcutBinding], *, action_id: str | None
) -> tuple[ShortcutConflict, ...]:
    """检查同一作用范围内的重复绑定和双向前缀重叠。"""
    candidate = sequence_parts(sequence)
    if not candidate:
        return ()
    conflicts = []
    for binding in bindings:
        if binding.action_id == action_id or binding.shortcut is None:
            continue
        other = sequence_parts(parse_sequence(binding.shortcut))
        length = min(len(candidate), len(other))
        if candidate[:length] == other[:length]:
            kind = "exact" if len(candidate) == len(other) else "prefix"
            conflicts.append(ShortcutConflict(binding, kind))
    return tuple(conflicts)
