"""在视频的当前时间读数位置输入跳转时间。"""

from PySide6.QtCore import QEvent, QRegularExpression, QSize, Qt, Signal
from PySide6.QtGui import QAction, QKeySequence, QRegularExpressionValidator, QValidator
from PySide6.QtWidgets import QApplication, QLineEdit, QMenu, QSizePolicy, QStackedWidget

from ..._shared.media import MediaController
from ...core import ContextMenuProvider, ThemeProvider
from ...themes import HEROUI_COLORS
from ...themes.theme_values import get_foreground
from ..button import Button
from ..tooltip import Tooltip
from ._rolling_time import RollingTimeLabel, format_time


def _parse_position(text: str) -> int | None:
    """解析播放位置的秒数、分秒或时分秒输入。

    Args:
        text: 用户输入的时间字符串。

    Returns:
        毫秒数，格式无效时为 None。
    """
    parts = text.strip().split(":")
    if len(parts) > 3 or not all(part.isascii() and part.isdecimal() for part in parts):
        return None
    seconds, *rest = map(int, parts)
    for part in rest:
        if part >= 60:
            return None
        seconds = seconds * 60 + part
    return seconds * 1000


class _VideoTimeEdit(QLineEdit):
    """固定时间数位，并在输入时校验秒数与分钟数。"""

    def __init__(self):
        """建立不带边框的掩码输入框。"""
        super().__init__()
        self.setAccessibleName("目标播放时间")
        self.setFrame(False)
        self.setAcceptDrops(False)
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.setInputMethodHints(Qt.InputMethodHint.ImhDigitsOnly)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self._mask_validator = QRegularExpressionValidator(self)
        self.setValidator(self._mask_validator)
        self.set_hours_width(0)
        ContextMenuProvider.register(self)

    def set_hours_width(self, width: int):
        """为当前媒体固定可编辑的小时、分钟和秒数位。

        Args:
            width: 小时段位数，0 表示只显示分秒。
        """
        hours_mask = "0" * width + ":" if width else ""
        hours_pattern = rf"[0-9_]{{{width}}}:" if width else ""
        self.setInputMask(f"{hours_mask}00:00;_")
        self._mask_validator.setRegularExpression(
            QRegularExpression(hours_pattern + r"[0-5_][0-9_]:[0-5_][0-9_]")
        )

    def is_complete(self, text: str) -> bool:
        """检查字符串是否填满所有数字位且分秒均在范围内。

        Args:
            text: 当前输入或准备粘贴的完整时间。

        Returns:
            格式和数位取值均有效时为 True。
        """
        state, _, _ = self._mask_validator.validate(text, len(text))
        return state == QValidator.State.Acceptable and "_" not in text

    def paste(self):
        """粘贴完整时间，整段不合法时保留原值和选区。"""
        text = QApplication.clipboard().text().strip()
        if self.is_complete(text):
            self.selectAll()
            self.insert(text)

    def createStandardContextMenu(self) -> QMenu:
        """沿用文本菜单，把粘贴动作交给完整格式校验。

        Returns:
            包含受约束粘贴动作的 Qt 文本菜单。
        """
        menu = super().createStandardContextMenu()
        for action in menu.actions():
            if action.objectName() == "edit-paste":
                replacement = QAction(action.text(), menu)
                replacement.setObjectName(action.objectName())
                replacement.setEnabled(action.isEnabled())
                replacement.triggered.connect(self.paste)
                menu.insertAction(action, replacement)
                menu.removeAction(action)
                break
        return menu

    def contextMenuEvent(self, event):
        """在使用 Qt 原生文本菜单时也执行同一粘贴约束。

        Args:
            event: Qt 右键菜单事件。
        """
        menu = self.createStandardContextMenu()
        menu.exec(event.globalPos())
        menu.deleteLater()

    def keyPressEvent(self, event):
        """拦截粘贴和不属于时间格式的字符，避免误清选区。

        Args:
            event: Qt 键盘事件。
        """
        if event.matches(QKeySequence.StandardKey.Paste):
            self.paste()
            event.accept()
            return
        text = event.text()
        shortcut = event.modifiers() & (
            Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier
        )
        if not shortcut and text.isprintable() and any(c not in "0123456789:" for c in text):
            event.accept()
            return
        super().keyPressEvent(event)


