"""浮层与宿主窗口：把弹层超出宿主窗口客户区的部分裁掉，并提供窗口内可用空间。"""

from __future__ import annotations

import weakref

import shiboken6
from PySide6.QtCore import QPoint, QRect
from PySide6.QtGui import QGuiApplication, QRegion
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
        host: 限制浮层范围的宿主窗口。
        fallback: 选择屏幕时的备用来源控件。
        margins: 左、上、右、下的外框留白。

    Returns:
        屏幕与有效宿主客户区的交集；交集无效时使用屏幕区域。
    """
    screen = screen_rect_at(pos, fallback)
    if system_confines_windows():
        ml, mt, mr, mb = margins
        screen = screen.adjusted(ml, mt, -mr, -mb)
    win = host_rect(host) if host is not None and shiboken6.isValid(host) else None
    area = win.intersected(screen) if win is not None else screen
    return area if area.width() > 0 and area.height() > 0 else screen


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
    handle = widget.window().windowHandle()
    screen = handle.screen() if handle is not None else None
    if screen is None:
        screen = QGuiApplication.screenAt(widget.mapToGlobal(QPoint(0, 0)))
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


def popup_area(widget: QWidget, margins: tuple = (0, 0, 0, 0)) -> QRect:
    """弹层可见主体应当落在的全局矩形：宿主窗口客户区与所在屏幕可用区的交集。

    Args:
        widget: 触发浮层的控件。
        margins: 弹层窗口四周的透明边距 (左, 上, 右, 下)，用于阴影与箭头。

    Returns:
        窗口未显示或与屏幕不相交时退回屏幕可用区。

    Note:
        仅在系统会夹窗口的平台上，屏幕一侧才按边距收缩：整个弹层窗口
        （主体 + 透明边距）必须落在可用区内，否则会被整体挪走。
    """
    screen = screen_rect(widget)
    if system_confines_windows():
        ml, mt, mr, mb = margins
        screen = screen.adjusted(ml, mt, -mr, -mb)
    win = host_rect(widget)
    if win is None:
        return screen
    area = win.intersected(screen)
    return area if area.width() > 0 and area.height() > 0 else screen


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


def clip_to_host(popup: QWidget, anchor: QWidget | None) -> None:
    """用 mask 去掉 popup 超出宿主窗口客户区的部分（窗口不可用时不裁）。

    Args:
        popup: 浮层（顶层窗口）。
        anchor: 触发浮层的控件。
    """
    rect = host_rect(anchor) if anchor is not None and shiboken6.isValid(anchor) else None
    if rect is None or rect.contains(QRect(popup.mapToGlobal(QPoint()), popup.size())):
        if not popup.mask().isEmpty():
            popup.clearMask()
        return
    local = QRect(popup.mapFromGlobal(rect.topLeft()), rect.size()).intersected(popup.rect())
    mask = QRegion(local)
    if popup.mask() != mask:
        popup.setMask(mask)


def space_below(widget: QWidget, margins: tuple = (0, 0, 0, 0)) -> int:
    """控件下沿到允许区域底部的可用高度（允许区域 = 宿主窗口 ∩ 所在屏幕可用区）。

    Args:
        widget: 触发浮层的控件。
        margins: 弹层窗口四周的透明边距，见 popup_area。

    Note:
        必须和浮层最终落位用同一个区域（popup_area）：窗口超出屏幕可用区时（如 macOS 菜单栏下），
        只量到窗口边缘会把菜单上限算大，翻转后被夹到屏幕边缘，压在触发器上。
    """
    area = popup_area(widget, margins)
    return area.bottom() - (widget.mapToGlobal(QPoint(0, 0)).y() + widget.height())


def space_above(widget: QWidget, margins: tuple = (0, 0, 0, 0)) -> int:
    """控件上沿到允许区域顶部的可用高度（允许区域 = 宿主窗口 ∩ 所在屏幕可用区）。

    Args:
        widget: 触发浮层的控件。
        margins: 弹层窗口四周的透明边距，见 popup_area。

    Note:
        同 space_below：与 popup_area 保持同一个区域。
    """
    area = popup_area(widget, margins)
    return widget.mapToGlobal(QPoint(0, 0)).y() - area.top()


__all__ = [
    "clip_to_host",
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
