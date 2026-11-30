"""将 Qt 标准文本动作交给公开 ContextMenu 展示。"""

from __future__ import annotations

import weakref

from PySide6.QtCore import QObject, Qt
from PySide6.QtGui import QAction, QKeySequence, QTextDocument
from PySide6.QtGui import Qt as GuiQt
from PySide6.QtWidgets import QApplication, QLabel, QMenu
from shiboken6 import isValid

_LABELS = {
    "edit-undo": "撤销",
    "edit-redo": "重做",
    "edit-cut": "剪切",
    "edit-copy": "复制",
    "edit-paste": "粘贴",
    "edit-delete": "删除",
    "select-all": "全选",
}


class TextContextMenu(QObject):
    """持有一次标准文本菜单的动作与来源弱引用。"""

    def __init__(self, parent, *, options=None):
        """按需构造统一菜单，保持包入口的延迟加载。

        Args:
            parent: 应用级菜单路由器。
            options: 已校验的全局菜单选项。
        """
        super().__init__(parent)
        from .components import ContextMenu

        self.menu = ContextMenu(parent=self, **(options or {}))
        self.menu.action.connect(self._trigger)
        self.menu.closed.connect(self._clear_actions)
        self._source = None
        self._native = None
        self._actions = {}

    def popup(self, source, pos):
        """重新获取动作状态并在指定位置弹出菜单。

        Args:
            source: 实际编辑器或可选择的 QLabel。
            pos: 菜单的全局坐标。
        """
        self.close()
        self._clear_actions()
        self._source = weakref.ref(source)
        if isinstance(source, QLabel):
            self._native = self._label_menu(source)
        elif hasattr(source, "viewport"):
            self._native = source.createStandardContextMenu(source.viewport().mapFromGlobal(pos))
        else:
            self._native = source.createStandardContextMenu()
        entries = self._entries(self._native.actions())
        if entries:
            self.menu.set_items(entries)
            self.menu.popup(pos, source=source)
        else:
            self._clear_actions()

    def _entries(self, actions):
        """保留动作分割、状态、快捷键和子菜单。

        Args:
            actions: Qt 原始动作序列。

        Returns:
            ContextMenu 接受的菜单项字典列表。
        """
        actions = list(actions)
        order = {"edit-copy": 0, "edit-paste": 1, "edit-cut": 2}
        positions = [i for i, action in enumerate(actions) if action.objectName() in order]
        editing = sorted(
            (actions[i] for i in positions), key=lambda action: order[action.objectName()]
        )
        for index, action in zip(positions, editing, strict=True):
            actions[index] = action
        entries = []
        for action in actions:
            if not action.isVisible():
                continue
            if action.isSeparator():
                if entries:
                    entries[-1]["show_divider"] = True
                continue
            key = action.objectName() or f"action-{len(self._actions)}"
            if key in self._actions:
                key = f"{key}-{len(self._actions)}"
            self._actions[key] = action
            title, _, shortcut = action.text().partition("\t")
            title = _LABELS.get(
                action.objectName(), title.replace("&&", "\0").replace("&", "").replace("\0", "&")
            )
            entry = {"key": key, "content": title, "is_disabled": not action.isEnabled()}
            shortcut = shortcut or action.shortcut().toString(
                QKeySequence.SequenceFormat.NativeText
            )
            if not shortcut and action.objectName() == "edit-delete":
                shortcut = "Delete"
            if shortcut:
                entry["shortcut"] = shortcut
            if action.menu() is not None:
                entry["children"] = self._entries(action.menu().actions())
            entries.append(entry)
        if entries:
            entries[-1].pop("show_divider", None)
        return entries

    def _label_menu(self, source):
        """为可选择标签补充复制与全选动作。

        Args:
            source: 当前 QLabel。

        Returns:
            只持有动作、不会显示的 QMenu。
        """
        menu = QMenu()
        for key, label, shortcut, callback, enabled in (
            (
                "edit-copy",
                "复制",
                QKeySequence.StandardKey.Copy,
                self._copy_label,
                source.hasSelectedText(),
            ),
            (
                "select-all",
                "全选",
                QKeySequence.StandardKey.SelectAll,
                self._select_label,
                bool(source.text()),
            ),
        ):
            action = QAction(label, menu)
            action.setObjectName(key)
            action.setShortcut(QKeySequence(shortcut))
            action.setEnabled(enabled)
            action.triggered.connect(callback)
            menu.addAction(action)
        return menu

    def _live_source(self):
        """读取尚未销毁的本次来源控件。

        Returns:
            有效控件，或 None。
        """
        source = self._source() if self._source is not None else None
        return source if source is not None and isValid(source) else None

    def _copy_label(self):
        """将标签选区的纯文本写入剪贴板。"""
        source = self._live_source()
        if source is not None:
            QApplication.clipboard().setText(source.selectedText())

    def _select_label(self):
        """按 Qt 的 UTF-16 长度选中标签全部文字。"""
        source = self._live_source()
        if source is None:
            return
        text = source.text()
        rich = source.textFormat() == Qt.TextFormat.RichText or (
            source.textFormat() == Qt.TextFormat.AutoText and GuiQt.mightBeRichText(text)
        )
        if rich:
            document = QTextDocument()
            document.setHtml(text)
            length = document.characterCount() - 1
        else:
            length = len(text.encode("utf-16-le")) // 2
        source.setSelection(0, length)

    def _trigger(self, key):
        """通过 Qt 动作执行原控件的编辑操作。

        Args:
            key: 被激活菜单项的键。
        """
        action = self._actions.get(key)
        if self._live_source() is not None and action is not None and isValid(action):
            action.trigger()

    def _clear_actions(self):
        """释放隐藏动作容器并清除会话来源。"""
        self._actions.clear()
        self._source = None
        if self._native is not None:
            if isValid(self._native):
                self._native.deleteLater()
            self._native = None

    def is_open(self, source):
        """判断指定控件是否已经打开当前菜单。

        Args:
            source: 本次触发控件。

        Returns:
            是否为同一控件的重复键盘菜单事件。
        """
        return self.menu.is_open() and self._live_source() is source

    def owns_source(self, source):
        """判断菜单是否借用了指定文本控件。

        Args:
            source: 待判断的文本控件。

        Returns:
            是否为当前会话来源，包括弹出过程。
        """
        return self._live_source() is source

    def close(self):
        """关闭自动菜单并保留控制器以供复用。"""
        self.menu.close()

    def dispose(self):
        """结束会话并安排释放控制器与所有菜单窗口。"""
        self.close()
        self._clear_actions()
        self.menu.deleteLater()
