"""用对应顶点生成播放和暂停之间的路径。"""

import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

_PLAY = (((7, 5), (13, 8.5), (13, 15.5), (7, 19)), ((13, 8.5), (19, 12), (19, 12), (13, 15.5)))
_PAUSE = (((5, 5), (9, 5), (9, 19), (5, 19)), ((15, 5), (19, 5), (19, 19), (15, 19)))


def play_pause_icon(
    size: int, dpr: float, color: str, stroke_width: float, fraction: float
) -> QIcon:
    """绘制同一组顶点在播放和暂停之间的形态。

    Args:
        size: 图标逻辑边长。
        dpr: 设备像素比。
        color: 图标前景色。
        stroke_width: 24 × 24 坐标系中的描边宽度。
        fraction: 0 表示播放图标，1 表示暂停图标。

    Returns:
        保留缩放密度的图标。
    """
    pixels = math.ceil(size * dpr)
    pixmap = QPixmap(pixels, pixels)
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    scale = size / 24
    with QPainter(pixmap) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(scale, scale)
        ink = QColor(color)
        painter.setBrush(ink)
        pen = QPen(ink, stroke_width)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen if stroke_width else Qt.PenStyle.NoPen)
        for start, end in zip(_PLAY, _PAUSE, strict=True):
            vertices = [
                QPointF(x + (u - x) * fraction, y + (v - y) * fraction)
                for (x, y), (u, v) in zip(start, end, strict=True)
            ]
            path = QPainterPath(vertices[0])
            for vertex in vertices[1:]:
                path.lineTo(vertex)
            path.closeSubpath()
            painter.drawPath(path)
    return QIcon(pixmap)
