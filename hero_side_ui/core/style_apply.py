"""按最终值应用共享样式，减少相同配置的 Qt 写入。"""

from PySide6.QtGui import QFont, QPalette


def apply_stylesheet(widget, stylesheet: str) -> bool:
    """仅在最终样式表变化时写入。

    Args:
        widget: 目标 QWidget。
        stylesheet: 完整样式表。

    Returns:
        本次是否写入样式表。
    """
    if widget.styleSheet() == stylesheet:
        return False
    widget.setStyleSheet(stylesheet)
    return True


def apply_font(widget, font: QFont) -> bool:
    """仅在字体属性变化时写入，允许调用方据此更新几何。

    Args:
        widget: 目标 QWidget。
        font: 最终字体。

    Returns:
        本次是否写入字体。
    """
    current = widget.font()
    if current == font and current.resolveMask() == font.resolveMask():
        return False
    widget.setFont(font)
    return True


def apply_palette(widget, palette: QPalette) -> bool:
    """仅在颜色或显式角色掩码变化时写入调色板。

    Args:
        widget: 目标 QWidget。
        palette: 最终调色板。

    Returns:
        本次是否写入调色板。
    """
    current = widget.palette()
    if current == palette and current.resolveMask() == palette.resolveMask():
        return False
    widget.setPalette(palette)
    return True
