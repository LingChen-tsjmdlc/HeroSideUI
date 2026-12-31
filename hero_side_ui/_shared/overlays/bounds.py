"""以触发位置所在屏幕的可用区域定位顶层浮层，保留宿主关系供事件分发使用。"""

from __future__ import annotations

import weakref

import shiboken6
from PySide6.QtCore import QPoint, QRect
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QWidget

# 沿 _hs_host_window 回溯的最大层数
_MAX_HOST_HOPS = 8


def register_host(popup: QWidget, anchor: QWidget, *, borrowed: bool = False) -> None:
    """记录浮层所属的宿主窗口，浮层里再开的浮层据此找回应用窗口。

    Args:
        popup: 浮层（顶层窗口）。
        anchor: 触发浮层的控件。
        borrowed: 仅借用宿主，不通过 Python 引用延长其生命周期。
    """
    host = host_window(anchor)
    popup._hs_host_window = weakref.ref(host) if borrowed and host is not None else host  # type: ignore[attr-defined]
    popup._hs_overlay_anchor = weakref.ref(anchor)  # type: ignore[attr-defined]


def unregister_host(popup: QWidget) -> None:
    """清除缓存浮层的会话来源登记。

    Args:
        popup: 需要解除来源登记的浮层。
    """
    popup._hs_host_window = None  # type: ignore[attr-defined]
    popup._hs_overlay_anchor = None  # type: ignore[attr-defined]


def overlay_anchor(widget: QWidget) -> QWidget | None:
    """读取浮层借用的有效触发来源。

    Args:
        widget: 浮层或其内部控件。

    Returns:
        仍有效的触发控件；来源失效时返回 None。
    """
    ref = getattr(widget.window(), "_hs_overlay_anchor", None)
    anchor = ref() if ref is not None else None
    return anchor if anchor is not None and shiboken6.isValid(anchor) else None


def is_overlay_descendant(widget: QWidget, ancestor: QWidget) -> bool:
    """判断目标是否位于从指定浮层内部打开的下级浮层。"""
    target = widget
    for _ in range(_MAX_HOST_HOPS):
        anchor = overlay_anchor(target)
        if anchor is None or anchor is target:
            break
        if anchor.window() is ancestor:
            return True
        target = anchor
    return False


def screen_rect_at(pos: QPoint, fallback: QWidget | None = None) -> QRect:
    """获取全局坐标所在屏幕的可用区域。

    Args:
        pos: 用于选择屏幕的全局坐标。
        fallback: 坐标未命中屏幕时使用的来源控件。

    Returns:
        屏幕可用矩形；依次回退到来源屏幕和主屏幕。
    """
    screen = QGuiApplication.screenAt(pos)
    if screen is None and fallback is not None and shiboken6.isValid(fallback):
        return screen_rect(fallback)
    screen = screen or QGuiApplication.primaryScreen()
    return screen.availableGeometry() if screen is not None else QRect(0, 0, 1920, 1080)


def popup_area_at(
    pos: QPoint,
    host: QWidget | None = None,
    fallback: QWidget | None = None,
    margins: tuple = (0, 0, 0, 0),
) -> QRect:
    """计算点位锚定浮层的可用区域。

    Args:
        pos: 弹出点的全局坐标。
        host: 未提供来源控件时用于选择回退屏幕的宿主。
        fallback: 选择屏幕时的备用来源控件。
        margins: 左、上、右、下的外框留白。

    Returns:
        弹出点所在屏幕可容纳浮层主体的区域。
    """
    source = fallback if fallback is not None and shiboken6.isValid(fallback) else host
    return _body_area(screen_rect_at(pos, source), margins)


def host_window(widget: QWidget) -> QWidget | None:
    """返回控件所在的应用窗口；控件在浮层里时回溯到浮层的宿主窗口。

    Args:
        widget: 任意控件。
    """
    if widget is None or not shiboken6.isValid(widget):
        return None
    win = widget.window()
    for _ in range(_MAX_HOST_HOPS):
        nxt = getattr(win, "_hs_host_window", None)
        if isinstance(nxt, weakref.ReferenceType):
            nxt = nxt()
        if nxt is None or not shiboken6.isValid(nxt) or nxt is win:
            break
        win = nxt
    return win


