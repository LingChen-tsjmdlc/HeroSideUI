"""ListboxSection — 列表分组容器（带可选 heading 与底部 divider）。"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...core import StatePalette, ThemeProvider
from ...themes import LISTBOX_SIZES
from ..text import Text
from .item import ListboxItem

# ============================================================
# ListboxSection
# ============================================================


class ListboxSection(QWidget):
    """分组容器：heading + 子 item 列表，可选底部分隔线。"""

    def __init__(
        self,
        title: str = "",
        *,
        show_divider: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        self._title = title
        self._show_divider = show_divider

        provider = ThemeProvider.instance()
        self._theme = provider.current_theme
        self._size = "md"

        self._v = QVBoxLayout(self)
        self._v.setContentsMargins(0, 0, 0, 0)
        self._v.setSpacing(0)

        # heading
        self._heading = Text(title, parent=self, selectable=False)
        self._heading.setAttribute(Qt.WA_TranslucentBackground, True)
        self._v.addWidget(self._heading)
        if not title:
            self._heading.hide()

        # group
        self._group = QWidget(self)
        self._group.setAttribute(Qt.WA_TranslucentBackground, True)
        self._group_v = QVBoxLayout(self._group)
        self._group_v.setContentsMargins(0, 0, 0, 0)
        self._v.addWidget(self._group)

        # divider 区域
        self._has_divider_painted = False

        self._items: list[ListboxItem] = []
        self._applied_style: dict | None = None  # 最近一次由父 Listbox 注入的样式参数
        provider.theme_changed.connect(self._apply_standalone_theme)

    def _apply_standalone_theme(self, theme: str) -> None:
        """独立分组跟随全局主题重绘分隔线。

        Args:
            theme: 更新后的有效主题名。
        """
        if self._applied_style is None:
            self._theme = theme
            self.update()

    def title(self) -> str:
        """返回当前分组标题。

        Returns:
            str: 分组 heading 文案（空串表示无标题）。
        """
        return self._title

    def set_title(self, t: str):
        """设置分组标题（空串隐藏 heading）。

        Args:
            t: 新标题；为空则隐藏 heading 控件。
        """
        self._title = t
        self._heading.setText(t)
        self._heading.setVisible(bool(t))

    def show_divider(self) -> bool:
        """是否显示底部分隔线。

        Returns:
            bool: True 表示在分组底部绘制分隔线。
        """
        return self._show_divider

    def set_show_divider(self, v: bool):
        """设置是否显示底部分隔线。

        Args:
            v: 是否显示分隔线；变更后立即触发重绘。
        """
        self._show_divider = bool(v)
        self.update()

    def add_item(self, item_or_title, **kwargs) -> ListboxItem:
        """添加一项；可以传 ListboxItem 或 (title, **kwargs)"""
        if isinstance(item_or_title, ListboxItem):
            it = item_or_title
        else:
            it = ListboxItem(item_or_title, **kwargs)
        self._items.append(it)
        self._group_v.addWidget(it)
        # 分组已被父 Listbox 注入过样式时，新项直接继承
        if self._applied_style is not None:
            it.apply_style(**self._applied_style)
        return it

    def items(self) -> list[ListboxItem]:
        """返回分组内的子项列表副本。

        Returns:
            list[ListboxItem]: 当前分组下的所有 item。
        """
        return list(self._items)

    def _apply_style(
        self,
        *,
        variant: str,
        color: str,
        size: str,
        radius: str,
        theme: str,
        disable_animation: bool,
        hide_selected_icon: bool,
        highlight_on_focus: bool,
        selectable: bool,
    ):
        """由父 Listbox 注入并套用样式到本分组及其所有子项。

        Args:
            variant: 视觉变体（如 solid / light / flat）。
            color: 主题色名（如 default / primary）。
            size: 尺寸档位（sm / md / lg）。
            radius: 圆角档位。
            theme: 主题（light / dark）。
            disable_animation: 是否关闭过渡动画。
            hide_selected_icon: 是否隐藏选中勾选图标。
            highlight_on_focus: 聚焦时是否高亮。
            selectable: 条目是否可选中。
        """
        self._theme = theme
        self._size = size
        self._applied_style = {
            "variant": variant,
            "color": color,
            "size": size,
            "radius": radius,
            "theme": theme,
            "disable_animation": disable_animation,
            "hide_selected_icon": hide_selected_icon,
            "highlight_on_focus": highlight_on_focus,
            "selectable": selectable,
        }

        cfg = LISTBOX_SIZES.get(size, LISTBOX_SIZES["md"])
        self._v.setSpacing(0)
        self._group_v.setSpacing(cfg["list_gap"])

        # heading 样式：text-tiny + text-foreground-500
        self._heading.set_size(cfg["desc_font_size"])
        self._heading.set_theme(theme)
        self._heading.set_color(StatePalette.text_description(theme).name())
        # 原 QSS padding: 0 Xpx → 走 contentsMargins。
        pad = cfg["item_padding_x"] // 2
        self._heading.setContentsMargins(pad, 0, pad, 0)
        # 顶部 padding：has-title=true:pt-1
        if self._title:
            self._group.setContentsMargins(0, 4, 0, 0)
        else:
            self._group.setContentsMargins(0, 0, 0, 0)

        # 底部 margin: mb-2 + divider mt-2 ≈ 8 + 8
        self._v.setContentsMargins(0, 0, 0, 8 if not self._show_divider else 16)

        # 把样式向下传给所有 item
        for it in self._items:
            it.apply_style(
                variant=variant,
                color=color,
                size=size,
                radius=radius,
                theme=theme,
                disable_animation=disable_animation,
                hide_selected_icon=hide_selected_icon,
                highlight_on_focus=highlight_on_focus,
                selectable=selectable,
            )

        self.update()

    def paintEvent(self, e):
        """重绘事件：在分组底部绘制一条分隔线（若启用）。"""
        if not self._show_divider:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(StatePalette.divider(self._theme))
        pen.setWidth(1)
        p.setPen(pen)
        # 在 section 底部一行
        y = self.height() - 8
        p.drawLine(0, y, self.width(), y)
        p.end()
