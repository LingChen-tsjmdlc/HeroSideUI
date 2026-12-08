"""管理菜单会话、窗口链、来源借用与输入路由。"""

from __future__ import annotations

import weakref
from itertools import pairwise

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QCursor, QWheelEvent
from PySide6.QtWidgets import QAbstractScrollArea, QApplication, QWidget
from shiboken6 import isValid

from ..._shared.overlays.bounds import (
    host_window,
    overlay_anchor,
    popup_area_at,
    register_host,
    unregister_host,
)
from ...core import ContextMenuProvider
from ...core._lifecycle import register_release
from ...themes import LISTBOX_SIZES
from ._data import live
from ._geometry import anchored_rect, child_rect, root_rect
from ._navigation import MenuNavigation
from ._preview import PreviewPopup
from ._selection_trigger import SelectionTrigger
from ._window import MenuWindow, menu_size


class MenuChain(MenuNavigation, QObject):
    """维护一个控制器的菜单层级与会话资源。"""

    _active = None
    _serial = 0

    def __init__(self, owner):
        """初始化菜单存储、计时器与生命周期登记。

        Args:
            owner: 持有当前菜单链的控制器。
        """
        self.storage = QWidget()
        self.storage.hide()
        super().__init__(self.storage)
        self.owner_ref = weakref.ref(owner)
        self.stack = []
        self.windows = {}
        self.targets = {}
        self.watched = {}
        self.source_ref = self.host_ref = self.focus_ref = None
        self._source_destroyed_callback = None
        self._scroll_bars = []
        self._forwarding_wheel = False
        self.pos = QPoint()
        self.anchor = None
        self.anchor_side = "up"
        self.passive = False
        self.topmost = False
        self.area = QRect()
        self.side = "right"
        self._opening = self._filter_installed = self._disposed = False
        self._generation = 0
        self._pending = None
        self._keyboard_generation = None
        self._preview_pending = None
        self._preview_ref = None  # 当前预览浮层的强引用，关闭时 deleteLater
        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(350)
        self._preview_timer.timeout.connect(self._open_preview)
        self.selection = SelectionTrigger(self)
        self._hover_timer = QTimer(self)
        self._hover_timer.setSingleShot(True)
        self._hover_timer.setInterval(200)
        self._hover_timer.timeout.connect(self._open_pending)
        self._watch_timer = QTimer(self)
        self._watch_timer.setSingleShot(True)
        self._watch_timer.timeout.connect(self._watch_targets)
        self._deactivate_timer = QTimer(self)
        self._deactivate_timer.setSingleShot(True)
        self._deactivate_timer.timeout.connect(self._check_activation)
        owner.destroyed.connect(self.dispose)
        app = QApplication.instance()
        self._app_ref = weakref.ref(app)
        # 在主事件循环结束前安排菜单窗口的延迟删除。
        app.aboutToQuit.connect(self.dispose)
        register_release(self._release_immediately)

    def owner(self):
        """读取仍有效的菜单控制器。

        Returns:
            控制器；已销毁或解除关联时返回 None。
        """
        return live(self.owner_ref)

    def source(self):
        """读取当前会话的有效来源控件。

        Returns:
            来源控件；未指定或已失效时返回 None。
        """
        return live(self.source_ref)

    def root(self):
        """按需创建并读取根菜单窗口。

        Returns:
            缓存的根菜单窗口。
        """
        if None not in self.windows:
            owner = self.owner()
            self.windows[None] = MenuWindow(self, owner._entries)
        return self.windows[None]

    def attach(self, widget):
        """借用控件并登记其销毁监听。

        Args:
            widget: 需要接管右键触发的 QWidget。
        """
        if not isinstance(widget, QWidget):
            raise TypeError("target must be a QWidget")
        identity = id(widget)
        if identity in self.targets:
            return
        ref = weakref.ref(self)

        def destroyed():
            """在触发控件销毁时清理对应挂接记录。"""
            chain = live(ref)
            if chain is not None:
                chain._target_destroyed(identity)

        self.targets[identity] = (weakref.ref(widget), destroyed)
        if self.owner()._trigger_on_context_menu:
            ContextMenuProvider._claim(widget, self)
        widget.destroyed.connect(destroyed)
        self._watch_targets()

    def claim_targets(self, enabled):
        """同步已挂接控件的显式右键接管权。

        Args:
            enabled: 是否让当前菜单优先于默认文本菜单。
        """
        claim = ContextMenuProvider._claim if enabled else ContextMenuProvider._unclaim
        for record in self.targets.values():
            widget = live(record[0])
            if widget is not None:
                claim(widget, self)

    def detach(self, widget):
        """撤销指定控件的触发挂接。

        Args:
            widget: 需要解除挂接的触发控件。
        """
        record = self.targets.pop(id(widget), None)
        if record is None:
            return
        ContextMenuProvider._unclaim(widget, self)
        if isValid(widget):
            widget.destroyed.disconnect(record[1])
        if self.source() is widget:
            self.release()
        self._watch_targets()

    def _target_destroyed(self, identity):
        """处理已销毁触发控件的会话与监听。

        Args:
            identity: 销毁控件的身份标识。
        """
        record = self.targets.pop(identity, None)
        source = self.source_ref() if self.source_ref is not None else None
        if record is not None and source is not None and id(source) == identity:
            self.release(restore=False)
        if not self._disposed:
            self._watch_timer.start(0)

    def _target_for(self, widget):
        """沿父控件链查找已挂接的触发控件。

        Args:
            widget: 原始事件接收控件。

        Returns:
            命中的触发控件；未命中时返回 None。
        """
        current = widget
        while isinstance(current, QWidget) and isValid(current):
            if id(current) in self.targets:
                return current
            current = current.parentWidget()
        return None

    def _watch_targets(self):
        """同步触发控件及其后代的事件过滤器。"""
        if self._disposed:
            return
        needed = {}
        for record in self.targets.values():
            target = live(record[0])
            if target is not None:
                for widget in [target, *target.findChildren(QWidget)]:
                    needed[id(widget)] = weakref.ref(widget)
        for identity, ref in list(self.watched.items()):
            widget = live(ref)
            if identity not in needed and widget is not None:
                widget.removeEventFilter(self)
        for identity, ref in needed.items():
            widget = live(ref)
            if identity not in self.watched and widget is not None:
                widget.installEventFilter(self)
        self.watched = needed

    def keyboard_pos(self, target):
        """计算键盘触发菜单时的全局锚点。

        Args:
            target: 本次触发控件。

        Returns:
            有效文本光标位置；不可用时取控件中心。
        """
        focus = QApplication.focusWidget()
        candidates = (
            [focus, target]
            if focus is not None and (focus is target or target.isAncestorOf(focus))
            else [target]
        )
        for widget in candidates:
            getter = getattr(widget, "cursorRect", None)
            if callable(getter):
                rect = getter()
                viewport = getattr(widget, "viewport", None)
                origin = viewport() if callable(viewport) else widget
                if rect.isValid() and origin.rect().intersects(rect):
                    return origin.mapToGlobal(rect.bottomLeft())
        return target.mapToGlobal(target.rect().center())

    def popup(self, pos, source, *, anchor=None, anchor_side="up", passive=None, topmost=False):
        """建立新会话并显示已定位的根菜单。

        Args:
            pos: 弹出点的全局坐标。
            source: 本次借用的触发控件，允许为 None。
            anchor: 可选的全局锚矩形。
            anchor_side: 矩形锚的首选方向，up 或 down。
            passive: 显式覆盖被动模式；None 表示沿用锚点与横排的默认判定。
                False 用于托盘等需要激活窗口、失活即关的会话。
            topmost: 是否置顶菜单窗口。托盘会话必须置顶：系统托盘面板
                是置顶窗口，普通层级菜单会被它盖住（真机截图实锤）。
        """
        owner = self.owner()
        if owner is None or owner._is_disabled:
            return
        self.selection.cancel_pending()
        MenuChain._serial += 1
        serial = MenuChain._serial
        focus, active_window = QApplication.focusWidget(), QApplication.activeWindow()
        # 置顶的托盘会话锚在系统托盘上，不受任何应用窗口的范围约束，
        # 也不挂到当前激活窗口名下；否则菜单会被夹进主窗口的边界里。
        host = (
            None
            if topmost
            else host_window(source)
            if source is not None
            else host_window(active_window)
        )
        if isinstance(host, MenuWindow):
            host = None
        old = live(MenuChain._active)
        if old is not None:
            old.release(restore=False, animated=False)
        if serial != MenuChain._serial:
            return
        self._generation += 1
        generation = self._generation
        MenuChain._active = weakref.ref(self)
        self.pos = QPoint(pos)
        self.anchor = QRect(anchor) if anchor is not None else None
        self.anchor_side = anchor_side
        self.passive = (
            (self.anchor is not None or owner._orientation == "horizontal")
            if passive is None
            else bool(passive)
        )
        self.topmost = bool(topmost)
        self.source_ref = weakref.ref(source) if source is not None else None
        if source is not None:
            chain_ref = weakref.ref(self)

            def source_destroyed():
                """在会话来源销毁时关闭整串菜单。"""
                chain = live(chain_ref)
                if chain is not None:
                    chain.release(restore=False)

            self._source_destroyed_callback = source_destroyed
            source.destroyed.connect(source_destroyed)
        self.host_ref = weakref.ref(host) if host is not None else None
        self.focus_ref = weakref.ref(focus) if focus is not None else None
        self.side = owner._submenu_side
        self._opening = True
        owner.about_to_show.emit(QPoint(pos))
        if (
            not isValid(owner)
            or self._generation != generation
            or not self._opening
            or owner._is_disabled
        ):
            return
        self._opening = False
        root = self.root()
        root.set_passive(self.passive)
        root.set_topmost(self.topmost)
        self._place_root(root, owner)
        host = live(self.host_ref)
        self._bind_host(root, host)
        if host is not None:
            host.installEventFilter(self)
        self.stack = [root]
        app = QApplication.instance()
        app.installEventFilter(self)
        self._filter_installed = True
        self._watch_scroll(source)
        root.scroll.verticalScrollBar().setValue(0)
        root.scroll.horizontalScrollBar().setValue(0)
        root.present()
        items = root.view.enabled_items()
        root.view.set_focus_item(items[0] if items and not self.passive else None, keyboard=True)
        self.refresh_arrows()
        owner.opened.emit()

    def _bind_host(self, window, host):
        """绑定会话来源登记与原生临时宿主。

        Args:
            window: 当前菜单窗口。
            host: 本次宿主窗口；无宿主时为 None。
        """
        if not isValid(window):
            return
        if host is None:
            unregister_host(window)
        else:
            window.winId()
            register_host(window, self.source() or host, borrowed=True)
        handle = window.windowHandle()
        if handle is not None and isValid(handle):
            handle.setTransientParent(host.windowHandle() if host is not None else None)

    def release(self, *, restore=True, animated=True):
        """结束当前会话并按需恢复原焦点。

        Args:
            restore: 是否允许恢复弹出前的有效焦点。
            animated: 是否允许各层播放退场动画。
        """
        if self._disposed or not isValid(self):
            return
        self.selection.stop()
        self.stack = [window for window in self.stack if isValid(window)]
        self._generation += 1
        generation = self._generation
        self.cancel_pending()
        self.close_preview()
        self._deactivate_timer.stop()
        was_open = bool(self.stack)
        focus = QApplication.focusWidget()
        owns_focus = self.belongs(focus)
        saved_focus = live(self.focus_ref)
        overlays = self._owned_overlays(self.stack)
        self._opening = False
        self._remove_filter()
        windows, self.stack = self.stack, []
        if live(MenuChain._active) is self:
            MenuChain._active = None
        self.source_ref = self.focus_ref = self.host_ref = None
        self.anchor = None
        for overlay in overlays:
            if isValid(overlay):
                overlay.close()
        for window in reversed(windows):
            if not isValid(window):
                continue
            if generation != self._generation and window in self.stack:
                continue
            window.dismiss(instant=not animated)
        if (
            restore
            and owns_focus
            and saved_focus is not None
            and saved_focus.isVisible()
            and saved_focus.isEnabled()
            and saved_focus.focusPolicy() != Qt.FocusPolicy.NoFocus
            and generation == self._generation
            and live(MenuChain._active) is None
        ):
            saved_focus.window().activateWindow()
            saved_focus.setFocus(Qt.FocusReason.PopupFocusReason)
        owner = self.owner()
        if was_open and owner is not None:
            owner.closed.emit()

    def _release_immediately(self):
        """立即收起菜单并停止缓存窗口的退场动画。"""
        self.release(animated=False)
        for window in tuple(self.windows.values()):
            if isValid(window) and window._closing:
                window.hide_immediately()

    def _remove_filter(self):
        """撤销本次会话的全局、宿主与滚动监听。"""
        for ref in self._scroll_bars:
            bar = live(ref)
            if bar is not None:
                bar.valueChanged.disconnect(self._external_scroll)
        self._scroll_bars.clear()
        app = QApplication.instance()
        if self._filter_installed and app is not None:
            app.removeEventFilter(self)
        self._filter_installed = False
        source = self.source()
        if source is not None and self._source_destroyed_callback is not None:
            source.destroyed.disconnect(self._source_destroyed_callback)
        self._source_destroyed_callback = None
        host = live(self.host_ref)
        if host is not None and id(host) not in self.watched:
            host.removeEventFilter(self)

    def _watch_scroll(self, source):
        """监听来源控件及其祖先的滚动条。

        Args:
            source: 本次来源控件；None 表示不登记。
        """
        widget = source
        while widget is not None:
            if isinstance(widget, QAbstractScrollArea):
                for bar in (widget.horizontalScrollBar(), widget.verticalScrollBar()):
                    bar.valueChanged.connect(self._external_scroll)
                    self._scroll_bars.append(weakref.ref(bar))
            widget = widget.parentWidget()

    def _external_scroll(self, *_):
        """按当前策略响应菜单外部滚动。

        Args:
            *_: 滚动信号传入的值，不参与策略判断。
        """
        owner = self.owner()
        if self.stack and owner is not None and owner._close_on_scroll:
            self.release(restore=False)

    def dispose(self):
        """释放挂接、计时器与缓存窗口，允许重复调用。"""
        if self._disposed:
            return
        self.owner_ref = None
        self.release(restore=False, animated=False)
        self.close_preview()
        self._disposed = True
        app = live(self._app_ref)
        if app is not None and isValid(self):
            app.aboutToQuit.disconnect(self.dispose)
        if isValid(self._watch_timer):
            self._watch_timer.stop()
        for record in tuple(self.targets.values()):
            widget = live(record[0])
            if widget is not None:
                ContextMenuProvider._unclaim(widget, self)
                widget.destroyed.disconnect(record[1])
        for ref in tuple(self.watched.values()):
            widget = live(ref)
            if widget is not None and isValid(self):
                widget.removeEventFilter(self)
        self.targets.clear()
        self.watched.clear()
        for window in self.windows.values():
            if isValid(window):
                window.hide_immediately()
                window.deleteLater()
        self.windows.clear()
        if isValid(self.storage):
            self.storage.deleteLater()

    def belongs(self, widget, windows=None):
        """判断控件是否属于指定菜单层或内部浮层。

        Args:
            widget: 待判断的控件。
            windows: 目标菜单层；None 表示当前展开链。

        Returns:
            是否可沿控件或浮层来源关系回溯到目标菜单层。
        """
        windows = self.stack if windows is None else windows
        visited = set()
        while isinstance(widget, QWidget) and isValid(widget) and id(widget) not in visited:
            visited.add(id(widget))
            if any(
                isValid(window) and (widget is window or window.isAncestorOf(widget))
                for window in windows
            ):
                return True
            anchor = overlay_anchor(widget)
            widget = anchor if anchor is not None else widget.parentWidget()
        return False

    def _owned_overlays(self, windows):
        """查找指定菜单层持有的可见内部浮层。

        Args:
            windows: 需要检查的菜单窗口序列。

        Returns:
            属于这些菜单层的可见浮层列表。
        """
        return [
            widget
            for widget in QApplication.topLevelWidgets()
            if isValid(widget)
            and widget.isVisible()
            and widget not in self.windows.values()
            and self.belongs(widget, windows)
        ]

    def window_for(self, item):
        """查找持有指定菜单项的已展开窗口。

        Args:
            item: 目标菜单项。

        Returns:
            所在窗口；不在展开链中时返回 None。
        """
        return next((window for window in self.stack if item in window.view.items()), None)

    def cancel_pending(self):
        """取消悬停或滚动后的待展开任务。"""
        self._hover_timer.stop()
        self._pending = None

    def hover(self, item):
        """同步悬停高亮并安排子菜单或预览浮层展开。

        Args:
            item: 鼠标进入的菜单项。
        """
        window = self.window_for(item)
        if window is None or not item.isEnabled():
            return
        self.cancel_pending()
        self.close_preview()
        window.view.set_focus_item(item, ensure=False)
        depth = self.stack.index(window)
        if len(self.stack) > depth + 1 and self.stack[depth + 1].parent_item is item:
            return
        self.close_after(window, focus=False)
        if item.children():
            self._pending = (weakref.ref(item), weakref.ref(window), self._generation)
            self._hover_timer.start()
        elif item._preview is not None:
            self._preview_pending = (weakref.ref(item), weakref.ref(window), self._generation)
            self._preview_timer.start()

    def close_preview(self):
        """立即关闭当前预览浮层并取消待弹出任务。"""
        self._preview_timer.stop()
        self._preview_pending = None
        popup = self._preview_ref
        self._preview_ref = None
        if popup is not None and isValid(popup):
            popup.hide()
            popup.deleteLater()

    def _open_preview(self):
        """校验待弹出任务并显示悬停预览浮层。"""
        pending, self._preview_pending = self._preview_pending, None
        if pending is None:
            return
        window = live(pending[1])
        item = live(pending[0])
        if (
            window is None
            or item is None
            or window not in self.stack
            or pending[2] != self._generation
            or not item.isEnabled()
            or not item._hover
            or item._preview is None
        ):
            return
        owner = self.owner()
        if owner is None:
            return
        self.close_preview()
        popup = PreviewPopup(owner, item)
        row = window.row_rect(item)
        width, height = popup._content_size()
        rect, _ = child_rect(row, QSize(width, height), self.area, "right")
        popup.place(rect)
        host = live(self.host_ref)
        if host is not None:
            popup.winId()
            register_host(popup, self.source() or host, borrowed=True)
            handle = popup.windowHandle()
            if handle is not None and isValid(handle):
                handle.setTransientParent(host.windowHandle())
        popup.show()
        # 强引用持有：局部变量退出后浮层不能靠 Qt 父子关系存活。
        self._preview_ref = popup

    def _open_pending(self):
        """校验待展开任务并展开当前有效目标。"""
        pending, self._pending = self._pending, None
        if pending is not None:
            window = live(pending[1])
            if window not in self.stack or pending[2] != self._generation:
                return
            if pending[0] is None:
                # 在滚动稳定后重新命中鼠标下的菜单项。
                item = self._item_under_cursor(window)
                if item is not None:
                    for row in window.view.items():
                        row._hover = row is item
                        row._refresh_colors()
                    if item.isEnabled():
                        window.view.set_focus_item(item, ensure=False)
            else:
                item = live(pending[0])
            if (
                item is not None
                and window in self.stack
                and pending[2] == self._generation
                and item.isEnabled()
                and item._hover
            ):
                self.close_preview()
                self.open_child(item, keyboard=False)

    def _item_under_cursor(self, window):
        """命中滚动视口内鼠标所在的菜单项。

        Args:
            window: 需要重新判断悬停的菜单层。

        Returns:
            鼠标所在的可见菜单项；未命中或被浮层覆盖时返回 None。
        """
        pos = QCursor.pos()
        viewport = window.scroll.viewport()
        local = viewport.mapFromGlobal(pos)
        if not viewport.rect().contains(local):
            return None
        receiver = QApplication.widgetAt(pos)
        if receiver is None:
            # 全局命中不可用时，按视口内的可见控件判断。
            if any(
                overlay.rect().contains(overlay.mapFromGlobal(pos))
                for overlay in self._owned_overlays([window])
            ):
                return None
            receiver = viewport.childAt(local)
        if receiver is None:
            return None
        return next(
            (
                row
                for row in window.view.items()
                if row.isVisible() and (receiver is row or row.isAncestorOf(receiver))
            ),
            None,
        )

    def _child_size(self, item):
        """计算指定入口的子菜单主体尺寸。

        Args:
            item: 带子菜单的父项。

        Returns:
            应用当前宽高上限后的主体尺寸。
        """
        owner = self.owner()
        cfg = LISTBOX_SIZES[owner._size]
        entries = item.children()
        width = (
            max((entry.sizeHint().width() for entry in entries), default=0)
            + 2 * cfg["list_padding"]
        )
        height = sum(entry.sizeHint().height() for entry in entries)
        height += max(0, len(entries) - 1) * cfg["list_gap"] + 2 * cfg["list_padding"]
        return menu_size(owner, QSize(width, height), self.area)

    def child_placement(self, item):
        """读取已展开或待展开子菜单的实际位置。

        Args:
            item: 带子菜单的父项。

        Returns:
            子菜单全局主体矩形与实际展开方向。
        """
        opened = next((window for window in self.stack if window.parent_item is item), None)
        if opened is not None:
            return opened._body_global(), opened.side
        parent = self.window_for(item)
        row = (
            parent.row_rect(item)
            if parent is not None
            else QRect(item.mapToGlobal(QPoint()), item.size())
        )
        return self._position_child(parent, row, self._child_size(item))

    def _lateral_side(self, window):
        """获取向下一级延续的水平展开方向。

        Args:
            window: 父菜单窗口，允许为 None。

        Returns:
            left 或 right。
        """
        return window.side if window is not None and window.side in ("left", "right") else self.side

    def _position_child(self, parent, row, size):
        """按父层布局计算子菜单位置。

        Args:
            parent: 父菜单窗口。
            row: 父项可见区域的全局矩形。
            size: 子菜单主体尺寸。

        Returns:
            子菜单主体与展开方向。
        """
        if parent is not None and parent.view.horizontal:
            return anchored_rect(row, size, self.area, "down")
        return child_rect(row, size, self.area, self._lateral_side(parent))

    def refresh_arrows(self):
        """按各层实际展开方向更新子菜单箭头。"""
        for window in self.stack:
            for item in window.view.items():
                if item.children():
                    opened = next((w for w in self.stack if w.parent_item is item), None)
                    side = opened.side if opened is not None else self.child_placement(item)[1]
                    item.set_submenu_side(side)

    def open_child(self, item, *, keyboard=True):
        """展开子菜单并按需接管键盘焦点。

        Args:
            item: 需要展开的可用父项。
            keyboard: 是否将键盘焦点交给子菜单。
        """
        parent = self.window_for(item)
        if parent is None or not item.isEnabled() or not item.children():
            return
        self.cancel_pending()
        self.close_preview()
        depth = self.stack.index(parent)
        if len(self.stack) > depth + 1 and self.stack[depth + 1].parent_item is item:
            child = self.stack[depth + 1]
        else:
            self.close_after(parent, focus=False)
            if item not in self.windows:
                self.windows[item] = MenuWindow(self, item.children(), item)
            child = self.windows[item]
            child.set_passive(self.passive)
            child.set_topmost(self.topmost)
            child.configure(self.owner())
            rect, child.side = self.child_placement(item)
            child.place(rect)
            host = live(self.host_ref)
            self._bind_host(child, host)
            self.stack.append(child)
            child.present()
        if keyboard:
            items = child.view.enabled_items()
            child.view.set_focus_item(items[0] if items else None, keyboard=True)
        self.refresh_arrows()

    def close_after(self, window, *, focus=True, ensure=True):
        """收起指定层之后的全部后代菜单。

        Args:
            window: 需要保留的菜单层。
            focus: 是否在必要时把焦点退回当前层。
            ensure: 恢复焦点时是否滚动到原焦点项。
        """
        self.cancel_pending()
        if window not in self.stack:
            return
        index = self.stack.index(window) + 1
        descendants = self.stack[index:]
        overlays = self._owned_overlays(descendants)
        had_focus = self.belongs(QApplication.focusWidget(), descendants)
        self.stack = self.stack[:index]
        for overlay in overlays:
            overlay.close()
        for child in reversed(descendants):
            child.dismiss()
        if focus and had_focus:
            window.view.set_focus_item(window.view.focus_item(), keyboard=True, ensure=ensure)

    def close_last(self):
        """关闭最深一层，必要时结束整串会话。"""
        if len(self.stack) <= 1:
            self.release()
        else:
            child = self.stack[-1]
            parent = self.stack[-2]
            self.close_after(parent, focus=False)
            parent.view.set_focus_item(child.parent_item, keyboard=True)

    def scrolled(self, window, *, resume_hover=True):
        """收起滚动层的后代并按需恢复悬停判断。

        Args:
            window: 发生滚动的菜单层。
            resume_hover: 停止滚动后是否重新命中鼠标下的菜单项。
        """
        if window in self.stack:
            self.close_after(window, ensure=False)
            self.close_preview()
            if resume_hover:
                # 空目标表示等待计时结束后重新命中菜单项。
                # 每次滚动均替换任务并重置延迟。
                self._pending = (None, weakref.ref(window), self._generation)
                self._hover_timer.start()

    def reset_views(self):
        """重建根视图并释放缓存的子菜单窗口。"""
        self.cancel_pending()
        self.close_preview()
        root = self.windows.get(None)
        if root is not None and root in self.stack:
            self.close_after(root)
        for item, window in list(self.windows.items()):
            if item is not None:
                window.hide()
                window.deleteLater()
                del self.windows[item]
        if root is not None:
            root.view.set_entries(self.owner()._entries)

    def relayout(self):
        """按当前配置与可用区域重排展开的菜单链。"""
        if not self.stack:
            return
        owner = self.owner()
        root = self.stack[0]
        key = root.view.focus_key
        self._place_root(root, owner)
        items = root.view.enabled_items()
        fallback = items[0] if items and not self.passive else None
        item = next((it for it in items if it.key() == key), fallback)
        root.view.set_focus_item(item, ensure=False)
        for parent, window in pairwise(self.stack):
            window.configure(owner)
            row = parent.row_rect(window.parent_item)
            rect, window.side = self._position_child(
                parent, row, window.measured_size(owner, self.area)
            )
            window.place(rect)
        self.refresh_arrows()

    def _place_root(self, root, owner):
        """根据本次会话的锚点或矩形定位根层。

        Args:
            root: 根菜单窗口。
            owner: 提供尺寸和主题配置的控制器。
        """
        root.configure(owner)
        margin = root.layout().contentsMargins().left()
        self.area = popup_area_at(self.pos, live(self.host_ref), self.source(), (margin,) * 4)
        size = root.measured_size(owner, self.area)
        if self.anchor is not None:
            anchor = self.anchor
            gap = 6
            if self.topmost and anchor.bottom() < self.area.top():
                # macOS 托盘场景：图标整体在屏幕可用区上方的菜单栏里，
                # 锚矩形 below 候选会被 clamp 压到 area 顶，与图标之间
                # 撑出一条大空隙（阴影留白高度）。把锚底边贴到 area 顶
                # 并去掉额外 gap：阴影留白已是缓冲，菜单紧贴菜单栏下沿
                # 弹出（与原生 NSMenu 行为一致）。
                anchor = QRect(anchor.x(), self.area.top() - 1, anchor.width(), 2)
                gap = 0
            rect, _ = anchored_rect(
                anchor, size, self.area, self.anchor_side, centered=True, gap=gap
            )
        else:
            rect = root_rect(self.pos, size, self.area)
        root.place(rect)

    def _check_activation(self):
        # 在激活状态更新后判断是否结束菜单会话。
        """延后检查应用失活状态并按需结束会话。"""
        if self.stack and QApplication.applicationState() != Qt.ApplicationState.ApplicationActive:
            self.release(restore=False)

    def eventFilter(self, obj, event):
        """路由菜单触发、外部点击和滚动事件。

        Args:
            obj: 事件接收对象。
            event: Qt 事件。

        Returns:
            是否消费该事件，阻止其继续传递。
        """
        kind = event.type()
        if kind not in (
            QEvent.Type.ContextMenu,
            QEvent.Type.KeyPress,
            QEvent.Type.MouseButtonPress,
            QEvent.Type.MouseButtonRelease,
            QEvent.Type.ChildAdded,
            QEvent.Type.Move,
            QEvent.Type.Resize,
            QEvent.Type.Hide,
            QEvent.Type.Close,
            QEvent.Type.WindowStateChange,
            QEvent.Type.ApplicationDeactivate,
            QEvent.Type.Wheel,
            QEvent.Type.Scroll,
        ):
            return False
        if self._disposed:
            return False
        if kind == QEvent.Type.ApplicationDeactivate and self.stack:
            self._deactivate_timer.start(0)
            return False
        if not isinstance(obj, QWidget):
            return False
        if kind in (
            QEvent.Type.MouseButtonPress,
            QEvent.Type.MouseButtonRelease,
            QEvent.Type.KeyPress,
        ):
            self.selection.observe(obj, event)
        if kind in (QEvent.Type.ContextMenu, QEvent.Type.KeyPress):
            target = self._target_for(obj)
            owner = self.owner()
            if target is not None and owner is not None and owner._trigger_on_context_menu:
                keyboard = kind == QEvent.Type.KeyPress and (
                    event.key() == Qt.Key.Key_Menu
                    or (
                        event.key() == Qt.Key.Key_F10
                        and event.modifiers() & Qt.KeyboardModifier.ShiftModifier
                    )
                )
                if kind == QEvent.Type.ContextMenu or keyboard:
                    if owner._is_disabled:
                        event.accept()
                        return True
                    keyboard = keyboard or event.reason() == event.Reason.Keyboard
                    if (
                        keyboard
                        and self.stack
                        and self.source() is target
                        and self._keyboard_generation == self._generation
                        and (kind == QEvent.Type.ContextMenu or event.isAutoRepeat())
                    ):
                        return True
                    pos = self.keyboard_pos(target) if keyboard else event.globalPos()
                    self.popup(pos, target)
                    if keyboard:
                        self._keyboard_generation = self._generation
                        if self.passive and self.stack:
                            view = self.stack[0].view
                            items = view.enabled_items()
                            view.set_focus_item(items[0] if items else None)
                    event.accept()
                    return True
        if kind == QEvent.Type.ChildAdded and id(obj) in self.watched:
            self._watch_timer.start(0)
        if not self.stack:
            return False
        if kind == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
            overlays = self._owned_overlays(self.stack)
            if overlays:
                active = QApplication.activePopupWidget() or QApplication.activeWindow()
                (active if active in overlays else overlays[-1]).close()
                event.accept()
                return True
            if self.passive:
                return self.handle_key(self.stack[-1], event)
        if (
            self.passive
            and kind == QEvent.Type.KeyPress
            and self._keyboard_generation == self._generation
            and event.modifiers() == Qt.KeyboardModifier.NoModifier
        ):
            return self.handle_key(self.stack[-1], event)
        if kind == QEvent.Type.Wheel and not self._forwarding_wheel:
            pos = event.globalPosition().toPoint()
            for window in reversed(self.stack):
                if window._body_global().contains(pos):
                    for row in window.view.items():
                        if row.isVisible() and row.rect().contains(row.mapFromGlobal(pos)):
                            if row.scroll_wheel(event, obj):
                                self.scrolled(window)
                                return True
                            if not row.control_handles_wheel(obj) and window.scroll_row(event):
                                return True
                            viewport = window.scroll.viewport()
                            if obj is not viewport and not row.control_handles_wheel(obj):
                                forwarded = QWheelEvent(
                                    QPointF(viewport.mapFromGlobal(pos)),
                                    event.globalPosition(),
                                    event.pixelDelta(),
                                    event.angleDelta(),
                                    event.buttons(),
                                    event.modifiers(),
                                    event.phase(),
                                    event.inverted(),
                                )
                                self._forwarding_wheel = True
                                try:
                                    QApplication.sendEvent(viewport, forwarded)
                                finally:
                                    self._forwarding_wheel = False
                                event.setAccepted(forwarded.isAccepted())
                                return True
                            break
                    else:
                        # 工具条的内边距和菜单项之间也响应横向滚动。
                        if window.scroll_row(event):
                            return True
                    break
        if kind in (QEvent.Type.Wheel, QEvent.Type.Scroll) and not self.belongs(obj):
            self._external_scroll()
        if obj is live(self.host_ref) and kind in (
            QEvent.Type.Move,
            QEvent.Type.Resize,
            QEvent.Type.Hide,
            QEvent.Type.Close,
            QEvent.Type.WindowStateChange,
        ):
            self.release(restore=False, animated=kind not in (QEvent.Type.Hide, QEvent.Type.Close))
        elif kind == QEvent.Type.MouseButtonPress:
            pos = event.globalPosition().toPoint()
            if not self.belongs(obj) and not any(
                window._body_global().contains(pos) for window in self.stack
            ):
                self.release(restore=False)
        return False
