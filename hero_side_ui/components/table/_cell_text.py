"""保留真实文字控件，并复用虚拟表格简单标题的排版。"""

from unicodedata import bidirectional

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QFontMetricsF, QPainter, QStaticText, QTransform

from ..text import Text

_ALIGNMENT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


class CellText(Text):
    """可见表格中的单行文本使用有界排版缓存。"""

    def _apply_color(self):
        """颜色更新时同步绘制用的已解析颜色。"""
        super()._apply_color()
        self._prepared_color = self.text_color

    def paintEvent(self, event):
        """在简单整数缩放路径复用文字排版，选区仍由标签绘制。

        Args:
            event: Qt 绘制事件。
        """
        cell = self.parentWidget()
        text = self.text()
        font = self.font()
        if text != getattr(self, "_simple_text", None):
            self._simple_text = text
            self._can_prepare_text = all(
                bidirectional(char) in ("L", "EN", "WS", "ON", "CS", "ES", "ET") for char in text
            ) and not any(char in text for char in "<>&\n\r\t")
        if (
            cell is None
            or not getattr(cell, "_cache_text", False)
            or self.hasSelectedText()
            or self.wordWrap()
            or self.margin()
            or self.indent() > 0
            or font.pixelSize() != 13
            or self.layoutDirection() == Qt.LayoutDirection.RightToLeft
            or not self._can_prepare_text
            or self.alignment() != _ALIGNMENT
        ):
            super().paintEvent(event)
            return
        painter = QPainter(self)
        transform = painter.deviceTransform()
        scale = transform.m11()
        if (
            scale not in (1.0, 2.0, 3.0)
            or transform.m22() != scale
            or transform.m12() != 0
            or transform.m21() != 0
            or not transform.isAffine()
            or not transform.dx().is_integer()
            or not transform.dy().is_integer()
        ):
            painter.end()
            super().paintEvent(event)
            return
        key = (text, font, scale)
        if key != getattr(self, "_prepared_key", None):
            self._prepared_key = key
            self._prepared_text = QStaticText(text)
            self._prepared_text.setTextFormat(Qt.TextFormat.PlainText)
            self._prepared_text.prepare(QTransform.fromScale(scale, scale), font)
            self._prepared_height = QFontMetricsF(font).height()
        rect = self.contentsRect()
        painter.setFont(font)
        painter.setPen(self._prepared_color)
        painter.drawStaticText(
            QPointF(rect.x(), rect.y() + (rect.height() - self._prepared_height) / 2),
            self._prepared_text,
        )
        painter.end()
