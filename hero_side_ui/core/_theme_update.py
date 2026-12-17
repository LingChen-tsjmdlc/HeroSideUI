"""在滚动视口外分批应用主题，并在可见前同步。"""

import weakref
from time import perf_counter

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtWidgets import QAbstractScrollArea, QWidget
from shiboken6 import isValid


class DeferredThemeUpdates(QObject):
    """只延后滚动视口外的样式写入，保留最新主题。"""

    def __init__(self, provider):
        """创建弱引用队列与分批定时器。

        Args:
            provider: 所属主题管理器。
        """
        super().__init__(provider)
        self._provider = weakref.ref(provider)
        self._pending = weakref.WeakSet()
        self._watched = weakref.WeakSet()
        self._viewports = weakref.WeakSet()
        self._syncing = False
        self._broadcasting = False
        self._broadcast_depth = 0
        self._containers = {}
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(1)
        self._timer.timeout.connect(self._apply_batch)

    def defer(self, widget):
        """把完全位于滚动视口外的组件放入队列。

        Args:
            widget: 本轮需要更新的组件。

        Returns:
            是否已延后该组件。
        """
        if not isinstance(widget, QWidget):
            return False
        visible_parent = widget
        while visible_parent is not None and not visible_parent.isVisible():
            visible_parent = visible_parent.parentWidget()
        if visible_parent is None or not visible_parent.visibleRegion().isEmpty():
            return False
        container = self._scroll_container(widget)
        if container is not None:
            viewport, content = container
            if viewport not in self._viewports:
                self._viewports.add(viewport)
                self._watch(viewport)
            if content not in self._viewports:
                self._viewports.add(content)
                self._watch(content)
            self._watch(widget)
            self._pending.add(widget)
            if not self._broadcasting and not self._timer.isActive():
                self._timer.start()
            return True
        return False

    def _scroll_container(self, widget):
        """本次广播复用祖先链，返回滚动视口与内容控件。

        Args:
            widget: 查询滚动宿主的组件。

        Returns:
            视口与内容控件的元组，未处于滚动容器时为 None。
        """
        current = widget
        path = []
        while current is not None:
            if current in self._containers:
                result = self._containers[current]
                break
            path.append(current)
            parent = current.parentWidget()
            if parent is not None and isinstance(parent.parentWidget(), QAbstractScrollArea):
                area = parent.parentWidget()
                if parent is area.viewport():
                    result = (parent, current)
                    break
            current = parent
        else:
            result = None
        if self._broadcasting:
            for ancestor in path:
                self._containers[ancestor] = result
        return result

    def begin(self):
        """主题同步广播期间暂停视口外队列。"""
        self._timer.stop()
        self._broadcast_depth += 1
        self._broadcasting = True
        self._containers = {}

    def end(self):
        """广播结束后恢复视口外分批更新。"""
        self._broadcast_depth -= 1
        if self._broadcast_depth:
            return
        self._broadcasting = False
        self._containers.clear()
        if self._pending:
            self._timer.start(16)

    def _watch(self, widget):
        """为组件或视口安装一次事件过滤器。

        Args:
            widget: 需监听的控件。
        """
        if widget not in self._watched:
            widget.installEventFilter(self)
            self._watched.add(widget)

    def discard(self, widget):
        """显式主题或同步完成时取消排队。

        Args:
            widget: 已同步或已注销的组件。
        """
        self._pending.discard(widget)
        if widget in self._watched and widget not in self._viewports:
            if isValid(widget):
                widget.removeEventFilter(self)
            self._watched.discard(widget)
        if not self._pending:
            self._timer.stop()
            self._unwatch()

    def _apply(self, widget):
        """通过原注册表应用最新主题并取消排队。

        Args:
            widget: 待更新组件。
        """
        provider = self._provider()
        self.discard(widget)
        if provider is not None and isValid(widget) and provider.is_registered(widget):
            provider._widgets.broadcast_to(
                widget, lambda w: provider._push_theme_to_widget(w, provider.current_theme)
            )

    def sync_visible(self):
        """滚动或尺寸变化后，在下一次绘制前同步新可见组件。"""
        if self._syncing or not self._pending:
            return
        self._syncing = True
        try:
            for widget in list(self._pending):
                if not isValid(widget):
                    self.discard(widget)
                elif widget.isVisible() and not widget.visibleRegion().isEmpty():
                    self._apply(widget)
        finally:
            self._syncing = False

    def _apply_batch(self):
        """每批以四毫秒为预算推进队列，余项留到下一轮。"""
        self._timer.stop()
        deadline = perf_counter() + 0.004
        for widget in list(self._pending):
            if widget in self._pending:
                self._apply(widget)
            if perf_counter() >= deadline:
                break
        if self._pending:
            self._timer.start(0)
        else:
            self._unwatch()

    def eventFilter(self, watched, event):
        """在显示、绘制和视口几何变化前补齐主题。

        Args:
            watched: 接收事件的组件或视口。
            event: Qt 事件。

        Returns:
            False，继续正常处理事件。
        """
        kind = event.type()
        if kind in (QEvent.Type.Show, QEvent.Type.Paint):
            if watched in self._pending:
                self._apply(watched)
        elif kind in (QEvent.Type.Move, QEvent.Type.Resize, QEvent.Type.ParentChange):
            if watched in self._pending:
                if watched.isVisible() and not watched.visibleRegion().isEmpty():
                    self._apply(watched)
            else:
                self.sync_visible()
        return False

    def clear(self):
        """停止队列并卸载事件过滤器。"""
        self._timer.stop()
        self._pending.clear()
        self._unwatch()

    def _unwatch(self):
        """队列清空后释放全部组件与视口监听。"""
        for widget in list(self._watched):
            if isValid(widget):
                widget.removeEventFilter(self)
        self._watched.clear()
        self._viewports.clear()
