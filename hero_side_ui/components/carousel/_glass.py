"""为轮播叠层采样实时页面，并在局部绘制毛玻璃。"""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap
from shiboken6 import isValid

from ..._shared.overlays.blur import gaussian_blur
from ...icons import get_icon
from ..button import Button

_BLUR_RADIUS = 9
_SAMPLE_PADDING = 2 * _BLUR_RADIUS


class _GlassSample:
    """缓存小块背景，源像素变化时才重新模糊。"""

    def __init__(self) -> None:
        """准备空的采样缓存。"""
        self.raw = None
        self.blurred = QPixmap()

    def refresh(self, target, pages) -> None:
        """合成目标背后可见的页面像素，保留高 DPI 比例。

        Args:
            target: 位于视口内的叠层控件。
            pages: 按绘制顺序排列的可见页面。
        """
        if not target.isVisible() or target.size().isEmpty():
            return
        pad = _SAMPLE_PADDING
        area = target.geometry().adjusted(-pad, -pad, pad, pad)
        dpr = target.devicePixelRatioF()
        source = QPixmap(area.size() * dpr)
        source.setDevicePixelRatio(dpr)
        source.fill(Qt.GlobalColor.transparent)
        with QPainter(source) as painter:
            for page in pages:
                if not isValid(page) or not page.isVisible():
                    continue
                section = page.geometry().intersected(area)
                if not section.isEmpty():
                    effect = page.effect
                    if effect is not None and effect.isEnabled():
                        painter.save()
                        painter.translate(page.pos() - area.topLeft())
                        effect.paint_frame(painter)
                        painter.restore()
                    else:
                        local = section.translated(-page.pos())
                        painter.drawPixmap(section.topLeft() - area.topLeft(), page.grab(local))
        raw = source.toImage()
        if raw != self.raw or self.blurred.devicePixelRatioF() != dpr:
            self.raw = raw
            self.blurred = gaussian_blur(source, radius=_BLUR_RADIUS)
            target.update()

    def paint(self, painter: QPainter, shape: QPainterPath) -> None:
        """把当前的背景绘制在指定轮廓内。

        Args:
            painter: 用于绘制背景的画笔。
            shape: 限制背景绘制范围的路径。
        """
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.save()
        painter.setClipPath(shape)
        if not self.blurred.isNull():
            painter.drawPixmap(QPoint(-_SAMPLE_PADDING, -_SAMPLE_PADDING), self.blurred)
        painter.restore()


class _GlassButton(Button):
    """在库内扁平按钮下面绘制背景，保留按钮的主题和交互。"""

    def __init__(self, *, icon_rotation: int = 0, **kwargs) -> None:
        """按既有 Button 参数创建按钮并初始化毛玻璃缓存。

        Args:
            icon_rotation: 图标顺时针旋转的角度。
            **kwargs: 传给 Button 的属性。
        """
        self._icon_rotation = icon_rotation
        super().__init__(**kwargs)
        self.glass = _GlassSample()

    def _render_icon(self, size: int, color: str) -> QIcon:
        """旋转原图标，并沿用 Button 计算的当前前景色。

        Args:
            size: 图标边长，单位为逻辑像素。
            color: 按钮当前状态使用的前景色。

        Returns:
            应用当前旋转角度和前景色的图标。
        """
        if not self._icon_rotation:
            return super()._render_icon(size, color)
        icon = get_icon(
            self._icon_src,
            size=size,
            color=color,
            color_light_theme=color,
            color_dark_theme=color,
            opacity=1.0,
            rotate=self._icon_rotation,
            rotate_overflow=True,
        )
        return QIcon(icon.pixmap(QSize(size, size), 1.0))

    def _get_variant_styles(self, colors: dict) -> tuple:
        """首尾不可用的箭头也沿用扁平按钮的半透明底色。

        Args:
            colors: 当前主题和按钮语义色的配色表。

        Returns:
            普通、悬停与禁用三种状态的样式。
        """
        normal, hover, _ = super()._get_variant_styles(colors)
        return normal, hover, normal

    def paintEvent(self, event) -> None:
        """先绘制圆形模糊背景，再交给 Button 绘制前景。

        Args:
            event: Qt 绘制事件。
        """
        shape = QPainterPath()
        shape.addEllipse(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5))
        tint = QColor(12, 12, 15, 52) if self._theme == "dark" else QColor(252, 252, 255, 66)
        with QPainter(self) as painter:
            self.glass.paint(painter, shape)
            painter.fillPath(shape, tint)
        super().paintEvent(event)


class _CarouselGlass:
    """把多个叠层的局部采样合并到同一个刷新节拍。"""

    def _schedule_glass(self, damage=None) -> None:
        """页面切换或局部重绘时请求下一次采样。

        Args:
            damage: 需要检查的视口局部区域。省略时检查所有叠层。
        """
        if self._capturing_glass or self._glass_timer.isActive() or not self.isVisible():
            return
        pad = _SAMPLE_PADDING
        if any(
            layer.isVisible()
            and (
                damage is None or layer.geometry().adjusted(-pad, -pad, pad, pad).intersects(damage)
            )
            for layer in self._glass_layers
        ):
            self._glass_timer.start()

    def _refresh_glass(self) -> None:
        """更新可见叠层的小块快照，限制绘制事件的递归。"""
        self._capturing_glass = True
        try:
            pages = tuple(self._page_hosts[page] for page in self._positions if isValid(page))
            for layer in self._glass_layers:
                layer.glass.refresh(layer, pages)
        finally:
            self._capturing_glass = False
