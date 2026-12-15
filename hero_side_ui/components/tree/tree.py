"""提供支持动态数据、键盘操作和独立状态的树组件。"""

from dataclasses import replace

from PySide6.QtCore import QEasingCurve, QElapsedTimer, QEvent, QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtWidgets import QApplication, QSizePolicy, QStyle, QVBoxLayout, QWidget

from ...animation import CollapseAnimation, stop_tween, tween_property
from ...core import ThemeProvider
from ...themes import LISTBOX_SIZES, RADIUS
from ..listbox import Listbox
from ..scroll_shadow import ScrollShadow
from ..text import Text
from ._context_menu import TreeContextMenu
from ._model import TreeModel
from ._navigation import TreeNavigation
from ._row import TreeBranch
from ._state import TreeState
from ._virtual import TreeVirtual


class Tree(TreeVirtual, TreeNavigation, TreeState, TreeContextMenu, QWidget):
    """展示带有独立展开、选中和勾选状态的多层节点。

    Attributes:
        selection_changed: 用户请求的新选中键集合。
        expanded_changed: 用户请求的新展开键集合。
        checked_changed: 用户请求的新完整勾选键集合。
        action: 双击或回车激活的叶子节点键。
        context_menu_requested: 节点键和菜单的全局坐标。
    """

    selection_changed = Signal(set)
    expanded_changed = Signal(set)
    checked_changed = Signal(set)
    action = Signal(str)
    context_menu_requested = Signal(str, QPoint)

    def __init__(
        self,
        items=(),
        *,
        selection_mode="single",
        selection_behavior="replace",
        selected_keys=None,
        default_selected_keys=(),
        expanded_keys=None,
        default_expanded_keys=(),
        checked_keys=None,
        default_checked_keys=(),
        disallow_empty_selection=False,
        show_checkboxes=False,
        check_behavior="independent",
        context_menu=True,
        context_menu_actions=None,
        variant="faded",
        color="default",
        size="md",
        radius=None,
        indent=18,
        max_height=None,
        empty_content="暂无节点",
        hide_selected_icon=True,
        hide_scrollbar=False,
        show_scroll_shadow=False,
        disable_animation=False,
        is_disabled=False,
        theme="auto",
        parent=None,
    ):
        """创建树并建立首屏节点。

        Args:
            items: TreeItem 或嵌套字典组成的根节点序列。
            selection_mode: none、single 或 multiple。
            selection_behavior: 多选时点击的行为，replace 或 toggle。
            selected_keys: 受控选中集合，None 时使用非受控模式。
            default_selected_keys: 非受控选中的初始键。
            expanded_keys: 受控展开集合，None 时使用非受控模式。
            default_expanded_keys: 非受控展开的初始键。
            checked_keys: 受控勾选集合，None 时使用非受控模式。
            default_checked_keys: 非受控勾选的初始键。
            disallow_empty_selection: 用户不能清除最后一项选中。
            show_checkboxes: 是否显示每行的复选框。
            check_behavior: 勾选模式，independent 或 cascade。
            context_menu: 是否启用内置节点右键菜单。
            context_menu_actions: 内置菜单可用的动作键，None 表示全部。
            variant: Listbox 行变体。
            color: 行与复选框的语义色。
            size: sm、md 或 lg。
            radius: 圆角档位，None 跟随尺寸。
            indent: 每层缩进的像素数。
            max_height: 整棵树的最大高度，None 表示沿垂直方向撑满布局分配的空间。
            empty_content: 空树文案。
            hide_selected_icon: 是否隐藏行尾选中标记。
            hide_scrollbar: 是否隐藏滚动条并释放其预留空间。
            show_scroll_shadow: 是否在可滚动边缘显示渐变阴影，默认关闭。
            disable_animation: 是否关闭行、勾选、分支与定位动画。
            is_disabled: 是否停用整棵树的用户交互。
            theme: auto、light 或 dark。
            parent: Qt 父控件。

        Raises:
            TypeError: 节点或内容工厂不合法。
            ValueError: 状态选项、尺寸或树结构不合法。
        """
        super().__init__(parent)
        self._model = TreeModel(items)
        self._validate_choice("selection_mode", selection_mode, Listbox.VALID_SELECTION_MODES)
        self._validate_choice("selection_behavior", selection_behavior, ("replace", "toggle"))
        self._validate_choice("check_behavior", check_behavior, ("independent", "cascade"))
        self._validate_choice("theme", theme, ("auto", "light", "dark"))
        if max_height is not None and (type(max_height) is not int or max_height <= 0):
            raise ValueError("max_height 必须是正整数或 None")
        self._appearance = {
            "variant": variant,
            "color": color,
            "size": size,
            "radius": radius,
            "indent": indent,
            "hide_selected_icon": bool(hide_selected_icon),
            "disable_animation": bool(disable_animation),
        }
        self._validate_appearance(self._appearance)
        self._selection_mode = selection_mode
        self._selection_behavior = selection_behavior
        self._disallow_empty = bool(disallow_empty_selection)
        self._show_checkboxes = bool(show_checkboxes)
        self._check_behavior = check_behavior
        self._init_context_menu(context_menu, context_menu_actions)
        self._theme_mode = theme
        provider = ThemeProvider.instance()
        self._theme = provider.current_theme if theme == "auto" else theme
        self._controlled = set()
        self._states = {}
        self._mixed = set()
        options = (
            ("selected", selected_keys, default_selected_keys),
            ("expanded", expanded_keys, default_expanded_keys),
            ("checked", checked_keys, default_checked_keys),
        )
        for name, explicit, default in options:
            if explicit is not None:
                self._controlled.add(name)
            self._states[name], mixed = self._normalize(
                name, default if explicit is None else explicit
            )
            if name == "checked":
                self._mixed = mixed
        self._views = {}
        self._virtual_tree = False
        self._virtual_transition = None
        self._virtual_updating = False
        self._virtual_spacers = []
        self._virtual_step = 1
        self._virtual_offsets = None
        self._visible = []
        self._tab_key = None
        self._selection_anchor = None
        self._type_buffer = ""
        self._type_clock = QElapsedTimer()
        self._syncing = False
        self._pending_scroll = None
        self._scroll_anim = None
        self._scroll_timer = QTimer(self)
        self._scroll_timer.setSingleShot(True)
        self._scroll_timer.timeout.connect(self._scroll_to_pending)
        self.setAccessibleName("树")
        self.setSizePolicy(self.sizePolicy().horizontalPolicy(), QSizePolicy.Policy.Expanding)
        self.setDisabled(bool(is_disabled))
        self._scroll = ScrollShadow(
            is_enabled=show_scroll_shadow,
            hide_scrollbar=hide_scrollbar,
            theme=self._theme,
            parent=self,
        )
        self._scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._scroll.viewport().installEventFilter(self)
        self._scroll.verticalScrollBar().valueChanged.connect(self._sync_virtual_window)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        bar = self._scroll.verticalScrollBar()
        bar.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        bar.actionTriggered.connect(self._cancel_scroll)
        if not hide_scrollbar:
            self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
            bar.rangeChanged.connect(self._sync_scrollbar_visibility)
            self._sync_scrollbar_visibility(bar.minimum(), bar.maximum())
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(self._scroll)
        self._host = self._scroll.content()
        self._column = self._scroll.layout()
        self._column.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._empty = Text(
            empty_content,
            selectable=False,
            size="sm",
            word_wrap=True,
            theme=self._theme,
            parent=self._host,
        )
        self._column.addWidget(self._empty)
        if max_height is not None:
            self.setMaximumHeight(max_height)
        self._refresh_metrics()
        self._sync_views()
        if theme == "auto":
            provider.register(self)

    @staticmethod
    def _validate_choice(name, value, choices):
        """拒绝未知的枚举值。"""
        if value not in choices:
            raise ValueError(f"{name} 必须为 {tuple(choices)!r} 之一")

    @classmethod
    def _validate_appearance(cls, options):
        """复用列表外观档位并检查树的缩进。"""
        cls._validate_choice("variant", options["variant"], Listbox.VALID_VARIANTS)
        cls._validate_choice("color", options["color"], Listbox.VALID_COLORS)
        cls._validate_choice("size", options["size"], Listbox.VALID_SIZES)
        cls._validate_choice("radius", options["radius"], (None, *RADIUS, "full"))
        if type(options["indent"]) is not int or options["indent"] < 0:
            raise ValueError("indent 必须是非负整数")
        for name in ("hide_selected_icon", "disable_animation"):
            if type(options[name]) is not bool:
                raise ValueError(f"{name} 必须是布尔值")

    def set_appearance(self, **options):
        """批量更新行外观，只覆盖传入的选项。

        Args:
            **options: variant、color、size、radius、indent、
                hide_selected_icon 或 disable_animation。

        Raises:
            ValueError: 存在未知选项或非法取值。
        """
        unknown = options.keys() - self._appearance.keys()
        if unknown:
            raise ValueError(f"未知树外观选项：{sorted(unknown)!r}")
        updated = self._appearance | options
        self._validate_appearance(updated)
        if self._virtual_transition is not None and updated["size"] != self._appearance["size"]:
            self._finish_virtual_transition()
        if updated["disable_animation"] != self._appearance["disable_animation"]:
            self._reset_default_context_menu()
        self._appearance = updated
        self._refresh_metrics()
        for branch in self._views.values():
            branch.row.refresh_style()
            branch.refresh_spacing()
            if (
                updated["disable_animation"]
                and branch.effect is not None
                and branch.effect.is_animating
            ):
                branch.finish_transition()
        if self._virtual_tree:
            if updated["disable_animation"]:
                self._finish_virtual_transition()
            self._virtual_offsets = None
            self._sync_virtual_window()
        if updated["disable_animation"] and self._scroll_anim is not None:
            self._scroll_anim.setCurrentTime(self._scroll_anim.duration())
        self._schedule_pending_scroll()
        self.updateGeometry()

    def set_theme(self, theme):
        """切换亮色、暗色或继续跟随全局主题。

        Args:
            theme: auto、light 或 dark。
        """
        self._validate_choice("theme", theme, ("auto", "light", "dark"))
        if self._theme_mode == theme:
            return
        provider = ThemeProvider.instance()
        if self._theme_mode == "auto":
            provider.unregister(self)
        self._theme_mode = theme
        if theme == "auto":
            provider.register(self)
        self._apply_provider_theme(provider.current_theme if theme == "auto" else theme)

    def set_show_scroll_shadow(self, visible: bool) -> None:
        """设置滚动边缘渐变。

        Args:
            visible: True 时根据滚动位置显示渐变阴影。
        """
        self._scroll.set_is_enabled(visible)

    def _apply_provider_theme(self, theme):
        """同步滚动、空态与已创建行的主题。"""
        self._theme = theme
        self._scroll.set_theme(theme)
        self._empty.set_theme(theme)
        if self._context_menu is not None:
            self._context_menu.set_theme(theme)
        self.set_appearance()

    def _refresh_metrics(self):
        """同步列表容器的间距与外边距。"""
        cfg = LISTBOX_SIZES[self._appearance["size"]]
        padding = cfg["list_padding"]
        gutter = 0
        if self._scroll.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOn:
            bar = self._scroll.verticalScrollBar()
            overlap = bar.style().pixelMetric(
                QStyle.PixelMetric.PM_ScrollView_ScrollBarOverlap, None, bar
            )
            # 系统覆盖式滚动条不占用视口宽度，由内容边距留出它的槽位。
            if overlap > 0:
                gutter = bar.sizeHint().width()
        left, right = (
            (padding + gutter, padding) if self.isRightToLeft() else (padding, padding + gutter)
        )
        self._column.setContentsMargins(left, padding, right, padding)
        self._column.setSpacing(cfg["list_gap"])

    def _sync_scrollbar_visibility(self, minimum: int, maximum: int) -> None:
        """在保持视口槽位的同时按需显示滚动条。

        Args:
            minimum: 滚动范围下限。
            maximum: 滚动范围上限。
        """
        self._scroll.verticalScrollBar().setVisible(minimum < maximum)

    def _prepare_branches(self, model, expanded, existing):
        """提前创建即将显示的行，内容工厂失败时清理临时控件。

        Args:
            model: 即将显示的节点模型。
            expanded: 新的展开键集合。
            existing: 可以继续使用的行。

        Returns:
            本次新增的分支控件，等待加入布局。
        """
        if self._use_virtual(model):
            return {}
        missing = [key for key in model.visible(expanded) if key not in existing]
        if not missing:
            return {}
        staging = QWidget(self._host)
        staging.hide()
        try:
            branches = {
                key: TreeBranch(self, model.nodes[key], model.depths[key], staging)
                for key in missing
            }
            for branch in branches.values():
                branch.setParent(self._host)
            return branches
        finally:
            staging.deleteLater()

    def _sync_views(
        self, *, animate_keys=frozenset(), previous_focus=None, old_path=(), prepared=None
    ):
        """按可见树序创建行，恢复焦点并过渡指定分支。"""
        if previous_focus is None:
            previous_focus = self._contains_focus()
        if self._use_virtual(self._model):
            if animate_keys:
                self._start_virtual_transition(animate_keys, previous_focus, old_path)
                return
            self._finish_virtual_transition()
            self._sync_virtual_tree(previous_focus=previous_focus, old_path=old_path)
            return
        current = self._tab_key
        self._syncing = True
        try:
            self._visible = self._model.visible(self._states["expanded"])
            if prepared is None or any(
                key not in self._views and key not in prepared for key in self._visible
            ):
                prepared = self._prepare_branches(
                    self._model, self._states["expanded"], self._views
                )
            self._empty.setVisible(not self._visible)
            available = self._focusable_keys()
            if current in available:
                target = current
            else:
                path = old_path or tuple(self._model.ancestors(current))
                target = next((key for key in path if key in available), None)
                if target is None:
                    target = next(
                        (key for key in available if key in self._states["selected"]), None
                    )
                if target is None and available:
                    target = available[0]
            for key in self._visible:
                if key not in self._views:
                    parent = self._model.parents[key]
                    layout = (
                        self._column if parent is None else self._views[parent].ensure_children()
                    )
                    branch = prepared[key]
                    self._views[key] = branch
                    layout.addWidget(branch)
                    branch.show()
                self._views[key].row.sync_state(animate_disclosure=key in animate_keys)
            for key in reversed(self._visible):
                branch = self._views[key]
                branch.set_expanded(key in self._states["expanded"], animate=key in animate_keys)
                if (
                    animate_keys
                    and branch.effect is not None
                    and branch.effect.is_animating
                    and not animate_keys.isdisjoint(self._model.ancestors(key))
                ):
                    # 快速反向操作时，先完成嵌套动画，再由外层测量完整子树。
                    branch.finish_transition()
            self._set_tab_entry(target)
            if previous_focus:
                if target is None:
                    self.setFocus(Qt.FocusReason.OtherFocusReason)
                else:
                    row = self._views[target].row
                    focus = QApplication.focusWidget()
                    if focus is not row and (focus is None or not row.isAncestorOf(focus)):
                        row.setFocus(Qt.FocusReason.OtherFocusReason)
        finally:
            self._syncing = False
        self._column.activate()
        self.updateGeometry()

    def _contains_focus(self):
        """判断焦点是否在当前树内。"""
        focus = QApplication.focusWidget()
        return focus is self or (focus is not None and self.isAncestorOf(focus))

    def _focusable_keys(self):
        """获取可见且未禁用的键，保留原排列。"""
        return [key for key in self._visible if not self._model.nodes[key].is_disabled]

    def _set_tab_entry(self, key):
        """保持一个可通过 Tab 到达的节点入口。"""
        if self._tab_key != key and self._tab_key in self._views:
            self._views[self._tab_key].row.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self._tab_key = key
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus if key is None else Qt.FocusPolicy.NoFocus)
        if key in self._views:
            self._views[key].row.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def sizeHint(self):
        """按内容高度建议布局尺寸，空间不足时由滚动区接管。"""
        hint = self._scroll.sizeHint()
        return QSize(hint.width(), min(self._column.sizeHint().height(), self.maximumHeight()))

    def changeEvent(self, event):
        """同步布局方向、样式和滚动条槽位。"""
        super().changeEvent(event)
        if event.type() in (
            QEvent.Type.LayoutDirectionChange,
            QEvent.Type.StyleChange,
            QEvent.Type.FontChange,
        ) and hasattr(self, "_column"):
            if getattr(self, "_virtual_transition", None) is not None:
                self._finish_virtual_transition()
            self._refresh_metrics()
            if getattr(self, "_virtual_tree", False):
                self._virtual_offsets = None
                self._sync_virtual_window()
        if event.type() == QEvent.Type.LayoutDirectionChange:
            for branch in getattr(self, "_views", {}).values():
                branch.refresh_spacing()
                branch.row.sync_state()

    def contextMenuEvent(self, event):
        """为空白区域的右键请求提供全树操作。

        Args:
            event: Qt 右键菜单事件。
        """
        if self._context_menu_enabled and self.isEnabled():
            self._show_default_context_menu(None, event.globalPos())
            event.accept()
        else:
            super().contextMenuEvent(event)

    def items(self):
        """返回当前根节点数据快照。"""
        return self._model.items()

    def item_by_key(self, key):
        """查找节点数据，未知键返回 None。"""
        return self._model.nodes.get(key)

    def visible_keys(self):
        """返回当前按顺序可导航的展开路径上的键。"""
        return tuple(self._visible)

    def focused_key(self):
        """返回树内的当前节点焦点，焦点在外部时返回 None。"""
        return self._tab_key if self._contains_focus() else None

    def set_items(self, items):
        """校验并替换整棵树，按稳定键保留状态。

        Args:
            items: 新根节点序列。
        """
        self._replace_model(TreeModel(items))

    def _replace_model(self, model):
        """应用已校验的树数据，替换旧视图并恢复焦点。"""
        expanded = self._states["expanded"] & model.branches
        prepared = self._prepare_branches(model, expanded, {})
        self._cancel_scroll()
        focused = self._contains_focus()
        old_path = tuple(self._model.ancestors(self._tab_key))
        if self._virtual_tree:
            self._finish_virtual_transition()
            self._clear_virtual()
        old_views, self._views = self._views, {}
        self._syncing = True
        try:
            for key in self._model.roots:
                root = old_views.get(key)
                if root is None:
                    continue
                self._column.removeWidget(root)
                root.hide()
                root.deleteLater()
            self._accept_model(model)
        finally:
            self._syncing = False
        self._sync_views(previous_focus=focused, old_path=old_path, prepared=prepared)

    def _accept_model(self, model):
        """更新数据索引，按稳定键保留并归一化原状态。"""
        self._model = model
        for name, keys in self._states.items():
            self._states[name], mixed = self._normalize(name, keys)
            if name == "checked":
                self._mixed = mixed
        if self._selection_anchor not in model.nodes:
            self._selection_anchor = None

    def add_item(self, item, *, parent_key=None, index=None):
        """在根或指定父节点下插入节点。

        Args:
            item: 新节点或嵌套字典。
            parent_key: 父节点键，None 插入到根。
            index: 同级插入位置，None 追加。
        """
        siblings = self._model.roots if parent_key is None else self._model.children[parent_key]
        nodes = [self._model.nodes[key] for key in siblings]
        nodes.insert(len(nodes) if index is None else index, item)
        self.set_items(self._model.replacement(parent_key, nodes))

    def update_item(self, key, **changes):
        """按稳定键更新节点字段或子树。

        Args:
            key: 待更新节点的标识。
            **changes: 除 key 外的 TreeItem 字段。
        """
        if "key" in changes:
            raise ValueError("update_item 不允许修改稳定键")
        parent = self._model.parents[key]
        siblings = self._model.roots if parent is None else self._model.children[parent]
        updated = replace(self._model.nodes[key], **changes)
        nodes = (updated if sibling == key else self._model.nodes[sibling] for sibling in siblings)
        model = TreeModel(self._model.replacement(parent, nodes))
        branch = self._views.get(key)
        if (
            changes.keys() == {"children"}
            and key in self._model.branches
            and key in model.branches
            and key not in self._states["expanded"]
            and (branch is None or branch.children_layout is None)
        ):
            # 子行尚未创建时，只需更新数据，可保留所有现有行、焦点与滚动位置。
            self._accept_model(model)
            for ancestor in (key, *model.ancestors(key)):
                if ancestor in self._views:
                    self._views[ancestor].row.node = model.nodes[ancestor]
            for view in self._views.values():
                view.row.sync_state()
        else:
            self._replace_model(model)

    def remove_item(self, key):
        """删除节点和后代，返回删除前的数据快照。"""
        node = self._model.nodes[key]
        parent = self._model.parents[key]
        siblings = self._model.roots if parent is None else self._model.children[parent]
        nodes = (self._model.nodes[sibling] for sibling in siblings if sibling != key)
        self.set_items(self._model.replacement(parent, nodes))
        return node

    def expand_all(self, *, animate=True):
        """展开所有父节点。

        Args:
            animate: 是否播放展开动画。
        """
        self.set_expanded_keys(self._model.branches, animate=animate)

    def set_item_expanded(self, key, expanded) -> bool:
        """设置一个分支的展开状态，不发送用户信号。

        Args:
            key: 分支的稳定键。
            expanded: 目标展开状态。

        Returns:
            键对应父节点时为 True，否则为 False。
        """
        if key not in self._model.branches:
            return False
        current = self._states["expanded"]
        keys = current | {key} if expanded else current - {key}
        self._apply_state("expanded", keys, set(), animate=True)
        return True

    def collapse_all(self, *, animate=True):
        """收起全部分支。

        Args:
            animate: 是否播放收起动画。
        """
        self.set_expanded_keys((), animate=animate)

    def reveal_item(self, key, *, animate=True) -> bool:
        """展开节点的所有祖先，并滚动到目标。

        Args:
            key: 目标节点标识。
            animate: 是否播放分支和滚动动画。

        Returns:
            节点存在且可以滚入视口时为 True。
        """
        if key not in self._model.nodes:
            return False
        keys = self._states["expanded"] | set(self._model.ancestors(key))
        self.set_expanded_keys(keys, animate=animate)
        return self.scroll_to_item(key, animate=animate)

    def locate_item(self, key, *, animate=True) -> bool:
        """展开整棵树，滚动到目标后聚焦该行。

        Args:
            key: 目标节点标识。
            animate: 是否播放展开和滚动动画。

        Returns:
            目标节点存在且可聚焦时为 True。
        """
        node = self._model.nodes.get(key)
        if node is None or node.is_disabled or not self.isEnabled():
            return False
        self.expand_all(animate=animate)
        self._queue_scroll(key, animate=animate, focus=True)
        return True

    def scroll_to_item(self, key, *, animate=True) -> bool:
        """滚动到当前路径可见的节点，保留展开状态。

        Args:
            key: 目标节点标识。
            animate: 是否平滑滚动。

        Returns:
            目标节点属于当前可见路径时为 True。
        """
        if key not in self._visible:
            return False
        self._queue_scroll(key, animate=animate)
        return True

    def _cancel_scroll(self):
        """取消尚未执行的定位及正在运行的滚动。"""
        self._pending_scroll = None
        self._scroll_timer.stop()
        stop_tween(self, "_scroll_anim")

    def _collapsed_scroll_target(self, keys):
        """根据当前可见分支高度估算收起后的滚动上限。"""
        bar = self._scroll.verticalScrollBar()
        if self._virtual_tree:
            removed = sum(
                self._virtual_offsets[index + 1] - self._virtual_offsets[index]
                for index, key in enumerate(self._visible)
                if not keys.isdisjoint(self._model.ancestors(key))
            )
            target = max(bar.minimum(), bar.maximum() - removed)
            return target if target < bar.value() else None
        if bar.value() == bar.minimum() or any(
            view.effect and view.effect.is_animating for view in self._views.values()
        ):
            return None
        removed = sum(
            self._views[key].wrapper.height()
            for key in keys
            if key in self._views
            and self._views[key].wrapper is not None
            and self._views[key].wrapper.isVisible()
        )
        target = max(bar.minimum(), bar.maximum() - removed)
        return target if target < bar.value() else None

    def _scroll_during_collapse(self, target):
        """让超出未来范围的位置随折叠平滑回移，避免在尾段突然夹紧。"""
        tween_property(
            self._scroll.verticalScrollBar(),
            "_scroll_anim",
            b"value",
            target,
            owner=self,
            duration=CollapseAnimation.COLLAPSE_DURATION_MS,
            easing=QEasingCurve.Type.InOutCubic,
        )

    def _queue_scroll(self, key, *, animate, focus=False):
        """等待视口布局，连续定位以最后一次请求为准。"""
        self._cancel_scroll()
        self._pending_scroll = (key, animate, focus)
        self._schedule_pending_scroll()

    def _schedule_pending_scroll(self):
        """让已投递的布局更新先于定位处理。"""
        if self._pending_scroll is not None:
            self._scroll_timer.start(0)

    def _scroll_to_pending(self):
        """分支展开与布局完成后计算滚动目标。"""
        if self._pending_scroll is None:
            return
        if self._virtual_transition is not None:
            return
        key, animate, focus = self._pending_scroll
        if key not in self._visible:
            self._pending_scroll = None
            return
        if any(branch.effect and branch.effect.is_animating for branch in self._views.values()):
            return
        self._pending_scroll = None
        bar = self._scroll.verticalScrollBar()
        if self._virtual_tree:
            cfg = LISTBOX_SIZES[self._appearance["size"]]
            index = self._visible.index(key)
            top = cfg["list_padding"] + self._virtual_offsets[index] - 2
            bottom = cfg["list_padding"] + self._virtual_offsets[index + 1] - cfg["list_gap"] + 2
        else:
            row = self._views[key].row
            top = row.mapTo(self._host, QPoint()).y() - 2
            bottom = top + row.height() + 4
        height = self._scroll.viewport().height()
        target = min(top, max(bar.value(), bottom - height))
        tween_property(
            bar,
            "_scroll_anim",
            b"value",
            max(bar.minimum(), min(bar.maximum(), target)),
            owner=self,
            duration=300,
            animated=animate and not self._appearance["disable_animation"],
            on_finished=(lambda: self.focus_item(key, reveal=False)) if focus else None,
        )

    def focus_item(self, key, *, reveal=True) -> bool:
        """聚焦节点，按需先展开它的祖先。

        Args:
            key: 目标节点标识。
            reveal: 是否自动展开祖先。

        Returns:
            节点存在、可用而且可见时为 True。
        """
        node = self._model.nodes.get(key)
        if node is None or node.is_disabled or not self.isEnabled():
            return False
        if reveal and key not in self._visible:
            self.set_expanded_keys(self._states["expanded"] | set(self._model.ancestors(key)))
        if key not in self._visible:
            return False
        if self._virtual_tree:
            self._ensure_virtual_key(key)
        self._set_tab_entry(key)
        self._views[key].row.setFocus(Qt.FocusReason.TabFocusReason)
        self.scroll_to_item(key, animate=False)
        return True
