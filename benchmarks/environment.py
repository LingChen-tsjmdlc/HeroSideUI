"""记录基线的运行环境，保证两次结果可以判定是否同条件。

没有这层信息，前后对比无法区分「改动生效」和「换了机器、换了主题、
换了屏幕缩放」。字段全部只是读取，不改变任何测量状态。
"""

from __future__ import annotations

import ctypes
import os
import platform
import sys


def _total_memory() -> int | None:
    """读取物理内存总量。

    Returns:
        字节数；非 Windows 或调用失败时返回 None。
    """
    if sys.platform != "win32":
        return None

    class MemoryStatus(ctypes.Structure):
        """对应 Win32 MEMORYSTATUSEX 结构。"""

        _fields_ = [
            ("length", ctypes.c_ulong),
            ("load", ctypes.c_ulong),
            ("total", ctypes.c_ulonglong),
            ("available", ctypes.c_ulonglong),
            ("total_page", ctypes.c_ulonglong),
            ("available_page", ctypes.c_ulonglong),
            ("total_virtual", ctypes.c_ulonglong),
            ("available_virtual", ctypes.c_ulonglong),
            ("available_extended", ctypes.c_ulonglong),
        ]

    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return int(status.total)
    return None


def _cpu_name() -> str:
    """读取 CPU 标称型号。

    Returns:
        处理器描述；取不到时回落到 ``platform.processor()``。
    """
    return (
        os.environ.get("PROCESSOR_IDENTIFIER")
        or platform.processor()
        or platform.machine()
        or "unknown"
    )


def _screen(app) -> dict:
    """读取主屏几何、缩放与刷新率。

    Args:
        app: 已创建的 QApplication。

    Returns:
        屏幕信息字典。
    """
    screen = app.primaryScreen()
    if screen is None:
        return {}
    geometry = screen.geometry()
    dpr = screen.devicePixelRatio()
    return {
        "name": screen.name(),
        "geometry": [geometry.width(), geometry.height()],
        "physical": [round(geometry.width() * dpr), round(geometry.height() * dpr)],
        "dpr": dpr,
        "refresh_hz": screen.refreshRate(),
        "logical_dpi": round(screen.logicalDotsPerInch(), 2),
    }


def collect(app, library_module) -> dict:
    """汇总本次基线依赖的环境信息。

    Args:
        app: 已创建的 QApplication。
        library_module: ``hero_side_ui`` 模块，用于取版本和主题。

    Returns:
        可序列化的环境字典。
    """
    provider = library_module.ThemeProvider.instance()
    font = app.font()
    memory = _total_memory()
    return {
        "platform": platform.platform(),
        "os_version": platform.version(),
        "cpu": _cpu_name(),
        "cpu_count": os.cpu_count(),
        "memory_gib": round(memory / 1073741824, 2) if memory else None,
        "python": platform.python_version(),
        "qt": _qt_version(),
        "qpa": app.platformName(),
        "library": library_module.__version__,
        "theme": provider.current_theme,
        "font": {"family": font.family(), "point_size": font.pointSizeF()},
        "screen": _screen(app),
    }


def _qt_version() -> str:
    """读取 Qt 运行时版本。

    Returns:
        Qt 版本字符串。
    """
    from PySide6.QtCore import qVersion

    return qVersion()
