"""使用 HeroSideUI 卡片与按键样式的快捷键编辑器。"""

from __future__ import annotations

import sys
from collections.abc import Iterable
from typing import Literal

from PySide6.QtCore import QEvent, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QKeyEvent, QKeySequence, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QSizePolicy,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
)

from ...core import SmoothScroll
from ...themes import HEROUI_COLORS, KBD_SIZE_TABLE
from ..button import Button
from ..card import Card, CardBody
from ..kbd import Kbd
from ..scroll_shadow import ScrollShadow
from ..text import Text
from ._global_shortcut import _UNAVAILABLE, GlobalShortcut
from ._sequence import (
    IGNORED_KEYS,
    MAX_SEQUENCE_LENGTH,
    ShortcutBinding,
    ShortcutConflict,
    ShortcutInput,
    find_conflicts,
    keycap_tokens,
    parse_sequence,
    portable_text,
    sequence_parts,
)

_BARE = Qt.KeyboardModifier.NoModifier
_ENTER = (Qt.Key.Key_Return, Qt.Key.Key_Enter)
_NATIVE = QKeySequence.SequenceFormat.NativeText
_ACTION_SIDES = {"sm": 22, "md": 24, "lg": 28}


class _Keycaps(QWidget):
    """以完整尺寸显示各段组合键，由外层视口决定可见范围。"""

    def __init__(self, limit: int, *, size: str, theme: str, use_icons: bool, parent=None):
        """创建按需要扩展的快捷键分组。

        Args:
            limit: 最多显示的快捷键段数。
            size: 键帽尺寸。
            theme: 主题模式。
            use_icons: 是否显示按键图标。
            parent: Qt 父控件。
        """
        super().__init__(parent)
        self._size = size
        self._theme = theme
        self._use_icons = use_icons
        self.display_text = ""
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self._groups: list[tuple[QWidget, list[Kbd], list[Text]]] = []
        self._separators = []
        self._limit = limit

    def set_sequence(self, sequence: QKeySequence) -> None:
        """更新各段的键帽、分隔符和完整提示文字。"""
        platform = (
            "mac" if sys.platform == "darwin" else "win" if sys.platform == "win32" else "linux"
        )
        swap = not QApplication.testAttribute(Qt.ApplicationAttribute.AA_MacDontSwapCtrlAndMeta)
        parts = sequence_parts(sequence)
        signature = (parts, platform, swap, self._use_icons)
        if signature == getattr(self, "_sequence_signature", None):
            return
        layout = self.layout()
        for index in range(len(self._groups), min(len(parts), self._limit)):
            if index:
                separator = Text(",", size="sm", theme=self._theme, selectable=False, parent=self)
                self._separators.append(separator)
                layout.addWidget(separator)
            group = QWidget(self)
            keys_layout = QHBoxLayout(group)
            keys_layout.setContentsMargins(0, 0, 0, 0)
            keys_layout.setSpacing(4)
            self._groups.append((group, [], []))
            layout.addWidget(group)
        labels = [keycap_tokens(part, platform=platform, swap_ctrl_meta=swap) for part in parts]
        self.display_text = ", ".join("+".join(keys) for keys in labels)
        for index, (group, caps, plus_signs) in enumerate(self._groups):
            visible = index < len(parts)
            if group.isHidden() == visible:
                group.setVisible(visible)
            if index >= len(parts):
                continue
            keys = labels[index]
            if self._use_icons:
                keys = keycap_tokens(
                    parts[index], platform=platform, swap_ctrl_meta=swap, use_icons=True
                )
            while len(caps) < len(keys):
                if caps:
                    plus = Text("+", size="sm", theme=self._theme, selectable=False, parent=group)
                    plus_signs.append(plus)
                    group.layout().addWidget(plus)
                token = keys[len(caps)]
                cap = Kbd(
                    children="" if self._use_icons else token,
                    keys=token if self._use_icons else None,
                    size=self._size,
                    theme=self._theme,
                    platform=platform,
                    parent=group,
                )
                caps.append(cap)
                group.layout().addWidget(cap)
            for plus_index, plus in enumerate(plus_signs, start=1):
                visible = plus_index < len(keys)
                if plus.isHidden() == visible:
                    plus.setVisible(visible)
            for key_index, cap in enumerate(caps):
                visible = key_index < len(keys)
                if cap.isHidden() == visible:
                    cap.setVisible(visible)
                if not visible:
                    continue
                token = keys[key_index]
                if self._use_icons and cap.keys() != [token]:
                    cap.set_keys(token)
                elif not self._use_icons and cap.children_text() != token:
                    cap.set_children(token)
        for index, separator in enumerate(self._separators, start=1):
            visible = index < len(parts)
            if separator.isHidden() == visible:
                separator.setVisible(visible)
        self._sequence_signature = signature

    def set_theme(self, theme: str) -> None:
        """切换按键与分隔符的主题。"""
        if self._theme == theme:
            return
        self._theme = theme
        for _, caps, plus_signs in self._groups:
            for widget in (*caps, *plus_signs):
                widget.set_theme(theme)
        for separator in self._separators:
            separator.set_theme(theme)

    def _apply_provider_theme(self, theme: str) -> None:
        """同步已存在的键帽并保留自动主题模式。

        Args:
            theme: 当前有效主题。
        """
        for _, caps, plus_signs in self._groups:
            for widget in (*caps, *plus_signs):
                widget._apply_provider_theme(theme)
        for separator in self._separators:
            separator._apply_provider_theme(theme)


