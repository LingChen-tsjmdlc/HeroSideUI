"""颜色选择组件测试共用的宿主和输入操作。"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget

from hero_side_ui import Window


def _host(qtbot, *widgets: QWidget) -> Window:
    """显示一个有足够空间供弹层定位的宿主。"""
    host = Window(width=800, height=675)
    qtbot.addWidget(host)
    content = QWidget()
    layout = QVBoxLayout(content)
    for widget in widgets:
        layout.addWidget(widget, alignment=Qt.AlignmentFlag.AlignLeft)
    layout.addStretch()
    host.set_content(content)
    host.show()
    return host


def _edit(qtbot, field, text: str) -> None:
    """通过正常的回车路径提交文本。"""
    field.line_edit.setFocus()
    field.line_edit.setText(text)
    qtbot.keyClick(field.line_edit, Qt.Key.Key_Return)
