"""处理竖排菜单和横排工具条的键盘导航。"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication


class MenuNavigation:
    """为菜单链提供方向键、激活和逐层返回。"""

    def handle_key(self, window, event):
        """在当前菜单层处理导航按键。

        Args:
            window: 接收导航按键的菜单窗口。
            event: Qt 键盘事件。

        Returns:
            事件已被接受时为 True。
        """
        if window not in self.stack:
            return False
        key = event.key()
        view = window.view
        self.cancel_pending()
        if key == Qt.Key.Key_Escape:
            self.close_last()
        elif key in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab):
            if self.passive:
                return False
            view.tab(
                key != Qt.Key.Key_Backtab
                and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier
            )
        elif not self.passive and QApplication.focusWidget() not in (view, window):
            return False
        elif key in (Qt.Key.Key_Home, Qt.Key.Key_End):
            items = view.enabled_items()
            if items:
                view.set_focus_item(items[0 if key == Qt.Key.Key_Home else -1], keyboard=True)
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            item = view.focus_item()
            if item is not None:
                self.owner()._activate(item.key())
        elif view.horizontal:
            if key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
                forward = key == Qt.Key.Key_Right
                if view.layoutDirection() == Qt.LayoutDirection.RightToLeft:
                    forward = not forward
                view.move_focus(1 if forward else -1)
            elif key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
                item = view.focus_item()
                if item is not None:
                    self.open_child(item)
            else:
                return False
        elif key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            view.move_focus(1 if key == Qt.Key.Key_Down else -1)
        elif key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            item = view.focus_item()
            direction = "right" if key == Qt.Key.Key_Right else "left"
            if item is not None and item.children() and self.child_placement(item)[1] == direction:
                self.open_child(item)
            elif window.side is not None and direction != self._lateral_side(window):
                while self.stack and self.stack[-1] is not window:
                    self.close_last()
                self.close_last()
            elif window.side is None:
                self.owner().root_navigation_requested.emit(1 if direction == "right" else -1)
        else:
            return False
        event.accept()
        return True
