"""FlowLayout 新旧入口共用的测量与几何排布。"""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Iterable, Iterator
from weakref import ref

from PySide6.QtCore import QEvent, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QPixmapCache
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QLayout,
    QLayoutItem,
    QWidget,
    QWidgetItem,
)

from ..animation.paint_cache import StaticPaintCache


class _FlowPaintCache(StaticPaintCache):
    """按 Qt 的源失效通知复用长流式区域中的静止子项。"""

    def __init__(self, widget, layout):
        """将绘制源与滚动布局绑定。

        Args:
            widget: 此效果负责的子控件。
            layout: 管理效果生命周期的布局。
        """
        super().__init__(widget)
        self._layout = ref(layout)
        self._needs_snapshot = True
        self._snapshot_scale = None
        widget.installEventFilter(self)
        for child in widget.findChildren(QWidget):
            child.installEventFilter(self)

    def eventFilter(self, obj, event):
        """同步源子树的绘制与尺寸失效。

        Args:
            obj: 事件来源控件。
            event: 源子树的 Qt 事件。

        Returns:
            False，继续处理源控件的事件。
        """
        if event.type() in (
            QEvent.Type.Paint,
            QEvent.Type.Resize,
            QEvent.Type.LayoutRequest,
            QEvent.Type.FontChange,
            QEvent.Type.StyleChange,
            QEvent.Type.PaletteChange,
            QEvent.Type.Show,
            QEvent.Type.Hide,
            QEvent.Type.DevicePixelRatioChange,
        ):
            self._needs_snapshot = True
        if event.type() == QEvent.Type.ChildAdded and isinstance(event.child(), QWidget):
            event.child().installEventFilter(self)
        return False

    def sourceChanged(self, flags):
        """内容、几何或源生命周期变化时丢弃对应快照。

        Args:
            flags: Qt 的绘制源变化标志。
        """
        layout = self._layout()
        if layout is not None:
            self._needs_snapshot = True

    def draw(self, painter):
        """在静止整数缩放下绘制源快照。

        Args:
            painter: Qt 提供的当前绘制器。
        """
        layout = self._layout()
        transform = painter.worldTransform()
        if (
            layout is None
            or not transform.isAffine()
            or transform.m11() != 1.0
            or transform.m22() != 1.0
            or transform.m12() != 0
            or transform.m21() != 0
        ):
            self.drawSource(painter)
            return
        scale = painter.device().devicePixelRatioF()
        if not scale.is_integer():
            self.drawSource(painter)
            return
        if scale != self._snapshot_scale:
            self._needs_snapshot = True
            self._snapshot_scale = scale
            # 导出 DPR 变化时由 Qt 重新取得源位图。
        bounds = self.sourceBoundingRect(Qt.CoordinateSystem.LogicalCoordinates)
        if bounds.width() * bounds.height() * scale * scale * 4 > layout._snapshot_limit:
            layout._discard_snapshot(self)
            self.drawSource(painter)
            return
        snapshot = layout._snapshots.get(self)
        if not self._needs_snapshot and snapshot is not None:
            layout._snapshots.move_to_end(self)
            # 直接绘制当前 QWidget 源，使 update() 后的即时导出读取最新内容。
            self.drawSource(painter)
            return
        pixmap = self.sourcePixmap(
            Qt.CoordinateSystem.LogicalCoordinates, mode=self.PixmapPadMode.NoPad
        )
        self._needs_snapshot = False
        if pixmap.isNull():
            self.drawSource(painter)
            return
        layout._cache_snapshot(self, pixmap)
        painter.drawPixmap(0, 0, pixmap)


_Row = list[tuple[QLayoutItem, QSize]]


