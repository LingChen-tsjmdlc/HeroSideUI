"""用逐位滚动显示轮播页码。"""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPaintEvent
from PySide6.QtWidgets import QWidget

from ...animation import stop_tween, tween_value
from ..text import Text

_ROLL_MS = 155
_CARRY_MS = 18
_SEPARATOR = " / "


class _PageCounter(Text):
    """固定各位数字和分隔符的位置，只滚动发生变化的字形。"""

    extent_changed = Signal()

    def __init__(self, *, theme: str, parent: QWidget) -> None:
        """创建沿用库内主题字体的页码。

        Args:
            theme: 跟随轮播的亮色、暗色或自动主题。
            parent: 承载数字的指示器。
        """
        super().__init__(size="sm", selectable=False, theme=theme, parent=parent)
        self.setContentsMargins(11, 1, 11, 1)
        self.setAccessibleName("轮播页码")
        self._roll = None
        self._start = self._target = (0, 0)
        self._queued = None
        self._columns: list[tuple[str, str, int, int]] = []
        self._elapsed = 0.0
        self._slots = 1

    def _apply_font(self) -> None:
        """沿用 Text 的字体注册，字形宽度变化时重新定位指示器。"""
        previous = self.font()
        super()._apply_font()
        if self.font() != previous:
            self.extent_changed.emit()

    def set_pages(self, page: int, total: int, *, animate: bool, direction: int = 0) -> None:
        """更新页码，快速切页时只保留最新目标。

        Args:
            page: 从一开始的页码。
            total: 当前总页数。
            animate: 是否滚动数字。
            direction: 当前页的逻辑导航方向。总页数始终按数值大小滚动。
        """
        value = (page, total)
        label = f"{page}{_SEPARATOR}{total}"
        self.setText(label)
        self.setAccessibleDescription(label)
        if not animate:
            stop_tween(self, "_roll")
            self._queued = None
            self._start = self._target = value
            self._configure(0)
            self.update()
        elif self._roll is not None:
            self._queued = (value, direction) if value != self._target else None
        elif value != self._target:
            self._roll_to(value, direction)

    def _roll_to(self, value: tuple[int, int], direction: int) -> None:
        """从上一次已落定的数字开始逐位换字。

        Args:
            value: 当前页码与总页数。
            direction: 当前页的逻辑切换方向。
        """
        self._start, self._target = self._target, value
        self._configure(direction)
        duration = _ROLL_MS + max(column[3] for column in self._columns)
        self._set_elapsed(0)
        tween_value(
            self,
            "_roll",
            0.0,
            float(duration),
            self._set_elapsed,
            duration=duration,
            easing=QEasingCurve.Type.Linear,
            on_finished=self._complete,
        )

    def _configure(self, direction: int) -> None:
        """对齐位数，按个位到高位依次安排进位延迟。

        Args:
            direction: 当前页的滚动方向，传 0 时根据数字变化决定。
        """
        slots = len(str(max(*self._start, *self._target)))
        columns = []
        for field, (old, new) in enumerate(zip(self._start, self._target, strict=True)):
            step = (direction if field == 0 else 0) or (1 if new >= old else -1)
            digits = []
            delay = 0
            for previous, incoming in zip(
                f"{old:>{slots}}"[::-1], f"{new:>{slots}}"[::-1], strict=True
            ):
                digits.append((previous, incoming, step, delay if previous != incoming else 0))
                if (
                    previous.isdigit()
                    and incoming.isdigit()
                    and (int(previous) - int(incoming)) * step > 0
                ):
                    delay += _CARRY_MS
                else:
                    delay = 0
            columns.extend(reversed(digits))
        self._columns = columns
        if slots != self._slots:
            self._slots = slots
            self.extent_changed.emit()

    def _set_elapsed(self, elapsed: float) -> None:
        """刷新指定时间对应的所有数字列。

        Args:
            elapsed: 动画已播放的毫秒数。
        """
        self._elapsed = elapsed
        self.update()

    def _complete(self) -> None:
        """落定当前目标，随后处理尚未展示的最新页码。"""
        self._start = self._target
        pending, self._queued = self._queued, None
        if pending is not None:
            self._roll_to(*pending)
        else:
            self._configure(0)
            self.update()

    def _widths(self) -> tuple[int, int]:
        """返回固定数字宽度和分隔符宽度。

        Returns:
            最宽数字和分隔符的显示宽度，单位为逻辑像素。
        """
        font_key = self.font().key()
        if font_key != getattr(self, "_width_font_key", None):
            metrics = self.fontMetrics()
            self._width_cache = (
                max(metrics.horizontalAdvance(digit) for digit in "0123456789"),
                metrics.horizontalAdvance(_SEPARATOR),
            )
            self._width_font_key = font_key
        return self._width_cache

    def sizeHint(self) -> QSize:
        """给当前页和总页数分别保留对齐好的字符列。

        Returns:
            容纳页码、分隔符和内边距的建议尺寸。
        """
        digit, separator = self._widths()
        margins = self.contentsMargins()
        return QSize(
            2 * getattr(self, "_slots", 1) * digit + separator + margins.left() + margins.right(),
            self.fontMetrics().height() + margins.top() + margins.bottom(),
        )

    def paintEvent(self, event: QPaintEvent) -> None:
        """只对移动中的数字应用渐隐遮罩。

        Args:
            event: 提供待重绘区域的 Qt 绘制事件。
        """
        with QPainter(self) as painter:
            painter.setClipRect(event.rect())
            if self._roll is None:
                self._paint_columns(painter)
                return
            dpr = self.devicePixelRatioF()
            layer = QImage(self.size() * dpr, QImage.Format.Format_ARGB32_Premultiplied)
            layer.setDevicePixelRatio(dpr)
            layer.fill(Qt.GlobalColor.transparent)
            with QPainter(layer) as reel:
                self._paint_columns(reel)
            painter.drawImage(0, 0, layer)

    def _paint_columns(self, painter: QPainter) -> None:
        """沿列绘制固定字符与垂直交接的数字。

        Args:
            painter: 用于绘制数字和渐隐遮罩的画笔。
        """
        digit, separator = self._widths()
        area = QRectF(self.contentsRect())
        painter.setClipRect(area, Qt.ClipOperation.IntersectClip)
        painter.setFont(self.font())
        painter.setPen(self.text_color)
        left = area.center().x() - (2 * self._slots * digit + separator) / 2
        align = Qt.AlignmentFlag.AlignCenter
        travel = area.height() * 0.36
        moving = []
        for index, (old, new, direction, delay) in enumerate(self._columns):
            if index == self._slots:
                painter.setOpacity(1)
                painter.drawText(
                    QRectF(left, area.top(), separator, area.height()), align, _SEPARATOR
                )
                left += separator
            box = QRectF(left, area.top(), digit, area.height())
            fraction = min(1.0, max(0.0, (self._elapsed - delay) / _ROLL_MS))
            if old == new or fraction in (0.0, 1.0):
                painter.setOpacity(1)
                painter.drawText(box, align, old if fraction == 0 else new)
            else:
                fraction = fraction**3 * (10 + fraction * (6 * fraction - 15))
                painter.setOpacity(1 - fraction)
                painter.drawText(box.translated(0, -travel * direction * fraction), align, old)
                painter.setOpacity(fraction)
                painter.drawText(box.translated(0, travel * direction * (1 - fraction)), align, new)
                moving.append(box)
            left += digit
        if moving:
            mask = QLinearGradient(0, area.top(), 0, area.bottom())
            for position, opacity in ((0, 0), (0.23, 255), (0.77, 255), (1, 0)):
                mask.setColorAt(position, QColor(0, 0, 0, opacity))
            painter.setOpacity(1)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
            for box in moving:
                painter.fillRect(box, mask)
