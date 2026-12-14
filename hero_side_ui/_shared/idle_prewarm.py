"""空闲预热：控件显示后，在事件循环空闲时逐个预建弹层内容。

全进程共用一条串行队列，同一时刻只建一个，避免把构建成本压回同一帧；
排队数量封顶，同屏很多组件时放弃预热，按需首开更划算。
"""

from __future__ import annotations

import weakref
from collections import deque
from collections.abc import Callable
from math import ceil
from time import monotonic

import shiboken6
from PySide6.QtCore import QObject, QTimer

# 同屏超过这个数量就不再预热
PREWARM_LIMIT = 8
# 控件显示后等这么久再开始，避开启动与首帧
PREWARM_DELAY_MS = 400
# 队列中相邻两次预热的间隔
PREWARM_GAP_MS = 50

_queue: deque[tuple[weakref.ref, Callable, float]] = deque()
_running = False


def queue_length() -> int:
    """返回当前排队的预热任务数。

    Returns:
        尚未执行的任务数。
    """
    return len(_queue)


def schedule(owner, task: Callable) -> bool:
    """登记一次预热任务。

    Args:
        owner: 任务所属对象，仅以弱引用持有；销毁后任务自动跳过。
        task: 接收 owner 的无返回回调，在空闲时执行。

    Returns:
        True 表示已排队；队列已满时返回 False。
    """
    global _running
    if any(reference() is owner and callback is task for reference, callback, _ in _queue):
        return True
    if len(_queue) >= PREWARM_LIMIT:
        return False
    _queue.append((weakref.ref(owner), task, monotonic() + PREWARM_DELAY_MS / 1000))
    if not _running:
        _running = True
        QTimer.singleShot(PREWARM_DELAY_MS, _run_next)
    return True


def _run_next() -> None:
    """执行队首任务，队列未空则隔一小段时间继续。"""
    global _running
    minimum_gap = 0
    try:
        while _queue:
            ref, task, ready_at = _queue[0]
            if ready_at > monotonic():
                break
            _queue.popleft()
            owner = ref()
            if owner is not None and (not isinstance(owner, QObject) or shiboken6.isValid(owner)):
                minimum_gap = PREWARM_GAP_MS
                task(owner)
                break
    finally:
        if _queue:
            wait_ms = max(minimum_gap, ceil((_queue[0][2] - monotonic()) * 1000))
            QTimer.singleShot(wait_ms, _run_next)
        else:
            _running = False
