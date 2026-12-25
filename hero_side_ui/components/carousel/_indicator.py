"""绘制可点击的玻璃圆点和弹性移动的当前页标记。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from itertools import pairwise
from math import ceil, cos, exp, pi, sin, sqrt

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QTransform
from PySide6.QtWidgets import QAbstractButton, QWidget

from ...animation import stop_tween, tween_value
from ._dot_track import (
    _FLAT_TRACK_COUNT,
    _FULL_TRACK_COUNT,
    _HIT_HALF_WIDTH,
    _TRACK_HEIGHT,
    _Mark,
    _project_marks,
    _row_center,
    _track_pose,
    _track_width,
    _TrackPose,
)
from ._glass import _GlassSample

_DOT_HEIGHT = 8
_PILL_WIDTH = 24
_SPRING_MS = 440
_SURFACE_TENSION_REACH = 10.0
_SURFACE_TENSION_DELAY = 0.065
_NECK_STEP = 0.5


def _smoothstep(value: float) -> float:
    """平滑插值到两端。

    Args:
        value: 原始进度，限制在 0 到 1。

    Returns:
        插值后的进度。
    """
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


def _liquid_profile(
    x: float, cap: float, radius: float, dot: float, dot_radius: float, tension: float
) -> tuple[float, float]:
    """求两侧圆弧融合后的轮廓。

    Args:
        x: 采样横坐标。
        cap: 胶囊端帽中心横坐标。
        radius: 端帽半径。
        dot: 圆点中心横坐标。
        dot_radius: 圆点半径。
        tension: 融合强度。

    Returns:
        轮廓高度与切线斜率。
    """
    a, b = x - cap, x - dot
    first, second = radius**2 - a**2, dot_radius**2 - b**2
    overlap = max(0.0, tension - abs(first - second)) / tension
    squared = max(first, second) + tension * overlap**2 / 4
    height = sqrt(max(0.0, squared))
    blend = 0.5 * overlap if first >= second else 1.0 - 0.5 * overlap
    slope = -(a * (1 - blend) + b * blend) / height if height else 0.0
    return height, slope


def _liquid_contour(
    rect: QRectF, marks: list[_Mark], scale: float
) -> tuple[QPainterPath, set[int]]:
    """生成胶囊和相邻圆点的融合轮廓。

    Args:
        rect: 胶囊边界。
        marks: 当前指示带的圆点。
        scale: 指示带缩放比例。

    Returns:
        液桥轮廓及已并入的圆点索引。
    """
    radius = rect.height() / 2
    reach = _SURFACE_TENSION_REACH * scale
    if radius <= 0 or reach <= 0:
        return QPainterPath(), set()
    left, right = rect.left() + radius, rect.right() - radius
    y = rect.center().y()
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.WindingFill)
    merged = set()
    for mark in marks:
        if left <= mark.x <= right:
            continue
        cap = left if mark.x < left else right
        gap = abs(mark.x - cap) - radius - mark.radius
        contact = _smoothstep(1.0 - max(0.0, gap) / reach)
        if contact <= 0:
            continue
        distance = abs(mark.x - cap)
        tension = min(1.6 * (radius + mark.radius) ** 2 * contact, 0.92 * distance**2)
        joint = (cap + mark.x) / 2
        half_span = tension / (4 * distance)
        if _liquid_profile(joint, cap, radius, mark.x, mark.radius, tension)[0] <= 0:
            continue
        start, end = joint - half_span, joint + half_span
        # 融合带两端与原始圆弧重叠，只重建中间收腰的部分。
        steps = max(2, ceil((end - start) / (_NECK_STEP * scale)))
        profile = []
        for j in range(steps + 1):
            x = start + (end - start) * j / steps
            height, slope = _liquid_profile(x, cap, radius, mark.x, mark.radius, tension)
            profile.append((x, height, slope))
        bridge = QPainterPath()
        for side, segment in ((-1, profile), (1, profile[::-1])):
            x, h, _ = segment[0]
            if side < 0:
                bridge.moveTo(x, y - h)
            else:
                bridge.lineTo(x, y + h)
            for (a, h, dh), (b, k, dk) in pairwise(segment):
                dx = (b - a) / 3
                first = max(0.0, h + dx * dh)
                second = max(0.0, k - dx * dk)
                bridge.cubicTo(a + dx, y + side * first, b - dx, y + side * second, b, y + side * k)
        bridge.closeSubpath()
        path.addPath(bridge)
        path.addEllipse(QPointF(mark.x, y), mark.radius, mark.radius)
        merged.add(mark.index)
    return path, merged


@dataclass(frozen=True, slots=True)
class _Edge:
    """一条胶囊边缘的位置和瞬时速度。"""

    x: float
    velocity: float = 0.0

    def advance(self, target: float, seconds: float, *, leading: bool) -> _Edge:
        """用欠阻尼弹簧计算位置和速度，前缘比后缘反应更快。

        Args:
            target: 边缘的目标坐标。
            seconds: 此次过渡已经经过的秒数。
            leading: 是否为运动方向上的前缘。

        Returns:
            当前时刻的边缘状态。
        """
        damping, frequency = (18.0, 22.0) if leading else (15.0, 16.0)
        distance = self.x - target
        rest = (self.velocity + damping * distance) / frequency
        phase = frequency * seconds
        decay = exp(-damping * seconds)
        wave = distance * cos(phase) + rest * sin(phase)
        speed = frequency * (rest * cos(phase) - distance * sin(phase))
        return _Edge(target + decay * wave, decay * (speed - damping * wave))


class _Dot(QAbstractButton):
    """将点击和键盘焦点交给 Qt，圆点由父层统一绘制。"""

    def paintEvent(self, event) -> None:
        """仅在键盘聚焦时描绘细轮廓。

        Args:
            event: Qt 绘制事件。
        """
        if self.hasFocus():
            with QPainter(self) as painter:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setPen(QPen(self.palette().windowText().color(), 1))
                painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 2, -1, -2), 6, 6)


class _Indicator(QWidget):
    """绘制完整的短指示带，或沿弧线滚动的长指示带。"""

    def __init__(self, carousel) -> None:
        """创建指示器的画布和毛玻璃缓存。

        Args:
            carousel: 拥有该指示器的轮播。
        """
        super().__init__(carousel._viewport)
        self._carousel = carousel
        self.glass = _GlassSample()
        self.tint = QColor()
        self._dark = False
        self._motion = None
        self._target: tuple[int, float] | None = None
        self._edges: tuple[_Edge, _Edge] | None = None
        self._phase_motion = None
        self._phase = 0.0
        self._phase_target = 0
        self._count = 0
        self._selected = -1
        self._loop = False
        self._scrubbing = False
        self._marks: list[_Mark] = []
        self._buttons: list[_Dot] = []
        self._active_buttons: dict[int, _Dot] = {}

    def set_theme(self, theme: str) -> None:
        """暗色用深色玻璃，亮色用浅色玻璃。

        Args:
            theme: 实际应用的亮色或暗色主题。
        """
        self._dark = theme == "dark"
        self.tint = QColor(48, 48, 51, 196) if self._dark else QColor(248, 248, 251, 200)
        self.update()

    def set_dots(
        self, count: int, index: int, *, loop: bool, animated: bool, direction: int = 0
    ) -> None:
        """同步页数和选中项，从拖动或切页留下的进度继续。

        Args:
            count: 圆点模式下的页数，其他模式传零。
            index: 当前页索引。
            loop: 是否允许环绕。
            animated: 是否从当前画面过渡。
            direction: 本次导航的逻辑方向，正值前进、负值后退。
        """
        rebuild = count != self._count or loop != self._loop
        scrubbed = self._scrubbing
        previous = self._selected
        self._count, self._selected, self._loop = count, index, loop
        self._scrubbing = False
        if rebuild:
            stop_tween(self, "_phase_motion")
            self._phase_target = index
            self._phase = float(index)
        elif count > _FULL_TRACK_COUNT and (index != previous or scrubbed):
            step = index - previous
            if loop and direction:
                step = step % count if direction > 0 else -(-step % count)
            self._phase_target += step
            distance = abs(self._phase_target - self._phase)
            tween_value(
                self,
                "_phase_motion",
                self._phase,
                float(self._phase_target),
                self._set_phase,
                duration=300 + min(170, round(max(0.0, distance - 1) * 27)),
                animated=animated,
            )
        self._layout_marks()
        center = self._page_center(index) if count else None
        self._move_pill(
            index,
            center,
            animated=animated and not rebuild,
            direction=direction,
            force=rebuild or scrubbed,
        )

    def _set_phase(self, phase: float) -> None:
        """滚轮每帧重新投影邻页，圆点沿弧线滚入和淡出。

        Args:
            phase: 连续的滚轮中心位置，以页数为单位。
        """
        self._phase = phase
        self._layout_marks()

    def _layout_marks(self) -> None:
        """刷新当前投影并复用少量点击控件。"""
        self._marks = _project_marks(
            self._count, self.width(), self._phase, loop=self._loop, mirrored=self._mirrored()
        )
        visible = [mark for mark in self._marks if mark.opacity >= 0.08]
        wanted = {mark.index for mark in visible}
        previous_order = tuple(self._active_buttons)
        for index, button in self._active_buttons.items():
            if index not in wanted:
                button.hide()

        free = iter(button for button in self._buttons if button.isHidden())
        active = {}
        for offset, mark in enumerate(visible):
            button = self._active_buttons.get(mark.index)
            if button is None:
                button = next(free, None)
                if button is None:
                    button = _Dot(self, checkable=True)
                    button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
                    button.setCursor(Qt.CursorShape.PointingHandCursor)
                    button.clicked.connect(partial(self._select_dot, button))
                    self._buttons.append(button)
                button.setProperty("slideIndex", mark.index)
                button.setToolTip(f"第 {mark.index + 1} 页")
            active[mark.index] = button
            selected = mark.index == self._selected
            if button.isChecked() != selected or button.isHidden():
                button.setChecked(selected)
                button.setAccessibleName(
                    f"第 {mark.index + 1} 页" + ("，当前页" if selected else "")
                )
            button.setProperty("trackSlot", mark.slot)
            left, right = mark.x - _HIT_HALF_WIDTH, mark.x + _HIT_HALF_WIDTH
            if offset > 0:
                left = max(left, (visible[offset - 1].x + mark.x) / 2)
            if offset + 1 < len(visible):
                right = min(right, (visible[offset + 1].x + mark.x) / 2)
            button.setGeometry(round(left), 0, max(1, round(right) - round(left)), _TRACK_HEIGHT)
            if button.isHidden():
                button.show()
        self._active_buttons = active
        if tuple(active) != previous_order:
            for first, second in pairwise(active.values()):
                QWidget.setTabOrder(first, second)
        self.update()

    def _select_dot(self, button: _Dot) -> None:
        """点击跨过首尾的可见圆点时，沿滚轮显示的方向导航。

        Args:
            button: 触发导航的圆点按钮。
        """
        index = button.property("slideIndex")
        if index == self._selected:
            button.setChecked(True)
            return
        if self._count > _FULL_TRACK_COUNT and self._loop:
            offset = button.property("trackSlot") - self._phase_target
            self._carousel._navigate(self._carousel._slides[index], 1 if offset > 0 else -1, True)
        else:
            self._carousel.set_current_index(index)

    def _mirrored(self) -> bool:
        """指示带遵循界面的阅读方向。

        Returns:
            水平轮播从右到左排列时返回 True。
        """
        return self.layoutDirection() == Qt.LayoutDirection.RightToLeft

    def _page_center(self, index: int) -> float:
        """读取选中标记在当前模式下的基准位置。

        Args:
            index: 待定位的页索引。

        Returns:
            该页圆点的横向中心。
        """
        if self._count > _FULL_TRACK_COUNT:
            return self.width() / 2
        return _row_center(index, self._count, self.width(), mirrored=self._mirrored())

    def _scale(self) -> float:
        """让圆点和胶囊在窄视口内与间距一起缩放。

        Returns:
            当前可用宽度相对完整指示带宽度的缩放比例。
        """
        return min(1.0, self.width() / _track_width(self._count))

    def scrub(self, anchor: int, neighbor: int | None, offset: float) -> None:
        """用页面的实际位移推进或倒放指示器。

        Args:
            anchor: 拖动起始页。
            neighbor: 当前拖向的相邻页。
            offset: 按视口归一化的位移，负值表示前进。
        """
        if not self._count:
            return
        stop_tween(self, "_motion")
        stop_tween(self, "_phase_motion")
        self._scrubbing = True
        direction = 1 if offset < 0 else -1
        progress = abs(offset)
        center = self._page_center(anchor)
        stretch = 0.0
        if self._count > _FULL_TRACK_COUNT:
            slot = anchor
            if self._loop:
                slot += round((self._phase_target - slot) / self._count) * self._count
            self._set_phase(slot + direction * progress if neighbor is not None else float(slot))
            stretch = 5 * self._scale() * sin(pi * progress) if neighbor is not None else 0.0
        elif neighbor is not None:
            travel = self._page_center(neighbor) - center
            center += travel * progress
            direction = 1 if travel > 0 else -1
            stretch = min(10 * self._scale(), abs(travel) * 0.36) * sin(pi * progress)
        if self._count > _FULL_TRACK_COUNT and self._mirrored():
            direction *= -1
        half_width = _PILL_WIDTH * self._scale() / 2
        if self._count <= _FULL_TRACK_COUNT:
            left_stretch = right_stretch = stretch / 2
        else:
            left_stretch = stretch if direction < 0 else 0
            right_stretch = stretch if direction > 0 else 0
        self._edges = (
            _Edge(center - half_width - left_stretch),
            _Edge(center + half_width + right_stretch),
        )
        self.update()

    def _move_pill(
        self, index: int, center: float | None, *, animated: bool, direction: int, force: bool
    ) -> None:
        """把胶囊移到指定圆点，从当前绘制状态和速度继续。

        Args:
            index: 当前页的逻辑索引。
            center: 目标圆点的中心坐标，无圆点时为 None。
            animated: 是否播放弹簧过渡。
            direction: 导航的逻辑方向。
            force: 从同一页的拖动回弹时，也重新计算目标。
        """
        if center is None:
            stop_tween(self, "_motion")
            self._target = self._edges = None
            self.update()
            return
        previous = self._target
        target = (index, center)
        if target == previous and not force:
            return
        self._target = target
        half_width = _PILL_WIDTH * self._scale() / 2
        left, right = center - half_width, center + half_width

        def finish() -> None:
            """将已经停稳的边缘精确落在目标上。"""
            self._edges = (_Edge(left), _Edge(right))
            self.update()

        if not animated or previous is None or self._edges is None:
            stop_tween(self, "_motion")
            finish()
            return

        start_left, start_right = self._edges
        current_center = (start_left.x + start_right.x) / 2
        to_right = center > current_center
        if center == previous[1] and index != previous[0]:
            # 滚轮经过中央标记时，胶囊向导航方向伸展。
            to_right = ((direction or (index - previous[0])) > 0) != self._mirrored()
            if to_right:
                start_right = _Edge(start_right.x, start_right.velocity + 160)
            else:
                start_left = _Edge(start_left.x, start_left.velocity - 160)

        def step(seconds: float) -> None:
            """让前缘先到达，后缘回弹收拢，圆点位置始终固定。

            Args:
                seconds: 当前动画已运行的秒数。
            """
            self._edges = (
                start_left.advance(left, seconds, leading=not to_right),
                start_right.advance(right, seconds, leading=to_right),
            )
            if self._count <= _FLAT_TRACK_COUNT:
                duration = _SPRING_MS / 1000
                phase = pi * seconds / duration
                lag = _SURFACE_TENSION_DELAY * sin(phase) ** 2
                speed = 1.0 - _SURFACE_TENSION_DELAY * pi / duration * sin(2 * phase)
                trailing = seconds - lag
                if to_right:
                    edge = start_left.advance(left, trailing, leading=False)
                    self._edges = (_Edge(edge.x, edge.velocity * speed), self._edges[1])
                else:
                    edge = start_right.advance(right, trailing, leading=False)
                    self._edges = (self._edges[0], _Edge(edge.x, edge.velocity * speed))
            self.update()

        tween_value(
            self,
            "_motion",
            0.0,
            _SPRING_MS / 1000,
            step,
            duration=_SPRING_MS,
            easing=QEasingCurve.Type.Linear,
            on_finished=finish,
        )

    def pill_rect(self) -> QRectF:
        """返回当前胶囊旋转前的矩形。

        Returns:
            当前胶囊变换前的绘制矩形，无胶囊时为空矩形。
        """
        geometry = self._pill_geometry()
        return geometry[0] if geometry is not None else QRectF()

    def _pill_geometry(self) -> tuple[QRectF, _TrackPose] | None:
        """按动画位置计算胶囊中心及其沿曲线的外观。

        Returns:
            当前胶囊的绘制矩形和弧线姿态，无胶囊时返回 None。
        """
        if self._edges is None:
            return None
        left, right = (edge.x for edge in self._edges)
        center = (left + right) / 2
        pose = _track_pose(center, self._count, self.width())
        dot_height = _DOT_HEIGHT * self._scale()
        height = dot_height * pose.scale
        width = max(dot_height, right - left) * pose.scale
        return QRectF(center - width / 2, pose.y - height / 2, width, height), pose

    def _pill_path(self) -> tuple[QPainterPath, float]:
        """旋转胶囊的裁切轮廓，背景模糊仍与页面对齐。

        Returns:
            经过缩放和倾斜后的路径及不透明度。
        """
        path = QPainterPath()
        geometry = self._pill_geometry()
        if geometry is None:
            return path, 1.0
        rect, pose = geometry
        radius = rect.height() / 2
        path.addRoundedRect(rect, radius, radius)
        if pose.angle:
            center = rect.center()
            rotation = QTransform().translate(center.x(), center.y())
            rotation.rotate(pose.angle)
            rotation.translate(-center.x(), -center.y())
            path = rotation.map(path)
        return path, pose.opacity

    def _liquid_shape(self, pill: QPainterPath) -> tuple[QPainterPath, set[int]]:
        """把接触的圆点并入胶囊轮廓。

        Args:
            pill: 原始胶囊轮廓。

        Returns:
            融合轮廓及已并入的圆点索引。
        """
        if self._count > _FLAT_TRACK_COUNT or self._edges is None:
            return pill, set()
        rect = self.pill_rect()
        if rect.isEmpty():
            return pill, set()
        liquid, merged = _liquid_contour(rect, self._marks, self._scale())
        if not merged:
            return pill, merged
        fused = QPainterPath(pill)
        fused.setFillRule(Qt.FillRule.WindingFill)
        fused.addPath(liquid)
        return fused, merged

    def paintEvent(self, event) -> None:
        """将模糊、主题色和一层边缘反光裁在指示器内。

        Args:
            event: Qt 绘制事件。
        """
        shapes = QPainterPath()
        shapes.setFillRule(Qt.FillRule.WindingFill)
        fill = QColor(self.tint)
        fading = []
        if not self._carousel._counter.isHidden():
            rect = QRectF(self.rect()).adjusted(0, 1, 0, -1)
            shapes.addRoundedRect(rect, rect.height() / 2, rect.height() / 2)
            fill.setAlpha(196)
        else:
            pill, pill_opacity = self._pill_path()
            pill, merged = self._liquid_shape(pill)
            for mark in self._marks:
                if mark.index in merged:
                    continue
                opacity = mark.opacity
                rect = QRectF(
                    mark.x - mark.radius, mark.y - mark.radius, 2 * mark.radius, 2 * mark.radius
                )
                dot = QPainterPath()
                dot.addEllipse(rect)
                if (opacity != 1.0 or pill_opacity != 1.0) and pill.intersects(dot):
                    dot = dot.subtracted(pill)
                if opacity == 1.0:
                    shapes.addPath(dot)
                else:
                    fading.append((dot, opacity))
            if pill_opacity == 1.0:
                shapes.addPath(pill)
            else:
                fading.append((pill, pill_opacity))
        with QPainter(self) as painter:
            for shape, opacity in fading:
                painter.setOpacity(opacity)
                self._paint_glass(painter, shape, fill)
            painter.setOpacity(1)
            self._paint_glass(painter, shapes, fill)

    def _paint_glass(self, painter: QPainter, shapes: QPainterPath, fill: QColor) -> None:
        """将玻璃与高光一起绘制在标记轮廓内。

        Args:
            painter: 用于绘制玻璃背景的画笔。
            shapes: 要绘制的圆点或胶囊路径。
            fill: 覆盖在模糊背景上的玻璃色。
        """
        if shapes.isEmpty():
            return
        bounds = shapes.boundingRect()
        highlight = QLinearGradient(0, bounds.top(), 0, bounds.bottom())
        highlight.setColorAt(0.0, QColor(255, 255, 255, 122 if self._dark else 185))
        highlight.setColorAt(0.24, QColor(255, 255, 255, 0))
        highlight.setColorAt(0.72, QColor(0, 0, 0, 0))
        highlight.setColorAt(1.0, QColor(0, 0, 0, 55))
        self.glass.paint(painter, shapes)
        painter.fillPath(shapes, fill)
        painter.fillPath(shapes, highlight)