class VideoTimeButton(Button):
    """在固定宽度内切换当前读数与行内输入。"""

    editing_changed = Signal(bool)

    def __init__(
        self,
        controller: MediaController,
        position_label: RollingTimeLabel,
        *,
        theme: str,
        disable_animation: bool,
    ):
        """建立读数按钮，让编辑框和当前读数共用一处布局。

        Args:
            controller: 提供当前播放位置和跳转功能的媒体控制器。
            position_label: 显示当前时间的滚动标签。
            theme: 按钮和输入框的配色模式。
            disable_animation: 是否关闭显隐动画。
        """
        super().__init__(
            size="sm",
            color="default",
            variant="flat",
            theme=theme,
            disable_animation=disable_animation,
        )
        self._controller = controller
        self._editing = False
        self._hours_width = 0
        self._label = position_label
        self._position = QStackedWidget(self)
        self._position.addWidget(position_label)
        self._field = _VideoTimeEdit()
        self._position.addWidget(self._field)
        self._field.installEventFilter(self)
        self._field.textEdited.connect(self._clear_error)
        self._error_tip = Tooltip(
            size="sm",
            color="danger",
            placement="top-start",
            is_disabled=True,
            trigger_scale_on_open=False,
            theme=theme,
            disable_animation=disable_animation,
            parent=self._field,
        )
        self._error_tip.attach(self._field)
        self.setAccessibleName("跳转到时间")
        self.setToolTip("跳转到时间")
        self.clicked.connect(self._begin)
        if theme == "auto":
            ThemeProvider.instance().theme_changed.connect(self._apply_editor_theme)
        self._editor_theme = theme
        self._apply_editor_theme()

    def position_widget(self) -> QStackedWidget:
        """暴露时间按钮内的当前位置区域。

        Returns:
            同时承载读数和编辑框的堆栈控件。
        """
        return self._position

    def set_position_format(self, width: int, hours_width: int):
        """让输入和读数共用同一个预留宽度和时间格式。

        Args:
            width: 当前时间段的逻辑像素宽度。
            hours_width: 小时段位数，0 表示分秒格式。
        """
        self._position.setFixedWidth(width)
        if self._hours_width != hours_width:
            self.cancel_edit()
            self._hours_width = hours_width
            self._field.set_hours_width(hours_width)

    def sizeHint(self) -> QSize:
        """为当前时间与总时长预留空间。

        Returns:
            按钮和内部时间布局共同决定的建议尺寸。
        """
        size = super().sizeHint()
        layout = self.layout()
        return size if layout is None else size.expandedTo(layout.sizeHint())

    def is_editing(self) -> bool:
        """检查当前时间数字的状态。

        Returns:
            处于行内编辑时为 True。
        """
        return self._editing

    def cancel_edit(self, *, restore_focus: bool = False):
        """清除输入并重新显示当前播放读数。

        Args:
            restore_focus: 是否把键盘焦点还给时间按钮。
        """
        if not self._editing:
            return
        self._editing = False
        self._clear_error()
        self._position.setCurrentWidget(self._label)
        if restore_focus:
            self.setFocus(Qt.FocusReason.OtherFocusReason)
        self.editing_changed.emit(False)

    def _apply_editor_theme(self):
        """让行内文字和选区跟随播放器主题。"""
        theme = self._editor_theme
        if theme == "auto":
            theme = ThemeProvider.instance().current_theme
        dark = theme == "dark"
        neutral = HEROUI_COLORS["default"]
        self._field.setStyleSheet(
            "QLineEdit { background: transparent; border: none; padding: 0; "
            f"color: {get_foreground(theme)}; "
            f"selection-background-color: {neutral[300 if dark else 600]}; "
            f"selection-color: {neutral[900 if dark else 50]}; }}"
        )

    def _begin(self):
        """将原时间数字切换为输入框并选中当前播放位置。"""
        if self._editing:
            return
        self._editing = True
        self._field.setFont(self._label.font())
        self._field.setText(
            format_time(
                self._controller.position(), pad_minutes=True, hours_width=self._hours_width
            )
        )
        self._position.setCurrentWidget(self._field)
        self._field.setFocus(Qt.FocusReason.OtherFocusReason)
        self._field.selectAll()
        self.editing_changed.emit(True)

    def _clear_error(self):
        """清理上一条格式或范围提示。"""
        self._error_tip.set_is_disabled(True)
        self._field.setAccessibleDescription("")

    def _submit(self):
        """只有输入格式正确且在媒体时长范围内时才跳转。"""
        if not self._editing:
            return
        text = self._field.displayText()
        position = _parse_position(text) if self._field.is_complete(text) else None
        duration = self._controller.duration()
        if position is None:
            error = "请填完整时间，分和秒须在 00 到 59 之间"
        elif position > duration:
            limit = format_time(duration, pad_minutes=True, hours_width=self._hours_width)
            error = f"时间不能超过 {limit}"
        else:
            self._controller.seek(position)
            self.cancel_edit(restore_focus=True)
            return
        self._field.setAccessibleDescription(error)
        self._error_tip.set_content(error)
        self._error_tip.set_is_disabled(False)
        self._error_tip.open()

    def eventFilter(self, obj, event):
        """在编辑时优先接收取消键，离开输入时丢弃未提交的时间。

        Args:
            obj: 收到 Qt 事件的对象。
            event: 当前事件。

        Returns:
            已处理的按键返回 True，其余事件沿用按钮行为。
        """
        if obj is getattr(self, "_field", None):
            kind = event.type()
            if kind == QEvent.Type.ShortcutOverride and event.key() in (
                Qt.Key.Key_Escape,
                Qt.Key.Key_Return,
                Qt.Key.Key_Enter,
                Qt.Key.Key_F,
                Qt.Key.Key_M,
            ):
                event.accept()
                return True
            if kind == QEvent.Type.KeyPress:
                if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    self._submit()
                    return True
                if event.key() == Qt.Key.Key_Escape:
                    self.cancel_edit(restore_focus=True)
                    return True
            if kind == QEvent.Type.FocusOut and event.reason() != Qt.FocusReason.PopupFocusReason:
                self.cancel_edit()
        return super().eventFilter(obj, event)
