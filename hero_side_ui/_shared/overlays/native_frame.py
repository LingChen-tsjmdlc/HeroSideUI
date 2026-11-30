"""设置自绘透明窗口的原生外框。"""

import ctypes
from functools import lru_cache

from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QWidget

_DWMWA_BORDER_COLOR = 34
_DWMWA_COLOR_NONE = 0xFFFFFFFE
_DWMWA_WINDOW_CORNER_PREFERENCE = 33
_DWMWCP_DONOTROUND = 1


@lru_cache(maxsize=1)
def _set_window_attribute():
    """加载 DWM 设置函数，使用指针宽度传递窗口句柄。"""
    try:
        setter = ctypes.WinDLL("dwmapi").DwmSetWindowAttribute
    except OSError:
        return None
    setter.argtypes = (ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32)
    setter.restype = ctypes.c_long
    return setter


def suppress_native_frame(widget: QWidget) -> None:
    """关闭 Windows 在自绘窗口外围合成的圆角外框。

    Args:
        widget: 由组件自行绘制圆角的控件。仅处理已有句柄的顶层窗口。

    Note:
        Qt 的 Windows 11 样式会在处理显示事件时为顶层窗口开启系统圆角。
        在 showEvent 中关闭系统圆角和描边，以免 DWM 在透明区域合成底色与投影。
    """
    if QGuiApplication.platformName() != "windows" or not widget.isWindow():
        return
    window = widget.windowHandle()
    if window is None:
        return
    setter = _set_window_attribute()
    if setter is not None:
        hwnd = int(window.winId())
        for attribute, value in (
            (_DWMWA_BORDER_COLOR, _DWMWA_COLOR_NONE),
            (_DWMWA_WINDOW_CORNER_PREFERENCE, _DWMWCP_DONOTROUND),
        ):
            setting = ctypes.c_uint32(value)
            setter(hwnd, attribute, ctypes.byref(setting), ctypes.sizeof(setting))
