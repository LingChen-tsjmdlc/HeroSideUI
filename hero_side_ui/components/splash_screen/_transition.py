"""启动窗口几何和两层内容的交接动画。"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QEasingCurve, QPoint, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from ..._shared.overlays.blur import gaussian_blur
from ..._shared.overlays.native_frame import suppress_native_frame


def _capture_content(widget: QWidget) -> QPixmap:
    """捕获透明的启动内容，不把窗口底色烘焙到图层。

    Args:
        widget: 启动画面的内容根控件。

    Returns:
        保留设备像素比的透明快照。
    """
    ratio = widget.devicePixelRatioF()
    image = QPixmap(widget.size() * ratio)
    image.setDevicePixelRatio(ratio)
    image.fill(Qt.GlobalColor.transparent)
    widget.render(image, QPoint(), renderFlags=QWidget.RenderFlag.DrawChildren)
    return image


class Expansion(QWidget):
    """在独立的预绘制窗口中显示扩张轮廓。"""

    first_frame_ready = Signal()

    def __init__(
        self,
        startup: QWidget,
        main: QWidget,
        start: QRect,
        target: QRect,
        scale: float,
        blur: float,
        *,
        path_for: Callable[[QRectF], QPainterPath],
        background: QColor,
        border: QColor,
    ):
        """准备交接快照和缓动曲线。

        Args:
            startup: 当前启动内容。
            main: 已按最终尺寸布置的主窗口。
            start: 启动窗口的全局矩形。
            target: 主窗口的全局客户区矩形。
            scale: 启动内容最终缩放系数。
            blur: 模糊半径，单位为逻辑像素。
            path_for: 与启动窗口共用的轮廓生成函数。
            background: 窗口的底色。
            border: 窗口的描边色。
        """
        flags = (
            Qt.WindowType.SplashScreen
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint
            | Qt.WindowType.WindowTransparentForInput
        )
        if QGuiApplication.platformName() == "windows":
            flags |= Qt.WindowType.WindowStaysOnTopHint
        super().__init__(None, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.start = QRect(start)
        self.target = QRect(target)
        self.progress = 0.0
        self.setGeometry(start.united(target))
        self._path_for = path_for
        self._background = background
        self._border = border
        self._painted = False
        self._frame_timer = QTimer(self, singleShot=True)
        self._frame_timer.timeout.connect(self._notify_first_frame)
        self._scale = scale
        self._outgoing = _capture_content(startup)
        self._incoming = main.grab()
        self._blurred = None
        if blur and not self._outgoing.isNull():
            source = self._outgoing
            if source.width() > 768:
                source = source.scaledToWidth(768, Qt.TransformationMode.SmoothTransformation)
            self._blurred = gaussian_blur(source, blur * source.width() / self._outgoing.width())
        self._geometry_curve = QEasingCurve(QEasingCurve.Type.OutCubic)
        self._incoming_curve = QEasingCurve(QEasingCurve.Type.OutQuad)

    def outline(self) -> QRect:
        """计算绘制区内当前可见的轮廓。

        Returns:
            以全局逻辑像素表示的窗口矩形。
        """
        fraction = self._geometry_curve.valueForProgress(self.progress)
        return QRect(
            *(
                round(start + (end - start) * fraction)
                for start, end in zip(self.start.getRect(), self.target.getRect(), strict=True)
            )
        )

    def set_progress(self, value: float) -> None:
        """更新轮廓及被旧轮廓覆盖的区域。

        Args:
            value: 0 到 1 的过渡进度。
        """
        previous = self.outline()
        self.progress = value
        dirty = previous.united(self.outline())
        self.update(dirty.translated(-self.geometry().topLeft()))

    def showEvent(self, event) -> None:
        """关闭透明绘制区外围的系统描边。

        Args:
            event: Qt 显示事件。
        """
        super().showEvent(event)
        suppress_native_frame(self)

    def paintEvent(self, event) -> None:
        """绘制不改变顶层几何的转场画面。

        Args:
            event: Qt 绘制事件。
        """
        outline = self.outline()
        offset = outline.topLeft() - self.geometry().topLeft()
        path = self._path_for(QRectF(QPoint(), outline.size()))
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            painter.fillRect(event.rect(), Qt.GlobalColor.transparent)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            painter.translate(offset)
            painter.fillPath(path, self._background)
            painter.save()
            painter.setClipPath(path)
            self._paint_layers(painter, outline)
            painter.restore()
            painter.strokePath(path, QPen(self._border))
        if not self._painted and self.isVisible():
            self._painted = True
            self._frame_timer.start(0)

    def _notify_first_frame(self) -> None:
        """转场窗口首帧可用后通知启动窗口让出画面。"""
        if not self.isVisible():
            return
        handle = self.windowHandle()
        if handle is None or not handle.isExposed():
            self._frame_timer.start(8)
            return
        self.first_frame_ready.emit()

    def _paint_layers(self, painter: QPainter, window: QRect) -> None:
        """在当前可见轮廓内合成两层快照。

        Args:
            painter: 已裁剪到窗口圆角内的绘制器。
            window: 当前窗口的全局矩形。
        """
        incoming = max(0.0, (self.progress - 0.31) / 0.69)
        if incoming > 0 and not self._incoming.isNull():
            painter.setOpacity(self._incoming_curve.valueForProgress(incoming))
            center = self.target.toRectF().center() - window.topLeft()
            incoming_rect = QRectF(0, 0, self.target.width(), self.target.height())
            incoming_rect.moveCenter(center)
            painter.drawPixmap(incoming_rect, self._incoming, QRectF(self._incoming.rect()))

        outgoing = min(1.0, self.progress / 0.48)
        if outgoing == 1 or self._outgoing.isNull():
            return
        scale = 1 - (1 - self._scale) * outgoing
        width, height = self._outgoing.deviceIndependentSize().toTuple()
        outgoing_rect = QRectF(0, 0, width * scale, height * scale)
        outgoing_rect.moveCenter(QRectF(0, 0, window.width(), window.height()).center())
        opacity = 1 - outgoing**1.5
        strength = outgoing if self._blurred is not None else 0.0
        painter.setOpacity(opacity * (1 - strength))
        painter.drawPixmap(outgoing_rect, self._outgoing, QRectF(self._outgoing.rect()))
        if self._blurred is not None:
            painter.setOpacity(opacity * strength)
            painter.drawPixmap(outgoing_rect, self._blurred, QRectF(self._blurred.rect()))
