"""在独立 Qt 进程中测量按压绘制的像素边界，避免只检查动画属性。"""

from __future__ import annotations

import json

from PySide6.QtCore import QEvent, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QGraphicsScene, QGraphicsView, QWidget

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


def render_proxy_button(app: QApplication, zoom: float) -> dict:
    """测量图形场景中按钮的按压绘制结果。

    Args:
        app: 测试使用的 Qt 应用实例。
        zoom: 图形视图在两个轴上的缩放倍数。

    Returns:
        按下前、按下后和松手后的绘制边界，以及点击信号次数。
    """
    from hero_side_ui import Button

    scene = QGraphicsScene()
    scene.setSceneRect(-500, -500, 1_000, 1_000)
    body = _Canvas()
    body.resize(216, 164)
    # 按钮离代理原点一段距离，复现 Qt 对嵌入式子控件的绘制问题。
    button = Button("Press", variant="solid", theme="dark", disable_ripple=True, parent=body)
    button.setGeometry(32, 76, 144, 44)
    proxy = scene.addWidget(body)
    view = QGraphicsView(scene)
    view.resize(620, 440)
    view.scale(zoom, zoom)
    view.centerOn(108, 82)
    view.show()
    app.processEvents()
    viewport = view.viewport()
    rect = view.mapFromScene(proxy.mapToScene(QRectF(button.geometry()))).boundingRect()
    clicked = QSignalSpy(button.clicked)
    try:
        before = _bounds(viewport.grab(rect).toImage())
        QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=rect.center())
        assert button.isDown()
        animation = button._press_scale._anim
        animation.setCurrentTime(animation.duration())
        pressed = _bounds(viewport.grab(rect).toImage())
        QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, pos=rect.center())
        animation.setCurrentTime(animation.duration())
        restored = _bounds(viewport.grab(rect).toImage())
        return {
            "before": before,
            "pressed": pressed,
            "restored": restored,
            "clicked": clicked.count(),
        }
    finally:
        view.close()
        view.setScene(None)
        scene.clear()
        view.deleteLater()
        app.sendPostedEvents(None, int(QEvent.Type.DeferredDelete))


if __name__ == "__main__":
    application = QApplication([])
    report = render_probe(application)
    report["proxy_buttons"] = [render_proxy_button(application, zoom) for zoom in (1.0, 2.0)]
    print(json.dumps(report))
