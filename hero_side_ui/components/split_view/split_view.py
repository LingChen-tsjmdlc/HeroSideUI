"""使用 Qt 原生布局与 HeroSideUI 分隔线的分割面板。"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from math import cos, exp, sin
from weakref import WeakKeyDictionary

from PySide6.QtCore import QEasingCurve, QEvent, QPoint, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QCursor,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QResizeEvent,
)
from PySide6.QtWidgets import QSplitter, QSplitterHandle, QWidget
from shiboken6 import isValid

from ...animation import stop_tween, tween_value
from ...core import ThemeProvider
from ...themes import HEROUI_COLORS
from ..divider import Divider

_DIRECTIONS = {"horizontal": Qt.Orientation.Horizontal, "vertical": Qt.Orientation.Vertical}
_THEMES = ("auto", "light", "dark")
_HANDLE_WIDTH = 8
_KEY_STEP = 8
_JOINT_HIT_RADIUS = 8
_LINE_WIDTH = 1.0
_ACTIVE_LINE_WIDTH = 3.0
_LINE_TRANSITION_MS = 150
_KEY_TRANSITION_MS = 120
_COLLAPSE_TRANSITION_MS = 360


@dataclass(frozen=True, slots=True)
class _FoldBoundary:
    """保存面板折叠前，由 Qt 计算出的边界和吸附阈值。"""

    pane: QWidget
    edge: int
    open_limit: int
    threshold: int
    inward: int

    def target(self, position: int) -> int:
        """用原始阈值决定继续折叠还是展开。"""
        if (position - self.threshold) * self.inward < 0:
            return self.edge
        return max(position, self.open_limit) if self.inward > 0 else min(position, self.open_limit)


class _SplitHandle(QSplitterHandle):
    """承接 Qt 的鼠标拖动并补充主题反馈与键盘调整。"""

    def __init__(self, orientation: Qt.Orientation, splitter: QSplitter, theme: str) -> None:
        """在原生热区中央放置一条接受父级主题的分隔线。

        Args:
            orientation: 面板的排列方向。
            splitter: 管理该分隔条与面板布局的父控件。
            theme: 当前实际主题，light 或 dark。
        """
        super().__init__(orientation, splitter)
        self._dragging = False
        self._drag_offset = 0
        self._collapse_animation = None
        self._collapse_minimum: tuple[QWidget, Qt.Orientation, int] | None = None
        self._fold_boundary: _FoldBoundary | None = None
        self._spring_target: int | None = None
        self._hovered = False
        self._focus_feedback = False
        self._adjusting_keys: set[int] = set()
        self._key_position_animation = None
        self._line_width = _LINE_WIDTH
        self._target_line_width = _LINE_WIDTH
        self._line_width_animation = None
        self._joint_handles: tuple[_SplitHandle, ...] = ()
        self._theme = theme
        self._line_orientation = self._divider_orientation()
        self._line = Divider(self._line_orientation, theme=self._theme, parent=self)
        self._line.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName("分隔条")
        self.setAccessibleDescription("使用方向键调整面板尺寸")

    def _divider_orientation(self) -> str:
        """分隔线与面板的排列轴垂直。"""
        return "vertical" if self.orientation() == Qt.Orientation.Horizontal else "horizontal"

    def _position_line(self) -> None:
        """根据当前排列方向，让细线居中并沿热区长边铺满。"""
        orientation = self._divider_orientation()
        if self._line_orientation != orientation:
            self._line_orientation = orientation
            self._line.set_orientation(orientation)
        if orientation == "vertical":
            thickness = self._line.width()
            self._line.setGeometry((self.width() - thickness) // 2, 0, thickness, self.height())
        else:
            thickness = self._line.height()
            self._line.setGeometry(0, (self.height() - thickness) // 2, self.width(), thickness)

    def _apply_theme(self, theme: str) -> None:
        """同步细线和交互反馈的实际主题。"""
        self._theme = theme
        self._line.set_theme(theme)
        self.update()

    def resizeEvent(self, event: QResizeEvent) -> None:
        """原生布局更新热区后重新放置细线。"""
        super().resizeEvent(event)
        self._position_line()

    def event(self, event: QEvent) -> bool:
        """更新悬停和焦点反馈，失去鼠标捕获时结束联动拖动。"""
        kind = event.type()
        if kind in (QEvent.Type.UngrabMouse, QEvent.Type.Hide) and self._dragging:
            self._finish_drag(QCursor.pos(), commit=False)
        if kind == QEvent.Type.Enter:
            self._hovered = True
            if not self._dragging:
                self._update_cursor(event.position().toPoint())
        elif kind in (QEvent.Type.Leave, QEvent.Type.Hide):
            self._hovered = False
        if kind == QEvent.Type.FocusIn:
            self._focus_feedback = True
        elif kind in (QEvent.Type.FocusOut, QEvent.Type.Hide):
            self._focus_feedback = False
            self._adjusting_keys.clear()
            if self._key_position_animation is not None:
                stop_tween(self, "_key_position_animation")
            if kind == QEvent.Type.Hide:
                self._stop_collapse()
        handled = super().event(event)
        if kind in (
            QEvent.Type.Enter,
            QEvent.Type.Leave,
            QEvent.Type.Show,
            QEvent.Type.Hide,
            QEvent.Type.FocusIn,
            QEvent.Type.FocusOut,
            QEvent.Type.EnabledChange,
        ):
            self._sync_line_width(visible=kind != QEvent.Type.Hide)
        return handled

    def _sync_line_width(self, *, visible: bool = True) -> None:
        """从当前线宽过渡到新的交互状态。

        Args:
            visible: 隐藏时立即复位线宽，结束正在运行的动画。
        """
        active = visible and self.isVisible() and self.isEnabled()
        active = active and (
            self._hovered
            or self._focus_feedback
            or self._dragging
            or bool(self._adjusting_keys)
            or self._key_position_animation is not None
            or self._collapse_animation is not None
        )
        target = _ACTIVE_LINE_WIDTH if active else _LINE_WIDTH
        if visible and self._target_line_width == target:
            return
        self._target_line_width = target
        tween_value(
            self,
            "_line_width_animation",
            self._line_width,
            target,
            self._set_line_width,
            duration=_LINE_TRANSITION_MS,
            animated=visible,
        )

    def _set_line_width(self, width: float) -> None:
        """更新当前帧的绘制线宽，保持热区和面板几何。"""
        self._line_width = width
        self.update()

    def _finish_adjustment(self) -> None:
        """收起交互反馈，同时保留实际的键盘焦点。"""
        self._hovered = False
        self._focus_feedback = False
        self._sync_line_width()

    def _along(self, point: QPoint) -> int:
        """返回点在当前分隔线长边上的坐标。"""
        return point.y() if self.orientation() == Qt.Orientation.Horizontal else point.x()

    def _junctions(self) -> list[tuple[int, _SplitHandle]]:
        """找出相邻面板中垂直于本分隔条、且可见的内层分隔条。"""
        splitter = self.splitter()
        index = splitter.indexOf(self)
        sizes = splitter.sizes()
        junctions = []
        for indices in (range(index - 1, -1, -1), range(index, splitter.count())):
            for pane_index in indices:
                pane = splitter.widget(pane_index)
                if not pane.isHidden():
                    break
            else:
                continue
            if (
                not isinstance(pane, SplitView)
                or sizes[pane_index] == 0
                or pane.orientation() == self.orientation()
            ):
                continue
            for inner_index in range(1, pane.count()):
                handle = pane.handle(inner_index)
                if isinstance(handle, _SplitHandle) and handle.isVisible() and handle.isEnabled():
                    center = handle.mapToGlobal(handle.rect().center())
                    junctions.append((self._along(self.mapFromGlobal(center)), handle))
        return junctions

    def _joints_at(self, pos: QPoint) -> tuple[_SplitHandle, ...]:
        """命中最近的交点，并包含对齐在同一位置的内层分隔条。

        Args:
            pos: 分隔条内部的指针位置。

        Returns:
            指针要联动的分隔条。未命中时为空。
        """
        junctions = self._junctions()
        if not junctions:
            return ()
        pointer = self._along(pos)
        nearest = min(junctions, key=lambda joint: abs(joint[0] - pointer))[0]
        if abs(nearest - pointer) > _JOINT_HIT_RADIUS:
            return ()
        return tuple(handle for coordinate, handle in junctions if coordinate == nearest)

    def _update_cursor(self, position: QPoint) -> None:
        """交点用四向光标，其他位置沿面板排列轴显示光标。"""
        if self._joints_at(position):
            shape = Qt.CursorShape.SizeAllCursor
        elif self.orientation() == Qt.Orientation.Horizontal:
            shape = Qt.CursorShape.SplitHCursor
        else:
            shape = Qt.CursorShape.SplitVCursor
        if self.cursor().shape() != shape:
            self.setCursor(shape)

    def _pointer_axis(self, global_pos: QPoint) -> int:
        """把指针换算到分隔条的逻辑移动轴。"""
        splitter = self.splitter()
        point = splitter.mapFromGlobal(global_pos)
        if self.orientation() == Qt.Orientation.Vertical:
            return point.y()
        return -point.x() if splitter.isRightToLeft() else point.x()

    def _begin_drag(self, global_pos: QPoint) -> None:
        """以当前几何开始新的拖动。"""
        if self._key_position_animation is not None:
            stop_tween(self, "_key_position_animation")
        self._drag_offset = self._logical_position() - self._pointer_axis(global_pos)
        self._dragging = True
        self._sync_line_width()

    def _update_drag(self, global_pos: QPoint, *, commit: bool = False) -> None:
        """普通调整沿用拖动模式，触及折叠或展开阈值时立即启动弹簧。"""
        splitter = self.splitter()
        index = splitter.indexOf(self)
        requested = self._pointer_axis(global_pos) + self._drag_offset
        target = splitter.closestLegalPosition(requested, index)
        current = self._logical_position()
        if self._fold_boundary is not None:
            boundary = self._fold_boundary
            spring_target = splitter.closestLegalPosition(boundary.target(requested), index)
            if self._spring_target != spring_target:
                self._start_pane_spring(boundary, spring_target)
            return
        if target != current:
            boundary = self._boundary_at(target) or self._boundary_at(current)
            if boundary is not None:
                self._start_pane_spring(boundary, target)
                return
        if splitter.opaqueResize() or commit:
            self._move_handle(target)
        else:
            if self.orientation() == Qt.Orientation.Horizontal and splitter.isRightToLeft():
                area = splitter.contentsRect()
                target = area.left() + area.right() - target - self.width() + 1
            splitter.setRubberBand(target)

    def _finish_drag(self, global_pos: QPoint, *, commit: bool) -> None:
        """提交本次拖动涉及的每条分隔线，并清除预览。"""
        handles = (self, *self._joint_handles)
        self._joint_handles = ()
        for handle in handles:
            if not isValid(handle) or not handle._dragging:
                continue
            handle._dragging = False
            handle.splitter().setRubberBand(-1)
            if commit:
                handle._update_drag(global_pos, commit=True)
            handle._finish_adjustment()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """按下时锁定本次要联动的内层分隔条。"""
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return
        self.setFocus(Qt.FocusReason.MouseFocusReason)
        self._joint_handles = self._joints_at(event.position().toPoint())
        for handle in (self, *self._joint_handles):
            handle._begin_drag(event.globalPosition().toPoint())
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """拖动时同步轴向位置，悬停时只刷新光标。"""
        if self._dragging:
            for handle in (self, *self._joint_handles):
                if isValid(handle) and handle._dragging:
                    handle._update_drag(event.globalPosition().toPoint())
            event.accept()
        else:
            self._update_cursor(event.position().toPoint())
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """结束各轴拖动并清理本次交点。"""
        if event.button() != Qt.MouseButton.LeftButton or not self._dragging:
            super().mouseReleaseEvent(event)
            return
        global_pos = event.globalPosition().toPoint()
        self._finish_drag(global_pos, commit=True)
        self._update_cursor(self.mapFromGlobal(global_pos))
        event.accept()

    def _boundary_at(self, target: int) -> _FoldBoundary | None:
        """用 Qt 的合法位置查找端点处的面板、展开下限和吸附阈值。"""
        splitter = self.splitter()
        index = splitter.indexOf(self)
        low, high = splitter.getRange(index)
        if low == high or target not in (low, high):
            return None
        inward = 1 if target == low else -1
        side = range(index - 1, -1, -1) if inward > 0 else range(index, splitter.count())
        pane_index = next((i for i in side if not splitter.widget(i).isHidden()), None)
        if pane_index is None:
            return None
        pane = splitter.widget(pane_index)
        adjacent = target + inward
        if splitter.closestLegalPosition(adjacent, index) == adjacent:
            # 零最小尺寸的面板没有吸附区间，但仍能在边缘触发折叠。
            if not splitter._pane_can_collapse(pane_index):
                return None
            extent = splitter.sizes()[pane_index]
            if abs(self._logical_position() - target) < extent:
                return None
            return _FoldBoundary(pane, target, adjacent, adjacent, inward)
        # 跳过 Qt 会吸附到零尺寸的区间，定位第一个仍能保留面板的位置。
        first, last = 1, high - low
        while first < last:
            middle = (first + last) // 2
            if splitter.closestLegalPosition(target + inward * middle, index) == target:
                first = middle + 1
            else:
                last = middle
        threshold = target + inward * first
        limit = splitter.closestLegalPosition(threshold, index)
        return _FoldBoundary(pane, target, limit, threshold, inward)

    def _start_pane_spring(self, boundary: _FoldBoundary, target: int) -> None:
        """从当前显示位置向折叠或展开目标播放同一套阻尼弹簧。"""
        splitter = self.splitter()
        splitter.setRubberBand(-1)
        start = self._logical_position()
        self._fold_boundary = boundary
        self._spring_target = target
        if self._collapse_minimum is None:
            pane = boundary.pane
            orientation = self.orientation()
            horizontal = orientation == Qt.Orientation.Horizontal
            minimum = pane.minimumWidth() if horizontal else pane.minimumHeight()
            self._collapse_minimum = (pane, orientation, minimum)
            if horizontal:
                pane.setMinimumWidth(1)
            else:
                pane.setMinimumHeight(1)

        # 展开的过冲仍须保留对侧面板可用的最小空间。
        low, high = splitter.getRange(splitter.indexOf(self))
        limit = high if boundary.inward > 0 else low
        if opposite := self._boundary_at(limit):
            limit = opposite.open_limit

        def step(progress: float) -> None:
            """按欠阻尼曲线移动，折叠时在零尺寸边界回弹。"""
            phase = 9.0 * progress
            displacement = exp(-5.5 * progress) * (cos(phase) + 5.5 / 9.0 * sin(phase))
            if target == boundary.edge:
                displacement = abs(displacement)
            position = round(target + (start - target) * displacement)
            first = boundary.edge + boundary.inward
            self._move_handle(max(min(first, limit), min(position, max(first, limit))))

        def finish() -> None:
            """提交目标并恢复面板原有的最小尺寸。"""
            self._move_handle(target)
            self._restore_collapse_minimum()
            self._sync_line_width()

        tween_value(
            self,
            "_collapse_animation",
            0.0,
            1.0,
            step,
            duration=_COLLAPSE_TRANSITION_MS,
            easing=QEasingCurve.Type.Linear,
            on_finished=finish,
        )
        self._sync_line_width()

    def _restore_collapse_minimum(self) -> None:
        """恢复参与折叠的控件原有尺寸约束。"""
        self._fold_boundary = None
        self._spring_target = None
        if self._collapse_minimum is None:
            return
        pane, orientation, minimum = self._collapse_minimum
        self._collapse_minimum = None
        if isValid(pane):
            if orientation == Qt.Orientation.Horizontal:
                pane.setMinimumWidth(minimum)
            else:
                pane.setMinimumHeight(minimum)

    def _stop_collapse(self) -> None:
        """取消未完成的折叠并交回正常尺寸约束。"""
        if self._collapse_animation is not None:
            stop_tween(self, "_collapse_animation")
            self._restore_collapse_minimum()
            self.splitter().refresh()

    def paintEvent(self, event: QPaintEvent) -> None:
        """用亚像素精度沿原分隔线绘制过渡宽度。"""
        if self._line_width <= _LINE_WIDTH:
            return
        padding = (self._line_width - _LINE_WIDTH) / 2
        line = QRectF(self._line.geometry())
        color = QColor(HEROUI_COLORS["default"][700 if self._theme == "dark" else 200])
        if self.orientation() == Qt.Orientation.Horizontal:
            line.adjust(-padding, 0, padding, 0)
        else:
            line.adjust(0, -padding, 0, padding)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawRect(line)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """累加方向键目标，并从当前几何平滑移动。"""
        horizontal = self.orientation() == Qt.Orientation.Horizontal
        keys = (
            (Qt.Key.Key_Left, Qt.Key.Key_Right) if horizontal else (Qt.Key.Key_Up, Qt.Key.Key_Down)
        )
        if event.key() not in keys or event.modifiers() != Qt.KeyboardModifier.NoModifier:
            super().keyPressEvent(event)
            return
        self._stop_collapse()

        splitter = self.splitter()
        index = splitter.indexOf(self)
        direction = 1 if event.key() == keys[1] else -1
        if horizontal and splitter.isRightToLeft():
            direction = -direction
        position = self._logical_position()
        pending = self._key_position_animation
        if pending is None:
            base = position
            step = self._key_step(splitter, index, direction, horizontal)
        else:
            base = pending.endValue()
            step = _KEY_STEP
        target = splitter.closestLegalPosition(base + direction * step, index)
        self._adjusting_keys.add(event.key())
        if pending is None or target != base:
            tween_value(
                self,
                "_key_position_animation",
                position,
                target,
                self._move_handle,
                duration=_KEY_TRANSITION_MS,
                on_finished=self._sync_line_width,
            )
        self._sync_line_width()
        event.accept()

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        """松开最后一个调整键时恢复细线，忽略长按产生的重复释放。"""
        if event.key() not in self._adjusting_keys:
            super().keyReleaseEvent(event)
            return
        if not event.isAutoRepeat():
            self._adjusting_keys.discard(event.key())
            if not self._adjusting_keys:
                self._finish_adjustment()
        event.accept()

    def _logical_position(self) -> int:
        """返回 Qt 使用的分割位置，横向 RTL 从右边算起。"""
        if self.orientation() == Qt.Orientation.Vertical:
            return self.y()
        splitter = self.splitter()
        if splitter.isRightToLeft():
            area = splitter.contentsRect()
            return area.left() + area.right() - self.geometry().right()
        return self.x()

    def _move_handle(self, position: int) -> None:
        """按 Qt 原生限制更新分隔位置。"""
        splitter = self.splitter()
        index = splitter.indexOf(self)
        target = splitter.closestLegalPosition(position, index)
        if target != self._logical_position():
            splitter.moveSplitter(target, index)

    @staticmethod
    def _key_step(splitter: QSplitter, index: int, direction: int, horizontal: bool) -> int:
        """相邻面板为零尺寸时，跨过 Qt 的折叠吸附区间。"""
        sizes = splitter.sizes()
        indices = range(index - 1, -1, -1) if direction > 0 else range(index, len(sizes))
        for pane_index in indices:
            pane = splitter.widget(pane_index)
            if pane.isHidden():
                continue
            if sizes[pane_index] == 0:
                minimum = pane.minimumSize()
                hint = pane.minimumSizeHint().expandedTo(pane.sizeHint())
                if horizontal:
                    extent = minimum.width() or hint.width()
                else:
                    extent = minimum.height() or hint.height()
                return max(_KEY_STEP, extent)
            break
        return _KEY_STEP


class SplitView(QSplitter):
    """用可拖动分隔条分配子控件的布局空间。"""

    def __init__(
        self,
        widgets: Iterable[QWidget] = (),
        *,
        orientation: str = "horizontal",
        initial_sizes: Iterable[int] | None = None,
        collapsible: bool = False,
        opaque_resize: bool = True,
        theme: str = "auto",
        parent: QWidget | None = None,
    ) -> None:
        """按顺序加入面板并配置分隔条。

        Args:
            widgets: 要加入的子控件。也可以创建空面板后通过 addWidget 添加。
            orientation: horizontal 表示左右排列，vertical 表示上下排列。
            initial_sizes: 按面板顺序给出的非负逻辑像素数，实际分配由 Qt 调整。
            collapsible: 是否允许将面板拖到零尺寸，默认禁止。
            opaque_resize: 拖动中是否实时调整尺寸，False 时松手才提交。
            theme: auto 跟随全局主题，也可以指定 light 或 dark。
            parent: Qt 父控件。

        Raises:
            TypeError: 面板序列包含无效控件。
            ValueError: 面板重复或包含父级，或者排列方向、主题、初始尺寸不合法。
        """
        if orientation not in _DIRECTIONS:
            raise ValueError(f"不支持的 SplitView 排列方向：{orientation!r}")
        if theme not in _THEMES:
            raise ValueError(f"不支持的 SplitView 主题：{theme!r}")
        panes = tuple(widgets)
        if any(not isinstance(pane, QWidget) or not isValid(pane) for pane in panes):
            raise TypeError("widgets 只能包含有效的 QWidget")
        if len(set(panes)) != len(panes) or (
            parent is not None
            and any(pane is parent or pane.isAncestorOf(parent) for pane in panes)
        ):
            raise ValueError("widgets 不能包含重复控件或 SplitView 的父级控件")
        sizes = None if initial_sizes is None else list(initial_sizes)
        if sizes is not None and (
            len(sizes) != len(panes) or any(type(size) is not int or size < 0 for size in sizes)
        ):
            raise ValueError("initial_sizes 须为每个面板提供一个非负整数")

        super().__init__(_DIRECTIONS[orientation], parent)
        self._theme_mode = theme
        self._theme = theme if theme != "auto" else ThemeProvider.instance().current_theme
        self._collapsible_overrides: WeakKeyDictionary[QSplitterHandle, bool] = WeakKeyDictionary()
        self.setHandleWidth(_HANDLE_WIDTH)
        self.setChildrenCollapsible(collapsible)
        self.setOpaqueResize(opaque_resize)
        for widget in panes:
            self.addWidget(widget)
        if sizes is not None:
            self.setSizes(sizes)
        if theme == "auto":
            ThemeProvider.instance().register(self)

    def createHandle(self) -> QSplitterHandle:
        """创建当前排列方向对应的分隔条。"""
        return _SplitHandle(self.orientation(), self, self._theme)

    def setCollapsible(self, index: int, collapse: bool) -> None:
        """设置单个面板的折叠选项，区分显式值和全局默认值。

        Args:
            index: 面板的顺序索引。
            collapse: 是否允许该面板折叠到零尺寸。
        """
        super().setCollapsible(index, collapse)
        if handle := self.handle(index):
            self._collapsible_overrides[handle] = collapse

    def _pane_can_collapse(self, index: int) -> bool:
        """返回单个面板实际采用的折叠选项。"""
        return self._collapsible_overrides.get(self.handle(index), self.childrenCollapsible())

    def setSizes(self, sizes: Sequence[int]) -> None:
        """停止当前折叠，再立即应用调用方提供的面板尺寸。"""
        for index in range(1, self.count()):
            handle = self.handle(index)
            if isinstance(handle, _SplitHandle) and handle._collapse_animation is not None:
                handle._stop_collapse()
                handle._sync_line_width()
        super().setSizes(sizes)

    def changeEvent(self, event: QEvent) -> None:
        """布局方向改变时刷新面板位置，保留现有的尺寸分配。"""
        super().changeEvent(event)
        if event.type() == QEvent.Type.LayoutDirectionChange:
            self.refresh()

    def set_theme(self, theme: str) -> None:
        """设置分隔条主题，面板内容继续使用各自的主题配置。

        Args:
            theme: auto、light 或 dark。

        Raises:
            ValueError: 未知的主题名称。
        """
        if theme not in _THEMES:
            raise ValueError(f"不支持的 SplitView 主题：{theme!r}")
        if theme == "auto":
            self._theme_mode = theme
            ThemeProvider.instance().register(self)
        else:
            if self._theme_mode == "auto":
                ThemeProvider.instance().unregister(self)
            self._theme_mode = theme
            self._apply_provider_theme(theme)

    def _apply_provider_theme(self, theme: str) -> None:
        """刷新现有分隔条并保存新分隔条使用的实际主题。"""
        if self._theme == theme:
            return
        self._theme = theme
        for index in range(self.count()):
            handle = self.handle(index)
            if isinstance(handle, _SplitHandle):
                handle._apply_theme(theme)
