"""处理可见节点的键盘导航、选择与右键菜单。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence


class TreeNavigation:
    """沿可见树序移动焦点，并在层级内处理导航键。"""

    def _row_clicked(self, key, modifiers):
        """鼠标行点击按当前修饰键处理替换或范围选择。"""
        additive = bool(modifiers & Qt.KeyboardModifier.ControlModifier)
        self._request_selection(
            key,
            toggle=self._selection_mode == "multiple"
            and (additive or self._selection_behavior == "toggle"),
            range_select=bool(modifiers & Qt.KeyboardModifier.ShiftModifier),
            additive=additive,
        )

    def _row_focused(self, key):
        """更新唯一的 Tab 入口并滚动到获得焦点的行。"""
        if not self._syncing and key in self._visible:
            self._set_tab_entry(key)
            self.scroll_to_item(key, animate=False)

    def _activate(self, key):
        """激活叶子节点或切换父节点展开。"""
        if self._model.nodes[key].is_disabled:
            return
        if key in self._model.branches:
            self._request_expand(key)
        else:
            self.action.emit(key)

    def _navigate(self, key, event):
        """处理方向键、激活键、菜单键和标题前缀。"""
        command = event.key()
        modifiers = event.modifiers()
        shift = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)
        rtl = self.isRightToLeft()
        enter_branch = Qt.Key.Key_Left if rtl else Qt.Key.Key_Right
        leave_branch = Qt.Key.Key_Right if rtl else Qt.Key.Key_Left
        if command in (Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_Home, Qt.Key.Key_End):
            available = self._focusable_keys()
            if not available or key not in available:
                return True
            current = available.index(key)
            if command in (Qt.Key.Key_Home, Qt.Key.Key_End):
                index = 0 if command == Qt.Key.Key_Home else len(available) - 1
            else:
                step = 1 if command == Qt.Key.Key_Down else -1
                index = max(0, min(current + step, len(available) - 1))
            target = available[index]
            self.focus_item(target, reveal=False)
            if shift and self._selection_mode == "multiple":
                if self._selection_anchor not in self._visible:
                    self._selection_anchor = key
                self._request_selection(target, range_select=True)
            return True
        if command == enter_branch:
            if key in self._states["expanded"]:
                for child in self._model.children[key]:
                    if self.focus_item(child, reveal=False):
                        break
            else:
                self._request_expand(key, True)
            return True
        if command == leave_branch:
            if key in self._states["expanded"]:
                self._request_expand(key, False)
            else:
                for parent in self._model.ancestors(key):
                    if self.focus_item(parent, reveal=False):
                        break
            return True
        if command in (Qt.Key.Key_Enter, Qt.Key.Key_Return):
            if not event.isAutoRepeat():
                self._activate(key)
            return True
        if command == Qt.Key.Key_Space:
            if not event.isAutoRepeat():
                if self._show_checkboxes:
                    self._request_check(key, use_selection=True)
                else:
                    self._request_selection(key, toggle=True, range_select=shift)
            return True
        if command == Qt.Key.Key_Menu or (command == Qt.Key.Key_F10 and shift):
            if not event.isAutoRepeat():
                self._keyboard_context(key)
            return True
        if event.matches(QKeySequence.StandardKey.SelectAll) and self._selection_mode == "multiple":
            self._propose(
                "selected",
                self._states["selected"] | {key for key in self._visible if self._selectable(key)},
            )
            return True
        if modifiers & (
            Qt.KeyboardModifier.ControlModifier
            | Qt.KeyboardModifier.AltModifier
            | Qt.KeyboardModifier.MetaModifier
        ):
            return False
        typed = event.text()
        return bool(typed and typed.isprintable() and self._typeahead(key, typed))

    def _typeahead(self, key, typed):
        """按首字母或连续输入定位到下一匹配行。"""
        available = self._focusable_keys()
        if key not in available:
            return False
        fresh = not self._type_clock.isValid() or self._type_clock.elapsed() > 800
        typed = typed.casefold()
        previous = "" if fresh else self._type_buffer
        repeating = previous == typed
        self._type_buffer = typed if repeating else previous + typed
        self._type_clock.start()
        index = available.index(key)
        order = (
            available[index + 1 :] + available[: index + 1]
            if fresh or repeating
            else available[index:] + available[:index]
        )
        for candidate in order:
            if self._model.nodes[candidate].title.casefold().startswith(self._type_buffer):
                self.focus_item(candidate, reveal=False)
                break
        return True

    def _keyboard_context(self, key):
        """从当前行中心发出键盘菜单请求。"""
        row = self._views[key].row
        self._request_context(key, row.mapToGlobal(row.rect().center()))

    def _context_event(self, key, event):
        """将鼠标或系统键盘请求统一为节点键和全局位置。"""
        if event.reason() == event.Reason.Keyboard:
            self._keyboard_context(key)
        else:
            self._request_context(key, event.globalPos())
        return True

    def _request_context(self, key, position):
        """保留已选组，右键未选项时切换目标。"""
        if self._model.nodes[key].is_disabled:
            self._show_default_context_menu(None, position)
            return
        self.focus_item(key, reveal=False)
        if key not in self._states["selected"]:
            self._request_selection(key)
        if key in self._visible:
            self.context_menu_requested.emit(key, position)
            self._show_default_context_menu(key, position)
