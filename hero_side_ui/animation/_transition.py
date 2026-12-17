"""通过共享时钟推进原生 Qt 单次过渡句柄。"""

from time import perf_counter

from PySide6.QtCore import QAbstractAnimation, QPropertyAnimation, QVariantAnimation
from shiboken6 import isValid

from ._clock import AnimationClock


class _SharedTransition:
    """保留 Qt 状态、插值与动画组，并校准独立过渡的单调时间。"""

    def _setup_clock(self):
        """登记原生状态变化，仅运行中的独立单次过渡订阅时钟。"""
        self._clock = None
        self._seeking = False
        self._correcting = False
        self._started_at = perf_counter()
        self._started_time = 0
        self._frame_time = 0
        self.stateChanged.connect(self._sync_clock)

    def _sync_clock(self, state, previous):
        """在启动、暂停、恢复或停止时同步共享调度。

        Args:
            state: 当前原生动画状态。
            previous: 变化前的原生动画状态。
        """
        if self._clock is not None:
            self._clock.discard(self)
        if state == self.State.Running and self.group() is None and self.loopCount() == 1:
            self._started_at = perf_counter()
            self._started_time = self.currentTime()
            self._frame_time = self._started_time
            self._clock = AnimationClock.instance()
            self._clock.add(self)

    def is_running(self):
        """返回是否仍由共享时钟推进。

        Returns:
            独立单次过渡处于运行状态时为 True。
        """
        return self.state() == self.State.Running and self.group() is None and self.loopCount() == 1

    def _time_at(self, now):
        """按原生方向返回当前单调时间对应的播放位置。

        Args:
            now: 本轮单调时间，单位为秒。

        Returns:
            限制在过渡时长内的毫秒位置。
        """
        elapsed = round((now - self._started_at) * 1000)
        direction = 1 if self.direction() == self.Direction.Forward else -1
        return max(0, min(self.duration(), self._started_time + direction * elapsed))

    def _advance(self, now):
        """推进原生句柄，Qt 属性及 valueChanged 负责提交变化。

        Args:
            now: 本轮共享的单调时间。

        Returns:
            None，重绘范围由各组件的属性 setter 决定。
        """
        self._seeking = True
        try:
            self._frame_time = self._time_at(now)
            super().setCurrentTime(self._frame_time)
        finally:
            self._seeking = False
        return None

    def setCurrentTime(self, msecs):
        """保留手动定位语义，并从新位置继续播放。

        Args:
            msecs: Qt 原生播放位置，单位为毫秒。
        """
        self._seeking = True
        try:
            super().setCurrentTime(msecs)
        finally:
            self._seeking = False
        if isValid(self) and self.is_running():
            self._started_at = perf_counter()
            self._started_time = self.currentTime()
            self._frame_time = self._started_time

    def setDirection(self, direction):
        """从当前进度切换原生播放方向。

        Args:
            direction: Qt 动画方向。
        """
        self._seeking = True
        try:
            super().setDirection(direction)
        finally:
            self._seeking = False
        if isValid(self):
            self._started_at = perf_counter()
            self._started_time = self.currentTime()
            self._frame_time = self._started_time

    def updateCurrentTime(self, current_time):
        """把原生定时推进校准到同一时间源，避免两套时间累加。

        Args:
            current_time: Qt 请求的当前循环位置。
        """
        if not self._seeking and not self._correcting and self.is_running():
            actual = self._frame_time
            if actual != current_time:
                self._correcting = True
                try:
                    QAbstractAnimation.setCurrentTime(self, actual)
                finally:
                    self._correcting = False
                return
        super().updateCurrentTime(current_time)


class SharedVariantAnimation(_SharedTransition, QVariantAnimation):
    """共享单调时间驱动的 QVariantAnimation。"""

    def __init__(self, parent=None):
        """创建原生数值动画。

        Args:
            parent: Qt 父对象。
        """
        super().__init__(parent)
        self._setup_clock()


class SharedPropertyAnimation(_SharedTransition, QPropertyAnimation):
    """共享单调时间驱动的 QPropertyAnimation。"""

    def __init__(self, target, property_name, parent=None):
        """创建原生属性动画。

        Args:
            target: Qt 属性所属对象。
            property_name: 属性名的字节串。
            parent: Qt 父对象。
        """
        super().__init__(target, property_name, parent)
        self._setup_clock()
