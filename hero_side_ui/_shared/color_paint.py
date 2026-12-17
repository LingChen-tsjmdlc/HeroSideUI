"""颜色色块和透明底纹的共用绘制。"""

from __future__ import annotations

from functools import lru_cache
from math import ceil

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath
from PySide6.QtWidgets import QAbstractButton, QWidget

from ..icons import get_icon
from ..themes import HEROUI_COLORS, RADIUS
from ..themes.theme_values import get_foreground
from .pixmaps import transparent_pixmap


def paint_checkerboard(painter: QPainter, rect: QRectF, theme: str, cell: int = 5) -> None:
    """在给定区域绘制跟随主题的透明底纹。"""
    palette = HEROUI_COLORS["default"]
    base, alternate = (800, 600) if theme == "dark" else (50, 200)
    painter.fillRect(rect, QColor(palette[base]))
    alternate_color = QColor(palette[alternate])
    tiles = _checker_tiles(rect.x(), rect.y(), rect.width(), rect.height(), cell)
    painter.save()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(alternate_color)
    painter.drawRects(tiles)
    painter.restore()


@lru_cache(maxsize=32)
def _checker_tiles(x: float, y: float, width: float, height: float, cell: int) -> list[QRectF]:
    """复用透明底纹的矩形批次。

    Args:
        x: 区域左边界。
        y: 区域上边界。
        width: 区域宽度。
        height: 区域高度。
        cell: 单格逻辑像素边长。

    Returns:
        与逐格 fillRect 相同的裁切矩形。
    """
    rect = QRectF(x, y, width, height)
    return [
        QRectF(x + column * cell, y + row * cell, cell, cell).intersected(rect)
        for row in range(ceil(height / cell))
        for column in range(row % 2, ceil(width / cell), 2)
    ]


def paint_swatch(
    painter: QPainter, rect: QRectF, color: QColor, theme: str, radius: float = 5
) -> None:
    """绘制色块，半透明时在圆角范围内显示底纹。"""
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    painter.save()
    painter.setClipPath(path)
    if color.alpha() < 255:
        paint_checkerboard(painter, rect, theme)
    painter.fillPath(path, color)
    painter.restore()
    painter.setPen(QColor(128, 128, 128, 80))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(path)


def set_color_trigger_icon(
    button: QAbstractButton,
    color: QColor,
    theme: str,
    *,
    swatch_side: int = 18,
    glyph: str = "heroicons--chevron-down",
    angle: float = 0.0,
) -> None:
    """为同一个按钮绘制圆角色块与右侧图标。

    Args:
        button: 接收组合图标的按钮。
        color: 按钮当前显示的颜色。
        theme: 用于解析图标前景色与透明底纹的实际主题。
        swatch_side: 色块边长，单位为逻辑像素。
        glyph: 右侧图标的库内资源名。
        angle: 右侧图标绕中心顺时针旋转的角度。
    """
    dpr = button.devicePixelRatioF()
    glyph_size = QSize(12, 12)
    gap = 6
    extent = QSize(swatch_side + gap + glyph_size.width(), swatch_side)
    pixmap = transparent_pixmap(extent, dpr)
    tint = get_foreground(theme)
    symbol = get_icon(glyph, size=glyph_size, color_light_theme=tint, color_dark_theme=tint)
    with QPainter(pixmap) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        paint_swatch(painter, QRectF(0.5, 0.5, swatch_side - 1, swatch_side - 1), color, theme)
        painter.translate(swatch_side + gap + glyph_size.width() / 2, swatch_side / 2)
        painter.rotate(angle)
        painter.drawPixmap(
            QPointF(-glyph_size.width() / 2, -glyph_size.height() / 2),
            symbol.pixmap(glyph_size, dpr),
        )
    if button.iconSize() != extent:
        button.setIconSize(extent)
    button.setIcon(QIcon(pixmap))


class ColorSwatch(QWidget):
    """随布局伸缩的只读色块。"""

    def __init__(self, theme: str, parent: QWidget | None = None, *, radius: str = "md"):
        super().__init__(parent)
        self._color = QColor(Qt.GlobalColor.transparent)
        self._theme = theme
        self._radius = radius

    def sizeHint(self) -> QSize:
        return QSize(70, 54)

    def set_color(self, color: QColor) -> None:
        """刷新色块颜色。"""
        self._color = QColor(color)
        self.update()

    def set_theme(self, theme: str) -> None:
        """刷新透明底纹的主题。"""
        self._theme = theme
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            paint_swatch(
                painter,
                QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5),
                self._color,
                self._theme,
                float(RADIUS[self._radius].removesuffix("px")),
            )
