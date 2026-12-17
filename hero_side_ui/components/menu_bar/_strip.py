"""布局菜单分类按钮和窄窗口的溢出入口。"""

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtWidgets import QSizePolicy, QWidget

from ...themes import BUTTON_SIZES
from ..button import Button

_MENU_PADDING = {"sm": (6, 2), "md": (9, 3), "lg": (12, 4)}


class MenuButton(Button):
    """保留 Button 外观，并在菜单打开时保持高亮。"""

    hovered = Signal()
    _active = False
    _height_cap = None

    def preferred_height(self):
        """计算未被标题栏压缩时的按钮高度。

        Returns:
            含上下留白的理想高度。
        """
        size = BUTTON_SIZES[self._size]
        text_height = max(int(size["height"].removesuffix("px")), self.fontMetrics().height())
        return text_height + 2 * _MENU_PADDING[self._size][1]

    def sizeHint(self):
        """按标题文字的实际宽度计算按钮尺寸。

        Returns:
            带菜单内边距的自然尺寸。
        """
        text_width = (
            self.fontMetrics().size(Qt.TextFlag.TextShowMnemonic.value, self.text()).width()
        )
        return QSize(text_width + 2 * _MENU_PADDING[self._size][0], self.preferred_height())

    def set_height_limit(self, height):
        """当标题栏较矮时压缩按钮自身的垂直留白。

        Args:
            height: 当前可用高度。
        """
        cap = height if height < self.preferred_height() else None
        if self._height_cap != cap:
            self._height_cap = cap
            self._apply_styles()

    def _build_qss(self):
        """在 Button 样式上施加垂直限制。

        Returns:
            包含当前栏高约束的按钮样式。
        """
        horizontal, vertical = _MENU_PADDING[self._size]
        if self._height_cap is not None:
            vertical = min(vertical, max(0, (self._height_cap - self.fontMetrics().height()) // 2))
        # 栏高与文字宽度由分类区布局决定，去掉通用按钮的最小尺寸。
        return (
            super()._build_qss()
            + f"""
        QPushButton {{
            min-width: 0;
            min-height: 0;
            padding: {vertical}px {horizontal}px;
        }}
        """
        )

    def set_active(self, active):
        """同步分类的展开外观。

        Args:
            active: 菜单当前是否展开。
        """
        if self._active != active:
            self._active = active
            self._apply_styles()

    def _get_variant_styles(self, colors):
        """沿用 flat 变体的悬停状态表达展开。

        Args:
            colors: 当前语义色阶。

        Returns:
            普通、悬停和禁用状态的样式。
        """
        normal, hover, disabled = super()._get_variant_styles(colors)
        transparent = "background-color: transparent;"
        return (hover if self._active else normal + transparent), hover, disabled + transparent

    def enterEvent(self, event):
        """在指针进入按钮后通知菜单栏。

        Args:
            event: Qt 指针进入事件。
        """
        super().enterEvent(event)
        self.hovered.emit()


class MenuStrip(QWidget):
    """保留能完整显示的分类并把其余分类放进溢出菜单。"""

    overflow_changed = Signal()
    _gap = 2

    def __init__(self, overflow, parent):
        """创建分类区。

        Args:
            overflow: 打开溢出列表的按钮。
            parent: 菜单栏控件。
        """
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.overflow = overflow
        overflow.setParent(self)
        overflow.hide()
        self.buttons = {}
        self.hidden_keys = ()

    def set_buttons(self, buttons):
        """替换分类区按钮并更新尺寸提示。

        Args:
            buttons: 保持分类顺序的键与按钮映射。
        """
        self.buttons = buttons
        self.updateGeometry()
        self._reflow()

    def sizeHint(self):
        """计算完整分类区的自然尺寸。

        Returns:
            全部分类按钮及间距所需的尺寸。
        """
        sizes = [button.sizeHint() for button in self.buttons.values()]
        return QSize(
            sum(size.width() for size in sizes) + max(0, len(sizes) - 1) * self._gap,
            max((button.preferred_height() for button in self.buttons.values()), default=0),
        )

    def minimumSizeHint(self):
        """允许压缩到只显示溢出按钮。

        Returns:
            保留溢出入口所需的最小宽度。
        """
        return QSize(self.overflow.sizeHint().width() if self.buttons else 0, 0)

    def resizeEvent(self, event):
        """在可用尺寸改变时重新安排分类。

        Args:
            event: Qt 尺寸变更事件。
        """
        super().resizeEvent(event)
        self._reflow()

    def event(self, event):
        """在子控件的字体和尺寸提示变化时重新布局。

        Args:
            event: Qt 控件事件。

        Returns:
            Qt 事件处理结果。
        """
        handled = super().event(event)
        if event.type() == QEvent.Type.LayoutRequest and hasattr(self, "buttons"):
            self.updateGeometry()
            self._reflow()
        return handled

    def anchor(self, key):
        """取得分类菜单的实际定位按钮。

        Args:
            key: 分类键。

        Returns:
            可见的分类按钮或溢出按钮。
        """
        return self.overflow if key in self.hidden_keys else self.buttons[key]

    def _reflow(self):
        """从左到右放入完整按钮，并预留溢出入口。"""
        reserve = self.overflow.sizeHint().width() + self._gap
        widths = {key: button.sizeHint().width() for key, button in self.buttons.items()}
        full_width = sum(widths.values()) + max(0, len(widths) - 1) * self._gap
        usable = self.width() - (reserve if full_width > self.width() else 0)
        x = 0
        hidden = []
        for key, button in self.buttons.items():
            width = widths[key]
            if hidden or x + width > usable:
                hidden.append(key)
                button.hide()
            else:
                self._place(button, x, width)
                x += width + self._gap
        if hidden:
            self._place(self.overflow, x, min(self.overflow.sizeHint().width(), self.width() - x))
        else:
            self.overflow.hide()
        if tuple(hidden) != self.hidden_keys:
            self.hidden_keys = tuple(hidden)
            self.overflow_changed.emit()

    def _place(self, button, x, width):
        """把按钮垂直居中并限制到可用栏高。

        Args:
            button: 待定位的按钮。
            x: 相对分类区的横坐标。
            width: 按钮可用宽度。
        """
        height = min(button.preferred_height(), self.height())
        button.set_height_limit(height)
        button.setGeometry(x, (self.height() - height) // 2, width, height)
        button.show()
