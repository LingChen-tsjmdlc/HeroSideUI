"""在窗口内显示菜单分类的 Alt 访问键。"""

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtWidgets import QWidget

from ..kbd import Kbd


class AccessKeyHints(QWidget):
    """在分类下方放置键帽，鼠标事件仍由原控件接收。"""

    def __init__(self, window, theme):
        """创建窗口内的提示浮层。

        Args:
            window: 菜单栏所属的顶层窗口。
            theme: 键帽沿用的菜单栏主题。
        """
        super().__init__(window)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._theme = theme
        self._anchors = {}
        self._badges = {}
        self._layout_timer = QTimer(self, singleShot=True, interval=0)
        self._layout_timer.timeout.connect(self._place)

    def set_anchors(self, anchors):
        """显示每个可见访问键对应的键帽。

        Args:
            anchors: 访问键到可见分类按钮的映射。
        """
        self._anchors = anchors
        for key in self._badges.keys() - anchors.keys():
            badge = self._badges.pop(key)
            badge.hide()
            badge.deleteLater()
        for key in anchors.keys() - self._badges.keys():
            self._badges[key] = Kbd(key, size="sm", theme=self._theme, parent=self)
        self._layout_timer.stop()
        self._place()

    def schedule_layout(self):
        """等同轮标题栏和分类区布局完成后重新定位。"""
        self._layout_timer.start()

    def _place(self):
        """将键帽对齐到分类下方，靠近窗口底部时改放上方。"""
        if not self._anchors:
            self.hide()
            return
        window = self.parentWidget()
        self.setGeometry(window.rect())
        for key, anchor in self._anchors.items():
            badge = self._badges[key]
            if not anchor.isVisible():
                badge.hide()
                continue
            size = badge.sizeHint()
            pos = anchor.mapTo(window, QPoint(anchor.width() // 2, anchor.height() + 2))
            x = min(max(0, pos.x() - size.width() // 2), max(0, self.width() - size.width()))
            y = pos.y()
            if y + size.height() > self.height():
                y = max(0, y - anchor.height() - size.height() - 4)
            badge.setGeometry(x, y, size.width(), size.height())
            badge.show()
        self.raise_()
        self.show()
