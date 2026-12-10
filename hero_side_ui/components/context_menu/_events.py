"""路由菜单会话的 Qt 输入和窗口事件。"""

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication, QWidget

from ._data import live


class MenuEvents:
    """处理触发、滚动和会话外部事件。"""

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
            source = self.source()
            if (
                self.keep_source_open
                and source is not None
                and (obj is source or source.isAncestorOf(obj))
            ):
                return False
            if not self.belongs(obj) and not any(
                window._body_global().contains(pos) for window in self.stack
            ):
                self.release(restore=False)
        return False
