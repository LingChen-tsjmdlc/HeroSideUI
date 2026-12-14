"""ListboxItem 的状态配色与过渡。"""

from PySide6.QtGui import QColor

from ...animation import tween_value
from ...core import StatePalette
from ...utils import aligned_color_pair


class _ItemPaletteMixin:
    """根据列表项状态同步配色和动画。"""

    def _is_active(self) -> bool:
        """判断列表项是否处于高亮状态。

        Returns:
            可高亮的悬停、焦点或选中状态下返回 True。
        """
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
        """按当前状态更新颜色过渡。

        Args:
            animated: 是否以动画过渡。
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
        """将过渡文字色应用到标题。"""
        # title 用当前过渡色，description 总是 default-500（HeroUI menu 行为）
        if self._title_widget is not None:
            self._title_widget.set_color(self._cur_text.name())
        else:
            self.update()
