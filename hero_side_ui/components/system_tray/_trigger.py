"""解析与规范化系统托盘点击触发器，并做单双击判别。

触发器语法：``[修饰键+]按键[@双击]``。

- 按键：left / right / middle。
- 修饰键：ctrl / shift / alt，可组合，``+`` 连接，顺序任意。
- 点击次数：省略为单击；``@double`` 为双击。

输入大小写不敏感，规范化输出统一小写、修饰键按 ctrl、shift、alt 排序。
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QTimer

_KEYS = ("left", "right", "middle")
_MODIFIERS = ("ctrl", "shift", "alt")

OPEN_MENU = "open_menu"
NONE = "none"


def normalize_trigger(trigger: str) -> str:
    """校验并规范化触发器描述符。

    Args:
        trigger: 触发器描述符，如 ``"CTRL+Right@Double"``。

    Returns:
        规范化描述符，如 ``"ctrl+right@double"``。

    Raises:
        TypeError: 输入不是字符串。
        ValueError: 语法错误、按键非法、修饰键非法或重复。
    """
    if not isinstance(trigger, str):
        raise TypeError("trigger must be a string")
    text = trigger.strip()
    if not text:
        raise ValueError(
            f"trigger {trigger!r} is empty; expected [modifiers+]key[@double] like 'ctrl+left'"
        )
    double = False
    if "@" in text:
        text, _, suffix = text.partition("@")
        if suffix.strip().lower() != "double":
            raise ValueError(
                f"trigger {trigger!r}: unknown click count {suffix!r}; only '@double' is supported"
            )
        double = True
    parts = [part.strip().lower() for part in text.split("+") if part.strip()]
    if not parts:
        raise ValueError(f"trigger {trigger!r} has no key; expected left / right / middle")
    key = parts[-1]
    modifiers = parts[:-1]
    if key not in _KEYS:
        raise ValueError(
            f"trigger {trigger!r}: key must be one of {list(_KEYS)} (modifiers come before the key)"
        )
    seen = set()
    for modifier in modifiers:
        if modifier not in _MODIFIERS:
            raise ValueError(
                f"trigger {trigger!r}: modifier must be one of {list(_MODIFIERS)}, got {modifier!r}"
            )
        if modifier in seen:
            raise ValueError(f"trigger {trigger!r}: duplicate modifier {modifier!r}")
        seen.add(modifier)
    ordered = sorted(modifiers, key=_MODIFIERS.index)
    result = "+".join([*ordered, key])
    if double:
        result += "@double"
    return result


def split_trigger(trigger: str) -> tuple[tuple[str, ...], str, bool]:
    """拆解已规范化触发器的三个组成部分。

    Args:
        trigger: 已通过 normalize_trigger 的描述符；原始输入也先内部规范化。

    Returns:
        (修饰键元组按 ctrl、shift、alt 排序, 按键名, 是否双击)。

    Raises:
        ValueError / TypeError: 描述符非法，同 normalize_trigger。
    """
    normalized = normalize_trigger(trigger)
    double = "@double" in normalized
    if double:
        normalized = normalized[: -len("@double")]
    *modifiers, key = normalized.split("+")
    return tuple(modifiers), key, double


def snapshot_to_trigger(modifiers: frozenset[str], key: str, double: bool = False) -> str:
    """把修饰键集合与按键组合成规范化描述符。

    Args:
        modifiers: 修饰键集合，只允许 ctrl / shift / alt。
        key: 按键名，left / right / middle。
        double: 是否双击。

    Returns:
        规范化描述符。

    Raises:
        ValueError: 按键或修饰键非法。
    """
    if key not in _KEYS:
        raise ValueError(f"key must be one of {list(_KEYS)}, got {key!r}")
    unknown = set(modifiers) - set(_MODIFIERS)
    if unknown:
        raise ValueError(f"unknown modifiers {sorted(unknown)!r}")
    ordered = [m for m in _MODIFIERS if m in modifiers]
    result = "+".join([*ordered, key])
    if double:
        result += "@double"
    return result


def validate_action(action) -> None:
    """校验触发器动作取值。

    Args:
        action: "open_menu"、"none" 或任意可调用对象。

    Raises:
        ValueError: 动作字符串取值非法。
        TypeError: 动作既不是字符串也不是可调用对象。
    """
    if callable(action):
        return
    if isinstance(action, str):
        if action in (OPEN_MENU, NONE):
            return
        raise ValueError(f"action {action!r} is unknown; use 'open_menu', 'none' or a callable")
    raise TypeError(f"action must be 'open_menu', 'none' or a callable, got {type(action)!r}")


def guard_menu_entry(bindings: dict, has_items: bool) -> None:
    """校验菜单入口守卫：菜单非空时左键或右键常规路径必须能开菜单。

    Args:
        bindings: 触发器到动作的绑定表；键已规范化，值已通过 validate_action。
        has_items: 菜单当前是否有菜单项。

    Raises:
        ValueError: 菜单非空但没有 left / right 单击触发器绑定 open_menu。
    """
    if not has_items:
        return
    # 文档约定：中键或纯双击入口不算数，菜单必须在左/右键单击的常规路径上可达。
    ok = any(bindings.get(key) == OPEN_MENU for key in _KEYS[:2])
    if not ok:
        raise ValueError(
            "menu is not empty but neither left nor right single-click opens it; "
            "keep menu_on, or bind('left'/'right', 'open_menu')"
        )


class DoubleClickResolver:
    """按需判别单击与双击的延迟派发器。

    只有绑定了 ``@double`` 的按键才产生延迟；其余按键的单击立即派发。
    双击窗口时长由外部注入（调用方取 QApplication.doubleClickInterval()），
    本类不持有对 QApplication 的引用，便于离屏单元测试。

    判别规则：
    - 窗口内同按键、同修饰键的第二次点击 → 双击生效，单击被吞掉。
    - 超时未等到第二次 → 单击生效。
    - 第二次点击修饰键不同 → 前一次立即按单击生效，不合并。
    - 不同按键互不影响，各自独立判别。
    """

    def __init__(
        self,
        *,
        double_interval_ms: int,
        on_single: Callable[[str], None],
        on_double: Callable[[str], None],
    ):
        """初始化判别器。

        Args:
            double_interval_ms: 双击判别窗口时长，毫秒；取系统双击间隔。
            on_single: 单击确认回调，参数为规范化触发器描述符。
            on_double: 双击确认回调，参数为规范化触发器描述符。
        """
        self._interval = int(double_interval_ms)
        self._on_single = on_single
        self._on_double = on_double
        self._pending: dict[str, tuple[str, QTimer]] = {}
        self._recent_double: str | None = None

    def set_double_interval(self, interval_ms: int) -> None:
        """更新双击判别窗口时长。

        Args:
            interval_ms: 新的系统双击间隔，毫秒。
        """
        self._interval = max(0, int(interval_ms))

    def click(self, trigger: str, *, supports_double: bool) -> None:
        """提交一次按键点击，由判别器决定单击或双击派发。

        Args:
            trigger: 不含双击标记的规范化单击描述符，如 "ctrl+right"。
            supports_double: 该按键是否绑定了双击动作；False 时立即按单击派发。
        """
        pending = self._pending.pop(trigger, None)
        if pending is not None:
            double_trigger, timer = pending
            timer.stop()
            timer.deleteLater()
            self._recent_double = double_trigger
            self._on_double(double_trigger)
            return
        # 同按键不同修饰键的待定点击：前一次立即按单击生效，不合并。
        key = trigger.split("+")[-1]
        for stale in [t for t in self._pending if t.split("+")[-1] == key]:
            _double_trigger, timer = self._pending.pop(stale)
            timer.stop()
            timer.deleteLater()
            self._on_single(stale)
        if not supports_double or self._interval <= 0:
            self._on_single(trigger)
            return
        double_trigger = f"{trigger}@double"
        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(lambda: self._expire(trigger, double_trigger))
        self._pending[trigger] = (double_trigger, timer)
        timer.start(self._interval)

    def cancel_pending(self, key: str | None = None) -> None:
        """作废未决的判别定时器，不派发任何动作。

        Args:
            key: 只作废该按键（left / right / middle）的待定点击；None 全部作废。
        """
        targets = [
            (trigger, entry)
            for trigger, entry in self._pending.items()
            if key is None or trigger.split("+")[-1] == key
        ]
        for trigger, (_, timer) in targets:
            timer.stop()
            timer.deleteLater()
            del self._pending[trigger]

    def pending_triggers(self) -> tuple[str, ...]:
        """返回当前待判别的单击描述符。

        Returns:
            按提交顺序无关的描述符元组。
        """
        return tuple(self._pending)

    def take_recent_double(self, single: str) -> bool:
        """消费判别器最近合成的一次双击，用于吞掉系统的重复双击事件。

        Windows 双击时序为 Trigger,Trigger,DoubleClick：前两次单击已被
        判别器合成为双击动作，随后的系统 DoubleClick 事件属于重复通知，
        调用方凭本方法识别并丢弃。

        Args:
            single: 单击描述符（不含 @double 标记）。

        Returns:
            True 表示最近的双击与该按键匹配且未被消费过。
        """
        expected = f"{single}@double"
        if self._recent_double == expected:
            self._recent_double = None
            return True
        return False

    def _expire(self, trigger: str, double_trigger: str) -> None:
        """判别窗口超时，按单击派发。

        Args:
            trigger: 单击描述符。
            double_trigger: 对应的双击描述符，仅用于一致性校验。
        """
        entry = self._pending.pop(trigger, None)
        if entry is None:
            return
        _stored_double, timer = entry
        timer.deleteLater()
        self._on_single(trigger)
