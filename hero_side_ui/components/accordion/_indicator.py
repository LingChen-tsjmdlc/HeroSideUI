"""Accordion 组件的展开/收起箭头 — 私有子组件。"""

from PySide6.QtCore import Property, QPointF
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from ...utils import load_svg_icon


class _IndicatorWidget(QWidget):
    """展开/收起箭头指示器 — 使用 SVG 图标渲染

    默认显示向右的 chevron，展开时顺时针旋转 90° 变成向下。
    """

    def __init__(self, icon_name: str = "heroicons--chevron-right-solid", parent=None):
        """初始化指示器并按默认色渲染图标。

        Args:
            icon_name: SVG 图标名，默认向右的 chevron。
            parent: Qt 父对象。
        """
        super().__init__(parent)
        self._rotation = 0.0
        self._color = QColor("#a1a1aa")
        self._icon_name = icon_name
        self._pixmap = None
        self._pixmap_key = None
        self.setFixedSize(18, 18)

    # Qt Property: rotation（供 QPropertyAnimation 驱动）
    def _get_rotation(self) -> float:
        """Property getter：返回当前旋转角度。

        Returns:
            rotation 的度数，0 为原始方向。
        """
        return self._rotation

    def _set_rotation(self, value: float):
        """Property setter：写入旋转角度并触发重绘。

        Args:
            value: 新角度（度），由 QPropertyAnimation 每帧调用。
        """
        self._rotation = value
        self.update()

    def set_rotation(self, value: float):
        """公共接口：直接设置旋转角度。

        Args:
            value: 角度（度）；展开态由调用方传 90。
        """
        self._rotation = value
        self.update()

    rotation = Property(float, _get_rotation, _set_rotation)

    def set_color(self, color: QColor):
        """设置图标颜色并按新色重渲染。

        Args:
            color: 新的 QColor，随主题切换时由宿主调用。
        """
        if self._color == color:
            return
        self._color = color
        self.update()

    def set_icon(self, icon_name: str):
        """替换 SVG 图标并重渲染。

        Args:
            icon_name: 新图标名。
        """
        if self._icon_name == icon_name:
            return
        self._icon_name = icon_name
        self.update()

    def _update_pixmap(self, dpr: float):
        """复用未旋转的图标快照。

        Args:
            dpr: 目标设备像素比。
        """
        size = max(self.width(), self.height(), 18)
        key = (self._icon_name, self._color.name(), size, dpr)
        if key != self._pixmap_key:
            self._pixmap = load_svg_icon(self._icon_name, size=size, color=self._color, dpr=dpr)
            self._pixmap_key = key

    def paintEvent(self, event):
        """以中心为轴旋转绘制图标。

        Args:
            event: Qt 绘制事件。

        Note:
            translate → rotate → translate 回原点，保证围绕几何中心旋转；
            像素图未就绪时直接返回不绘制。
        """
        self._update_pixmap(self.devicePixelRatioF())
        if self._pixmap.isNull():
            return
        size = self._pixmap.deviceIndependentSize()
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.translate(self.width() / 2.0, self.height() / 2.0)
            painter.rotate(self._rotation)
            painter.drawPixmap(QPointF(-size.width() / 2, -size.height() / 2), self._pixmap)
