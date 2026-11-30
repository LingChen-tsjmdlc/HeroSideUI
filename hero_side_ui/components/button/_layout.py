"""在 Qt 横向布局上折叠相邻按钮的重复描边。"""

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtWidgets import QHBoxLayout


class ButtonGroupLayout(QHBoxLayout):
    """保留 Qt 的尺寸分配，仅合并相邻按钮重合的描边。"""

    def _visible_items(self):
        """读取可见布局项及其与前一项重叠的边框宽度。

        Returns:
            list[tuple]: 布局项与逻辑起始侧重叠量。
        """
        result = []
        previous = None
        for index in range(self.count()):
            item = self.itemAt(index)
            if item.isEmpty():
                continue
            button = item.widget()
            overlap = (
                min(previous.border_width(), button.border_width()) if previous is not None else 0
            )
            result.append((item, overlap))
            previous = button
        return result

    def sizeHint(self) -> QSize:
        """读取折叠重复描边后的建议尺寸。

        Returns:
            QSize: Qt 建议尺寸减去重复描边宽度。
        """
        size = super().sizeHint()
        size.setWidth(max(0, size.width() - sum(overlap for _, overlap in self._visible_items())))
        return size

    def minimumSize(self) -> QSize:
        """读取折叠重复描边后的最小尺寸。

        Returns:
            QSize: 能容纳全部按钮最小尺寸的布局边界。
        """
        size = super().minimumSize()
        size.setWidth(max(0, size.width() - sum(overlap for _, overlap in self._visible_items())))
        return size

    def setGeometry(self, rect):
        """复用 Qt 分配尺寸后按顺序重叠相邻描边。

        Args:
            rect: 父控件分配的布局矩形。
        """
        items = self._visible_items()
        total = sum(overlap for _, overlap in items)
        previous = getattr(self, "_base_geometries", {})
        for item, _ in items:
            geometry = previous.get(id(item.widget()))
            if geometry is not None:
                item.setGeometry(geometry)
        area = rect.adjusted(0, 0, total, 0)
        if not any(item.expandingDirections() & Qt.Orientation.Horizontal for item, _ in items):
            area.setWidth(min(area.width(), super().sizeHint().width()))
        super().setGeometry(area)
        self._base_geometries = {}
        rtl = self.parentWidget().layoutDirection() == Qt.LayoutDirection.RightToLeft
        offset = 0
        for item, overlap in items:
            offset += overlap
            geometry = QRect(item.geometry())
            self._base_geometries[id(item.widget())] = QRect(geometry)
            geometry.translate(offset - total if rtl else -offset, 0)
            item.setGeometry(geometry)
