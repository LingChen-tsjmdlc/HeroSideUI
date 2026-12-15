"""Listbox 主容器：top/bottom content + item/section 列表 + 空态。

子模块：item.py/section.py/_empty.py/_keyboard.py/_selection.py。
"""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGraphicsOpacityEffect,
    QVBoxLayout,
    QWidget,
)

from ...core import ThemeProvider
from ...themes import LISTBOX_SIZES, RADIUS
from ...utils import safe_delete
from ._empty import _EmptyContentMixin
from ._keyboard import _KeyboardNavMixin
from ._selection import _SelectionMixin
from ._virtual import ListboxVirtual, VirtualListboxItem
from .item import ListboxItem
from .section import ListboxSection


class Listbox(_KeyboardNavMixin, _SelectionMixin, _EmptyContentMixin, QWidget):
    """HeroUI 风格列表框。

    Example:
        lb = Listbox(selection_mode="single")
        lb.add_item("New", key="new")
    """

    selection_changed = Signal(set)
    action = Signal(str)
    open_changed = Signal(bool)  # 预留

    VALID_VARIANTS = ("solid", "shadow", "bordered", "flat", "faded", "light")
    VALID_COLORS = ("default", "primary", "secondary", "success", "warning", "danger")
    VALID_SIZES = ("sm", "md", "lg")
    VALID_SELECTION_MODES = ("none", "single", "multiple")

    def __init__(
        self,
        *,
        variant: str = "solid",
        color: str = "default",
        size: str = "md",
        radius: str | None = None,
        selection_mode: str = "none",
        selected_keys: Iterable[str] | None = None,
        disabled_keys: Iterable[str] | None = None,
        disallow_empty_selection: bool = False,
        empty_content: str | None = None,
        hide_selected_icon: bool = False,
        should_highlight_on_focus: bool = False,
        disable_animation: bool = False,
        is_disabled: bool = False,
        top_content: QWidget | None = None,
        bottom_content: QWidget | None = None,
        theme: str = "auto",
        parent=None,
    ):
        """初始化列表框。

        Args:
            variant: 视觉变体（solid/shadow/bordered/flat/faded/light）。
            color: 主题色（default/primary/secondary/success/warning/danger）。
            size: 尺寸（sm/md/lg）。
            radius: 圆角档位；None 回落 size token。
            selection_mode: 选中模式（none/single/multiple）。
            selected_keys: 初始选中 key 集合。
            disabled_keys: 初始禁用 key 集合。
            disallow_empty_selection: 必选 —— 至少保留一项被选中。
            empty_content: 空态文案（None/"" 走默认 icon+双语，非空走单行文字）。
            hide_selected_icon: 是否隐藏选中勾选图标。
            should_highlight_on_focus: 聚焦时是否高亮。
            disable_animation: 是否关闭过渡动画。
            is_disabled: 整个列表是否禁用（整体半透明，保留键盘焦点语义）。
            top_content: 列表上方附加内容控件。
            bottom_content: 列表下方附加内容控件。
            theme: 主题（auto/light/dark）；auto 跟随 ThemeProvider。
            parent: 父控件。
        """
        super().__init__(parent)

        if variant not in self.VALID_VARIANTS:
            variant = "solid"
        if color not in self.VALID_COLORS:
            color = "default"
        if size not in self.VALID_SIZES:
            size = "md"
        if selection_mode not in self.VALID_SELECTION_MODES:
            selection_mode = "none"

        self._variant = variant
        self._color = color
        self._size = size
        self._radius = radius
        self._selection_mode = selection_mode
        self._disallow_empty_selection = bool(disallow_empty_selection)
        self._hide_selected_icon = hide_selected_icon
        self._highlight_on_focus = should_highlight_on_focus
        self._disable_animation = disable_animation
        self._is_disabled = is_disabled
        self._theme_mode = theme
        self._theme = self._resolve_theme(theme)

        self._selected_keys: set[str] = set(selected_keys or [])
        self._disabled_keys: set[str] = set(disabled_keys or [])

        # 外层 layout = base slot (gap-1, p-1)
        self._outer = QVBoxLayout(self)
        cfg = LISTBOX_SIZES.get(size, LISTBOX_SIZES["md"])
        self._outer.setContentsMargins(
            cfg["list_padding"],
            cfg["list_padding"],
            cfg["list_padding"],
            cfg["list_padding"],
        )
        self._outer.setSpacing(cfg["group_gap"])

        self._top_content: QWidget | None = None
        if top_content is not None:
            self.set_top_content(top_content)

        # list 容器
        self._list = QWidget(self)
        self._list.setAttribute(Qt.WA_TranslucentBackground, True)
        self._list_v = QVBoxLayout(self._list)
        self._list_v.setContentsMargins(0, 0, 0, 0)
        self._list_v.setSpacing(cfg["list_gap"])
        self._outer.addWidget(self._list)

        # emptyContent：None/"" 走默认 icon + 中英双语；非空 str 单行文字
        self._empty_content_text = empty_content
        self._empty_widget: QWidget | None = None
        self._rebuild_empty_widget()
        self._empty_widget.hide()
        # 末尾 stretch：让 items 在父容器给的高度大于实际总高时顶部对齐
        self._list_v.addStretch(1)

        self._bottom_content: QWidget | None = None
        if bottom_content is not None:
            self.set_bottom_content(bottom_content)

        self._items: list[ListboxItem] = []
        self._sections: list[ListboxSection] = []

        self._focused_index = -1  # 键盘导航焦点
        self._virtual = ListboxVirtual(self)

        self.setFocusPolicy(Qt.StrongFocus)

        if self._theme_mode == "auto":
            ThemeProvider.instance().register(self)

        self._propagate_style()
        self._refresh_empty()

    # ------------------------------------------------------------
    # 主题
    # ------------------------------------------------------------
    def _resolve_theme(self, mode: str) -> str:
        """把主题模式解析为具体 light/dark。

        Args:
            mode: auto / light / dark。

        Returns:
            str: 解析后的实际主题；未知模式回落 light。
        """
        if mode == "auto":
            return ThemeProvider.instance().current_theme
        return mode if mode in ("light", "dark") else "light"

    def _apply_provider_theme(self, theme: str):
        """ThemeProvider 回调：auto 模式下跟随全局主题切换。

        Args:
            theme: ThemeProvider 广播的新主题（light/dark）。

        Note:
            需显式重建空态 widget，否则其缓存的 icon/文字配色仍是旧主题。
        """
        if self._theme_mode != "auto":
            return
        self._theme = theme
        self._propagate_style()
        # _empty_widget 的 icon pixmap + 文字 stylesheet 是构造时 cache 的，
        # 主题切换必须显式重建一遍，否则 dark 下还是 light 配色
        self._rebuild_empty_widget()
        self.update()

    def set_theme(self, theme: str):
        """设置主题（auto/light/dark）。

        Args:
            theme: auto 跟随全局并注册 ThemeProvider；light/dark 硬锁主题；其它值忽略。

        Note:
            auto 与 light/dark 互斥：后者会注销 auto 注册。
        """
        if theme == "auto":
            self._theme_mode = "auto"
            ThemeProvider.instance().register(self)
            self._theme = ThemeProvider.instance().current_theme
        elif theme in ("light", "dark"):
            self._theme_mode = theme
            self._theme = theme
        else:
            return
        self._propagate_style()
        self.update()

    # ------------------------------------------------------------
    # 装配 API
    # ------------------------------------------------------------
    def set_top_content(self, w: QWidget | None):
        """设置列表上方附加内容（替换旧的）。

        Args:
            w: 新控件；None 表示清空。
        """
        if self._top_content is not None:
            self._outer.removeWidget(self._top_content)
            safe_delete(self._top_content)
            self._top_content = None
        if w is not None:
            self._top_content = w
            self._outer.insertWidget(0, w)

    def set_bottom_content(self, w: QWidget | None):
        """设置列表下方附加内容（替换旧的）。

        Args:
            w: 新控件；None 表示清空。
        """
        if self._bottom_content is not None:
            self._outer.removeWidget(self._bottom_content)
            safe_delete(self._bottom_content)
            self._bottom_content = None
        if w is not None:
            self._bottom_content = w
            self._outer.addWidget(w)

    def add_item(
        self,
        item_or_title,
        *,
        key: str | None = None,
        description: str = "",
        start_content=None,
        end_content=None,
        shortcut: str = "",
        is_disabled: bool = False,
        show_divider: bool = False,
    ) -> ListboxItem:
        """追加一项；接受 ``ListboxItem`` 或 ``str`` (title)。"""
        if isinstance(item_or_title, ListboxItem):
            it = item_or_title
        else:
            it = VirtualListboxItem(
                item_or_title,
                key=key,
                description=description,
                start_content=start_content,
                end_content=end_content,
                shortcut=shortcut,
                is_disabled=is_disabled,
                show_divider=show_divider,
                _inline_title=True,
                parent=self._list,
            )
        self._append_item(it)
        self._refresh_empty()
        return it

    def _append_item(self, it: ListboxItem) -> None:
        """挂接并设置列表项样式，由调用方刷新空态。

        Args:
            it: 要加入的列表项。
        """
        self._attach_item(it)
        # 插到 _empty_widget 之前；_empty_label 是 _empty_widget 内部子项 indexOf 永远 -1
        self._list_v.insertWidget(self._list_v.count() - 2, it)
        self._items.append(it)
        it.apply_style(**self._style_kwargs())
        self._virtual.observe(it)

    def add_section(self, sec_or_title, *, show_divider: bool = False) -> ListboxSection:
        """追加一个分组（ListboxSection）。

        Args:
            sec_or_title: 已构造的 ListboxSection，或分组标题字符串。
            show_divider: 分组底部是否显示分隔线。

        Returns:
            ListboxSection: 被加入的分组实例。
        """
        if isinstance(sec_or_title, ListboxSection):
            sec = sec_or_title
        else:
            sec = ListboxSection(sec_or_title, show_divider=show_divider)
        self._virtual.restore()
        for it in sec.items():
            self._attach_item(it)
            self._items.append(it)

        idx = self._list_v.indexOf(self._empty_widget)
        if idx < 0:
            self._list_v.insertWidget(self._list_v.count() - 1, sec)
        else:
            self._list_v.insertWidget(idx, sec)
        self._sections.append(sec)
        sec._apply_style(**self._style_kwargs())
        self._refresh_empty()
        return sec

    def clear(self):
        """清空所有 item 与 section，并重置选中集合。"""
        self._virtual.restore()
        for it in list(self._items):
            safe_delete(it)
        self._items.clear()
        for sec in list(self._sections):
            safe_delete(sec)
        self._sections.clear()
        self._selected_keys.clear()
        self._virtual.invalidate()
        self._refresh_empty()

    def replace_items(self, items: Iterable[ListboxItem]) -> None:
        """替换顶层列表项，并复用调用方再次传入的实例。

        Args:
            items: 按新顺序提供的列表项。
        """
        items = list(items)
        self._virtual.restore()
        if self._items or self._sections:
            keep = set(items)
            for item in self._items:
                if item in keep:
                    item.activated.disconnect(self._on_item_activated)
                    if item.parentWidget() is not self._list:
                        item.setParent(self._list)
                    self._list_v.removeWidget(item)
                else:
                    safe_delete(item)
            self._items.clear()
            for section in self._sections:
                safe_delete(section)
            self._sections.clear()
            self._selected_keys.clear()
        for item in items:
            self._append_item(item)
        self._refresh_empty()
        self._virtual.invalidate()

    def items(self) -> list[ListboxItem]:
        """返回所有顶层 item 列表副本。

        Returns:
            list[ListboxItem]: 当前列表项（含分组内项）。
        """
        return list(self._items)

    def visible_content_height(self) -> int:
        """返回未隐藏条目的内容总高度；无可见条目时按空态占位计算。

        Returns:
            含外边距与条目间距的像素高度。
        """

        def measure(layout, nested=None):
            if layout is self._list_v and self._virtual.active:
                rows = [item for item in self._items if item not in self._virtual.hidden]
                if not rows:
                    return self._empty_widget.sizeHint().height()
                return sum(
                    max(item.minimumHeight(), min(item.maximumHeight(), item.sizeHint().height()))
                    for item in rows
                ) + max(0, len(rows) - 1) * max(0, layout.spacing())
            margins = layout.contentsMargins()
            widgets = [layout.itemAt(i).widget() for i in range(layout.count())]
            widgets = [w for w in widgets if w is not None and not w.isHidden()]
            if layout is self._list_v and not widgets:
                widgets = [self._empty_widget]
            height = sum(
                measure(self._list_v) if w is nested else w.sizeHint().height() for w in widgets
            )
            height += max(0, len(widgets) - 1) * max(0, layout.spacing())
            return int(height + margins.top() + margins.bottom())

        return measure(self._outer, self._list)

    def item_by_key(self, key: str) -> ListboxItem | None:
        """按 key 查找 item。

        Args:
            key: 目标 item 的 key。

        Returns:
            ListboxItem | None: 命中的 item 或 None。
        """
        for it in self._items:
            if it.key() == key:
                return it
        return None

    def _attach_item(self, it: ListboxItem):
        """把 item 接入 Listbox：同步禁用/选中态、注入 toggle 守卫、连接信号。

        Args:
            it: 待接入的 ListboxItem。
        """
        if it.key() in self._disabled_keys:
            it.set_disabled(True)
        if it.key() in self._selected_keys and self._selection_mode != "none":
            it.set_selected(True)
        # 注入"点击是否被拒"判定 —— 必选场景下从源头阻断 Qt 内置 toggle
        it._toggle_guard = self._should_block_item_toggle
        it.activated.connect(self._on_item_activated)

    # ------------------------------------------------------------
    # 选中 / 禁用 API
    # ------------------------------------------------------------
    def selection_mode(self) -> str:
        """返回当前选中模式。

        Returns:
            str: none / single / multiple。
        """
        return self._selection_mode

    def set_selection_mode(self, mode: str):
        """设置选中模式（非法值忽略）。

        Args:
            mode: none / single / multiple；切到 none 会清空全部选中态。
        """
        if mode not in self.VALID_SELECTION_MODES:
            return
        self._selection_mode = mode
        if mode == "none":
            self._selected_keys.clear()
            for it in self._items:
                it.set_selected(False)
        self._propagate_style()

    def disallow_empty_selection(self) -> bool:
        """是否启用必选（禁止清空选择）。

        Returns:
            bool: True 表示至少保留一项被选中。
        """
        return self._disallow_empty_selection

    def set_disallow_empty_selection(self, v: bool):
        """设置是否必选。

        Args:
            v: True 启用必选。"""
        self._disallow_empty_selection = bool(v)

    def selected_keys(self) -> set[str]:
        """返回当前选中 key 的副本。"""
        return set(self._selected_keys)

    def set_selected_keys(self, keys: Iterable[str]):
        """以编程方式设置选中集合。

        Args:
            keys: 要选中的 key 集合。

        Note:
            single 模式只保留首个 key；none 模式下调用无效。
        """
        keys = set(keys)
        if self._selection_mode == "none":
            return
        if self._selection_mode == "single" and len(keys) > 1:
            keys = {next(iter(keys))}

        old = set(self._selected_keys)
        self._selected_keys = keys

        for it in self._items:
            if it._key in keys or it._is_selected:
                it.set_selected(it._key in keys)
        if old != keys:
            self.selection_changed.emit(set(self._selected_keys))

    def disabled_keys(self) -> set[str]:
        """返回当前禁用 key 的副本。"""
        return set(self._disabled_keys)

    def set_disabled_keys(self, keys: Iterable[str]):
        """设置禁用 key 集合并刷新各项 enabled 状态。

        Args:
            keys: 要禁用的 key 集合。
        """
        self._disabled_keys = set(keys)
        for it in self._items:
            it.set_disabled(it.key() in self._disabled_keys)

    def is_disabled(self) -> bool:
        """返回整个列表是否禁用。

        Returns:
            bool: True 表示整体禁用（半透明）。
        """
        return self._is_disabled

    def set_is_disabled(self, v: bool):
        """设置整个列表禁用态（整体半透明，保留键盘焦点语义）。

        Args:
            v: True 禁用。"""
        self._is_disabled = bool(v)
        # opacity effect 一刀切，不动 enabled 保留键盘焦点语义
        if not hasattr(self, "_disabled_effect"):
            self._disabled_effect = QGraphicsOpacityEffect(self)
        self._disabled_effect.setOpacity(0.5 if self._is_disabled else 1.0)
        self.setGraphicsEffect(self._disabled_effect if self._is_disabled else None)
        for it in self._items:
            it.setEnabled(not self._is_disabled and it.key() not in self._disabled_keys)
        self._virtual.invalidate()

    # ------------------------------------------------------------
    # 动态属性 setter
    # ------------------------------------------------------------
    def set_variant(self, v: str):
        """设置视觉变体（非法值忽略）。

        Args:
            v: solid/shadow/bordered/flat/faded/light。
        """
        if v not in self.VALID_VARIANTS:
            return
        self._variant = v
        self._propagate_style()

    def set_color(self, c: str):
        """设置主题色（非法值忽略）。

        Args:
            c: default/primary/secondary/success/warning/danger。
        """
        if c not in self.VALID_COLORS:
            return
        self._color = c
        self._propagate_style()

    def set_size(self, s: str):
        """设置尺寸档位并同步外层/列表 layout 与空态高度。

        Args:
            s: sm / md / lg。
        """
        if s not in self.VALID_SIZES:
            return
        self._size = s
        cfg = LISTBOX_SIZES.get(s, LISTBOX_SIZES["md"])
        self._outer.setContentsMargins(
            cfg["list_padding"],
            cfg["list_padding"],
            cfg["list_padding"],
            cfg["list_padding"],
        )
        self._outer.setSpacing(cfg["group_gap"])
        self._list_v.setSpacing(cfg["list_gap"])
        self._empty_label.setMinimumHeight(cfg["empty_height"])
        self._propagate_style()

    def set_radius(self, r: str | None):
        """设置圆角档位（None 回落 size token）。

        Args:
            r: RADIUS 表内档位或 "full"；非法值忽略。
        """
        # None = 回落 size token（item_radius）；"full" 是动态半高，不在 RADIUS 表内
        if r is not None and r not in RADIUS and r != "full":
            return
        self._radius = r
        self._propagate_style()

    def set_hide_selected_icon(self, v: bool):
        """设置是否隐藏选中勾选图标。

        Args:
            v: True 隐藏。"""
        self._hide_selected_icon = bool(v)
        self._propagate_style()

    def set_should_highlight_on_focus(self, v: bool):
        """设置聚焦时是否高亮。

        Args:
            v: True 启用聚焦高亮。"""
        self._highlight_on_focus = bool(v)
        self._propagate_style()

    def set_disable_animation(self, v: bool):
        """设置是否关闭过渡动画。

        Args:
            v: True 关闭动画。"""
        self._disable_animation = bool(v)
        self._propagate_style()

    # ------------------------------------------------------------
    # 样式下发
    # ------------------------------------------------------------
    def _style_kwargs(self) -> dict:
        """返回下发给 item / section 的当前统一样式参数。

        Returns:
            dict: 可直接展开传给 ``apply_style`` / ``_apply_style`` 的关键字参数。
        """
        return {
            "variant": self._variant,
            "color": self._color,
            "size": self._size,
            "radius": self._radius,
            "theme": self._theme,
            "disable_animation": self._disable_animation,
            "hide_selected_icon": self._hide_selected_icon,
            "highlight_on_focus": self._highlight_on_focus,
            "selectable": self._selection_mode != "none",
        }

    def _propagate_style(self):
        """把当前统一样式下发到全部 item 与 section，并重建空态占位。

        仅在 variant/color/size/theme 等整体样式变化时调用；追加单项只对新增项下发。
        """
        cfg = LISTBOX_SIZES.get(self._size, LISTBOX_SIZES["md"])
        self._list_v.setSpacing(cfg["list_gap"])
        self._outer.setSpacing(cfg["group_gap"])

        style = self._style_kwargs()
        for it in self._items:
            it.apply_style(**style)
        for sec in self._sections:
            sec._apply_style(**style)

        # empty 占位主题/尺寸跟随
        self._rebuild_empty_widget()
        self._virtual.invalidate()


__all__ = ["Listbox", "ListboxItem", "ListboxSection"]
