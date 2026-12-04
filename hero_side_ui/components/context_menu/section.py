"""实现右键菜单的分组标题与分组内容。"""

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QBoxLayout, QWidget

from ...core import StatePalette
from ...themes import LISTBOX_SIZES
from ..text import Text


class ContextMenuSection(QWidget):
    """管理单层菜单中的分组标题与菜单项。"""

    def __init__(self, title="", *, show_divider=False, parent=None):
        """初始化菜单分组。

        Args:
            title: 分组标题；空字符串表示不显示标题。
            show_divider: 是否显示分组底部分割线。
            parent: Qt 父控件。
        """
        super().__init__(parent)
        self._menu_ref = self._container_ref = None
        self._items = []
        self._theme, self._size = "light", "md"
        self._show_divider = bool(show_divider)
        self._horizontal = False
        self._layout = QBoxLayout(QBoxLayout.Direction.TopToBottom, self)
        self._heading = Text(title, selectable=False, parent=self)
        self._heading.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._layout.addWidget(self._heading)
        self._heading.setVisible(bool(title))

    def title(self):
        """读取分组标题。

        Returns:
            当前标题文本。
        """
        return self._heading.text()

    def items(self):
        """读取分组直接持有的菜单项。

        Returns:
            菜单项列表副本。
        """
        return list(self._items)

    def add_item(self, item_or_title, **kwargs):
        """向分组追加菜单项。

        Args:
            item_or_title: 菜单项实例或文案。
            **kwargs: 文案写法附带的菜单项字段。

        Returns:
            新增的菜单项。

        Raises:
            TypeError: 菜单项字段或区域类型不合法。
            ValueError: 菜单键或控件所有权发生冲突。
        """
        from ._data import live, prepare_entries
        from .item import ContextMenuItem

        value = (
            item_or_title
            if isinstance(item_or_title, ContextMenuItem)
            else dict(content=item_or_title, **kwargs)
        )
        menu = live(self._menu_ref)
        if menu is not None:
            return menu._add_to_section(self, value)
        entries = prepare_entries([*self._items, value], container=self)
        self._items = entries
        self._layout.addWidget(entries[-1])
        return entries[-1]

    def apply_style(self, **style):
        """同步标题和分组内各项的菜单样式。

        Args:
            **style: 菜单控制器下发的外观与状态字段。
        """
        self._theme, self._size = style["theme"], style["size"]
        self._horizontal = style.get("horizontal", False)
        self._layout.setDirection(
            QBoxLayout.Direction.LeftToRight
            if self._horizontal
            else QBoxLayout.Direction.TopToBottom
        )
        cfg = LISTBOX_SIZES[self._size]
        gap = 12 if self._show_divider else 4
        self._layout.setContentsMargins(
            0, 0, gap if self._horizontal else 0, 0 if self._horizontal else gap
        )
        self._layout.setSpacing(cfg["list_gap"])
        self._heading.set_size(cfg["desc_font_size"])
        self._heading.set_color(StatePalette.text_description(self._theme))
        self._heading.set_theme(self._theme)
        self._heading.setContentsMargins(cfg["item_padding_x"] // 2, 0, 0, 4)
        for item in self._items:
            self._layout.addWidget(item)
            item.show()
        self.updateGeometry()
        self.update()

    def paintEvent(self, event):
        """按配置绘制分组底部分割线。

        Args:
            event: Qt 绘制事件。
        """
        if self._show_divider:
            painter = QPainter(self)
            painter.setPen(StatePalette.divider(self._theme))
            if self._horizontal:
                x = self.width() - 6
                painter.drawLine(QPoint(x, 4), QPoint(x, self.height() - 4))
            else:
                y = self.height() - 6
                painter.drawLine(QPoint(0, y), QPoint(self.width(), y))
