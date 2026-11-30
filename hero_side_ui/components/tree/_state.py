"""协调展开、选中与勾选的受控和非受控状态。"""

from ._model import key_set


class TreeState:
    """将用户请求和程序赋值分别写入数据或发送信号。"""

    def _normalize(self, name, keys, *, propagate=True):
        """按当前模型清理键，并为勾选计算半选状态。"""
        keys = key_set(keys)
        if name == "expanded":
            return keys & self._model.branches, set()
        if name == "checked":
            return self._model.check_state(
                keys, cascade=self._check_behavior == "cascade", propagate=propagate
            )
        if self._selection_mode == "none":
            return set(), set()
        valid = [key for key in self._model.nodes if key in keys and self._selectable(key)]
        return set(valid[:1] if self._selection_mode == "single" else valid), set()

    def _apply_state(self, name, keys, mixed, *, animate=False):
        """同步持久状态和显示，程序更新不发送用户信号。"""
        if keys == self._states[name] and (name != "checked" or mixed == self._mixed):
            return
        prepared = None
        animate_keys = frozenset()
        scroll_target = None
        if name == "expanded":
            prepared = self._prepare_branches(self._model, keys, self._views)
            self._cancel_scroll()
            if animate and not self._appearance["disable_animation"]:
                changed = keys ^ self._states[name]
                # 有变化的祖先统一过渡整棵子树，避免内外两层同时限制高度。
                animate_keys = {
                    key for key in changed if changed.isdisjoint(self._model.ancestors(key))
                }
                if keys < self._states[name]:
                    scroll_target = self._collapsed_scroll_target(animate_keys)
        self._states[name] = keys
        if name == "checked":
            self._mixed = mixed
        if name == "expanded":
            self._sync_views(animate_keys=animate_keys, prepared=prepared)
            if scroll_target is not None:
                self._scroll_during_collapse(scroll_target)
        else:
            for branch in self._views.values():
                branch.row.sync_state()

    def _propose(self, name, keys, *, animate=False, propagate=True):
        """提交用户候选集合，受控状态由调用方决定是否回填。"""
        resolved, mixed = self._normalize(name, keys, propagate=propagate)
        if resolved == self._states[name] and (name != "checked" or mixed == self._mixed):
            return
        if name not in self._controlled:
            self._apply_state(name, resolved, mixed, animate=animate)
        getattr(self, f"{name}_changed" if name != "selected" else "selection_changed").emit(
            set(resolved)
        )

    def selected_keys(self) -> set[str]:
        """返回当前选中的键，包括已折叠的后代。"""
        return set(self._states["selected"])

    def expanded_keys(self) -> set[str]:
        """返回已展开的父节点键，包括暂时不可见的分支。"""
        return set(self._states["expanded"])

    def checked_keys(self) -> set[str]:
        """返回完整勾选的节点键。"""
        return set(self._states["checked"])

    def indeterminate_keys(self) -> set[str]:
        """返回级联勾选计算得到的半选键。"""
        return set(self._mixed)

    def set_selected_keys(self, keys):
        """直接设置选中集合，无信号反馈。

        Args:
            keys: 选中的节点键集合。
        """
        self._apply_state("selected", *self._normalize("selected", keys))

    def set_expanded_keys(self, keys, *, animate=False):
        """直接设置展开集合，无信号反馈。

        Args:
            keys: 展开的父节点键集合。
            animate: 是否过渡本次变化的可见分支。
        """
        self._apply_state("expanded", *self._normalize("expanded", keys), animate=animate)

    def set_checked_keys(self, keys):
        """直接设置勾选集合，无信号反馈。

        Args:
            keys: 勾选的节点键集合，级联模式会补齐状态。
        """
        self._apply_state("checked", *self._normalize("checked", keys))

    def _selectable(self, key):
        """判断节点数据是否允许选中。"""
        node = self._model.nodes[key]
        return node.is_selectable and not node.is_disabled

    def _request_selection(self, key, *, toggle=False, range_select=False, additive=False):
        """根据单选、多选、范围选择和必选规则生成候选集合。"""
        mode = self._selection_mode
        if mode == "none" or not self._selectable(key):
            return
        previous = self._states["selected"]
        anchor = self._selection_anchor
        if mode == "multiple" and range_select and anchor in self._visible:
            first, last = sorted((self._visible.index(anchor), self._visible.index(key)))
            chosen = {item for item in self._visible[first : last + 1] if self._selectable(item)}
            if additive:
                chosen |= previous
        else:
            self._selection_anchor = key
            if toggle and mode == "multiple":
                chosen = previous ^ {key}
            elif toggle and mode == "single" and key in previous:
                chosen = set()
            else:
                chosen = {key}
        if chosen or not self._disallow_empty:
            self._propose("selected", chosen)

    def _request_expand(self, key, expanded=None):
        """请求展开或收起，禁用节点不接收用户请求。"""
        if key not in self._model.branches or self._model.nodes[key].is_disabled:
            return
        previous = self._states["expanded"]
        if expanded is None:
            expanded = key not in previous
        chosen = previous | {key} if expanded else previous - {key}
        self._propose("expanded", chosen, animate=True)

    def _request_check(self, key, *, use_selection=False):
        """切换节点或当前可见选中组的勾选。

        Args:
            key: 获得焦点或被操作的节点键。
            use_selection: 多选模式下是否优先操作当前展开路径上的选中组。
        """
        if not self._show_checkboxes or self._model.nodes[key].is_disabled:
            return
        keys = {key}
        if use_selection and self._selection_mode == "multiple":
            keys = self._states["selected"].intersection(self._visible) or keys
        targets = self._model.check_targets(keys) if self._check_behavior == "cascade" else keys
        previous = self._states["checked"]
        chosen = previous - targets if targets <= previous else previous | targets
        self._propose("checked", chosen, propagate=False)
