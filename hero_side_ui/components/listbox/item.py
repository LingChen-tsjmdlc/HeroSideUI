"""ListboxItem — 列表项（可选中、可禁用、可带 icon/快捷键）。"""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QEvent, QRect, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QSpacerItem,
    QVBoxLayout,
    QWidget,
)

from ...animation import (
    CheckDrawAnimation,
    paint_animated_check,
)
from ...core import FontProvider, StatePalette, ThemeProvider
from ...core.scroll_style import _without_scrollbar_stylesheet
from ...themes import LISTBOX_SIZES, RADIUS
from ...utils import load_svg_icon, safe_delete
from ..text import Text
from ..text._elided import _ElidedText
from ._item_palette import _ItemPaletteMixin
from ._item_slots import _ItemSlotsMixin

# ============================================================
# 颜色解析
# ============================================================
#
# 历史上此处定义了 13 个 ``_hover_bg / _text_hover / _desc_color / ...``
# 私有函数。重构后统一迁到 ``core/state_palette.py``，组件只用 ``StatePalette``
# 高层 API，不再重复这套 variant × color × theme × state 查找表。
#
# 迁移映射（保留备忘，代码中无直接调用）：
#   _bg_role_color(theme)                    → StatePalette.bg(v, c, theme, "resting")
#   _faded_resting_bg(theme)                 → StatePalette.bg("faded", c, theme, "resting")
#   _hover_bg(variant, color, theme)         → StatePalette.bg(variant, color, theme, "hover")
#   _hover_border(variant, color, theme)     → StatePalette.border(variant, color, theme, "hover")
#   _text_default(theme)                     → StatePalette.text_default(theme)
#   _text_hover(variant, color, theme)       → StatePalette.text(variant, color, theme, "hover")
#   _desc_color(theme)                       → StatePalette.text_description(theme)
#   _shortcut_border(theme)                  → StatePalette.shortcut_border(theme)
#   _selected_indicator_color(v, c, theme)   → StatePalette.selected_indicator(v, c, theme)
#   _divider_color(theme)                    → StatePalette.divider(theme)


# ============================================================
# ListboxItem
# ============================================================


