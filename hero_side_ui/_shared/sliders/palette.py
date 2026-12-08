"""提供普通滑块与弹性轨道共用的颜色。"""

from PySide6.QtGui import QColor

from ...themes import HEROUI_COLORS


def track_bg_color(theme: str) -> QColor:
    """获取随主题变化的未填充轨道颜色。

    Args:
        theme: 当前有效主题。

    Returns:
        半透明的默认轨道颜色。
    """
    color = QColor(HEROUI_COLORS["default"][600 if theme == "dark" else 300])
    color.setAlphaF(0.5)
    return color
