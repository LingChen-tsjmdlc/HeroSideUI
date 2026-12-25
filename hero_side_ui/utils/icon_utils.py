"""旧静态快照兼容入口，转调 icons/ 资源边界；保留 DPR=1 契约。
新组件用 Icon；新渲染代码用 hero_side_ui.icons。
"""

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QFrame, QLabel, QStyle

from ..icons import IconNotFoundError, resolve_icon
from ..icons._snapshot import static_pixmap, tinted_icon
from ..themes.theme_values import get_foreground


def _resolve_theme_aware_color() -> str:
    """返回未指定颜色时的默认图标色。

    Note:
        旧 API 的兼容边界：ThemeProvider 已存在时跟随其主题，否则用浅色主题色，
        不会创建 Provider。
    """
    from ..core import ThemeProvider

    provider = ThemeProvider.peek()
    return get_foreground(
        "dark" if provider is not None and provider.current_theme == "dark" else "light"
    )


def _icon_tint(color):
    """解析图标着色配置。

    Args:
        color: 主题默认色、原色标记或显式颜色。

    Returns:
        图标渲染使用的着色值。
    """
    if color is None:
        return _resolve_theme_aware_color()
    if isinstance(color, str) and color == "original":
        return {}
    return color.name() if isinstance(color, QColor) else color


def _load_svg_qicon(name_or_path, size, color=None, *, stroke_width=None, rotate=0) -> QIcon:
    """加载可按目标屏幕缩放的图标。

    Args:
        name_or_path: 图标名或 SVG 路径。
        size: 逻辑像素边长。
        color: 可选着色配置。
        stroke_width: 可选描边宽度。
        rotate: 旋转角度，单位为度。

    Returns:
        矢量图标；找不到资源时为空图标。
    """
    try:
        return tinted_icon(
            name_or_path, size, _icon_tint(color), stroke_width=stroke_width, rotate=rotate
        )
    except (FileNotFoundError, IconNotFoundError):
        return QIcon()


def load_svg_icon(
    name_or_path: str,
    size: int = 24,
    color=None,
    stroke_width: int | float | None = None,
    *,
    dpr: float = 1.0,
) -> QPixmap:
    """按指定设备像素比生成 SVG 快照。

    Args:
        name_or_path: 图标名或 SVG 路径；远程名需预加载。
        size: 逻辑像素边长。
        color: 可选着色配置。
        stroke_width: 可选描边宽度。
        dpr: 目标设备像素比。

    Returns:
        图标快照；缺失资源时返回透明占位图。
    """
    try:
        resolved = resolve_icon(name_or_path, stroke_width=stroke_width)
        return static_pixmap(resolved, size, _icon_tint(color), dpr=dpr)
    except (FileNotFoundError, IconNotFoundError):
        pixmap = QPixmap(round(size * dpr), round(size * dpr))
        pixmap.setDevicePixelRatio(dpr)
        pixmap.fill(Qt.GlobalColor.transparent)
        return pixmap


class _SvgIconLabel(QLabel):
    """在图标展示槽中保存 SVG 来源，按当前窗口像素比更新快照。"""

    _svg_spec = None
    _svg_pixmap = None
    _svg_dpr = 0.0
    _svg_rotation = 0.0

    def _set_svg(self, source, size, color=None, *, stroke_width=None, rotate=0):
        """更新图标的来源与显示参数。

        Args:
            source: 图标名或 SVG 路径。
            size: 逻辑像素边长。
            color: 可选着色配置。
            stroke_width: 可选描边宽度。
            rotate: 旋转角度，单位为度。
        """
        spec = (source, size, _icon_tint(color), stroke_width)
        if self._svg_spec != spec or self._svg_dpr != self.devicePixelRatioF():
            self._svg_spec = spec
            self._refresh_svg()
        self._set_svg_rotation(rotate)

    def _set_svg_rotation(self, angle):
        """只更新绘制角度。

        Args:
            angle: 旋转角度，单位为度。
        """
        if self._svg_rotation != angle:
            self._svg_rotation = angle
            self.update()

    def clear(self):
        """清除图标及其来源。"""
        self._svg_spec = None
        self._svg_pixmap = None
        super().clear()

    def _refresh_svg(self):
        """按当前屏幕像素比重建图标。"""
        source, size, color, stroke_width = self._svg_spec
        dpr = self.devicePixelRatioF()
        self._set_svg_pixmap(load_svg_icon(source, size, color, stroke_width, dpr=dpr))

    def _set_svg_pixmap(self, pixmap):
        """保存图标快照。

        Args:
            pixmap: 带设备像素比的位图。
        """
        self._svg_dpr = pixmap.devicePixelRatio()
        self._svg_pixmap = pixmap
        self.setPixmap(pixmap)

    def paintEvent(self, event):
        """按原始设备像素比对齐绘制图标。

        Args:
            event: 绘制事件。
        """
        pixmap = self._svg_pixmap
        if pixmap is None:
            super().paintEvent(event)
            return
        QFrame.paintEvent(self, event)
        margin = self.margin()
        rect = self.contentsRect().adjusted(margin, margin, -margin, -margin)
        align = QStyle.visualAlignment(self.layoutDirection(), self.alignment())
        size = pixmap.deviceIndependentSize()
        dx, dy = rect.width() - size.width(), rect.height() - size.height()
        x = rect.x() + (dx / 2 if align & Qt.AlignHCenter else dx if align & Qt.AlignRight else 0)
        y = rect.y() + (dy / 2 if align & Qt.AlignVCenter else dy if align & Qt.AlignBottom else 0)
        dpr = self._svg_dpr
        with QPainter(self) as painter:
            painter.setClipRect(rect)
            point = QPointF(round(x * dpr) / dpr, round(y * dpr) / dpr)
            angle = self._svg_rotation % 360
            if angle:
                center = point + QPointF(size.width() / 2, size.height() / 2)
                painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, angle % 90 != 0)
                painter.translate(center)
                painter.rotate(angle)
                point -= center
            painter.drawPixmap(point, pixmap)

    def event(self, event):
        """在显示或像素比变化时刷新图标。

        Args:
            event: Qt 事件。

        Returns:
            基类的事件处理结果。
        """
        result = super().event(event)
        if (
            event.type() in (QEvent.Type.Show, QEvent.Type.DevicePixelRatioChange)
            and self._svg_spec is not None
            and self._svg_dpr != self.devicePixelRatioF()
        ):
            self._refresh_svg()
        return result
