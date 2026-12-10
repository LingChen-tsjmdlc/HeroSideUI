"""将托盘命令连接到共享的原生菜单转换器。"""

from ..context_menu._native import (
    NativeMenuBuilder as _NativeMenuBuilder,
)
from ..context_menu._native import (
    is_linux,
    is_mac,
    mac_key_sequence,
    mac_shortcut_text,
    normalize_shortcut_tokens,
)


class NativeMenuBuilder(_NativeMenuBuilder):
    """将原生 QAction 的键传给托盘对象。"""

    def __init__(self, tray):
        """绑定托盘的命令入口。

        Args:
            tray: 原生菜单所属的 SystemTray。
        """
        super().__init__(tray._on_native_menu_action)


__all__ = [
    "NativeMenuBuilder",
    "is_linux",
    "is_mac",
    "mac_key_sequence",
    "mac_shortcut_text",
    "normalize_shortcut_tokens",
]
