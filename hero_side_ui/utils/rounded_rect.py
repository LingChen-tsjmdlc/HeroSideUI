"""提供支持四角独立半径的圆角矩形路径。"""

from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainterPath


def rounded_rect_path(rect, radii) -> QPainterPath:
    """按左上、右上、右下、左下半径构建闭合路径。

    Args:
        rect: 逻辑坐标中的矩形。
        radii: 单个半径，或按顺时针排列的四个半径。

    Returns:
        QPainterPath: 按矩形边长约束半径后的路径。

    Raises:
        ValueError: 独立圆角的数量不是四个。
    """
    rect = QRectF(rect)
    values = tuple(radii) if isinstance(radii, (tuple, list)) else (radii,) * 4
    if len(values) != 4:
        raise ValueError("radii must contain four corner radii")
    tl, tr, br, bl = (max(0.0, float(value)) for value in values)
    width, height = max(0.0, rect.width()), max(0.0, rect.height())
    factor = min(
        (
            1.0,
            *(
                limit / total
                for limit, total in (
                    (width, tl + tr),
                    (width, bl + br),
                    (height, tl + bl),
                    (height, tr + br),
                )
                if total > 0
            ),
        )
    )
    tl, tr, br, bl = (value * factor for value in (tl, tr, br, bl))
    x, y, right, bottom = rect.x(), rect.y(), rect.right(), rect.bottom()
    path = QPainterPath()
    path.moveTo(x + tl, y)
    path.lineTo(right - tr, y)
    if tr:
        path.arcTo(QRectF(right - 2 * tr, y, 2 * tr, 2 * tr), 90, -90)
    path.lineTo(right, bottom - br)
    if br:
        path.arcTo(QRectF(right - 2 * br, bottom - 2 * br, 2 * br, 2 * br), 0, -90)
    path.lineTo(x + bl, bottom)
    if bl:
        path.arcTo(QRectF(x, bottom - 2 * bl, 2 * bl, 2 * bl), 270, -90)
    path.lineTo(x, y + tl)
    if tl:
        path.arcTo(QRectF(x, y, 2 * tl, 2 * tl), 180, -90)
    path.closeSubpath()
    return path
