"""Table 行渲染引擎：行槽池承载行复用与虚拟化。

非虚拟化翻页原地改写复用行槽；虚拟化只为可视区+缓冲建固定槽，上下
spacer 撑滚动总高，代价是行高统一。宿主需提供 _columns/_grid 等字段。
"""

from __future__ import annotations

from weakref import ref

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QSizePolicy, QSpacerItem, QWidget

from ..checkbox import Checkbox
from ._cell import _TableCell


class _VirtualBody(QWidget):
    """承载绝对行坐标的可见单元格。"""

    def __init__(self, renderer, parent):
        """绑定行引擎。

        Args:
            renderer: 管理可见行的引擎。
            parent: 表格网格宿主。
        """
        super().__init__(parent)
        self._renderer = ref(renderer)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)

    def resizeEvent(self, event):
        """列宽改变后重新定位当前行槽。

        Args:
            event: Qt 尺寸事件。
        """
        super().resizeEvent(event)
        renderer = self.renderer
        if renderer is not None:
            QTimer.singleShot(0, self, renderer._position_virtual_cells)

    @property
    def renderer(self):
        """读取归表格所有的渲染引擎。"""
        return self._renderer()


class _RowSlot:
    """一个可复用的数据行：可选 checkbox + 各列 cell。"""

    __slots__ = ("cells", "checkbox", "checkbox_holder", "grid_row", "row_key", "widths")

    def __init__(self):
        """创建空行槽，初始化 checkbox 与各列 cell 容器。"""
        self.checkbox: Checkbox | None = None
        self.checkbox_holder: QWidget | None = None
        self.cells: dict[str, _TableCell] = {}
        self.row_key: str | None = None
        self.grid_row: int | None = None
        self.widths = {}


