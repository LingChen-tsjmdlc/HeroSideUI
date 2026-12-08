"""在音频时间标签中逐位滚动变化的数字。"""

from dataclasses import dataclass

from PySide6.QtCore import QEasingCurve, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPaintEvent

from ...animation import stop_tween, tween_value
from ..text import Text

_ROLL_MS = 155
_CARRY_MS = 18
_TRAVEL_RATIO = 0.36
_FADE_EDGE_RATIO = 0.23
_MINUS = "−"


def format_time(milliseconds: int, *, pad_minutes: bool = False, hours_width: int = 0) -> str:
    """将媒体时间格式化为分秒或时分秒。

    Args:
        milliseconds: 媒体时间，单位为毫秒。
        pad_minutes: 分秒格式的分钟是否至少显示两位。
        hours_width: 小时段的最小位数，正数始终显示小时段。

    Returns:
        播放器使用的时间标签。
    """
    minutes, seconds = divmod(max(0, milliseconds) // 1000, 60)
    hours, minutes = divmod(minutes, 60)
    if hours or hours_width:
        return f"{hours:0{hours_width}d}:{minutes:02}:{seconds:02}"
    return f"{minutes:02}:{seconds:02}" if pad_minutes else f"{minutes}:{seconds:02}"


def _smooth(fraction: float) -> float:
    """用平滑曲线收住数字滚动的起步和末尾。

    Args:
        fraction: 单列的线性动画进度。

    Returns:
        起点和终点速度均为零的插值进度。
    """
    fraction = min(1.0, max(0.0, fraction))
    return fraction**3 * (10 + fraction * (6 * fraction - 15))


@dataclass(frozen=True, slots=True)
class _Glyph:
    """记录一个数字在当前列中的位置和可见程度。"""

    text: str
    offset: float = 0.0
    opacity: float = 1.0


class RollingTimeLabel(Text):
    """保持文字样式，只对变化的数字做短距离滚动。"""

    def __init__(
        self, *, theme: str, disable_animation: bool, total: bool = False, pad_minutes: bool = False
    ):
        """建立已播时间或总时长标签。

        Args:
            theme: 标签使用的主题。
            disable_animation: 是否立即更新数字。
            total: 是否为右对齐的总时长标签。
            pad_minutes: 分秒格式的分钟是否至少显示两位。
        """
        initial = "—" if total else format_time(0, pad_minutes=pad_minutes)
        super().__init__(initial, size="sm", selectable=False, theme=theme)
        self.setAccessibleName("总时长" if total else "已播放时间")
        self.setAccessibleDescription(initial)
        side = Qt.AlignmentFlag.AlignRight if total else Qt.AlignmentFlag.AlignLeft
        self.setAlignment(side | Qt.AlignmentFlag.AlignVCenter)
        self._animate = not disable_animation
        self._pad_minutes = pad_minutes
        self._latest: int | None = None if total else 0
        self._target = self._latest
        self._previous_text = self._target_text = initial
        self._roll_tween = None
        self._elapsed = 0.0
        self._roll_end = 0
        self._direction = 1
        self._delays: tuple[int, ...] = ()
        self._remaining = False
        self._hours_width = 0

    def set_time(
        self,
        milliseconds: int | None,
        *,
        animated: bool = True,
        scrubbing: bool = False,
        remaining: bool = False,
        hours_width: int = 0,
    ):
        """显示当前时间，快速更新时只保留最新待显示值。

        Args:
            milliseconds: 媒体时间。None 表示时长未知。
            animated: 是否滚动到新读数。
            scrubbing: 是否在当前滚动中直接替换目标时间。
            remaining: 是否显示倒数前缀并将不足一秒的时间向上取整。
            hours_width: 小时段的最小位数，正数始终显示小时段。
        """
        seconds = None
        if milliseconds is not None:
            seconds = (max(0, milliseconds) + (999 if remaining else 0)) // 1000
        mode_changed = remaining != self._remaining or hours_width != self._hours_width
        animate = (
            animated
            and self._animate
            and self.isVisible()
            and seconds is not None
            and self._target is not None
            and not mode_changed
        )
        if seconds == self._latest and not mode_changed:
            if animate and (not scrubbing or seconds == self._target):
                return
            if not animate and self._roll_tween is None:
                return

        if remaining != self._remaining:
            self._remaining = remaining
            self.setAccessibleName("剩余时间" if remaining else "总时长")
        self._hours_width = hours_width
        self._latest = seconds
        label = (
            "—"
            if seconds is None
            else format_time(seconds * 1000, pad_minutes=self._pad_minutes, hours_width=hours_width)
        )
        if remaining and seconds is not None:
            label = _MINUS + label
        self.setText(label)
        self.setAccessibleDescription(label)
        if animate:
            if self._roll_tween is None:
                self._roll_to_latest()
            elif scrubbing:
                self._set_roll_target()
        else:
            self._stop_roll()

    def _settle_latest(self):
        """立即同步到最新时刻并清除旧的字形。"""
        self._target = self._latest
        self._previous_text = self._target_text = self.text()
        self._delays = ()
        self.updateGeometry()
        self.update()

    def _roll_to_latest(self):
        """从已显示的时间开始一轮数字滚动。"""
        if self._latest is None or self._target is None or not self.isVisible():
            self._settle_latest()
            return
        if self._target == self._latest:
            return
        self._direction = 1 if self._latest > self._target else -1
        self._previous_text = self._target_text
        self._elapsed = 0.0
        self._set_roll_target()

    def _set_roll_target(self):
        """替换当前滚动的终点，延用已经过的动画时间。"""
        self._target = self._latest
        self._target_text = self.text()
        if self._previous_text == self._target_text:
            self._stop_roll()
            return
        self._delays = self._carry_delays()
        end_time = _ROLL_MS + max(self._delays, default=0)
        self.updateGeometry()
        self.update()
        # 只有进位延迟改变总时长时才续接动画，避免密集输入反复重启动画时钟。
        if self._roll_tween is not None and end_time == self._roll_end:
            return
        self._roll_end = end_time
        tween_value(
            self,
            "_roll_tween",
            self._elapsed,
            float(end_time),
            self._set_elapsed,
            duration=round(end_time - self._elapsed),
            easing=QEasingCurve.Type.Linear,
            on_finished=self._finish_roll,
        )

    def _stop_roll(self):
        """取消正在滚动的字形并显示当前读数。"""
        stop_tween(self, "_roll_tween")
        self._settle_latest()

    def _set_elapsed(self, elapsed: float):
        """保存动画帧的毫秒数。

        Args:
            elapsed: 本轮滚动已经经过的毫秒数。
        """
        self._elapsed = elapsed
        self.update()

    def _finish_roll(self):
        """完成当前滚动，接着处理可能已到达的新时刻。"""
        if self._target == self._latest:
            self._settle_latest()
        else:
            self._roll_to_latest()

    def _columns(self) -> tuple[tuple[str, str], ...]:
        """对齐旧读数和目标读数的各个字形列。

        Returns:
            从左到右的旧、新字符对。
        """
        previous, target = self._previous_text, self._target_text
        sign = ()
        if previous.startswith(_MINUS) and target.startswith(_MINUS):
            # 负号单独占一列，分钟或小时位数变化时它仍保持静止。
            sign = ((_MINUS, _MINUS),)
            previous, target = previous[1:], target[1:]
        length = max(len(previous), len(target))
        return sign + tuple(zip(previous.rjust(length), target.rjust(length), strict=True))

    def _carry_delays(self) -> tuple[int, ...]:
        """按进位情况错开各列滚动的起步时刻。

        Returns:
            从左到右的列延迟，单位为毫秒。
        """
        delays = []
        delay = 0
        for previous, incoming in reversed(self._columns()):
            if ":" in (previous, incoming):
                delays.append(0)
                continue
            delays.append(delay if previous != incoming else 0)
            wrapped = (
                previous.isdigit()
                and incoming.isdigit()
                and (int(previous) - int(incoming)) * self._direction > 0
            )
            delay = delay + _CARRY_MS if wrapped else 0
        return tuple(reversed(delays))

    def _glyphs(self, index: int, previous: str, incoming: str) -> tuple[_Glyph, ...]:
        """读取指定列在当前动画帧中的字形。

        Args:
            index: 从左起的列编号。
            previous: 上一读数的字符。
            incoming: 新读数的字符。

        Returns:
            当前帧需要绘制的字形及其姿态。
        """
        delay = self._delays[index] if self._delays else 0
        progress = _smooth((self._elapsed - delay) / _ROLL_MS)
        if previous == incoming or ":" in (previous, incoming) or progress in (0.0, 1.0):
            return (_Glyph(previous if progress == 0 else incoming),)
        return (
            _Glyph(previous, -self._direction * progress, 1 - progress),
            _Glyph(incoming, self._direction * (1 - progress), progress),
        )

    def _text_width(self, text: str) -> int:
        """计算数字等宽、标点保持本身宽度时的总像素数。

        Args:
            text: 已格式化的时间字符串。

        Returns:
            文本的逻辑像素宽度。
        """
        metrics = self.fontMetrics()
        digit = max(metrics.horizontalAdvance(value) for value in "0123456789")
        return sum(digit if char.isdigit() else metrics.horizontalAdvance(char) for char in text)

    def sizeHint(self) -> QSize:
        """为当前显示和过渡中的时间预留宽度。

        Returns:
            与文字组件等高且足以显示时间的尺寸。
        """
        texts = (self.text(), self._previous_text, self._target_text)
        return QSize(max(map(self._text_width, texts)), super().sizeHint().height())

    def minimumSizeHint(self) -> QSize:
        """避免布局把时间挤到无法完整显示。

        Returns:
            时间标签的最小尺寸。
        """
        return self.sizeHint()

    def paintEvent(self, event: QPaintEvent):
        """在透明绘制层中给滚动列叠加上下渐隐。

        Args:
            event: 当前绘制事件。
        """
        with QPainter(self) as painter:
            painter.setClipRect(event.rect())
            if self._previous_text == self._target_text:
                self._paint_columns(painter)
            else:
                ratio = self.devicePixelRatioF()
                layer = QImage(self.size() * ratio, QImage.Format.Format_ARGB32_Premultiplied)
                layer.setDevicePixelRatio(ratio)
                layer.fill(Qt.GlobalColor.transparent)
                with QPainter(layer) as reels:
                    self._paint_columns(reels)
                painter.drawImage(0, 0, layer)

    def _paint_columns(self, painter: QPainter):
        """绘制保持静止的字符以及上下交替进入的数字。

        Args:
            painter: 当前绘图上下文。
        """
        height = self.height()
        travel = height * _TRAVEL_RATIO
        columns = self._columns()
        metrics = self.fontMetrics()
        digit_width = max(metrics.horizontalAdvance(value) for value in "0123456789")
        chars = (previous if incoming == " " else incoming for previous, incoming in columns)
        widths = [
            digit_width if char.isdigit() else metrics.horizontalAdvance(char) for char in chars
        ]
        left = self.width() - sum(widths) if self.alignment() & Qt.AlignmentFlag.AlignRight else 0
        center = Qt.AlignmentFlag.AlignCenter
        painter.setFont(self.font())
        painter.setPen(self.text_color)
        moving = []
        for index, ((previous, incoming), width) in enumerate(zip(columns, widths, strict=True)):
            column = QRectF(left, 0, width, height)
            left += width
            glyphs = self._glyphs(index, previous, incoming)
            for glyph in glyphs:
                painter.setOpacity(glyph.opacity)
                painter.drawText(column.translated(0, travel * glyph.offset), center, glyph.text)
            if any(glyph.offset or glyph.opacity < 1 for glyph in glyphs):
                moving.append(column)

        if moving:
            mask = QLinearGradient(0, 0, 0, height)
            translucent = QColor(0, 0, 0, 128)
            mask.setColorAt(0, Qt.GlobalColor.transparent)
            mask.setColorAt(_FADE_EDGE_RATIO / 2, translucent)
            mask.setColorAt(_FADE_EDGE_RATIO, Qt.GlobalColor.black)
            mask.setColorAt(1 - _FADE_EDGE_RATIO, Qt.GlobalColor.black)
            mask.setColorAt(1 - _FADE_EDGE_RATIO / 2, translucent)
            mask.setColorAt(1, Qt.GlobalColor.transparent)
            painter.setOpacity(1.0)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
            for column in moving:
                painter.fillRect(column, mask)
