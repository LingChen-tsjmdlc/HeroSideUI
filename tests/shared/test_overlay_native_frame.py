"""验证自绘浮层关闭 Windows 原生圆角外框。"""

import ctypes
from types import SimpleNamespace

from hero_side_ui._shared.overlays import native_frame


def test_suppress_native_frame_disables_border_and_corner_rounding(monkeypatch):
    """关闭原生圆角与描边，并完整传递指针宽度的窗口句柄。"""
    requested = []
    handle = 0x123456789
    popup = SimpleNamespace(
        isWindow=lambda: True,
        windowHandle=lambda: SimpleNamespace(winId=lambda: handle),
    )

    def capture(hwnd, attribute, value, size):
        """记录传给原生 API 的句柄、属性和颜色。"""
        color = ctypes.cast(value, ctypes.POINTER(ctypes.c_uint32)).contents.value
        requested.append((hwnd, attribute, color, size))

    monkeypatch.setattr(native_frame.QGuiApplication, "platformName", lambda: "windows")
    monkeypatch.setattr(native_frame, "_set_window_attribute", lambda: capture)
    native_frame.suppress_native_frame(popup)
    assert requested == [(handle, 34, 0xFFFFFFFE, 4), (handle, 33, 1, 4)]


def test_suppress_native_frame_skips_other_platforms(monkeypatch):
    """其他平台的弹层无需访问原生窗口。"""
    monkeypatch.setattr(native_frame.QGuiApplication, "platformName", lambda: "cocoa")
    native_frame.suppress_native_frame(SimpleNamespace())


def test_suppress_native_frame_skips_child_widgets(monkeypatch):
    """嵌入式弹层无需读取原生句柄，避免更改宿主的外框。"""
    monkeypatch.setattr(native_frame.QGuiApplication, "platformName", lambda: "windows")
    native_frame.suppress_native_frame(SimpleNamespace(isWindow=lambda: False))