def screen_rect(widget: QWidget) -> QRect:
    """控件所在屏幕的可用区域（多屏取控件所在屏）。

    Args:
        widget: 任意控件。
    """
    # 跨屏窗口的触发器可能与窗口主体位于不同的显示器。
    screen = QGuiApplication.screenAt(widget.mapToGlobal(widget.rect().center()))
    if screen is None:
        handle = widget.window().windowHandle()
        screen = handle.screen() if handle is not None else None
    screen = screen or QGuiApplication.primaryScreen()
    return screen.availableGeometry() if screen is not None else QRect(0, 0, 1920, 1080)


def host_rect(widget: QWidget) -> QRect | None:
    """宿主窗口客户区的全局矩形；窗口未显示或已最小化时为 None。

    Args:
        widget: 触发浮层的控件。
    """
    win = host_window(widget)
    if win is None or not win.isVisible() or win.isMinimized():
        return None
    return QRect(win.mapToGlobal(QPoint(0, 0)), win.size())


def system_confines_windows() -> bool:
    """平台是否把顶层窗口整体限制在屏幕可用区内（macOS 是，Windows 与离屏不是）。"""
    return QGuiApplication.platformName() == "cocoa"


def _body_area(screen: QRect, margins: tuple) -> QRect:
    """仅在系统强制整窗可见时为阴影与箭头预留空间。

    Args:
        screen: 显示器的可用区域。
        margins: 浮层窗口四周的透明边距。

    Returns:
        浮层主体可以使用的全局矩形。
    """
    if not system_confines_windows():
        return screen
    left, top, right, bottom = margins
    return screen.adjusted(left, top, -right, -bottom)


def popup_area(widget: QWidget, margins: tuple = (0, 0, 0, 0)) -> QRect:
    """获取触发器所在屏幕可容纳浮层主体的区域。

    Args:
        widget: 浮层的触发控件。
        margins: 左、上、右、下的阴影和箭头留白。

    Returns:
        屏幕可用区域扣除系统要求的外框留白，不受宿主客户区限制。
    """
    return _body_area(screen_rect(widget), margins)


def overflow(body: QRect, area: QRect) -> int:
    """body 超出 area 的总像素数（四个方向相加，0 表示完全在内）。

    Args:
        body: 弹层可见主体的全局矩形。
        area: 允许区域。
    """
    return (
        max(0, area.left() - body.left())
        + max(0, body.right() - area.right())
        + max(0, area.top() - body.top())
        + max(0, body.bottom() - area.bottom())
    )


def space_below(widget: QWidget, margins: tuple = (0, 0, 0, 0)) -> int:
    """控件下沿到屏幕可用区域底部的距离。

    Args:
        widget: 触发浮层的控件。
        margins: 弹层窗口四周的透明边距，见 popup_area。

    Returns:
        到可用区域边缘的逻辑像素数，越界时为负。

    Note:
        必须和浮层最终落位用同一个区域（popup_area）：窗口超出屏幕可用区时（如 macOS 菜单栏下），
        只量到窗口边缘会把菜单上限算大，翻转后被夹到屏幕边缘，压在触发器上。
    """
    area = popup_area(widget, margins)
    return area.bottom() + 1 - (widget.mapToGlobal(QPoint()).y() + widget.height())


def space_above(widget: QWidget, margins: tuple = (0, 0, 0, 0)) -> int:
    """控件上沿到屏幕可用区域顶部的距离。

    Args:
        widget: 触发浮层的控件。
        margins: 弹层窗口四周的透明边距，见 popup_area。

    Returns:
        到可用区域边缘的逻辑像素数，越界时为负。

    Note:
        同 space_below：与 popup_area 保持同一个区域。
    """
    area = popup_area(widget, margins)
    return widget.mapToGlobal(QPoint(0, 0)).y() - area.top()


__all__ = [
    "host_rect",
    "host_window",
    "overflow",
    "overlay_anchor",
    "popup_area",
    "popup_area_at",
    "register_host",
    "screen_rect",
    "screen_rect_at",
    "space_above",
    "space_below",
    "system_confines_windows",
    "unregister_host",
]
