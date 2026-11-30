"""为 Tree 提供基于节点状态的默认右键菜单。"""

from ..context_menu import ContextMenu
from ._model import key_set

_NODE_ACTIONS = ("expand", "collapse", "check")
_BULK_ACTIONS = ("expand_all", "collapse_all")
_ACTION_LABELS = {
    "expand": "展开",
    "collapse": "收起",
    "expand_all": "展开全部",
    "collapse_all": "折叠全部",
    "check": "勾选",
}


class TreeContextMenu:
    """复用 ContextMenu，将菜单动作转交给 Tree 的用户状态入口。"""

    def _init_context_menu(self, enabled, actions):
        """记录菜单配置，等第一次实际弹出时创建菜单控件。"""
        self._context_menu = None
        self._context_menu_enabled = bool(enabled)
        self.set_context_menu_actions(actions)

    def set_context_menu_enabled(self, enabled: bool):
        """开启或关闭内置菜单，保留节点右键请求信号。

        Args:
            enabled: 是否启用内置菜单。
        """
        self._context_menu_enabled = bool(enabled)
        if not self._context_menu_enabled and self._context_menu is not None:
            self._context_menu.close()

    def set_context_menu_actions(self, actions):
        """设置内置菜单的节点动作，保留全树操作。

        Args:
            actions: expand、collapse、check 中要显示的键。None 恢复全部。

        Raises:
            ValueError: 动作集合包含未知键。
        """
        keys = set(_NODE_ACTIONS) if actions is None else key_set(actions)
        if keys.difference(_NODE_ACTIONS):
            raise ValueError("右键菜单动作必须为 expand、collapse 或 check")
        self._context_menu_actions = keys
        if self._context_menu is not None:
            self._context_menu.close()

    def _reset_default_context_menu(self):
        """释放使用旧动画配置的菜单，下次请求时按新配置创建。"""
        menu, self._context_menu = self._context_menu, None
        if menu is not None:
            menu.close()
            menu.deleteLater()

    def _show_default_context_menu(self, key, position):
        """按当前节点类型和状态组装菜单，并在节点位置弹出。"""
        if not self._context_menu_enabled or not self.isEnabled():
            return
        if key is not None and key not in self._visible:
            return
        node = self._model.nodes.get(key)
        node_available = node is not None and not node.is_disabled
        branches = self._model.branches
        expanded = self._states["expanded"]
        actions = tuple(
            action
            for action in _ACTION_LABELS
            if action in _BULK_ACTIONS
            or (
                node_available
                and action in self._context_menu_actions
                and (self._show_checkboxes if action == "check" else key in branches)
            )
        )

        if self._context_menu is None:
            self._context_menu = ContextMenu(
                selection_mode="multiple",
                selected_keys=(),
                theme=self._theme,
                disable_animation=self._appearance["disable_animation"],
                parent=self,
            )
            self._context_menu.action.connect(self._handle_default_context_action)
        menu = self._context_menu
        if tuple(item.key() for item in menu.items()) != actions:
            menu.set_items(
                [
                    {
                        "key": action,
                        "title": _ACTION_LABELS[action],
                        "show_divider": index + 1 < len(actions) and actions[index + 1] == "check",
                    }
                    for index, action in enumerate(actions)
                ]
            )
        inactive = {"expand" if key in expanded else "collapse"}
        if expanded == branches:
            inactive.add("expand_all")
        if not branches or (not expanded and "expanded" not in self._controlled):
            inactive.add("collapse_all")
        menu.set_disabled_keys(inactive)
        menu.set_selected_keys({"check"} if key in self._states["checked"] else ())
        # 右键已给行焦点，取消待执行的定位，避免宿主滚动后菜单立即关闭。
        self._cancel_scroll()
        source = self._views[key].row if node_available else self._scroll.viewport()
        menu.popup(position, source=source)

    def _handle_default_context_action(self, action):
        """对仍可操作的来源节点执行展开、收起或勾选。"""
        menu = self._context_menu
        source = menu.source_widget() if menu is not None else None
        if source is None or not self._context_menu_enabled or not self.isEnabled():
            return
        if action in _BULK_ACTIONS:
            menu.close()
            keys = self._model.branches if action == "expand_all" else set()
            if "expanded" in self._controlled:
                # 折叠全部也可用于取消业务侧尚未回填的展开请求。
                self.expanded_changed.emit(set(keys))
            else:
                self._propose("expanded", keys, animate=True)
            return
        if source is self._scroll.viewport():
            return
        key = source.node.key
        if key not in self._visible or self._views[key].row is not source:
            return
        # 先归还焦点，再更新展开状态，避免菜单收尾打断折叠时的平滑滚动。
        menu.close()
        if action == "check":
            self._request_check(key)
        elif action in ("expand", "collapse"):
            self._request_expand(key, expanded=action == "expand")