class _KeycapScroll(ScrollShadow):
    """用隐藏滚动条的透明视口摆放键帽。"""

    def __init__(self, keycaps: _Keycaps, *, theme: str, parent=None):
        """创建键帽的水平滚动视口。

        Args:
            keycaps: 显示完整快捷键的控件。
            theme: 主题模式。
            parent: Qt 父控件。
        """
        super().__init__(
            orientation="horizontal",
            hide_scrollbar=True,
            is_enabled=False,
            theme=theme,
            parent=parent,
        )
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.add_widget(keycaps)
        self.content().setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.horizontalScrollBar().setSingleStep(16)
        SmoothScroll.attach(self, lines_per_step=3, wheel_to_horizontal=True)

    def sizeHint(self) -> QSize:
        return self.content().sizeHint()

    def minimumSizeHint(self) -> QSize:
        return QSize(0, self.sizeHint().height())

    def wheelEvent(self, event):
        """将平滑滚动未处理的事件交给外层容器。"""
        event.ignore()


class _CaptureField(QWidget):
    """承接卡片内部的键盘焦点与录制操作。"""

    def __init__(self, parent=None):
        """创建录制焦点区域。

        Args:
            parent: Qt 父控件。
        """
        super().__init__(parent)
        self._keyboard_focus = False

    def focusInEvent(self, event):
        self._keyboard_focus = event.reason() in (
            Qt.FocusReason.TabFocusReason,
            Qt.FocusReason.BacktabFocusReason,
            Qt.FocusReason.ShortcutFocusReason,
        )
        super().focusInEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.hasFocus() and self._keyboard_focus:
            with QPainter(self) as painter:
                painter.setPen(QPen(QColor(HEROUI_COLORS["default"][500]), 1))
                y = self.height() - 1
                painter.drawLine(3, y, min(27, self.width() - 3), y)


