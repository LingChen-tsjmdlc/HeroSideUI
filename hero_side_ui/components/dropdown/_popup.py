"""Dropdown 弹层的按需构建与数据规格。"""

from __future__ import annotations

from ..._shared.selection.lazy_popup import LazyPopupMixin, build_listbox_item, normalize_item
from ..listbox import Listbox, ListboxItem
from ..popover import Popover, PopoverContent
from ..scroll_shadow import ScrollShadow


class _DropdownPopupMixin(LazyPopupMixin):
    """创建弹层并同步闭合期间更新的数据和样式。"""

    _item_cls = ListboxItem

    def _build_popup_parts(self) -> tuple:
        """按当前状态创建弹层三件套。

        Returns:
            (popover, scroll, listbox)。
        """
        theme = self._theme_mode
        popover = Popover(
            color="default",
            placement=self._placement,
            allow_flip=self._allow_flip,
            shadow=self._shadow,
            radius=self._popover_radius(),
            backdrop=self._backdrop,
            trigger_scale_on_open=False,
            disable_animation=self._disable_animation,
            theme=theme,
        )
        popover.set_fade_durations(140, 100)
        popover.attach(self._trigger, event="manual")

        pop_content = PopoverContent()
        pop_content.layout().setContentsMargins(0, 0, 0, 0)
        pop_content.layout().setSpacing(0)
        scroll = ScrollShadow(orientation="vertical", size=48, hide_scrollbar=True, theme=theme)
        pop_content.layout().addWidget(scroll)

        listbox = Listbox(
            variant=self._variant,
            color=self._color,
            size=self._size,
            radius=self._radius,
            selection_mode=self._selection_mode,
            disabled_keys=self._disabled_keys,
            selected_keys=self._selected_keys,
            disallow_empty_selection=self._disallow_empty_selection,
            empty_content=self._empty_content,
            hide_selected_icon=self._hide_selected_icon,
            should_highlight_on_focus=True,
            disable_animation=self._disable_animation,
            top_content=self._top_content,
            bottom_content=self._bottom_content,
            theme=theme,
        )
        scroll.add_widget(listbox)
        listbox.action.connect(self._on_action)
        listbox.selection_changed.connect(self._on_selection_changed)
        popover.set_content(pop_content)
        popover.opened.connect(lambda: self._on_open_changed(True))
        popover.closed.connect(lambda: self._on_open_changed(False))
        return popover, scroll, listbox

    def _populate_popup(self) -> None:
        """把条目、禁用、选中与单项配色同步进刚创建的列表。"""
        listbox = self._popup_parts[2]
        listbox.replace_items(build_listbox_item(spec, ListboxItem) for spec in self._item_specs)
        listbox.set_disabled_keys(self._disabled_keys)
        if self._selection_mode != "none" and self._selected_keys:
            listbox.set_selected_keys(self._selected_keys)
        self._apply_item_color_overrides()
        self._refresh_menu_height(prefer_below=self._is_open)

    def _register_item_options(self, raw) -> None:
        """按条目键登记配色与选中后关闭选项。

        Args:
            raw: 原始条目；非 dict 忽略。
        """
        if not isinstance(raw, dict):
            return
        key = raw.get("key")
        color = raw.get("color")
        if color in self.VALID_COLORS and key is not None:
            self._item_colors[key] = color
        if "close_on_select" in raw and key is not None:
            self._item_close_on_select[key] = bool(raw["close_on_select"])

    def _prepare_specs(self, items) -> None:
        """登记单项选项并替换条目数据。

        Args:
            items: 原始条目可迭代集合，dict 的 label 缺省回落 title。
        """
        prepared = []
        for raw in items:
            self._register_item_options(raw)
            if isinstance(raw, dict) and "label" not in raw:
                raw = {**raw, "label": raw.get("title", "")}
            prepared.append(raw)
        self._set_item_specs(prepared)

    def _append_spec(self, raw) -> None:
        """闭合态追加一条数据（仅用于不返回控件的内部路径）。

        Args:
            raw: 原始条目。
        """
        self._register_item_options(raw)
        spec = normalize_item(raw, len(self._item_specs), ListboxItem)
        self._item_specs.append(spec)
