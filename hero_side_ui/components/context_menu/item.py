"""实现五个独立内容区域的右键菜单项。"""

from __future__ import annotations

import weakref

from PySide6.QtCore import QEasingCurve, QPoint, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QLayout, QSizePolicy, QVBoxLayout, QWidget
from shiboken6 import isValid

from ...animation import CheckDrawAnimation, paint_animated_check
from ...core import StatePalette, ThemeProvider
from ...themes import LISTBOX_SIZES, RADIUS
from ..icon import Icon
from ..kbd import Kbd
from ..text import Text
from ..text._elided import _ElidedText

_UNSET = object()


def validate_regions(
    icon=None, start_widget=None, content=None, end_widget=None, shortcut=None, *, icon_only=False
):
    """校验五个内容区域的数据类型。

    Args:
        icon: 图标名或 None。
        start_widget: 自定义前置控件或 None。
        content: 字符串、自定义控件或 None。
        end_widget: 自定义后置控件或 None。
        shortcut: 字符串、字符串数组或 None。
        icon_only: 是否要求保留一个有效图标。

    Raises:
        TypeError: 区域值或快捷键数组成员的类型不合法。
        ValueError: 纯图标项缺少图标。
    """
    if icon is not None and not isinstance(icon, str):
        raise TypeError("icon must be a string or None")
    if icon_only and not (icon and icon.strip()):
        raise ValueError("icon_only requires an icon")
    for name, value in (("start_widget", start_widget), ("end_widget", end_widget)):
        if value is not None and not isinstance(value, QWidget):
            raise TypeError(f"{name} must be a QWidget or None")
    if content is not None and not isinstance(content, (str, QWidget)):
        raise TypeError("content must be a string, QWidget or None")
    if shortcut is not None and not isinstance(shortcut, (str, list)):
        raise TypeError("shortcut must be a string, list of strings or None")
    if isinstance(shortcut, list) and any(not isinstance(key, str) for key in shortcut):
        raise TypeError("shortcut members must be strings")