class _RowRenderer:
    """数据行渲染引擎，owner 为 Table。"""

    def __init__(self, owner):
        """绑定 Table 持有者并初始化行槽池。

        Args:
            owner: 提供 _columns、_grid 等字段的 Table 实例。
        """
        self.owner = owner
        self._pool: list[_RowSlot] = []
        self._structure_sig = None  # 列 + 是否多选 的结构签名
        self._has_cb = False  # 当前结构是否含 checkbox 列
        self._col_offset = 0
        # 虚拟化 spacer（懒建）
        self._top_spacer: QWidget | None = None
        self._bottom_spacer: QWidget | None = None
        self._first_visible = 0  # 虚拟化：当前窗口首行在全量数据中的下标
        self._body = None
        self._column_guides = []
        self._simple_content = True
        self._positioned_columns = None

    # ------------------------------------------------------------
    # 结构管理
    # ------------------------------------------------------------
    def _structure_signature(self):
        """返回列定义与多选模式组成的结构签名。"""
        return (
            tuple((c["key"], c["align"]) for c in self.owner._columns),
            self.owner._selection_mode == "multiple",
            self.owner._is_virtualized
            and self.owner._full_width
            and self.owner._render_cell is None
            and self._simple_content,
        )

    def reset(self):
        """彻底销毁所有行槽与 spacer（列定义/选择模式变化时）。"""
        grid = self.owner._grid
        for slot in self._pool:
            for w in self._slot_widgets(slot):
                grid.removeWidget(w)
                w.hide()
                w.deleteLater()
        self._pool.clear()
        if self._body is not None:
            grid.removeWidget(self._body)
            self._body.hide()
            self._body.deleteLater()
            self._body = None
        for guide in self._column_guides:
            grid.removeItem(guide)
        self._column_guides = []
        self._positioned_columns = None
        for sp in (self._top_spacer, self._bottom_spacer):
            if sp is not None:
                grid.removeWidget(sp)
                sp.hide()
                sp.deleteLater()
        self._top_spacer = None
        self._bottom_spacer = None
        self._structure_sig = None

    @staticmethod
    def _slot_widgets(slot: _RowSlot):
        """返回行槽中所有需要挂到网格的 widget。

        Args:
            slot: 目标行槽。

        Returns:
            各列 cell 与可选 checkbox holder 组成的列表。
        """
        ws = list(slot.cells.values())
        if slot.checkbox_holder is not None:
            ws.append(slot.checkbox_holder)
        return ws

    def _ensure_structure(self):
        """结构签名变化时销毁旧行槽并重建结构标记。"""
        sig = self._structure_signature()
        if sig != self._structure_sig:
            self.reset()
            self._structure_sig = sig
            self._has_cb = self.owner._selection_mode == "multiple"
            self._col_offset = 1 if self._has_cb else 0

    # ------------------------------------------------------------
    # 行槽创建 / 定位
    # ------------------------------------------------------------
    def _create_slot(self, slot_index: int) -> _RowSlot:
        """按槽位下标新建一个行槽并挂入网格。

        Args:
            slot_index: 槽位下标，用于计算网格行号。

        Returns:
            新建并加入池的 _RowSlot。

        Note:
            checkbox 必须带 parent=grid_host，否则无父 widget 会瞬间变顶层窗口。
        """
        owner = self.owner
        grid = owner._grid
        parent = self._body if self._body is not None else owner._grid_host
        slot = _RowSlot()
        grid_row = slot_index + 2  # +1 留给 header(row0)，+1 留给 top spacer(row1)

        if self._has_cb:
            # 必须带 parent=grid_host：无父 widget 会瞬间变顶层窗口，
            # Windows 上批量创建行槽时闪出一堆原生空白窗口。
            cb = Checkbox(
                color=owner._color,
                size=owner._size,
                theme="auto",
                disable_animation=owner._disable_animation,
                parent=parent,
            )
            cb.clicked.connect(lambda *_a, s=slot: owner._on_checkbox_clicked(s.row_key))
            holder = owner._checkbox_holder(
                cb, (lambda s=slot: owner._on_checkbox_clicked(s.row_key))
            )
            slot.checkbox = cb
            slot.checkbox_holder = holder
            if self._body is None:
                grid.addWidget(holder, grid_row, 0)
            else:
                holder.setParent(self._body)

        for ci, col in enumerate(owner._columns):
            cell = _TableCell(None, align=col["align"], parent=parent)
            cell.bind_row(None, owner._on_cell_hover, owner._on_row_clicked)
            slot.cells[col["key"]] = cell
            if self._body is None:
                grid.addWidget(cell, grid_row, ci + self._col_offset)

        slot.grid_row = grid_row
        self._pool.append(slot)
        return slot

    def _ensure_slot_count(self, n: int):
        """池中行槽数补足到至少 n（只增不减，多余的靠 hide 隐藏）。"""
        while len(self._pool) < n:
            self._create_slot(len(self._pool))

    # ------------------------------------------------------------
    # 渲染
    # ------------------------------------------------------------
    def render(self):
        """非虚拟化：渲染全部行，复用行槽。"""
        self._ensure_structure()
        self._first_visible = 0
        self._set_spacers(0, 0)
        keys = self.owner._row_order
        self._ensure_slot_count(len(keys))
        for i, slot in enumerate(self._pool):
            if i < len(keys):
                self._fill_slot(slot, keys[i], abs_index=i, total=len(keys))
                self._show_slot(slot, True)
            else:
                self._show_slot(slot, False)
        self._publish_maps(keys, range(len(keys)))

    def render_window(self, first_visible: int, visible_count: int, total: int, *, force=False):
        """复用重叠窗口的行，仅绑定新进入窗口或失效的数据。

        Args:
            first_visible: 窗口首行的绝对下标。
            visible_count: 可见行与缓冲行的总数。
            total: 数据行总数。
            force: 数据或外观变化时重新绑定全部行。

        Returns:
            本次重新绑定的行键集合。
        """
        if force:
            self._simple_content = not any(
                isinstance(value, QWidget) or any(char in str(value) for char in "<>&\n\r\t")
                for row in self.owner._row_data.values()
                for value in row.values()
            )
        self._ensure_structure()
        self._first_visible = first_visible
        if self._structure_sig[2] and self._body is None:
            self._body = _VirtualBody(self, self.owner._grid_host)
            self.owner._grid.addWidget(
                self._body, 2, 0, 1, max(1, len(self.owner._columns) + self._col_offset)
            )
            for ci in range(len(self.owner._columns)):
                guide = QSpacerItem(0, 0, QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
                self._column_guides.append(guide)
                self.owner._grid.addItem(guide, 1, ci + self._col_offset)
        keys = self.owner._row_order
        self._ensure_slot_count(visible_count)
        rendered_indices = range(first_visible, min(first_visible + visible_count, total))
        window_keys = keys[first_visible : first_visible + visible_count]
        retained = {slot.row_key: slot for slot in self._pool if slot.row_key in window_keys}
        available = iter(slot for slot in self._pool if slot.row_key not in retained)
        active = []
        changed = set()
        for abs_index, key in zip(rendered_indices, window_keys, strict=True):
            slot = retained.get(key)
            if slot is None:
                slot = next(available)
            if force or slot.row_key != key:
                self._fill_slot(slot, key, abs_index=abs_index, total=total)
                if force or any(widget.isHidden() for widget in self._slot_widgets(slot)):
                    self._show_slot(slot, True)
                changed.add(key)
            active.append(slot)
        unused = list(available)
        for slot in unused:
            self._show_slot(slot, False)
        self._pool = active + unused
        row_h = self.owner._virtual_row_height()
        if self._body is None:
            for index, slot in enumerate(active):
                grid_row = first_visible + index + 2
                if slot.grid_row != grid_row:
                    for ci, cell in enumerate(slot.cells.values()):
                        self.owner._grid.addWidget(cell, grid_row, ci + self._col_offset)
                    if slot.checkbox_holder is not None:
                        self.owner._grid.addWidget(slot.checkbox_holder, grid_row, 0)
                    slot.grid_row = grid_row
            self._set_spacers(
                first_visible * row_h,
                max(0, total - first_visible - len(active)) * row_h,
                bottom_row=total + 2,
            )
        else:
            height = total * row_h
            if self._body.height() != height:
                self._body.setFixedHeight(height)
            resized = False
            for ci, column in enumerate(self.owner._columns):
                width = max(
                    (slot.widths[column["key"]] for slot in active),
                    default=0,
                )
                if self._column_guides[ci].sizeHint().width() != width:
                    self._column_guides[ci].changeSize(
                        width, 0, QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed
                    )
                    resized = True
            if resized:
                self.owner._grid.invalidate()
                self.owner._grid.activate()
            self._position_virtual_cells()
        self._publish_maps(keys, rendered_indices)
        return changed

    def _position_virtual_cells(self):
        """按表头实际列坐标放置真实单元格，重叠行保持位置。"""
        if self._body is None:
            return
        grid = self.owner._grid
        row_height = self.owner._virtual_row_height()
        columns = [
            grid.cellRect(2, ci + self._col_offset) for ci in range(len(self.owner._columns))
        ]
        checkbox_rect = grid.cellRect(2, 0) if self._has_cb else None
        if self.owner.layoutDirection() == Qt.LayoutDirection.RightToLeft:
            for rect in columns + ([checkbox_rect] if checkbox_rect is not None else []):
                rect.moveLeft(self.owner._grid_host.width() - rect.right() - 1)
        signature = (columns, checkbox_rect, self._body.x(), row_height)
        columns_changed = signature != self._positioned_columns
        self._positioned_columns = signature
        for index, slot in enumerate(self._pool):
            absolute_row = self._first_visible + index
            if not columns_changed and slot.grid_row == absolute_row + 2:
                continue
            slot.grid_row = absolute_row + 2
            y = absolute_row * row_height
            if slot.checkbox_holder is not None:
                rect = checkbox_rect
                slot.checkbox_holder.setGeometry(
                    rect.x() - self._body.x(), y, rect.width(), row_height
                )
            for ci, cell in enumerate(slot.cells.values()):
                rect = columns[ci]
                cell.setGeometry(rect.x() - self._body.x(), y, rect.width(), row_height)

    def _fill_slot(self, slot: _RowSlot, row_key: str, *, abs_index: int, total: int):
        """把一行数据填入指定行槽并刷新各单元格状态。

        Args:
            slot: 目标行槽。
            row_key: 行 key。
            abs_index: 该行在全量数据中的绝对下标。
            total: 全量数据总行数。
        """
        owner = self.owner
        slot.row_key = row_key
        is_multi = owner._selection_mode == "multiple"
        n_cols = len(owner._columns)
        for ci, col in enumerate(owner._columns):
            cell = slot.cells.get(col["key"])
            if cell is None:
                continue
            cell.rebind_row(row_key)
            cell.update_content(owner._make_cell_content(row_key, col["key"]))
            cell.apply_style(
                color=owner._color,
                size=owner._size,
                theme=owner._theme,
                radius=owner._radius,
                is_striped=owner._is_striped,
                is_compact=owner._is_compact,
                is_multi=is_multi,
                align=col["align"],
                disable_animation=owner._disable_animation,
            )
            cell.set_position(
                is_first_row=(abs_index == 0),
                is_last_row=(abs_index == total - 1),
                is_first_col=(ci == 0),
                is_last_col=(ci == n_cols - 1),
            )
            if self._body is not None:
                margins = cell._layout.contentsMargins()
                content = cell.content()
                slot.widths[col["key"]] = (
                    QFontMetrics(content.font()).horizontalAdvance(content.text())
                    + margins.left()
                    + margins.right()
                    if content is not None
                    else margins.left() + margins.right()
                )
        if slot.checkbox is not None:
            slot.checkbox.set_color(owner._color)
            slot.checkbox.setEnabled(row_key not in owner._disabled_keys)

    def _show_slot(self, slot: _RowSlot, visible: bool):
        """显示或隐藏行槽中的全部 widget。

        Args:
            slot: 目标行槽。
            visible: 是否可见；隐藏时清空 row_key。
        """
        if not visible:
            slot.row_key = None
        for w in self._slot_widgets(slot):
            w.setVisible(visible)

    def _publish_maps(self, keys, rendered_indices):
        """把已渲染行的 cell 与 checkbox 发布到 owner 的映射表。

        Args:
            keys: 当前行 key 序列，本实现不读取。
            rendered_indices: 已渲染行的绝对下标序列，本实现不读取。

        Note:
            映射仅取自仍持有 row_key 的行槽，隐藏槽的 row_key 已被清空。
        """
        owner = self.owner
        cells: dict[str, dict] = {}
        cbs: dict[str, Checkbox] = {}
        for slot in self._pool:
            if slot.row_key is None:
                continue
            cells[slot.row_key] = dict(slot.cells)
            if slot.checkbox is not None:
                cbs[slot.row_key] = slot.checkbox
        owner._cells = cells
        owner._row_checkboxes = cbs

    # ------------------------------------------------------------
    # spacer（仅虚拟化时撑滚动总高）
    # ------------------------------------------------------------
    def _make_spacer(self, grid_row: int) -> QWidget:
        """在指定网格行创建跨列的透明 spacer。

        Args:
            grid_row: 网格行号。

        Returns:
            新建的 spacer QWidget。
        """
        sp = QWidget(self.owner._grid_host)
        sp.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        span = max(1, len(self.owner._columns) + self._col_offset)
        self.owner._grid.addWidget(sp, grid_row, 0, 1, span)
        return sp

    def _set_spacers(self, top_h: int, bottom_h: int, *, bottom_row=None):
        """按上下留白高度设置虚拟化 spacer 的尺寸与可见性。

        Args:
            top_h: 顶部留白高度。
            bottom_h: 底部留白高度。
            bottom_row: 底部占位的网格行号，缺省放在池尾。

        Note:
            上下高度都为 0 且尚未建 spacer 时直接返回，避免非虚拟化场景产生开销。
        """
        # 非虚拟化（top/bottom 都 0）且从未建 spacer → 不创建，省开销
        if top_h <= 0 and bottom_h <= 0 and self._top_spacer is None:
            return
        if self._top_spacer is None:
            self._top_spacer = self._make_spacer(1)
        bottom_row = 2 + len(self._pool) if bottom_row is None else bottom_row
        if self._bottom_spacer is None:
            self._bottom_spacer = self._make_spacer(bottom_row)
        else:
            span = max(1, len(self.owner._columns) + self._col_offset)
            item = self.owner._grid.itemAtPosition(bottom_row, 0)
            if item is None or item.widget() is not self._bottom_spacer:
                self.owner._grid.addWidget(self._bottom_spacer, bottom_row, 0, 1, span)
        self._top_spacer.setFixedHeight(max(0, int(top_h)))
        self._bottom_spacer.setFixedHeight(max(0, int(bottom_h)))
        self._top_spacer.setVisible(top_h > 0)
        self._bottom_spacer.setVisible(bottom_h > 0)
