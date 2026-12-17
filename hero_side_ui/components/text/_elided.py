"""用于菜单和列表的单行省略文本。"""

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPainter

from ...core.style_apply import apply_palette
from .text import Text


class _ElidedText(Text):
    """保留完整文案，并按可见宽度绘制省略文本。"""

    def _apply_color(self) -> None:
        """同步自绘使用的前景色。"""
        color = self._current_color()
        if getattr(self, "_paint_color", None) != color:
            self._paint_color = color
            palette = self.palette()
            palette.setColor(self.foregroundRole(), color)
            apply_palette(self, palette)
            self.update()

    def minimumSizeHint(self) -> QSize:
        """允许水平压缩且保留文字高度。

        Returns:
            宽度为零、高度与当前文字尺寸一致的最小尺寸。
        """
        return QSize(0, self.sizeHint().height())

    def changeEvent(self, event) -> None:
        """在字体、样式或方向改变时清除省略缓存。

        Args:
            event: Qt 状态变更事件。
        """
        self._elided_key = None
        super().changeEvent(event)

    def paintEvent(self, event) -> None:
        """按内容区域绘制单行文本。

        Args:
            event: Qt 绘制事件。
        """
        rect = self.contentsRect()
        text = self.text()
        key = (text, rect.width(), self.devicePixelRatioF())
        if key != getattr(self, "_elided_key", None):
            self._elided_key = key
            self._elided_text = self.fontMetrics().elidedText(
                text, Qt.TextElideMode.ElideRight, rect.width()
            )
        painter = QPainter(self)
        painter.setPen(self._paint_color)
        painter.drawText(rect, self.alignment(), self._elided_text)