class ContextMenuItem(QWidget):
    """管理菜单行的独立区域、状态与激活交互。

    Attributes:
        activated: 菜单行被激活时发送该项的键。
        hovered: 鼠标进入可用菜单行时发送当前项。
        changed: 菜单项内容或状态变化时发送。
    """

    activated = Signal(str)
    hovered = Signal(object)
    changed = Signal()

    def __init__(
        self,
        title: str | None = None,
        *,
        key: str | None = None,
        icon=None,
        icon_only: bool = False,
        start_widget=None,
        content=_UNSET,
        end_widget=None,
        shortcut=None,
        description: str = "",
        preview=None,
        is_disabled: bool = False,
        show_divider: bool = False,
        color: str | None = None,
        close_on_select: bool | None = None,
        children=None,
        parent=None,
        _defer_style: bool = False,
    ):
        """初始化菜单项的内容区域与行为配置。

        Args:
            title: 字符串主内容的简写。
            key: 整棵菜单树中的唯一键；字符串内容可作为默认键。
            icon: 图标名或 None。
            icon_only: 只显示图标和内置标记，文案用作提示和无障碍名称。
            start_widget: 由菜单项接管的前置控件。
            content: 主文案或控件；省略时使用 title。
            end_widget: 由菜单项接管的后置控件。
            shortcut: 快捷键文案或按键名数组。
            description: 与主文案同色、字号更小的说明文字。
            preview: 悬停预览：文字或控件；悬停片刻后弹出在行的侧边。
            is_disabled: 是否禁用该项及区域控件。
            show_divider: 是否绘制底部分割线。
            color: 单项语义色；None 表示跟随菜单。
            close_on_select: 单项关闭策略；None 表示跟随菜单。
            children: 子菜单项或分组的初始序列。
            parent: Qt 父控件。
            _defer_style: 内部装配时，由菜单统一下发首次样式。

        Raises:
            TypeError: 键或内容区域的数据类型不合法。
            ValueError: 缺少键或图标，或控件已被其他区域持有。
        """
        if content is _UNSET:
            content = title
        validate_regions(icon, start_widget, content, end_widget, shortcut, icon_only=icon_only)
        self._preview = preview
        self._preview_popup = None
        if key is None:
            if not isinstance(content, str) or not content:
                raise ValueError("an explicit key is required for empty or widget content")
            key = content
        if not isinstance(key, str):
            raise TypeError("key must be a string")
        widgets = [w for w in (start_widget, content, end_widget) if isinstance(w, QWidget)]
        if len({id(w) for w in widgets}) != len(widgets):
            raise ValueError("a widget can only occupy one menu region")
        for widget in widgets:
            self._check_region_owner(widget)
        super().__init__(parent)
        self._key = key
        self._icon_only = bool(icon_only)
        self._description = str(description)
        self._is_disabled = bool(is_disabled)
        self._show_divider = bool(show_divider)
        self._color_override = color
        self._close_on_select = close_on_select
        self._menu_ref = None
        self._container_ref = None
        self._regions: dict[str, QWidget | None] = dict.fromkeys(
            ("icon", "start_widget", "content", "end_widget", "shortcut")
        )
        self._values = {}
        self._building_regions = True
        self._children = []
        provider = None if _defer_style else ThemeProvider.instance()
        self._variant, self._color, self._size, self._radius, self._theme = (
            "solid",
            "default",
            "md",
            "md",
            provider.current_theme if provider is not None else "light",
        )
        self._selected = self._highlighted = self._hover = self._pressed = False
        self._hide_selected_icon = False
        self._disable_animation = False
        self._updating_check = False
        self._shortcut_labels = False
        self._submenu_side = "right"
        self._horizontal = False
        self._overflow = "scroll"
        self._horizontal_offset = 0
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._viewport = QWidget(self)
        self._canvas = QWidget(self._viewport)
        self._layout = QHBoxLayout(self._canvas)
        self._layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        self._marker = QWidget(self._canvas)
        self._marker.setFixedSize(12, 12)
        self._display_only(self._marker)
        self._marker.hide()
        self._arrow = None
        self._check_anim = CheckDrawAnimation(
            self,
            on_step=self._on_check_progress,
            duration_in=400,
            duration_out=120,
            delay_in=80,
            draw_out=True,
            easing_out=QEasingCurve.Type.OutCubic,
        )
        self.set_icon(icon)
        self.set_start_widget(start_widget)
        self.set_content(content)
        self.set_end_widget(end_widget)
        self.set_shortcut(shortcut)
        if children:
            from ._data import prepare_entries

            self._children = prepare_entries(children, container=self)
        self._building_regions = False
        self._applied_style = None
        if provider is not None:
            self.apply_style(theme=self._theme)
            provider.theme_changed.connect(self._apply_standalone_theme)

    @staticmethod
    def _check_region_owner(widget, item=None, region=None):
        """校验控件没有被其他内容区域持有。

        Args:
            widget: 待校验控件。
            item: 允许继续持有控件的菜单项。
            region: 允许继续持有控件的区域名。

        Raises:
            ValueError: 控件已被其他菜单项或区域持有。
        """
        claim = getattr(widget, "_hs_context_region", None)
        if claim is not None:
            owner = claim[0]()
            if owner is not None and isValid(owner) and (owner is not item or claim[1] != region):
                raise ValueError("a widget already belongs to another menu region")

    @staticmethod
    def _display_only(widget):
        """将展示控件设为鼠标穿透且不接收焦点。

        Args:
            widget: 需要作为整行展示内容的控件。
        """
        widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        widget.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def key(self) -> str:
        """读取菜单项的唯一键。

        Returns:
            构造时确定的字符串键。
        """
        return self._key

    def children(self) -> list:
        """读取当前项的子菜单节点。

        Returns:
            子菜单项或分组的列表副本。
        """
        return list(self._children)

    def is_disabled(self) -> bool:
        """读取菜单项的有效禁用状态。

        Returns:
            是否受单项或菜单级禁用规则影响。
        """
        return not self.isEnabled()

    def set_is_disabled(self, disabled: bool):
        """设置单项禁用状态并通知所属菜单。

        Args:
            disabled: 是否禁用当前项。
        """
        self._is_disabled = bool(disabled)
        self._applied_style = None
        self.setEnabled(not self._is_disabled)
        self._refresh_colors()
        self.changed.emit()

    set_disabled = set_is_disabled

    def set_icon(self, value):
        """替换图标区域。

        Args:
            value: 图标名；普通菜单项可传 None 清空。

        Raises:
            TypeError: 值不是字符串或 None。
            ValueError: 尝试清除纯图标项的图标。
        """
        validate_regions(icon=value, icon_only=self._icon_only)
        self._replace("icon", value, lambda: Icon(value, size=18, theme=self._theme))

    def set_start_widget(self, value):
        """替换自定义前置区域并接管新控件。

        Args:
            value: 新控件；None 表示清空并释放旧控件。

        Raises:
            TypeError: 值不是 QWidget 或 None。
            ValueError: 控件已被其他区域持有。
        """
        validate_regions(start_widget=value)
        self._replace("start_widget", value, lambda: value)

    def set_content(self, value):
        """替换主文案或自定义内容控件。

        Args:
            value: 字符串、控件或 None；旧区域控件延迟释放。

        Raises:
            TypeError: 内容类型不受支持。
            ValueError: 控件已被其他区域持有。
        """
        validate_regions(content=value)

        def create():
            """创建主内容控件或主副文案布局。"""
            if isinstance(value, QWidget):
                return value
            box = QWidget()
            layout = QVBoxLayout(box)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            title = _ElidedText(value, selectable=False, theme=self._theme)
            title.setMinimumWidth(0)
            layout.addWidget(title)
            if self._description:
                layout.addWidget(
                    _ElidedText(self._description, selectable=False, theme=self._theme)
                )
            self._display_only(box)
            return box

        self._replace("content", value, create)
        label = (value or self._key) if isinstance(value, str) else self._key
        self.setAccessibleName(label)
        if self._icon_only:
            self.setToolTip(label)

    def set_end_widget(self, value):
        """替换自定义后置区域并接管新控件。

        Args:
            value: 新控件；None 表示清空并释放旧控件。

        Raises:
            TypeError: 值不是 QWidget 或 None。
            ValueError: 控件已被其他区域持有。
        """
        validate_regions(end_widget=value)
        self._replace("end_widget", value, lambda: value)

    def set_shortcut(self, value):
        """替换快捷键提示区域。

        Args:
            value: 字符串或字符串数组；None、空数组表示清空。

        Raises:
            TypeError: 值或数组成员不是支持的类型。
        """
        validate_regions(shortcut=value)
        if value == []:
            value = None
        self._replace(
            "shortcut",
            value,
            lambda: (
                Kbd(
                    keys=value,
                    size=self._size,
                    theme=self._theme,
                    use_label=self._shortcut_labels,
                )
                if isinstance(value, list)
                else Text(value, selectable=False, theme=self._theme)
            ),
        )

    def _replace(self, region, value, create):
        """替换指定区域并延迟释放旧控件。

        Args:
            region: 需要更新的区域名。
            value: 新的公开区域值。
            create: 创建区域控件的无参函数。
        """
        if isinstance(value, QWidget):
            self._check_region_owner(value, self, region)
        old = self._regions[region]
        if isinstance(value, QWidget) and old is value:
            return
        if (
            region in self._values
            and not isinstance(value, QWidget)
            and self._values[region] == value
        ):
            return
        widget = create() if value is not None else None
        if widget is not None:
            widget.setParent(self._canvas)
            widget._hs_context_region = (weakref.ref(self), region)
            if isinstance(widget, (Icon, Text, Kbd)):
                self._display_only(widget)
        self._regions[region] = widget
        self._values[region] = list(value) if isinstance(value, list) else value
        if old is not None:
            self._layout.removeWidget(old)
            old.hide()
            old.deleteLater()
        if self._building_regions:
            return
        self._rebuild_layout()
        self._refresh_colors()
        self.updateGeometry()
        self.changed.emit()

    def _rebuild_layout(self):
        """按五区域顺序重建菜单行布局，标记固定在行尾。

        子菜单箭头只换朝向不换位置：箭头若跟随展开方向挪到行首，
        会把本行图标整体顶右，破坏图标列的垂直对齐。
        """
        while self._layout.count():
            self._layout.takeAt(0)
        if self._icon_only:
            self._layout.addStretch(1)
        for name, widget in self._regions.items():
            if widget is not None:
                if self._icon_only and name != "icon":
                    widget.hide()
                    continue
                # 将限宽的自定义控件对齐到当前行的内容起点。
                alignment = (
                    Qt.AlignmentFlag.AlignLeft
                    if name == "content" and widget.maximumWidth() < self.maximumWidth()
                    else Qt.AlignmentFlag(0)
                )
                self._layout.addWidget(widget, 1 if name == "content" else 0, alignment)
                widget.show()
        if self._regions["content"] is None and not self._icon_only:
            self._layout.addStretch(1)
        self._layout.addWidget(self._marker)
        if self._icon_only:
            self._layout.addStretch(1)
        self._marker.setVisible(self._marker_visible())
        self._sync_canvas()

    def horizontal_maximum(self):
        """计算当前行允许的最大横向偏移。

        Returns:
            最大像素偏移；截断模式或未超宽时为 0。
        """
        if self._overflow != "scroll":
            return 0
        return max(0, self.sizeHint().width() - self.width())

    def _sync_canvas(self):
        """更新行内画布尺寸并限制横向偏移。"""
        overflow = self.horizontal_maximum()
        self._horizontal_offset = min(self._horizontal_offset, overflow)
        self._viewport.setGeometry(self.rect())
        self._canvas.setGeometry(
            -self._horizontal_offset, 0, self.width() + overflow, self.height()
        )
        if self.isVisible():
            self._layout.activate()
        self.update()

    def control_handles_wheel(self, receiver):
        """判断事件接收控件是否位于自定义区域。

        Args:
            receiver: 滚轮事件的接收控件。

        Returns:
            是否应由自定义区域先处理滚轮。
        """
        for name in ("start_widget", "content", "end_widget"):
            widget = self._regions[name]
            if isinstance(self._values.get(name), QWidget) and widget is not None:
                if receiver is widget or widget.isAncestorOf(receiver):
                    return True
        return False

    def scroll_wheel(self, event, receiver):
        """将当前超宽行的滚轮输入转为横向偏移。

        Args:
            event: Qt 滚轮事件。
            receiver: 原始事件接收控件。

        Returns:
            是否已处理并接受该事件。
        """
        if not self.horizontal_maximum() or self.control_handles_wheel(receiver):
            return False
        pixels, angle = event.pixelDelta(), event.angleDelta()
        delta = pixels.x() or pixels.y()
        if not delta:
            delta = (angle.x() or angle.y()) / 120 * 48
        if not delta:
            return False
        self._horizontal_offset = max(
            0, min(self.horizontal_maximum(), self._horizontal_offset - round(delta))
        )
        self._sync_canvas()
        event.accept()
        return True

    def resizeEvent(self, event):
        """在行尺寸变化时同步可见区域与画布。

        Args:
            event: Qt 尺寸变化事件。
        """
        super().resizeEvent(event)
        self._sync_canvas()

    def _marker_visible(self):
        """判断当前是否需要保留内置标记区域。

        Returns:
            是否显示子菜单箭头、对勾或尚未擦除的动画。
        """
        return bool(self._children) or (
            not self._hide_selected_icon and (self._selected or self._check_anim.progress > 0.001)
        )

    def _sync_check(self, *, animated, changed=False):
        """同步对勾终态或启动选择变化动画。

        Args:
            animated: 是否允许播放勾选动画。
            changed: 已确认的选中状态是否发生变化。
        """
        self._updating_check = True
        try:
            checked = self._selected and not self._children
            if not animated:
                self._check_anim.set_immediate(checked)
            elif changed:
                self._check_anim.play(checked)
        finally:
            self._updating_check = False

    def _on_check_progress(self, progress):
        """按描勾进度更新标记区域与行绘制。

        Args:
            progress: 当前描勾进度。
        """
        visible = self._marker_visible()
        released_slot = not visible and not self._marker.isHidden()
        self._marker.setVisible(visible)
        self.update()
        if released_slot:
            self.updateGeometry()
            if not self._updating_check:
                self.changed.emit()

    def apply_style(
        self,
        *,
        variant="solid",
        color="default",
        size="md",
        radius="md",
        theme="light",
        selected=False,
        disabled=False,
        hide_selected_icon=False,
        disable_animation=False,
        overflow="scroll",
        horizontal=False,
        shortcut_labels=False,
    ):
        """应用菜单级外观、勾选与禁用状态。

        Args:
            variant: 菜单项悬停变体。
            color: 菜单级语义色，允许被单项配色覆盖。
            size: 尺寸档位。
            radius: 圆角档位。
            theme: 当前亮暗主题。
            selected: 是否已确认选中该项。
            disabled: 是否由菜单级规则禁用该项。
            hide_selected_icon: 是否隐藏勾选标记。
            disable_animation: 是否直接应用勾选终态。
            overflow: 超宽内容的滚动或截断策略。
            horizontal: 是否在横排根层显示，分隔线沿竖直方向。
            shortcut_labels: 数组快捷键是否用可读文字名渲染。
        """
        style = (
            variant,
            color,
            size,
            radius,
            theme,
            selected,
            disabled,
            hide_selected_icon,
            disable_animation,
            overflow,
            horizontal,
            shortcut_labels,
            self._color_override,
            self._is_disabled,
        )
        if self._applied_style == style:
            return
        initial = self._applied_style is None and not self._layout.count()
        self._applied_style = style
        self._overflow = overflow
        self._horizontal = horizontal
        self._variant, self._size, self._radius, self._theme = variant, size, radius, theme
        self._color = self._color_override or color
        labels_changed = self._shortcut_labels != bool(shortcut_labels)
        self._shortcut_labels = bool(shortcut_labels)
        changed = self._selected != bool(selected)
        self._selected, self._hide_selected_icon = bool(selected), hide_selected_icon
        self._disable_animation = bool(disable_animation)
        self._sync_check(
            animated=(
                self.isVisible()
                and not self._disable_animation
                and not hide_selected_icon
                and not self._children
            ),
            changed=changed,
        )
        self.setEnabled(not (self._is_disabled or disabled))
        cfg = LISTBOX_SIZES[size]
        self._marker.setFixedSize(cfg["selected_icon_size"], cfg["selected_icon_size"])
        extra = cfg["divider_margin_bot"] if self._show_divider else 0
        self._layout.setContentsMargins(
            cfg["item_padding_x"],
            cfg["item_padding_y"],
            cfg["item_padding_x"] + (extra if horizontal else 0),
            cfg["item_padding_y"] + (0 if horizontal else extra),
        )
        self._layout.setSpacing(cfg["item_gap"])
        content = self._regions["content"]
        if isinstance(self._values.get("content"), str) and content is not None:
            for index, text in enumerate(content.findChildren(Text)):
                text.set_size(
                    cfg["title_font_size"]
                    if index == 0
                    else min(cfg["desc_font_size"], cfg["title_font_size"] - 2)
                )
        for name, widget in self._regions.items():
            if name == "shortcut":
                if isinstance(widget, Kbd):
                    widget.set_size(size)
                    if labels_changed:
                        widget.set_use_label(self._shortcut_labels)
                elif isinstance(widget, Text):
                    widget.set_size(cfg["shortcut_font_size"])
        self.set_submenu_side(self._submenu_side)
        if self._arrow is not None:
            self._arrow.set_size(cfg["selected_icon_size"])
        self._sync_region_themes()
        if initial:
            self._rebuild_layout()
        else:
            self._marker.setVisible(self._marker_visible())
            self._sync_canvas()
        self._refresh_colors()
        self.updateGeometry()

    def _apply_standalone_theme(self, theme: str) -> None:
        """独立菜单项跟随全局主题。

        Args:
            theme: 更新后的有效主题名。
        """
        menu = self._menu_ref() if self._menu_ref is not None else None
        if (menu is not None and isValid(menu)) or self._theme == theme:
            return
        self._theme = theme
        self._applied_style = None
        self._sync_region_themes()
        self._refresh_colors()

    def _sync_region_themes(self) -> None:
        """把行主题传给内置区域，保留调用方自定义控件的主题。"""
        content = self._regions["content"]
        if isinstance(self._values.get("content"), str) and content is not None:
            for text in content.findChildren(Text):
                text.set_theme(self._theme)
        for name in ("icon", "shortcut"):
            widget = self._regions[name]
            if isinstance(widget, (Icon, Text, Kbd)):
                widget.set_theme(self._theme)
        if self._arrow is not None:
            self._arrow.set_theme(self._theme)

    def set_submenu_side(self, side):
        """同步子菜单实际方向及箭头位置。

        Args:
            side: left、right、up 或 down。
        """
        if side != self._submenu_side:
            self._submenu_side = side
            self._rebuild_layout()
        if self._children:
            if self._arrow is None:
                self._arrow = Icon("heroicons--chevron-right", size=12, parent=self._marker)
                self._display_only(self._arrow)
                self._arrow.set_size(self._marker.width())
                self._arrow.set_theme(self._theme)
            self._arrow.set_icon(f"heroicons--chevron-{'down' if side == 'up' else side}")
            self._arrow.setFlips(False, side == "up")
            self._arrow.show()
        elif self._arrow is not None:
            self._arrow.hide()

    def set_highlighted(self, value):
        """设置菜单导航使用的行高亮状态。

        Args:
            value: 是否高亮当前行。
        """
        value = bool(value)
        if self._highlighted != value:
            self._highlighted = value
            self._refresh_colors()

    def _state(self):
        """解析当前行的有效视觉状态。

        Returns:
            禁用、悬停、选中或静止状态名称。
        """
        if not self.isEnabled():
            return "disabled"
        return (
            "hover"
            if self._hover or self._highlighted
            else ("selected" if self._selected else "resting")
        )

    def _refresh_colors(self):
        """同步区域文字、图标与内置标记的状态颜色。"""
        if not hasattr(self, "_marker"):
            return
        color = StatePalette.text(self._variant, self._color, self._theme, self._state())
        if not self.isEnabled():
            color.setAlphaF(0.4)
        for name, widget in self._regions.items():
            if name in ("icon", "shortcut") and isinstance(widget, (Icon, Text)):
                widget.set_color(color)
            elif (
                name == "content"
                and isinstance(self._values.get("content"), str)
                and widget is not None
            ):
                for text in widget.findChildren(Text):
                    text.set_color(color)
        if self._arrow is not None:
            self._arrow.set_color(color)
        self.update()

    def sizeHint(self):
        """计算包含全部区域的自然尺寸。

        Returns:
            菜单行的建议尺寸。
        """
        size = self._layout.sizeHint().expandedTo(QSize(1, 1))
        if self._icon_only and self._horizontal:
            size.setWidth(max(size.width(), size.height()))
        return size

    def minimumSizeHint(self):
        """保留行高并允许水平方向压缩。

        Returns:
            最小建议尺寸。
        """
        return QSize(0, self.sizeHint().height())

    def hideEvent(self, event):
        """隐藏时复位滚动偏移并结束描勾动画。

        Args:
            event: Qt 隐藏事件。
        """
        super().hideEvent(event)
        self._horizontal_offset = 0
        if hasattr(self, "_check_anim") and isValid(self._check_anim._anim):
            self._sync_check(animated=False)

    def enterEvent(self, event):
        """记录鼠标进入并通知所属菜单。

        Args:
            event: Qt 鼠标进入事件。
        """
        self._hover = True
        self._refresh_colors()
        if self.isEnabled():
            self.hovered.emit(self)
        super().enterEvent(event)

    def leaveEvent(self, event):
        """清除鼠标悬停与按压状态。

        Args:
            event: Qt 鼠标离开事件。
        """
        self._hover = self._pressed = False
        self._refresh_colors()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        """记录可用菜单行的左键按压。

        Args:
            event: Qt 鼠标按下事件。
        """
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._pressed = True
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        """在有效左键释放时激活当前行。

        Args:
            event: Qt 鼠标释放事件。
        """
        pressed, self._pressed = self._pressed, False
        if (
            pressed
            and event.button() == Qt.MouseButton.LeftButton
            and self.rect().contains(event.position().toPoint())
        ):
            self.activated.emit(self._key)
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        """绘制状态背景、边框、对勾及分割线。

        Args:
            event: Qt 绘制事件。
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self._show_divider:
            gap = LISTBOX_SIZES[self._size]["divider_margin_bot"]
            if self._horizontal:
                rect.setRight(rect.right() - gap)
            else:
                rect.setBottom(rect.bottom() - gap)
        radius = (
            rect.height() / 2
            if self._radius == "full"
            else float(RADIUS[self._radius].removesuffix("px"))
        )
        background = StatePalette.bg(self._variant, self._color, self._theme, self._state())
        border = StatePalette.border(self._variant, self._color, self._theme, self._state())
        if background.alpha() or border.alpha():
            painter.setBrush(background)
            painter.setPen(QPen(border, 1))
            painter.drawRoundedRect(rect, radius, radius)
        if not self._children and not self._hide_selected_icon and not self._marker.isHidden():
            color = StatePalette.selected_indicator(self._variant, self._color, self._theme)
            if not self.isEnabled():
                color.setAlphaF(color.alphaF() * 0.4)
            marker = self._marker.geometry().translated(-self._horizontal_offset, 0)
            paint_animated_check(painter, marker, color, self._check_anim.progress)
        if self._show_divider:
            painter.setPen(StatePalette.divider(self._theme))
            if self._horizontal:
                x = self.width() - 1
                painter.drawLine(QPoint(x, 3), QPoint(x, self.height() - 3))
            else:
                y = self.height() - 1
                painter.drawLine(QPoint(0, y), QPoint(self.width(), y))
