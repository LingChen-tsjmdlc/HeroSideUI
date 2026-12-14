"""单行输入框的浮动标签。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QLabel, QWidget

from ...core import FontProvider, make_text_qfont


class FloatingLabel(QLabel):
    """无需选区样式的浮动说明文字。"""

    def __init__(self, text: str, parent: QWidget) -> None:
        """创建不接收鼠标事件的标签。

        Args:
            text: 初始文字。
            parent: 输入框。
        """
        super().__init__(text, parent)
        self._size = 14
        self._weight = "normal"
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self._apply_font()
        FontProvider.instance().register(self)

    def set_size(self, size: int) -> None:
        """同步字号。

        Args:
            size: 当前动画位置对应的像素字号。
        """
        if self._size != size:
            self._size = size
            self._apply_font()

    def set_weight(self, weight: str) -> None:
        """同步字体粗细。

        Args:
            weight: 字重名。
        """
        if self._weight != weight:
            self._weight = weight
            self._apply_font()

    def set_color(self, color: QColor) -> None:
        """同步普通文字的颜色。

        Args:
            color: 当前动画位置对应的颜色。
        """
        palette = self.palette()
        if palette.color(QPalette.ColorRole.WindowText) != color:
            palette.setColor(QPalette.ColorRole.WindowText, color)
            self.setPalette(palette)

    def _apply_font(self) -> None:
        """按当前字号、字重和全局字体刷新。"""
        self.setFont(make_text_qfont(self._size, self._weight))
        self.adjustSize()
