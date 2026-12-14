"""_EndContentWidget — Autocomplete Input 右侧的 clear / arrow 复合槽（私有）。"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QWidget

from ..._shared.selection import SelectorButton as _SelectorButton
from ..button import Button


# ============================================================
# endContentWrapper: [clear] + [selector]，对齐 HeroUI endContentWrapper slot
# ============================================================
class _EndContentWidget(QWidget):
    def __init__(self, on_clear, parent=None):
        """搭建右侧按钮区域，首次需要清除时创建清除按钮。

        Args:
            on_clear: 点击清除按钮的回调。
            parent: 父控件。
        """
        super().__init__(parent)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._h = QHBoxLayout(self)
        self._h.setContentsMargins(8, 0, 0, 0)
        self._h.setSpacing(4)
        self._h.setAlignment(Qt.AlignVCenter)
        self._on_clear = on_clear
        self._clear_btn = None
        self.clear_icon = ""
        self.clear_icon_size = 0
        self.clear_side = 0

        self.selector_btn = _SelectorButton(self)
        self._h.addWidget(self.selector_btn, 0, Qt.AlignVCenter)

    @property
    def clear_btn(self) -> Button:
        """返回清除按钮，首次访问时按当前外观创建。"""
        if self._clear_btn is None:
            self._clear_btn = Button(
                variant="light",
                color="default",
                size="md",
                radius="full",
                icon_only=True,
            )
            self._clear_btn.setFocusPolicy(Qt.NoFocus)
            self._clear_btn.set_icon(self.clear_icon)
            self._clear_btn.set_icon_size(self.clear_icon_size)
            self._clear_btn.set_icon_only_side(self.clear_side)
            self._clear_btn.clicked.connect(self._on_clear)
            self._clear_btn.hide()
            self._h.insertWidget(0, self._clear_btn, 0, Qt.AlignVCenter)
        return self._clear_btn

    def set_clear_visible(self, visible: bool) -> None:
        """仅在需要显示时创建按钮，再同步其可见性。

        Args:
            visible: 是否显示清除按钮。
        """
        if visible or self._clear_btn is not None:
            self.clear_btn.setVisible(visible)

    def set_clear_style(self, icon: str, icon_size: int) -> None:
        """保存当前清除图标规格，刷新已创建的按钮。

        Args:
            icon: 图标名称或路径。
            icon_size: 图标尺寸，单位像素。
        """
        self.clear_icon = icon
        self.clear_icon_size = icon_size
        if self._clear_btn is not None:
            self._clear_btn.set_icon(icon)
            self._clear_btn.set_icon_size(icon_size)

    def set_clear_side(self, size: int) -> None:
        """保存当前点击区大小，刷新已创建的按钮。

        Args:
            size: 正方形按钮的边长，单位像素。
        """
        self.clear_side = size
        if self._clear_btn is not None:
            self._clear_btn.set_icon_only_side(size)
