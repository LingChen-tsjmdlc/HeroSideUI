"""播放器按钮的悬浮提示。"""

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QWidget

from ..tooltip import Tooltip


class VideoActionTooltip(Tooltip):
    """以组件提示展示按钮当前动作，拦截 Qt 原生工具提示。"""

    def __init__(self, trigger: QWidget, *, theme: str, disable_animation: bool):
        """沿用按钮的提示文字，绑定到同一个触发器。

        Args:
            trigger: 需要显示动作说明的按钮。
            theme: 提示配色模式。
            disable_animation: 是否关闭提示的显隐动画。
        """
        super().__init__(
            content=trigger.toolTip(),
            size="sm",
            open_delay=350,
            close_delay=0,
            trigger_scale_on_open=False,
            theme=theme,
            disable_animation=disable_animation,
            parent=trigger,
        )
        self.attach(trigger)

    def eventFilter(self, obj, event):
        """同步动作说明，点击或隐藏后立即收起旧提示。

        Args:
            obj: 收到 Qt 事件的对象。
            event: 当前 Qt 事件。

        Returns:
            拦截原生工具提示时为 True，其余事件沿用组件行为。
        """
        if obj is getattr(self, "_trigger", None):
            kind = event.type()
            if kind == QEvent.Type.ToolTip:
                return True
            if kind == QEvent.Type.ToolTipChange:
                self.set_content(obj.toolTip())
            elif kind in (QEvent.Type.MouseButtonPress, QEvent.Type.Hide):
                self.close()
        return super().eventFilter(obj, event)
