"""读取 Qt 文本选区与可见几何，保留原光标位置。"""

from PySide6.QtCore import QRect, QRectF
from PySide6.QtGui import Qt, QTextCursor, QTextDocument, QTextLayout, QTextOption
from PySide6.QtWidgets import QLabel, QLineEdit, QPlainTextEdit, QStyle, QTextEdit

EDITORS = (QTextEdit, QPlainTextEdit)
TEXT_SURFACES = (QLabel, QLineEdit, *EDITORS)


def selected_range(widget):
    """读取非空文本选区的 Qt 文档位置。

    Args:
        widget: 已支持的文本控件。

    Returns:
        起止位置，或在未选中文字时返回 None。
    """
    if isinstance(widget, EDITORS):
        cursor = widget.textCursor()
        return (cursor.selectionStart(), cursor.selectionEnd()) if cursor.hasSelection() else None
    if isinstance(widget, QLineEdit):
        if widget.echoMode() != QLineEdit.EchoMode.Normal or not widget.hasSelectedText():
            return None
        return widget.selectionStart(), widget.selectionEnd()
    if isinstance(widget, QLabel) and widget.hasSelectedText():
        start = widget.selectionStart()
        length = len(widget.selectedText().encode("utf-16-le", "surrogatepass")) // 2
        return start, start + length
    return None


def _cursor_x(line, position):
    """获取文字行内光标的横向坐标。

    Args:
        line: Qt 文字布局中的行。
        position: 行所在文本块内的位置。

    Returns:
        光标的横向坐标。
    """
    value = line.cursorToX(position)
    return value[0] if isinstance(value, tuple) else value


def _line_edit_rect(widget, start, end):
    """以当前光标为参照，计算单行选区的局部矩形。

    Args:
        widget: 显示选区的输入框。
        start: 选区起点。
        end: 选区终点。

    Returns:
        输入框内的局部矩形。
    """
    cursor = widget.cursorRect()
    layout = QTextLayout(widget.displayText(), widget.font())
    option = QTextOption()
    option.setTextDirection(widget.layoutDirection())
    layout.setTextOption(option)
    layout.beginLayout()
    line = layout.createLine()
    layout.endLayout()
    if not line.isValid():
        return QRect()
    origin = cursor.center().x() - _cursor_x(line, widget.cursorPosition())
    left, right = sorted((_cursor_x(line, start), _cursor_x(line, end)))
    return QRectF(
        origin + left, cursor.y(), max(1.0, right - left), cursor.height()
    ).toAlignedRect()


def _label_rects(widget, start, end):
    """按标签的文字布局读取选区两个端点。

    Args:
        widget: 显示选区的标签。
        start: 选区起点。
        end: 选区终点。

    Returns:
        两个标签局部坐标下的光标矩形。
    """
    margin = widget.margin()
    area = QRectF(widget.contentsRect().adjusted(margin, margin, -margin, -margin))
    doc = QTextDocument()
    doc.setDocumentMargin(0)
    doc.setDefaultFont(widget.font())
    align = QStyle.visualAlignment(widget.layoutDirection(), widget.alignment())
    option = QTextOption(align & Qt.AlignmentFlag.AlignHorizontal_Mask)
    option.setTextDirection(widget.layoutDirection())
    option.setWrapMode(
        QTextOption.WrapMode.WordWrap if widget.wordWrap() else QTextOption.WrapMode.NoWrap
    )
    doc.setDefaultTextOption(option)
    value, fmt = widget.text(), widget.textFormat()
    if fmt == Qt.TextFormat.RichText or (
        fmt == Qt.TextFormat.AutoText and Qt.mightBeRichText(value)
    ):
        doc.setHtml(value)
    else:
        doc.setPlainText(value)
    doc.setTextWidth(max(1, area.width()))
    unused = max(0.0, area.height() - doc.size().height())
    y = area.y()
    if align & Qt.AlignmentFlag.AlignVCenter:
        y += unused / 2
    elif align & Qt.AlignmentFlag.AlignBottom:
        y += unused
    rects = []
    for position in (start, end):
        position = min(position, doc.characterCount() - 1)
        block = doc.findBlock(position)
        relative = position - block.position()
        layout = block.layout()
        line = layout.lineForTextPosition(relative)
        if not line.isValid():
            return QRect(), QRect()
        rects.append(
            QRectF(
                area.x() + layout.position().x() + _cursor_x(line, relative),
                y + layout.position().y() + line.y(),
                1,
                line.height(),
            ).toAlignedRect()
        )
    return tuple(rects)


def selection_rect(widget, bounds):
    """计算当前选区在控件可见范围内的全局锚矩形。

    Args:
        widget: 显示选区的文本控件。
        bounds: 选区起止位置。

    Returns:
        可见选区的全局矩形，选区不在视口时返回空矩形。
    """
    start, end = bounds
    origin = widget
    if isinstance(widget, QLineEdit):
        rect = _line_edit_rect(widget, start, end)
    else:
        if isinstance(widget, EDITORS):
            origin = widget.viewport()
            cursor = QTextCursor(widget.document())
            cursor.setPosition(start)
            first = widget.cursorRect(cursor)
            cursor.setPosition(end)
            last = widget.cursorRect(cursor)
        else:
            first, last = _label_rects(widget, start, end)
        rect = first.united(last)
        if first.isValid() and last.isValid() and first.top() != last.top():
            rect.setLeft(origin.contentsRect().left())
            rect.setRight(origin.contentsRect().right())
    rect = rect.intersected(origin.contentsRect())
    return QRect(origin.mapToGlobal(rect.topLeft()), rect.size()) if rect.isValid() else QRect()
