"""快捷键编辑器、绑定和冲突的公开入口。"""

from ._sequence import ShortcutBinding, ShortcutConflict
from .shortcut_editor import ShortcutEditor

__all__ = ["ShortcutBinding", "ShortcutConflict", "ShortcutEditor"]
