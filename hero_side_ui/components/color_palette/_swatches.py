"""色板色块与横向滚动视口。"""

from __future__ import annotations

from PySide6.QtCore import QLineF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QGridLayout, QSizePolicy, QWidget

from ..._shared.color_paint import paint_swatch
from ...core import SmoothScroll
from ...themes.theme_values import get_foreground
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


class _SwatchGrid(ScrollShadow):
    """单个色组的视口，可用普通滚轮横向浏览。"""

    def __init__(
        self,
        columns: int,
        rows: int,
        side: int,
        theme: str,
        *,
        scroll_columns: int,
        disable_animation: bool,
    ):
        super().__init__(
            orientation="horizontal", hide_scrollbar=True, is_enabled=False, theme=theme
        )
        cell = side + _GAP
        height = rows * cell - _GAP
        width = min(columns, _MAX_VISIBLE_COLUMNS) * cell - _GAP
        self._preferred_size = QSize(width, height)
        self.setMaximumWidth(width)
        self.setFixedHeight(height)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setWidgetResizable(False)

        content = QWidget()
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
        super().__init__()
        self.color = color
        self.column = column
        self.theme = "light"
        self.selected = False
        self._scroll = scroll
        self._keyboard_focus = False
        if scroll.wheel_filter is not None:
            self.installEventFilter(scroll.wheel_filter)
        self.setAccessibleName(label)
        self.setToolTip(label)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFixedSize(side, side)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            inset = _SWATCH_INSET
            rect = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
            paint_swatch(painter, rect, self.color, self.theme)
            marker = QColor(get_foreground(self.theme))
            if self.selected:
                painter.setPen(QPen(marker, 1.5))
                painter.drawRoundedRect(rect.adjusted(-2, -2, 2, 2), 6, 6)
            elif self.hasFocus() and self._keyboard_focus:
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
