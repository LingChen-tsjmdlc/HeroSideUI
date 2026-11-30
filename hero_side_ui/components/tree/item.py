"""定义与行控件生命周期独立的树节点。"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget


@dataclass(frozen=True, slots=True)
class TreeItem:
    """保存树节点的数据和可选内容工厂。

    Attributes:
        title: 行标题。
        key: 整棵树内唯一且稳定的非空标识。
        children: 子节点序列，接受 TreeItem 或嵌套字典。
        description: 标题下方的说明。
        icon: 可选 HeroSideUI 图标名。
        data: 随节点保存的应用数据。
        is_disabled: 是否禁用节点自身的用户操作。
        is_selectable: 是否允许选择该节点。
        start_content: 创建前置控件的无参工厂。
        end_content: 创建后置控件的无参工厂。
        is_branch: 没有子节点时也保留可展开状态。
        empty_item: 空分支展开时显示的文字或无参控件工厂，None 时不占一行。
    """

    title: str
    key: str
    children: Iterable[TreeItem | dict] = ()
    description: str = ""
    icon: str | None = None
    data: object = None
    is_disabled: bool = False
    is_selectable: bool = True
    start_content: Callable[[], QWidget] | None = None
    end_content: Callable[[], QWidget] | None = None
    is_branch: bool = False
    empty_item: str | Callable[[], QWidget] | None = None
