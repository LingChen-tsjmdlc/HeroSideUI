"""按逻辑子树高度播放分支过渡，持续限制实际创建的行数。"""

from PySide6.QtCore import QEasingCurve, Qt, QVariantAnimation
from PySide6.QtWidgets import QWidget

from ...themes import LISTBOX_SIZES
from ._row import TreeBranch


class TreeVirtualAnimation:
    """在裁剪子树内移动可见行，保留原折叠时长和曲线。"""

    def _start_virtual_transition(self, keys, previous_focus, old_path):
        """保存反向操作的当前高度并建立新的逻辑过渡。

        Args:
            keys: 本轮变化的最外层分支键。
            previous_focus: 变化前焦点是否在树内。
            old_path: 变化前焦点的祖先路径。
        """
        current = self._virtual_transition
        starts = {}
        old_visible = set(self._visible)
        if current is not None:
            starts = {key: group["height"] for key, group in current["groups"].items()}
            old_visible.update(current["order"])
            self._finish_virtual_transition()
        self._sync_virtual_tree(previous_focus=previous_focus, old_path=old_path)
        new_visible = set(self._visible)
        order = [key for key in self._model.nodes if key in old_visible or key in new_visible]
        cfg = LISTBOX_SIZES[self._appearance["size"]]
        heights = {}
        for key in order:
            kind = key in self._model.branches
            if kind not in heights:
                branch = self._views.get(key)
                if branch is None:
                    branch = TreeBranch(
                        self, self._model.nodes[key], self._model.depths[key], self._host
                    )
                    self._views[key] = branch
                heights[kind] = branch.row.sizeHint().height() + cfg["list_gap"]
        steps = [heights[key in self._model.branches] for key in order]
        groups = {}
        candidates = keys | starts.keys()
        for key in candidates:
            if key not in order or any(
                parent in candidates for parent in self._model.ancestors(key)
            ):
                continue
            first = order.index(key) + 1
            last = first
            while last < len(order) and self._model.depths[order[last]] > self._model.depths[key]:
                last += 1
            natural = sum(steps[first:last])
            expanded = key in self._states["expanded"]
            start = starts.get(
                key, sum(steps[i] for i in range(first, last) if order[i] in old_visible)
            )
            target = natural if expanded else 0
            if not natural or start == target:
                continue
            clip = QWidget(self._host)
            clip.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            clip.setEnabled(expanded)
            clip.show()
            groups[key] = {
                "first": first,
                "last": last,
                "natural": natural,
                "height": start,
                "start": start,
                "target": target,
                "duration": 450 if expanded else 400,
                "curve": QEasingCurve(
                    QEasingCurve.Type.OutCubic if expanded else QEasingCurve.Type.InOutCubic
                ),
                "clip": clip,
            }
        if not groups:
            return
        self._column.setEnabled(False)
        for branch in self._views.values():
            self._column.removeWidget(branch)
        for spacer in self._virtual_spacers:
            self._column.removeWidget(spacer)
            spacer.hide()
            spacer.deleteLater()
        self._virtual_spacers = []
        animation = QVariantAnimation(self)
        animation.setStartValue(0.0)
        duration = max(group["duration"] for group in groups.values())
        animation.setEndValue(float(duration))
        animation.setDuration(duration)
        self._virtual_transition = {
            "order": order,
            "steps": steps,
            "groups": groups,
            "animation": animation,
        }
        animation.valueChanged.connect(self._advance_virtual_transition)
        animation.finished.connect(self._finish_virtual_transition)
        for key in keys:
            if key in self._views:
                self._views[key].row.sync_state(animate_disclosure=True)
        self._advance_virtual_transition(0.0)
        animation.start()

    def _advance_virtual_transition(self, elapsed):
        """按各分支原曲线更新当前裁剪高度。

        Args:
            elapsed: 本次过渡已运行的毫秒数。
        """
        transition = self._virtual_transition
        if transition is None:
            return
        for group in transition["groups"].values():
            progress = group["curve"].valueForProgress(min(1.0, elapsed / group["duration"]))
            group["height"] = round(group["start"] + (group["target"] - group["start"]) * progress)
        self._sync_transition_window()

    def _sync_transition_window(self):
        """更新逻辑位置，只为当前视口和少量缓冲区装配行。"""
        transition = self._virtual_transition
        if transition is None or self._virtual_updating:
            return
        self._virtual_updating = True
        try:
            self._fill_transition_window(transition)
        finally:
            self._virtual_updating = False

    def _fill_transition_window(self, transition):
        """计算子树裁剪后的位置并复用当前可见行。

        Args:
            transition: 当前顺序、步高和分支动画状态。
        """
        cfg = LISTBOX_SIZES[self._appearance["size"]]
        padding, gap = cfg["list_padding"], cfg["list_gap"]
        positions, parents, offsets = [], [], []
        groups = {group["first"]: group for group in transition["groups"].values()}
        y, index = padding, 0
        while index < len(transition["order"]):
            group = groups.get(index)
            if group is None:
                positions.append(y)
                parents.append(self._host)
                offsets.append(y)
                y += transition["steps"][index]
                index += 1
                continue
            group["clip"].setGeometry(0, y - gap, self._host.width(), group["height"])
            offset = gap
            for child in range(group["first"], group["last"]):
                positions.append(y + offset - gap)
                parents.append(group["clip"])
                offsets.append(offset)
                offset += transition["steps"][child]
            y += group["height"]
            index = group["last"]
        self._host.setMinimumHeight(max(0, y + padding - gap))
        top = self._scroll.verticalScrollBar().value()
        bottom = top + self._scroll.viewport().height()
        buffer = self._virtual_step * 4
        wanted = {
            key: index
            for index, key in enumerate(transition["order"])
            if positions[index] + transition["steps"][index] >= top - buffer
            and positions[index] <= bottom + buffer
            and (parents[index] is self._host or offsets[index] - gap < parents[index].height())
        }
        if self._tab_key in transition["order"]:
            wanted[self._tab_key] = transition["order"].index(self._tab_key)
        recycled = [branch for key, branch in self._views.items() if key not in wanted]
        retained = {key: branch for key, branch in self._views.items() if key in wanted}
        for key, index in wanted.items():
            branch = retained.get(key)
            if branch is None:
                kind = key in self._model.branches
                branch = next(
                    (
                        candidate
                        for candidate in recycled
                        if (candidate.row.disclosure is not None) == kind
                    ),
                    None,
                )
                if branch is None:
                    branch = TreeBranch(
                        self, self._model.nodes[key], self._model.depths[key], self._host
                    )
                else:
                    recycled.remove(branch)
                    row = branch.row
                    row.node = self._model.nodes[key]
                    row.depth = self._model.depths[key]
                    row.set_key(key)
                    row.set_title(row.node.title)
                    row.setAccessibleName(row.node.title)
                    row.set_disabled(row.node.is_disabled)
                    if row.checkbox is not None:
                        row.checkbox.setAccessibleName(f"勾选 {row.node.title}")
                    row.refresh_style()
                retained[key] = branch
            if branch.parentWidget() is not parents[index]:
                branch.setParent(parents[index])
            branch.setGeometry(
                self._column.contentsMargins().left(),
                offsets[index],
                self._host.width()
                - self._column.contentsMargins().left()
                - self._column.contentsMargins().right(),
                transition["steps"][index] - gap,
            )
            branch.row.sync_state()
            branch.row.setFocusPolicy(
                Qt.FocusPolicy.StrongFocus if key == self._tab_key else Qt.FocusPolicy.ClickFocus
            )
            branch.show()
        self._views = retained
        for branch in recycled:
            branch.hide()
            branch.deleteLater()

    def _finish_virtual_transition(self):
        """取消或完成动画后恢复稳定态行布局与导航。"""
        transition, self._virtual_transition = self._virtual_transition, None
        if transition is None:
            return
        transition["animation"].stop()
        transition["animation"].deleteLater()
        focused = self._contains_focus()
        for branch in self._views.values():
            if branch.parentWidget() is not self._host:
                branch.setParent(self._host)
        for group in transition["groups"].values():
            group["clip"].hide()
            group["clip"].deleteLater()
        self._host.setMinimumHeight(0)
        self._column.setEnabled(True)
        self._sync_virtual_tree(previous_focus=focused)
        self._schedule_pending_scroll()
