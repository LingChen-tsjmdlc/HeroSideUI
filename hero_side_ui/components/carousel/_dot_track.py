"""计算普通指示带和滚轮的圆点位置。"""

from dataclasses import dataclass
from math import asin, atan2, ceil, cos, degrees, floor, sin

_FULL_TRACK_COUNT = 12
_FLAT_TRACK_COUNT = 4
_WHEEL_RANGE = 6.5
_WHEEL_ANGLE = 1.27
_WHEEL_HALF_WIDTH = 128
_ARC_RISE = 7
_ROW_PITCH = 25
_DOT_RADIUS = 4.0
_TRACK_HEIGHT = 24
_HIT_HALF_WIDTH = 12


@dataclass(frozen=True, slots=True)
class _Mark:
    """一个页面在当前指示带上的投影。"""

    slot: int
    index: int
    x: float
    y: float
    radius: float
    opacity: float


@dataclass(frozen=True, slots=True)
class _TrackPose:
    """胶囊在指示带上的连续外观。"""

    y: float
    angle: float
    scale: float
    opacity: float


def _track_width(count: int) -> int:
    """返回给完整指示带预留的宽度。

    Args:
        count: 指示带包含的页数。

    Returns:
        完整指示带的逻辑像素宽度。
    """
    return min(_FULL_TRACK_COUNT, count) * _ROW_PITCH + 20


def _row_center(index: int, count: int, width: int, *, mirrored: bool) -> float:
    """按弧度压缩两侧的间距，同时保留完整可见的序列。

    Args:
        index: 待投影的页索引。
        count: 指示带包含的页数。
        width: 可用逻辑像素宽度。
        mirrored: 是否按从右到左的方向镜像。

    Returns:
        该页圆点的横向中心。
    """
    ratio = _row_ratio(index, count)
    offset = _row_projection(ratio, _row_curvature(count)) * _row_half_width(count, width)
    return width / 2 + (-offset if mirrored else offset)


def _row_half_width(count: int, width: int) -> float:
    """返回完整指示带可见端点之间的一半宽度。

    Args:
        count: 指示带包含的页数。
        width: 可用逻辑像素宽度。

    Returns:
        指示带中心到端点的水平距离。
    """
    return (count - 1) / 2 * _ROW_PITCH * min(1.0, width / _track_width(count))


def _row_projection(ratio: float, curvature: float) -> float:
    """在等间距投影和完整滚轮投影之间按弧度插值。

    Args:
        ratio: 从左端 −1 到右端 1 的位置比例。
        curvature: 用于插值的弧度权重。

    Returns:
        透视压缩后的横向位置比例。
    """
    circular = sin(_WHEEL_ANGLE * ratio) / sin(_WHEEL_ANGLE)
    return ratio + (circular - ratio) * curvature


def _row_curvature(count: int) -> float:
    """从第五页开始逐档增加弧度，十二页时达到完整弧度。

    Args:
        count: 指示带包含的页数。

    Returns:
        从平直到完整滚轮使用的弧度权重。
    """
    return max(0.0, (count - _FLAT_TRACK_COUNT) / (_FULL_TRACK_COUNT - _FLAT_TRACK_COUNT))


def _row_ratio(index: int, count: int) -> float:
    """返回圆点相对指示带中心的标准化位置。

    Args:
        index: 待计算的页索引。
        count: 指示带包含的页数。

    Returns:
        以中点为 0、两端为 −1 和 1 的位置比例。
    """
    half = (count - 1) / 2
    return (index - half) / half if half > 0 else 0.0


def _row_marks(count: int, width: int, scale: float, *, mirrored: bool) -> list[_Mark]:
    """将平直指示带逐档过渡到完整弧线，每个页面保持清晰可点击。

    Args:
        count: 指示带包含的页数。
        width: 可用逻辑像素宽度。
        scale: 宽度不足时使用的显示比例。
        mirrored: 是否按从右到左的方向镜像。

    Returns:
        普通指示带中所有页的圆点投影。
    """
    curvature = _row_curvature(count)
    marks = []
    for index in range(count):
        depth = cos(_row_ratio(index, count) * _WHEEL_ANGLE)
        size, opacity = _row_appearance(depth, curvature)
        marks.append(
            _Mark(
                index,
                index,
                _row_center(index, count, width, mirrored=mirrored),
                _arc_y(depth, curvature),
                _DOT_RADIUS * scale * size,
                opacity,
            )
        )
    return marks


def _edge_depth(depth: float) -> float:
    """将圆弧的深度换算到中心为零、边缘为一的范围。

    Args:
        depth: 当前点沿滚轮的深度。

    Returns:
        从中心到边缘归一化后的比例。
    """
    return (1 - depth) / (1 - cos(_WHEEL_ANGLE))


