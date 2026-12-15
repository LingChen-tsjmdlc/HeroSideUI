"""为长纯文本列表保留逻辑项身份，并限制可见区布局和绘制。"""

from bisect import bisect_right
from weakref import ref

from PySide6.QtCore import QEvent, QObject, QPoint, Qt, QTimer
from PySide6.QtWidgets import QAbstractScrollArea, QWidget

from .item import ListboxItem


class VirtualListboxItem(ListboxItem):
    """记录纯数据项的显隐请求，包括当前处于视口外的项。"""

    def setVisible(self, visible):
        """同步调用方的显隐意图，再应用 Qt 可见性。

        Args:
            visible: 调用方请求的显隐状态。
        """
        virtual = getattr(self, "_listbox_virtual", None)
        if virtual is not None and virtual.active and not virtual.updating:
            if visible:
                virtual.hidden.discard(self)
            else:
                virtual.hidden.add(self)
            virtual.invalidate()
        super().setVisible(visible)

    def show(self):
        """恢复该项的逻辑可见状态。"""
        self.setVisible(True)

    def hide(self):
        """隐藏该项，即使当前项已在视口外。"""
        self.setVisible(False)


class ListboxVirtual(QObject):
    """保留公开真实项，滚动时只挂接视口及缓冲区条目。"""

    def __init__(self, owner):
        """安装列表生命周期观察器。

        Args:
            owner: 管理条目与布局的 Listbox。
        """
        super().__init__(owner)
        self._owner = ref(owner)
        self.area = None
        self.active = False
        self.updating = False
        self.offsets = None
        self.rows = []
        self.indices = {}
        self.heights = []
        self.hidden = set()
        self.mounted = set()
        self.window = None
        self.supported = None
        self.groups = []
        self.visible_groups = set()
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.sync)
        owner.installEventFilter(self)
        owner._list.installEventFilter(self)
        owner.destroyed.connect(self._detach)

    def _detach(self):
        """列表销毁时解除外部视口和条目的事件回调。"""
        from shiboken6 import isValid

        self.timer.stop()
        if self.area is not None and isValid(self.area):
            self.area.viewport().removeEventFilter(self)
            self.area.verticalScrollBar().valueChanged.disconnect(self.sync)
        owner = self.owner
        for item in owner._items if owner is not None else self.rows:
            if isValid(item):
                item.removeEventFilter(self)
        self.area = None

    @property
    def owner(self):
        """读取由 Qt 管理生命周期的列表容器。"""
        return self._owner()

    def invalidate(self):
        """安排下一轮重新测量逻辑高度并同步可见条目。"""
        self.offsets = None
        self.supported = None
        self.window = None
        self.timer.start(0)

    def observe(self, item):
        """记录新加入项的显隐及几何变化。

        Args:
            item: 新列表项。
        """
        item.installEventFilter(self)
        if isinstance(item, VirtualListboxItem):
            item._listbox_virtual = self
        if self.active:
            self.updating = True
            try:
                self.owner._list_v.removeWidget(item)
                item.hide()
            finally:
                self.updating = False
        self.invalidate()

    def restore(self):
        """恢复普通布局，准备插入分组、自定义项或替换数据。"""
        if not self.active:
            self.hidden.clear()
            return
        self.updating = True
        try:
            focus = next((item for item in self.mounted if item.hasFocus()), None)
            self.owner._list.setMinimumHeight(0)
            for item in self.owner._items:
                item.setParent(self.owner._list)
                self.owner._list_v.insertWidget(self.owner._list_v.count() - 2, item)
                item.setVisible(item not in self.hidden)
            if focus is not None and focus not in self.hidden:
                focus.setFocus(Qt.FocusReason.OtherFocusReason)
            for group in self.groups:
                group.hide()
                group.deleteLater()
            self.groups.clear()
            self.visible_groups.clear()
            self.active = False
            self.mounted.clear()
            self.offsets = None
        finally:
            self.updating = False

    def sync(self, _value=None):
        """同步视口行，并按内容高度保持滚动范围。

        Args:
            _value: 滚动条值通知，实际位置从视口读取。
        """
        if self.updating:
            return
        owner = self.owner
        if owner is None:
            return
        ancestor = owner.parentWidget()
        while ancestor is not None and not isinstance(ancestor, QAbstractScrollArea):
            ancestor = ancestor.parentWidget()
        if ancestor is not self.area:
            from shiboken6 import isValid

            if self.area is not None and isValid(self.area):
                self.area.verticalScrollBar().valueChanged.disconnect(self.sync)
                self.area.viewport().removeEventFilter(self)
            self.area = ancestor
            self.supported = None
            if ancestor is not None:
                ancestor.verticalScrollBar().valueChanged.connect(self.sync)
                ancestor.viewport().installEventFilter(self)
        if self.supported is None:
            self.supported = (
                self.area is not None
                and len(owner._items) >= 300
                and not owner._sections
                and owner.graphicsEffect() is None
                and all(
                    isinstance(item, VirtualListboxItem)
                    and item._h is None
                    and item.graphicsEffect() is None
                    for item in owner._items
                )
            )
        if not self.supported:
            self.restore()
            return
        self.updating = True
        try:
            if not self.active:
                self.hidden = {item for item in owner._items if item.isHidden()}
                items = set(owner._items)
                for index in range(owner._list_v.count() - 1, -1, -1):
                    if owner._list_v.itemAt(index).widget() in items:
                        owner._list_v.takeAt(index)
                self.active = True
            if self.offsets is None:
                focus = next((item for item in self.mounted if item.hasFocus()), None)
                self.rows = [item for item in owner._items if item not in self.hidden]
                self.indices = {item: index for index, item in enumerate(self.rows)}
                self.heights = [
                    max(item.minimumHeight(), min(item.maximumHeight(), item.sizeHint().height()))
                    for item in self.rows
                ]
                self.offsets = [0]
                gap = owner._list_v.spacing()
                for height in self.heights:
                    self.offsets.append(self.offsets[-1] + height + gap)
                for item in self.hidden:
                    item.hide()
                    item.setParent(owner._list)
                count = (len(self.rows) + 63) // 64
                while len(self.groups) < count:
                    group = QWidget(owner._list)
                    group.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
                    group.hide()
                    self.groups.append(group)
                for index, item in enumerate(self.rows):
                    group = self.groups[index // 64]
                    if item.parentWidget() is not group:
                        visible = item in self.mounted
                        item.setParent(group)
                        item.setVisible(visible)
                        if item is focus:
                            item.setFocus(Qt.FocusReason.OtherFocusReason)
                for group in self.groups[count:]:
                    group.hide()
                    self.visible_groups.discard(group)
                    group.deleteLater()
                del self.groups[count:]
                owner._list.setMinimumHeight(max(0, self.offsets[-1] - gap))
                owner._list.updateGeometry()
                owner._outer.activate()
                owner.updateGeometry()
                self.window = None
                if not self.mounted:
                    for item in owner._items:
                        item.hide()
            viewport = self.area.viewport()
            top = owner._list.mapFromGlobal(viewport.mapToGlobal(QPoint())).y()
            first = max(0, bisect_right(self.offsets, top) - 5)
            last = min(len(self.rows), bisect_right(self.offsets, top + viewport.height()) + 4)
            window = (first, last, owner._list.width())
            if window == self.window:
                return
            self.window = window
            visible = set(self.rows[first:last])
            focus = next((item for item in self.mounted if item.hasFocus()), None)
            if focus in self.indices:
                visible.add(focus)
            for item in self.mounted - visible:
                item.hide()
            groups = {self.groups[self.indices[item] // 64] for item in visible}
            for group in self.visible_groups - groups:
                group.hide()
            for group in groups:
                index = self.groups.index(group) * 64
                last_index = min(len(self.rows), index + 64)
                group.setGeometry(
                    0,
                    self.offsets[index],
                    owner._list.width(),
                    self.offsets[last_index] - self.offsets[index],
                )
                if group not in self.visible_groups:
                    group.show()
            for item in visible:
                index = self.indices[item]
                item.setGeometry(
                    0,
                    self.offsets[index] - self.offsets[(index // 64) * 64],
                    owner._list.width(),
                    self.heights[index],
                )
                if item not in self.mounted:
                    item.show()
            self.visible_groups = groups
            self.mounted = visible
        finally:
            self.updating = False

    def ensure(self, item):
        """先滚动到逻辑项，再物化该项用于键盘焦点。

        Args:
            item: 目标真实项。
        """
        self.sync()
        if not self.active or item not in self.indices:
            return
        index = self.indices[item]
        bar = self.area.verticalScrollBar()
        top = self.owner._list.mapTo(self.area.widget(), QPoint()).y() + self.offsets[index]
        bottom = top + self.heights[index]
        bar.setValue(min(top, max(bar.value(), bottom - self.area.viewport().height())))
        self.sync()

    def eventFilter(self, obj, event):
        """在尺寸、数据和显隐发生变化后同步虚拟行。

        Args:
            obj: 事件来源控件。
            event: Qt 事件。

        Returns:
            False，允许原事件继续执行。
        """
        if self.updating:
            return False
        kind = event.type()
        if kind not in (
            QEvent.Type.Show,
            QEvent.Type.Hide,
            QEvent.Type.Resize,
            QEvent.Type.ParentChange,
            QEvent.Type.Polish,
            QEvent.Type.LayoutRequest,
            QEvent.Type.FontChange,
            QEvent.Type.StyleChange,
        ):
            return False
        owner = self.owner
        if owner is None:
            return False
        if (
            obj is owner
            or obj is owner._list
            or (self.area is not None and obj is self.area.viewport())
        ):
            if (obj is owner and kind in (QEvent.Type.ParentChange, QEvent.Type.Polish)) or (
                kind == QEvent.Type.Resize and self.active
            ):
                self.sync()
            if kind in (
                QEvent.Type.Show,
                QEvent.Type.Resize,
                QEvent.Type.ParentChange,
                QEvent.Type.LayoutRequest,
            ):
                self.timer.start(0)
        elif kind == QEvent.Type.Resize:
            index = self.indices.get(obj)
            if event.size().height() != event.oldSize().height() and (
                index is None
                or max(obj.minimumHeight(), min(obj.maximumHeight(), obj.sizeHint().height()))
                != self.heights[index]
            ):
                self.invalidate()
        elif kind in (
            QEvent.Type.LayoutRequest,
            QEvent.Type.FontChange,
            QEvent.Type.StyleChange,
        ):
            self.invalidate()
        elif kind in (QEvent.Type.Hide, QEvent.Type.Show) and self.active:
            if isinstance(obj, VirtualListboxItem):
                return False
            if kind == QEvent.Type.Hide:
                self.hidden.add(obj)
            else:
                self.hidden.discard(obj)
            self.invalidate()
        return False
