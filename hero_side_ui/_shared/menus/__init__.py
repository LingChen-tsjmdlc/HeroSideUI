"""提供菜单尺寸与圆角的共享计算。"""

from ...themes import DROPDOWN_SIZES


def frame_radius(radius: str) -> str:
    """将菜单外框圆角映射到对应档位。

    Args:
        radius: 菜单项圆角档位。

    Returns:
        外框圆角档位；full 映射为 lg。
    """
    return "lg" if radius == "full" else radius


def menu_min_width(size: str, explicit: int | None = None) -> int:
    """解析菜单最小宽度。

    Args:
        size: 菜单尺寸档位。
        explicit: 显式最小宽度；None 表示使用尺寸配置。

    Returns:
        尚未受可用区域限制的最小像素宽度。
    """
    cfg = DROPDOWN_SIZES.get(size, DROPDOWN_SIZES["md"])
    return int(explicit if explicit is not None else cfg["menu_min_width"])


def height_cap(*limits: int | None) -> int:
    """合并可选的菜单高度上限。

    Args:
        *limits: 各项像素上限；None 不参与计算。

    Returns:
        有效上限中的最小值；没有上限时返回 0。
    """
    values = [max(1, int(value)) for value in limits if value is not None]
    return min(values) if values else 0


def content_height(content: int, cap: int = 0) -> int:
    """按高度上限裁定菜单内容高度。

    Args:
        content: 内容自然高度。
        cap: 高度上限；非正数表示不限。

    Returns:
        至少为 1 的内容像素高度。
    """
    return max(1, min(content, cap) if cap > 0 else content)
