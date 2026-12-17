"""提供输入标签的浮起与回落进度。"""

from collections.abc import Callable

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QObject,
    QPropertyAnimation,
    Signal,
)

from ._transition import SharedPropertyAnimation


class LabelFloatAnimation(QObject):
    """驱动标签状态过渡，由回调负责实际布局与绘制。"""

    finished = Signal(bool)

    def __init__(
        self,
        on_progress: Callable[[float], None],
        duration: int = 250,
        parent: QObject | None = None,
    ):
        """初始化浮动标签控制器。

        Args:
            on_progress: 进度变化时执行的布局或绘制回调。
            duration: 过渡毫秒数。
            parent: Qt 父对象。
        """
        super().__init__(parent)
        self._on_progress = on_progress
        self._progress = 0.0
        self._floated = False

        self._duration = duration
        self._animation = None

    @property
    def _anim(self):
        """首次播放或访问时创建兼容的原生动画句柄。

        Returns:
            归当前控制器所有的属性动画。
        """
        if self._animation is None:
            animation = SharedPropertyAnimation(self, b"progress")
            animation.setDuration(self._duration)
            animation.setEasingCurve(QEasingCurve.Type.OutCubic)
            animation.finished.connect(lambda: self.finished.emit(self._floated))
            self._animation = animation
        return self._animation

    def _get_progress(self) -> float:
        """返回当前过渡进度。"""
        return self._progress

    def _set_progress(self, value: float):
        """设置过渡进度并通知回调。"""
        self._progress = value
        self._emit_progress()

    def _emit_progress(self):
        """通知进度；宿主部件已销毁时停掉动画，避免后续 tick 访问悬空对象。"""
        try:
            self._on_progress(self._progress)
        except RuntimeError:
            if self._animation is not None:
                self._animation.stop()

    progress = Property(float, _get_progress, _set_progress)

    def progress_value(self) -> float:
        """返回当前浮动进度，0 为静置、1 为浮起。"""
        return self._progress

    @property
    def is_floated(self) -> bool:
        """返回当前目标是否为浮起状态。"""
        return self._floated

    @property
    def is_animating(self) -> bool:
        """返回标签过渡是否正在运行。"""
        return (
            self._animation is not None
            and self._animation.state() == QPropertyAnimation.State.Running
        )

    def float_up(self):
        """将标签过渡到浮起状态。"""
        if self._floated and not self.is_animating:
            return
        self._floated = True
        self._anim.stop()
        self._anim.setStartValue(self._progress)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def fall_down(self):
        """将标签过渡到回落状态。"""
        if not self._floated and not self.is_animating:
            return
        self._floated = False
        self._anim.stop()
        self._anim.setStartValue(self._progress)
        self._anim.setEndValue(0.0)
        self._anim.start()

    def set_state(self, floated: bool, animate: bool = True):
        """设置标签的目标状态。

        Args:
            floated: 是否浮起。
            animate: 是否播放过渡。
        """
        if animate:
            if floated:
                self.float_up()
            else:
                self.fall_down()
        else:
            if self._animation is not None:
                self._animation.stop()
            self._floated = floated
            self._progress = 1.0 if floated else 0.0
            self._emit_progress()
