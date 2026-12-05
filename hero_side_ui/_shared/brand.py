"""HeroSideUI 品牌图标：库内组件共用的默认视觉标识。

矢量几何绘制，无文件与网络依赖；单色版本跟随主题前景色，
彩色版本使用品牌蓝。SplashScreen 示例与 SystemTray 默认图标共用。
"""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter

# 品牌蓝与 HeroUI primary 色一致。
BRAND_BLUE = "#006FEE"


def brand_image(
    size: int = 124,
    *,
    device_pixel_ratio: float = 2.0,
    color: str | None = None,
    rounded: bool = True,
) -> QImage:
    """绘制品牌标志位图。

    标志为圆角方块加白色双竖条横档图案（"II" 形）。

    Args:
        size: 逻辑像素边长。
        device_pixel_ratio: 位图物理分辨率倍率；高分屏托盘取 2 以上。
        color: 方块底色；None 用品牌蓝。
        rounded: 是否绘制圆角方块底；False 时只画白色图案。

    Returns:
        透明背景的品牌标志位图。
    """
    physical = max(1, int(size * device_pixel_ratio))
    image = QImage(physical, physical, QImage.Format.Format_ARGB32_Premultiplied)
    image.setDevicePixelRatio(device_pixel_ratio)
    image.fill(Qt.GlobalColor.transparent)
    with QPainter(image) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        if rounded:
            painter.setBrush(QColor(color or BRAND_BLUE))
            painter.drawRoundedRect(QRectF(0, 0, size, size), size * 16 / 62, size * 16 / 62)
        # 图案按 62 逻辑边长的源稿比例缩放：竖条 6x26、横档 10x5。
        scale = size / 62
        left = QRectF(20 * scale, 18 * scale, 6 * scale, 26 * scale)
        right = QRectF(36 * scale, 18 * scale, 6 * scale, 26 * scale)
        bar = QRectF(26 * scale, 28 * scale, 10 * scale, 5 * scale)
        for rect in (left, right, bar):
            painter.fillRect(rect, Qt.GlobalColor.white)
    return image
