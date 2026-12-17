"""提供控件整体的按压缩放效果。"""

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QObject,
    QPoint,
    Qt,
)
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QGraphicsEffect, QWidget
from shiboken6 import isValid

from ._transition import SharedPropertyAnimation


class _ScaleEffect(QGraphicsEffect):
    """将控件的缩放和透明度合并到同一张源图。"""

    def __init__(self, parent: QWidget, *, paint_in_proxy: bool = False):
        """初始化缩放效果。

        Args:
            parent: 接受图形效果的控件。
            paint_in_proxy: 嵌入场景代理时由控件自身的画笔处理效果。
        """
        super().__init__(parent)
        self._scale = 1.0
        self._opacity = 1.0
        self._paint_in_proxy = paint_in_proxy
        self.setEnabled(False)

    def scale(self) -> float:
        """查询源图当前的缩放比例。

        Returns:
            源图相对原尺寸的比例。
        """
        return self._scale

    def setScale(self, value: float):
        """设置缩放比例，静止时让 Qt 直接绘制控件。

        Args:
            value: 相对控件原始尺寸的缩放比例。
        """
        self._scale = value
        self._refresh()

    def opacity(self) -> float:
        """读取当前源图不透明度。

        Returns:
            0 到 1 之间的源图不透明度。
        """
        return self._opacity

    def setOpacity(self, value: float) -> None:
        """更新淡入淡出进度，与按压缩放共用同一个源图。

        Args:
            value: 源图的不透明度，范围为 0 到 1。
        """
        self._opacity = min(1.0, max(0.0, value))
        self._refresh()

    def _refresh(self) -> None:
        """同步图形效果开关与重绘请求。"""
        direct = self._uses_widget_painter()
        enabled = (self._scale < 0.999 or self._opacity < 1.0) and not direct
        if enabled != self.isEnabled():
            self.setEnabled(enabled)
        elif enabled:
            self.update()
        if direct:
            self.parent().update()

    def _uses_widget_painter(self) -> bool:
        """判断按压效果是否由控件画笔绘制。

        Returns:
            已启用代理绘制且宿主窗口嵌入 Qt 图形场景时为 True。
        """
        return self._paint_in_proxy and self.parent().window().graphicsProxyWidget() is not None

    def draw(self, painter: QPainter):
        """将源图像按缩放比例居中绘制。

        Args:
            painter: Qt 提供的目标画笔。
        """
        if not painter.isActive() or self._opacity == 0.0:
            return

        # 源控件单独栅格化，避免嵌套控件在同一个设备上再次开启 QPainter。
        offset = QPoint()
        mode = Qt.CoordinateSystem.LogicalCoordinates
        pixmap = self.sourcePixmap(mode, offset)
        if pixmap.isNull():
            return

        painter.save()
        painter.setOpacity(painter.opacity() * self._opacity)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        # 截图宽高是物理像素；围绕逻辑边界缩放画布，由 Qt 处理截图的 DPR。
        center = self.sourceBoundingRect(mode).center()
        painter.translate(center)
        painter.scale(self._scale, self._scale)
        painter.translate(-center)
        # sourcePixmap 的偏移包含截图留白，必须保留，避免内容在按下时跳位。
        painter.drawPixmap(offset, pixmap)
        painter.restore()


class PressScaleEffect(QObject):
    """将按下与松开状态换算为控件整体缩放。"""

    def __init__(
        self,
        target: QWidget,
        scale_factor: float = 0.97,
        press_duration: int = 80,
        release_duration: int = 150,
        parent: QObject | None = None,
        *,
        paint_in_proxy: bool = False,
    ):
        """安装并初始化按压效果。

        Args:
            target: 接受图形效果的控件。
            scale_factor: 按下后的缩放比例。
            press_duration: 按下过渡毫秒数。
            release_duration: 松开过渡毫秒数。
            parent: Qt 父对象；省略时使用 target。
            paint_in_proxy: 嵌入场景时交给能自行应用缩放和透明度的控件绘制。
        """
        super().__init__(parent or target)
        self._scale_factor = scale_factor
        self._press_duration = press_duration
        self._release_duration = release_duration
        self._enabled = True

        self._effect = _ScaleEffect(target, paint_in_proxy=paint_in_proxy)
        target.setGraphicsEffect(self._effect)

        self._animation = None

    @property
    def _anim(self):
        """首次播放或读取句柄时创建可复用的原生过渡。"""
        if self._animation is None:
            self._animation = SharedPropertyAnimation(self, b"scale_value", self)
            self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        return self._animation

    def _get_scale(self) -> float:
        """读取动画属性对应的比例。

        Returns:
            当前缩放比例，图形效果已销毁时返回 1.0。
        """
        try:
            return self._effect.scale()
        except RuntimeError:
            return 1.0

    def _set_scale(self, value: float):
        """更新动画属性对应的缩放比例。

        Args:
            value: 相对控件原尺寸的比例。
        """
        try:
            self._effect.setScale(value)
        except RuntimeError:
            self._anim.stop()

    scale_value = Property(float, _get_scale, _set_scale)

    def _widget_paint_state(self) -> tuple[float, float]:
        """读取由控件画笔应用的按压效果。

        Returns:
            缩放比例与不透明度。由图形效果负责绘制时返回 (1.0, 1.0)。
        """
        effect = self._effect
        if isValid(effect) and effect._uses_widget_painter():
            scale, opacity = effect.scale(), effect.opacity()
            return (scale if scale < 0.999 else 1.0), opacity
        return 1.0, 1.0

    def _sync_paint_target(self) -> None:
        """控件重新挂载或显示后，根据当前宿主同步绘制路径。"""
        if isValid(self._effect):
            self._effect._refresh()

    def press(self):
        """过渡到按下缩放比例。"""
        if not self._enabled:
            return
        try:
            start = self._effect.scale()
        except RuntimeError:
            return
        self._anim.stop()
        self._anim.setStartValue(start)
        self._anim.setEndValue(self._scale_factor)
        self._anim.setDuration(self._press_duration)
        self._anim.start()

    def release(self):
        """恢复到原始缩放比例。"""
        if not self._enabled:
            return
        try:
            start = self._effect.scale()
        except RuntimeError:
            return
        self._anim.stop()
        self._anim.setStartValue(start)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(self._release_duration)
        self._anim.start()

    def reset(self):
        """停止当前动画并立即恢复原始缩放。"""
        if self._animation is not None:
            self._animation.stop()
        self._set_scale(1.0)

    def set_enabled(self, enabled: bool):
        """设置动画开关，关闭时立即恢复原始缩放。

        Args:
            enabled: 是否允许播放按压动画。
        """
        self._enabled = bool(enabled)
        if not self._enabled:
            self.reset()
