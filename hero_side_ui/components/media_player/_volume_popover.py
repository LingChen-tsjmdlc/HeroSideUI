"""共享音量浮层及其百分比提示。"""

from PySide6.QtCore import QEvent, QPointF, Qt, QTimer
from PySide6.QtWidgets import QApplication, QWidget

from ..._shared.sliders.elastic_slider import ElasticSlider
from ..._shared.sliders.thumb_tip import SliderThumbTip
from ..button import Button
from ..popover import Popover


class VolumePopover(Popover):
    """协调鼠标和键盘跨越音量按钮与浮层。"""

    def __init__(
        self,
        trigger: Button,
        slider: ElasticSlider,
        rate,
        *,
        theme: str,
        disable_animation: bool,
        parent: QWidget,
        placement: str = "left",
    ):
        """创建独立于滚动视口的音量浮层。

        Args:
            trigger: 音量按钮。
            slider: 音量浮层内的键盘焦点目标。
            rate: 可选倍速选择器，用于识别其子菜单。
            theme: 浮层主题。
            disable_animation: 是否禁用过渡。
            parent: 控制条。
            placement: 浮层相对于扬声器的位置。
        """
        super().__init__(
            placement=placement,
            size="sm",
            trigger_scale_on_open=False,
            theme=theme,
            disable_animation=disable_animation,
            parent=parent,
        )
        self._anchor = trigger
        self._slider = slider
        self._rate_selector = rate
        self._value_tip = SliderThumbTip(
            slider, size="sm", theme=theme, disable_animation=disable_animation
        )
        slider.destroyed.connect(self._value_tip.deleteLater)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self._keyboard_open = False
        self._adjusting_volume = False
        self._dismiss_timer = QTimer(self, singleShot=True, interval=160)
        self._dismiss_timer.timeout.connect(self._maybe_dismiss)
        self.attach(trigger, event="manual")
        trigger.installEventFilter(self)
        slider.interaction_started.connect(self._begin_volume_adjustment)
        slider.drag_preview_changed.connect(self._show_volume_tip)
        slider.change_end.connect(self._end_volume_adjustment)
        slider.interaction_cancelled.connect(self._end_volume_adjustment)
        self.closed.connect(self._reset_interaction)

    def eventFilter(self, obj, event):
        """处理悬停、键盘焦点和离开浮层的事件。

        Args:
            obj: 事件目标对象。
            event: Qt 事件。

        Returns:
            是否已处理事件。
        """
        if obj not in (self._anchor, self) and not (
            isinstance(obj, QWidget) and self.isAncestorOf(obj)
        ):
            return super().eventFilter(obj, event)
        kind = event.type()
        if kind == QEvent.Type.Enter:
            self._dismiss_timer.stop()
            if obj is self._anchor:
                self.open()
        elif kind in (QEvent.Type.Leave, QEvent.Type.FocusOut):
            self._dismiss_timer.start()
        elif kind == QEvent.Type.Hide and obj is self._anchor:
            self.close()
        elif kind == QEvent.Type.KeyPress:
            if event.key() == Qt.Key.Key_Escape and self.is_open():
                keyboard_open = self._keyboard_open
                self.close()
                if keyboard_open:
                    window = self._anchor.window()
                    window.activateWindow()
                    self._anchor.setFocus(Qt.FocusReason.OtherFocusReason)
                return True
            # 导航按钮禁用时 Qt 也可能将焦点移到此处，键盘打开需有明确按键。
            if obj is self._anchor and event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                self._keyboard_open = True
                self.open()
                if self.is_open():
                    self.activateWindow()
                    self._slider.setFocus(Qt.FocusReason.ShortcutFocusReason)
                    return True
        return super().eventFilter(obj, event)

    def _maybe_dismiss(self):
        """给跨越控件间距的指针和倍速子菜单留出时间。"""
        if (
            self._adjusting_volume
            or self._anchor.underMouse()
            or self.underMouse()
            or (self._rate_selector is not None and self._rate_selector.is_open())
        ):
            return
        focus = QApplication.focusWidget()
        if self._keyboard_open and (focus is self._anchor or (focus and self.isAncestorOf(focus))):
            return
        self.close()

    def _begin_volume_adjustment(self):
        """在一次调节期间保留音量浮层。"""
        self._adjusting_volume = True
        self._dismiss_timer.stop()

    def _end_volume_adjustment(self):
        """提交或取消后再检查指针是否还在浮层内。"""
        self._value_tip.fade_out()
        if self._adjusting_volume:
            self._adjusting_volume = False
            self._dismiss_timer.start()

    def _reset_interaction(self):
        """清除本次浮层的鼠标和键盘状态。"""
        self._value_tip.hide()
        self._keyboard_open = False
        self._adjusting_volume = False
        self._dismiss_timer.stop()

    def _show_volume_tip(self, point: QPointF, text: str):
        """将百分比提示定位到音量条的填充末端上方。

        Args:
            point: 音量条局部坐标下的提示锚点。
            text: 当前音量百分比。
        """
        if self.is_open() and not self.is_closing():
            self._value_tip.set_text(text)
            self._value_tip.show_at(point)
