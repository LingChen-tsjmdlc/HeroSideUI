"""分配音频播放器各行宽度及独立滚动视口。"""

import math
from collections.abc import Sequence

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtWidgets import (
    QBoxLayout,
    QHBoxLayout,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ...core import SmoothScroll, ThemeProvider


def stretch_factors(weights: Sequence[float]) -> tuple[int, int, int]:
    """将比例换算成 Qt 布局可用的整数权重。

    Args:
        weights: 三项正的有限权重，按左、中、右排列。

    Returns:
        可用于 QBoxLayout 的三项整数。

    Raises:
        ValueError: 不是三项正的有限权重。
    """
    if len(weights) != 3 or any(
        isinstance(value, bool) or not math.isfinite(value) or value <= 0 for value in weights
    ):
        raise ValueError("分区宽度必须传入三个正的有限权重")
    maximum = max(weights)
    left, center, right = (max(1, round(value / maximum * 1_000_000)) for value in weights)
    return left, center, right


class _SlotViewport(QScrollArea):
    """在分配到的宽度内显示一个独立可滚动的分区。"""

    def __init__(
        self,
        alignment: Qt.AlignmentFlag,
        theme: str,
        *,
        stacked: bool = False,
        fit_content: bool = False,
        spacing: int = 6,
        parent: QWidget | None = None,
    ):
        """配置透明视口和内容对齐。

        Args:
            alignment: 内容靠左、居中或靠右。
            theme: 主题模式。
            stacked: 是否将追加控件和内置控件上下排列。
            fit_content: 是否按内容建议宽度，供时间轴两侧使用。
            spacing: 视口内控件的逻辑像素间距。
            parent: 最终插槽宿主。
        """
        super().__init__(parent)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._content = QWidget()
        QHBoxLayout(self._content)
        self._content.layout().setContentsMargins(0, 0, 0, 0)
        self.setWidget(self._content)
        for widget in (self.viewport(), self._content):
            widget.setAutoFillBackground(False)
            widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.set_theme(theme)
        # 此区域在滚动边缘交回滚轮，避免接管外层页面的纵向滚动。
        SmoothScroll.opt_out(self)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._fit_content = fit_content
        policy = QSizePolicy.Policy.Maximum if fit_content else QSizePolicy.Policy.Ignored
        self.setSizePolicy(policy, QSizePolicy.Policy.Fixed)
        layout = self.content().layout()
        if stacked:
            layout.setDirection(QBoxLayout.Direction.TopToBottom)
        layout.setAlignment(alignment | Qt.AlignmentFlag.AlignVCenter)
        layout.setSpacing(spacing)
        self.content().installEventFilter(self)
        self.horizontalScrollBar().setSingleStep(16)

    def content(self) -> QWidget:
        """返回用于装配内置和自定义控件的内容区。

        Returns:
            稳定的插槽内容控件。
        """
        return self._content

    def layout(self):
        """返回插槽内容布局。

        Returns:
            内容区的 QBoxLayout。
        """
        return self._content.layout()

    def add_widget(self, widget: QWidget) -> None:
        """把控件追加到内容区。

        Args:
            widget: 需要装配的控件。
        """
        self.layout().addWidget(widget)

    def insert_widget(self, index: int, widget: QWidget) -> None:
        """按指定位置插入内容。

        Args:
            index: 插入位置。
            widget: 需要装配的控件。
        """
        self.layout().insertWidget(index, widget)

    def set_theme(self, theme: str) -> None:
        """同步透明插槽的主题登记。

        Args:
            theme: auto、light 或 dark。
        """
        if theme == "auto":
            ThemeProvider.instance().register(self)
        else:
            provider = ThemeProvider.peek()
            if provider is not None:
                provider.unregister(self)

    def _apply_provider_theme(self, theme: str) -> None:
        """透明插槽继承宿主背景，内容控件各自响应主题。

        Args:
            theme: 当前有效主题。
        """

    def sizeHint(self) -> QSize:
        """按当前分区布局给出建议尺寸。

        Returns:
            内容所需的高度和适用的建议宽度。
        """
        size = self.content().layout().sizeHint()
        return size if self._fit_content else QSize(0, size.height())

    def minimumSizeHint(self) -> QSize:
        """允许父布局把视口缩到比内容更窄。

        Returns:
            不限制分区的最小宽度。
        """
        return QSize(0, self.sizeHint().height())

    def set_extra(self, widget: QWidget | None, previous: QWidget | None, *, prepend: bool):
        """从视口中摘出旧控件，再放入新控件。

        Args:
            widget: 新控件，None 表示移除。
            previous: 原自定义控件。
            prepend: 是否放在已有内容之前。
        """
        if previous is not None:
            self.layout().removeWidget(previous)
            previous.hide()
            previous.setParent(None)
        if widget is not None:
            if prepend:
                self.insert_widget(0, widget)
            else:
                self.add_widget(widget)
            widget.show()

    def eventFilter(self, obj, event):
        """在调用方更新插槽布局时刷新滚动范围。

        Args:
            obj: 事件目标。
            event: Qt 事件。

        Returns:
            继承的过滤器处理结果。
        """
        if obj is self.content() and event.type() == QEvent.Type.LayoutRequest:
            self._sync_content_size()
        return super().eventFilter(obj, event)

    def _sync_content_size(self):
        """按子控件的可用尺寸扩展滚动内容。"""
        content = self.content()
        width = content.layout().sizeHint().width()
        if content.minimumWidth() != width:
            content.setMinimumWidth(width)
        self.updateGeometry()

    def wheelEvent(self, event):
        """将指针所在分区的滚轮转换成横向位移。

        Args:
            event: 滚轮或触控板事件。
        """
        bar = self.horizontalScrollBar()
        pixels, angles = event.pixelDelta(), event.angleDelta()
        delta = pixels.x() or pixels.y() or round((angles.x() or angles.y()) * 48 / 120)
        target = max(bar.minimum(), min(bar.maximum(), bar.value() - delta))
        if target != bar.value() and not event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            bar.setValue(target)
            event.accept()
        else:
            event.ignore()


class SlotRow(QWidget):
    """按权重分配左、中、右三个滚动区域。"""

    def __init__(
        self,
        weights: Sequence[float],
        *,
        theme: str,
        stack_left: bool = False,
        trailing: QWidget | None = None,
        spacing: int = 6,
        parent: QWidget | None = None,
    ):
        """创建整行的三个同高区域。

        Args:
            weights: 左中右的分配权重。
            theme: 主题模式。
            stack_left: 是否在顶部左侧纵向堆叠来源信息和追加内容。
            trailing: 放在右侧滚动区域之外的固定控件。
            spacing: 各分区内部的控件间距。
            parent: Qt 父控件。
        """
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.areas = tuple(
            _SlotViewport(
                alignment, theme, stacked=stack_left and index == 0, spacing=spacing, parent=self
            )
            for index, alignment in enumerate(
                (
                    Qt.AlignmentFlag.AlignLeft,
                    Qt.AlignmentFlag.AlignHCenter,
                    Qt.AlignmentFlag.AlignRight,
                )
            )
        )
        self._trailing = trailing
        for area in self.areas[:2]:
            layout.addWidget(area)
        right = self.areas[2]
        if trailing is None:
            layout.addWidget(right)
        else:
            group = QWidget()
            group_layout = QHBoxLayout(group)
            group_layout.setContentsMargins(0, 0, 0, 0)
            group_layout.setSpacing(right.content().layout().spacing())
            group_layout.addWidget(right, 1)
            group_layout.addWidget(trailing, alignment=Qt.AlignmentFlag.AlignRight)
            right.hide()
            layout.addWidget(group)
        self.set_weights(weights)

    def set_weights(self, weights: Sequence[float]):
        """更新整行的三个宽度权重。

        Args:
            weights: 左中右的分配权重。
        """
        for index, factor in enumerate(stretch_factors(weights)):
            self.layout().setStretch(index, factor)

    def add_builtin(self, index: int, widget: QWidget):
        """插入一个内置控件。

        Args:
            index: 0 为左，1 为中，2 为右。
            widget: 内置控件。
        """
        self.areas[index].add_widget(widget)

    def set_extra(self, index: int, widget: QWidget | None, previous: QWidget | None):
        """追加或更换指定区域的自定义控件。

        Args:
            index: 左中右区域索引。
            widget: 新控件，None 表示移除。
            previous: 原自定义控件。
        """
        area = self.areas[index]
        prepend = index == 2 or area.layout().direction() == QBoxLayout.Direction.TopToBottom
        area.set_extra(widget, previous, prepend=prepend)
        if index == 2 and self._trailing is not None:
            area.setVisible(widget is not None)


class TimelineRow(QWidget):
    """为时间轴保留伸缩空间，并在两侧按需显示自定义分区。"""

    def __init__(self, timeline: QWidget, *, theme: str):
        """设置时间轴和左右两个可滚动的插槽区。

        Args:
            timeline: 内置进度条与时间标签的容器。
            theme: 插槽区的主题模式。
        """
        super().__init__()
        self.areas = (
            _SlotViewport(Qt.AlignmentFlag.AlignLeft, theme, fit_content=True, parent=self),
            _SlotViewport(Qt.AlignmentFlag.AlignRight, theme, fit_content=True, parent=self),
        )
        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.addWidget(timeline)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(self.areas[0])
        layout.addWidget(center, 1)
        layout.addWidget(self.areas[1])
        for area in self.areas:
            area.hide()

    def set_extra(self, index: int, widget: QWidget | None, previous: QWidget | None):
        """更新侧边插槽，空插槽不占宽度。

        Args:
            index: 0 为左侧，1 为右侧。
            widget: 新控件，None 表示移除。
            previous: 原自定义控件。
        """
        area = self.areas[index]
        area.set_extra(widget, previous, prepend=False)
        area.setVisible(widget is not None)

    def resizeEvent(self, event):
        """限制单侧插槽宽度，超宽内容由该侧自己滚动。

        Args:
            event: Qt 尺寸变化事件。
        """
        super().resizeEvent(event)
        for area in self.areas:
            area.setMaximumWidth(event.size().width() // 3)