class FlowLayout(QLayout):
    """按当前可用宽度排布子项，并向 Qt 报告所需高度。"""

    def __init__(
        self,
        parent: QWidget | None = None,
        h_spacing: int = 0,
        v_spacing: int = 4,
        *,
        mode: str = "flow",
        justify: str = "start",
        align_items: str = "center",
        min_item_width: int = 150,
        max_item_width: int | None = None,
    ) -> None:
        """创建流式布局。

        Args:
            parent: 可选的宿主控件。
            h_spacing: 同行子项或相邻列的最小间距。
            v_spacing: 相邻行或同一列中相邻子项的间距。
            mode: 自然换行、等宽网格、瀑布流或等高网格。
            justify: 行或列组在水平方向的对齐方式。
            align_items: 同行子项在垂直方向的对齐方式。
            min_item_width: 等宽模式下的最小列宽。
            max_item_width: 等宽模式下的最大列宽。省略时尽量填满宽度。

        Raises:
            ValueError: 排布模式、对齐、间距或列宽无效。
        """
        self._items: list[QLayoutItem] = []
        self._measurements = {}
        self._arrangements = {}
        self._minimum = None
        self._paint_effects = {}
        self._snapshots = OrderedDict()
        self._snapshot_bytes = 0
        self._snapshot_limit = 16 * 1024 * 1024
        super().__init__(parent)
        self.setContentsMargins(0, 0, 0, 0)
        self.set_mode(mode)
        self.set_justify(justify)
        self.set_align_items(align_items)
        self.set_item_widths(min_item_width, max_item_width)
        self.set_h_spacing(h_spacing)
        self.set_v_spacing(v_spacing)

    def __del__(self) -> None:
        """释放仍由布局持有的布局项。"""
        self._items.clear()

    def invalidate(self) -> None:
        """在子项或布局约束变化时清除测量和排布缓存。"""
        self._measurements.clear()
        self._arrangements.clear()
        self._minimum = None
        super().invalidate()

    def _sync_paint_cache(self):
        """为滚动容器中的长布局复用无嵌套效果的子项绘制。"""
        parent = self.parentWidget()
        ancestor = parent
        while ancestor is not None and not isinstance(ancestor, QAbstractScrollArea):
            ancestor = ancestor.parentWidget()
        enabled = len(self._items) >= 300 and ancestor is not None
        widgets = {item.widget() for item in self._items} if enabled else set()
        owned = set(self._paint_effects.values())
        combined = (
            enabled
            and (parent.graphicsEffect() is None or parent.graphicsEffect() in owned)
            and parent.width() * parent.height() * 4 * 4 <= 128 * 1024 * 1024
            and all(
                child.isHidden()
                or child.graphicsEffect() is None
                or child.graphicsEffect() in owned
                for child in parent.findChildren(QWidget)
            )
        )
        if combined:
            widgets = {parent}
        self._snapshot_limit = (128 if combined else 16) * 1024 * 1024
        if enabled:
            cache_limit = self._snapshot_limit // 1024
            if QPixmapCache.cacheLimit() < cache_limit:
                QPixmapCache.setCacheLimit(cache_limit)
        for widget, effect in list(self._paint_effects.items()):
            if widget not in widgets or widget.graphicsEffect() is not effect:
                self._discard_snapshot(effect)
                if widget.graphicsEffect() is effect:
                    widget.setGraphicsEffect(None)
                del self._paint_effects[widget]
        if not enabled:
            return
        for widget in widgets:
            if widget is None or widget.graphicsEffect() is not None:
                continue
            if any(
                not child.isHidden() and child.graphicsEffect() is not None
                for child in widget.findChildren(QWidget)
            ):
                continue
            effect = _FlowPaintCache(widget, self)
            self._paint_effects[widget] = effect
            widget.setGraphicsEffect(effect)

    def _cache_snapshot(self, effect, pixmap):
        """在当前布局的快照预算内保留最近使用的源位图。

        Args:
            effect: 位图对应的绘制效果。
            pixmap: Qt 生成的源位图。
        """
        self._discard_snapshot(effect)
        size = pixmap.width() * pixmap.height() * max(1, pixmap.depth() // 8)
        limit = self._snapshot_limit
        if size > limit:
            return
        while self._snapshots and self._snapshot_bytes + size > limit:
            self._discard_snapshot(next(iter(self._snapshots)))
        self._snapshots[effect] = pixmap
        self._snapshot_bytes += size

    def _discard_snapshot(self, effect):
        """释放源位图并同步内存计数。

        Args:
            effect: 要释放位图的绘制效果。
        """
        pixmap = self._snapshots.pop(effect, None)
        if pixmap is not None:
            self._snapshot_bytes -= pixmap.width() * pixmap.height() * max(1, pixmap.depth() // 8)

    def set_mode(self, mode: str) -> None:
        """切换排布方式并请求 Qt 重排。

        Args:
            mode: 可选 flow、adaptive、waterfall 或 uniform。

        Raises:
            ValueError: 排布模式不受支持。
        """
        if mode not in ("flow", "adaptive", "waterfall", "uniform"):
            raise ValueError(f"无效的 FlowLayout 模式：{mode!r}")
        self._mode = mode
        self.invalidate()

    def set_justify(self, justify: str) -> None:
        """更新行或列组的水平对齐方式。

        Args:
            justify: 可选 start、center、end 或 space-between。

        Raises:
            ValueError: 对齐方式不受支持。
        """
        if justify not in ("start", "center", "end", "space-between"):
            raise ValueError(f"无效的 FlowLayout 水平对齐：{justify!r}")
        self._justify = justify
        self.invalidate()

    def set_align_items(self, align_items: str) -> None:
        """更新同行子项的垂直对齐方式。

        Args:
            align_items: 可选 top、center 或 bottom。

        Raises:
            ValueError: 对齐方式不受支持。
        """
        if align_items not in ("top", "center", "bottom"):
            raise ValueError(f"无效的 FlowLayout 垂直对齐：{align_items!r}")
        self._align_items = align_items
        self.invalidate()

    def set_item_widths(self, minimum: int, maximum: int | None = None) -> None:
        """更新等宽模式的列宽约束。

        Args:
            minimum: 最小列宽，单位为逻辑像素。
            maximum: 最大列宽。省略时允许继续分配剩余宽度。

        Raises:
            ValueError: 最小宽度非正数，或最大宽度小于最小宽度。
        """
        if minimum <= 0 or (maximum is not None and maximum < minimum):
            raise ValueError("最小列宽须为正数，最大列宽须大于或等于最小列宽")
        self._min_item_width = minimum
        self._max_item_width = maximum
        self.invalidate()

    def set_h_spacing(self, spacing: int) -> None:
        """更新横向间距。

        Args:
            spacing: 非负的逻辑像素数。

        Raises:
            ValueError: 间距为负数。
        """
        if spacing < 0:
            raise ValueError("横向间距须大于或等于零")
        self._h_space = spacing
        self.invalidate()

    def set_v_spacing(self, spacing: int) -> None:
        """更新纵向间距。

        Args:
            spacing: 非负的逻辑像素数。

        Raises:
            ValueError: 间距为负数。
        """
        if spacing < 0:
            raise ValueError("纵向间距须大于或等于零")
        self._v_space = spacing
        self.invalidate()

    def setSpacing(self, spacing: int) -> None:
        """按 Qt 接口同时设置水平和垂直间距。

        Args:
            spacing: 非负的逻辑像素数。

        Raises:
            ValueError: 间距为负数。
        """
        if spacing < 0:
            raise ValueError("间距须大于或等于零")
        self._h_space = self._v_space = spacing
        self.invalidate()

    def spacing(self) -> int:
        """查询两个方向共用的间距。

        Returns:
            两个方向间距相同时返回该值，否则返回 -1。
        """
        return self._h_space if self._h_space == self._v_space else -1

    def addItem(self, item: QLayoutItem) -> None:
        """追加布局项并请求重排。

        Args:
            item: 由布局持有的子项。
        """
        self._items.append(item)
        self.invalidate()

    def insertWidget(self, index: int, widget: QWidget) -> None:
        """在指定位置加入控件，越界时追加到末尾。

        Args:
            index: 插入位置。
            widget: 要加入布局的控件。
        """
        self.addChildWidget(widget)
        item = QWidgetItem(widget)
        if 0 <= index < len(self._items):
            self._items.insert(index, item)
            self.invalidate()
        else:
            self.addItem(item)

    def count(self) -> int:
        """查询布局项数量。

        Returns:
            布局项总数，包含隐藏项。
        """
        return len(self._items)

    def itemAt(self, index: int) -> QLayoutItem | None:
        """读取指定位置的布局项。

        Args:
            index: 子项索引。

        Returns:
            该位置的子项，索引越界时返回 None。
        """
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int) -> QLayoutItem | None:
        """取出布局项并请求重排。

        Args:
            index: 子项索引。

        Returns:
            已从布局移除的子项，索引越界时返回 None。
        """
        if 0 <= index < len(self._items):
            item = self._items.pop(index)
            widget = item.widget()
            effect = self._paint_effects.pop(widget, None)
            if effect is not None:
                self._discard_snapshot(effect)
                if widget.graphicsEffect() is effect:
                    effect.setEnabled(False)
                    QTimer.singleShot(0, widget, lambda: self._detach_effect(widget, effect))
            self.invalidate()
            return item
        return None

    def removeWidget(self, widget: QWidget) -> None:
        """移除控件并在 Python 层保留布局项直到 Qt 操作完成。

        Args:
            widget: 要从布局中移除的控件。
        """
        index = next((i for i, item in enumerate(self._items) if item.widget() is widget), -1)
        if index >= 0:
            self.takeAt(index)

    @staticmethod
    def _detach_effect(widget, effect):
        """Qt 完成移除布局项后再删除仍属于本布局的效果。

        Args:
            widget: 已移除的子控件。
            effect: 要移除的绘制效果。
        """
        if widget.graphicsEffect() is effect:
            widget.setGraphicsEffect(None)

    def expandingDirections(self) -> Qt.Orientation:
        """向 Qt 声明布局可扩展的方向。

        Returns:
            等宽模式沿水平方向扩展，自然换行模式无扩展方向。
        """
        return Qt.Orientation(0) if self._mode == "flow" else Qt.Orientation.Horizontal

    def hasHeightForWidth(self) -> bool:
        """声明布局高度依赖宽度。

        Returns:
            始终返回 True，允许 Qt 按宽度查询所需高度。
        """
        return True

    def heightForWidth(self, width: int) -> int:
        """试排以测量给定宽度所需的高度。

        Args:
            width: 包含内容边距的布局宽度。

        Returns:
            包含上下边距的布局高度。
        """
        return self._arrange(QRect(0, 0, width, 0), apply=False)

    def setGeometry(self, rect: QRect) -> None:
        """应用 Qt 分配的布局区域。

        Args:
            rect: 父级分配的几何区域。
        """
        super().setGeometry(rect)
        self._arrange(rect, apply=True)
        self._sync_paint_cache()

    def sizeHint(self) -> QSize:
        """向 Qt 提供布局建议尺寸。

        Returns:
            可容纳一项或一列的最小尺寸。
        """
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        """计算布局的最小尺寸。

        Returns:
            综合可见子项最小尺寸、列宽约束和内容边距的尺寸。
        """
        if self._minimum is not None:
            return QSize(self._minimum)
        items = self._visible_items()
        size = QSize(0, 0)
        for item in items:
            size = size.expandedTo(item.minimumSize())
        if items and self._mode != "flow":
            size.setWidth(max(size.width(), self._min_item_width))
        margins = self.contentsMargins()
        self._minimum = size + QSize(
            margins.left() + margins.right(), margins.top() + margins.bottom()
        )
        return QSize(self._minimum)

    def _visible_items(self) -> list[QLayoutItem]:
        """收集参与排版的子项。

        Returns:
            按添加顺序排列的可见子项及显式占位项。
        """
        return [item for item in self._items if not item.isEmpty() or item.spacerItem() is not None]

    def _measure(self, item: QLayoutItem, width: int) -> QSize:
        """按实际能使用的宽度测量子项。

        Args:
            item: 需要测量的布局项。
            width: 分配给当前子项的宽度。

        Returns:
            应用子项最小和最大尺寸约束后的大小。
        """
        key = (item, width)
        cached = self._measurements.get(key)
        if cached is not None:
            return cached
        minimum = item.minimumSize()
        maximum = item.maximumSize()
        width = max(minimum.width(), min(width, maximum.width()))
        height = item.heightForWidth(width) if item.hasHeightForWidth() else -1
        if height < 0:
            height = item.sizeHint().height()
        measured = QSize(width, max(minimum.height(), min(height, maximum.height())))
        self._measurements[key] = measured
        return measured

    def _flow_rows(self, items: list[QLayoutItem], width: int) -> Iterator[_Row]:
        """按建议宽度收集自然换行的各行。

        Args:
            items: 参与排版的子项。
            width: 扣除内容边距后的宽度。

        Yields:
            每行的布局项及其测量尺寸。
        """
        row = []
        used = 0
        for item in items:
            size = self._measure(item, min(item.sizeHint().width(), width))
            if row and used + self._h_space + size.width() > width:
                yield row
                row = []
                used = 0
            if row:
                used += self._h_space
            row.append((item, size))
            used += size.width()
        if row:
            yield row

    def _column_widths(self, item_count: int, width: int, minimum: int) -> list[int]:
        """为使用等宽列的模式计算统一的列宽。

        Args:
            item_count: 参与排版的子项数量。
            width: 扣除内容边距后的宽度。
            minimum: 结合子项尺寸约束后的最小列宽。

        Returns:
            各列宽度，整数像素余量优先分给起始侧的列。
        """
        gap = self._h_space
        count = max(1, min(item_count, (width + gap) // (minimum + gap)))
        base, remainder = divmod(width - (count - 1) * gap, count)
        if base < minimum:
            return [minimum]
        if self._max_item_width is not None:
            limit = max(minimum, self._max_item_width)
            if base >= limit:
                return [limit] * count
        # 将余下的整数像素依次分给起始侧的列。
        return [base + (index < remainder) for index in range(count)]

    def _grid_rows(self, items: list[QLayoutItem], widths: list[int]) -> Iterator[_Row]:
        """按固定的列宽测量等宽网格中的子项。

        Args:
            items: 参与排版的子项。
            widths: 每列宽度，末行沿用同一套列宽。

        Yields:
            每行的布局项及按分配列宽测得的尺寸。
        """
        columns = len(widths)
        for start in range(0, len(items), columns):
            yield [
                (item, self._measure(item, width))
                for item, width in zip(items[start : start + columns], widths, strict=False)
            ]

    def _offsets(self, widths: list[int], width: int) -> list[int]:
        """按水平对齐选项分配各项起始坐标。

        Args:
            widths: 各子项或各列的宽度。
            width: 当前行或列组可用的宽度。

        Returns:
            各子项或各列相对于起始侧的横向偏移。
        """
        splits = len(widths) - 1
        extra = max(0, width - sum(widths) - self._h_space * splits)
        start = {"center": extra // 2, "end": extra}.get(self._justify, 0)
        stretch_gaps = self._justify == "space-between" and splits > 0
        positions = []
        for index, item_width in enumerate(widths):
            extra_gap = extra * index // splits if stretch_gaps else 0
            positions.append(start + extra_gap)
            start += item_width + self._h_space
        return positions

    def _row_geometry(
        self,
        rows: Iterable[_Row],
        width: int,
        columns: list[int] | None = None,
        *,
        row_height: int | None = None,
    ) -> Iterator[tuple[QLayoutItem, QRect]]:
        """计算按行排列的各子项几何。

        Args:
            rows: 按添加顺序排列的各行。
            width: 扣除内容边距后的宽度。
            columns: 等宽网格固定的列位置，自然换行时逐行计算。
            row_height: 等高模式预留的行高。省略时逐行测量。

        Yields:
            布局项及其相对于内容区域的矩形。
        """
        y = 0
        for row in rows:
            height = max(size.height() for _, size in row) if row_height is None else row_height
            positions = (
                columns
                if columns is not None
                else self._offsets([size.width() for _, size in row], width)
            )
            for (item, size), x in zip(row, positions, strict=False):
                item_height = (
                    size.height()
                    if row_height is None
                    else min(height, item.maximumSize().height())
                )
                extra = height - item_height
                offset = {"center": extra // 2, "bottom": extra}.get(self._align_items, 0)
                yield item, QRect(x, y + offset, size.width(), item_height)
            y += height + self._v_space

    def _waterfall_geometry(
        self,
        items: list[QLayoutItem],
        widths: list[int],
        positions: list[int],
        reference_width: int,
    ) -> Iterator[tuple[QLayoutItem, QRect]]:
        """依次把子项放入当前最短的列。

        Args:
            items: 参与排版的子项。
            widths: 每列的目标宽度。
            positions: 各列偏离起始侧的距离。
            reference_width: 分列时统一测量子项的参考宽度。

        Yields:
            布局项及其相对于内容区域的矩形。
        """
        heights = [0] * len(widths)
        reference_heights = [0] * len(widths)
        for item in items:
            # 用稳定的参考列宽分列，避免实际宽度的像素余数改变列高排序。
            column = min(range(len(widths)), key=reference_heights.__getitem__)
            size = self._measure(item, widths[column])
            yield item, QRect(positions[column], heights[column], size.width(), size.height())
            heights[column] += size.height() + self._v_space
            balancing_size = (
                size if widths[column] == reference_width else self._measure(item, reference_width)
            )
            reference_heights[column] += balancing_size.height() + self._v_space

    def _arrange(self, rect: QRect, *, apply: bool) -> int:
        """共用同一套测量结果计算高度与实际落位。

        Args:
            rect: 包含内容边距的布局区域。
            apply: 是否将计算结果提交给子项。

        Returns:
            包含上下边距的所需高度。
        """
        margins = self.contentsMargins()
        content = rect.marginsRemoved(margins)
        width = max(0, content.width())
        parent = self.parentWidget()
        rtl = parent is not None and parent.layoutDirection() == Qt.LayoutDirection.RightToLeft
        cached = self._arrangements.get((width, rtl))
        if cached is not None:
            height, cells = cached
            if apply:
                for item, cell in cells:
                    item.setGeometry(cell.translated(content.topLeft()))
            return height + margins.top() + margins.bottom()
        items = self._visible_items()
        if not items:
            return margins.top() + margins.bottom()
        height = 0
        if self._mode == "flow":
            cells = self._row_geometry(self._flow_rows(items, width), width)
        else:
            minimum = max(self._min_item_width, max(item.minimumSize().width() for item in items))
            widths = self._column_widths(len(items), width, minimum)
            positions = self._offsets(widths, width)
            if self._mode == "waterfall":
                cells = self._waterfall_geometry(items, widths, positions, minimum)
            elif self._mode == "uniform":
                rows = list(self._grid_rows(items, widths))
                row_height = max(size.height() for row in rows for _, size in row)
                height = row_height * len(rows) + self._v_space * (len(rows) - 1)
                cells = self._row_geometry(rows, width, positions, row_height=row_height)
            else:
                cells = self._row_geometry(self._grid_rows(items, widths), width, positions)

        arranged = []
        for item, cell in cells:
            height = max(height, cell.y() + cell.height())
            if rtl:
                cell.moveLeft(width - cell.x() - cell.width())
            arranged.append((item, cell))
            if apply:
                item.setGeometry(cell.translated(content.topLeft()))
        # Qt 常交替查询相邻宽度，限制保留的方案数量。
        if len(self._arrangements) >= 4:
            self._arrangements.clear()
            self._measurements.clear()
        self._arrangements[(width, rtl)] = (height, arranged)
        return height + margins.top() + margins.bottom()


__all__ = ["FlowLayout"]
