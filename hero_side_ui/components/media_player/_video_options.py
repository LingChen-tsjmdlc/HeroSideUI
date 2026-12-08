"""视频控制条的名称图标和默认设置内容。"""

from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import QGridLayout
from pyside_iconify import IconNotFoundError, get_icon_data

from ..button import Button
from ..icon import Icon
from ..popover import PopoverContent
from ..select import Select
from ..switch import Switch
from ..text import Text
from ._video_tooltip import VideoActionTooltip

VIDEO_ACTION_SIDE = 32


class VideoRateButton(Button):
    """在固定的按钮尺寸内显示完整的常用倍速。"""

    def _apply_font(self):
        """在常用速率超宽时略微收窄字面，保留原来的文字高度。"""
        super()._apply_font()
        available = VIDEO_ACTION_SIDE - 3
        width = self.fontMetrics().horizontalAdvance("1.75×")
        if width > available:
            font = self.font()
            font.setStretch(100 * available // width)
            self.setFont(font)


class VideoIconButton(Button):
    """在 flat 按钮内异步加载 Iconify 图标。"""

    def __init__(
        self,
        label: str,
        icon: str,
        *,
        theme: str,
        disable_animation: bool,
        side: int = VIDEO_ACTION_SIDE,
        show_tooltip: bool = True,
    ):
        """为视频动作创建有文字后备的按钮。

        Args:
            label: 动作的短名称，也用作无障碍名称。
            icon: Iconify 图标名称。
            theme: 控制条主题。
            disable_animation: 是否关闭按钮动画。
            side: 方形按钮边长，单位为逻辑像素。
            show_tooltip: 是否显示动作的悬浮提示。
        """
        super().__init__(
            icon_only=True,
            size="sm",
            color="default",
            variant="flat",
            theme=theme,
            disable_animation=disable_animation,
        )
        self.set_icon_only_side(side)
        self.setAccessibleName(label)
        self._action_tip = None
        if show_tooltip:
            self.setToolTip(label)
            self._action_tip = VideoActionTooltip(
                self, theme=theme, disable_animation=disable_animation
            )
        self._glyph = Icon(icon, size=min(17, side - 6), theme=theme, fallback=None, parent=self)
        self._fallback = Text(label[:2], size="sm", theme=theme, selectable=False, parent=self)
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        for widget in (self._glyph, self._fallback):
            widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            layout.addWidget(widget, 0, 0, Qt.AlignmentFlag.AlignCenter)
        self._glyph.statusChanged.connect(self._sync_status)
        try:
            get_icon_data(self._glyph.iconName())
        except IconNotFoundError:
            self._sync_status("loading")
        else:
            self._sync_status("ready")

    def set_symbol(self, name: str, *, label: str | None = None):
        """切换按钮的 Iconify 图标。

        Args:
            name: 已选定的 Iconify 名称。
            label: 新的动作名称，None 保留当前名称。
        """
        if label is not None:
            self.setAccessibleName(label)
            if self._action_tip is not None:
                self.setToolTip(label)
            self._fallback.setText(label[:2])
        if name != self._glyph.iconName():
            self._glyph.set_icon(name)

    def _sync_status(self, status: str):
        """按加载状态展示图标或保留短文字。

        Args:
            status: pyside-iconify 的加载状态。
        """
        ready = status == "ready"
        self._fallback.setVisible(not ready)


class VideoSettingsContent(PopoverContent):
    """默认设置内容。调用方也可整体换成自己的 QWidget。"""

    fit_requested = Signal(str)
    loop_requested = Signal(bool)

    def __init__(self, *, theme: str, disable_animation: bool):
        """用 Select 和 Switch 组成内置设置。

        Args:
            theme: 设置内容的主题。
            disable_animation: 是否关闭内部控件动画。
        """
        super().__init__()
        self.fit_select = Select(
            items=[("contain", "完整显示"), ("cover", "裁剪填满")],
            label="画面填充",
            size="sm",
            variant="flat",
            color="default",
            default_selected_keys=["contain"],
            disallow_empty_selection=True,
            disable_animation=disable_animation,
            theme=theme,
        )
        self.fit_select.setMinimumWidth(172)
        self.loop_switch = Switch(
            "循环播放",
            size="sm",
            color="default",
            disable_animation=disable_animation,
            theme=theme,
        )
        self.layout().setSpacing(10)
        self.layout().addWidget(self.fit_select)
        self.layout().addWidget(self.loop_switch)
        self.fit_select.selection_changed.connect(self.fit_requested.emit)
        self.loop_switch.toggled.connect(self.loop_requested)

    def sync(self, fit: str, loop: bool):
        """更新由播放器持有的设置状态。

        Args:
            fit: contain 或 cover。
            loop: 是否循环。
        """
        with QSignalBlocker(self.fit_select), QSignalBlocker(self.loop_switch):
            self.fit_select.set_selected_key(fit)
            self.loop_switch.set_is_selected(loop)
