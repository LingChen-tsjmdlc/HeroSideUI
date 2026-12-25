"""输入类组件的样式决策与应用 mixin。"""

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QGraphicsOpacityEffect,
    QPushButton,
    QSizePolicy,
    QWidget,
)

from ...core.style_apply import apply_font, apply_stylesheet
from ...themes import HEROUI_COLORS, RADIUS
from ...themes.width import SUGGESTED_WIDTH
from ...utils import hex_to_rgba
from ...utils.icon_utils import _load_svg_qicon, _SvgIconLabel
from .fg_override import input_fg_overrides
from .width_mixin import release_width_floor


class InputStylingMixin:
    """输入类组件的样式 mixin，依赖宿主提供的状态与子控件见包说明。"""

    def _apply_font(self):
        """按尺寸档位与全局字体重设输入框字体。"""
        from ...core import make_text_qfont

        size_config = self._size_config()
        if apply_font(self.line_edit, make_text_qfont(size_config["input_font_size"], "normal")):
            self.updateGeometry()

    # ============================================================
    # 样式应用
    # ============================================================
    def _apply_styles(self, *, theme_only: bool = False):
        """同步输入框、标签与辅助内容的样式。

        Args:
            theme_only: 只同步配色与图标，保留已配置的几何与字体。

        Note:
            宽度：全库统一的建议宽度只当 sizeHint，外框不守任何下限，
            用户 setFixedWidth 等直接生效。首次应用不走颜色补间，避免从全透明淡入。
        """
        if not theme_only:
            self._ensure_optional_widgets()
        is_dark = self._theme == "dark"
        size_config = self._size_config()
        colors = HEROUI_COLORS.get(self._color, HEROUI_COLORS["default"])
        dc = HEROUI_COLORS["default"]

        if not theme_only:
            # ---- 根控件 ----
            if self._full_width:
                self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

            # 禁用整体半透明
            if self._is_disabled:
                apply_stylesheet(
                    self, f"QWidget#{self.objectName()} {{ color: palette(disabled); }}"
                )
            else:
                apply_stylesheet(self, "")

            # ---- inputWrapper 高度 ----
            is_inside = self._label_placement == "inside" and self._has_label()
            is_outside_float = self._label_placement == "outside" and self._has_label()
            height = size_config["inside_height"] if is_inside else size_config["height"]
            self._wrapper.setFixedHeight(height)

            # ---- 宽度：建议宽度只当 sizeHint，外框不守下限 ----
            self.set_suggested_width(SUGGESTED_WIDTH)
            release_width_floor(self._wrapper)

            # ---- Input 根容器: outside 模式下给顶部预留空间作为浮出 label 的落脚处 ----
            if is_outside_float:
                top_reserve = size_config["label_float_font_size"] + 6
                self._root.setContentsMargins(0, top_reserve, 0, 0)
            else:
                self._root.setContentsMargins(0, 0, 0, 0)

            # ---- inputWrapper padding ----
            pad_x = size_config["padding_x"]
            pad_y = size_config["padding_y"] if not is_inside else size_config["inside_padding_y"]
            if self._radius == "full":
                pad_x += 4
            # underlined 特殊 padding
            if self._variant == "underlined":
                self._wrapper.layout().setContentsMargins(4, 0, 4, 0)
            else:
                self._wrapper.layout().setContentsMargins(pad_x, pad_y, pad_x, pad_y)

            # ---- innerWrapper: inside 模式下给输入文字上方留出浮起 label 的空间 ----
            # 这样输入的文字会被挤到下半部分，与浮起的 label 有视觉呼吸感
            # outside 模式下 label 浮到 wrapper 外部，不占 wrapper 内部空间，无需预留
            top_space = size_config["inside_input_top_space"] if is_inside else 0
            self._inner_layout.setContentsMargins(0, top_space, 0, 0)
            if self._start_slot_layout is not None:
                self._start_slot_layout.setContentsMargins(0, top_space, 0, 0)
            if self._end_slot_layout is not None:
                self._end_slot_layout.setContentsMargins(0, top_space, 0, 0)
            if self._clear_btn is not None:
                self._clear_btn.setContentsMargins(0, top_space, 0, 0)

        # ---- inputWrapper 背景/边框/圆角 (手绘 + 150ms 过渡) ----
        (
            bg,
            _border,
            border_color,
            bg_hover,
            bg_focus,
            border_hover,
            border_focus,
            main_color,
        ) = self._resolve_wrapper_colors(is_dark, colors, dc)

        # 圆角解析
        radius_px_str = self._resolve_radius(size_config)
        # 从字符串 "8px" 解析成 int
        try:
            radius_px = int(radius_px_str.replace("px", ""))
        except Exception:
            radius_px = 8

        bw = size_config["border_width"]

        # 首次应用（构造期）不要用动画，避免从全透明淡入
        animate = getattr(self, "_styles_applied_once", False)
        if theme_only and self.visibleRegion().isEmpty():
            animate = False

        if self._variant == "underlined":
            # underlined: 透明背景 + 底部 2px 分割线
            base_line_color = dc[700] if is_dark else dc[200]
            hover_line_color = dc[600] if is_dark else dc[300]
            self._wrapper.set_static(border_width=0, radius_px=0, show_bottom_line=True)
            self._wrapper.set_bg_color(QColor(0, 0, 0, 0), animate=False)
            self._wrapper.set_border_color(QColor(0, 0, 0, 0), animate=False)
            self._wrapper_bottom_colors = (
                self._qcolor(base_line_color),
                self._qcolor(hover_line_color),
            )

            # 聚焦色的下划线由 UnderlineBar 覆盖绘制
            self._underline.set_color(QColor(main_color))
            self._underline.show()

        else:
            self._wrapper_bottom_colors = None
            has_border = self._variant in ("bordered", "faded")
            self._wrapper.set_static(
                border_width=bw if has_border else 0, radius_px=radius_px, show_bottom_line=False
            )
            self._wrapper.set_bottom_line_color(QColor(0, 0, 0, 0), animate=False)
            self._wrapper_background_colors = tuple(
                self._qcolor(c) for c in (bg, bg_hover, bg_focus)
            )
            self._wrapper_border_colors = None
            if has_border:
                self._wrapper_border_colors = tuple(
                    self._qcolor(c) for c in (border_color, border_hover, border_focus)
                )
            if not has_border:
                self._wrapper.set_border_color(QColor(0, 0, 0, 0), animate=False)

        self._apply_interaction_colors(animate=animate)

        if self._underline is not None and self._variant != "underlined":
            self._underline.hide()

        # 标记首次应用已完成，后续切换都走动画
        self._styles_applied_once = True

        # ---- line_edit 样式 ----
        fg_color, placeholder_color = self._resolve_input_text_color(is_dark, colors, dc)
        # 用户在 color_foreground 里写过的位置覆盖原来的颜色；没写过的保持原样
        fg_ov = input_fg_overrides(
            self._color, "dark" if is_dark else "light", self._variant, self._is_invalid
        )
        fg_color = fg_ov["text"] or fg_color
        placeholder_color = fg_ov["placeholder"] or placeholder_color
        # 选区调色板走 core.selection_palette——与 Text 组件同源。
        # 规则：
        #   - bordered/underlined（无底色）：走 adapt，让选区色相跟 colors[500]
        #     走（彩色出 pastel 同色相，default 出浅灰，与边框/下划线同源）。
        #   - flat/faded（有底色）：一律走默认半透明 primary 蓝。
        #     彩色 variant 靠 hue 差从同色相浅底跳出来；default 也走蓝（flat 浅灰底/
        #     faded 近白底，叠浅灰 adapt 会和底色混淆，蓝色刚好跳出来）。
        from ...core import selection_palette

        theme_str = "dark" if is_dark else "light"
        if self._variant in ("bordered", "underlined"):
            sel_bg, sel_fg = selection_palette(
                theme_str,
                selection_adapts_color=True,
                text_color=QColor(colors[500]),
            )
        else:
            sel_bg, sel_fg = selection_palette(theme_str)
        self.line_edit._set_field_palette(
            self._qcolor(fg_color), self._qcolor(placeholder_color), sel_bg, sel_fg
        )
        if not theme_only:
            self._apply_font()

            # ---- 禁用态 ----
            if self._is_disabled:
                self.line_edit.setEnabled(False)
                self._wrapper.setEnabled(False)
                op = self.graphicsEffect()
                if not isinstance(op, QGraphicsOpacityEffect):
                    op = QGraphicsOpacityEffect(self)
                    self.setGraphicsEffect(op)
                op.setOpacity(0.5)
            else:
                self.line_edit.setEnabled(True)
                self._wrapper.setEnabled(True)
                if not getattr(self, "_cache_trigger_paint", False):
                    self.setGraphicsEffect(None)
                elif isinstance(self.graphicsEffect(), QGraphicsOpacityEffect):
                    from ..selection.trigger_paint import _TriggerPaintCache

                    self.setGraphicsEffect(_TriggerPaintCache(self))

        # ---- Label 配色 ----
        self._label_color_resting = QColor(
            fg_ov["label_resting"] or self._resolve_label_resting_color(is_dark, colors, dc)
        )
        self._label_color_floated = QColor(
            fg_ov["label"] or self._resolve_label_floated_color(is_dark, colors, dc)
        )

        # ---- outside label ----
        outside_label_font = size_config["outside_label_font_size"]
        req_mark = ""
        if self._is_required and self._label_text:
            req_mark = f" <span style='color:{HEROUI_COLORS['danger'][500]};'>*</span>"

        display_label = self._label_text + req_mark if self._label_text else ""
        for lbl in (self._outside_label, self._outside_left_label):
            if lbl is None:
                continue
            if not theme_only:
                lbl.setText(display_label)
                lbl.set_size(outside_label_font)
            lbl.set_color(self._label_color_floated.name())

        # ---- start/end icon ----
        self._render_adornment_icons(is_dark, colors, dc, size_config, theme_only=theme_only)

        # ---- clear button icon ----
        if self._is_clearable:
            ic_size = size_config["clear_icon_size"]
            ic_color = QColor(dc[400] if is_dark else dc[500])
            self._clear_btn.setIcon(_load_svg_qicon("heroicons--x-circle-solid", ic_size, ic_color))
            if not theme_only:
                self._clear_btn.setIconSize(QSize(ic_size, ic_size))
                self._clear_btn.setFixedSize(ic_size + 4, ic_size + 4)
                self._clear_btn.setVisible(True)  # 仅控制 opacity，不 hide widget
        elif self._clear_btn is not None:
            self._clear_btn.hide()

        # ---- helper ----
        helper_font = size_config["helper_font_size"]
        if self._is_invalid and self._error_message:
            if not theme_only:
                self._helper_label.setText(self._error_message)
                self._helper_label.set_size(helper_font)
            self._helper_label.set_color(HEROUI_COLORS["danger"][500])
            if not theme_only:
                self._helper_label.show()
        elif self._description:
            if not theme_only:
                self._helper_label.setText(self._description)
            desc_color = fg_ov["description"] or (dc[400] if is_dark else dc[500])
            if not theme_only:
                self._helper_label.set_size(helper_font)
            self._helper_label.set_color(desc_color)
            if not theme_only:
                self._helper_label.show()
        elif self._helper_label is not None:
            self._helper_label.hide()

        # ---- 重新摆放 label 位置 ----
        if not theme_only:
            self._relayout_for_label_placement()
        if theme_only:
            if self._has_label() and self._label_placement in ("inside", "outside"):
                self._apply_label_progress(self._label_anim.progress_value(), theme_only=True)
        else:
            self._reposition_inside_label()
        if not theme_only:
            self._reposition_underline()

    # ------------------------------------------------------------
    # 颜色决策
    # ------------------------------------------------------------
    def _apply_interaction_colors(self, *, animate: bool = True) -> None:
        """应用悬停或聚焦时变化的外框颜色。

        Args:
            animate: 是否播放颜色过渡。
        """
        if self._wrapper_bottom_colors is not None:
            self._wrapper.set_bottom_line_color(
                self._wrapper_bottom_colors[int(self._is_hover)], animate=animate
            )
            return

        if self._wrapper_background_colors is None:
            return
        index = 2 if self._is_focused else int(self._is_hover)
        self._wrapper.set_bg_color(
            self._wrapper_background_colors[index], animate=animate and self._variant != "bordered"
        )
        if self._wrapper_border_colors is not None:
            self._wrapper.set_border_color(self._wrapper_border_colors[index], animate=animate)

    def _flat_bg_colors(self, is_dark: bool, colors: dict, dc: dict):
        """取 flat 三态底色，供 faded / bordered 复用。

        Args:
            is_dark: 是否深色主题。
            colors: 当前语义色阶字典。
            dc: default 色阶字典。

        Returns:
            (bg, bg_hover, bg_focus)；亮色 hover 压暗一档，
            暗色 hover 提亮（透明度 0.15→0.25）。
        """
        is_default = self._color == "default"
        if is_default:
            if is_dark:
                # 暗色 default: 提亮（800 → 700）
                bg = dc[800]
                bg_hover = dc[700]
                bg_focus = dc[700]
            else:
                # 亮色 default: 压暗（100 → 200）
                bg = dc[100]
                bg_hover = dc[200]
                bg_focus = dc[200]
        else:
            if is_dark:
                # 暗色有色: 提亮（透明度增加）
                bg = hex_to_rgba(colors[500], 0.15)
                bg_hover = hex_to_rgba(colors[500], 0.25)
                bg_focus = hex_to_rgba(colors[500], 0.25)
            else:
                # 亮色有色: 压暗（100 → 200）
                bg = colors[100]
                bg_hover = colors[200]
                bg_focus = colors[200]
        return bg, bg_hover, bg_focus

    def _resolve_wrapper_colors(self, is_dark: bool, colors: dict, dc: dict):
        """取全套外框颜色八元组。

        Args:
            is_dark: 是否深色主题。
            colors: 当前语义色阶字典。
            dc: default 色阶字典。

        Returns:
            (bg, border, border_color, bg_hover, bg_focus,
            border_hover, border_focus, main_color)。

        Note:
            isInvalid 时主色与边框被 danger 覆盖；
            faded / bordered 的底色策略有意偏离 HeroUI 原生。
        """
        is_default = self._color == "default"
        # 主色: 用于 focus 边框 / underlined after / label
        main_color = colors[500] if not is_default else (dc[50] if is_dark else dc[900])

        if self._variant == "flat":
            bg, bg_hover, bg_focus = self._flat_bg_colors(is_dark, colors, dc)
            border = "transparent"
            border_color = "transparent"
            border_hover = "transparent"
            border_focus = "transparent"

        elif self._variant == "faded":
            # ★ 偏离 HeroUI: 底色使用 flat 的底色（而不是固定灰 default-100）
            bg, bg_hover, bg_focus = self._flat_bg_colors(is_dark, colors, dc)
            # ★ 默认边框: 比底色"深一档"，仍在同色色板范围内，使边框能隐约看出
            #   亮色: 底 {color}-100 → 边 {color}-200 (或 default-200)
            #   暗色: 底是半透明主色 → 边用色板里更可见的一档 ({color}-700 / default-700)
            if is_default:
                default_border = dc[700] if is_dark else dc[200]
            else:
                # 有色情况：取同色系比底色深一档
                default_border = colors[700] if is_dark else colors[200]
            # hover / focus 过渡
            default_border_hover = dc[500] if is_dark else dc[400]
            border = default_border
            border_color = default_border
            if is_default:
                border_hover = default_border_hover
                border_focus = default_border_hover
            else:
                border_hover = colors[500]
                border_focus = colors[500]

        elif self._variant == "bordered":
            # ★ 偏离 HeroUI: 默认边框 = flat 的底色；
            #   边框的归宿就是 500 主色，hover/focus 都会变主色
            #   亮色: hover {color}-400 (比 500 亮一档) → focus {color}-500
            #   暗色: hover {color}-600 (比 500 深一档) → focus {color}-500
            flat_bg, _, _ = self._flat_bg_colors(is_dark, colors, dc)
            bg = "transparent"
            bg_hover = "transparent"
            bg_focus = "transparent"
            border = flat_bg  # 默认: flat 底色
            border_color = flat_bg
            if is_default:
                # default 色: hover default-400, focus default-500
                border_hover = dc[400]
                border_focus = dc[500]
            else:
                if is_dark:
                    border_hover = colors[600]
                    border_focus = colors[500]
                else:
                    border_hover = colors[400]
                    border_focus = colors[500]

        else:  # underlined
            bg = "transparent"
            bg_hover = "transparent"
            bg_focus = "transparent"
            border = "transparent"
            border_color = "transparent"
            border_hover = "transparent"
            border_focus = "transparent"

        # isInvalid 覆盖
        if self._is_invalid:
            d = HEROUI_COLORS["danger"]
            main_color = d[500]
            if self._variant == "flat":
                bg = hex_to_rgba(d[500], 0.15) if is_dark else d[50]
                bg_hover = hex_to_rgba(d[500], 0.25) if is_dark else d[100]
                bg_focus = hex_to_rgba(d[500], 0.15) if is_dark else d[50]
            elif self._variant == "bordered" or self._variant == "faded":
                border = d[500]
                border_color = d[500]
                border_hover = d[500]
                border_focus = d[500]

        return (
            bg,
            border,
            border_color,
            bg_hover,
            bg_focus,
            border_hover,
            border_focus,
            main_color,
        )

    def _resolve_input_text_color(self, is_dark: bool, colors: dict, dc: dict):
        """返回输入文字色与占位符色。

        Args:
            is_dark: 是否深色主题。
            colors: 当前语义色阶字典。
            dc: default 色阶字典。

        Returns:
            (fg_color, placeholder_color)；invalid 态走 danger 色，
            有色变体文字跟主色，default 走中性黑/白。
        """
        if self._is_invalid:
            d = HEROUI_COLORS["danger"]
            return (
                d[400] if is_dark else d[500],
                d[400] if is_dark else d[500],
            )

        # 文字色跟随 color 主色（不区分 variant）：
        # - flat/faded 有底色：文字跟主色，与浅彩底同色相
        # - bordered/underlined 无底色：文字也跟主色，与彩色边框/下划线/选区同源
        # 仅 default 走默认黑/白（中性灰语义，没有"主色"概念）
        if self._color != "default":
            if self._color in ("success", "warning"):
                fg = colors[500] if is_dark else colors[600]
                ph = colors[500] if is_dark else colors[600]
            elif self._color == "danger":
                fg = colors[500] if is_dark else colors[500]
                ph = colors[500] if is_dark else colors[500]
            else:  # primary / secondary
                fg = colors[400] if is_dark else colors[500]
                ph = colors[400] if is_dark else colors[500]
            return fg, ph

        # 默认
        fg = dc[100] if is_dark else dc[900]
        ph = dc[400] if is_dark else dc[500]
        return fg, ph

    def _resolve_label_resting_color(self, is_dark: bool, colors: dict, dc: dict) -> str:
        """未浮动时 label 颜色 —— HeroUI 默认 text-foreground-500。

        Args:
            is_dark: 是否深色主题。
            colors: 当前语义色阶字典（本方法未使用）。
            dc: default 色阶字典。

        Returns:
            十六进制色串；invalid 态为 danger-500。
        """
        if self._is_invalid:
            return HEROUI_COLORS["danger"][500]
        return dc[400] if is_dark else dc[500]

    def _resolve_label_floated_color(self, is_dark: bool, colors: dict, dc: dict) -> str:
        """浮动后（聚焦 / 有值）label 颜色。

        Args:
            is_dark: 是否深色主题。
            colors: 当前语义色阶字典。
            dc: default 色阶字典。

        Returns:
            十六进制色串；有色变体跟主色，default 聚焦时变深。
        """
        if self._is_invalid:
            return HEROUI_COLORS["danger"][500]
        # 有色变体: label 跟主色
        if self._color != "default":
            if self._variant == "flat" and self._color in ("success", "warning"):
                return colors[500] if is_dark else colors[600]
            return colors[500] if not is_dark else colors[400]
        # default: 聚焦时变深
        return dc[100] if is_dark else dc[900]

    # ------------------------------------------------------------
    # 圆角
    # ------------------------------------------------------------
    def _resolve_radius(self, size_config: dict) -> str:
        """解析外框圆角值。

        Args:
            size_config: 尺寸 token（default_radius / height / inside_height）。

        Returns:
            full 按实际生效的 wrapper 高度折算；其余取全局 RADIUS token。
        """
        radius_key = self._radius or size_config.get("default_radius", "md")
        if radius_key == "full":
            # 按实际生效的 wrapper 高度算半径（inside label 模式下高度更大）
            is_inside = self._label_placement == "inside" and self._has_label()
            h = size_config["inside_height"] if is_inside else size_config["height"]
            return f"{h // 2}px"
        return RADIUS.get(radius_key, RADIUS["md"])

    # ------------------------------------------------------------
    # start / end content (图标 or 自定义 widget)
    # ------------------------------------------------------------
    def _render_adornment_icons(self, is_dark, colors, dc, size_config, *, theme_only=False):
        """渲染 start / end_content 到槽位。

        Args:
            is_dark: 是否深色主题。
            colors: 当前语义色阶字典。
            dc: default 色阶字典。
            size_config: 尺寸 token（start/end_icon_size）。
            theme_only: 保留槽内控件，只刷新内置图标。

        Note:
            content 规则：None 隐藏；str 图标名（带 on_click 时包按钮）；
            QWidget 直接放入。
        """
        if self._start_slot is not None:
            self._fill_slot(
                slot=self._start_slot,
                slot_layout=self._start_slot_layout,
                content=self._start_content,
                on_click=self._on_start_click,
                icon_size=size_config["start_icon_size"],
                is_dark=is_dark,
                dc=dc,
                theme_only=theme_only,
            )
        if self._end_slot is not None:
            self._fill_slot(
                slot=self._end_slot,
                slot_layout=self._end_slot_layout,
                content=self._end_content,
                on_click=self._on_end_click,
                icon_size=size_config["end_icon_size"],
                is_dark=is_dark,
                dc=dc,
                theme_only=theme_only,
            )

    def _fill_slot(
        self, slot, slot_layout, content, on_click, icon_size, is_dark, dc, *, theme_only=False
    ):
        """把内容填充到输入框槽位。

        Args:
            slot: 槽位控件。
            slot_layout: 槽位内部布局。
            content: 图标名、控件或空内容。
            on_click: 图标点击回调。
            icon_size: 图标边长。
            is_dark: 是否使用深色主题。
            dc: 默认色阶字典。
            theme_only: 保留已装配的内置图标控件。
        """
        fill_slot(
            slot, slot_layout, content, on_click, icon_size, is_dark, dc, theme_only=theme_only
        )


