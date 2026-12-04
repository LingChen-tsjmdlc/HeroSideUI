"""在文本选择手势完成后触发同一条菜单链。"""

import weakref

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QApplication

from ._data import live
from ._selection_rect import TEXT_SURFACES, selected_range, selection_rect

_SELECTION_KEYS = frozenset(
    (
        Qt.Key.Key_Left,
        Qt.Key.Key_Right,
        Qt.Key.Key_Up,
        Qt.Key.Key_Down,
        Qt.Key.Key_Home,
        Qt.Key.Key_End,
        Qt.Key.Key_PageUp,
        Qt.Key.Key_PageDown,
    )
)


class SelectionTrigger(QObject):
    """跟踪选区触发和自动菜单的有效期。"""

    def __init__(self, chain):
        """创建选区去抖和会话监听。

        Args:
            chain: 管理菜单会话的菜单链。
        """
        super().__init__(chain)
        self._chain_ref = weakref.ref(chain)
        self._pending = self._active = None
        self._timer = QTimer(self, singleShot=True)
        self._timer.timeout.connect(self._open)
        self._watch = QTimer(self, interval=50)
        self._watch.timeout.connect(self._check)

    def observe(self, widget, event):
        """记录结束的指针选择或键盘选择，等控件先处理事件。

        Args:
            widget: 收到事件的控件或文本视口。
            event: 当前指针或键盘事件。
        """
        chain = live(self._chain_ref)
        owner = chain.owner() if chain is not None else None
        if owner is None or not owner._trigger_on_selection or owner._is_disabled:
            return
        kind = event.type()
        if kind == QEvent.Type.MouseButtonPress:
            self.cancel_pending()
            return
        if kind == QEvent.Type.MouseButtonRelease:
            if event.button() != Qt.MouseButton.LeftButton:
                return
            delay = 0
        elif event.matches(QKeySequence.StandardKey.SelectAll) or (
            event.key() in _SELECTION_KEYS and event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        ):
            delay = 120
        else:
            self.cancel_pending()
            return
        target = chain._target_for(widget)
        if target is None:
            return
        while not isinstance(widget, TEXT_SURFACES):
            if widget is target:
                return
            widget = widget.parentWidget()
        self._pending = weakref.ref(widget)
        self._timer.start(delay)

    def cancel_pending(self):
        """取消尚未弹出的选区任务。"""
        self._timer.stop()
        self._pending = None

    def stop(self):
        """清除选区触发及其会话监听。"""
        self.cancel_pending()
        self._watch.stop()
        self._active = None

    def disable(self):
        """取消待弹任务，并关闭由选区自动打开的会话。"""
        self.cancel_pending()
        chain = live(self._chain_ref)
        if chain is not None and self._active is not None:
            chain.release()

    @staticmethod
    def _focused(widget):
        """判断焦点是否仍在文本控件内。

        Args:
            widget: 待检查的文本控件。

        Returns:
            文本控件或其后代持有焦点时为 True。
        """
        focus = QApplication.focusWidget()
        return focus is not None and (focus is widget or widget.isAncestorOf(focus))

    def _open(self):
        """读取已稳定的选区，更新当前锚点或开启新会话。"""
        source = live(self._pending)
        self._pending = None
        chain = live(self._chain_ref)
        if (
            source is None
            or chain is None
            or chain._target_for(source) is None
            or not source.isVisible()
            or not source.isEnabled()
            or not self._focused(source)
        ):
            return
        bounds = selected_range(source)
        if bounds is None:
            self._check()
            return
        anchor = selection_rect(source, bounds)
        if anchor.isEmpty():
            return
        if source is live(self._active):
            chain.anchor = anchor
            chain.pos = anchor.center()
            chain.relayout()
            return
        chain.popup(anchor.center(), source, anchor=anchor)
        if chain.source() is source and chain.stack and chain.anchor == anchor:
            self._active = weakref.ref(source)
            self._watch.start()

    def _check(self):
        """选区清空或编辑器失去焦点时收起工具条。"""
        if self._active is None:
            return
        source = live(self._active)
        if source is not None and source.isVisible() and source.isEnabled():
            if self._focused(source) and selected_range(source) is not None:
                return
        chain = live(self._chain_ref)
        if chain is not None:
            chain.release(restore=False)
