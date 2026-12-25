"""复用相同代码富文本的原生 QLabel 尺寸测量。"""

from collections import OrderedDict

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QApplication
from shiboken6 import getCppPointer

from ..text import Text

_HINTS: OrderedDict[tuple, QSize] = OrderedDict()
_MAX_HINTS = 16


class CodeLabel(Text):
    """保留 Qt 富文本绘制和选区，共享固定排版的尺寸结果。"""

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
