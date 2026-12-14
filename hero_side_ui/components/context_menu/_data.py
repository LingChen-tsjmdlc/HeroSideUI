"""校验菜单树的字段、键和所有权，并创建菜单节点。"""

from __future__ import annotations

import weakref

from PySide6.QtWidgets import QWidget
from shiboken6 import isValid

from .item import ContextMenuItem, validate_regions


def live(ref):
    """读取弱引用指向的有效 Qt 对象。

    Args:
        ref: 待读取的弱引用；允许为 None。

    Returns:
        仍有效的 Qt 对象；引用或对象失效时返回 None。
    """
    value = ref() if ref is not None else None
    return value if value is not None and isValid(value) else None


def tree_items(entries):
    """按深度优先顺序遍历整棵菜单树。

    Args:
        entries: 当前层的菜单项或分组。

    Yields:
        按树顺序排列的菜单项，不包含分组容器。
    """
    from .section import ContextMenuSection

    stack = list(reversed(entries))
    while stack:
        entry = stack.pop()
        if isinstance(entry, ContextMenuSection):
            stack.extend(reversed(entry.items()))
        else:
            yield entry
            stack.extend(reversed(entry.children()))


def level_items(entries):
    """展开当前层分组，读取当前层菜单项。

    Args:
        entries: 当前层的菜单项或分组。

    Returns:
        当前层菜单项列表，不递归展开子菜单。
    """
    from .section import ContextMenuSection

    return [
        item
        for entry in entries
        for item in (entry.items() if isinstance(entry, ContextMenuSection) else [entry])
    ]


def prepare_entries(
    values, *, menu=None, container=None, reserved_keys=(), claims=None, validate_only=False
):
    """完整校验菜单树后创建并挂接节点。

    Args:
        values: 字符串、二元组、字典、菜单项或分组组成的序列。
        menu: 允许继续持有既有节点的菜单。
        container: 当前层的所有权容器。
        reserved_keys: 已由其他节点占用的键。
        claims: 可选的节点和控件身份集合，用于跨菜单查重。
        validate_only: 只校验数据，跳过创建与所有权变更。

    Returns:
        校验通过的节点列表，仅校验时字典和子序列保留为规范化数据。

    Raises:
        TypeError: 菜单项类型、区域类型或字段不合法。
        ValueError: 键重复、缺少显式键、节点失效或所有权冲突。
    """
    from .section import ContextMenuSection

    keys = set(reserved_keys)
    nodes, widgets = (set(), set()) if claims is None else claims

    def inspect(values, expected_container):
        """递归校验输入节点并生成规范字段。"""
        result = []
        for value in values:
            if isinstance(value, (ContextMenuItem, ContextMenuSection)):
                if not isValid(value):
                    raise ValueError("menu item has been destroyed")
                if id(value) in nodes:
                    raise ValueError("a menu item or section can only appear once")
                nodes.add(id(value))
                owner = live(value._menu_ref)
                if owner is not None and owner is not menu:
                    raise ValueError("menu item already belongs to another menu")
                parent = live(value._container_ref)
                if parent is not None and parent is not expected_container:
                    raise ValueError("menu item already belongs to another container")
                if isinstance(value, ContextMenuSection):
                    inspect(value.items(), value)
                else:
                    check_key(value.key())
                    for region in value._regions.values():
                        if region is not None:
                            check_widget(region)
                    inspect(value.children(), value)
                result.append(value)
                continue
            if isinstance(value, str):
                value = {"content": value}
            elif isinstance(value, tuple):
                if len(value) != 2:
                    raise TypeError("menu tuples must contain (key, content)")
                value = {"key": value[0], "content": value[1]}
            elif isinstance(value, dict):
                value = dict(value)
            else:
                raise TypeError("items must be strings, pairs, dictionaries or ContextMenuItem")
            label = value.pop("label", value.pop("title", None))
            value.setdefault("content", label)
            allowed = {
                "key",
                "icon",
                "icon_only",
                "start_widget",
                "content",
                "end_widget",
                "shortcut",
                "description",
                "preview",
                "is_disabled",
                "show_divider",
                "color",
                "close_on_select",
                "children",
            }
            if value.keys() - allowed:
                raise TypeError(f"unknown menu item fields: {sorted(value.keys() - allowed)}")
            preview = value.get("preview")
            if preview is not None and not isinstance(preview, (str, QWidget)):
                raise TypeError("preview must be a string or a QWidget")
            validate_regions(
                icon_only=bool(value.get("icon_only", False)),
                **{
                    name: value.get(name)
                    for name in ("icon", "start_widget", "content", "end_widget", "shortcut")
                },
            )
            key = value.get("key")
            if key is None:
                content = value["content"]
                if not isinstance(content, str) or not content:
                    raise ValueError("an explicit key is required for empty or widget content")
                key = content
            value["key"] = key
            check_key(key)
            for region in (
                value.get("start_widget"),
                value.get("content"),
                value.get("end_widget"),
            ):
                if isinstance(region, QWidget):
                    ContextMenuItem._check_region_owner(region)
                    check_widget(region)
            value["children"] = inspect(value.get("children") or [], None)
            result.append(value)
        return result

    def check_key(key):
        """校验键的类型与整棵菜单树中的唯一性。"""
        if not isinstance(key, str):
            raise TypeError("key must be a string")
        if key in keys:
            raise ValueError(f"duplicate menu key: {key!r}")
        keys.add(key)

    def check_widget(widget):
        """校验自定义控件没有被多个区域重复使用。"""
        if id(widget) in widgets:
            raise ValueError("a widget can only occupy one menu region")
        widgets.add(id(widget))

    checked = inspect(list(values), container)
    if validate_only:
        return checked

    return materialize_entries(checked, container)


def materialize_entries(values, parent, *, defer_style=False):
    """根据已校验字段创建节点并记录所属容器。

    Args:
        values: ``prepare_entries(validate_only=True)`` 的结果，字典会被创建为菜单项。
        parent: 当前层的所有权容器。
        defer_style: 是否把首次样式交给菜单控制器统一下发。

    Returns:
        节点列表；已是节点的条目原样保留。
    """
    result = []
    for value in values:
        if isinstance(value, dict):
            options = dict(value)
            children = options.pop("children")
            entry = ContextMenuItem(**options, _defer_style=defer_style)
            if children:
                entry._children = materialize_entries(children, entry, defer_style=defer_style)
                if not defer_style:
                    entry.set_submenu_side(entry._submenu_side)
                    entry._rebuild_layout()
        else:
            entry = value
        entry._container_ref = weakref.ref(parent) if parent is not None else None
        if isinstance(parent, QWidget) and not defer_style:
            entry.setParent(parent)
        result.append(entry)
    return result


def leaf_keys(entries):
    """按树顺序列出叶子项的键，兼容尚未创建节点的校验结果。

    Args:
        entries: 节点、分组或 ``validate_only`` 产生的规范化字典。

    Returns:
        没有子菜单的菜单项键列表。
    """
    from .section import ContextMenuSection

    result = []
    stack = list(reversed(entries))
    while stack:
        entry = stack.pop()
        if isinstance(entry, ContextMenuSection):
            stack.extend(reversed(entry.items()))
            continue
        children = (entry.get("children") if isinstance(entry, dict) else entry.children()) or []
        if not children:
            result.append(entry["key"] if isinstance(entry, dict) else entry.key())
        stack.extend(reversed(children))
    return result
