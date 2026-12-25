"""颜色字段内的复制按钮和图标反馈。"""

from PySide6.QtCore import QEasingCurve, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QPushButton, QWidget

from ...animation import tween_value
from ...themes import HEROUI_COLORS
from ...utils import load_svg_icon
from ...utils.icon_utils import _load_svg_qicon
from ..button import Button

_FADE_MS = 250
_HOLD_MS = 1000


class CopyButton(Button):
    """复用主题感知按钮，仅在复制成功后交叉淡化图标。"""

    def __init__(
        self, label: str, *, theme: str, disable_animation: bool, parent: QWidget | None = None
    ):
        """创建输入框右侧可用键盘操作的按钮。

        Args:
            label: 所复制字段的显示名称。
            theme: 按钮使用的主题。
            disable_animation: 是否省略两段淡化。
            parent: 字段所在的内容宿主。
        """
        self._check_opacity = 0.0
        super().__init__(
            icon="lucide--copy",
            icon_only=True,
            icon_only_side=18,
            icon_size=12,
            color="default",
            variant="light",
            radius="md",
            size="sm",
            theme=theme,
            disable_animation=disable_animation,
            parent=parent,
        )
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAccessibleName(f"复制 {label}")
        self.setToolTip(f"复制 {label}")
        self._feedback = None
        self._hold_timer_widget: QTimer | None = None

    @property
    def _hold_timer(self) -> QTimer:
        """首次复制或显式访问时创建成功反馈的停留计时器。"""
        if self._hold_timer_widget is None:
            timer = QTimer(self, singleShot=True, interval=_HOLD_MS)
            timer.setTimerType(Qt.TimerType.PreciseTimer)
            timer.timeout.connect(self._fade_out)
            self._hold_timer_widget = timer
        return self._hold_timer_widget

    def copy(self, text: str) -> None:
        """复制文本，并从当前过渡进度重新开始反馈。"""
        clipboard = QGuiApplication.clipboard()
        if clipboard is None:
            return
        clipboard.setText(text)
        self._hold_timer.stop()
        tween_value(
            self,
            "_feedback",
            self._check_opacity,
            1.0,
            self._set_check_opacity,
            duration=_FADE_MS,
            easing=QEasingCurve.Type.Linear,
            on_finished=self._hold_timer.start,
            animated=not self._disable_animation,
        )

    def _set_check_opacity(self, opacity: float) -> None:
        self._check_opacity = opacity
        self._refresh_icon()

    def _fade_out(self) -> None:
        """在对勾完整显示后恢复复制图标。"""
        tween_value(
            self,
            "_feedback",
            self._check_opacity,
            0.0,
            self._set_check_opacity,
            duration=_FADE_MS,
            easing=QEasingCurve.Type.Linear,
            animated=not self._disable_animation,
        )

    def _refresh_icon(self) -> None:
        """合成默认复制图标与绿色成功对勾。"""
        if self._check_opacity == 0:
            super()._refresh_icon()
            return
        size = self.iconSize().width()
        green = HEROUI_COLORS["success"][400 if self._theme == "dark" else 600]
        if self._check_opacity == 1:
            QPushButton.setIcon(self, _load_svg_qicon("lucide--check", size, green))
            return
        dpr = self.devicePixelRatioF()
        check = load_svg_icon("lucide--check", size=size, color=green, dpr=dpr)
        source = load_svg_icon(self._icon_src, size=size, color=self._resolve_icon_color(), dpr=dpr)
        frame = QPixmap(check.size())
        frame.setDevicePixelRatio(dpr)
        frame.fill(Qt.GlobalColor.transparent)
        with QPainter(frame) as painter:
            painter.setOpacity(1 - self._check_opacity)
            painter.drawPixmap(0, 0, source)
            painter.setOpacity(self._check_opacity)
            painter.drawPixmap(0, 0, check)
        QPushButton.setIcon(self, QIcon(frame))
