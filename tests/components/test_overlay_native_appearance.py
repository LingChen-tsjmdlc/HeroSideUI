"""验证 Windows 11 样式下自绘弹层的原生外框设置。"""

import ctypes
import sys

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QWidget

from hero_side_ui import ContextMenu, ContextMenuItem, Dialog, Slider, Toast, ToastRegion, Tooltip
from tests._waits import flush


@pytest.fixture
def native_corners(qapp, qtbot):
    """读取实际显示窗口的 DWM 圆角设置。"""
    if qapp.platformName() != "windows" or sys.getwindowsversion().build < 22000:
        pytest.skip("需要 Windows 11 原生窗口合成")
    get_attribute = ctypes.WinDLL("dwmapi").DwmGetWindowAttribute
    get_attribute.argtypes = (ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32)
    get_attribute.restype = ctypes.c_long

    def read(widget):
        """读取已显示的顶层控件对应的系统圆角偏好。"""
        flush(qtbot)
        assert widget.isVisible() and widget.isWindow()
        preference = ctypes.c_uint32()
        hwnd = int(widget.windowHandle().winId())
        assert get_attribute(hwnd, 33, ctypes.byref(preference), ctypes.sizeof(preference)) == 0
        return preference.value

    return read


@pytest.fixture
def host(qtbot, native_corners):
    """显示带有足够弹出空间的宿主。"""
    window = QWidget()
    qtbot.addWidget(window)
    window.resize(560, 400)
    window.show()
    flush(qtbot)
    return window


@pytest.mark.parametrize("theme", ("light", "dark"))
def test_context_menu_root_and_submenu_keep_transparent_frame(host, native_corners, theme):
    """首次打开和重开时，主菜单及缓存子菜单都关闭系统圆角。"""
    parent_item = ContextMenuItem("父项", children=[ContextMenuItem("子项")])
    menu = ContextMenu(items=[parent_item], disable_animation=True, theme=theme, parent=host)
    try:
        for _ in range(2):
            menu.popup(host.mapToGlobal(QPoint(40, 50)), source=host)
            assert native_corners(menu.menu().window()) == 1
            menu._chain.open_child(parent_item, keyboard=False)
            assert native_corners(menu._chain.stack[-1]) == 1
            menu.close()
    finally:
        menu.close()


def test_tooltip_keeps_transparent_frame(host, qtbot, native_corners):
    """顶层提示重开后仍只使用组件自己的外观。"""
    anchor = QWidget(host)
    anchor.setGeometry(200, 140, 90, 30)
    anchor.show()
    tooltip = Tooltip("操作提示", disable_animation=True, parent=host)
    qtbot.addWidget(tooltip)
    tooltip.attach(anchor)
    for _ in range(2):
        tooltip.open()
        assert native_corners(tooltip) == 1
        tooltip.close()


def test_slider_value_tooltip_keeps_transparent_frame(host, qtbot, native_corners):
    """Slider 独立的数值提示重开后仍关闭系统圆角。"""
    slider = Slider(show_tooltip=True, tooltip_props={"disable_animation": True}, parent=host)
    slider.setGeometry(160, 180, 260, 60)
    slider.show()
    tip = slider._tooltips[0]
    qtbot.addWidget(tip)
    for _ in range(2):
        slider._tooltip_show(0)
        assert native_corners(tip) == 1
        slider._tooltip_hide()


def test_standalone_toast_region_keeps_transparent_frame(qtbot, native_corners):
    """独立堆叠区保留透明留白，只有 Toast 卡片使用自绘外观。"""
    region = ToastRegion(disable_animation=True)
    qtbot.addWidget(region)
    region.resize(400, 220)
    card = Toast(title="已保存", parent=region)
    region.add(card)
    try:
        for _ in range(2):
            region.show()
            assert native_corners(region) == 1
            assert region.windowFlags() & Qt.WindowType.FramelessWindowHint
            assert card.isVisible()
            region.hide()
    finally:
        region.clear()


@pytest.mark.parametrize(("radius", "expected"), (("system", 2), (30, 1)))
def test_dialog_uses_frame_for_its_radius_mode(host, qtbot, native_corners, radius, expected):
    """系统圆角保留原生外框，自绘圆角保留透明边缘。"""
    dialog = Dialog(parent=host, radius=radius, backdrop="none")
    qtbot.addWidget(dialog)
    for _ in range(2):
        dialog.open()
        assert native_corners(dialog) == expected
        dialog.close()
