"""从品牌标志生成可缓存的彩色背光。"""

from math import ceil

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter, QPixmap, QPixmapCache

from ..._shared.overlays.blur import gaussian_blur


def logo_backlight(logo: QImage | QPixmap, extent: int, radius: float) -> QPixmap:
    """依次模糊并提高饱和度，保留标志外缘的透明过渡。

    Args:
        logo: 用于生成背光的品牌图像。
        extent: 内置标志区域的基准边长。
        radius: 模糊半径，单位为逻辑像素。

    Returns:
        含透明留白的背光，原始标志仍由调用方叠在上面。
    """
    key = f"hsui:logo-glow:{logo.cacheKey()}:{extent}:{radius}"
    cached = QPixmapCache.find(key)
    if cached is not None:
        return cached
    padding = ceil(radius * 2)
    side = extent + 2 * padding
    source = QPixmap(side, side)
    source.fill(Qt.GlobalColor.transparent)
    bounds = QRectF(padding, padding, extent, extent)
    size = logo.deviceIndependentSize().scaled(bounds.size(), Qt.AspectRatioMode.KeepAspectRatio)
    target = QRectF(bounds.topLeft(), size)
    target.moveCenter(bounds.center())
    with QPainter(source) as painter:
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if isinstance(logo, QImage):
            painter.drawImage(target, logo, QRectF(logo.rect()))
        else:
            painter.drawPixmap(target, logo, QRectF(logo.rect()))

    image = gaussian_blur(source, radius).toImage().convertToFormat(QImage.Format.Format_RGBA8888)
    pixels = image.bits()
    # SVG saturate(4) 按亮度放大 RGB 差值，保留原来的透明度。
    for index in range(0, len(pixels), 4):
        if pixels[index + 3] == 0:
            continue
        red, green, blue = pixels[index], pixels[index + 1], pixels[index + 2]
        gray = (213 * red + 715 * green + 72 * blue + 500) // 1000
        base = 3 * gray
        pixels[index] = max(0, min(255, 4 * red - base))
        pixels[index + 1] = max(0, min(255, 4 * green - base))
        pixels[index + 2] = max(0, min(255, 4 * blue - base))
    result = QPixmap.fromImage(image)
    QPixmapCache.insert(key, result)
    return result
