"""色板色块与横向滚动视口。"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QLineF, QPoint, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QPixmapCache
from PySide6.QtWidgets import QAbstractButton, QApplication, QGridLayout, QSizePolicy, QWidget
from shiboken6 import getCppPointer

from ..._shared.color_paint import paint_swatch
from ...core import SmoothScroll
from ...core.scroll_style import _without_scrollbar_stylesheet
from ...themes.theme_values import get_foreground
from ..popover import Popover
from ..scroll_shadow import ScrollShadow

_MAX_VISIBLE_COLUMNS = 10
_GAP = 3
_SWATCH_INSET = 3
_DIRECTIONS = {
    Qt.Key.Key_Left: (0, -1),
    Qt.Key.Key_Right: (0, 1),
    Qt.Key.Key_Up: (-1, 0),
    Qt.Key.Key_Down: (1, 0),
}


_SWATCH_LAYOUT_EVENTS = frozenset(
    (
        QEvent.Type.Move,
        QEvent.Type.Resize,
        QEvent.Type.StyleChange,
        QEvent.Type.ParentChange,
        QEvent.Type.Show,
        QEvent.Type.Hide,
    )
)


class _SwatchContent(QWidget):
    """每次内容绘制时解析一次色板背景，供色块共享。"""

    def __init__(self):
        """创建共享色块快照的内容宿主。"""
        super().__init__()
        self.swatches = []
        self.pixmap = None
        self.swatch_keys = {}
        self.swatch_geometries = {}
        self.paint_epoch = 0
        self.paint_device = None
        self.paint_transform = None
        self.revision = 0

    def paintEvent(self, event):
        """核对当前祖先样式、动画边距和均匀底色。

        Args:
            event: Qt 内容绘制事件。
        """
        self.pixmap = None
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        if _without_scrollbar_stylesheet(QApplication.instance().styleSheet()).strip():
            return
        ancestor = self
        while ancestor is not None:
            if ancestor.styleSheet() or ancestor.autoFillBackground():
                return
            if isinstance(ancestor, Popover):
                background = ancestor.current_bg_color()
                if background.alpha() != 255:
                    return
                margins = ancestor._effective_frame_margins()
                inner = QRectF(ancestor.rect()).adjusted(
                    margins[0], margins[1], -margins[2], -margins[3]
                )
                radius = ancestor.current_corner_radius() + 2
                inner.adjust(radius, radius, -radius, -radius)
                with QPainter(self) as painter:
                    transform = painter.deviceTransform()
                    scale = transform.m11()
                    if (
                        scale not in (1.0, 2.0, 3.0)
                        or transform.m22() != scale
                        or transform.m12() != 0
                        or transform.m21() != 0
                        or not transform.isAffine()
                        or not transform.dx().is_integer()
                        or not transform.dy().is_integer()
                        or not inner.contains(
                            QRectF(
                                self.parentWidget().mapTo(ancestor, QPoint()),
                                self.parentWidget().size(),
                            )
                        )
                        or self._custom_swatch_styles()
                    ):
                        return
                    key = (
                        self.size(),
                        background.rgba(),
                        scale,
                        self.revision,
                        tuple(
                            (swatch.color.rgba(), swatch.theme, swatch.isHidden())
                            for swatch in self.swatches
                        ),
                    )
                    pixmap_key = getattr(self, "_pixmap_key", None)
                    pixmap = None
                    if pixmap_key is not None and self._paint_key == key:
                        pixmap = QPixmapCache.find(pixmap_key)
                    if pixmap is None:
                        self.swatch_geometries = {
                            swatch: swatch.geometry() for swatch in self.swatches
                        }
                        pixmap = QPixmap(round(self.width() * scale), round(self.height() * scale))
                        pixmap.setDevicePixelRatio(scale)
                        pixmap.fill(background)
                        with QPainter(pixmap) as cached:
                            cached.setRenderHint(QPainter.RenderHint.Antialiasing)
                            for swatch in self.swatches:
                                if swatch.isHidden():
                                    continue
                                rect = QRectF(self.swatch_geometries[swatch]).adjusted(
                                    _SWATCH_INSET, _SWATCH_INSET, -_SWATCH_INSET, -_SWATCH_INSET
                                )
                                paint_swatch(cached, rect, swatch.color, swatch.theme)
                        self._paint_key = key
                        self._pixmap_key = QPixmapCache.insert(pixmap)
                    self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
                    painter.drawPixmap(0, 0, pixmap)
                    self.pixmap = pixmap
                    self.paint_device = getCppPointer(painter.paintEngine().paintDevice())[0]
                    self.paint_transform = transform
                    self.paint_epoch += 1
                    if getattr(self, "_swatch_state_key", None) != key[-1]:
                        self._swatch_state_key = key[-1]
                        self.swatch_keys = {
                            swatch: state[:2]
                            for swatch, state in zip(self.swatches, key[-1], strict=True)
                        }
                return
            ancestor = ancestor.parentWidget()

    def _custom_swatch_styles(self):
        """色块样式变化后重新核对自定义背景。

        Returns:
            是否存在覆盖原生色板背景的样式。
        """
        if getattr(self, "_style_revision", None) != self.revision:
            self._style_revision = self.revision
            self._custom_styles = any(swatch.styleSheet() for swatch in self.swatches)
        return self._custom_styles


class _SwatchGrid(ScrollShadow):
    """单个色组的视口，可用普通滚轮横向浏览。

    Args:
        columns: 颜色列数。
        rows: 颜色行数。
        side: 色块边长。
        theme: 当前主题。
        scroll_columns: 一次滚轮移动的列数。
        disable_animation: 是否即时滚动。
        parent: 最终内容宿主。
    """

    def __init__(
        self,
        columns: int,
        rows: int,
        side: int,
        theme: str,
        *,
        scroll_columns: int,
        disable_animation: bool,
        parent: QWidget | None = None,
    ):
        """在最终宿主中创建横向色板视口。

        Args:
            columns: 颜色列数。
            rows: 颜色行数。
            side: 色块边长。
            theme: 当前主题。
            scroll_columns: 一次滚轮移动的列数。
            disable_animation: 是否即时滚动。
            parent: 最终内容宿主。
        """
        super().__init__(
            orientation="horizontal",
            hide_scrollbar=True,
            is_enabled=False,
            theme=theme,
            parent=parent,
        )
        cell = side + _GAP
        height = rows * cell - _GAP
        width = min(columns, _MAX_VISIBLE_COLUMNS) * cell - _GAP
        self._preferred_size = QSize(width, height)
        self.setMaximumWidth(width)
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setWidgetResizable(False)

        content = _SwatchContent()
        self.grid = QGridLayout(content)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(_GAP)
        content.setFixedSize(columns * cell - _GAP, height)
        self.setWidget(content)
        content.setAutoFillBackground(False)
        self.horizontalScrollBar().setSingleStep(cell)
        self.wheel_filter = SmoothScroll.attach(
            self,
            lines_per_step=scroll_columns,
            duration=0 if disable_animation else None,
            wheel_to_horizontal=True,
        )

    def sizeHint(self) -> QSize:
        return self._preferred_size

    def minimumSizeHint(self) -> QSize:
        return QSize(0, self._preferred_size.height())

    def wheelEvent(self, event):
        """把未被水平滚动接收的滚轮事件交给外层。"""
        event.ignore()


class _PaletteSwatch(QAbstractButton):
    """显示颜色与透明底纹，支持方向键浏览。"""

    navigate = Signal(int, int)

    def __init__(self, color: QColor, label: str, side: int, column: int, scroll: _SwatchGrid):
        super().__init__(scroll.widget())
        self._color = color
        self.column = column
        self._theme = "light"
        self.selected = False
        self._scroll = scroll
        scroll.widget().swatches.append(self)
        self._keyboard_focus = False
        if scroll.wheel_filter is not None:
            self.installEventFilter(scroll.wheel_filter)
        self.setAccessibleName(label)
        self.setToolTip(label)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setFixedSize(side, side)

    @property
    def color(self):
        """返回当前色块颜色。"""
        return self._color

    @color.setter
    def color(self, color):
        """颜色改变时使共享底图失效。

        Args:
            color: 新的 QColor。
        """
        self._color = color
        self._scroll.widget().revision += 1

    @property
    def theme(self):
        """返回透明底纹主题。"""
        return self._theme

    @theme.setter
    def theme(self, theme):
        """主题改变时使共享底图失效。

        Args:
            theme: light 或 dark。
        """
        self._theme = theme
        self._scroll.widget().revision += 1

    def event(self, event):
        """尺寸、位置和样式改变时刷新色组底图。

        Args:
            event: 色块的 Qt 事件。

        Returns:
            原生按钮处理结果。
        """
        if event.type() in _SWATCH_LAYOUT_EVENTS and hasattr(self, "_scroll"):
            self._scroll.widget().revision += 1
        return super().event(event)

    def update(self, *args):
        """颜色与标记重绘同时刷新共享色块底图。

        Args:
            *args: Qt 重绘区域参数。
        """
        self._scroll.widget().update()
        super().update(*args)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            content = self._scroll.widget()
            pixmap = content.pixmap
            transform = painter.deviceTransform()
            scale = transform.m11()
            swatch_key = (self.color.rgba(), self.theme)
            area = content.swatch_geometries.get(self)
            shared = content.paint_transform
            shared_base = not (
                pixmap is None
                or area is None
                or not self.isVisible()
                or scale != pixmap.devicePixelRatioF()
                or transform.m22() != scale
                or transform.m12() != 0
                or transform.m21() != 0
                or content.swatch_keys.get(self) != swatch_key
                or getCppPointer(painter.paintEngine().paintDevice())[0] != content.paint_device
                or transform.dx() != shared.dx() + area.x() * scale
                or transform.dy() != shared.dy() + area.y() * scale
                or getattr(self, "_paint_epoch", None) == content.paint_epoch
            )
            self._paint_epoch = content.paint_epoch
            focus_marker = self._keyboard_focus and self.hasFocus()
            if shared_base and not self.selected and not focus_marker:
                return
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            inset = _SWATCH_INSET
            rect = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
            if not shared_base:
                paint_swatch(painter, rect, self.color, self.theme)
            if self.selected:
                marker = QColor(get_foreground(self.theme))
                painter.setPen(QPen(marker, 1.5))
                painter.drawRoundedRect(rect.adjusted(-2, -2, 2, 2), 6, 6)
            elif focus_marker:
                marker = QColor(get_foreground(self.theme))
                pen = QPen(marker, 1.5)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                painter.setPen(pen)
                center = rect.center().x()
                y = self.height() - 1.5
                painter.drawLine(QLineF(center - 3, y, center + 3, y))

    def focusInEvent(self, event):
        """保证方向键切换到视口外的色块时将其滚入视口。"""
        super().focusInEvent(event)
        self._keyboard_focus = event.reason() in (
            Qt.FocusReason.TabFocusReason,
            Qt.FocusReason.BacktabFocusReason,
            Qt.FocusReason.ShortcutFocusReason,
        )
        self.update()
        self._scroll.ensureWidgetVisible(self, 0, 0)

    def focusOutEvent(self, event):
        """离开色块时移除键盘焦点提示。"""
        super().focusOutEvent(event)
        self.update()

    def keyPressEvent(self, event):
        direction = _DIRECTIONS.get(event.key())
        if direction is not None:
            self.navigate.emit(*direction)
            event.accept()
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.click()
            event.accept()
        else:
            super().keyPressEvent(event)