class ShortcutEditor(QWidget):
    """录制、校验和提交应用内的快捷键。

    Attributes:
        value_changed: 实时值改变时发送 PortableText 或 None，包括取消时恢复的值。
        shortcut_accepted: 每次成功确认时发送 PortableText 或 None，重复确认也发送。
        recording_changed: 开始或结束录制时发送当前状态。
        global_activated: 已注册的系统快捷键触发时发送。
    """

    value_changed = Signal(object)
    shortcut_accepted = Signal(object)
    recording_changed = Signal(bool)
    global_activated = Signal()

    def __init__(
        self,
        value: ShortcutInput = None,
        *,
        label: str = "",
        description: str = "",
        size: str = "md",
        key_display: Literal["text", "icon"] = "text",
        width: int | None = 280,
        min_width: int | None = None,
        max_width: int | None = None,
        radius: str = "md",
        shadow: str = "none",
        theme: str = "auto",
        action_id: str | None = None,
        bindings: Iterable[ShortcutBinding] = (),
        default_value: ShortcutInput = None,
        allow_clear: bool = True,
        allow_empty: bool = True,
        allow_multi_step: bool = False,
        max_sequence_length: int = MAX_SEQUENCE_LENGTH,
        register_global: bool = False,
        is_readonly: bool = False,
        is_disabled: bool = False,
        parent: QWidget | None = None,
    ):
        """创建带冲突校验和编辑操作的快捷键卡片。

        Args:
            value: 初始绑定，接受 PortableText、QKeySequence 或 None。
            label: 字段标题。
            description: 显示在卡片下方的可选说明。
            size: 按键块和编辑按钮的尺寸，sm、md 或 lg。
            key_display: text 显示键名，icon 优先显示图标并回退到键名。
            width: 布局默认采用的宽度，单位像素。None 按内容计算。
            min_width: 整个编辑器的最小宽度，None 采用布局下限。
            max_width: 整个编辑器的最大宽度，None 表示不额外限制。
            radius: Card 的圆角。
            shadow: Card 的阴影档位。
            theme: auto、light 或 dark。
            action_id: 当前命令 ID，冲突检查会排除这个命令的旧绑定。
            bindings: 来自应用、可在同一作用范围触发的命令绑定。
            default_value: restore_default() 使用的值。None 表示未配置，空字符串表示未绑定。
            allow_clear: 录制时是否显示清空按钮。
            allow_empty: 是否允许确认空候选值并保存为未绑定。
            allow_multi_step: 是否在同一次录制中追加组合键。默认用新组合键替换候选值。
            max_sequence_length: 绑定允许的最大段数，范围 1 到 4。
            register_global: 是否在运行期间将绑定注册为 Windows 系统快捷键。
            is_readonly: 是否只读。
            is_disabled: 是否禁用。
            parent: Qt 父控件。

        Raises:
            ValueError: 宽度、段数、样式或快捷键无效。
            TypeError: 值或绑定条目类型无效。
        """
        super().__init__(parent)
        if (
            type(max_sequence_length) is not int
            or not 1 <= max_sequence_length <= MAX_SEQUENCE_LENGTH
        ):
            raise ValueError("快捷键最大段数必须在 1 到 4 之间")
        if size not in Kbd.valid_sizes():
            raise ValueError("快捷键编辑器尺寸必须为 sm、md 或 lg")
        if key_display not in ("text", "icon"):
            raise ValueError("key_display 必须为 text 或 icon")
        for name, value_ in (("width", width), ("min_width", min_width), ("max_width", max_width)):
            if value_ is not None and (type(value_) is not int or value_ <= 0):
                raise ValueError(f"{name} 必须为正整数或 None")
        if min_width is not None and max_width is not None and min_width > max_width:
            raise ValueError("min_width 不能大于 max_width")
        self._preferred_width = width
        self._limit = max_sequence_length
        self._value = parse_sequence(value, limit=self._limit)
        self._draft = self._value
        self._default = (
            parse_sequence(default_value, limit=self._limit) if default_value is not None else None
        )
        self._allow_clear = allow_clear
        self._allow_empty = allow_empty
        self._allow_multi_step = allow_multi_step
        self._readonly = is_readonly
        self._action_id = action_id
        self._bindings = self._checked_bindings(bindings)
        self._recording = False
        self._replace_on_key = False
        self._waiting_for_key = False
        self._conflicts: tuple[ShortcutConflict, ...] = ()
        self._error = ""
        self._description = description
        self._register_global = False
        self._global_shortcut = GlobalShortcut(self)
        self._global_shortcut.activated.connect(self._on_global_activated)
        self._global_error: str | None = None
        self._global_failed_value: str | None = None

        self._label = Text(label, weight="medium", selectable=False, theme=theme, parent=self)
        self._status = Text(
            "录制中", size="sm", color="primary-500", selectable=False, theme=theme, parent=self
        )
        self._status.hide()
        self._card = Card(radius=radius, shadow=shadow, full_width=True, theme=theme, parent=self)
        body = CardBody(self._card._content)
        self._card.add_body(body)
        self._body = body
        self._field = _CaptureField(body)
        self._field.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._field.setAccessibleName(label or "快捷键")
        self._field.setMinimumHeight(KBD_SIZE_TABLE[size]["min_height"] + 2)
        self.setFocusProxy(self._field)
        self._field_layout = QStackedLayout(self._field)
        self._field_layout.setContentsMargins(2, 1, 2, 1)
        self._keycaps = _Keycaps(
            self._limit,
            size=size,
            theme=theme,
            use_icons=key_display == "icon",
            parent=self._field,
        )
        self._keycap_scroll = _KeycapScroll(self._keycaps, theme=theme, parent=self._field)
        self._summary = Text(
            "未绑定",
            size="sm",
            color="default-500",
            selectable=False,
            theme=theme,
            parent=self._field,
        )
        self._summary.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self._summary.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._field_layout.addWidget(self._keycap_scroll)
        self._field_layout.addWidget(self._summary)
        self._focus_check = QTimer(self, singleShot=True, interval=0)
        self._focus_check.timeout.connect(self._cancel_if_focus_left)
        self._outside_click = QTimer(self, singleShot=True, interval=0)
        self._outside_click.timeout.connect(self.cancel)

        self._record = self._action_button("herosideui--pencil", "编辑快捷键", size, theme, body)
        self._clear = self._action_button(
            "material-symbols--backspace-outline", "清空快捷键", size, theme, body
        )
        self._accept = self._action_button(
            "lucide--check", "结束录制并保存（Enter）", size, theme, body, color="success"
        )
        self._record.clicked.connect(self.start_recording)
        self._clear.clicked.connect(self._clear_draft)
        self._accept.clicked.connect(self.accept)
        self._buttons = (self._record, self._clear, self._accept)
        self._input_widgets = (self._field, self._keycap_scroll.viewport(), *self._buttons)
        for widget in self._input_widgets:
            widget.installEventFilter(self)

        row = QHBoxLayout()
        row.setSpacing(2)
        row.addWidget(self._field, 1)
        for button in self._buttons:
            row.addWidget(button, alignment=Qt.AlignmentFlag.AlignVCenter)
        body.layout().addLayout(row)
        self._hint = Text(
            "",
            size="sm",
            selectable=False,
            theme=theme,
            word_wrap=True,
            parent=self,
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        heading = QHBoxLayout()
        heading.addWidget(self._label, 1)
        heading.addWidget(self._status)
        layout.addLayout(heading)
        layout.addWidget(self._card)
        layout.addWidget(self._hint)
        self._label.setVisible(bool(label))
        policy = self.sizePolicy()
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

        if min_width is not None:
            self.setMinimumWidth(min_width)
        if max_width is not None:
            self.setMaximumWidth(max_width)
        self.setEnabled(not is_disabled)
        if register_global:
            self.set_register_global(True)
        else:
            self._refresh()
        self._theme_mode = theme
        self._theme = self._card._theme
        if theme == "auto":
            from ...core import ThemeProvider

            ThemeProvider.instance().register(self)

    @staticmethod
    def _action_button(
        icon: str, label: str, size: str, theme: str, parent=None, *, color="default"
    ) -> Button:
        """用同尺寸图标按钮保持卡片在录制前后的行高。

        Args:
            icon: 按钮图标名。
            label: 无障碍说明与悬停提示。
            size: 编辑器尺寸。
            theme: 主题模式。
            parent: Qt 父控件。
            color: 初始按钮颜色，录制状态刷新时同步有效颜色。

        Returns:
            已配置最终尺寸与图标的按钮。
        """
        side = _ACTION_SIDES[size]
        button = Button(
            variant="bordered",
            color=color,
            size="sm",
            icon_only=True,
            icon=icon,
            icon_size=side // 2 + 1,
            theme=theme,
            parent=parent,
            icon_only_side=side,
        )
        button.setAccessibleName(label)
        button.setToolTip(label)
        return button

    def sizeHint(self) -> QSize:
        """返回宽度受上下限约束的布局建议尺寸。"""
        hint = super().sizeHint()
        width = hint.width() if self._preferred_width is None else self._preferred_width
        width = max(self.minimumWidth(), min(self.maximumWidth(), width))
        return QSize(width, self.heightForWidth(width))

    def heightForWidth(self, width: int) -> int:
        """以实际可分配宽度计算说明文字的换行高度。"""
        layout = self.layout()
        if layout is None:
            return super().heightForWidth(width)
        width = max(self.minimumWidth(), min(self.maximumWidth(), width))
        height = layout.heightForWidth(width)
        return height if height >= 0 else layout.sizeHint().height()

    @staticmethod
    def _checked_bindings(bindings: Iterable[ShortcutBinding]) -> tuple[ShortcutBinding, ...]:
        snapshot = tuple(bindings)
        if any(not isinstance(binding, ShortcutBinding) for binding in snapshot):
            raise TypeError("bindings 必须包含 ShortcutBinding 实例")
        return snapshot

    def value(self) -> str | None:
        """返回已提交的 PortableText，未绑定时返回 None。"""
        return portable_text(self._value)

    def draft_value(self) -> str | None:
        """返回当前显示的候选值，未录制时返回提交值。"""
        return portable_text(self._draft)

    def key_sequence(self) -> QKeySequence:
        """返回已提交绑定的 Qt 对象副本。"""
        return QKeySequence(self._value)

    def display_text(self) -> str:
        """返回适合放在菜单中的平台原生文字。"""
        return self._value.toString(_NATIVE)

    def set_value(self, value: ShortcutInput) -> None:
        """回填提交值并结束正在进行的录制。

        Raises:
            ValueError: 输入无效，或启用系统注册后 Windows 拒绝新值。
        """
        sequence = parse_sequence(value, limit=self._limit)
        if self._register_global and not self._update_global_registration(sequence):
            self._refresh()
            raise ValueError(self._global_error)
        self._value = sequence
        self._finish(sequence)

    def set_register_global(self, enabled: bool) -> bool:
        """启用或关闭系统注册，并立即同步当前提交值。

        Args:
            enabled: 是否将提交值注册到系统。

        Returns:
            是否成功同步。当前值为空时没有热键需要注册。
        """
        if enabled and not GlobalShortcut.is_supported():
            self._global_error = _UNAVAILABLE
            self._global_failed_value = self.value()
            self._refresh()
            return False
        self._register_global = enabled
        success = self._update_global_registration(self._value if enabled else QKeySequence())
        self._refresh()
        return success

    def is_global_registered(self) -> bool:
        """返回当前提交值是否已注册到系统。"""
        return self._global_shortcut.is_registered()

    @staticmethod
    def supports_global_shortcuts() -> bool:
        """返回当前 Qt 平台是否支持系统快捷键注册。"""
        return GlobalShortcut.is_supported()

    def global_registration_error(self) -> str | None:
        """返回最近一次注册失败的原因，注册或回收成功后返回 None。"""
        return self._global_error

    def set_bindings(self, bindings: Iterable[ShortcutBinding]) -> None:
        """替换冲突数据并立即复查当前候选值。"""
        self._bindings = self._checked_bindings(bindings)
        self._refresh()

    def conflicts(self) -> tuple[ShortcutConflict, ...]:
        """返回当前候选快捷键的冲突结果。"""
        return self._conflicts

    def is_recording(self) -> bool:
        """返回是否正在录制。"""
        return self._recording

    def start_recording(self) -> bool:
        """从空候选值开始录制并聚焦字段。"""
        if self._recording or not self.isEnabled() or self._readonly:
            return False
        had_draft = not self._draft.isEmpty()
        self._recording = True
        self._draft = QKeySequence()
        QApplication.instance().installEventFilter(self)
        self._replace_on_key = True
        self._waiting_for_key = True
        self._refresh()
        self._field.setFocus(Qt.FocusReason.OtherFocusReason)
        self.recording_changed.emit(True)
        if self._recording and had_draft and self._draft.isEmpty():
            self.value_changed.emit(None)
        return True

    def accept(self) -> bool:
        """确认有效候选值，并报告是否成功提交。"""
        if not self._recording or not self.isEnabled() or self._readonly or self._error:
            return False
        if self._register_global and not self._update_global_registration(self._draft):
            self._refresh()
            return False
        self._value = self._draft
        accepted = self.value()
        self._finish(self._value)
        self.shortcut_accepted.emit(accepted)
        return True

    def _update_global_registration(self, sequence: QKeySequence) -> bool:
        """同步系统注册并记录失败的候选值。"""
        try:
            self._global_shortcut.apply(sequence)
        except ValueError as exc:
            self._global_error = str(exc)
            self._global_failed_value = portable_text(sequence)
            return False
        self._global_error = self._global_failed_value = None
        return True

    def _on_global_activated(self) -> None:
        """录制时将本应用注册的按键交给录制区，其余时间发出触发信号。"""
        focus = QApplication.focusWidget()
        widget = focus
        while widget is not None and not isinstance(widget, ShortcutEditor):
            widget = widget.parentWidget()
        if widget is not None and widget._recording and widget.isActiveWindow():
            if focus is widget._field and not self._value.isEmpty():
                key = self._value[0]
                event = QKeyEvent(QEvent.Type.KeyPress, key.key(), key.keyboardModifiers())
                QApplication.sendEvent(focus, event)
            return
        self.global_activated.emit()

    def cancel(self) -> None:
        """结束录制并将显示值恢复到提交值。"""
        if self._recording:
            self._finish(self._value)

    def restore_default(self) -> bool:
        """载入默认候选值，等待确认。

        Returns:
            是否成功载入。没有默认值、禁用或只读时返回 False。
        """
        if self._default is None or not (self._recording or self.start_recording()):
            return False
        self._stage_value(self._default)
        return True

    def set_is_readonly(self, readonly: bool) -> None:
        """切换只读状态，进入只读时取消录制。"""
        self._readonly = readonly
        if readonly and self._recording:
            self.cancel()
        else:
            self._refresh()

    def set_is_disabled(self, disabled: bool) -> None:
        """启用或禁用编辑器。"""
        self.setEnabled(not disabled)

    def set_theme(self, theme: str) -> None:
        """切换卡片、按键提示与按钮的主题。"""
        from ...core import ThemeProvider

        self._theme_mode = theme
        if theme == "auto":
            ThemeProvider.instance().register(self)
        else:
            ThemeProvider.instance().unregister(self)
        self._card.set_theme(theme)
        self._theme = self._card._theme
        self._keycap_scroll.set_theme(theme)
        for text in (self._label, self._status, self._summary, self._hint):
            text.set_theme(theme)
        self._keycaps.set_theme(theme)
        for button in self._buttons:
            button.set_theme(theme)

    def _apply_provider_theme(self, theme: str) -> None:
        """统一同步编辑器子件并保留全局主题订阅。

        Args:
            theme: 当前有效主题。
        """
        if self._theme == theme:
            return
        self._theme = theme
        for widget in (
            self._card,
            self._keycap_scroll,
            self._label,
            self._status,
            self._summary,
            self._hint,
            *self._buttons,
        ):
            widget._apply_provider_theme(theme)
        self._keycaps._apply_provider_theme(theme)

    def _clear_draft(self) -> None:
        """清空候选值并继续录制。"""
        if self._recording and self._allow_clear:
            self._stage_value(QKeySequence())

    def _stage_value(self, sequence: QKeySequence) -> None:
        """显示预置候选值，并让接下来录入的按键从第一段开始。"""
        self._replace_on_key = True
        self._field.setFocus(Qt.FocusReason.OtherFocusReason)
        self._set_draft(sequence)

    def _set_draft(self, sequence: QKeySequence) -> None:
        previous = self.draft_value()
        self._draft = sequence
        self._waiting_for_key = False
        self._refresh()
        current = self.draft_value()
        if previous != current:
            self.value_changed.emit(current)

    def _finish(self, sequence: QKeySequence) -> None:
        was_recording = self._recording
        self._recording = False
        self._replace_on_key = False
        app = QApplication.instance()
        if was_recording and app is not None:
            app.removeEventFilter(self)
        self._focus_check.stop()
        self._outside_click.stop()
        if was_recording and self.isAncestorOf(QApplication.focusWidget()):
            self._field.setFocus(Qt.FocusReason.OtherFocusReason)
        self._set_draft(sequence)
        if was_recording:
            self.recording_changed.emit(False)

    def _cancel_if_focus_left(self) -> None:
        """离开编辑器的键盘焦点后取消录制。"""
        if self._recording and not self.isAncestorOf(QApplication.focusWidget()):
            self.cancel()

    def _refresh(self) -> None:
        self._conflicts = find_conflicts(self._draft, self._bindings, action_id=self._action_id)
        errors = [
            f"{'已用于' if conflict.kind == 'exact' else '与前缀重叠的命令'}「{conflict.binding.label}」"
            for conflict in self._conflicts
        ]
        if self._recording and self._draft.isEmpty() and not self._allow_empty:
            errors.append("此命令需要绑定快捷键")
        if self._register_global and self._recording and not errors:
            try:
                self._global_shortcut.validate(self._draft)
            except ValueError as exc:
                errors.append(str(exc))
        self._error = "，".join(errors)
        registration_error = (
            self._global_error if self._global_failed_value == self.draft_value() else None
        )
        error = self._error or registration_error
        hint = error or ("Enter 确定，Esc 取消" if self._recording else self._description)
        self._hint.setText(hint)
        self._hint.set_color("danger-500" if error else "default-500" if self._recording else None)
        self._hint.setVisible(bool(hint))
        self._keycaps.set_sequence(self._draft)
        self._update_capture_display()

        editable = self.isEnabled() and not self._readonly
        self._record.setVisible(not self._readonly and not self._recording)
        self._status.setVisible(self._recording and not self._label.isHidden())
        self._field.setCursor(
            Qt.CursorShape.PointingHandCursor if editable else Qt.CursorShape.ArrowCursor
        )
        self._clear.setVisible(self._recording and self._allow_clear)
        self._clear.setEnabled(not self._draft.isEmpty())
        can_accept = editable and not self._error
        self._accept.setVisible(self._recording)
        accept_color = "success" if can_accept and not registration_error else "default"
        if self._accept._color != accept_color:
            self._accept.set_color(accept_color)
        self._accept.setEnabled(can_accept)
        margins = self._body.layout().contentsMargins()
        row_height = max(self._field.minimumHeight(), _ACTION_SIDES[self._keycaps._size])
        self._card.setMinimumHeight(row_height + margins.top() + margins.bottom())

    def _update_capture_display(self) -> None:
        """有绑定时显示可滚动的键帽，否则显示占位文字。"""
        label = "" if self._waiting_for_key else self._keycaps.display_text
        self._field_layout.setCurrentWidget(self._keycap_scroll if label else self._summary)
        self._keycap_scroll.updateGeometry()
        summary = label or ("按键…" if self._waiting_for_key else "未绑定")
        self._summary.setText(summary if not label else "")
        self._field.setToolTip(label)
        self._keycap_scroll.viewport().setToolTip(label)
        self._field.setAccessibleDescription(summary)

    def _handle_record_key(self, event: QKeyEvent) -> bool:
        key, modifiers = event.key(), event.modifiers()
        if key in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab) and modifiers in (
            _BARE,
            Qt.KeyboardModifier.ShiftModifier,
        ):
            return False
        if (
            event.isAutoRepeat()
            or key in IGNORED_KEYS
            or modifiers & Qt.KeyboardModifier.GroupSwitchModifier
        ):
            return True
        if key in _ENTER and modifiers in (_BARE, Qt.KeyboardModifier.KeypadModifier):
            self.accept()
            return True
        if key == Qt.Key.Key_Backspace and modifiers == _BARE:
            self._replace_on_key = False
            self._set_draft(QKeySequence(*sequence_parts(self._draft)[:-1]))
            return True
        parts = (
            sequence_parts(self._draft)
            if self._allow_multi_step and not self._replace_on_key
            else ()
        )
        if len(parts) < self._limit:
            self._replace_on_key = False
            self._set_draft(QKeySequence(*parts, event.keyCombination()))
        return True

    def eventFilter(self, watched, event):
        """处理编辑器内部的录制键和焦点变化。"""
        event_type = event.type()
        if (
            self._recording
            and event_type == QEvent.Type.MouseButtonRelease
            and isinstance(watched, QWidget)
            and not self._card.rect().contains(
                self._card.mapFromGlobal(event.globalPosition().toPoint())
            )
        ):
            # 让目标按钮先处理点击，再取消仍未结束的录制。
            self._outside_click.start()
        if watched not in getattr(self, "_input_widgets", ()):
            return super().eventFilter(watched, event)
        if event_type in (QEvent.Type.FocusIn, QEvent.Type.FocusOut) and watched is self._field:
            self._field.update()
        if (
            event_type == QEvent.Type.MouseButtonPress
            and watched in (self._field, self._keycap_scroll.viewport())
            and event.button() == Qt.MouseButton.LeftButton
        ):
            if self.start_recording():
                return True
            if self._recording:
                self._field.setFocus(Qt.FocusReason.MouseFocusReason)
                return True
        if (
            event_type == QEvent.Type.KeyPress
            and watched in self._buttons
            and event.key() in _ENTER
            and event.modifiers() in (_BARE, Qt.KeyboardModifier.KeypadModifier)
        ):
            watched.click()
            return True
        if self._recording:
            if event_type == QEvent.Type.ShortcutOverride:
                event.accept()
                return True
            if event_type == QEvent.Type.FocusOut:
                self._focus_check.start()
            if event_type == QEvent.Type.KeyPress:
                if event.key() == Qt.Key.Key_Escape and event.modifiers() == _BARE:
                    self.cancel()
                    return True
                if watched is self._field and self._handle_record_key(event):
                    return True
        elif (
            event_type in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress)
            and watched is self._field
        ):
            if (
                event.key() == Qt.Key.Key_Space
                and event.modifiers() == _BARE
                and not self._readonly
                and self.isEnabled()
            ):
                if event_type == QEvent.Type.ShortcutOverride:
                    event.accept()
                    return True
                return self.start_recording()
        return super().eventFilter(watched, event)

    def changeEvent(self, event):
        """在禁用或窗口失活时退出录制。"""
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange and hasattr(self, "_card"):
            self._card.set_is_disabled(not self.isEnabled())
            if self.isEnabled():
                self._refresh()
            else:
                self.cancel()
        elif event.type() == QEvent.Type.ActivationChange and not self.isActiveWindow():
            self._focus_check.start()

    def hideEvent(self, event):
        """隐藏编辑器时结束录制并恢复提交值。"""
        self.cancel()
        super().hideEvent(event)
