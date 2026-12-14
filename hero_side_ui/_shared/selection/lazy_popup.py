"""Select 与 Autocomplete 共用的闭合态数据模型与弹层按需物化。

闭合时组件只持有条目数据（key / label 与原始描述）和选中状态；弹层、滚动区和
Listbox 在第一次真正访问（打开、读 ``items()`` 等）时才创建，之后复用。
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from PySide6.QtCore import QPoint, QTimer


def normalize_item(raw: Any, ordinal: int, item_cls: type) -> Any:
    """将条目归一成数据规格或保留原实例。

    Args:
        raw: 调用方传入的原始条目。
        ordinal: 条目序号，用于没有 key 也没有文案时生成稳定 key。
        item_cls: 列表项类（ListboxItem），由组件层注入以保持共享层不依赖组件。

    Returns:
        ListboxItem 实例原样返回（保留对象身份）；其余形态返回含已解析
        ``key`` 与 ``label`` 的字典。
    """
    if isinstance(raw, item_cls):
        return raw
    if isinstance(raw, dict):
        spec = dict(raw)
        label = spec.get("label", "")
        key = spec.get("key")
        spec["label"] = label
        spec["key"] = key if key is not None else (label if label else f"item_{ordinal}")
        return spec
    if isinstance(raw, tuple) and len(raw) >= 2:
        return {"key": raw[0], "label": raw[1]}
    return {"key": str(raw), "label": str(raw)}


def spec_key(spec: Any) -> str:
    """返回条目规格的 key。

    Args:
        spec: :func:`normalize_item` 的结果。

    Returns:
        条目 key。
    """
    return spec["key"] if isinstance(spec, dict) else spec.key()


def spec_label(spec: Any) -> str:
    """返回条目规格的显示文案。

    Args:
        spec: :func:`normalize_item` 的结果。

    Returns:
        条目 label。
    """
    return spec["label"] if isinstance(spec, dict) else spec.title()


def build_listbox_item(spec: Any, item_cls: type) -> Any:
    """把条目规格落成真实的 ListboxItem。

    Args:
        spec: :func:`normalize_item` 的结果。
        item_cls: 列表项类（ListboxItem），由组件层注入。

    Returns:
        ListboxItem；规格本身就是实例时原样返回。
    """
    if not isinstance(spec, dict):
        return spec
    return item_cls(
        spec["label"],
        key=spec["key"],
        description=spec.get("description", ""),
        start_content=spec.get("start_content"),
        end_content=spec.get("end_content"),
        shortcut=spec.get("shortcut", ""),
        is_disabled=spec.get("is_disabled", False),
        show_divider=spec.get("show_divider", False),
    )


class LazyPopupMixin:
    """弹层按需物化 mixin。

    子类实现 :meth:`_build_popup_parts` 创建弹层三件套，实现
    :meth:`_populate_popup` 把当前数据与状态同步进已创建的列表。
    ``_popover`` / ``_scroll`` / ``_listbox`` 以属性形式暴露，首次访问即物化。
    """

    _popup_built = False
    _popup_parts: tuple | None = None
    # 列表项类由组件层注入，共享层不直接依赖 components
    _item_cls: type | None = None

    @property
    def _popover(self):
        """弹层浮窗；首次访问时物化。"""
        return self._ensure_popup()[0]

    @property
    def _scroll(self):
        """弹层内的滚动阴影容器；首次访问时物化。"""
        return self._ensure_popup()[1]

    @property
    def _listbox(self):
        """弹层内的列表；首次访问时物化。"""
        return self._ensure_popup()[2]

    def _ensure_popup(self) -> tuple:
        """幂等地创建弹层并同步当前数据。

        Returns:
            (popover, scroll, listbox)。
        """
        if self._popup_parts is None:
            self._popup_parts = self._build_popup_parts()
            self._popup_built = True
            self._populate_popup()
        return self._popup_parts

    def _build_popup_parts(self) -> tuple:  # pragma: no cover - 子类实现
        """创建弹层、滚动区与列表。

        Returns:
            (popover, scroll, listbox)，此时不得访问 ``self._listbox`` 等属性。
        """
        raise NotImplementedError

    def _populate_popup(self) -> None:  # pragma: no cover - 子类实现
        """把数据、禁用与选中状态同步进刚创建的列表。"""
        raise NotImplementedError

    def _set_item_specs(self, items: Iterable[Any]) -> None:
        """替换条目数据；弹层已创建时同步重建列表。

        Args:
            items: 原始条目可迭代集合。
        """
        self._item_specs = [normalize_item(raw, i, self._item_cls) for i, raw in enumerate(items)]
        self._items_data = [
            {"key": spec_key(spec), "label": spec_label(spec)} for spec in self._item_specs
        ]

    def _label_of(self, key: str | None) -> str | None:
        """按 key 在数据模型里取文案，不触发弹层物化。

        Args:
            key: 条目 key。

        Returns:
            文案；不存在时为 None。
        """
        for data in self._items_data:
            if data["key"] == key:
                return data["label"]
        return None

    def _scroll_to_selected_item(self, key: str | None) -> None:
        """将弹层对齐到列表起始边，并在布局就绪后定位选中项。

        Args:
            key: 选中项的键。没有选中项时只复位横向位置。
        """
        scroll = self._scroll
        horizontal = scroll.horizontalScrollBar()
        horizontal.setValue(horizontal.minimum())
        if key is not None:
            # 首开时 Qt 会在 show() 之后更新滚动范围。
            QTimer.singleShot(0, self, lambda: self._ensure_selected_row_visible(key))

    def _ensure_selected_row_visible(self, key: str) -> None:
        """沿纵轴把选中项完整滚入视口。

        Args:
            key: 需要显示的选中项键值。
        """
        if not self.is_open():
            return
        scroll = self._scroll
        item = self._listbox.item_by_key(key)
        if item is not None and not item.isHidden():
            top = item.mapTo(scroll.widget(), QPoint()).y()
            vertical = scroll.verticalScrollBar()
            viewport_top = vertical.value()
            viewport_bottom = viewport_top + scroll.viewport().height()
            if top < viewport_top:
                vertical.setValue(top)
            elif top + item.height() > viewport_bottom:
                vertical.setValue(top + item.height() - scroll.viewport().height())

    def items(self) -> list:
        """返回列表条目（需要真实 QWidget，会物化弹层）。

        Returns:
            ListboxItem 列表。
        """
        return self._listbox.items()

    def item_by_key(self, key: str):
        """按 key 返回条目控件（会物化弹层）。

        Args:
            key: 目标 key。

        Returns:
            ListboxItem；不存在时为 None。
        """
        return self._listbox.item_by_key(key)
