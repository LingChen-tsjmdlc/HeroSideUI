"""用现有按钮、复选框和列表项组合树节点。"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLayout, QVBoxLayout, QWidget
from shiboken6 import isValid

from ..._shared.selection import SelectorButton
from ...animation import CollapseAnimation
from ...themes import LISTBOX_SIZES
from ...utils.icon_utils import _load_svg_qicon
from ..checkbox import Checkbox
from ..icon import Icon
from ..listbox import ListboxItem
from ..text import Text


class _TreeCheckbox(Checkbox):
    """由树统一提交模型状态的复选框。"""

    def nextCheckState(self):
        """等待树处理点击信号，避免受控时先切换一次。"""


class TreeRow(ListboxItem):
    """将列表项的视觉与树节点的输入分开。"""

    def __init__(self, tree, node, depth, parent):
        """组合行标题、层级占位和可选子控件。

        Args:
            tree: 管理状态和键盘导航的树。
            node: 本行的数据节点。
            depth: 从零开始的层级。
            parent: 行所属的分支容器。
        """
        super().__init__(
            node.title,
            key=node.key,
            description=node.description,
            parent=parent,
            _inline_title=tree._use_virtual(tree._model),
        )
        self.tree = tree
        self.node = node
        self.depth = depth
        self._double_clicked = False
        self._click_modifiers = Qt.KeyboardModifier.NoModifier
        self.setCheckable(False)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setAccessibleName(node.title)
        self.setAccessibleDescription(node.description)
        self.set_disabled(node.is_disabled)
        self.leading = QWidget(self)
        self.leading_layout = QHBoxLayout(self.leading)
        self.leading_layout.setContentsMargins(0, 0, 0, 0)
        self.indentation = QWidget()
        self.leading_layout.addWidget(self.indentation)
        self.disclosure = None
        self._disclosure_target = None
        if node.children or node.is_branch or node.empty_item is not None:
            self.disclosure = SelectorButton(self.leading)
            self.disclosure.clicked.connect(self._toggle_branch)
            self.foreground_changed.connect(self._refresh_disclosure_icon)
        self.disclosure_slot = self.disclosure or QWidget()
        self.leading_layout.addWidget(self.disclosure_slot)
        self._checkbox_mixed = node.key in tree._mixed
        self.checkbox = None
        if tree._show_checkboxes:
            self.checkbox = _TreeCheckbox(
                is_selected=node.key in tree._states["checked"],
                is_indeterminate=self._checkbox_mixed,
                parent=self.leading,
            )
        if self.checkbox is not None:
            self.checkbox.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.checkbox.setAccessibleName(f"勾选 {node.title}")
            self.checkbox.clicked.connect(self._toggle_check)
            self.leading_layout.addWidget(self.checkbox)
        self.node_icon = (
            Icon(node.icon, size=16, color=self.foreground_color(), parent=self.leading)
            if node.icon
            else None
        )
        if self.node_icon is not None:
            self.foreground_changed.connect(self.node_icon.set_color)
            self.node_icon.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            self.leading_layout.addWidget(self.node_icon)
        if node.start_content is not None:
            self.leading_layout.addWidget(self._make_content(node.start_content))
        self.set_start_content(self.leading)
        if node.end_content is not None:
            self.set_end_content(self._make_content(node.end_content))
        self.clicked.connect(self._on_click)
        self.refresh_style()

    @staticmethod
    def _make_content(factory):
        """调用内容工厂并验证控件可由当前行接管。"""
        widget = factory()
        if not isinstance(widget, QWidget) or not isValid(widget) or widget.parent() is not None:
            raise TypeError("树节点内容工厂须返回新的无父 QWidget")
        return widget

    def sizeHint(self):
        """行高同时容纳文字、复选框和自定义内容。

        Returns:
            保留列表行宽度估算并加高后的建议尺寸。
        """
        hint = super().sizeHint()
        layout = self.layout()
        if layout is not None:
            hint.setHeight(max(hint.height(), layout.sizeHint().height()))
        return hint

    def refresh_style(self):
        """同步树的主题、尺寸和交互样式。"""
        tree = self.tree
        style = tree._appearance
        cfg = LISTBOX_SIZES[style["size"]]
        self.apply_style(
            variant=style["variant"],
            color=style["color"],
            size=style["size"],
            radius=style["radius"],
            theme=tree._theme,
            disable_animation=style["disable_animation"],
            hide_selected_icon=style["hide_selected_icon"],
            highlight_on_focus=False,
            selectable=tree._selection_mode != "none" and self.node.is_selectable,
        )
        self.indentation.setFixedWidth(self.depth * style["indent"])
        self.leading_layout.setSpacing(cfg["item_gap"])
        self.indentation.setVisible(self.depth > 0 and style["indent"] > 0)
        side = {"sm": 18, "md": 22, "lg": 26}[style["size"]]
        if self.disclosure is None:
            self.disclosure_slot.setFixedWidth(side)
        else:
            self.disclosure.setFixedSize(side, side)
            self._refresh_disclosure_icon(self.foreground_color())
        if self.node_icon is not None:
            self.node_icon.set_theme(tree._theme)
            self.node_icon.set_size(min(side - 2, 18))
        if self.checkbox is not None:
            self.checkbox.set_size(style["size"])
            self.checkbox.set_color(style["color"])
            self.checkbox.set_theme(tree._theme)
            self.checkbox.set_disable_animation(style["disable_animation"])
        self.sync_state()

    def _refresh_disclosure_icon(self, color):
        """按行前景色刷新箭头源图，旋转角度由触发按钮保留。

        Args:
            color: 当前行的标题前景色。
        """
        size = min(self.disclosure.width() - 4, 16)
        icon = _load_svg_qicon("heroicons--chevron-right", size, color)
        self.disclosure.set_svg_icon(icon, size)

    def sync_state(self, *, animate_disclosure=False):
        """用树状态刷新本行显示。

        Args:
            animate_disclosure: 是否过渡当前分支的箭头方向。
        """
        key = self.node.key
        tree = self.tree
        self.set_selected(key in tree._states["selected"])
        if self.disclosure is not None:
            expanded = key in tree._states["expanded"]
            angle = 90 if expanded else (180 if tree.isRightToLeft() else 0)
            disabled = tree._appearance["disable_animation"]
            if angle != self._disclosure_target or (disabled and angle != self.disclosure.angle()):
                self._disclosure_target = angle
                self.disclosure.set_angle(
                    angle, animated=animate_disclosure and not disabled and self.isVisible()
                )
            action = "收起" if expanded else "展开"
            self.disclosure.setAccessibleName(f"{action} {self.node.title}")
        if self.checkbox is not None:
            mixed = key in tree._mixed
            if mixed != self._checkbox_mixed:
                self._checkbox_mixed = mixed
                self.checkbox.set_is_indeterminate(mixed)
            self.checkbox.set_is_selected(key in tree._states["checked"])

    def _toggle_branch(self):
        """转交展开请求，不触发行选择。"""
        self.tree._request_expand(self.node.key)

    def _toggle_check(self):
        """转交勾选请求，统一由树更新复选框。"""
        self.tree._request_check(self.node.key)

    def _on_click(self):
        """按当前修饰键请求行选择。"""
        self.tree._row_clicked(self.node.key, self._click_modifiers)

    def focusInEvent(self, event):
        """让最近获得焦点的行成为树的 Tab 入口。"""
        super().focusInEvent(event)
        self.tree._row_focused(self.node.key)

    def keyPressEvent(self, event):
        """处理树导航键，其他键交给原列表行。"""
        if self.tree._navigate(self.node.key, event):
            event.accept()
            return
        super().keyPressEvent(event)

    def mouseDoubleClickEvent(self, event):
        """双击父节点切换展开，双击叶子发送激活。"""
        if event.button() == Qt.MouseButton.LeftButton:
            self._double_clicked = True
            self.setDown(False)
            event.accept()
            self.tree._activate(self.node.key)
            return
        super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event):
        """新按压与上一轮双击的尾部事件分开。"""
        self._double_clicked = False
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        """双击的尾部释放不再触发一次行选择。"""
        if self._double_clicked and event.button() == Qt.MouseButton.LeftButton:
            self._double_clicked = False
            event.accept()
            return
        self._click_modifiers = event.modifiers()
        try:
            super().mouseReleaseEvent(event)
        finally:
            self._click_modifiers = Qt.KeyboardModifier.NoModifier

    def contextMenuEvent(self, event):
        """路由鼠标或系统键盘菜单请求。"""
        if self.tree._context_event(self.node.key, event):
            event.accept()
        else:
            event.ignore()


class TreeBranch(QWidget):
    """包含节点行与可裁剪的子节点区域。"""

    def __init__(self, tree, node, depth, parent):
        """创建单行，子区域由可见节点首次需要时建立。"""
        super().__init__(parent)
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(0, 0, 0, 0)
        self.column.setSpacing(0)
        # 子区域先缩小时，父级布局可能还保有上一帧的高度。节点行始终贴顶。
        self.column.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.row = TreeRow(tree, node, depth, self)
        self.column.addWidget(self.row)
        self.children_layout = None
        self.wrapper = None
        self.effect = None
        self._expanded = False
        self.empty_widget = None
        if not node.children and node.empty_item is not None:
            self.empty_widget = (
                Text(node.empty_item, size="sm", selectable=False, theme=tree._theme)
                if isinstance(node.empty_item, str)
                else self.row._make_content(node.empty_item)
            )
            self.ensure_children().addWidget(self.empty_widget)

    def refresh_spacing(self):
        """各层统一使用列表项间距。"""
        tree = self.row.tree
        sizes = LISTBOX_SIZES[tree._appearance["size"]]
        if self.children_layout is not None:
            indent = 0
            if self.empty_widget is not None:
                indent = (self.row.depth + 1) * tree._appearance["indent"] + sizes["item_padding_x"]
                if isinstance(self.row.node.empty_item, str):
                    self.empty_widget.set_theme(tree._theme)
            left, right = (0, indent) if tree.isRightToLeft() else (indent, 0)
            # 首行间距随子区域一起缩到零，避免隐藏容器时滚动范围再收缩一次。
            self.children_layout.setContentsMargins(left, sizes["list_gap"], right, 0)
            self.children_layout.setSpacing(sizes["list_gap"])

    def ensure_children(self):
        """按需创建孩子容器，复用现有高度折叠动画。"""
        if self.children_layout is None:
            self.wrapper = QWidget(self)
            clip_layout = QVBoxLayout(self.wrapper)
            clip_layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
            clip_layout.setContentsMargins(0, 0, 0, 0)
            content = QWidget(self.wrapper)
            self.children_layout = QVBoxLayout(content)
            # 嵌套分支的高度先变化时，兄弟行也须保持贴顶，不能把暂时空出的高度分给行间隙。
            self.children_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
            # 子行保持自然高度，由外层容器裁剪动画中的可见部分。
            self.children_layout.setVerticalSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
            clip_layout.addWidget(content)
            self.column.addWidget(self.wrapper)
            self.effect = CollapseAnimation(content, self.wrapper, parent=self.wrapper, fade=False)
            self.effect.finished.connect(self.wrapper.setVisible)
            self.effect.finished.connect(self.row.tree._schedule_pending_scroll)
            self.wrapper.hide()
            self.refresh_spacing()
        return self.children_layout

    def set_expanded(self, expanded, *, animate):
        """变更孩子视图可见性，收起过程中停用子项输入。"""
        if self.wrapper is None:
            return
        if expanded == self._expanded:
            return
        self._expanded = expanded
        self.wrapper.setEnabled(expanded)
        if animate and self.row.isVisible():
            if expanded:
                self.wrapper.show()
                self.column.activate()
                self.effect.expand()
            else:
                self.effect.collapse()
        else:
            self.finish_transition()

    def finish_transition(self):
        """直接应用当前分支的目标高度和可见性。"""
        self.effect.set_expanded_immediately(self._expanded)
        self.wrapper.setVisible(self._expanded)