class ListboxItem(_ItemPaletteMixin, _ItemSlotsMixin, QAbstractButton):
    """单个列表项，继承 QAbstractButton。

    样式由父 Listbox 经 apply_style 注入，用户不要手动调。

    Attributes:
        foreground_changed: 标题前景色变化时发送当前颜色。
    """

    HOVER_ANIM_DURATION = 150
    SELECT_ANIM_DURATION = 150

    activated = Signal(str)
    selected_changed = Signal(bool)
    foreground_changed = Signal(QColor)

    def __init__(
        self,
        title: str = "",
        *,
        key: str | None = None,
        description: str = "",
        start_content: str | QWidget | None = None,
        end_content: str | QWidget | None = None,
        shortcut: str = "",
        is_disabled: bool = False,
        show_divider: bool = False,
        parent=None,
        _inline_title: bool = False,
    ):
        """初始化一个列表项。

        Args:
            title: 主标题文案。
            key: 唯一标识；缺省时回落到 title 或自动生成 id。
            description: 副标题（描述）文案，空则不显示。
            start_content: 前置内容（SVG 名/路径或 QWidget）。
            end_content: 后置内容（SVG 名/路径或 QWidget）；存在时隐藏选中对勾槽。
            shortcut: 快捷键标记文案。
            is_disabled: 是否禁用。
            show_divider: 是否在项底部绘制分隔线。
            parent: 父控件。
            _inline_title: 是否允许直接在行上绘制纯文本标题。
        """
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, self.sizePolicy().verticalPolicy())
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAttribute(Qt.WA_Hover, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCheckable(True)

        # 数据
        self._title = title
        self._key = key if key is not None else (title if title else f"item_{id(self)}")
        self._description = description
        self._shortcut = shortcut
        self._show_divider = show_divider
        self._is_disabled = is_disabled

        # 状态
        self._is_hover = False
        self._is_focused = False
        # 仅记录键盘导航(Tab/方向键)进入的 focus,用于无条件给视觉反馈
        self._is_keyboard_focused = False
        self._is_selected = False

        # 由父 Listbox 注入：返回 True 时本次点击不切 checked、不发 activated
        # （用于必选场景下从源头堵截“取消最后一项”）
        self._toggle_guard = None

        # 父 Listbox 注入的样式
        self._variant = "solid"
        self._color = "default"
        self._size = "md"
        self._radius = "sm"
        self._theme = ThemeProvider.instance().current_theme
        self._has_listbox_style = False
        self._tracks_standalone_theme = False
        self._disable_animation = False
        self._hide_selected_icon = False  # 对齐 HeroUI 源码 hideSelectedIcon=false：默认显示对勾
        self._highlight_on_focus = False
        # selection 行为
        self._selectable = True

        # 当前过渡色（tween 改这两个，paintEvent / 字色直接读）
        self._cur_bg = QColor(0, 0, 0, 0)
        self._cur_border = QColor(0, 0, 0, 0)
        self._cur_text = StatePalette.text_default(self._theme)
        self._cur_indicator_alpha = (
            0.0  # 选中勾外层透明度（用于淡出，paint_animated_check 内部走 progress）
        )
        self._bg_anim_runner = None
        self._border_anim_runner = None
        self._text_anim_runner = None
        self._indicator_anim_runner = None

        # 首次播放描勾或擦除时才分配控制器和定时器。
        self._check_anim: CheckDrawAnimation | None = None

        # 内部布局：HBox = [start_content] [wrapper(title/description)] [shortcut] [end_content / selectedIcon]
        self._h: QHBoxLayout | None = None

        # start_content 槽（QWidget 或 SVG 名/路径，str 时内部包成 QLabel + pixmap）；
        # 前后置图标槽、描述、快捷键和对勾槽按需创建。
        self._start_label: QLabel | None = None
        self._start_widget: QWidget | None = None
        self._start_src: str | None = None

        # wrapper: title + description
        self._wrap_v: QVBoxLayout | None = None
        self._title_widget: _ElidedText | None = None
        self._title_font = None
        self._inline_paint_text = None
        self._desc_label: _ElidedText | None = None

        # shortcut 标记（有文案时才创建）
        self._shortcut_label: Text | None = None

        # end_content 槽（SVG 名时才创建 QLabel）
        self._end_label: QLabel | None = None
        self._end_widget: QWidget | None = None
        self._end_src: str | None = None

        # 布局占位保留右端对勾的位置，实际图标由行自身绘制。
        self._check_slot: QSpacerItem | None = None
        self._inline_check_width = 0

        self._inline_title_accessible_name = (
            _inline_title
            and not (
                description or shortcut or start_content is not None or end_content is not None
            )
            and not self._needs_title_layout(title)
        )
        if self._inline_title_accessible_name:
            self.setAccessibleName(title)
            self._apply_font()
            FontProvider.instance().register(self)
        else:
            self._ensure_content_layout()
        if self._description:
            self._ensure_desc_label()
        if self._shortcut:
            self._ensure_shortcut_label()

        # 设置初始 content
        if start_content is not None:
            self.set_start_content(start_content)
        if end_content is not None:
            self.set_end_content(end_content)

        # 初次同步
        self._set_disabled(is_disabled)

        # 监听 toggled（Listbox 单/多选模式下 emit 选中切换）
        self.toggled.connect(self._on_toggled)

    # ------------------------------------------------------------
    # 公共属性
    # ------------------------------------------------------------
    def key(self) -> str:
        """返回本项的唯一标识 key。

        Returns:
            str: 当前 key。
        """
        return self._key

    def set_key(self, key: str):
        """设置本项的唯一标识 key。

        Args:
            key: 新的唯一标识字符串。
        """
        self._key = key

    def title(self) -> str:
        """返回主标题文案。

        Returns:
            str: 当前标题。
        """
        return self._title

    def foreground_color(self) -> QColor:
        """读取标题当前的前景色。

        Returns:
            包含悬停、选中和动画过渡状态的颜色副本。
        """
        return QColor(self._cur_text)

    def set_title(self, t: str):
        """设置主标题文案。

        Args:
            t: 新标题；同步更新标题标签显示。
        """
        if self._inline_title_accessible_name and self.accessibleName() == self._title:
            self.setAccessibleName(t)
        self._title = t
        if self._h is None:
            if self._needs_title_layout(t):
                self._ensure_content_layout()
            else:
                self._inline_paint_text = None
                self.updateGeometry()
                self.update()
                return
        self._title_widget.setText(t)
        self._refresh_shortcut_visibility()

    def description(self) -> str:
        """返回副标题（描述）文案。

        Returns:
            str: 当前描述；空串表示无描述。
        """
        return self._description

    def set_description(self, d: str):
        """设置副标题（描述）文案。

        Args:
            d: 新描述；为空则隐藏描述标签。
        """
        self._description = d
        if d:
            label = self._ensure_desc_label()
            label.setText(d)
            label.setVisible(True)
        elif self._desc_label is not None:
            self._desc_label.setText(d)
            self._desc_label.setVisible(False)

    def shortcut_text(self) -> str:
        """返回快捷键标记文案。

        Returns:
            str: 当前快捷键文案。
        """
        return self._shortcut

    def set_shortcut(self, s: str):
        """设置快捷键标记文案。

        Args:
            s: 新快捷键文案；为空则隐藏快捷键标签。
        """
        self._shortcut = s
        if s:
            label = self._ensure_shortcut_label()
            label.setText(s)
        elif self._shortcut_label is not None:
            self._shortcut_label.setText(s)
        self._refresh_shortcut_visibility()

    def is_disabled(self) -> bool:
        """返回是否处于禁用态。

        Returns:
            bool: True 表示已禁用（不可点击/不可选中）。
        """
        return self._is_disabled

    def set_disabled(self, v: bool):
        """设置是否禁用本项。

        Args:
            v: True 禁用，False 启用。
        """
        self._set_disabled(v)

    def _set_disabled(self, v: bool):
        """内部：真正落实禁用态（更新 enabled / 光标 / 重绘）。

        Args:
            v: True 禁用，False 启用。
        """
        self._is_disabled = bool(v)
        self.setEnabled(not self._is_disabled)
        if self._is_disabled:
            self.setCursor(Qt.ForbiddenCursor)
        else:
            self.setCursor(Qt.PointingHandCursor)
        self.update()

    def is_selected(self) -> bool:
        """返回当前是否被选中。

        Returns:
            bool: True 表示选中。
        """
        return self._is_selected

    def set_selected(self, v: bool):
        """以编程方式设置选中态（不触发 toggled，由父 Listbox 控制）。

        Args:
            v: True 设为选中，False 取消选中。
        """
        v = bool(v)
        if v == self._is_selected:
            return
        self._is_selected = v
        # 与 isChecked 保持一致（不发 toggled —— 由父 Listbox 控制）
        self.blockSignals(True)
        self.setChecked(v)
        self.blockSignals(False)
        # 选中态变化：驱动对勾描边动画
        self._update_check(v)
        self._refresh_palette(animated=not self._disable_animation)
        self.selected_changed.emit(v)

    def show_divider(self) -> bool:
        """是否显示底部分隔线。

        Returns:
            bool: True 表示绘制分隔线。
        """
        return self._show_divider

    def set_show_divider(self, v: bool):
        """设置是否显示底部分隔线（同时重算高度）。

        Args:
            v: True 显示分隔线。
        """
        self._show_divider = bool(v)
        self.update()
        # 高度需重算
        self.updateGeometry()

    def set_start_content(self, content: str | QWidget | None):
        """设置前置内容（SVG 名/路径或 QWidget）。

        Args:
            content: SVG 名/路径字符串、QWidget，或 None 清空。
        """
        # 清旧
        if self._start_widget is not None and self._start_widget is not self._start_label:
            self._h.removeWidget(self._start_widget)
            safe_delete(self._start_widget)
            self._start_widget = None
        self._start_src = None
        if self._start_label is not None:
            self._start_label.hide()

        if content is None:
            return
        self._ensure_content_layout()
        if isinstance(content, str):
            self._start_src = content
            label = self._ensure_start_label()
            self._refresh_start_pixmap()
            label.show()
        elif isinstance(content, QWidget):
            self._start_widget = content
            self._h.insertWidget(0, content, 0, Qt.AlignVCenter)
        self._update_layout_spacing()

    def set_end_content(self, content: str | QWidget | None):
        """设置后置内容（SVG 名/路径或 QWidget）。

        Args:
            content: SVG 名/路径字符串、QWidget，或 None 清空（并恢复选中对勾槽）。

        Note:
            传入内容时会隐藏右侧 selectedIcon 占位槽。
        """
        if self._end_widget is not None and self._end_widget is not self._end_label:
            self._h.removeWidget(self._end_widget)
            safe_delete(self._end_widget)
            self._end_widget = None
        self._end_src = None
        if self._end_label is not None:
            self._end_label.hide()

        if content is None:
            self._refresh_check_slot()
            self._update_layout_spacing()
            return
        self._ensure_content_layout()
        if isinstance(content, str):
            self._end_src = content
            self._refresh_check_slot()
            label = self._ensure_end_label()
            self._refresh_end_pixmap()
            label.show()
        elif isinstance(content, QWidget):
            self._end_widget = content
            self._refresh_check_slot()
            self._h.addWidget(content, 0, Qt.AlignVCenter)
        else:
            self._refresh_check_slot()
        self._update_layout_spacing()

    # ------------------------------------------------------------
    # 父 Listbox 注入样式
    # ------------------------------------------------------------
    def apply_style(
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
        """由父 Listbox 注入并套用统一样式。

        Args:
            variant: 视觉变体（如 solid / light / flat）。
            color: 主题色名（如 default / primary）。
            size: 尺寸档位（sm / md / lg）。
            radius: 圆角档位。
            theme: 主题（light / dark）。
            disable_animation: 是否关闭过渡动画。
            hide_selected_icon: 是否隐藏选中勾选图标。
            highlight_on_focus: 聚焦时是否高亮。
            selectable: 本条是否可选中。
        """
        self._variant = variant
        self._color = color
        self._size = size
        self._radius = radius
        self._has_listbox_style = True
        self._set_effective_theme(theme)
        self._disable_animation = disable_animation
        if disable_animation:
            self._finish_check()
        self._hide_selected_icon = hide_selected_icon
        self._highlight_on_focus = highlight_on_focus
        self._selectable = selectable

        self._apply_size()
        self._refresh_pixmap_color()
        self._refresh_palette(animated=False)
        self.update()

    def _set_effective_theme(self, theme: str) -> None:
        """同步行及内置标签所用的主题。

        Args:
            theme: 列表项的有效主题名。
        """
        if self._theme == theme:
            return
        self._theme = theme
        for label in (self._title_widget, self._desc_label, self._shortcut_label):
            if label is not None:
                label.set_theme(theme)

    def _apply_standalone_theme(self, theme: str) -> None:
        """更新独立行主题并结束旧颜色过渡。

        Args:
            theme: 更新后的全局主题名。
        """
        if self._has_listbox_style or self._theme == theme:
            return
        self._set_effective_theme(theme)
        self._apply_size()
        self._refresh_palette(animated=False)

    def showEvent(self, event) -> None:
        """首次独立显示时启用全局主题跟随。

        Args:
            event: Qt 显示事件。
        """
        super().showEvent(event)
        self._apply_title_stylesheet()
        if self._has_listbox_style or self._tracks_standalone_theme:
            return
        provider = ThemeProvider.instance()
        provider.theme_changed.connect(self._apply_standalone_theme)
        self._tracks_standalone_theme = True
        self._set_effective_theme(provider.current_theme)
        self._apply_size()
        self._refresh_palette(animated=False)

    # ------------------------------------------------------------
    # 尺寸与字体
    # ------------------------------------------------------------
    def _size_cfg(self) -> dict:
        """取当前 size 对应的尺寸配置表。

        Returns:
            dict: LISTBOX_SIZES 中对应档位的配置；缺省回落 md。
        """
        return LISTBOX_SIZES.get(self._size, LISTBOX_SIZES["md"])

    def _resolved_item_radius(self, cfg: dict) -> float:
        """绘制圆角：父 Listbox 显式给了 radius 就用它，否则回落到 size token。"""
        r = getattr(self, "_radius", None)
        if not r:
            return float(cfg["item_radius"])
        if r == "full":
            return min(self.width(), self.height()) / 2.0
        px = RADIUS.get(r)
        if px is None:
            return float(cfg["item_radius"])
        try:
            return float(str(px).rstrip("px"))
        except ValueError:
            return float(cfg["item_radius"])

    def _apply_size(self):
        """按当前 size 配置套用 layout margin / 字号 / 字重 / 快捷键样式并刷新几何。"""
        cfg = self._size_cfg()
        if self._h is None:
            self._apply_font()
            self._refresh_check_slot()
            self._inline_paint_text = None
            self.updateGeometry()
            return

        # 设置 layout margins
        self._h.setContentsMargins(
            cfg["item_padding_x"],
            cfg["item_padding_y"],
            cfg["item_padding_x"],
            cfg["item_padding_y"],
        )
        self._h.setSpacing(cfg["item_gap"])

        # 字体：Text 统一 set_size，走 FontProvider 同源
        self._title_label.set_size(cfg["title_font_size"])
        self._title_label.set_weight("normal")

        if self._desc_label is not None:
            self._desc_label.set_size(cfg["desc_font_size"])
            self._desc_label.set_color(StatePalette.text_description(self._theme).name())

        # shortcut：Text 负责字号/颜色；border/padding 走完整 QSS 重写（Text 下一次
        # _apply_color 会覆写，所以这里不走 set_color 而是手写全套）。
        if self._shortcut_label is not None:
            self._shortcut_label.set_size(cfg["shortcut_font_size"])
            self._shortcut_label.set_color(StatePalette.text_description(self._theme).name())
            self._shortcut_label.setStyleSheet(
                f"color: {StatePalette.text_description(self._theme).name()};"
                f" border: 1px solid {StatePalette.shortcut_border(self._theme).name()};"
                f" border-radius: {RADIUS['sm']};"
                f" padding: 0 4px;"
                f" background: transparent;"
            )

        self._refresh_check_slot()
        self._update_layout_spacing()
        self.updateGeometry()

    def _refresh_check_slot(self):
        """按状态决定右侧 selectedIcon 槽位显隐与宽度（与 _paint_check 规则一致）。"""
        cfg = self._size_cfg()
        box = int(cfg["selected_icon_size"] * 1.6)
        will_show_check = (
            self._selectable
            and not self._hide_selected_icon
            and self._end_widget is None
            and self._end_src is None
        )
        if self._h is None:
            self._inline_check_width = box + cfg["item_gap"] if will_show_check else 0
            self._inline_paint_text = None
            return
        if will_show_check:
            width = box + self._h.spacing()
            if self._check_slot is None:
                self._check_slot = QSpacerItem(
                    width, box, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum
                )
                self._h.addSpacerItem(self._check_slot)
            elif self._check_slot.sizeHint().width() != width:
                self._check_slot.changeSize(
                    width, box, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum
                )
                self._h.invalidate()
        elif self._check_slot is not None:
            self._h.removeItem(self._check_slot)
            self._check_slot = None

    def _update_layout_spacing(self):
        """根据 description / shortcut 是否存在刷新可见性与几何尺寸。"""
        # 没有 description 时把 wrap 缩成单行高度
        if self._desc_label is not None:
            self._desc_label.setVisible(bool(self._description))
        self._refresh_shortcut_visibility()
        # 强制刷新尺寸
        self.updateGeometry()

    def resizeEvent(self, event):
        """调整尺寸后重新判断快捷键是否放得下。

        Args:
            event: Qt 尺寸调整事件。
        """
        super().resizeEvent(event)
        self._inline_paint_text = None
        self._refresh_shortcut_visibility()

    def changeEvent(self, event):
        """在布局方向、边距或样式变化后刷新标题。

        Args:
            event: Qt 状态变更事件。
        """
        self._inline_paint_text = None
        super().changeEvent(event)
        if event.type() == QEvent.Type.StyleChange:
            self._apply_title_stylesheet()

    def _apply_title_stylesheet(self) -> None:
        """让调用方的样式表按原有标签规则生效。"""
        if getattr(self, "_title_font", None) is None:
            return
        if _without_scrollbar_stylesheet(QApplication.instance().styleSheet()).strip():
            self._ensure_content_layout()
            return
        widget = self
        while widget is not None:
            if widget.styleSheet():
                self._ensure_content_layout()
                return
            widget = widget.parentWidget()

    # ------------------------------------------------------------
    # icon pixmap 着色
    # ------------------------------------------------------------
    def _refresh_pixmap_color(self):
        """刷新 start / end 两个 icon 的着色 pixmap。"""
        self._refresh_start_pixmap()
        self._refresh_end_pixmap()

    def _refresh_start_pixmap(self):
        """按当前文字色重绘 start_content 的 SVG 图标。"""
        if self._start_src is None:
            return
        cfg = self._size_cfg()
        size = cfg["title_font_size"] + 2
        c = self._cur_text if self._cur_text.isValid() else StatePalette.text_default(self._theme)
        pix = load_svg_icon(self._start_src, size=size, color=c)
        label = self._ensure_start_label()
        label.setPixmap(pix)
        label.setFixedSize(size, size)

    def _refresh_end_pixmap(self):
        """按当前文字色重绘 end_content 的 SVG 图标。"""
        if self._end_src is None:
            return
        cfg = self._size_cfg()
        size = cfg["title_font_size"] + 2
        c = self._cur_text if self._cur_text.isValid() else StatePalette.text_default(self._theme)
        pix = load_svg_icon(self._end_src, size=size, color=c)
        label = self._ensure_end_label()
        label.setPixmap(pix)
        label.setFixedSize(size, size)

    # ------------------------------------------------------------
    # 状态变化
    # ------------------------------------------------------------
    def enterEvent(self, e):
        """鼠标进入：标记 hover 并刷新调色板（带过渡）。"""
        super().enterEvent(e)
        # disabled 也记录 hover —— _refresh_palette 会用一个"减弱版"hover bg
        # 给视觉反馈("我知道你在 hover 我,但我点不动"),观感比完全不响应好。
        # 字色/对勾仍走 disabled 默认(由 _is_active 拦截)。
        self._is_hover = True
        self._refresh_palette(animated=not self._disable_animation)

    def leaveEvent(self, e):
        """鼠标离开：清除 hover 并刷新调色板（带过渡）。"""
        super().leaveEvent(e)
        self._is_hover = False
        self._refresh_palette(animated=not self._disable_animation)

    def focusInEvent(self, e):
        """获得焦点：记录 keyboard focus 并视情况刷新调色板。"""
        super().focusInEvent(e)
        self._is_focused = True
        # 键盘/Tab 等非鼠标来源进入 focus 时,无条件给 hover 同款视觉,
        # 让用户用方向键导航能看到"我现在在哪"
        reason = e.reason()
        self._is_keyboard_focused = reason not in (
            Qt.MouseFocusReason,
            Qt.PopupFocusReason,
        )
        if self._highlight_on_focus or self._is_keyboard_focused:
            self._refresh_palette(animated=not self._disable_animation)

    def focusOutEvent(self, e):
        """失去焦点：清除 focus 标记并视情况刷新调色板。"""
        super().focusOutEvent(e)
        self._is_focused = False
        was_kb = self._is_keyboard_focused
        self._is_keyboard_focused = False
        if self._highlight_on_focus or was_kb:
            self._refresh_palette(animated=not self._disable_animation)

    def _on_toggled(self, checked: bool):
        """toggled 信号槽：仅在 selectable 模式下同步选中态与对勾动画。

        Args:
            checked: QAbstractButton 切换后的 check 状态。
        """
        # 只在 selectable 模式下当作选中态变化
        if not self._selectable:
            return
        self._is_selected = checked
        self._update_check(checked)
        self._refresh_palette(animated=not self._disable_animation)
        self.selected_changed.emit(checked)

    def _update_check(self, checked: bool) -> None:
        """按选中状态创建或更新对勾动画。

        Args:
            checked: 列表项当前是否选中。
        """
        if self._disable_animation:
            self._finish_check()
            return
        if self._check_anim is None:
            self._check_anim = CheckDrawAnimation(
                self,
                on_step=lambda _progress: self.update(),
                duration_in=400,
                duration_out=120,
                delay_in=80,
                draw_out=True,
                easing_out=QEasingCurve.Type.OutCubic,
            )
            if not checked:
                # 从无动画的选中态切换回来时，仍从完整对勾开始擦除。
                self._check_anim.set_immediate(True)
        self._check_anim.play(checked)

    def _finish_check(self) -> None:
        """结束当前过渡，按已选状态绘制对勾。"""
        if self._check_anim is not None:
            self._check_anim.set_immediate(self._is_selected)
        self.update()

    def mouseReleaseEvent(self, e):
        """鼠标释放：处理守卫拦截与 activated 发射。

        Note:
            若父 Listbox 的 toggle_guard 返回 True，则吞掉本次点击（不 toggle、不 emit）。
        """
        # 点击进入背错，还原不在本 item rect 内的释放：按默认走
        in_rect = self.rect().contains(
            e.position().toPoint() if hasattr(e, "position") else e.pos()
        )
        # 守卫拦截：起父问“这次点击该不该被拒”
        if (
            in_rect
            and not self._is_disabled
            and callable(self._toggle_guard)
            and self._toggle_guard(self)
        ):
            # 不调 super 避免 QAbstractButton 默认 toggle；也不发 activated
            e.accept()
            return
        super().mouseReleaseEvent(e)
        if not self._is_disabled and in_rect:
            self.activated.emit(self._key)

    def keyPressEvent(self, e):
        """键盘事件：方向键/Home/End 转发给父 Listbox，Enter/Space 走默认。

        Args:
            e: QKeyEvent。
        """
        # 方向键 / Home / End 转发给父 Listbox（焦点在 item 上时由这里兜住，
        # 否则 QAbstractButton 默认会把方向键交给 Qt 焦点链跳走）
        key = e.key()
        if key in (Qt.Key_Down, Qt.Key_Up, Qt.Key_Home, Qt.Key_End):
            lb = self._find_listbox()
            if lb is not None and hasattr(lb, "handle_nav_key"):
                if lb.handle_nav_key(key):
                    e.accept()
                    return
        # Enter / Space 让 QAbstractButton 默认处理（自带 click → mouseReleaseEvent → activated）
        super().keyPressEvent(e)

    def _find_listbox(self):
        """沿父链向上查找最近的 Listbox 实例（可能是直接父或隔着 Section）。

        Returns:
            Listbox | None: 找到的 Listbox 或 None。
        """
        # 顺着父链找最近的 Listbox（可能是直接父，也可能隔着 ListboxSection / 内部容器）
        from .listbox import Listbox  # 局部 import 防循环

        p = self.parent()
        while p is not None:
            if isinstance(p, Listbox):
                return p
            p = p.parent()
        return None

    # ------------------------------------------------------------
    # 绘制
    # ------------------------------------------------------------
    def paintEvent(self, e):
        """重绘：绘制背景 / 边框 / 选中对勾 / 分隔线（禁用态降低不透明度）。"""
        check_progress = 0.0
        if self._cur_indicator_alpha > 0.001 and (
            self._check_slot is not None or self._inline_check_width
        ):
            check_progress = (
                float(self._is_selected) if self._check_anim is None else self._check_anim.progress
            )
        draw_check = check_progress > 0.001
        if not (
            self._cur_bg.alpha() or self._cur_border.alpha() or self._show_divider or draw_check
        ):
            if self._h is None and self._title:
                painter = QPainter(self)
                self._paint_inline_title(painter)
                painter.end()
            return
        if self._is_disabled:
            opacity = 0.5
        else:
            opacity = 1.0

        cfg = self._size_cfg()
        item_radius = self._resolved_item_radius(cfg)

        rect = self.rect()
        # 留出 divider 的位置
        body_rect = QRect(rect)
        if self._show_divider:
            body_rect.setHeight(rect.height() - cfg["divider_height"] - cfg["divider_margin_bot"])

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setOpacity(opacity)

        # 背景 (圆角)
        if self._cur_bg.alpha() > 0:
            path = QPainterPath()
            path.addRoundedRect(body_rect.adjusted(0, 0, 0, 0), item_radius, item_radius)
            p.fillPath(path, self._cur_bg)

        # 边框（仅当颜色非透明时）
        if self._cur_border.alpha() > 0:
            border_w = 2 if self._variant == "bordered" else 1
            p.setPen(self._cur_border)
            from PySide6.QtGui import QPen

            pen = QPen(self._cur_border)
            pen.setWidth(border_w)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            inset = border_w / 2
            p.drawRoundedRect(
                body_rect.adjusted(int(inset), int(inset), -int(inset), -int(inset)),
                max(0.0, item_radius - inset),
                max(0.0, item_radius - inset),
            )

        # 选中指示标记 (selectedIcon)：右侧画一个小勾
        if draw_check:
            self._paint_check(p, cfg, check_progress)

        # 分隔线
        if self._show_divider:
            divider_y = body_rect.bottom() + cfg["divider_margin_bot"]
            from PySide6.QtGui import QPen

            pen = QPen(StatePalette.divider(self._theme))
            pen.setWidth(cfg["divider_height"])
            p.setPen(pen)
            p.setOpacity(opacity)
            p.drawLine(body_rect.left(), divider_y, body_rect.right(), divider_y)

        if self._h is None:
            p.setOpacity(1.0)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            self._paint_inline_title(p, clip=True)
        p.end()

    def _paint_check(self, p: QPainter, cfg: dict, progress: float):
        """在对勾槽内绘制选中标记。

        Args:
            p: 列表项当前的绘制器。
            cfg: 列表项尺寸配置。
            progress: 对勾路径的绘制进度，范围为 0 到 1。
        """
        if self._h is None:
            space = self._inline_content_rect(cfg)
            if self.layoutDirection() == Qt.LayoutDirection.LeftToRight:
                space.setLeft(space.right() - self._inline_check_width + 1)
        else:
            space = self._check_slot.geometry()
        side = int(cfg["selected_icon_size"] * 1.6)
        x = space.x()
        if self.layoutDirection() == Qt.LayoutDirection.LeftToRight:
            x += cfg["item_gap"]
        slot = QRect(x, space.y() + (space.height() - side) // 2, side, side)
        c = QColor(StatePalette.selected_indicator(self._variant, self._color, self._theme))
        paint_animated_check(
            p,
            slot,
            c,
            progress=progress,
            opacity=self._cur_indicator_alpha,
        )
