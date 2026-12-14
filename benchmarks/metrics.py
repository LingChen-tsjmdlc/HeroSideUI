"""基准测量原语：计时、统计、宿主、绘制与滚动采样。

放在独立模块里，便于 :mod:`run` 与 :mod:`advanced` 共用同一套口径，
也避免两个入口对 Qt 平台环境的初始化互相依赖。
"""

from __future__ import annotations

import ctypes
import math
import statistics
import sys
from ctypes import wintypes
from time import perf_counter

from PySide6.QtCore import (
    QAbstractAnimation,
    QCoreApplication,
    QEvent,
    QEventLoop,
    QObject,
    Qt,
    QTimer,
)
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QApplication,
    QVBoxLayout,
    QWidget,
)


class PaintWaveMeter(QObject):
    """记录顶层窗口的 Qt backing store 更新请求时间。"""

    def __init__(self, windows: list[QWidget]):
        """给此次测量涉及的窗口安装观察器。

        Args:
            windows: 需要计数的宿主和弹层。
        """
        super().__init__()
        self.times: list[float] = []
        self.windows = windows
        for window in windows:
            window.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """累计进入事件循环的更新时间。

        Args:
            watched: 事件的目标对象。
            event: Qt 事件。

        Returns:
            False，允许事件继续交给实际组件。
        """
        if event.type() == QEvent.Type.UpdateRequest:
            self.times.append(perf_counter())
        return False


def measure_ms(start: float) -> float:
    """计算毫秒耗时。

    Args:
        start: perf_counter 开始值。

    Returns:
        墙钟耗时毫秒。
    """
    return (perf_counter() - start) * 1000


def stats_of(samples: list[float]) -> dict | None:
    """汇总分布，p95 和 p99 取最近秩。

    Args:
        samples: 耗时样本，单位毫秒。

    Returns:
        统计字典。无样本时为 None。
    """
    if not samples:
        return None
    ordered = sorted(samples)
    return {
        "n": len(samples),
        "p50": round(statistics.median(ordered), 3),
        "p95": round(ordered[math.ceil(len(ordered) * 0.95) - 1], 3),
        "p99": round(ordered[math.ceil(len(ordered) * 0.99) - 1], 3),
        "max": round(ordered[-1], 3),
    }


def process_memory() -> int | None:
    """读取 Windows 进程工作集。

    Returns:
        驻留字节数，其他平台返回 None。
    """
    if sys.platform != "win32":
        return None

    class Counters(ctypes.Structure):
        """对应 Win32 PROCESS_MEMORY_COUNTERS 结构。"""

        _fields_ = [
            ("cb", wintypes.DWORD),
            ("faults", wintypes.DWORD),
            *[(f"counter_{i}", ctypes.c_size_t) for i in range(8)],
        ]

    current = ctypes.windll.kernel32.GetCurrentProcess
    current.restype = wintypes.HANDLE
    get_info = ctypes.windll.psapi.GetProcessMemoryInfo
    get_info.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    if get_info(current(), counters, counters.cb):
        return counters.counter_1
    return None


def host_window() -> QWidget:
    """建立位置固定的离屏窗口。

    Returns:
        带垂直布局的宿主。
    """
    widget = QWidget()
    widget.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    widget.move(30, 30)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(0, 0, 0, 0)
    return widget


def drain() -> None:
    """按顺序提交 Qt 事件和挂起的删除。"""
    QCoreApplication.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def discard(roots: list[QObject]) -> None:
    """停止活动动画，释放离屏场景。

    Args:
        roots: 需释放的宿主和浮窗。
    """
    from shiboken6 import isValid

    for root in roots:
        if not isValid(root):
            continue
        for timer in root.findChildren(QTimer):
            timer.stop()
        for animation in root.findChildren(QAbstractAnimation):
            animation.stop()
        if isinstance(root, QWidget):
            root.hide()
        root.deleteLater()
    drain()


def wait_ms(milliseconds: int) -> None:
    """运行实际 Qt 事件循环一个固定时段。

    Args:
        milliseconds: 采样时段。
    """
    loop = QEventLoop()
    timer = QTimer(loop)
    timer.setTimerType(Qt.TimerType.PreciseTimer)
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    timer.start(milliseconds)
    loop.exec()


def render(widget: QWidget, repeat: int, dpr: float = 1.0) -> list[float]:
    """测量将完整控件绘制到复用的 QPixmap 的 CPU 耗时。

    Args:
        widget: 已显示的控件或宿主。
        repeat: 重绘次数。
        dpr: pixmap 设备像素比。

    Returns:
        重绘时间样本。
    """
    if widget.width() <= 0 or widget.height() <= 0:
        return []
    target = QPixmap(round(widget.width() * dpr), round(widget.height() * dpr))
    target.setDevicePixelRatio(dpr)
    widget.render(target)
    samples = []
    for _ in range(repeat):
        started = perf_counter()
        widget.render(target)
        samples.append(measure_ms(started))
    return samples


def select_surface(primary: QObject, host: QWidget, initial: set[QWidget]) -> QWidget | None:
    """查找当前可见的浮层或业务组件。

    Args:
        primary: 要压测的公开组件。
        host: 所在的离屏宿主。
        initial: 准备显示之前可见的顶层窗口。

    Returns:
        要绘制的组件。仅原生服务时可能没有窗口。
    """
    candidates = [
        window
        for window in QApplication.topLevelWidgets()
        if window not in initial
        and window is not host
        and window.isVisible()
        and window.width() > 1
    ]
    if candidates:
        return max(candidates, key=lambda w: w.width() * w.height())
    if isinstance(primary, QWidget) and primary.isVisible() and primary.width() > 1:
        return primary
    visible = [
        child for child in host.findChildren(QWidget) if child.isVisible() and child.width() > 1
    ]
    if visible:
        return max(visible, key=lambda w: w.width() * w.height())
    return None


def native_step(widget: QWidget, count: int = 45) -> tuple[list[float], int, list[int]]:
    """连续变更实际滚动条，等待每一步产生 Qt 重绘。

    Args:
        widget: 含滚动区域的测试控件。
        count: 滚动步数。

    Returns:
        每步耗时、滚动范围及视口像素大小。
    """
    areas = ([widget] if isinstance(widget, QAbstractScrollArea) else []) + widget.findChildren(
        QAbstractScrollArea
    )
    areas = [area for area in areas if area.isVisible() and area.verticalScrollBar().maximum() > 0]
    if not areas:
        return [], 0, []
    area = max(areas, key=lambda item: item.viewport().width() * item.viewport().height())
    bar = area.verticalScrollBar()
    maximum = bar.maximum()
    times = []
    minimum = bar.minimum()
    bar.setValue(minimum + (maximum - minimum) // 5)
    QCoreApplication.processEvents()
    for i in range(count):
        # 每五步换向，避免采样落在端点或把留白当成有效内容。
        delta = (24 + (i % 3) * 8) * (-1 if (i // 5) % 2 else 1)
        before = bar.value()
        target = min(maximum, max(minimum, before + delta))
        if target == before:
            target = min(maximum, max(minimum, before - delta))
        if target == before:
            break
        start = perf_counter()
        bar.setValue(target)
        QCoreApplication.processEvents()
        if bar.value() != before:
            times.append(measure_ms(start))
    return times, maximum, [area.viewport().width(), area.viewport().height()]
