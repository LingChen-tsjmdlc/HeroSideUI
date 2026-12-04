"""管理单层菜单的布局、高亮与区域控件焦点。"""

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLayout, QVBoxLayout, QWidget

from ...themes import LISTBOX_SIZES
from ._data import level_items


class MenuView(QWidget):
    """承载单层菜单并维护导航焦点。"""

    def __init__(self, window):
        # 在最终滚动视口内创建视图，再接管菜单项。
        """在菜单窗口的滚动视口内创建视图。

        Args:
            window: 持有该视图的菜单窗口。
        """
        super().__init__(window.scroll.viewport())
        self.window_owner = window
        self.entries = []
        self.focus_key = None
        self._ensuring_focus = False
        self.horizontal = (
            window.parent_item is None and window.chain.owner()._orientation == "horizontal"
        )
        self._layout = QHBoxLayout(self) if self.horizontal else QVBoxLayout(self)
        self._layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        if self.horizontal:
            self._layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def set_entries(self, entries):
        """替换本层视图中的菜单节点。

        Args:
            entries: 菜单项或分组序列。
        """
        while self._layout.count():
            self._layout.takeAt(0)
        self.entries = list(entries)
        for entry in self.entries:
            self._layout.addWidget(entry)
            entry.show()

    def configure(self, size):
        """按尺寸档位同步列表边距和间距。

        Args:
            size: 菜单尺寸档位。
        """
        cfg = LISTBOX_SIZES[size]
        pad = cfg["list_padding"]
        self._layout.setContentsMargins(pad, pad, pad, pad)
        self._layout.setSpacing(cfg["list_gap"])
        self.updateGeometry()

    def items(self):
        """读取本层菜单项。

        Returns:
            包含分组内菜单项的列表，不递归展开子菜单。
        """
        return level_items(self.entries)

    def enabled_items(self):
        """筛选本层可用且未隐藏的菜单项。

        Returns:
            可参与导航的菜单项列表。
        """
        return [item for item in self.items() if item.isEnabled() and not item.isHidden()]

    def focus_item(self):
        """读取本层当前有效的导航焦点项。

        Returns:
            对应菜单项；不存在或已失效时返回 None。
        """
        return next((item for item in self.enabled_items() if item.key() == self.focus_key), None)

    def set_focus_item(self, item, *, keyboard=False, ensure=True):
        """更新导航焦点并按需滚动到可见位置。

        Args:
            item: 目标菜单项；None 表示清除高亮。
            keyboard: 是否接管键盘焦点。
            ensure: 是否将目标项滚动到可见区域。
        """
        self.focus_key = item.key() if item is not None else None
        for row in self.items():
            row.set_highlighted(row is item)
        if keyboard and not self.window_owner.chain.passive:
            self.window_owner.activateWindow()
            self.setFocus(Qt.FocusReason.PopupFocusReason)
        if item is not None and ensure:
            scroll = self.window_owner.scroll
            center = item.mapTo(self, QPoint(item.width() // 2, item.height() // 2))
            self._ensuring_focus = True
            try:
                if self.horizontal:
                    scroll.ensureVisible(
                        center.x(), scroll.verticalScrollBar().value(), item.width() // 2, 0
                    )
                else:
                    scroll.ensureVisible(
                        scroll.horizontalScrollBar().value(), center.y(), 0, item.height() // 2
                    )
            finally:
                self._ensuring_focus = False

    def move_focus(self, delta):
        """在可用菜单项之间循环移动焦点。

        Args:
            delta: 移动步数，正数向后、负数向前。
        """
        items = self.enabled_items()
        if items:
            current = self.focus_item()
            index = items.index(current) if current in items else (-1 if delta > 0 else 0)
            self.set_focus_item(items[(index + delta) % len(items)], keyboard=True)

    def tab(self, forward=True):
        """在本层可聚焦区域控件之间切换焦点。

        Args:
            forward: 是否正向切换。

        Returns:
            允许菜单接管焦点并处理切换时返回 True。
        """
        if self.window_owner.chain.passive:
            return False
        self.window_owner.chain.cancel_pending()
        controls = [
            widget
            for widget in self.findChildren(QWidget)
            if widget.isVisible()
            and widget.isEnabled()
            and widget.focusPolicy() & Qt.FocusPolicy.TabFocus
        ]
        if controls:
            current = QApplication.focusWidget()
            step = 1 if forward else -1
            index = controls.index(current) if current in controls else (-1 if forward else 0)
            controls[(index + step) % len(controls)].setFocus(Qt.FocusReason.TabFocusReason)
        else:
            self.setFocus(Qt.FocusReason.TabFocusReason)
        # 清除区域控件接管焦点时产生的悬停展开任务。
        self.window_owner.chain.cancel_pending()
        return True

    def focusNextPrevChild(self, next):
        """将 Qt 焦点遍历交给本层区域控件。

        Args:
            next: 是否向后切换焦点。

        Returns:
            是否已处理焦点切换。
        """
        return self.tab(next)

    def keyPressEvent(self, event):
        """将菜单导航按键交给菜单链处理。

        Args:
            event: Qt 键盘按下事件。
        """
        if not self.window_owner.chain.handle_key(self.window_owner, event):
            super().keyPressEvent(event)

    def content_size(self):
        """计算可见节点的自然内容尺寸。

        Returns:
            包含列表边距与节点间距的建议尺寸。
        """
        m = self._layout.contentsMargins()
        entries = [entry for entry in self.entries if not entry.isHidden()]
        spacing = max(0, len(entries) - 1) * self._layout.spacing()
        sizes = [entry.sizeHint() for entry in entries]
        if self.horizontal:
            width = sum(max(1, size.width()) for size in sizes) + spacing
            height = max((size.height() for size in sizes), default=0)
        else:
            width = max((size.width() for size in sizes), default=0)
            height = sum(max(1, size.height()) for size in sizes) + spacing
        return QSize(width + m.left() + m.right(), height + m.top() + m.bottom())

    def sizeHint(self):
        """读取视图的自然建议尺寸。

        Returns:
            可见内容的建议尺寸。
        """
        return self.content_size()

    def minimumSizeHint(self):
        """允许视图按窗口可用区域压缩。

        Returns:
            宽高均为 0 的最小建议尺寸。
        """
        return QSize(0, 0)
