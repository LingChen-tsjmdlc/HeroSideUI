"""共享的高 DPI 高斯模糊。"""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QGraphicsBlurEffect, QGraphicsPixmapItem, QGraphicsScene


def gaussian_blur(source: QPixmap, radius: float = 16) -> QPixmap:
    """对快照应用高斯模糊并保留尺寸和设备像素比。

    Args:
        source: 要模糊的原图。
        radius: 模糊半径，单位为逻辑像素。

    Returns:
        与原图尺寸和设备像素比一致的快照。
    """
    scene = QGraphicsScene()
    item = QGraphicsPixmapItem(source)
    effect = QGraphicsBlurEffect()
    dpr = source.devicePixelRatioF()
    effect.setBlurRadius(radius * dpr)
    effect.setBlurHints(QGraphicsBlurEffect.BlurHint.QualityHint)
    item.setGraphicsEffect(effect)
    scene.addItem(item)

    blurred = QPixmap(source.size())
    blurred.setDevicePixelRatio(dpr)
    blurred.fill(Qt.GlobalColor.transparent)
    logical = QRectF(
        0, 0, source.deviceIndependentSize().width(), source.deviceIndependentSize().height()
    )
    with QPainter(blurred) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        scene.render(painter, logical, logical)
    return blurred
