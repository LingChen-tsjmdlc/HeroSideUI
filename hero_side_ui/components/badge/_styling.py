"""Badge 配色 token：复用 Chip 同源映射；border 由 show_outline 决定不在此产出。"""

from __future__ import annotations

from PySide6.QtGui import QColor

from ..._shared.colors import build_chip_styles
from ...themes import HEROUI_COLORS
from ...themes.theme_values import get_content_background


def build_badge_styles(variant: str, color: str, theme: str) -> dict:
    """返回角标配色 token（复用 Chip 同源映射）。

    Args:
        variant: 变体名；非法值回退 solid。
        color: 语义色名，透传给 chip 的取色器。
        theme: 主题名，dark 走深色取值。

    Returns:
        含 bg / fg / shadow_color / has_shadow 的 dict；
        border 不在此产出，由 Badge 按 show_outline 决定。
    """
    if variant not in ("solid", "flat", "faded", "shadow"):
        variant = "solid"
    tok = build_chip_styles(variant, color, theme)
    if variant == "flat" and theme == "dark":
        ramp = HEROUI_COLORS.get(color, HEROUI_COLORS["primary"])
        base = QColor(get_content_background(theme))
        tint = QColor(ramp[500])
        alpha = 0.15 if color == "default" else 0.2
        rgb = tuple(
            round(bg + (fg - bg) * alpha)
            for bg, fg in zip(base.getRgb()[:3], tint.getRgb()[:3], strict=True)
        )
        tok["bg"] = QColor(*rgb).name()
    return {
        "bg": tok["bg"],
        "fg": tok["fg"],
        "shadow_color": tok["shadow_color"],
        "has_shadow": tok["has_shadow"],
    }
