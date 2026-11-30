"""ListboxItem — 列表项（可选中、可禁用、可带 icon/快捷键）。"""

from __future__ import annotations

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFontMetrics,
    QPainter,
    QPainterPath,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ...animation import (
    CheckDrawAnimation,
    paint_animated_check,
    tween_value,
)
from ...core import StatePalette
from ...themes import LISTBOX_SIZES, RADIUS
from ...utils import aligned_color_pair, load_svg_icon, safe_delete
from ..text import Text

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


class ListboxItem(QAbstractButton):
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
        """
        super().__init__(parent)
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
        self._theme = "light"
        self._disable_animation = False
        self._hide_selected_icon = False  # 对齐 HeroUI 源码 hideSelectedIcon=false：默认显示对勾
        self._highlight_on_focus = False
        # selection 行为
        self._selectable = True

        # 当前过渡色（tween 改这两个，paintEvent / 字色直接读）
        self._cur_bg = QColor(0, 0, 0, 0)
        self._cur_border = QColor(0, 0, 0, 0)
        self._cur_text = StatePalette.text_default("light")
        self._cur_indicator_alpha = (
            0.0  # 选中勾外层透明度（用于淡出，paint_animated_check 内部走 progress）
        )
        self._bg_anim_runner = None
        self._border_anim_runner = None
        self._text_anim_runner = None
        self._indicator_anim_runner = None

        # 选中勾的"按路径描出 / 反向擦除"动画
        # - 选中: progress 0 → 1（带 delay_in 让背景先铺开再描勾）
        # - 取消: progress 1 → 0（按原路径反向把勾擦掉，节奏要明显快于描出，
        #         避免"勾还在 hover 退出动画就开始消失"的体验拖沓）
        # 由 CheckDrawAnimation 的 draw_out=True 启用反向擦除；外层不再走 alpha 淡出。
        # easing_out 用 OutCubic（"快出慢收"），让擦除节奏与 in 段对称。
        from PySide6.QtCore import QEasingCurve

        self._check_anim = CheckDrawAnimation(
            self,
            on_step=lambda v: self.update(),
            duration_in=400,
            duration_out=120,
            delay_in=80,
            draw_out=True,
            easing_out=QEasingCurve.Type.OutCubic,
        )

        # 内部布局：HBox = [start_content] [wrapper(title/description)] [shortcut] [end_content / selectedIcon]
        self._h = QHBoxLayout(self)
        self._h.setContentsMargins(0, 0, 0, 0)  # padding 由 _content_margins 决定（见 _apply_size）
        self._h.setSpacing(0)

        # start_content 槽（QWidget 或 SVG 名/路径，str 时内部包成 QLabel + pixmap）
        self._start_label = QLabel(self)
        self._start_label.setAttribute(Qt.WA_TranslucentBackground, True)
        self._start_label.hide()
        self._h.addWidget(self._start_label, 0, Qt.AlignVCenter)
        self._start_widget: QWidget | None = None
        self._start_src: str | None = None

        # wrapper: title + description
        self._wrap = QWidget(self)
        self._wrap.setAttribute(Qt.WA_TranslucentBackground, True)
        self._wrap_v = QVBoxLayout(self._wrap)
        self._wrap_v.setContentsMargins(0, 0, 0, 0)
        self._wrap_v.setSpacing(0)
        self._title_label = Text(self._title, parent=self._wrap, selectable=False)
        self._title_label.setAttribute(Qt.WA_TranslucentBackground, True)
        self._desc_label = Text(self._description, parent=self._wrap, selectable=False)
        self._desc_label.setAttribute(Qt.WA_TranslucentBackground, True)
        self._wrap_v.addWidget(self._title_label)
        self._wrap_v.addWidget(self._desc_label)
        if not self._description:
            self._desc_label.hide()
        self._h.addWidget(self._wrap, 1)

        # shortcut 标记
        self._shortcut_label = Text(self._shortcut, parent=self, selectable=False)
        self._shortcut_label.setAttribute(Qt.WA_TranslucentBackground, True)
        if not self._shortcut:
            self._shortcut_label.hide()
        self._h.addWidget(self._shortcut_label, 0, Qt.AlignVCenter)

        # end_content 槽
        self._end_label = QLabel(self)
        self._end_label.setAttribute(Qt.WA_TranslucentBackground, True)
        self._end_label.hide()
        self._h.addWidget(self._end_label, 0, Qt.AlignVCenter)
        self._end_widget: QWidget | None = None
        self._end_src: str | None = None

        # selectedIcon 占位槽 —— 用一个空 QWidget 占住对勾画的位置，
        # 让 wrapper / shortcut / end_content 的 layout 自动避开（不会重叠）。
        # 只在"会画对勾"的场景显示（selectable + hide_selected_icon=False + 没 end_content），
        # 其他时候 hide()。paintEvent 里 `_paint_check` 直接画到这个槽的 geometry。
        self._check_slot = QWidget(self)
        self._check_slot.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._check_slot.setAttribute(Qt.WA_TranslucentBackground, True)
        self._check_slot.hide()
        self._h.addWidget(self._check_slot, 0, Qt.AlignVCenter)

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
        self._title = t
        self._title_label.setText(t)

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
        self._desc_label.setText(d)
        self._desc_label.setVisible(bool(d))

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
        self._shortcut_label.setText(s)
        self._shortcut_label.setVisible(bool(s))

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
        if self._disable_animation:
            self._check_anim.set_immediate(v)
        else:
            self._check_anim.play(v)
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
        self._start_label.hide()

        if content is None:
            return
        if isinstance(content, str):
            self._start_src = content
            self._refresh_start_pixmap()
            self._start_label.show()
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
        self._end_label.hide()

        if content is None:
            self._update_layout_spacing()
            self._refresh_check_slot()
            return
        if isinstance(content, str):
            self._end_src = content
            self._refresh_end_pixmap()
            self._end_label.show()
        elif isinstance(content, QWidget):
            self._end_widget = content
            # 插在 _check_slot 之前（_check_slot 永远在最右），确保 end_content
            # 占据用户视觉关注的 endContent 槽位、selectedIcon 占位被 hide。
            slot_idx = self._h.indexOf(self._check_slot)
            insert_idx = slot_idx if slot_idx >= 0 else self._h.count()
            self._h.insertWidget(insert_idx, content, 0, Qt.AlignVCenter)
        self._update_layout_spacing()
        self._refresh_check_slot()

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
        self._theme = theme
        self._disable_animation = disable_animation
        if disable_animation:
            self._check_anim.set_immediate(self._is_selected)
        self._hide_selected_icon = hide_selected_icon
        self._highlight_on_focus = highlight_on_focus
        self._selectable = selectable

        self._apply_size()
        self._refresh_pixmap_color()
        self._refresh_palette(animated=False)
        self.update()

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

        self._desc_label.set_size(cfg["desc_font_size"])
        self._desc_label.set_color(StatePalette.text_description(self._theme).name())

        # shortcut：Text 负责字号/颜色；border/padding 仍走 QSS
        # （Text.set_color 会重写整个 stylesheet，所以 border 要走 contentsMargins+另外 paint，
        # 但这里为了保持 1px 边框观感不变，后续用 setProperty 传递 ——
        # 最简单的做法是在 set_color 之后追加 styleSheet。）
        self._shortcut_label.set_size(cfg["shortcut_font_size"])
        self._shortcut_label.set_color(StatePalette.text_description(self._theme).name())
        # set_color 以后 Text 的 styleSheet 存下了 color/background/selection-*，
        # 另外追加一个外部 QSS（同个 QLabel 只能 setStyleSheet 一次，
        # 所以干脆在这里完整重写 —— Text 下一次 _apply_color 会覆写，
        # 为了避免折腰这里不走 set_color 而是直接 setStyleSheet 手制全套）
        self._shortcut_label.setStyleSheet(
            f"color: {StatePalette.text_description(self._theme).name()};"
            f" border: 1px solid {StatePalette.shortcut_border(self._theme).name()};"
            f" border-radius: {RADIUS['sm']};"
            f" padding: 0 4px;"
            f" background: transparent;"
        )

        self._update_layout_spacing()
        self._refresh_check_slot()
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
        if will_show_check:
            self._check_slot.setFixedSize(box, box)
            self._check_slot.show()
        else:
            self._check_slot.hide()

    def _update_layout_spacing(self):
        """根据 description / shortcut 是否存在刷新可见性与几何尺寸。"""
        # 没有 description 时把 wrap 缩成单行高度
        self._desc_label.setVisible(bool(self._description))
        self._shortcut_label.setVisible(bool(self._shortcut))
        # 强制刷新尺寸
        self.updateGeometry()

    def sizeHint(self) -> QSize:
        """返回推荐尺寸（高度含 title/description 与 divider，宽度估算）。

        Returns:
            QSize: 推荐宽高。
        """
        cfg = self._size_cfg()
        # 基础高度 = title font + 上下 padding；有 description 时再加 desc 行
        title_h = QFontMetrics(self._title_label.font()).height()
        h = title_h + cfg["item_padding_y"] * 2
        if self._description:
            desc_h = QFontMetrics(self._desc_label.font()).height()
            h += desc_h
        # 估算宽度（不强求精确，layout 会自己拉伸）
        w = self._title_label.sizeHint().width() + cfg["item_padding_x"] * 2 + 32
        if self._show_divider:
            h += cfg["divider_margin_bot"] + cfg["divider_height"]
        return QSize(max(w, 80), h)

    def minimumSizeHint(self) -> QSize:
        """返回最小尺寸（等同 sizeHint）。

        Returns:
            QSize: 最小宽高。
        """
        return self.sizeHint()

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
        self._start_label.setPixmap(pix)
        self._start_label.setFixedSize(size, size)

    def _refresh_end_pixmap(self):
        """按当前文字色重绘 end_content 的 SVG 图标。"""
        if self._end_src is None:
            return
        cfg = self._size_cfg()
        size = cfg["title_font_size"] + 2
        c = self._cur_text if self._cur_text.isValid() else StatePalette.text_default(self._theme)
        pix = load_svg_icon(self._end_src, size=size, color=c)
        self._end_label.setPixmap(pix)
        self._end_label.setFixedSize(size, size)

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
        if self._disable_animation:
            self._check_anim.set_immediate(checked)
        else:
            self._check_anim.play(checked)
        self._refresh_palette(animated=not self._disable_animation)
        self.selected_changed.emit(checked)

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
    # palette 计算（动画）
    # ------------------------------------------------------------
    def _is_active(self) -> bool:
        """是否处于"高亮"态（hover/focus(if highlight_on_focus)/selected）。"""
        if self._is_disabled:
            return False
        if self._is_hover:
            return True
        # 键盘导航来源的 focus 永远算 active(零配置体验)
        if self._is_keyboard_focused:
            return True
        if self._highlight_on_focus and self._is_focused:
            return True
        if self._is_selected and self._selectable:
            return True
        return False

    def _refresh_palette(self, *, animated: bool):
        """根据当前状态计算目标 bg/border/text/indicator 并启动过渡动画。

        Args:
            animated: 是否以动画过渡；False 时立即设置终值。

        Note:
            透明端颜色经 aligned_color_pair 对齐色相，避免插值经过黑色产生灰边。
        """
        active = self._is_active()
        # 目标色
        if active:
            target_bg = StatePalette.bg(self._variant, self._color, self._theme, "hover")
            target_border = StatePalette.border(self._variant, self._color, self._theme, "hover")
            target_text = StatePalette.text(self._variant, self._color, self._theme, "hover")
        elif self._is_disabled and self._is_hover:
            # disabled 但鼠标在上面:给一个"减弱版"hover 背景作为视觉反馈
            # ——告诉用户"我知道你 hover 我,但我点不动",观感比完全无反应好。
            # 字色保持 disabled 默认(不染深),对勾不显示(由 _is_active=False 决定)。
            # alpha 系数 0.75:既明显感知到 hover,又区别于正常 hover 的"可点击"暗示。
            base = StatePalette.bg(self._variant, self._color, self._theme, "hover")
            target_bg = QColor(base)
            target_bg.setAlpha(int(base.alpha() * 0.75))
            target_border = QColor(0, 0, 0, 0)
            target_text = StatePalette.text_default(self._theme)
        else:
            # 未激活：bg/border 透明（保留色相，避免插值经过黑色 → 见 _aligned_pair）
            target_bg = QColor(0, 0, 0, 0)
            target_border = QColor(0, 0, 0, 0)
            target_text = StatePalette.text_default(self._theme)

        # 选中勾的"可见开关"alpha：只受 hide_selected_icon 影响。
        # 选中态本身的视觉过渡由 _check_anim.progress 负责（描出 / 反向擦除），
        # 不让 alpha 同步淡出 —— 否则会和 progress 1→0 重叠成"双重消失"。
        target_indicator = 0.0 if self._hide_selected_icon else 1.0

        # 关键：透明色没有"色相"，直接 lerp(QColor(0,0,0,0) → 实色) 在 alpha 升起的同时 RGB
        # 也从黑色拉过去，前半段会出现一抹深灰（用户截图里就是这个效果）。
        # 解决：用 aligned_color_pair 把"透明端"的 RGB 对齐到"非透明端"的 RGB，alpha 保持 0；
        # 这样插值就是纯粹的 alpha 起伏，色相全程稳定。
        bg_start, bg_end = aligned_color_pair(self._cur_bg, target_bg)
        bd_start, bd_end = aligned_color_pair(self._cur_border, target_border)

        # 文字色：RGB 一定有效，直接 tween；但若起点是默认色、终点是 hover 色（或反过来），
        # 中间也是同色域（灰 → 彩），不会经过黑/白，体感 OK，无需对齐。
        tween_value(
            self,
            "_bg_anim_runner",
            bg_start,
            bg_end,
            self._on_bg_step,
            duration=self.HOVER_ANIM_DURATION,
            animated=animated,
        )
        tween_value(
            self,
            "_border_anim_runner",
            bd_start,
            bd_end,
            self._on_border_step,
            duration=self.HOVER_ANIM_DURATION,
            animated=animated,
        )
        tween_value(
            self,
            "_text_anim_runner",
            QColor(self._cur_text),
            QColor(target_text),
            self._on_text_step,
            duration=self.HOVER_ANIM_DURATION,
            animated=animated,
        )
        tween_value(
            self,
            "_indicator_anim_runner",
            float(self._cur_indicator_alpha),
            float(target_indicator),
            self._on_indicator_step,
            duration=self.SELECT_ANIM_DURATION,
            animated=animated,
        )

    def _on_bg_step(self, c):
        """动画步：更新当前背景色并重绘。

        Args:
            c: 当前帧的 QColor。
        """
        self._cur_bg = QColor(c)
        self.update()

    def _on_border_step(self, c):
        """动画步：更新当前边框色并重绘。

        Args:
            c: 当前帧的 QColor。
        """
        self._cur_border = QColor(c)
        self.update()

    def _on_text_step(self, c):
        """动画步：更新当前文字色并刷新图标着色与重绘。

        Args:
            c: 当前帧的 QColor。
        """
        color = QColor(c)
        changed = color != self._cur_text
        self._cur_text = color
        self._apply_text_color()
        self._refresh_pixmap_color()
        self.update()
        if changed:
            self.foreground_changed.emit(color)

    def _on_indicator_step(self, v):
        """动画步：更新选中勾透明度并重绘。

        Args:
            v: 当前帧的 indicator alpha（0~1）。
        """
        self._cur_indicator_alpha = float(v)
        self.update()

    def _apply_text_color(self):
        """把当前过渡文字色应用到标题标签（description 固定 default-500）。"""
        # title 用当前过渡色，description 总是 default-500（HeroUI menu 行为）
        self._title_label.set_color(self._cur_text.name())

    # ------------------------------------------------------------
    # 绘制
    # ------------------------------------------------------------
    def paintEvent(self, e):
        """重绘：绘制背景 / 边框 / 选中对勾 / 分隔线（禁用态降低不透明度）。"""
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
        if self._cur_indicator_alpha > 0.001 and not self._hide_selected_icon:
            self._paint_check(p, body_rect, cfg)

        # 分隔线
        if self._show_divider:
            divider_y = body_rect.bottom() + cfg["divider_margin_bot"]
            from PySide6.QtGui import QPen

            pen = QPen(StatePalette.divider(self._theme))
            pen.setWidth(cfg["divider_height"])
            p.setPen(pen)
            p.setOpacity(opacity)
            p.drawLine(body_rect.left(), divider_y, body_rect.right(), divider_y)

        p.end()

    def _paint_check(self, p: QPainter, rect: QRect, cfg: dict):
        """画选中对勾，位置对齐 _check_slot，复用 paint_animated_check。"""
        if self._end_widget is not None or self._end_src is not None:
            return
        if not self._check_slot.isVisible():
            return

        slot = self._check_slot.geometry()
        c = QColor(StatePalette.selected_indicator(self._variant, self._color, self._theme))
        paint_animated_check(
            p,
            slot,
            c,
            progress=self._check_anim.progress,
            opacity=self._cur_indicator_alpha,
        )
