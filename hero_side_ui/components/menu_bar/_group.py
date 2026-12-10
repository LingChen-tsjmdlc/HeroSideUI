"""定义菜单栏分类配置。"""

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class MenuBarGroup:
    """菜单栏的一项顶层分类。

    Attributes:
        key: 同一菜单栏内唯一的分类键。
        label: 顶层分类文字。
        items: ContextMenu 支持的菜单项和分组。
        access_key: 单个 ASCII 字母或数字。
        enabled: 是否允许打开分类。
    """

    key: str
    label: str
    items: Iterable = ()
    access_key: str | None = None
    enabled: bool = True

    def __post_init__(self):
        """规范化访问键并持有可重复读取的项目序列。

        Raises:
            ValueError: 分类键、显示文字、访问键或启用状态非法。
        """
        if not isinstance(self.key, str) or not self.key.strip():
            raise ValueError("group key must be a non-empty string")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("group label must be a non-empty string")
        key = self.access_key
        if key is not None:
            if not isinstance(key, str) or len(key) != 1 or not key.isascii() or not key.isalnum():
                raise ValueError("access_key must be an ASCII letter or digit")
            object.__setattr__(self, "access_key", key.upper())
        if not isinstance(self.enabled, bool):
            raise ValueError("enabled must be a bool")
        object.__setattr__(self, "items", tuple(self.items))
