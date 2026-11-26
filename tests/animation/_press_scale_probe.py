"""在独立 Qt 进程中测量按压绘制的像素边界，避免只检查动画属性。"""

from __future__ import annotations

import json

from PySide6.QtCore import QRect
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QApplication, QWidget

from hero_side_ui.animation import PressScaleEffect


class _Canvas(QWidget):
    """提供固定纯色背景，便于从真实渲染结果中识别内容边界。"""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(9, 11, 13))


class _Content(QWidget):
    """绘制实心矩形和内部标记，同时检查整体大小及内部内容的缩放。"""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(20, 80, 200))
        painter.fillRect(QRect(54, 8, 12, 44), QColor(255, 255, 255))


def _bounds(image, *, marker: bool = False) -> list[int]:
    """返回前景或内部白色标记的物理像素边界。"""
    points = []
    for y in range(image.height()):
        for x in range(image.width()):
            color = image.pixelColor(x, y)
            matches = (
                min(color.red(), color.green(), color.blue()) > 240
                if marker
                else color.blue() > 100
            )
            if matches:
                points.append((x, y))
    if not points:
        raise AssertionError("按压后绘制内容丢失")
    xs, ys = zip(*points, strict=True)
    return [min(xs), min(ys), max(xs) + 1, max(ys) + 1]


def render_probe(app: QApplication) -> dict:
    """从真实 QGraphicsEffect 渲染中测量原始、按压和恢复三种状态。"""
    canvas = _Canvas()
    canvas.resize(240, 130)
    content = _Content(canvas)
    content.setGeometry(40, 25, 120, 60)
    effect = PressScaleEffect(content, scale_factor=0.8)
    canvas.show()
    app.processEvents()
    snapshots = {}
    try:
        for name, scale in (("normal", 1.0), ("pressed", 0.8), ("released", 1.0)):
            effect._effect.setScale(scale)
            app.processEvents()
            image = canvas.grab().toImage()
            snapshots[name] = {
                "bounds": _bounds(image),
                "marker_bounds": _bounds(image, marker=True),
            }
        return {"device_pixel_ratio": canvas.devicePixelRatioF(), "snapshots": snapshots}
    finally:
        canvas.close()
        canvas.deleteLater()


def validate_probe(report: dict) -> None:
    """检查实际绘制尺寸、位置及内部标记，容许小数 DPI 带来的像素取整。"""
    dpr = report["device_pixel_ratio"]
    expected = {
        "normal": {"bounds": (40, 25, 160, 85), "marker_bounds": (94, 33, 106, 77)},
        "pressed": {"bounds": (52, 31, 148, 79), "marker_bounds": (95.2, 37.4, 104.8, 72.6)},
        "released": {"bounds": (40, 25, 160, 85), "marker_bounds": (94, 33, 106, 77)},
    }
    for state, regions in expected.items():
        for region, rectangle in regions.items():
            actual = report["snapshots"][state][region]
            for observed, logical in zip(actual, rectangle, strict=True):
                assert abs(observed - logical * dpr) <= 2, (dpr, state, region, actual, rectangle)
    assert report["snapshots"]["normal"] == report["snapshots"]["released"]


if __name__ == "__main__":
    application = QApplication([])
    print(json.dumps(render_probe(application)))
