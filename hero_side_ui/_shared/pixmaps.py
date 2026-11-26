"""为控件快照创建保留设备像素比的透明画布。"""

import math

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPixmap


def transparent_pixmap(logical_size: QSize, dpr: float) -> QPixmap:
    """按逻辑尺寸分配物理像素，保留小数缩放时最后一行和一列。

    Args:
        logical_size: 控件的逻辑尺寸。
        dpr: 本次截图所在控件的设备像素比。

    Returns:
        已设置 DPR 的透明画布；无效尺寸返回空图。
    """
    if logical_size.isEmpty():
        return QPixmap()
    pixmap = QPixmap(math.ceil(logical_size.width() * dpr), math.ceil(logical_size.height() * dpr))
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    return pixmap