def _arc_y(depth: float, curvature: float) -> float:
    """返回圆点和胶囊共用的曲线高度。

    Args:
        depth: 当前点沿滚轮的深度。
        curvature: 弧度权重。

    Returns:
        圆点中心的纵坐标。
    """
    return 12 + curvature * (_ARC_RISE * _edge_depth(depth) - 3)


def _row_appearance(depth: float, curvature: float) -> tuple[float, float]:
    """给完整显示的标记保留最小尺寸和透明度。

    Args:
        depth: 当前点沿滚轮的深度。
        curvature: 弧度权重。

    Returns:
        圆点的尺寸比例与不透明度。
    """
    return 1 - 0.60 * curvature * (1 - depth), 1 - 0.44 * curvature * _edge_depth(depth)


def _wheel_opacity(offset: float) -> float:
    """让滚入和滚出中央区域的标记平滑淡化。

    Args:
        offset: 当前点相对滚轮中心的页数偏移。

    Returns:
        圆点的不透明度。
    """
    edge = min(1.0, max(0.0, (abs(offset) - 2.5) / (_WHEEL_RANGE - 2.5)))
    return (1 - edge) ** 2 * (1 + 2 * edge)


def _track_pose(center: float, count: int, width: int) -> _TrackPose:
    """按屏幕横坐标计算胶囊的高度、切线角、尺寸和透明度。

    Args:
        center: 胶囊中心的横坐标，单位为逻辑像素。
        count: 指示带的总页数。
        width: 当前实际指示带宽度。

    Returns:
        连续的胶囊外观。弹性过冲时沿用端点的外观。
    """
    if count <= _FLAT_TRACK_COUNT or width <= 0:
        return _TrackPose(12.0, 0.0, 1.0, 1.0)

    if count > _FULL_TRACK_COUNT:
        curvature = 1.0
        half_width = _WHEEL_HALF_WIDTH * min(1.0, width / _track_width(count))
        projected = max(-1.0, min(1.0, (center - width / 2) / half_width))
        angle = asin(projected * sin(_WHEEL_ANGLE))
    else:
        curvature = _row_curvature(count)
        half_width = _row_half_width(count, width)
        projected = max(-1.0, min(1.0, (center - width / 2) / half_width))
        ratio = projected
        if projected not in (-1.0, 0.0, 1.0):
            # 圆点横坐标经过透视压缩，从实际位置反求曲线参数。
            low, high = -1.0, 1.0
            for _ in range(18):
                ratio = (low + high) / 2
                if _row_projection(ratio, curvature) < projected:
                    low = ratio
                else:
                    high = ratio
            ratio = (low + high) / 2
        angle = _WHEEL_ANGLE * ratio

    depth = cos(angle)
    dx = half_width * (1 - curvature + curvature * _WHEEL_ANGLE * depth / sin(_WHEEL_ANGLE))
    dy = curvature * _ARC_RISE * _WHEEL_ANGLE * sin(angle) / (1 - cos(_WHEEL_ANGLE))
    if count > _FULL_TRACK_COUNT:
        size = 0.25 + 0.75 * depth
        opacity = _wheel_opacity(angle / _WHEEL_ANGLE * _WHEEL_RANGE)
    else:
        size, opacity = _row_appearance(depth, curvature)
    return _TrackPose(_arc_y(depth, curvature), degrees(atan2(dy, dx)), size, opacity)


def _project_marks(
    count: int, width: int, phase: float, *, loop: bool, mirrored: bool
) -> list[_Mark]:
    """按滚轮角度计算圆点的横向压缩、弧度和边缘渐隐。

    Args:
        count: 总页数。
        width: 实际可用的指示带宽度。
        phase: 滚轮中心对应的连续页索引。
        loop: 是否允许在首尾处显示环绕的页。
        mirrored: 是否镜像横向坐标。

    Returns:
        由左至右的圆点，包含两端即将淡出的圆点。
    """
    scale = min(1.0, width / _track_width(count))
    if count <= _FULL_TRACK_COUNT:
        marks = _row_marks(count, width, scale, mirrored=mirrored)
    else:
        first, last = ceil(phase - _WHEEL_RANGE), floor(phase + _WHEEL_RANGE)
        if not loop:
            first, last = max(0, first), min(count - 1, last)
        marks = []
        for slot in range(first, last + 1):
            offset = slot - phase
            opacity = _wheel_opacity(offset)
            if opacity <= 0:
                continue
            angle = _WHEEL_ANGLE * offset / _WHEEL_RANGE
            depth = cos(angle)
            x = _WHEEL_HALF_WIDTH * scale * sin(angle) / sin(_WHEEL_ANGLE)
            y = _arc_y(depth, 1.0)
            radius = _DOT_RADIUS * scale * (0.25 + 0.75 * depth)
            marks.append(
                _Mark(slot, slot % count, width / 2 + (-x if mirrored else x), y, radius, opacity)
            )
    return marks[::-1] if mirrored else marks
