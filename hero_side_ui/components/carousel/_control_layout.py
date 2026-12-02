"""定义轮播导航区域、互斥规则和最小视口尺寸。"""

from PySide6.QtCore import QPoint, QSize

_EDGE_INSET = 12
_BUTTON_SIDE = 34
_GAP = 4

_PLAYBACK_SLOT = (1, 0)
_INDICATOR_SLOT = (1, 2)
_ARROW_SLOTS = {
    "horizontal_top": ((0, 0), (2, 0)),
    "horizontal_center": ((0, 1), (2, 1)),
    "horizontal_bottom": ((0, 2), (2, 2)),
    "vertical_left": ((0, 0), (0, 2)),
    "vertical_center": ((1, 0), (1, 2)),
    "vertical_right": ((2, 0), (2, 2)),
}


def _validate_control_layout(
    position: str, *, horizontal: bool, arrows: bool, playback: bool, indicator: str
) -> None:
    """校验箭头位置以及启用的控件是否占用同一区域。

    Args:
        position: 箭头的排布名。
        horizontal: 轮播是否沿水平方向切页。
        arrows: 是否启用前后箭头。
        playback: 是否启用播放按钮。
        indicator: 指示器模式。

    Raises:
        ValueError: 排布名无效、方向不支持或启用的控件位置冲突。
    """
    if not isinstance(position, str) or position not in _ARROW_SLOTS:
        raise ValueError(f"无效的轮播箭头位置：{position!r}")
    if horizontal and position.startswith("vertical_"):
        raise ValueError("垂直排布的箭头只支持垂直轮播")
    if not arrows:
        return
    slots = _ARROW_SLOTS[position]
    if indicator != "none" and _INDICATOR_SLOT in slots:
        raise ValueError("垂直中箭头与底部指示器重叠，请先隐藏指示器")
    if playback and _PLAYBACK_SLOT in slots:
        raise ValueError("垂直中箭头与顶部播放按钮重叠，请先隐藏播放按钮")


def _slot_origin(slot: tuple[int, int], size: QSize, viewport: QSize) -> QPoint:
    """将一个区域转换为视口内的控件原点。

    Args:
        slot: 由列和行组成的区域坐标。
        size: 控件尺寸。
        viewport: 可视区域的尺寸。

    Returns:
        控件在视口内的左上角坐标。
    """
    column, row = slot
    x = viewport.width() - size.width()
    y = viewport.height() - size.height()
    return QPoint(
        (_EDGE_INSET, x // 2, x - _EDGE_INSET)[column], (_EDGE_INSET, y // 2, y - _EDGE_INSET)[row]
    )


def _minimum_control_size(slots: dict[tuple[int, int], QSize]) -> QSize:
    """给启用的控件留足横向间隔和三行之间的垂直空间。

    Args:
        slots: 各启用区域及其控件尺寸。

    Returns:
        能够容纳当前全部导航控件的最小视口尺寸。
    """
    width = 0
    heights = [0, 0, 0]
    for row in range(3):
        cells = {column: size for (column, y), size in slots.items() if y == row}
        if not cells:
            continue
        heights[row] = max(size.height() for size in cells.values())
        center = cells.get(1)
        sides = [size.width() for column, size in cells.items() if column != 1]
        if center is not None and sides:
            row_width = center.width() + 2 * (max(sides) + _EDGE_INSET + _GAP)
        elif center is not None:
            # 单独的指示器允许随窄视口收缩，播放按钮保持完整尺寸。
            row_width = min(_BUTTON_SIDE, center.width())
        else:
            row_width = sum(sides) + 2 * _EDGE_INSET + _GAP * (len(sides) - 1)
        width = max(width, row_width)

    top, middle, bottom = heights
    if middle and (top or bottom):
        height = middle + 2 * (max(top, bottom) + _GAP)
    else:
        height = top + middle + bottom + (_GAP if top and bottom else 0)
    return QSize(width, height + (2 * _EDGE_INSET if height else 0))
