"""支持轨道拉伸与回弹的单值滑块。"""

import math
from collections.abc import Callable, Sequence

from PySide6.QtCore import QEasingCurve, QEvent, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QBoxLayout, QSizePolicy, QWidget

from ...animation import stop_tween, tween_value
from ...animation.spring import spring_displacement
from ...core import ThemeProvider
from ._elastic_paint import THUMB_MAX_RADIUS, _bounds, _position, paint_slider
from .values import clamp_value, format_value, ratio_of, snap_value, value_at_ratio

_MAX_TICKS = 101
_VOLUME_LOW = "simple-line-icons--volume-1"
_VOLUME_HIGH = "fluent-mdl2--volume-3"


class ElasticSlider(QWidget):
    """单值滑块，拖出端点时拉伸轨道。

    Attributes:
        value_changed: 实时数值变化，单位与值域相同。
        change_end: 用户松手、完成键盘或滚轮操作时的数值。
        interaction_started: 指针或滚轮开始一次交互。
        interaction_cancelled: 交互被取消，未提交。
        drag_preview_changed: 指针拖动时的提示锚点和格式化数值。
    """

    value_changed = Signal(float)
    change_end = Signal(float)
    interaction_started = Signal()
    interaction_cancelled = Signal()
    drag_preview_changed = Signal(QPointF, str)

    def __init__(
        self,
        value: float | None = None,
        *,
        default_value: float = 50,
        min_value: float = 0,
        max_value: float = 100,
        step: float = 0,
        orientation: str = "horizontal",
        start_content: str | QWidget | None = _VOLUME_LOW,
        end_content: str | QWidget | None = _VOLUME_HIGH,
        icon_placement: str = "outside",
        value_position: str = "top",
        value_formatter: Callable[[float], str] | None = None,
        ticks: bool | Sequence[float] = False,
        thumb: bool = False,
        fill_from: float | None = None,
        thickness: float = 6,
        active_thickness: float = 12,
        min_track_cross_size: float = 24,
        radius: float | None = None,
        rest_opacity: float = 0.7,
        grow_on_hover: bool = True,
        max_stretch: float = 50,
        bounce: float = 0.5,
        jump_to_click: bool = True,
        enable_wheel: bool = False,
        track_color: str | QColor | None = None,
        range_color: str | QColor | None = None,
        icon_color: str | QColor | None = None,
        content_color: str | QColor | None = None,
        fill_content_color: str | QColor | None = None,
        thumb_color: str | QColor | None = "#FFFFFF",
        is_disabled: bool = False,
        accessible_name: str = "滑块",
        disable_animation: bool = False,
        theme: str = "auto",
        parent: QWidget | None = None,
    ):
        """配置滑块的值域、内容、外观与交互。

        Args:
            value: 指定初始值，省略时使用 default_value。
            default_value: 未指定 value 时的初始值。
            min_value: 值域下限。
            max_value: 值域上限。
            step: 吸附步长，0 表示连续调节。
            orientation: horizontal 或 vertical。
            start_content: 起点旁的图标名、控件或 None。
            end_content: 终点旁的图标名、控件或 None。
            icon_placement: outside 或 inside。
            value_position: top、bubble、inside 或 none。
            value_formatter: 把数值转换为显示文本的函数。
            ticks: 自动刻度开关，或显式刻度值序列。
            thumb: 是否绘制滑块手柄。
            fill_from: 填充起点，None 表示最小值。
            thickness: 轨道静止时的厚度。
            active_thickness: 轨道交互时的厚度。
            min_track_cross_size: 轨道点击区在垂直于滑动方向上的最小尺寸，另计绘制边距。
            radius: 圆角像素值，None 使用轨道厚度的一半。
            rest_opacity: 静止时轨道不透明度，范围 0 到 1。
            grow_on_hover: 是否在悬停或键盘聚焦时增厚。
            max_stretch: 越界的最大弹性伸长量，单位为像素。
            bounce: 回弹强度，范围 0 到 1。
            jump_to_click: 按下时是否跳到指针位置。
            enable_wheel: 是否使用滚轮调值。
            track_color: 未填充轨道色，None 使用主题色。
            range_color: 已填充轨道色，None 使用主题前景色。
            icon_color: 图标色，None 使用主题前景色。
            content_color: 数值文字色，None 使用主题前景色。
            fill_content_color: 填充区内容色，None 自动选对比色。
            thumb_color: 手柄填充色，None 跟随主题前景色。
            is_disabled: 是否禁用。
            accessible_name: 屏幕阅读器使用的名称。
            disable_animation: 是否关闭过渡和物理拉伸。
            theme: auto、light 或 dark。
            parent: Qt 父控件。

        Raises:
            ValueError: 模式、值域、步长或外观数值无效。
        """
        super().__init__(parent)
        if orientation not in ("horizontal", "vertical"):
            raise ValueError("orientation 必须是 horizontal 或 vertical")
        if icon_placement not in ("outside", "inside"):
            raise ValueError("icon_placement 必须是 outside 或 inside")
        if value_position not in ("top", "bubble", "inside", "none"):
            raise ValueError("value_position 必须是 top、bubble、inside 或 none")
        if not math.isfinite(step) or step < 0:
            raise ValueError("step 必须是非负有限数")
        distances = (thickness, active_thickness, min_track_cross_size, max_stretch)
        if radius is not None:
            distances += (radius,)
        if any(not math.isfinite(amount) or amount < 0 for amount in distances):
            raise ValueError("轨道尺寸、圆角和伸长量必须是非负有限数")
        if not 0 <= rest_opacity <= 1 or not 0 <= bounce <= 1:
            raise ValueError("rest_opacity 和 bounce 必须在 0 到 1 之间")
        self._check_range(min_value, max_value)
        self._minimum, self._maximum, self._step = min_value, max_value, step
        self._value = self._normalize(default_value if value is None else value)
        self._vertical = orientation == "vertical"
        self._inside = icon_placement == "inside"
        self._contents = (start_content, end_content)
        self._value_position = value_position
        self._formatter = value_formatter
        self._ticks = ticks if isinstance(ticks, bool) else tuple(ticks)
        self._fill_from = fill_from
        self._thumb = thumb
        self._thickness, self._active_thickness = thickness, active_thickness
        self._radius, self._rest_opacity = radius, rest_opacity
        self._grow_on_hover, self._stretch_limit, self._bounce = grow_on_hover, max_stretch, bounce
        self._jump_to_click, self._enable_wheel = jump_to_click, enable_wheel
        self._colors = (
            track_color,
            range_color,
            icon_color,
            content_color,
            fill_content_color,
            thumb_color,
        )
        self._animate = not disable_animation
        self._progress = self._ratio(self._value)
        self._engagement = self._stretch = 0.0
        self._stretch_side = 1
        self._drag: tuple[float, float] | None = None
        self._hovered = False
        self._keyboard_focused = False
        self._icon_cache = {}
        self._wheel_end = QTimer(self, singleShot=True, interval=200)
        self._wheel_end.timeout.connect(self._finish_wheel)
        self._wheel_active = False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(accessible_name)
        self._setup_layout(min_track_cross_size)
        self._update_text()
        self.set_theme(theme)
        self.setEnabled(not is_disabled)

    def _setup_layout(self, min_track_cross_size: float):
        """保留伸长空间，并将外侧控件排在轨道两端。

        Args:
            min_track_cross_size: 轨道点击区的最小横截尺寸。
        """
        direction = (
            QBoxLayout.Direction.BottomToTop if self._vertical else QBoxLayout.Direction.LeftToRight
        )
        layout = QBoxLayout(direction, self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self._track_area = QWidget(self)
        self._track_area.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        cross = math.ceil(max(min_track_cross_size, self._thickness, self._active_thickness)) + 4
        if self._value_position in ("top", "bubble"):
            cross += 60 if self._vertical else self.fontMetrics().height() + 10
        if self._vertical:
            self._track_area.setMinimumSize(cross, 60)
            self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        else:
            self._track_area.setMinimumSize(60, cross)
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout.addWidget(self._track_area, 1)
        slots = []
        for index, content in enumerate(self._contents):
            if isinstance(content, QWidget):
                content.setParent(self)
                if not self._inside:
                    layout.insertWidget(index * 2, content, 0, Qt.AlignmentFlag.AlignCenter)
                else:
                    content.hide()
            elif isinstance(content, str) and not self._inside:
                slot = QWidget(self)
                slot.setFixedSize(20, 20)
                slot.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                layout.insertWidget(index * 2, slot, 0, Qt.AlignmentFlag.AlignCenter)
                slots.append(slot)
                continue
            slots.append(None)
        self._icon_slots = tuple(slots)

    def sizeHint(self) -> QSize:
        """提供横向或纵向滑块的建议尺寸。

        Returns:
            考虑外侧控件后的建议尺寸。
        """
        size = self.layout().sizeHint()
        return size.expandedTo(QSize(0, 180) if self._vertical else QSize(180, 0))

    @staticmethod
    def _check_range(minimum: float, maximum: float):
        """校验值域。

        Args:
            minimum: 下限。
            maximum: 上限。

        Raises:
            ValueError: 上下限无效、下限大于上限，或跨度超出有限数范围。
        """
        if maximum < minimum or not all(map(math.isfinite, (minimum, maximum, maximum - minimum))):
            raise ValueError("必须提供有效的有限值域")

    def _normalize(self, value: float) -> float:
        """截断数值并应用步长。

        Args:
            value: 待规范化的数值。

        Returns:
            有效滑块值。

        Raises:
            ValueError: 数值不是有限数。
        """
        if not math.isfinite(value):
            raise ValueError("value 必须是有限数")
        if value <= self._minimum or value >= self._maximum:
            return clamp_value(value, self._minimum, self._maximum)
        return snap_value(value, self._minimum, self._maximum, self._step)

    def value(self) -> float:
        """读取当前数值。

        Returns:
            应用值域与步长后的数值。
        """
        return self._value

    def set_value(self, value: float, *, animated: bool = True):
        """设置数值。程序更新只触发 value_changed。

        Args:
            value: 新数值。
            animated: 是否平滑更新填充轨道。

        Raises:
            ValueError: 数值不是有限数。
        """
        value = self._normalize(value)
        changed = value != self._value
        self._value = value
        if changed:
            self._update_text()
        target = self._ratio(value)
        animate = self._animate and animated and self.isVisible()
        runner = getattr(self, "_fill_tween", None)
        if not (animate and runner is not None and runner.endValue() == target):
            tween_value(
                self,
                "_fill_tween",
                self._progress,
                target,
                self._set_progress,
                duration=65 if self._drag else 150,
                animated=animate,
            )
        self._refresh_preview()
        if changed:
            self.value_changed.emit(value)

    def set_range(self, minimum: float, maximum: float):
        """同时修改上下限，并将当前值约束到新值域。

        Args:
            minimum: 新下限。
            maximum: 新上限。

        Raises:
            ValueError: 上下限无效。
        """
        self._check_range(minimum, maximum)
        self._minimum, self._maximum = minimum, maximum
        self.set_value(self._value, animated=False)

    def set_theme(self, theme: str):
        """设置主题模式。

        Args:
            theme: auto、light 或 dark。

        Raises:
            ValueError: 主题名称无效。
        """
        if theme not in ("auto", "light", "dark"):
            raise ValueError("theme 必须是 auto、light 或 dark")
        provider = ThemeProvider.instance()
        self._theme_mode = theme
        if theme == "auto":
            provider.register(self)
        else:
            provider.unregister(self)
            self._apply_provider_theme(theme)

    def set_track_color(self, color: str | QColor | None = None):
        """更新轨道底色，保留进度填充与交互状态。

        Args:
            color: 轨道底色，None 恢复默认主题轨道色。
        """
        self._colors = (color, *self._colors[1:])
        self.update()

    def _apply_provider_theme(self, theme: str):
        """刷新轨道和图标的主题色。

        Args:
            theme: 当前实际主题。
        """
        self._theme = theme
        self._icon_cache.clear()
        self.update()

    def _ratio(self, value: float) -> float:
        """换算指定值的轨道进度。

        Args:
            value: 要显示的数值。

        Returns:
            0 到 1 的进度。
        """
        return ratio_of(value, self._minimum, self._maximum)

    def _update_text(self):
        """更新可见数值和辅助技术可读的描述。"""
        self._display = format_value(self._value, False, self._step or 0.01, self._formatter)
        self.setAccessibleDescription(self._display)

    def _set_progress(self, progress: float):
        """更新填充动画帧。

        Args:
            progress: 当前显示进度。
        """
        self._progress = progress
        self._refresh_preview()

    def _set_engagement(self, progress: float):
        """更新轨道聚焦和悬停的动画帧。

        Args:
            progress: 当前交互过渡进度。
        """
        self._engagement = progress
        self._refresh_preview()

    def _set_stretch(self, stretch: float):
        """更新端点位移。

        Args:
            stretch: 当前伸长距离，单位为像素。
        """
        if self._stretch != stretch:
            self._stretch = stretch
            self._refresh_preview()

    def _refresh_preview(self):
        """重绘当前帧，并在拖动时通知提示跟随填充末端。"""
        self.update()
        if self._drag is not None and self.isVisible():
            track, _ = _bounds(self)
            point = _position(track, self._progress, self._vertical)
            if not self._vertical:
                point.setY(track.top())
            self.drag_preview_changed.emit(point, self._display)

    def _animate_engagement(self):
        """根据悬停、键盘焦点或拖动状态增厚轨道。"""
        target = float(
            self.isEnabled() and (self._hovered or self._keyboard_focused or self._drag is not None)
        )
        tween_value(
            self,
            "_engagement_tween",
            self._engagement,
            target,
            self._set_engagement,
            duration=150,
            animated=self._animate,
        )

    def _return_to_rest(self):
        """从当前位移回弹并收敛到零。"""
        start = self._stretch
        if not self._animate or not start:
            self._set_stretch(0.0)
            return
        damping = 1 - 0.9 * self._bounce
        frequency = (8 + 10 * self._bounce) / 0.32

        def frame(progress: float):
            """计算阻尼弹簧当前位置。

            Args:
                progress: 0 到 1 的动画进度。
            """
            distance = spring_displacement(progress * 0.32, frequency, damping)
            self._set_stretch(start * distance * (1 - progress**6))

        tween_value(
            self,
            "_stretch_tween",
            0.0,
            1.0,
            frame,
            duration=320,
            easing=QEasingCurve.Type.Linear,
        )

    def _track_bounds(self) -> QRectF:
        """读取当前布局中的静止轨道。

        Returns:
            滑块本地坐标下的轨道矩形。
        """
        track, _ = self._track_geometry()
        return track

    def _track_geometry(self) -> tuple[QRectF, float]:
        """预留手柄和抗锯齿边距后，再计算可用于拉伸的空间。

        Returns:
            静止轨道矩形及单端可拉伸的最大长度。
        """
        area = QRectF(self._track_area.geometry())
        if self._value_position in ("top", "bubble"):
            if self._vertical:
                area.adjust(0, 0, -60, 0)
            else:
                area.adjust(0, self.fontMetrics().height() + 10, 0, 0)
        band = max(1.0, self._thickness, self._active_thickness)
        length = area.height() if self._vertical else area.width()
        clearance = 1 + (THUMB_MAX_RADIUS if self._thumb else 0)
        max_inset = max(0.0, (length - 1) / 2)
        capacity = min(self._stretch_limit, length * 0.13, max(0.0, max_inset - clearance))
        inset = min(max_inset, max(6.0, clearance + capacity))
        if self._vertical:
            return QRectF(
                area.center().x() - band / 2, area.top() + inset, band, max(1, length - 2 * inset)
            ), capacity
        return QRectF(
            area.left() + inset, area.center().y() - band / 2, max(1, length - 2 * inset), band
        ), capacity

    def _pointer_ratio(self, point) -> float:
        """将指针映射到允许越界的进度。

        Args:
            point: 滑块坐标系中的指针位置。

        Returns:
            未截断的进度。
        """
        track = self._track_bounds()
        if self._vertical:
            return (track.bottom() - point.y()) / track.height()
        return (point.x() - track.left()) / track.width()

    def _drag_to(self, pointer: float):
        """将拖动换算成值和弹性位移。

        Args:
            pointer: 当前指针的未截断进度。
        """
        if self._drag is None:
            return
        initial_pointer, initial_value = self._drag
        raw = pointer if self._jump_to_click else initial_value + pointer - initial_pointer
        ratio = clamp_value(raw, 0, 1)
        track, limit = self._track_geometry()
        length = track.height() if self._vertical else track.width()
        if raw != ratio:
            self._stretch_side = 1 if raw > 1 else -1
        self._set_stretch(
            limit * math.tanh(abs(raw - ratio) * length / (2 * limit))
            if limit > 0 and self._animate
            else 0.0
        )
        self.set_value(value_at_ratio(ratio, self._minimum, self._maximum))

    def mousePressEvent(self, event):
        """开始指针拖动。

        Args:
            event: Qt 鼠标按下事件。
        """
        if event.button() != Qt.MouseButton.LeftButton or not self._track_area.geometry().contains(
            event.position().toPoint()
        ):
            event.ignore()
            return
        self._finish_wheel()
        stop_tween(self, "_stretch_tween")
        self.setFocus(Qt.FocusReason.MouseFocusReason)
        self._keyboard_focused = False
        pointer = self._pointer_ratio(event.position())
        self._drag = pointer, self._ratio(self._value)
        self.interaction_started.emit()
        self._animate_engagement()
        self._drag_to(pointer)
        event.accept()

    def mouseMoveEvent(self, event):
        """在拖动期间实时调值。

        Args:
            event: Qt 鼠标移动事件。
        """
        if self._drag is None:
            event.ignore()
            return
        self._drag_to(self._pointer_ratio(event.position()))
        event.accept()

    def mouseReleaseEvent(self, event):
        """提交拖动的最终值并播放回弹。

        Args:
            event: Qt 鼠标释放事件。
        """
        if event.button() != Qt.MouseButton.LeftButton or self._drag is None:
            event.ignore()
            return
        self._drag_to(self._pointer_ratio(event.position()))
        if self._drag is not None:
            self._drag = None
            # 松手即恢复细轨，指针再次进入时才重新触发悬停增厚。
            self._hovered = False
            self._return_to_rest()
            self._animate_engagement()
            self.change_end.emit(self._value)
        event.accept()

    def cancel_interaction(self):
        """取消正在进行的拖动或滚轮操作，保留当前值。"""
        if self._drag is None and not self._wheel_active:
            return
        if self._drag is not None:
            self._hovered = False
        self._drag = None
        self._wheel_active = False
        self._wheel_end.stop()
        self._return_to_rest()
        self._animate_engagement()
        self.interaction_cancelled.emit()

    def _increment(self) -> float:
        """计算键盘和滚轮的单步增量。

        Returns:
            显式步长或连续值域的百分之一。
        """
        return self._step or (self._maximum - self._minimum) / 100

    def keyPressEvent(self, event):
        """响应方向键、翻页键和范围端点快捷键。

        Args:
            event: Qt 键盘事件。
        """
        step = self._increment()
        page = max(step, (self._maximum - self._minimum) / 10)
        keys = Qt.Key
        leading, trailing = (
            (keys.Key_Down, keys.Key_Up) if self._vertical else (keys.Key_Left, keys.Key_Right)
        )
        values = {
            leading: self._value - step,
            trailing: self._value + step,
            keys.Key_PageDown: self._value - page,
            keys.Key_PageUp: self._value + page,
            keys.Key_Home: self._minimum,
            keys.Key_End: self._maximum,
        }
        value = values.get(event.key())
        if value is None or self._drag is not None:
            event.ignore()
            return
        self._finish_wheel()
        previous = self._value
        self.set_value(clamp_value(value, self._minimum, self._maximum))
        if previous != self._value:
            self.change_end.emit(self._value)
        elif value < self._minimum or value > self._maximum:
            self._bump(1 if value > self._maximum else -1)
        event.accept()

    def _bump(self, side: int):
        """在键盘或滚轮到达端点时提供触觉式反馈。

        Args:
            side: 起点为 -1，终点为 1。
        """
        _, capacity = self._track_geometry()
        if self._animate and capacity:
            self._stretch_side = side
            self._set_stretch(min(capacity, 5))
            self._return_to_rest()

    def wheelEvent(self, event):
        """一次连续滚轮操作只提交一次最终值。

        Args:
            event: Qt 滚轮事件。
        """
        delta = event.angleDelta().y() or event.angleDelta().x()
        if not delta:
            delta = event.pixelDelta().y() or event.pixelDelta().x()
        if not self._enable_wheel or not delta or self._drag is not None:
            event.ignore()
            return
        side = 1 if delta > 0 else -1
        value = self._normalize(self._value + side * self._increment())
        if value == self._value:
            self._bump(side)
        else:
            if not self._wheel_active:
                self._wheel_active = True
                self.interaction_started.emit()
            if self._wheel_active:
                self._wheel_end.start()
                self.set_value(value)
        event.accept()

    def _finish_wheel(self):
        """提交连续滚动结束时的数值。"""
        if self._wheel_active:
            self._wheel_active = False
            self._wheel_end.stop()
            self.change_end.emit(self._value)

    def event(self, event):
        """同步指针、焦点及 Qt 取消事件。

        Args:
            event: Qt 事件。

        Returns:
            父类事件处理结果。
        """
        result = super().event(event)
        kind = event.type()
        if kind in (QEvent.Type.Enter, QEvent.Type.Leave):
            self._hovered = kind == QEvent.Type.Enter
            self._animate_engagement()
        elif kind in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
            self._keyboard_focused = kind == QEvent.Type.FocusIn and event.reason() in (
                Qt.FocusReason.TabFocusReason,
                Qt.FocusReason.BacktabFocusReason,
                Qt.FocusReason.ShortcutFocusReason,
            )
            self._animate_engagement()
        if kind == QEvent.Type.Hide or (kind == QEvent.Type.EnabledChange and not self.isEnabled()):
            self._hovered = False
            self._keyboard_focused = False
            self.cancel_interaction()
            self._animate_engagement()
        elif kind == QEvent.Type.UngrabMouse:
            self.cancel_interaction()
        return result

    def paintEvent(self, event):
        """绘制滑块的当前帧。

        Args:
            event: Qt 绘制事件。
        """
        with QPainter(self) as painter:
            paint_slider(painter, self, _MAX_TICKS)
