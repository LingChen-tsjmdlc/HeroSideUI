"""定义 Carousel 的切页效果与自定义逐帧接口。"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from math import cos, exp, isfinite, sin, sqrt

from PySide6.QtCore import QEasingCurve, QPoint, QRectF, QSize, Qt
from PySide6.QtGui import QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QGraphicsEffect, QWidget

from ..._shared.overlays.blur import gaussian_blur

_SLIDE = QEasingCurve(QEasingCurve.Type.OutCubic).valueForProgress
_EASE = QEasingCurve(QEasingCurve.Type.InOutCubic).valueForProgress
_logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class CarouselTransitionFrame:
    """描述自定义切页在一个时刻的画面。

    Attributes:
        position: 位移进度，0 为起点，1 为目标，可超出区间产生回弹。
        scale: 两页的居中缩放比例，须大于 0 且不超过 1。
        outgoing_opacity: 离开页的不透明度，范围为 0 到 1。
        incoming_opacity: 进入页的不透明度，范围为 0 到 1。
        outgoing_blur: 离开页的高斯模糊半径，单位为逻辑像素。
        incoming_blur: 进入页的高斯模糊半径，单位为逻辑像素。
    """

    position: float
    scale: float = 1.0
    outgoing_opacity: float = 1.0
    incoming_opacity: float = 1.0
    outgoing_blur: float = 0.0
    incoming_blur: float = 0.0

    def __post_init__(self) -> None:
        """限制传给绘制系统的值。

        Raises:
            ValueError: 位移非有限值，或视觉参数超出各自的范围。
        """
        if not isfinite(self.position) or not 0 < self.scale <= 1:
            raise ValueError("切页位移须为有限数，缩放须大于 0 且不超过 1")
        if any(not 0 <= value <= 1 for value in (self.outgoing_opacity, self.incoming_opacity)):
            raise ValueError("切页透明度须介于 0 和 1 之间")
        if any(not 0 <= value <= 32 for value in (self.outgoing_blur, self.incoming_blur)):
            raise ValueError("切页模糊半径须介于 0 和 32 之间")


@dataclass(frozen=True, slots=True)
class _TransitionOptions:
    """内置过渡的参数快照，便于动画和手势保持同一套数值。"""

    blur_radius: float = 14.0
    scale_factor: float = 0.95
    fade_opacity: float = 0.0
    spring_strength: float = 1.0

    def __post_init__(self) -> None:
        """提前拒绝不可绘制的参数。

        Raises:
            ValueError: 任一参数超出对应的有效范围。
        """
        if not 0 <= self.blur_radius <= 32:
            raise ValueError("模糊深度须介于 0 和 32 个逻辑像素之间")
        if not 0 < self.scale_factor <= 1:
            raise ValueError("缩放系数须大于 0 且不超过 1")
        if not 0 <= self.fade_opacity <= 1:
            raise ValueError("淡入淡出的最小不透明度须介于 0 和 1 之间")
        if not 0.25 <= self.spring_strength <= 2:
            raise ValueError("弹簧强度须介于 0.25 和 2 之间")


_DEFAULT_TRANSITION_OPTIONS = _TransitionOptions()


def _scale(t: float, options: _TransitionOptions) -> CarouselTransitionFrame:
    """缩到指定比例后平移，最后恢复大小。

    Args:
        t: 归一化时间进度。
        options: 本次切页使用的内置参数。

    Returns:
        依次缩小、平移和恢复的画面。
    """
    position = _EASE(max(0.0, min(1.0, (t - 0.25) * 2)))
    squeeze = _EASE(min(1.0, t * 4, (1 - t) * 4))
    return CarouselTransitionFrame(position, scale=(1 - squeeze) + options.scale_factor * squeeze)


def _blur(t: float, options: _TransitionOptions) -> CarouselTransitionFrame:
    """让离开页渐模糊，进入页逐渐恢复清晰。

    Args:
        t: 归一化时间进度。
        options: 包含模糊半径的内置参数。

    Returns:
        包含两页模糊与透明度的画面。
    """
    progress = _SLIDE(t)
    return CarouselTransitionFrame(
        progress,
        outgoing_opacity=1 - 0.24 * progress,
        incoming_opacity=0.76 + 0.24 * progress,
        outgoing_blur=options.blur_radius * progress,
        incoming_blur=options.blur_radius * (1 - progress),
    )


def _fade(t: float, options: _TransitionOptions) -> CarouselTransitionFrame:
    """保留默认平移，同时交接两页的不透明度。

    Args:
        t: 归一化时间进度。
        options: 包含最小不透明度的内置参数。

    Returns:
        包含两页不透明度的平移画面。
    """
    progress = _SLIDE(t)
    amount = 1 - options.fade_opacity
    return CarouselTransitionFrame(
        progress,
        outgoing_opacity=1 - amount * progress,
        incoming_opacity=options.fade_opacity + amount * progress,
    )


def _spring_position(t: float, slope: float, strength: float) -> float:
    """计算阻尼弹簧的位置，可从已有速度开始。

    Args:
        t: 归一化时间进度。
        slope: 起始速度对应的位移斜率。
        strength: 弹性过冲的强度。

    Returns:
        可以短暂超过 1 的位移进度。
    """
    phase = 9 * t
    damping = 9 / sqrt(strength)
    position = 1 - exp(-damping * t) * (cos(phase) + ((damping - slope) / 9) * sin(phase))
    return position if t < 1 else 1.0


def _spring(t: float, options: _TransitionOptions) -> CarouselTransitionFrame:
    """先越过目标，再以逐渐衰减的幅度回弹。

    Args:
        t: 归一化时间进度。
        options: 包含弹簧强度的内置参数。

    Returns:
        带弹性位移的画面。
    """
    return CarouselTransitionFrame(_spring_position(t, 0.0, options.spring_strength))


_TRANSITIONS: dict[str, Callable[[float, _TransitionOptions], CarouselTransitionFrame]] = {
    "slide": lambda t, options: CarouselTransitionFrame(_SLIDE(t)),
    "blur": _blur,
    "scale": _scale,
    "fade": _fade,
    "spring": _spring,
}

_Transition = str | Callable[[float], CarouselTransitionFrame]
_Appearance = tuple[float, float, float]
_CLEAR: _Appearance = (1.0, 1.0, 0.0)


def _slide_time(position: float) -> float:
    """将实际位移比例换算为平移缓动曲线的时间进度。

    Args:
        position: 实际位移比例，超出 0 到 1 时取最近端点。

    Returns:
        默认平移缓动下对应的时间进度。
    """
    position = max(0.0, min(1.0, position))
    return 1 - (1 - position) ** (1 / 3)


def _retarget_position(t: float, slope: float, transition: str, spring_strength: float) -> float:
    """让新位移承接旧速度，并减速到新的落点。

    Args:
        t: 归一化时间进度。
        slope: 上一帧的速度，换算为新位移对归一化时间的斜率。
        transition: 正在接管的内置切页效果。
        spring_strength: 弹簧效果的回弹强度。

    Returns:
        接管当前运动时的位移进度。
    """
    if transition == "spring":
        if slope >= 0:
            return _spring_position(t, min(3.0, slope), spring_strength)
        # 给反向请求留一小段减速时间，从停住的位置开始弹簧回弹。
        brake = 0.08
        slope = max(-0.9, slope)
        if t < brake:
            return slope * t * (1 - t / (2 * brake))
        stopped_at = slope * brake / 2
        return stopped_at + (1 - stopped_at) * _spring_position(
            (t - brake) / (1 - brake), 0.0, spring_strength
        )
    if transition == "scale":
        # 已经进入平移阶段。保留剩余时间的最后三分之一恢复尺寸。
        t = min(1.0, 1.5 * t)
        slope /= 1.5
    # 同向时保持单调，反向时只需短距离减速就能掉头。
    slope = max(-0.9, min(3.0, slope))
    return t * t * (3 - 2 * t) + slope * t * (1 - t) ** 2


def _make_sampler(
    transition: _Transition, options: _TransitionOptions
) -> Callable[[float], CarouselTransitionFrame]:
    """选择效果函数，自定义回调出错时改用平移完成当次过渡。

    Args:
        transition: 内置效果名或自定义帧回调。
        options: 本次使用的内置效果参数。

    Returns:
        接收归一化时间并返回切页画面的函数。
    """
    if isinstance(transition, str):
        return partial(_TRANSITIONS[transition], options=options)

    def sample(progress: float) -> CarouselTransitionFrame:
        """允许自定义函数失败后仍然完成切页。

        Args:
            progress: 归一化时间进度。

        Returns:
            自定义画面或异常时的平移画面。
        """
        nonlocal transition
        try:
            frame = transition(progress)
            if not isinstance(frame, CarouselTransitionFrame):
                raise TypeError("自定义切页须返回 CarouselTransitionFrame")
            return frame
        except Exception:
            _logger.exception("自定义切页效果执行失败，本次切页改用平移")
            transition = partial(_TRANSITIONS["slide"], options=options)
            return transition(progress)

    return sample


def _appearance(frame: CarouselTransitionFrame, incoming: bool) -> _Appearance:
    """取出帧中进入页或离开页的绘制参数。

    Args:
        frame: 切页效果在当前时刻的画面。
        incoming: 是否取进入页的视觉参数。

    Returns:
        缩放比例、不透明度和模糊半径。
    """
    if incoming:
        return frame.scale, frame.incoming_opacity, frame.incoming_blur
    return frame.scale, frame.outgoing_opacity, frame.outgoing_blur


class _PageEffect(QGraphicsEffect):
    """将实时画面按帧混合，保留页面自有的图形效果。"""

    def __init__(self, parent: QWidget) -> None:
        """创建以 Qt 高斯模糊绘制实时页面的效果。

        Args:
            parent: 承载此绘制效果的页面容器。
        """
        super().__init__(parent)
        self.appearance = _CLEAR
        self._corner_radius = 0.0
        self._source = QPixmap()
        self._bounds = QRectF()
        self._downsampled = QPixmap()
        self._blurred: QPixmap | None = None
        self._blur_radius = 0.0
        self._clip_key = None
        self._clip_path = QPainterPath()
        self.setEnabled(False)

    def apply(self, appearance: _Appearance, corner_radius: float) -> None:
        """刷新尺寸、透明度与模糊，静止时由控件直接绘制。

        Args:
            appearance: 页面的缩放比例、不透明度和模糊半径。
            corner_radius: 缩放时使用的页面圆角半径。
        """
        if (appearance, corner_radius) == (self.appearance, self._corner_radius):
            return
        self.appearance = appearance
        self._corner_radius = corner_radius
        self.setEnabled(appearance != _CLEAR)
        if not self.isEnabled():
            self._source = QPixmap()
            self._downsampled = QPixmap()
            self._blurred = None
        self.update()

    def draw(self, painter: QPainter) -> None:
        """在同一层合成变换，避免嵌套绘制使用同一个画布。

        Args:
            painter: Qt 提供的目标画笔。
        """
        if not painter.isActive():
            return
        offset = QPoint()
        mode = Qt.CoordinateSystem.LogicalCoordinates
        pixmap = self.sourcePixmap(mode, offset, self.PixmapPadMode.NoPad)
        if pixmap.isNull():
            return
        if self._source.cacheKey() != pixmap.cacheKey():
            self._source = pixmap
            self._downsampled = QPixmap()
            self._blurred = None
        size = pixmap.deviceIndependentSize()
        self._bounds = QRectF(offset.x(), offset.y(), size.width(), size.height())
        self.paint_frame(painter)

    def paint_frame(self, painter: QPainter) -> None:
        """绘制已栅格化的实时页面，供叠层采样复用。

        Args:
            painter: 用于合成已抓取页面的画笔。
        """
        if self._source.isNull():
            return
        scale, opacity, radius = self.appearance
        bounds = self._bounds
        mix = 0.0
        if radius > 0:
            # 在约四成分辨率上做模糊，高 DPI 页面也只计算同等大小的采样图。
            if self._downsampled.isNull():
                size = self._source.deviceIndependentSize().toSize() * 0.42
                self._downsampled = self._source.scaled(
                    size.expandedTo(QSize(1, 1)),
                    Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self._downsampled.setDevicePixelRatio(1.0)
            strength = radius * self._downsampled.width() / bounds.width()
            mix = min(1.0, strength / 1.5)
            blur_radius = max(1.5, strength)
            if self._blurred is None or self._blur_radius != blur_radius:
                self._blurred = gaussian_blur(self._downsampled, blur_radius)
                self._blur_radius = blur_radius
        painter.save()
        alpha = painter.opacity() * opacity
        if scale != 1:
            center = bounds.center()
            painter.translate(center)
            painter.scale(scale, scale)
            painter.translate(-center)
            if self._corner_radius:
                key = (bounds.x(), bounds.y(), bounds.width(), bounds.height(), self._corner_radius)
                if key != self._clip_key:
                    self._clip_key = key
                    self._clip_path = QPainterPath()
                    self._clip_path.addRoundedRect(bounds, self._corner_radius, self._corner_radius)
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setClipPath(self._clip_path, Qt.ClipOperation.IntersectClip)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if mix < 1:
            painter.setOpacity(alpha * (1 - mix) / (1 - alpha * mix))
            painter.drawPixmap(bounds.topLeft(), self._source)
        if mix > 0:
            painter.setOpacity(alpha * mix)
            painter.drawPixmap(bounds, self._blurred, QRectF(self._blurred.rect()))
        painter.restore()


class _PageHost(QWidget):
    """让 Carousel 的绘制效果和页面本身的图形效果独立。"""

    def __init__(self, viewport: QWidget) -> None:
        """建立一个透明的页面容器。

        Args:
            viewport: 容纳页面的轮播视口。
        """
        super().__init__(viewport)
        self.effect: _PageEffect | None = None

    def apply(self, appearance: _Appearance, corner_radius: float = 0) -> None:
        """仅在用到视觉效果时创建对应的 Qt 对象。

        Args:
            appearance: 页面的缩放比例、不透明度和模糊半径。
            corner_radius: 缩放时使用的页面圆角半径。
        """
        if self.effect is None and appearance != _CLEAR:
            self.effect = _PageEffect(self)
            self.setGraphicsEffect(self.effect)
        if self.effect is not None:
            self.effect.apply(appearance, corner_radius)
