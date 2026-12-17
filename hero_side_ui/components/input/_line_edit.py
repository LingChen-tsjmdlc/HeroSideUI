"""_LineEdit：palette.Base 透明的 QLineEdit，防 Fusion 画白底。"""

from unicodedata import bidirectional

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QPalette, QStaticText
from PySide6.QtWidgets import (
    QApplication,
    QLineEdit,
    QStyle,
    QStyleOptionFrame,
    QStylePainter,
    QWidget,
)

from ...core import ContextMenuProvider
from ...core.scroll_style import _without_scrollbar_stylesheet
from ...core.style_apply import apply_palette

_TRANSPARENT_STYLE = "QLineEdit { background: transparent; border: none; padding: 0; }"
_NATIVE_STYLES = {"QFusionStyle", "QWindowsStyle", "QWindowsVistaStyle", "QWindows11Style"}
_LEFT_CENTER = (
    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignAbsolute
)
# 从右到左的字符、嵌入控制和制表符会改变单行的视觉顺序，交给 Qt 样式绘制。
_REORDERING_BIDI = frozenset({"R", "AL", "AN", "LRE", "RLE", "LRO", "RLO", "PDF", "S"})


# ============================================================
# 内部控件：无边框/无焦点框的 QLineEdit
# ============================================================
class _LineEdit(QLineEdit):
    """无边框透明背景的 QLineEdit，融入 InputWrapper 底色。

    Note:
        背景完全由 wrapper paintEvent 负责；每次 setPalette 须保持
        Base=transparent。
    """

    def __init__(self, parent: QWidget | None = None):
        """创建无边框透明背景的输入框。

        Args:
            parent: Qt 父对象。

        Note:
            关掉 frame 与 Mac 焦点框，并把 palette.Base 设为全透明，
            防止 Fusion 画白底盖住 wrapper 的自绘背景。
        """
        super().__init__(parent)
        ContextMenuProvider.register(self)
        self._elided_key = None
        self._elided_option = None
        self.setFrame(False)
        self.setAttribute(Qt.WidgetAttribute.WA_MacShowFocusRect, False)
        # 某些原生 QStyle 忽略透明的 palette.Base，必须明确禁用编辑区底色。
        self.setStyleSheet(_TRANSPARENT_STYLE)

    def changeEvent(self, event) -> None:
        """在原生样式、字形或调色板变化后清除缓存。

        Args:
            event: Qt 状态变更事件。
        """
        self._elided_key = None
        super().changeEvent(event)

    def _set_field_palette(
        self, text: QColor, placeholder: QColor, highlight: QColor, highlighted_text: QColor
    ) -> None:
        """应用文字和选区颜色，保持编辑区背景透明。

        Args:
            text: 正文颜色。
            placeholder: 占位文案颜色。
            highlight: 选区背景色。
            highlighted_text: 选区文字色。
        """
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Base, Qt.GlobalColor.transparent)
        palette.setColor(QPalette.ColorRole.Text, text)
        palette.setColor(QPalette.ColorRole.PlaceholderText, placeholder)
        palette.setColor(QPalette.ColorRole.Highlight, highlight)
        palette.setColor(QPalette.ColorRole.HighlightedText, highlighted_text)
        apply_palette(self, palette)

    def _paint_elided_text(self) -> None:
        """绘制只读选择字段的单行文案，保留底层完整值。"""
        text = self.displayText()
        margins = self.textMargins()
        alignment = self.alignment()
        key = (
            text,
            self.size(),
            margins,
            alignment,
            self.hasFocus(),
            self.underMouse(),
            self.devicePixelRatioF(),
        )
        if key != self._elided_key:
            option = QStyleOptionFrame()
            self.initStyleOption(option)
            rect = self.style().subElementRect(QStyle.SubElement.SE_LineEditContents, option, self)
            rect = rect.marginsRemoved(margins).adjusted(2, 0, -2, 0)
            display = self.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, rect.width())
            alignment = QStyle.visualAlignment(self.layoutDirection(), alignment)
            self._elided_key = key
            prepared = self._prepare_elided_text(rect, display, alignment)
            self._elided_option = (
                option,
                rect,
                alignment.value | Qt.TextFlag.TextSingleLine.value,
                display,
                prepared,
            )

        option, rect, flags, display, prepared = self._elided_option
        painter = QStylePainter(self)
        if prepared is None or not painter.deviceTransform().isTranslating():
            painter.drawPrimitive(QStyle.PrimitiveElement.PE_PanelLineEdit, option)
            painter.drawItemText(
                rect,
                flags,
                option.palette,
                self.isEnabled(),
                display,
                QPalette.ColorRole.Text,
            )
            return
        # 缓存路径上只有透明的边框样式，面板本身没有可见内容。
        origin, static_text = prepared
        painter.setClipRect(rect, Qt.ClipOperation.IntersectClip)
        painter.setPen(option.palette.color(QPalette.ColorRole.Text))
        painter.drawStaticText(origin, static_text)

    def _prepare_elided_text(self, rect, display, alignment):
        """准备适合静态绘制的省略文案。

        Args:
            rect: 文字可用区域。
            display: 省略后实际显示的文字。
            alignment: 编辑区的文字对齐方式。

        Returns:
            绘制原点和静态文本，需由 Qt 样式绘制时返回 None。
        """
        app = QApplication.instance()
        if (
            not self.isEnabled()
            or self.layoutDirection() != Qt.LayoutDirection.LeftToRight
            or alignment != _LEFT_CENTER
            or not display
            or any(bidirectional(char) in _REORDERING_BIDI for char in display)
            or _without_scrollbar_stylesheet(app.styleSheet()).strip()
        ):
            return None
        widget = self
        while widget is not None:
            if widget.styleSheet() != (_TRANSPARENT_STYLE if widget is self else ""):
                return None
            widget = widget.parentWidget()
        app_style = app.style()
        # 应用样式表把原生样式包在 QStyleSheetStyle 中，原样式由 Qt 持有。
        if app_style.metaObject().className() not in _NATIVE_STYLES | {"QStyleSheetStyle"}:
            return None
        font = self.font()
        static_text = QStaticText(display)
        static_text.setTextFormat(Qt.TextFormat.PlainText)
        static_text.prepare(font=font)
        height = QFontMetricsF(font).height()
        origin = QPointF(rect.x(), rect.y() + (rect.height() - height) / 2)
        return origin, static_text
