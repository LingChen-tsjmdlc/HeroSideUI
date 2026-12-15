"""为长树的简单节点维护可见行与滚动占位。"""

from bisect import bisect_right

from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QWidget

from ...themes import LISTBOX_SIZES
from ._row import TreeBranch
from ._virtual_animation import TreeVirtualAnimation


class TreeVirtual(TreeVirtualAnimation):
    """将逻辑展开顺序与实际行控件分离。"""

    def _use_virtual(self, model):
        """判断节点是否可以使用统一行高的视口路径。

        Args:
            model: 当前或即将应用的节点模型。

        Returns:
            长树中所有节点都具有简单内容时返回 True。
        """
        return len(model.nodes) >= 300 and all(
            not (
                node.description
                or node.icon
                or node.start_content
                or node.end_content
                or node.empty_item is not None
                or any(character in node.title for character in "<>&\n\r\t")
            )
            for node in model.nodes.values()
        )

    def _clear_virtual(self):
        """移除虚拟行和占位，准备重新装配或恢复分支动画。"""
        for branch in self._views.values():
            self._column.removeWidget(branch)
            branch.hide()
            branch.deleteLater()
        self._views = {}
        for spacer in self._virtual_spacers:
            self._column.removeWidget(spacer)
            spacer.deleteLater()
        self._virtual_spacers = []
        self._virtual_tree = False

    def _sync_virtual_tree(self, *, previous_focus=False, old_path=()):
        """刷新逻辑可见顺序、可见行和导航入口。

        Args:
            previous_focus: 更新前焦点是否处于树内。
            old_path: 更新前焦点节点的祖先键。
        """
        self._visible = self._model.visible(self._states["expanded"])
        self._virtual_offsets = None
        self._empty.setVisible(not self._visible)
        available = self._focusable_keys()
        target = self._tab_key
        if target not in available:
            path = old_path or tuple(self._model.ancestors(target))
            target = next((key for key in path if key in available), None)
            if target is None:
                target = next((key for key in available if key in self._states["selected"]), None)
            if target is None and available:
                target = available[0]
        self._virtual_tree = True
        self._tab_key = target
        self._syncing = True
        try:
            self._sync_virtual_window()
            self._set_tab_entry(target)
            if previous_focus and target is not None:
                self._ensure_virtual_key(target)
                self._views[target].row.setFocus(Qt.FocusReason.OtherFocusReason)
        finally:
            self._syncing = False
        self._column.activate()
        self.updateGeometry()

    def _sync_virtual_window(self, _value=None):
        """保留重叠行，仅创建进入视口及缓冲区的节点。

        Args:
            _value: 滚动条位置通知，位置从滚动条读取。
        """
        if not self._virtual_tree or self._virtual_updating:
            return
        if self._virtual_transition is not None:
            self._sync_transition_window()
            return
        self._virtual_updating = True
        try:
            self._fill_virtual_window()
        finally:
            self._virtual_updating = False

    def _fill_virtual_window(self):
        """同步行顺序和上下占位，保持总滚动高度。"""
        cfg = LISTBOX_SIZES[self._appearance["size"]]
        if not self._virtual_spacers:
            self._virtual_spacers = [QWidget(self._host), QWidget(self._host)]
            for spacer in self._virtual_spacers:
                spacer.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                self._column.addWidget(spacer)
        top, bottom = self._virtual_spacers
        if self._virtual_offsets is None:
            self._virtual_window = None
            heights = {}
            for key in self._visible:
                kind = key in self._model.branches
                if kind not in heights:
                    branch = self._views.get(key)
                    if branch is None:
                        branch = TreeBranch(
                            self, self._model.nodes[key], self._model.depths[key], self._host
                        )
                        self._views[key] = branch
                    heights[kind] = branch.row.sizeHint().height() + cfg["list_gap"]
            self._virtual_offsets = [0]
            for key in self._visible:
                self._virtual_offsets.append(
                    self._virtual_offsets[-1] + heights[key in self._model.branches]
                )
            self._virtual_step = max(1, min(heights.values(), default=1))
        bar = self._scroll.verticalScrollBar()
        first = max(0, bisect_right(self._virtual_offsets, bar.value() - cfg["list_padding"]) - 5)
        first = min(first, max(0, len(self._visible) - 1))
        count = self._scroll.viewport().height() // self._virtual_step + 9
        window = (first, count, self._tab_key, self._host.width())
        if window == getattr(self, "_virtual_window", None):
            return
        self._virtual_window = window
        keys = self._visible[first : first + count]
        retained = {key: self._views[key] for key in keys if key in self._views}
        focused = self._tab_key if self._tab_key in self._views else None
        if focused is not None and focused not in retained and focused in self._visible:
            retained[focused] = self._views[focused]
            self._column.removeWidget(retained[focused])
            retained[focused].move(
                self._column.contentsMargins().left(),
                cfg["list_padding"] + self._virtual_offsets[self._visible.index(focused)],
            )
        recycled = []
        for key, branch in self._views.items():
            if key in retained:
                continue
            self._column.removeWidget(branch)
            recycled.append(branch)
        self._views = retained
        for index, key in enumerate(keys):
            branch = self._views.get(key)
            if branch is None:
                node = self._model.nodes[key]
                has_disclosure = key in self._model.branches
                branch = next(
                    (
                        candidate
                        for candidate in recycled
                        if (candidate.row.disclosure is not None) == has_disclosure
                    ),
                    None,
                )
                if branch is None:
                    branch = TreeBranch(self, node, self._model.depths[key], self._host)
                else:
                    recycled.remove(branch)
                    row = branch.row
                    row.node = node
                    row.depth = self._model.depths[key]
                    row.set_key(key)
                    row.set_title(node.title)
                    row.setAccessibleName(node.title)
                    row.set_disabled(node.is_disabled)
                    if row.checkbox is not None:
                        row.checkbox.setAccessibleName(f"勾选 {node.title}")
                    row.refresh_style()
                self._views[key] = branch
            branch.row.sync_state()
            branch.row.setFocusPolicy(
                Qt.FocusPolicy.StrongFocus if key == self._tab_key else Qt.FocusPolicy.ClickFocus
            )
            if self._column.indexOf(branch) != index + 2:
                self._column.insertWidget(index + 2, branch)
            branch.show()
        for branch in recycled:
            branch.hide()
            branch.deleteLater()
        self._column.removeWidget(bottom)
        self._column.addWidget(bottom)
        remaining = len(self._visible) - first - len(keys)
        top.setFixedHeight(max(0, self._virtual_offsets[first] - cfg["list_gap"]))
        bottom.setFixedHeight(
            max(
                0,
                self._virtual_offsets[-1]
                - self._virtual_offsets[first + len(keys)]
                - cfg["list_gap"],
            )
        )
        top.setVisible(first > 0)
        bottom.setVisible(remaining > 0)

    def _ensure_virtual_key(self, key):
        """滚入逻辑节点并确保对应行已物化。

        Args:
            key: 当前逻辑可见顺序中的节点键。
        """
        index = self._visible.index(key)
        bar = self._scroll.verticalScrollBar()
        cfg = LISTBOX_SIZES[self._appearance["size"]]
        y = cfg["list_padding"] + self._virtual_offsets[index]
        row_height = (
            self._virtual_offsets[index + 1] - self._virtual_offsets[index] - cfg["list_gap"]
        )
        height = self._scroll.viewport().height()
        bar.setValue(min(y, max(bar.value(), y + row_height - height)))
        self._sync_virtual_window()

    def eventFilter(self, obj, event):
        """视口尺寸变化时同步行数。

        Args:
            obj: 事件来源对象。
            event: Qt 事件。

        Returns:
            基类过滤事件的结果。
        """
        if obj is self._scroll.viewport() and event.type() == QEvent.Type.Resize:
            self._sync_virtual_window()
        return super().eventFilter(obj, event)
