"""为可见循环效果提供共享时间源和合并重绘。"""

from __future__ import annotations

import weakref
from time import perf_counter

from PySide6.QtCore import QCoreApplication, QObject, Qt, QTimer
from shiboken6 import isValid

from .paint_cache import StaticPaintCache


class AnimationClock(QObject):
    """每个应用共享一个精确定时器，空闲时立即停止。"""

    def __init__(self, app):
        """创建循环时间源。

        Args:
            app: 所属 Qt 应用。
        """
        super().__init__(app)
        self._active = weakref.WeakValueDictionary()
        self.updating = False
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(8)
        self._timer.timeout.connect(self._advance)

    @classmethod
    def instance(cls):
        """获取当前应用的循环时间源。

        Returns:
            归当前应用所有的时间源。
        """
        app = QCoreApplication.instance()
        clock = getattr(app, "_hs_animation_clock", None)
        if clock is None or not isValid(clock):
            clock = cls(app)
            app._hs_animation_clock = clock
        return clock

    def add(self, driver):
        """登记循环，首个订阅启动定时器。

        Args:
            driver: 可按单调时间推进的循环驱动。
        """
        self._active[id(driver)] = driver
        StaticPaintCache.animation_started(driver)
        if not self._timer.isActive():
            self._timer.start()

    def discard(self, driver):
        """移除循环，最后一个订阅离开时停止定时器。

        Args:
            driver: 要移除的循环驱动。
        """
        self._active.pop(id(driver), None)
        StaticPaintCache.animation_stopped(driver)
        if not self._active:
            self._timer.stop()

    def _advance(self):
        """同一波循环共用时间，每个宿主只提交一次重绘。"""
        now = perf_counter()
        owners = {}
        self.updating = True
        try:
            for driver in list(self._active.values()):
                if isValid(driver) and driver.is_running():
                    owner = driver._advance(now)
                    if owner is not None:
                        owners[id(owner)] = owner
                else:
                    self.discard(driver)
        finally:
            self.updating = False
        for owner in owners.values():
            if isValid(owner):
                owner.update()
        if not self._active:
            self._timer.stop()
