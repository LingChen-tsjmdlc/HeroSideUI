"""菜单项悬停预览浮层：承载文字或自定义控件，跟随菜单主题。"""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ..._shared.menus import frame_radius
from ..._shared.overlays.hit_test import HitThroughMixin
from ..._shared.overlays.native_frame import suppress_native_frame
from ...core.shadow_paint import layers_for, paint_inset, paint_shadow, shadow_margin
from ...themes import RADIUS
from ...themes.theme_values import get_popup_background
from ..text import Text

# 预览主体的默认宽度上限与内边距（像素）
PREVIEW_MAX_WIDTH = 320
PREVIEW_PADDING = 10
# 预览主体与菜单行之间的间隙（像素）
PREVIEW_GAP = 6


class PreviewPopup(HitThroughMixin, QWidget):
    """悬停预览浮层：自绘弹层背景，内容为文字或用户控件。

    仅服务菜单项悬停预览；带指向箭头的气泡场景（托盘图标悬停）
    直接复用 Popover 组件，不在此处扩展。
    """

    def __init__(self, owner, item):
        """创建预览浮层并装载预览内容。

        Args:
            owner: 菜单控制器，提供主题与圆角配置。
            item: 触发预览的菜单项或预览值本身。传菜单项时预览取其
                _preview 字段；传字符串或控件时直接作为预览内容。
        """
        super().__init__(
            None,
            Qt.WindowType.ToolTip
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        value = item._preview if hasattr(item, "_preview") else item
        self._theme = owner._theme
        self._radius = frame_radius(owner._radius)
        self._shadow = owner._shadow
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._content = self._build_content(value)
        self._layout.addWidget(self._content)
        margin = shadow_margin(layers_for(self._shadow, self._theme))
        self._margin = margin
        self._layout.setContentsMargins(margin, margin, margin, margin)

    def _build_content(self, value):
        """按预览值类型创建内容控件。

        Args:
            value: 字符串、Text 等区域控件或其他 QWidget。

        Returns:
            已配置完成的预览内容控件。

        Raises:
            TypeError: 预览值既不是字符串也不是控件。
        """
        if isinstance(value, str):
            box = QWidget(self)
            box_layout = QVBoxLayout(box)
            box_layout.setContentsMargins(
                PREVIEW_PADDING, PREVIEW_PADDING, PREVIEW_PADDING, PREVIEW_PADDING
            )
            label = Text(value, selectable=False, theme=self._theme, parent=box)
            label.setWordWrap(True)
            box_layout.addWidget(label)
            return box
        if isinstance(value, QWidget):
            value.setParent(self)
            value.setContentsMargins(
                PREVIEW_PADDING, PREVIEW_PADDING, PREVIEW_PADDING, PREVIEW_PADDING
            )
            return value
        raise TypeError("preview must be a string or a QWidget")

    def _content_size(self):
        """计算预览主体的建议尺寸，宽度受默认上限约束。

        Returns:
            不含阴影留白的主体尺寸。
        """
        hint = self._content.sizeHint()
        width = min(hint.width(), PREVIEW_MAX_WIDTH)
        height = hint.height()
        return width, height

    def place(self, rect):
        """按主体矩形同步内容与窗口几何。

        Args:
            rect: 预览主体的全局矩形，不含阴影留白。
        """
        inner = rect.adjusted(-self._margin, -self._margin, self._margin, self._margin)
        self._content.setFixedSize(rect.width(), rect.height())
        self.setGeometry(inner)

    def current_corner_radius(self):
        """读取预览外框的圆角半径。

        Returns:
            以像素计的圆角半径。
        """
        return float(RADIUS[self._radius].removesuffix("px"))

    def _body_global(self):
        """读取预览主体的全局矩形（HitThroughMixin 合同）。

        Returns:
            不含外框阴影留白的主体矩形。留白区必须排除在主体外才能
            返回 HTTRANSPARENT 让点击穿透到下层窗口；缺实现或把整窗
            当主体都会让留白抢走下层窗口的鼠标事件。
        """
        inner = self.rect().adjusted(self._margin, self._margin, -self._margin, -self._margin)
        return QRect(self.mapToGlobal(inner.topLeft()), inner.size())

    def showEvent(self, event):
        """在 Qt 原生样式处理后保留自绘外观。

        Args:
            event: Qt 显示事件。
        """
        suppress_native_frame(self)
        super().showEvent(event)

    def paintEvent(self, event):
        """绘制预览主体、阴影与内描边。

        Args:
            event: Qt 绘制事件。
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(
            self._margin,
            self._margin,
            self.width() - 2 * self._margin,
            self.height() - 2 * self._margin,
        )
        radius = self.current_corner_radius()
        layers = layers_for(self._shadow, self._theme)
        paint_shadow(painter, rect, radius, layers)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(get_popup_background(self._theme)))
        painter.drawRoundedRect(rect, radius, radius)
        paint_inset(painter, rect, radius, layers)
