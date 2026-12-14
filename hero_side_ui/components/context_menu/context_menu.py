"""提供点位锚定、选择管理与多层展开的右键菜单。"""

from __future__ import annotations

import weakref

from PySide6.QtCore import QObject, QPoint, QRect, QTimer, Signal
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QWidget
from shiboken6 import isValid

from ..._shared import idle_prewarm
from ..._shared.menus.context_menu_config import (
    CONTEXT_MENU_OVERFLOWS,
    CONTEXT_MENU_RADII,
    CONTEXT_MENU_SIZES,
    CONTEXT_MENU_VARIANTS,
)
from ...core import FontProvider, ThemeProvider
from ...themes import HEROUI_COLORS
from ._chain import MenuChain
from ._data import leaf_keys, level_items, materialize_entries, prepare_entries, tree_items
from .item import ContextMenuItem
from .section import ContextMenuSection


class ContextMenu(QObject):
    """管理右键触发、勾选状态与多层子菜单。

    Attributes:
        action: 激活可用叶子项时发送其键。
        selection_changed: 用户请求修改勾选时发送候选值。
        about_to_show: 弹出前发送全局坐标。
        opened: 整串菜单开始会话时发送。
        closed: 整串菜单结束会话时发送。
    """

    action = Signal(str)
    selection_changed = Signal(object)
    about_to_show = Signal(QPoint)
    opened = Signal()
    closed = Signal()
    model_changed = Signal()
    root_navigation_requested = Signal(int)

    VALID_VARIANTS = CONTEXT_MENU_VARIANTS
    VALID_COLORS = tuple(HEROUI_COLORS)
    VALID_SIZES = CONTEXT_MENU_SIZES
    VALID_RADII = CONTEXT_MENU_RADII
    VALID_SELECTION_MODES = ("none", "single", "multiple")
    VALID_OVERFLOWS = CONTEXT_MENU_OVERFLOWS

    def __init__(
        self,
        target=None,
        items=None,
        *,
        orientation="vertical",
        trigger_on_selection=False,
        trigger_on_context_menu=True,
        close_on_select=True,
        close_on_scroll=True,
        submenu_side="right",
        selection_mode="none",
        selected_keys=None,
        default_selected_keys=None,
        disabled_keys=None,
        disallow_empty_selection=False,
        hide_selected_icon=False,
        shortcut_labels=False,
        variant="solid",
        color="default",
        size="md",
        radius="md",
        shadow="md",
        min_width=None,
        max_width=None,
        overflow="scroll",
        max_height=None,
        is_disabled=False,
        disable_animation=False,
        theme="auto",
        parent=None,
    ):
        """初始化右键菜单的触发、选择与外观配置。

        Args:
            target (QWidget | None): 初始触发控件；菜单仅借用该控件。
            items (Iterable | None): 菜单项与分组的初始序列。
            orientation (str): 根层方向，vertical 或 horizontal。
            trigger_on_selection (bool): 文本选区完成后自动弹出。
            trigger_on_context_menu (bool): 接管右键、菜单键与 Shift+F10。
            close_on_select (bool): 激活叶子项后是否关闭整串菜单。
            close_on_scroll (bool): 宿主或菜单外滚动时是否关闭菜单。
            submenu_side (str): 首选展开方向：left 或 right。
            selection_mode (str): 选择模式：none、single 或 multiple。
            selected_keys (Iterable[str] | None): 受控勾选值；非 None 时启用受控模式。
            default_selected_keys (Iterable[str] | None): 非受控模式的初始勾选值。
            disabled_keys (Iterable[str] | None): 禁用菜单项的键。
            disallow_empty_selection (bool): 是否阻止用户取消最后一个已选项。
            hide_selected_icon (bool): 是否隐藏勾选标记。
            shortcut_labels (bool): 数组快捷键是否用可读文字名（如 Control）渲染；
                False 用符号或图标形态。
            variant (str): 菜单项的悬停变体。
            color (str): 菜单项的语义配色。
            size (str): 尺寸档位：sm、md 或 lg。
            radius (str): 菜单项和外框的圆角档位。
            shadow (str): 菜单外框的阴影档位。
            min_width (int | None): 菜单主体最小宽度。
            max_width (int | None): 每层菜单的最大宽度；None 表示仅受可用区域限制。
            overflow (str): 超宽处理方式：scroll 或 truncate。
            max_height (int | None): 每层菜单的最大高度。
            is_disabled (bool): 是否禁用整串菜单。
            disable_animation (bool): 是否关闭淡入淡出与勾选动画。
            theme (str): 主题模式：auto、light 或 dark。
            parent (QObject | None): 菜单控制器的生命周期所有者。

        Note:
            程序调用选择 setter 只更新状态，不发送 action 或 selection_changed。

        Raises:
            ValueError: 根菜单方向不受支持。
        """
        super().__init__(parent)
        if orientation not in ("vertical", "horizontal"):
            raise ValueError("orientation must be vertical or horizontal")
        self._orientation = orientation
        self._trigger_on_selection = bool(trigger_on_selection)
        self._trigger_on_context_menu = bool(trigger_on_context_menu)
        self._entries_store = []
        self._index_store = {}
        self._pending = None  # 已校验、尚未创建节点的菜单树
        self._connected = weakref.WeakSet()
        self._controlled = selected_keys is not None
        self._selection_mode = (
            selection_mode if selection_mode in self.VALID_SELECTION_MODES else "none"
        )
        self._selected_keys = set()
        self._disabled_keys = set(disabled_keys or [])
        self._close_on_select = bool(close_on_select)
        self._close_on_scroll = bool(close_on_scroll)
        self._submenu_side = submenu_side if submenu_side in ("left", "right") else "right"
        self._disallow_empty_selection = bool(disallow_empty_selection)
        self._hide_selected_icon = bool(hide_selected_icon)
        self._shortcut_labels = bool(shortcut_labels)
        self._variant = variant if variant in self.VALID_VARIANTS else "solid"
        self._color = color if color in self.VALID_COLORS else "default"
        self._size = size if size in self.VALID_SIZES else "md"
        self._radius = radius if radius in self.VALID_RADII else "md"
        self._shadow = shadow
        self._min_width = min_width
        self._max_width = max_width
        self._overflow = overflow if overflow in self.VALID_OVERFLOWS else "scroll"
        self._max_height = max_height
        self._is_disabled = bool(is_disabled)
        self._disable_animation = bool(disable_animation)
        self._theme_mode = theme if theme in ("auto", "light", "dark") else "auto"
        self._theme = (
            ThemeProvider.instance().current_theme
            if self._theme_mode == "auto"
            else self._theme_mode
        )
        self._chain = MenuChain(self)
        self._geometry_timer = QTimer(self)
        self._geometry_timer.setSingleShot(True)
        self._geometry_timer.timeout.connect(self._chain.relayout)
        self.set_items(items or [])
        self.set_selected_keys(
            selected_keys if selected_keys is not None else default_selected_keys or []
        )
        if target is not None:
            self.attach(target)
        if self._theme_mode == "auto":
            ThemeProvider.instance().register(self)
        FontProvider.instance().register(self)

    def popup(self, global_pos=None, *, source=None):
        """在全局坐标弹出菜单。

        Args:
            global_pos: 全局坐标；None 表示当前鼠标位置。
            source: 本次触发控件；None 表示不指定来源。

        Raises:
            TypeError: 来源不是有效的 QWidget。
        """
        self._validate_source(source)
        self._chain.popup(QCursor.pos() if global_pos is None else global_pos, source)

    def popup_near(
        self,
        global_rect,
        *,
        source=None,
        placement="top",
        alignment="center",
        preserve_focus=True,
        keep_source_open=False,
    ):
        """贴着全局矩形弹出菜单。

        Args:
            global_rect: 全局坐标下的有效 QRect。
            source: 本次借用的来源控件。
            placement: 首选垂直方向，top 或 bottom。
            alignment: 水平对齐，center 或 start（左边缘）。
            preserve_focus: 打开时是否保留来源焦点。
            keep_source_open: 点击来源控件内部时是否让来源决定关闭。

        Raises:
            TypeError: 矩形或来源的类型不合法。
            ValueError: 矩形为空或首选方向不受支持。
        """
        self._validate_source(source)
        if not isinstance(global_rect, QRect):
            raise TypeError("global_rect must be a QRect")
        if not global_rect.isValid() or placement not in ("top", "bottom"):
            raise ValueError("popup_near requires a valid rectangle and top or bottom placement")
        if alignment not in ("center", "start"):
            raise ValueError("alignment must be center or start")
        self._chain.popup(
            global_rect.center(),
            source,
            anchor=global_rect,
            anchor_side="up" if placement == "top" else "down",
            centered=alignment == "center",
            passive=preserve_focus,
            keep_source_open=keep_source_open,
        )

    def popup_tray(self, global_rect):
        """贴着托盘图标以激活模式弹出菜单。

        与 popup_near 不同：菜单窗口走普通激活路径（接管焦点），
        点击应用外部的任何区域（桌面、其他程序）都会触发应用失活并关闭菜单，
        对齐原生托盘菜单的行为。锚矩形无效时退回当前鼠标位置按点弹出。

        macOS 贴顶约束：菜单窗口带阴影留白且系统强制窗口整体落在屏幕
        可用区内——托盘图标在菜单栏（可用区上方），md 阴影的 48px 留白
        会让菜单主体被压出大空隙。托盘会话临时降为 sm 阴影（18px），
        弹出结束恢复原配置；窗口外观几乎无差，菜单紧贴菜单栏下沿。

        Args:
            global_rect: 托盘图标的全局矩形；无效时退回鼠标位置。

        Raises:
            TypeError: 矩形类型不合法。
        """
        if not isinstance(global_rect, QRect):
            raise TypeError("global_rect must be a QRect")
        saved_shadow = self._shadow
        if self._shadow not in ("none", "sm"):
            self._shadow = "sm"
        try:
            if not global_rect.isValid():
                self._chain.popup(QCursor.pos(), None, topmost=True)
                return
            # anchor 传 None：锚点信息只用于定位，不进入被动模式。
            # topmost 必须开：系统托盘面板（隐藏图标弹窗）是置顶窗口，
            # 普通层级菜单即使拿到前台也会被它整个盖住。
            self._chain.popup(
                global_rect.center(),
                None,
                anchor=global_rect,
                anchor_side="up",
                passive=False,
                topmost=True,
            )
        finally:
            self._shadow = saved_shadow

    @staticmethod
    def _validate_source(source):
        """检查本次会话可否借用指定控件。

        Args:
            source: 有效的 QWidget 或 None。

        Raises:
            TypeError: 来源不是有效的 QWidget。
        """
        if source is not None and (not isinstance(source, QWidget) or not isValid(source)):
            raise TypeError("source must be a live QWidget or None")

    def set_trigger_on_selection(self, enabled):
        """切换文本选区自动触发。

        Args:
            enabled: 是否启用划选自动弹出。
        """
        self._trigger_on_selection = bool(enabled)
        if not self._trigger_on_selection:
            self._chain.selection.disable()

    def set_trigger_on_context_menu(self, enabled):
        """切换对宿主右键和键盘菜单快捷键的接管。

        Args:
            enabled: 是否接管挂接控件的右键触发。
        """
        enabled = bool(enabled)
        if enabled != self._trigger_on_context_menu:
            self._trigger_on_context_menu = enabled
            self._chain.claim_targets(enabled)

    def close(self):
        """关闭整串菜单并按配置播放退场动画。"""
        self._chain.release()

    def is_open(self):
        """读取整串菜单的逻辑展开状态。

        Returns:
            是否仍有展开的菜单层，不包含仅播放退场动画的窗口。
        """
        return bool(self._chain.stack)

    def source_widget(self):
        """读取本次会话借用的触发控件。

        Returns:
            有效来源控件；未指定来源或会话结束时返回 None。
        """
        return self._chain.source()

    def attach(self, widget):
        """为控件挂接当前菜单配置的触发方式。

        Args:
            widget: 借用的触发控件，不转移所有权。

        Raises:
            TypeError: 传入对象不是 QWidget。
        """
        self._chain.attach(widget)

    def detach(self, widget):
        """解除指定控件的菜单触发挂接。

        Args:
            widget: 需要解除挂接的控件。
        """
        self._chain.detach(widget)

    def menu(self):
        """读取根层菜单视图。

        Returns:
            供只读检查使用的根视图；修改内容请调用菜单公共方法。
        """
        return self._chain.root().view

    def items(self):
        """读取根层菜单项，包含根层分组内的项。

        Returns:
            根层菜单项列表副本，不包含后代子菜单项。
        """
        return level_items(self._entries)

    def has_items(self):
        """判断根层是否至少有一个菜单项，不创建尚未物化的节点。

        Returns:
            根层（含分组内）存在菜单项时为 True。
        """
        if self._pending is None:
            return bool(level_items(self._entries_store))
        from .section import ContextMenuSection

        for entry in self._pending:
            if isinstance(entry, ContextMenuSection):
                if entry.items():
                    return True
            else:
                return True
        return False

    def item_by_key(self, key):
        """按唯一键查找整棵菜单树。

        Args:
            key: 目标菜单项的键。

        Returns:
            对应菜单项；不存在时返回 None。
        """
        return self._index.get(key)

    @staticmethod
    def validate_item_groups(groups, *, reserved_widgets=()):
        """统一校验多份独立菜单的数据，并保留各自的键空间。

        Args:
            groups: 按顺序排列的 (已有菜单或 None, 菜单项序列)。
            reserved_widgets: 已经用于其他用途、不能再放进菜单的控件。

        Returns:
            按输入顺序返回各组的规范化数据，供 set_items 使用。

        Raises:
            TypeError: 菜单项类型或字段不合法。
            ValueError: 键重复，或菜单节点与控件的所有权发生冲突。
        """
        claims = (set(), {id(widget) for widget in reserved_widgets})
        return [
            prepare_entries(items, menu=menu, container=menu, claims=claims, validate_only=True)
            for menu, items in groups
        ]

    @property
    def _entries(self):
        """根层节点列表；首次访问时才根据已校验数据创建节点。"""
        if self._pending is not None:
            self._realize()
        return self._entries_store

    @_entries.setter
    def _entries(self, value):
        self._entries_store = value

    @property
    def _index(self):
        """按键索引的菜单项；首次访问时才创建节点。"""
        if self._pending is not None:
            self._realize()
        return self._index_store

    @_index.setter
    def _index(self, value):
        self._index_store = value

    def _realize(self):
        """把已校验的菜单树创建为节点，接管并套用当前样式。"""
        checked, self._pending = self._pending, None
        self._entries_store = materialize_entries(checked, self, defer_style=True)
        self._adopt()
        self._selected_keys = self._normalize_selection(self._selected_keys)
        self._apply_node_styles()

    def set_items(self, items):
        """校验并替换菜单树，保留仍有效的勾选。

        Args:
            items: 新的菜单项或分组序列。

        Raises:
            TypeError: 菜单项类型或字段不合法。
            ValueError: 键或控件所有权发生冲突。

        Note:
            校验立即进行；菜单节点在首次弹出或读取时才创建，菜单已展开时立即创建。
        """
        checked = prepare_entries(items, menu=self, container=self, validate_only=True)
        old = self._all_nodes(self._entries_store) if self._pending is None else []
        self._entries_store = []
        self._index_store = {}
        self._pending = checked
        self._selected_keys = self._normalize_selection(self._selected_keys)
        self._chain.reset_views()
        existing = self._nodes_in(checked)
        for node in existing:
            node._menu_ref = weakref.ref(self)  # 调用方持有的分组在创建前就能走菜单级校验
        keep = {id(node) for node in self._all_nodes(existing)}
        for node in old:
            if id(node) not in keep and isValid(node):
                node.hide()
                node.deleteLater()
        if self._chain.stack and self._pending is not None:
            self._realize()
        elif self._pending:
            # 首次弹出前在空闲时把节点建好，右键时不必再等
            idle_prewarm.schedule(self, ContextMenu._prewarm_nodes)
        self._refresh()

    def _prewarm_nodes(self):
        """空闲时预先创建菜单节点；已创建则跳过。"""
        if self._pending is not None:
            self._realize()

    @staticmethod
    def _nodes_in(checked):
        """取出校验结果里已存在的节点（字典尚未创建，不计入）。

        Args:
            checked: 校验结果。

        Returns:
            顶层节点以及字典子项中已有的节点，供保留判断使用。
        """
        result = []
        pending = list(checked)
        while pending:
            value = pending.pop()
            if isinstance(value, dict):
                pending.extend(value.get("children") or [])
            else:
                result.append(value)
        return result

    @staticmethod
    def _all_nodes(entries):
        """收集菜单项、分组与后代节点。

        Args:
            entries: 待遍历的根节点。

        Returns:
            包含分组容器的扁平节点列表。
        """
        result = []
        pending = list(entries)
        while pending:
            node = pending.pop()
            result.append(node)
            pending.extend(
                node.items() if isinstance(node, ContextMenuSection) else node.children()
            )
        return result

    def _adopt(self):
        """接管菜单节点并连接尚未登记的行信号。"""
        self._index = {item.key(): item for item in tree_items(self._entries)}
        pending = [(node, self._chain.storage) for node in self._entries]
        while pending:
            node, parent = pending.pop()
            node._menu_ref = weakref.ref(self)
            node.setParent(parent)
            node.hide()
            if isinstance(node, ContextMenuSection):
                pending.extend((item, node) for item in node.items())
            else:
                if node not in self._connected:
                    node.activated.connect(self._activate)
                    node.hovered.connect(self._chain.hover)
                    node.changed.connect(self._row_changed)
                    self._connected.add(node)
                pending.extend((item, self._chain.storage) for item in node.children())

    def add_item(self, item_or_title, **kwargs):
        """在根层追加菜单项。

        Args:
            item_or_title: 菜单项实例、字典、二元组或文案。
            **kwargs: 文案写法附带的菜单项构造字段。

        Returns:
            新增的菜单项。

        Raises:
            TypeError: 非文案写法同时传入了附加字段。
            ValueError: 菜单键或控件所有权发生冲突。
        """
        value = (
            item_or_title
            if isinstance(item_or_title, (ContextMenuItem, dict, tuple))
            else dict(content=item_or_title, **kwargs)
        )
        if kwargs and isinstance(item_or_title, (ContextMenuItem, dict, tuple)):
            raise TypeError("keyword fields apply to title-based add_item only")
        self.set_items([*self._entries, value])
        return self._entries[-1]

    def add_section(self, title, *, show_divider=False):
        """在根层追加菜单分组。

        Args:
            title: 分组标题。
            show_divider: 是否绘制分组底部分割线。

        Returns:
            由当前菜单持有的新分组。
        """
        section = ContextMenuSection(title, show_divider=show_divider)
        self.set_items([*self._entries, section])
        return section

    def _add_to_section(self, section, value):
        """向指定分组追加经过校验的菜单项。

        Args:
            section: 目标分组。
            value: 待追加的菜单项数据。

        Returns:
            新增的菜单项。
        """
        current = {id(item) for item in tree_items(section.items())}
        reserved = {key for key, item in self._index.items() if id(item) not in current}
        entries = prepare_entries(
            [*section.items(), value], menu=self, container=section, reserved_keys=reserved
        )
        section._items = entries
        self._adopt()
        self._chain.reset_views()
        self._refresh()
        return entries[-1]

    def _normalize_selection(self, keys):
        """按选择模式筛选有效叶子项勾选。

        Args:
            keys: 待规范化的键集合。

        Returns:
            符合当前菜单树与选择模式的键集合。
        """
        if self._selection_mode == "none":
            return set()
        candidates = set(keys)
        leaves = (
            leaf_keys(self._pending)
            if self._pending is not None
            else [item.key() for item in self._index_store.values() if not item.children()]
        )
        result = [key for key in leaves if key in candidates]
        return set(result[:1] if self._selection_mode == "single" else result)

    def selected_keys(self):
        """读取当前已确认的勾选集合。

        Returns:
            勾选键集合的副本。
        """
        return set(self._selected_keys)

    def set_selected_keys(self, keys):
        """设置已确认的勾选集合。

        Args:
            keys: 候选键序列；未知键与非叶子项会被忽略。
        """
        self._selected_keys = self._normalize_selection(keys)
        self._refresh()

    def selected_key(self):
        """读取单选模式下已确认的勾选键。

        Returns:
            单选键；没有勾选或不是单选模式时返回 None。
        """
        return next(iter(self._selected_keys), None) if self._selection_mode == "single" else None

    def set_selected_key(self, key):
        """通过单个键设置勾选。

        Args:
            key: 目标键；None 表示显式清空。
        """
        self.set_selected_keys([] if key is None else [key])

    def set_selection_mode(self, mode):
        """切换选择模式并规范化现有勾选。

        Args:
            mode: none、single 或 multiple；其他值忽略。
        """
        if mode in self.VALID_SELECTION_MODES:
            self._selection_mode = mode
            self._selected_keys = self._normalize_selection(self._selected_keys)
            self._refresh()

    def set_disabled_keys(self, keys):
        """更新按键指定的禁用菜单项。

        Args:
            keys: 需要禁用的菜单项键序列。
        """
        self._disabled_keys = set(keys)
        self._refresh(reflow=False)

    def _activate(self, key):
        """展开子菜单或激活可用叶子项。

        Args:
            key: 目标菜单项的键。
        """
        item = self._index.get(key)
        if item is None or not item.isEnabled() or self._is_disabled:
            return
        if item.children():
            self._chain.open_child(item)
            return
        generation = self._chain._generation
        close = self._close_on_select if item._close_on_select is None else item._close_on_select
        keys = self.selected_keys()
        if self._selection_mode == "single":
            keys = {key}
        elif self._selection_mode == "multiple":
            keys.symmetric_difference_update({key})
            if self._disallow_empty_selection and not keys:
                keys = self.selected_keys()
        if keys != self._selected_keys:
            if not self._controlled:
                self.set_selected_keys(keys)
            payload = next(iter(keys), None) if self._selection_mode == "single" else set(keys)
            self.selection_changed.emit(payload)
        if not isValid(self):
            return
        self.action.emit(key)
        if isValid(self) and close and generation == self._chain._generation:
            self.close()

    def _apply_node_styles(self):
        """把菜单当前样式、勾选与禁用状态套用到全部已创建的节点。"""
        style = dict(
            variant=self._variant,
            color=self._color,
            size=self._size,
            radius=self._radius,
            theme=self._theme,
            hide_selected_icon=self._hide_selected_icon,
            disable_animation=self._disable_animation,
            overflow=self._overflow,
            shortcut_labels=self._shortcut_labels,
        )
        entries = self._entries_store
        horizontal = (
            {*entries, *level_items(entries)} if self._orientation == "horizontal" else set()
        )
        for node in self._all_nodes(entries):
            if isinstance(node, ContextMenuSection):
                node.apply_style(**style, horizontal=node in horizontal)
            else:
                node.apply_style(
                    **style,
                    horizontal=node in horizontal,
                    selected=node.key() in self._selected_keys,
                    disabled=node.key() in self._disabled_keys,
                )

    def _refresh(self, *, reflow=True):
        """同步节点状态、外观与已展开层的布局。

        Args:
            reflow: 是否立即重新计算菜单几何。
        """
        if self._pending is not None:
            self.model_changed.emit()  # 节点尚未创建；创建时会套用最新样式
            return
        self._apply_node_styles()
        for window in list(self._chain.stack):
            if window.parent_item is not None and not window.parent_item.isEnabled():
                parent = self._chain.window_for(window.parent_item)
                if parent is not None:
                    self._chain.close_after(parent)
                break
        for window in self._chain.stack:
            if window.view.focus_item() is None:
                items = window.view.enabled_items()
                window.view.set_focus_item(items[0] if items else None, ensure=False)
            window.configure(self)
        if reflow:
            self._chain.relayout()
        self.model_changed.emit()

    def _row_changed(self):
        """响应菜单项变化并同步菜单外观与布局。"""
        self._refresh()

    def _apply_font(self):
        """同步字体并延后合并菜单几何更新。"""
        self._refresh(reflow=False)
        self._geometry_timer.start(0)

    def _apply_provider_theme(self, theme):
        """同步自动主题模式下的全局主题。

        Args:
            theme: 主题管家下发的亮暗主题。
        """
        if self._theme_mode == "auto":
            self._theme = theme
            self._refresh(reflow=False)

    def set_theme(self, theme):
        """设置菜单主题并同步主题登记。

        Args:
            theme: auto、light 或 dark；其他值忽略。
        """
        if theme not in ("auto", "light", "dark"):
            return
        self._theme_mode = theme
        if theme == "auto":
            ThemeProvider.instance().register(self)
            self._theme = ThemeProvider.instance().current_theme
        else:
            ThemeProvider.instance().unregister(self)
            self._theme = theme
        self._refresh(reflow=False)

    def set_close_on_select(self, value):
        """设置激活叶子项后的关闭策略。

        Args:
            value: 是否在激活后关闭整串菜单。
        """
        self._close_on_select = bool(value)

    def set_close_on_scroll(self, value):
        """设置当前会话的外部滚动关闭策略。

        Args:
            value: 是否在宿主或菜单外部滚动时关闭菜单。
        """
        self._close_on_scroll = bool(value)

    def close_on_scroll(self):
        """读取宿主滚动时的关闭策略。

        Returns:
            是否在菜单外部或宿主滚动时关闭整串菜单。
        """
        return self._close_on_scroll

    def set_submenu_side(self, side):
        """设置下次弹出的首选子菜单方向。

        Args:
            side: left 或 right；不重排当前会话。
        """
        if side in ("left", "right"):
            self._submenu_side = side

    def submenu_side(self):
        """读取首选子菜单展开方向。

        Returns:
            left 或 right。
        """
        return self._submenu_side

    def set_shortcut_labels(self, value):
        """设置数组快捷键的文字名渲染开关。

        Args:
            value: True 用可读文字名（如 Control），False 用符号或图标。
        """
        self._shortcut_labels = bool(value)
        self._refresh(reflow=False)

    def shortcut_labels(self):
        """读取数组快捷键的文字名渲染开关。

        Returns:
            数组快捷键是否用可读文字名渲染。
        """
        return self._shortcut_labels

    def set_is_disabled(self, value):
        """设置整串菜单的禁用状态。

        Args:
            value: 是否禁用；禁用时立即发起关闭。
        """
        self._is_disabled = bool(value)
        if self._is_disabled:
            self.close()
        if isValid(self):
            self.model_changed.emit()

    def is_disabled(self):
        """读取整串菜单的禁用状态。

        Returns:
            是否禁用鼠标与键盘触发。
        """
        return self._is_disabled

    def set_variant(self, value):
        """设置菜单项的悬停变体。

        Args:
            value: 支持的菜单项变体；非法值忽略。
        """
        if value in self.VALID_VARIANTS:
            self._variant = value
            self._refresh()

    def set_color(self, value):
        """设置菜单项的语义配色。

        Args:
            value: 支持的语义色名称；非法值忽略。
        """
        if value in self.VALID_COLORS:
            self._color = value
            self._refresh(reflow=False)

    def set_size(self, value):
        """设置菜单尺寸档位并重新布局。

        Args:
            value: sm、md 或 lg；非法值忽略。
        """
        if value in self.VALID_SIZES:
            self._size = value
            self._refresh()

    def set_radius(self, value):
        """设置菜单圆角档位并重新布局。

        Args:
            value: none、sm、md、lg 或 full。
        """
        if value in self.VALID_RADII:
            self._radius = value
            self._refresh()

    def set_shadow(self, value):
        """设置菜单外框阴影档位。

        Args:
            value: 阴影档位名称。
        """
        self._shadow = value
        self._refresh()

    def set_min_width(self, value):
        """设置菜单主体最小宽度。

        Args:
            value: 像素宽度；None 表示使用尺寸配置。
        """
        self._min_width = value
        self._refresh()

    def set_max_height(self, value):
        """设置每层菜单的最大高度。

        Args:
            value: 像素高度；None 表示仅受可用区域限制。
        """
        self._max_height = value
        self._refresh()

    def set_max_width(self, value):
        """设置每层菜单的最大宽度。

        Args:
            value: 像素宽度；None 表示仅受可用区域限制。
        """
        self._max_width = value
        self._refresh()

    def max_width(self):
        """读取每层菜单的最大宽度配置。

        Returns:
            最大像素宽度；None 表示仅受可用区域限制。
        """
        return self._max_width

    def set_overflow(self, value):
        """设置超宽内容的处理方式。

        Args:
            value: scroll 或 truncate；非法值忽略。
        """
        if value in self.VALID_OVERFLOWS:
            self._overflow = value
            self._refresh()

    def overflow(self):
        """读取超宽内容的处理方式。

        Returns:
            scroll 或 truncate。
        """
        return self._overflow
