"""复用相同代码富文本的原生 QLabel 尺寸测量。"""

from collections import OrderedDict

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QApplication
from shiboken6 import getCppPointer

from ...core.scroll_style import _without_scrollbar_stylesheet
from ..text import Text

_HINTS: OrderedDict[tuple, QSize] = OrderedDict()
_MAX_HINTS = 16
_PAINTS: OrderedDict[tuple, QPixmap] = OrderedDict()


class CodeLabel(Text):
    """保留 Qt 富文本绘制和选区，共享固定排版的尺寸结果。"""

    def paintEvent(self, event):
        """在代码区固定底色上复用原生富文本与选区绘制。

        Args:
            event: Qt 绘制事件。
        """
        if (
            getattr(self, "_capturing", False)
            or not hasattr(self, "_code_background")
            or self.frameShape() != self.Shape.NoFrame
            or self.width() * self.height() > 1048576
        ):
            super().paintEvent(event)
            return
        if not getattr(self, "_painted", False):
            self._painted = True
            super().paintEvent(event)
            return
        with QPainter(self) as painter:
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
                or self.width() * self.height() * scale**2 > 4194304
            ):
                painter.end()
                super().paintEvent(event)
                return
            ancestor_styles = []
            ancestor = self
            while ancestor is not None:
                if ancestor.testAttribute(Qt.WidgetAttribute.WA_SetStyle) or any(
                    not bytes(name).startswith((b"_q_", b"_PySide"))
                    for name in ancestor.dynamicPropertyNames()
                ):
                    painter.end()
                    super().paintEvent(event)
                    return
                ancestor_styles.append(ancestor.styleSheet())
                ancestor = ancestor.parentWidget()
            margins = self.contentsMargins()
            key = (
                self.width(),
                self.height(),
                scale,
                self.font().key(),
                self.palette().cacheKey(),
                self.styleSheet(),
                self.logicalDpiX(),
                self.logicalDpiY(),
                self.text(),
                self.selectedText(),
                self.selectionStart(),
                self.hasFocus(),
                self.isEnabled(),
                self.textInteractionFlags(),
                getCppPointer(self.style())[0],
                self.layoutDirection(),
                self.frameShape(),
                self.frameShadow(),
                self.lineWidth(),
                self.midLineWidth(),
                self._code_background.rgba(),
                self.textFormat(),
                self.wordWrap(),
                (margins.left(), margins.top(), margins.right(), margins.bottom()),
                self.alignment(),
                self.margin(),
                self.indent(),
                tuple(ancestor_styles),
                _without_scrollbar_stylesheet(QApplication.instance().styleSheet()),
            )
            pixmap = _PAINTS.get(key)
            if pixmap is None:
                pixmap = QPixmap(round(self.width() * scale), round(self.height() * scale))
                pixmap.setDevicePixelRatio(scale)
                pixmap.fill(self._code_background)
                self._capturing = True
                try:
                    with QPainter(pixmap) as cached:
                        self.render(cached, QPoint(), renderFlags=self.RenderFlag.DrawChildren)
                finally:
                    self._capturing = False
                _PAINTS[key] = pixmap
                if len(_PAINTS) > 3:
                    _PAINTS.popitem(last=False)
            _PAINTS.move_to_end(key)
            painter.setClipRect(self.contentsRect())
            painter.drawPixmap(0, 0, pixmap)

    def sizeHint(self) -> QSize:
        """根据源码、字体和设备度量复用原生尺寸结果。

        Returns:
            QLabel 首次测量得到的独立尺寸副本。
        """
        if self.wordWrap() or len(self.text()) > 131072:
            return super().sizeHint()
        margins = self.contentsMargins()
        ancestor_styles = []
        ancestor = self
        while ancestor is not None:
            if ancestor.testAttribute(Qt.WidgetAttribute.WA_SetStyle):
                return super().sizeHint()
            ancestor_styles.append(
                (
                    ancestor.styleSheet(),
                    ancestor.objectName(),
                    ancestor.metaObject().className(),
                )
            )
            if any(
                not bytes(name).startswith((b"_q_", b"_PySide"))
                for name in ancestor.dynamicPropertyNames()
            ):
                return super().sizeHint()
            ancestor = ancestor.parentWidget()
        style = self.style()
        app = QApplication.instance()
        native_style = (
            app.style() if style.metaObject().className() == "QStyleSheetStyle" else style
        )
        key = (
            self.text(),
            self.font().key(),
            self.logicalDpiX(),
            self.logicalDpiY(),
            self.devicePixelRatioF(),
            self.margin(),
            self.indent(),
            self.alignment(),
            margins.left(),
            margins.top(),
            margins.right(),
            margins.bottom(),
            self.frameShape(),
            self.frameShadow(),
            self.lineWidth(),
            self.midLineWidth(),
            self.textFormat(),
            self.minimumWidth(),
            self.maximumWidth(),
            self.styleSheet(),
            style.metaObject().className(),
            getCppPointer(native_style)[0],
            app.styleSheet(),
            tuple(ancestor_styles),
        )
        hint = _HINTS.get(key)
        if hint is None:
            hint = super().sizeHint()
            _HINTS[key] = QSize(hint)
            if len(_HINTS) > _MAX_HINTS:
                _HINTS.popitem(last=False)
        _HINTS.move_to_end(key)
        return QSize(hint)
