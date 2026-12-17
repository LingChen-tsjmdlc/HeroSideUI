"""提供内容高度与透明度联动的折叠效果。"""

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QPropertyAnimation,
    Signal,
)
from PySide6.QtWidgets import QGraphicsOpacityEffect, QWidget

from ._transition import SharedPropertyAnimation


class CollapseAnimation(QObject):
    """协调内容高度与透明度的展开和收起。

    Attributes:
        finished: 过渡结束时发出目标展开状态的信号。
    """

    finished = Signal(bool)
    COLLAPSE_DURATION_MS = 400

    def __init__(
        self,
        content: QWidget,
        wrapper: QWidget,
        expanded: bool = False,
        parent: QObject | None = None,
        *,
        fade: bool = True,
    ):
        """初始化折叠效果。

        Args:
            content: 提供自然高度的内容控件。
            wrapper: 接受高度限制的裁剪容器。
            expanded: 初始是否展开。
            parent: Qt 父对象。
            fade: 是否同时改变透明度。嵌套容器可只过渡高度。
        """
        super().__init__(parent)
        self._content = content
        self._wrapper = wrapper
        self._expanded = expanded
        self._cached_height = 0
        self._measured_width = None
        content.installEventFilter(self)

        self._opacity_effect = QGraphicsOpacityEffect(content) if fade else None
        if self._opacity_effect is not None:
            content.setGraphicsEffect(self._opacity_effect)

        self._height_anim = SharedPropertyAnimation(wrapper, b"maximumHeight")
        self._height_anim.finished.connect(self._on_height_finished)

        self._opacity_anim = (
            SharedPropertyAnimation(self._opacity_effect, b"opacity") if fade else None
        )

        self._apply_limit()

    @property
    def is_expanded(self) -> bool:
        """返回当前目标是否为展开状态。"""
        return self._expanded

    @property
    def is_animating(self) -> bool:
        """返回高度或透明度过渡是否仍在运行。"""
        return self._height_anim.state() == QPropertyAnimation.State.Running or (
            self._opacity_anim is not None
            and self._opacity_anim.state() == QPropertyAnimation.State.Running
        )

    def set_expanded_immediately(self, expanded: bool):
        """停止当前过渡并直接应用目标状态。

        Args:
            expanded: 目标展开状态。
        """
        self._height_anim.stop()
        if self._opacity_anim is not None:
            self._opacity_anim.stop()
        self._expanded = expanded
        self._settle()

    def expand(self):
        """从当前状态展开内容。"""
        if self._expanded and not self.is_animating:
            return

        self._height_anim.stop()
        if self._opacity_anim is not None:
            self._opacity_anim.stop()
        self._expanded = True

        # 锁定内容区宽度，防止动画期间文字重排抖动
        if self._content.minimumWidth() != self._wrapper.width() or (
            self._content.maximumWidth() != self._wrapper.width()
        ):
            self._content.setFixedWidth(self._wrapper.width())

        old_max = self._wrapper.maximumHeight()
        layout = self._content.layout()
        if layout is not None and layout.activate():
            self._measured_width = None
        if self._measured_width != self._wrapper.width():
            self._wrapper.setMaximumHeight(16777215)
            self._content.adjustSize()
            self._cached_height = self._content.sizeHint().height()
            if self._cached_height <= 0:
                self._cached_height = 100
            self._measured_width = self._wrapper.width()
            self._wrapper.setMaximumHeight(old_max)
        target_height = self._cached_height

        self._height_anim.setStartValue(old_max)
        self._height_anim.setEndValue(target_height)
        self._height_anim.setDuration(450)
        self._height_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._height_anim.start()

        if self._opacity_anim is not None:
            self._opacity_anim.setStartValue(self._opacity_effect.opacity())
            self._opacity_anim.setEndValue(1.0)
            self._opacity_anim.setDuration(350)
            self._opacity_anim.setEasingCurve(QEasingCurve.Type.OutQuad)
            self._opacity_anim.start()

    def collapse(self):
        """从当前状态收起内容。"""
        if not self._expanded and not self.is_animating:
            return

        self._height_anim.stop()
        if self._opacity_anim is not None:
            self._opacity_anim.stop()
        self._expanded = False

        if self._content.minimumWidth() != self._wrapper.width() or (
            self._content.maximumWidth() != self._wrapper.width()
        ):
            self._content.setFixedWidth(self._wrapper.width())

        current_height = min(self._wrapper.height(), self._wrapper.maximumHeight())
        self._height_anim.setStartValue(current_height)
        self._height_anim.setEndValue(0)
        self._height_anim.setDuration(self.COLLAPSE_DURATION_MS)
        self._height_anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._height_anim.start()

        if self._opacity_anim is not None:
            self._opacity_anim.setStartValue(self._opacity_effect.opacity())
            self._opacity_anim.setEndValue(0.0)
            self._opacity_anim.setDuration(250)
            self._opacity_anim.setEasingCurve(QEasingCurve.Type.InQuad)
            self._opacity_anim.start()

    def toggle(self):
        """切换目标展开状态。"""
        if self._expanded:
            self.collapse()
        else:
            self.expand()

    def eventFilter(self, obj, event):
        """在内容、字体或宽度变化时使自然高度测量失效。

        Args:
            obj: 事件来源对象。
            event: 内容控件的 Qt 事件。

        Returns:
            基类事件过滤结果。
        """
        if obj is self._content and event.type() in (
            QEvent.Type.LayoutRequest,
            QEvent.Type.FontChange,
            QEvent.Type.StyleChange,
            QEvent.Type.ChildAdded,
            QEvent.Type.ChildRemoved,
        ):
            self._measured_width = None
        return super().eventFilter(obj, event)

    def _on_height_finished(self):
        """恢复自适应尺寸并通知完成。"""
        self._settle()
        self.finished.emit(self._expanded)

    def _settle(self):
        """恢复自然宽度，应用展开或收起终态。"""
        self._content.setMinimumWidth(0)
        self._content.setMaximumWidth(16777215)
        self._apply_limit()

    def _apply_limit(self):
        """同步目标高度上限与透明度。"""
        self._wrapper.setMaximumHeight(16777215 if self._expanded else 0)
        if self._opacity_effect is not None:
            self._opacity_effect.setOpacity(float(self._expanded))
