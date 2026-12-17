"""提供可见性感知的公共循环进度驱动。"""

import weakref
from time import perf_counter

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QEvent,
    QObject,
    QVariantAnimation,
    Slot,
)
from shiboken6 import isValid

from ._clock import AnimationClock


class _LoopVisibility(QObject):
    """每个宿主共用一个循环可见性过滤器。"""

    def __init__(self, owner, drivers):
        """监听宿主显隐变化。

        Args:
            owner: 循环效果所属的宿主。
            drivers: 由宿主持有的循环驱动列表。
        """
        super().__init__(owner)
        self._drivers = drivers
        owner.installEventFilter(self)

    def eventFilter(self, watched, event):
        """把宿主显隐变化同步到全部循环。

        Args:
            watched: 事件接收对象。
            event: Qt 事件。

        Returns:
            False，继续正常 Qt 事件处理。
        """
        if event.type() in (QEvent.Type.Show, QEvent.Type.Hide):
            for driver in list(self._drivers):
                if isValid(driver):
                    driver._sync()
        return False


class LoopDriver(QObject):
    """为自绘效果提供独立的循环进度。

    Note:
        宿主持有 Python 驱动包装器以保留事件过滤器状态；Qt 父对象负责 C++ 所有权。

    Attributes:
        phase: 0 到 1 的当前循环进度。
    """

    def __init__(self, owner, duration=1200, easing=QEasingCurve.Type.Linear, parent=None):
        """初始化循环驱动。

        Args:
            owner: 接收重绘的 QWidget。
            duration: 一个周期的毫秒数。
            easing: 进度缓动曲线。
            parent: Qt 父对象；省略时使用 owner。
        """
        super().__init__(owner if parent is None else parent)
        self._owner_ref = weakref.ref(owner)
        self._phase = 0.0
        self._requested = False
        self._clock = None
        self._running = False
        self._started_at = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(duration)
        self._anim.setEasingCurve(easing)
        self._anim.setLoopCount(-1)
        self._anim.valueChanged.connect(self._set_phase)

        drivers = getattr(owner, "_hs_loop_drivers", None)
        if drivers is None:
            drivers = []
            owner._hs_loop_drivers = drivers
            owner._hs_loop_visibility = _LoopVisibility(owner, drivers)
        drivers.append(self)

        def release_wrapper():
            if self in drivers:
                drivers.remove(self)

        self.destroyed.connect(release_wrapper)
        owner.destroyed.connect(self.stop)

    def _get_phase(self):
        """返回当前循环进度。"""
        return self._phase

    def _set_phase(self, value):
        """设置循环进度并请求宿主重绘。"""
        self._phase = float(value)
        if self._clock is not None and self._clock.updating:
            return
        owner = self._owner_ref()
        if owner is not None and isValid(owner):
            owner.update()

    phase = Property(float, _get_phase, _set_phase)

    def value(self):
        """返回当前循环进度。"""
        return self._phase

    def set_duration(self, ms):
        """调整周期；正在运行时从周期起点重启。

        Args:
            ms: 新的周期毫秒数。
        """
        running = self.is_running()
        self._stop_clock()
        self._anim.setDuration(ms)
        if running:
            self._sync()

    def start(self):
        """请求运行；宿主显示后实际启动。"""
        self._requested = True
        self._sync()

    @Slot()
    def stop(self):
        """停止循环并取消运行请求，保留当前进度。"""
        self._requested = False
        self._stop_clock()

    def is_running(self):
        """返回当前是否正在推进进度。"""
        return self._running

    def _stop_clock(self):
        """停止共享调度并保留当前循环进度。"""
        self._running = False
        if self._clock is not None and isValid(self._clock):
            self._clock.discard(self)

    def _advance(self, now):
        """按实际经过时间推进循环，返回需要重绘的宿主。

        Args:
            now: 本轮共享的单调时间。

        Returns:
            有效宿主，宿主销毁时返回 None。
        """
        owner = self._owner_ref()
        if owner is None or not isValid(owner):
            self._stop_clock()
            return None
        self._anim.setCurrentTime(max(0, round((now - self._started_at) * 1000)))
        return owner

    def _sync(self):
        """按请求与宿主可见性启动或停止循环。"""
        owner = self._owner_ref()
        if self._requested and owner is not None and isValid(owner) and owner.isVisible():
            if self._anim.duration() == 0:
                self._set_phase(1.0)
                self._stop_clock()
                return
            if not self.is_running():
                self._set_phase(0.0)
                self._anim.setCurrentTime(0)
                self._started_at = perf_counter()
                self._running = True
                self._clock = AnimationClock.instance()
                self._clock.add(self)
        else:
            self._stop_clock()
