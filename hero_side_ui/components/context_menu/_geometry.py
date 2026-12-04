"""计算根菜单和子菜单在可用区域内的位置。"""

from PySide6.QtCore import QPoint, QRect, QSize

from ..._shared.overlays.bounds import overflow


def clamp(rect: QRect, area: QRect) -> QRect:
    """将菜单主体矩形限制在可用区域内。

    Args:
        rect: 待限制的全局矩形。
        area: 本次会话的可用区域。

    Returns:
        调整位置和尺寸后的全局矩形。
    """
    width, height = min(rect.width(), area.width()), min(rect.height(), area.height())
    x = max(area.left(), min(rect.x(), area.right() - width + 1))
    y = max(area.top(), min(rect.y(), area.bottom() - height + 1))
    return QRect(x, y, max(1, width), max(1, height))


def root_rect(pos: QPoint, size: QSize, area: QRect) -> QRect:
    """按右下、左下、右上、左上选择根菜单位置。

    Args:
        pos: 弹出点的全局坐标。
        size: 菜单主体尺寸。
        area: 本次会话的可用区域。

    Returns:
        可用区域内越界量最小的菜单矩形。
    """
    w, h = size.width(), size.height()
    candidates = [QRect(pos.x() - dx, pos.y() - dy, w, h) for dy in (0, h) for dx in (0, w)]
    chosen = min(candidates, key=lambda rect: overflow(rect, area))
    return clamp(chosen, area)


def anchored_rect(anchor: QRect, size: QSize, area: QRect, side: str, *, centered=False, gap=0):
    """将菜单放在矩形上方或下方，优先避开锚矩形。

    Args:
        anchor: 全局选区或父菜单项矩形。
        size: 菜单主体尺寸。
        area: 可用区域。
        side: 首选方向，up 或 down。
        centered: 是否对齐锚矩形的水平中心。
        gap: 锚与菜单之间保留的像素。

    Returns:
        钳制后的主体矩形与实际展开方向。
    """
    width, height = size.width(), size.height()
    x = anchor.x() + (anchor.width() - width) // 2 if centered else anchor.x()
    # 水平避让与上下位置独立，避免靠右时误判本可容纳的方向。
    x = max(area.left(), min(x, area.right() - width + 1))
    above = QRect(x, anchor.top() - height - gap, width, height)
    below = QRect(x, anchor.bottom() + 1 + gap, width, height)
    candidates = [(above, "up"), (below, "down")]
    if side == "down":
        candidates.reverse()
    rect, actual = min(candidates, key=lambda pair: overflow(pair[0], area))
    return clamp(rect, area), actual


def child_rect(row: QRect, size: QSize, area: QRect, side: str) -> tuple[QRect, str]:
    """沿继承方向定位子菜单，并在越界时折返。

    Args:
        row: 父菜单项的全局可见矩形。
        size: 子菜单主体尺寸。
        area: 本次会话的可用区域。
        side: 继承的展开方向：left 或 right。

    Returns:
        子菜单全局矩形与实际展开方向。

    Note:
        两侧均放不下时选择越界较少的一侧，并限制到可用区域内。
    """

    def candidate(direction):
        """计算指定展开方向对应的候选矩形。"""
        x = row.right() + 1 if direction == "right" else row.left() - size.width()
        return QRect(QPoint(x, row.top()), size)

    rect = candidate(side)
    if overflow(rect, area):
        other = "left" if side == "right" else "right"
        opposite = candidate(other)
        if overflow(opposite, area) < overflow(rect, area):
            side, rect = other, opposite
    return clamp(rect, area), side
