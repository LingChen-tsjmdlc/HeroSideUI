"""跟随滑块显示独立的自绘数值提示。"""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFontMetrics,
    QPainter,
    QPainterPath,
)
from PySide6.QtWidgets import QWidget

from ...animation import tween_property
from ...core import FontProvider, ThemeProvider, make_text_qfont
from ...core.shadow_paint import layers_for, paint_inset, paint_shadow, tier_margin
from ...themes import HEROUI_COLORS, RADIUS, TOOLTIP_SIZES
from ...themes.theme_values import get_color_foreground, get_foreground, get_popup_background
from ..overlays.bounds import popup_area_at
from ..overlays.native_frame import suppress_native_frame

# 箭头三角尺寸
_ARROW = 5
# 箭头与滑块边缘的间距
_GAP = 6
# 阴影用公共阴影的 sm 档（不用 QGraphicsDropShadowEffect：在 Windows 上 effect 上报的
# dirty rect 会超出 widget 边界 → UpdateLayeredWindowIndirect 参数错误警告）
_SHADOW_TIER = "sm"


class SliderThumbTip(QWidget):
    """单个 thumb 的轻量自绘 tooltip。"""

    def __init__(
        self,
        parent: QWidget,
        color: str = "default",
        size: str = "md",
        theme: str = "auto",
        disable_animation: bool = False,
    ):
        """构造顶层 tooltip 窗口并记录主题与动画配置。

        Args:
            parent: 作为坐标映射 anchor 的 canvas 控件。
            color: 语义色名。
            size: 尺寸档位。
            theme: 主题模式，auto 跟随 ThemeProvider。
            disable_animation: 是否关闭淡入淡出。
        """
        super().__init__(None)
        self._anchor: QWidget = parent

        self._color = color
        self._size = size if size in TOOLTIP_SIZES else "md"
        self._theme_mode = theme
        self._theme = self._resolve_theme(theme)
        self._disable_animation = disable_animation

        self._text = ""
        self._layout_dirty = True
        self._below = False
        self._arrow_shift = 0
        self.setWindowFlags(
            Qt.WindowType.ToolTip
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setWindowOpacity(0.0)
        self._opacity_target = 0.0
        self._anim = None
        self._fade_done_cb = None  # 当前已连接的 finished 回调

        self.hide()

        fonts = FontProvider.instance()
        fonts.family_changed.connect(self._invalidate_layout)
        fonts.base_size_changed.connect(self._invalidate_layout)
        if self._theme_mode == "auto":
            ThemeProvider.instance().theme_changed.connect(self._on_theme_changed)

    # ---- 主题 ----
    @staticmethod
    def _resolve_theme(mode: str) -> str:
        """把主题模式解析为具体主题名。

        Args:
            mode: 主题模式，light / dark 直接生效。

        Returns:
            解析后的主题名；其它值跟随 ThemeProvider 当前主题。
        """
        if mode in ("light", "dark"):
            return mode
        return ThemeProvider.instance().current_theme

    def set_theme(self, theme: str):
        """切换主题模式并重绘提示。

        Args:
            theme: 主题模式，可为 auto、light 或 dark。
        """
        self._theme_mode = theme
        self._theme = self._resolve_theme(theme)
        self.update()

    def _on_theme_changed(self, theme: str):
        """自动主题模式下响应主题变化。

        Args:
            theme: 当前生效的主题。
        """
        if self._theme_mode == "auto":
            self._theme = theme
            self.update()

    # ---- 颜色 ----
    def _bg_color(self) -> QColor:
        """读取提示的主体填色。

        Returns:
            默认色跟随主题，其余使用对应语义色。
        """
        if self._color == "default":
            return QColor(get_popup_background(self._theme))
        c = HEROUI_COLORS.get(self._color, HEROUI_COLORS["primary"])
        return QColor(c[500])

    def _text_color(self) -> QColor:
        """读取提示的文字色。

        Returns:
            与填色对应的主题前景色。
        """
        if self._color == "default":
            return QColor(get_foreground(self._theme))
        return QColor(get_color_foreground(self._color, self._theme))

    # ---- 内容 ----
    def set_text(self, text: str):
        """更新提示文字并重新排版。

        Args:
            text: 新的提示文字。文字相同则忽略。
        """
        if text == self._text:
            return
        self._text = text
        self._invalidate_layout()

    def _invalidate_layout(self):
        """在文字或全局字体变化后重算提示尺寸。"""
        self._layout_dirty = True
        if not self.isHidden():
            self._relayout()
        self.update()

    def _font(self):
        """读取当前档位的字体。

        Returns:
            对应大小和字重的 QFont。
        """
        cfg = TOOLTIP_SIZES[self._size]
        return make_text_qfont(size=cfg["font_size"], weight="medium")

    def _padding(self) -> int:
        """读取当前尺寸档位的内边距。

        Returns:
            以逻辑像素计的内边距。
        """
        return TOOLTIP_SIZES[self._size]["padding"]

    def _relayout(self):
        """按文字尺寸、箭头与阴影 margin 重算窗口大小。"""
        fm = QFontMetrics(self._font())
        pad = self._padding()
        text_w = fm.horizontalAdvance(self._text or " ")
        text_h = fm.height()
        body_w = text_w + pad * 2
        body_h = text_h + pad * 2
        # 箭头翻转时窗口总尺寸保持不变。
        margin = tier_margin(_SHADOW_TIER)
        self._layout_dirty = False
        self.resize(body_w + margin * 2, body_h + _ARROW + margin * 2)

    # ---- 位置 ----
    def show_at(self, thumb_top_center: QPointF, *, thumb_height: int = 0) -> None:
        """优先在滑块上方显示提示，靠近屏幕边缘时翻转或平移。

        Args:
            thumb_top_center: 滑块顶部中心在锚点控件内的坐标。
            thumb_height: 滑块高度，用于向下翻转时避开滑块。点状锚点取零。
        """
        if self._layout_dirty:
            self._relayout()
        gp = self._anchor.mapToGlobal(QPoint(int(thumb_top_center.x()), int(thumb_top_center.y())))
        margin = tier_margin(_SHADOW_TIER)
        area = popup_area_at(gp, fallback=self._anchor, margins=(margin,) * 4)
        # 箭头参与避边，透明阴影只在系统限制窗口位置时预留。
        w = self.width() - 2 * margin
        h = self.height() - 2 * margin
        above_space = gp.y() - _GAP - area.top()
        below_space = area.bottom() + 1 - gp.y() - thumb_height - _GAP
        below = above_space < h and below_space > above_space
        preferred_x = gp.x() - w // 2
        preferred_y = gp.y() + thumb_height + _GAP if below else gp.y() - _GAP - h
        x = max(area.left(), min(preferred_x, area.right() + 1 - w))
        y = max(area.top(), min(preferred_y, area.bottom() + 1 - h))
        if self._below != below or self._arrow_shift != preferred_x - x:
            self._below = below
            self._arrow_shift = preferred_x - x
            self.update()
        if self.x() != x - margin or self.y() != y - margin:
            self.move(x - margin, y - margin)
        if not self.isVisible() or self._opacity_target != 1.0:
            self.show()
            self.raise_()
            self._fade(1.0)

    def fade_out(self):
        """淡出 tooltip，不可见时直接返回。"""
        if not self.isVisible() or self._opacity_target == 0.0:
            return
        self._fade(0.0, on_done=self.hide)

    def _fade(self, target: float, on_done=None):
        """把窗口透明度过渡到目标值。

        Args:
            target: 目标窗口透明度。
            on_done: 结束回调，淡出时用于隐藏窗口。
        """
        self._opacity_target = target
        tween_property(
            self,
            "_anim",
            b"windowOpacity",
            target,
            duration=120,
            animated=not self._disable_animation and self.windowOpacity() != target,
            on_finished=on_done,
            easing=QEasingCurve.Type.Linear,
        )

    def showEvent(self, event):
        """在 Qt 原生样式处理后保留数值提示的透明边缘。

        Args:
            event: Qt 显示事件。
        """
        suppress_native_frame(self)
        super().showEvent(event)

    # ---- 绘制 ----
    def paintEvent(self, _event):
        """绘制阴影、主体、指向滑块的箭头与文字。

        Args:
            _event: Qt 绘制事件。
        """
        if not self._text:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        bg = self._bg_color()
        fg = self._text_color()
        # body 位于 widget 中部，四周预留阴影留白
        margin = tier_margin(_SHADOW_TIER)
        body_x = float(margin)
        body_y = float(margin + (_ARROW if self._below else 0))
        body_w = self.width() - margin * 2
        body_h = self.height() - _ARROW - margin * 2
        body_rect = QRectF(body_x, body_y, body_w, body_h)
        radius = float(RADIUS["md"].removesuffix("px"))
        layers = layers_for(_SHADOW_TIER, self._theme)

        # 公共阴影（多层预合成 + 九宫格缓存）
        paint_shadow(p, body_rect, radius, layers)

        # 主体 + 暗色内描边
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(bg)
        p.drawRoundedRect(body_rect, radius, radius)
        paint_inset(p, body_rect, radius, layers)

        # 平移后将箭头限制在圆角之间。
        inset = min(radius + _ARROW, body_w / 2.0)
        cx = body_x + max(inset, min(body_w / 2.0 + self._arrow_shift, body_w - inset))
        base_y = body_rect.top() + 0.5 if self._below else body_rect.bottom() - 0.5
        tip_y = body_rect.top() - _ARROW if self._below else body_rect.bottom() + _ARROW
        path = QPainterPath()
        path.moveTo(cx - _ARROW, base_y)
        path.lineTo(cx + _ARROW, base_y)
        path.lineTo(cx, tip_y)
        path.closeSubpath()
        p.setBrush(bg)
        p.drawPath(path)

        # 文字
        p.setFont(self._font())
        p.setPen(fg)
        pad = self._padding()
        text_rect = body_rect.adjusted(pad, pad, -pad, -pad)
        p.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, self._text)


__all__ = ["SliderThumbTip"]
