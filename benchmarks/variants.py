"""批次 0 的真实内容变体：把长文案、图标、分组、禁用项和插槽纳入夹具。

每个变体都返回一个 :class:`fixtures.Fixture`，与单组件套件使用同一套
测量方式，因此构建、首开、重开、重绘和交互指标可以直接和组件基线对照。
"""

from __future__ import annotations

import os
from collections.abc import Callable

from contents import SECTION_TITLES, asset_options, long_options, menu_options, plain_options
from fixtures import Fixture
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QWidget

import hero_side_ui as ui


def _maybe_eager(widget) -> None:
    """按环境变量决定是否立即创建弹层。

    Args:
        widget: Select 或 Autocomplete。
    """
    if os.environ.get("BENCH_EAGER_POPUP") == "1":
        widget._ensure_popup()


def _select(items: list[dict], *, selected: list[str] | None = None) -> Fixture:
    """构造带初始选中项的 Select。

    Args:
        items: 选项数据。
        selected: 初始选中键。

    Returns:
        含打开与关闭动作的场景。
    """
    widget = ui.Select(label="素材", items=items, default_selected_keys=selected or [])
    _maybe_eager(widget)
    return Fixture(widget, widget.open, widget.close)


def _autocomplete(items: list[dict]) -> Fixture:
    """构造带下拉数据的 Autocomplete。

    Args:
        items: 选项数据。

    Returns:
        含打开与关闭动作的场景。
    """
    widget = ui.Autocomplete(label="搜索素材", items=items)
    _maybe_eager(widget)
    return Fixture(widget, widget.open, widget.close)


def _listbox_grouped() -> Fixture:
    """按三个分组装配列表，每组包含禁用项与图标。

    Returns:
        带分组、禁用项和分隔线的列表场景。
    """
    widget = ui.Listbox(selection_mode="single")
    options = asset_options()
    for index, title in enumerate(SECTION_TITLES):
        section = widget.add_section(title, show_divider=index > 0)
        for raw in options[index * 4 : index * 4 + 4]:
            section.add_item(
                ui.ListboxItem(raw["label"], **{k: v for k, v in raw.items() if k != "label"})
            )
    return Fixture(
        widget, action=lambda i: widget.set_selected_keys({str(i % 12)}), action_name="更新选择"
    )


def _listbox_slots() -> Fixture:
    """用真实控件做前置与后置插槽，覆盖自定义行的装配成本。

    Returns:
        每行带图标、快捷键与标签插槽的列表场景。
    """
    widget = ui.Listbox(selection_mode="single")
    for i, raw in enumerate(asset_options()):
        end = ui.Kbd(keys=["ctrl"], size="sm") if i % 3 == 0 else ui.Chip("已用", size="sm")
        widget.add_item(
            ui.ListboxItem(
                raw["label"],
                key=raw["key"],
                description=raw["description"],
                start_content=ui.Icon(icon="heroicons--eye-solid", size="sm"),
                end_content=end,
                is_disabled=raw["is_disabled"],
            )
        )
    return Fixture(
        widget, action=lambda i: widget.set_selected_keys({str(i % 12)}), action_name="更新选择"
    )


def _dropdown(host: QWidget, items: list[dict]) -> Fixture:
    """构造挂在宿主按钮上的下拉。

    Args:
        host: 离屏宿主。
        items: 选项数据。

    Returns:
        含打开与关闭动作的浮层场景。
    """
    anchor = ui.Button("选择素材", parent=host)
    widget = ui.Dropdown(trigger=anchor, items=items, parent=host)
    _maybe_eager(widget)
    return Fixture(widget, widget.open, widget.close, in_layout=False)


def _context_menu(host: QWidget) -> Fixture:
    """构造挂载在宿主上的右键菜单。

    Args:
        host: 离屏宿主。

    Returns:
        含弹出与关闭动作的菜单场景。
    """
    anchor = ui.Button("素材操作", parent=host)
    host.layout().addWidget(anchor)
    widget = ui.ContextMenu(target=anchor, items=menu_options(), parent=host)
    return Fixture(
        widget,
        lambda: widget.popup(anchor.mapToGlobal(QPoint(5, 5))),
        widget.close,
        in_layout=False,
    )


def _menu_bar() -> Fixture:
    """构造带两组真实菜单的菜单栏。

    Returns:
        含打开首个菜单动作的场景。
    """
    options = menu_options()
    widget = ui.MenuBar(
        groups=[
            ui.MenuBarGroup("file", "&文件", options),
            ui.MenuBarGroup("edit", "&编辑", options),
        ]
    )
    return Fixture(widget, lambda: widget.open_menu("file"), widget.close_menu)


def _listbox_minimal() -> Fixture:
    """构造仅含文字与副标题的两行列表，作为插槽成本的对照。

    Returns:
        无图标、无插槽的短列表场景。
    """
    widget = ui.Listbox(selection_mode="single")
    widget.add_item("角色_林蹊_默认套装", key="0", description="PBR · 4K 贴图")
    widget.add_item("环境_废弃信号塔_夜间_雨水积水面反光_最终交付版", key="1")
    return Fixture(widget)


CASES: dict[str, Callable[[QWidget], Fixture]] = {
    "select-asset": lambda host: _select(asset_options(), selected=["0"]),
    "select-plain": lambda host: _select(plain_options()),
    "select-empty": lambda host: _select([]),
    "select-long": lambda host: _select(long_options()),
    "autocomplete-asset": lambda host: _autocomplete(asset_options()),
    "autocomplete-plain": lambda host: _autocomplete(plain_options()),
    "autocomplete-empty": lambda host: _autocomplete([]),
    "autocomplete-long": lambda host: _autocomplete(long_options()),
    "listbox-grouped": lambda host: _listbox_grouped(),
    "listbox-slots": lambda host: _listbox_slots(),
    "listbox-minimal": lambda host: _listbox_minimal(),
    "dropdown-asset": lambda host: _dropdown(host, asset_options()),
    "dropdown-plain": lambda host: _dropdown(host, plain_options()),
    "contextmenu-asset": _context_menu,
    "menubar-asset": lambda host: _menu_bar(),
}

NAMES = tuple(CASES)


def make_variant(name: str, host: QWidget) -> Fixture:
    """按名称构造一个真实内容变体场景。

    Args:
        name: 变体名，须在 :data:`NAMES` 内。
        host: 离屏宿主。

    Returns:
        组件、挂载方式与可执行交互。
    """
    if name not in CASES:
        raise KeyError(f"未知变体 {name}")
    return CASES[name](host)
