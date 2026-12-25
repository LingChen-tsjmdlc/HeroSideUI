"""DOTS 图标：默认省略号，hover/focus 切双 chevron 暗示跳转。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QWidget

from ...utils.icon_utils import _SvgIconLabel


class _DotsIcon(_SvgIconLabel):
    """悬停时在省略号与双箭头间切换。"""

    def __init__(self, *, is_before: bool, size: int = 16, parent: QWidget | None = None):
        super().__init__(parent)
        self._is_before = bool(is_before)
        self._icon_size = int(size)
        self._color: QColor | None = None
        self._hover = False
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._refresh()

    def set_icon_color(self, color: QColor):
        """主题/状态变化时刷新图标色。"""
        self._color = color
        self._refresh()

    def set_icon_size(self, size: int):
        self._icon_size = int(size)
        self.setFixedSize(self._icon_size, self._icon_size)
        self._refresh()

    def set_hover(self, hover: bool):
        """父 item 的 hover 状态由父显式驱动。"""
        h = bool(hover)
        if h == self._hover:
            return
        self._hover = h
        self._refresh()

    def _refresh(self):
        if self._hover:
            name = (
                "heroicons--chevron-double-left-solid"
                if self._is_before
                else "heroicons--chevron-double-right"
            )
        else:
            name = "heroicons--ellipsis-horizontal"
        self._set_svg(name, self._icon_size, self._color)
        self.setFixedSize(self._icon_size, self._icon_size)


__all__ = ["_DotsIcon"]