def fill_slot(slot, slot_layout, content, on_click, icon_size, is_dark, dc, *, theme_only=False):
    """把 content 填充到槽位，输入类组件的前后内容槽共用。

    Args:
        slot: 槽位 QWidget。
        slot_layout: 槽位内部 layout。
        content: None、图标名字符串或调用方的 QWidget。
        on_click: 图标点击回调；None 时渲染静态图标。
        icon_size: 图标边长（像素）。
        is_dark: 是否深色主题。
        dc: default 色阶字典。
        theme_only: 保留已装配的内置图标控件。

    Note:
        库自建的图标带 _hs_internal 标记，替换时销毁；调用方的控件只摘下
        归还。同一控件已在槽位时直接返回，不重新挂接。
    """
    if (
        isinstance(content, QWidget)
        and slot_layout.count() == 1
        and slot_layout.itemAt(0).widget() is content
    ):
        slot.show()
        return

    if theme_only and isinstance(content, str) and slot_layout.count() == 1:
        existing = slot_layout.itemAt(0).widget()
        if existing is not None and existing.property("_hs_internal") is True:
            icon_color = QColor(dc[400] if is_dark else dc[500])
            if isinstance(existing, QPushButton):
                existing.setIcon(_load_svg_qicon(content, icon_size, icon_color))
            else:
                existing._set_svg(content, icon_size, icon_color)
            return

    while slot_layout.count():
        item = slot_layout.takeAt(0)
        w = item.widget()
        if w is None:
            continue
        if w.property("_hs_internal") is True:
            w.deleteLater()
        else:
            w.hide()  # 先隐藏再脱离父级，避免短暂变成顶层窗口
            w.setParent(None)

    if content is None:
        slot.hide()
        return

    if isinstance(content, QWidget):
        slot_layout.addWidget(content, 0, Qt.AlignmentFlag.AlignVCenter)
        content.show()  # 脱离父级后控件默认隐藏，需显式显示
        slot.show()
        return

    icon_color = QColor(dc[400] if is_dark else dc[500])
    name = str(content)

    if on_click is not None:
        btn = QPushButton()
        btn.setProperty("_hs_internal", True)
        btn.setFlat(True)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setIcon(_load_svg_qicon(name, icon_size, icon_color))
        btn.setIconSize(QSize(icon_size, icon_size))
        btn.setFixedSize(icon_size + 4, icon_size + 4)
        apply_stylesheet(btn, "QPushButton { background: transparent; border: none; padding: 0; }")
        btn.clicked.connect(on_click)
        slot_layout.addWidget(btn, 0, Qt.AlignmentFlag.AlignVCenter)
    else:
        lbl = _SvgIconLabel(slot)
        lbl.setProperty("_hs_internal", True)
        lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lbl.setFixedSize(icon_size, icon_size)
        lbl._set_svg(name, icon_size, icon_color)
        slot_layout.addWidget(lbl, 0, Qt.AlignmentFlag.AlignVCenter)

    slot.show()
