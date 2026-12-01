"""工具函数及兼容导入入口。"""

from typing import TYPE_CHECKING

from .color_utils import aligned_color_pair, hex_to_rgba
from .icon_utils import load_svg_icon
from .widget_utils import clear_layout, safe_delete, safe_delete_many

if TYPE_CHECKING:
    from .flow_layout import FlowLayout

__all__ = [
    "FlowLayout",
    "aligned_color_pair",
    "clear_layout",
    "hex_to_rgba",
    "load_svg_icon",
    "safe_delete",
    "safe_delete_many",
]


def __getattr__(name: str):
    """按需解析旧的 FlowLayout 导入入口。

    Args:
        name: 要访问的属性名。

    Returns:
        FlowLayout 的组件类。

    Raises:
        AttributeError: 属性名不存在。
    """
    if name != "FlowLayout":
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    from .flow_layout import FlowLayout

    globals()[name] = FlowLayout
    return FlowLayout


def __dir__() -> list[str]:
    """列出模块属性和可按需加载的公开名称。"""
    return sorted({*globals(), *__all__})
