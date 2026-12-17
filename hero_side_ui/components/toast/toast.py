"""Toast 单条卡片：icon + 标题/描述 + end_content，倒计时进度与拖拽关闭。

堆叠与进出场见 _region.py；全局队列见 _provider.py。
"""

from __future__ import annotations

from collections.abc import Callable

import shiboken6
from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QElapsedTimer,
    QPoint,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QHBoxLayout,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..._shared.pixmaps import transparent_pixmap
from ...animation import tween_property
from ...core import ThemeProvider
from ...core.shadow_paint import layers_for, paint_inset, paint_shadow, tier_margin
from ...themes import (
    RADIUS,
    TOAST_SEVERITY_ICONS,
    TOAST_SPEC,
)
from ...utils import load_svg_icon, safe_delete
from ..button import Button
from ..spinner import Spinner
from ..text import Text
from ._styling import build_toast_styles

# Button / Spinner 不接受 foreground，回落到 default
_LEGACY_COLOR = {"foreground": "default"}


class Toast(QWidget):
    """HeroUI 风格 Toast 卡片。通常由 ``add_toast()`` 创建并交给 ToastRegion 管理。"""

    closed = Signal()  # 用户点关闭按钮
    timeout_reached = Signal()  # 倒计时结束，请求外层走退出动画
    hover_changed = Signal(bool)
    drag_started = Signal()
    drag_moved = Signal(int, int)
    drag_finished = Signal(int, int, bool)  # dx, dy, should_close
    content_changed = Signal()  # 文案/内容变化，请求外层重排堆叠

    def __init__(
        self,
        title: str = "",
        description: str = "",
        color: str = "default",
        variant: str = "flat",
        radius: str = "md",
        shadow: str = "sm",
        severity: str | None = None,
        icon: str | None = None,
        hide_icon: bool = False,
        hide_close_button: bool = False,
        end_content: QWidget | None = None,
        timeout: int | None = None,
        should_show_timeout_progress: bool = False,
        is_loading: bool = False,
        on_close: Callable[[], None] | None = None,
        disable_animation: bool = False,
        placement: str = "bottom-right",
        theme: str = "auto",
        parent: QWidget | None = None,
    ):
        """初始化 Toast 卡片并构建子控件与倒计时。

        Args:
            title: 卡片标题文本。
            description: 卡片描述文本。
            color: 语义配色名。
            variant: 卡片外观变体。
            radius: 圆角档位。
            shadow: 阴影档位。
            severity: 语义级别，用于选取默认图标。
            icon: 自定义图标名；None 时按 severity 或 color 选取。
            hide_icon: 为 True 时隐藏图标。
            hide_close_button: 为 True 时隐藏关闭按钮。
            end_content: 追加到卡片右侧的自定义控件。
            timeout: 自动关闭时间（毫秒）；None 取预设值，非正数表示不自动关闭。
            should_show_timeout_progress: 为 True 时绘制倒计时进度覆层。
            is_loading: 为 True 时以 Spinner 代替图标。
            on_close: 关闭时触发的回调。
            disable_animation: 为 True 时关闭动画。
            placement: 卡片弹出方位。
            theme: 主题模式（light / dark / auto）。
            parent: Qt 父对象。

        Note:
            timeout 为 None 时取 TOAST_SPEC 预设值，非正数表示不自动关闭；theme 为 auto 时向 ThemeProvider 注册以跟随主题切换。
        """
        super().__init__(parent)
        self.setObjectName("HeroToast")

        self._title_text = title
        self._color = color
        self._variant = variant
        self._radius = radius
        self._shadow = shadow
        self._pad_override: int | None = None  # 由 region 下发的统一留白（None=用自己档位的）
        self._severity = severity
        self._icon_src = icon
        self._hide_icon = hide_icon
        self._hide_close = hide_close_button
        self._folded = False
        self._show_progress = should_show_timeout_progress
        self._loading = is_loading
        self._on_close = on_close
        self._disable_animation = disable_animation
        self._placement = placement
        self._end_content: QWidget | None = None
        self._theme_mode = theme
        self._theme = self._resolve_theme(theme)

        # timeout=None → 预设值；<=0 表示不自动关闭
        self._timeout = TOAST_SPEC["timeout"] if timeout is None else int(timeout)

        self._width_inset = 0.0  # 折叠堆叠时背景左右内缩（每侧）
        self._progress = 0.0  # 0..1 倒计时进度
        self._styles = build_toast_styles(variant, color, self._theme)

        self._clock = QElapsedTimer()
        self._elapsed_before = 0
        self._paused = False
        self._timer = QTimer(self)
        self._timer.setInterval(TOAST_SPEC["tick_interval"])
        self._timer.timeout.connect(self._on_tick)

        self._drag_origin: QPoint | None = None
        self._drag_delta = QPoint()
        self._drag_proxy: Toast | None = None  # 点在别人透明留白里时，真正被点中的那张卡

        self._build_ui(description)
        self._apply_styles()
        self._relayout()

        if end_content is not None:
            self.set_end_content(end_content)

        if self._theme_mode == "auto":
            ThemeProvider.instance().register(self)

    # ============================================================
    # 构建
    # ============================================================

    def _build_ui(self, description: str):
        """搭建卡片内部的图标、文本列与关闭按钮布局。"""
        spec = TOAST_SPEC
        self._root = QHBoxLayout(self)
        self._apply_root_margins()
        self._root.setSpacing(TOAST_SPEC["content_gap"])

        # icon（loading 时换成 Spinner）
        self._icon_label = Text(size="md", theme=self._theme, parent=self)
        self._icon_label.setFixedSize(spec["icon"], spec["icon"])
        self._icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._root.addWidget(self._icon_label, 0, Qt.AlignmentFlag.AlignTop)

        self._spinner = Spinner(
            size="sm",
            color=_LEGACY_COLOR.get(self._color, self._color),
            theme=self._theme,
            parent=self,
        )
        self._spinner.setFixedSize(spec["icon"], spec["icon"])
        self._spinner.setVisible(self._loading)

        # title / description（文字不可选：HeroUI toast 无文字选择，且
        # Text 吃掉 press 会让整卡拖拽收不到事件）
        self._text_col = QVBoxLayout()
        self._text_col.setSpacing(0)
        self._title_label = Text(
            "",
            size=TOAST_SPEC["title_size"],
            weight="medium",
            color=self._styles["title_color"],
            theme=self._theme,
            selectable=False,
            parent=self,
        )
        self._title_label.setWordWrap(False)
        self._title_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self._desc_label = Text(
            description,
            size=TOAST_SPEC["desc_size"],
            weight="normal",
            color=self._styles["desc_color"],
            theme=self._theme,
            selectable=False,
            parent=self,
        )
        self._desc_label.setWordWrap(True)
        self._text_col.addWidget(self._title_label)
        self._text_col.addWidget(self._desc_label)
        self._root.addLayout(self._text_col, 1)
        # 先挂父再定显隐：无父 widget 调 setVisible(True) 会被 Windows 当成
        # 顶层窗口，闪出一帧带标题栏的原生窗口（widget_utils 记载的坑）
        self._desc_label.setVisible(bool(description))

        # 关闭按钮：绝对定位在内容右上角，常显（对齐 HeroUI closeIcon）
        self._close_btn = Button(
            icon_only=True,
            icon="heroicons--x-mark-16-solid",
            icon_size=TOAST_SPEC["close_icon"],
            icon_color=self._styles["close_color"],
            variant="light",
            radius="full",
            size="md",
            color=_LEGACY_COLOR.get(self._color, self._color),
            theme=self._theme,
            parent=self,
            icon_only_side=TOAST_SPEC["close"],
        )
        # 构造时提供 icon_only_side，让后续样式更新继续使用同一边长。
        self._close_btn.clicked.connect(self._on_close_clicked)
        self._close_btn.setVisible(not self._hide_close)

        # 整卡透明度（进出场 / 折叠 / 拖拽）：快照 + painter 透明度实现。
        # 卡片禁止挂 QGraphicsEffect——Button 等子件自带 effect，父子嵌套
        # 会触发 "one painter at a time" 告警洪水。
        self._paint_opacity = 1.0
        self._fade_pixmap: QPixmap | None = None
        self._fade_pending = False
        self._snapshot_visible: list = []
        self._inset_anim: QPropertyAnimation | None = None
        self._content_children: list = [
            self._icon_label,
            self._spinner,
            self._title_label,
            self._desc_label,
            self._close_btn,
        ]

    # ============================================================
    # 几何
    # ============================================================

    def own_pad(self) -> int:
        """按自己的阴影档位算出的留白（不受 region 统一值影响）。"""
        overhang = TOAST_SPEC["close"] // 2 + 2
        return max(tier_margin(self._shadow), overhang)

    def _shadow_pad(self) -> int:
        """卡片四周为阴影（及关闭按钮外溢）预留的空间。

        Note:
            同一个 region 里的卡片必须用同一个留白：region 按统一宽度和 x 摆放，
            若某张卡按自己（更小）的留白绘制，可见主体就会被撑宽并错位。
        """
        return self._pad_override if self._pad_override is not None else self.own_pad()

    def _apply_root_margins(self):
        """内容布局的外边距 = 阴影留白 + 内边距；留白变化时必须重设，否则内容和背景错位。"""
        pad = self._shadow_pad()
        px, py = TOAST_SPEC["padding_x"], TOAST_SPEC["padding_y"]
        self._root.setContentsMargins(pad + px, pad + py, pad + px, pad + py)

    def set_pad_override(self, pad: int | None):
        """设置 region 下发的统一留白；值变化时重算高度并重绘。

        Args:
            pad: 统一留白（像素）；None 恢复为自己档位的留白。
        """
        if not self._alive() or pad == self._pad_override:
            return
        self._pad_override = pad
        self._apply_root_margins()
        self._relayout()
        self.update()

    @property
    def pad_top(self) -> int:
        """返回卡片顶部为阴影预留的空间。"""
        return self._shadow_pad()

    @property
    def pad_bottom(self) -> int:
        """返回卡片底部为阴影预留的空间。"""
        return self._shadow_pad()

    @property
    def pad_left(self) -> int:
        """返回卡片左侧为阴影预留的空间。"""
        return self._shadow_pad()

    def content_height(self) -> int:
        """卡片可见主体高度（不含阴影留白），供外层堆叠计算。"""
        return max(0, self.height() - 2 * self._shadow_pad())

    def _content_rect(self) -> QRectF:
        """返回扣除阴影留白与折叠内缩后的内容矩形。"""
        pad = self._shadow_pad()
        return QRectF(
            pad + self._width_inset,
            pad,
            max(0.0, self.width() - 2 * pad - 2 * self._width_inset),
            max(0.0, self.height() - 2 * pad),
        )

    def _resolve_radius(self) -> float:
        """解析当前圆角档位对应的像素半径。"""
        if self._radius == "full":
            return self.content_height() / 2.0
        return float(RADIUS.get(self._radius, RADIUS["md"]).rstrip("px"))

    def sizeHint(self):
        """返回卡片的建议尺寸。"""
        return QSize(
            TOAST_SPEC["width"] + 2 * self._shadow_pad(),
            self.height() if self.height() > 0 else 64,
        )

    def resizeEvent(self, event):
        """尺寸变化时触发内部重排。"""
        super().resizeEvent(event)
        self._relayout()

    def _relayout(self):
        """按内容重算高度与各子件位置。

        Note:
            高度手动累加——wordWrap QLabel 的 sizeHint 有虚增倾向，
            描述行高需按可用宽走 heightForWidth。
        """
        if self._fade_pixmap is not None or self._fade_pending:
            return
        pad = self._shadow_pad()
        layout_changed = self._root.activate()
        end = self._end_content
        end_size = end.sizeHint() if end is not None else None
        signature = (
            self._text_avail_width(),
            pad,
            self._title_text,
            self._desc_label.text(),
            self._title_label.font().key(),
            self._desc_label.font().key(),
            self._title_label.isHidden(),
            self._desc_label.isHidden(),
            end_size,
        )
        if not layout_changed and signature == getattr(self, "_layout_signature", None):
            self._position_controls()
            return

        # 显隐用 isHidden() 判定（只看自身 hide 标志）；isVisible() 在父未
        # show 的构造期恒 False，会把 title/desc 高度算成 0
        title_h = self._title_label.sizeHint().height() if not self._title_label.isHidden() else 0
        if not self._desc_label.isHidden():
            desc_h = max(
                self._desc_label.heightForWidth(self._text_avail_width()),
                self._desc_label.fontMetrics().height(),
            )
        else:
            desc_h = 0
        end_h = end_size.height() if end_size is not None else 0
        content_h = max(TOAST_SPEC["icon"], title_h + desc_h, end_h)
        self.setFixedHeight(content_h + 2 * (TOAST_SPEC["padding_y"] + pad))

        self._apply_title_elide()
        self._position_controls()
        self._layout_signature = signature

    def _position_controls(self):
        """按当前实际几何定位关闭按钮与加载图标。"""
        rect = self._content_rect()
        btn = self._close_btn
        # 用户指定位置：X 相对内容区右上角左移 8px、下移 8px
        # （按钮中心距右缘/顶缘 12px，24px 按钮的右缘与顶缘恰与内容区平齐）
        btn.move(
            int(rect.right() - btn.width() // 2 - 12),
            int(rect.top() - btn.height() // 2 + 12),
        )
        btn.raise_()
        self._spinner.move(self._icon_label.x(), self._icon_label.y())

    def _text_avail_width(self) -> int:
        """取文本列可用宽度；已被外部定过宽就按实际宽，否则回落 sizeHint。"""
        resized = self.testAttribute(Qt.WidgetAttribute.WA_Resized)
        w = self.width() if resized else self.sizeHint().width()
        pad = self._shadow_pad()
        rect_w = max(0.0, w - 2 * pad - 2 * self._width_inset)
        icon_w = 0 if self._hide_icon else TOAST_SPEC["icon"] + TOAST_SPEC["content_gap"]
        # 左右各有一份 padding_x：此前漏减右侧一份，elide 判定的可用宽
        # 比文本列实际宽 12px，长标题不触发截断、钻进关闭按钮区
        avail = int(rect_w) - icon_w - 2 * TOAST_SPEC["padding_x"]
        # end_content 占据文本列右侧（含一处列间距），一并扣除
        end = self._end_content
        if end is not None:
            avail -= end.sizeHint().width() + TOAST_SPEC["content_gap"]
        return max(0, avail)

    def _apply_title_elide(self):
        """标题单行截断（HeroUI: title truncate）。"""
        fm = self._title_label.fontMetrics()
        avail = max(1, self._text_avail_width())
        text = self._title_text
        if not text:
            self._title_label.setText("")
        elif fm.horizontalAdvance(text) <= avail:
            self._title_label.setText(text)
        else:
            # 部分平台字体下 fm.elidedText 会返回空串或别的省略形式，需自算兜底
            elided = fm.elidedText(text, Qt.TextElideMode.ElideRight, avail)
            if not elided.endswith("…"):
                elided = self._elide_right(fm, text, avail)
            self._title_label.setText(elided)
        self._apply_child_visible(self._title_label, bool(text))

    def _elide_right(self, fm, text: str, avail: int) -> str:
        """二分出可容纳的最长前缀，追加省略号。"""
        dots = "…"
        dot_w = fm.horizontalAdvance(dots)
        if dot_w >= avail:
            return dots
        lo, hi = 0, len(text)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if fm.horizontalAdvance(text[:mid]) + dot_w <= avail:
                lo = mid
            else:
                hi = mid - 1
        return text[:lo] + dots

    # ============================================================
    # 绘制
    # ============================================================

    def paintEvent(self, event):
        """绘制卡片外观，淡入淡出期间改画半透明快照。"""
        if self._paint_opacity <= 0.001:
            return
        # 淡入淡出期间：子件已隐藏，改画半透明快照
        if self._fade_pixmap is not None:
            painter = QPainter(self)
            painter.setOpacity(self._paint_opacity)
            painter.drawPixmap(0, 0, self._fade_pixmap)
            return

        layers = layers_for(self._shadow, self._theme)
        rect = self._content_rect()
        if rect.width() <= 0 or rect.height() <= 0:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        radius = self._resolve_radius()

        # 1) 阴影：公共阴影（多层预合成 + 九宫格缓存）
        paint_shadow(painter, QRectF(rect), radius, layers)

        # 2) 主体背景 + 边框
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self._styles["base_bg"]))
        painter.drawRoundedRect(rect, radius, radius)
        paint_inset(painter, QRectF(rect), radius, layers)

        bw = self._styles["border_width"]
        if bw > 0 and self._styles["border_color"]:
            painter.setPen(QColor(self._styles["border_color"]))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(
                rect.adjusted(bw / 2, bw / 2, -bw / 2, -bw / 2),
                max(0.0, radius - bw / 2),
                max(0.0, radius - bw / 2),
            )

        # 3) 倒计时进度覆层（HeroUI: inset-0 半透明色块从左推进）
        if self._show_progress and self._progress > 0.0:
            painter.save()
            clip = QPainterPath()
            clip.addRoundedRect(rect, radius, radius)
            painter.setClipPath(clip)
            color = QColor(self._styles["progress_color"])
            color.setAlphaF(TOAST_SPEC["progress_alpha"])
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawRect(
                QRectF(
                    rect.left(),
                    rect.top(),
                    rect.width() * min(1.0, self._progress),
                    rect.height(),
                )
            )
            painter.restore()

    # ============================================================
    # 样式
    # ============================================================

    def _apply_styles(self):
        """重建颜色 token 并应用到标题、描述、关闭按钮与图标。"""
        self._styles = build_toast_styles(self._variant, self._color, self._theme)
        s = self._styles
        self._title_label.set_color(s["title_color"])
        self._desc_label.set_color(s["desc_color"])
        self._close_btn.set_icon_color(s["close_color"])
        self._refresh_icon()
        self.update()

    def _resolve_icon_name(self) -> str | None:
        """返回当前应显示的图标名，自定义图标优先。"""
        if self._icon_src:
            return self._icon_src
        key = self._severity or self._color
        return TOAST_SEVERITY_ICONS.get(key, TOAST_SEVERITY_ICONS["default"])

    def _refresh_icon(self):
        """按隐藏或加载状态刷新图标与 Spinner 的显示。"""
        if self._hide_icon or self._loading:
            self._icon_label.hide()
            return
        self._icon_label.show()
        name = self._resolve_icon_name()
        if not name:
            return
        size = TOAST_SPEC["icon"]
        pix = load_svg_icon(name, size=size, color=self._styles["icon_color"])
        self._icon_label.setPixmap(
            pix.scaled(
                size,
                size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    # ============================================================
    # 倒计时
    # ============================================================

    def start_countdown(self):
        """开始自动关闭倒计时（timeout<=0 或 loading 时不启动）。"""
        if self._timeout <= 0 or self._loading:
            return
        self._elapsed_before = 0
        self._paused = False
        self._clock.start()
        self._timer.start()

    def set_paused(self, paused: bool):
        """暂停 / 恢复倒计时（hover 或区域展开时由外层调用）。"""
        if self._timeout <= 0 or self._loading:
            return
        if paused == self._paused:
            return
        if paused:
            self._elapsed_before += self._clock.elapsed()
            self._timer.stop()
        else:
            self._clock.restart()
            self._timer.start()
        self._paused = paused

    def stop_countdown(self):
        """停止倒计时并清除暂停态。"""
        self._timer.stop()
        self._paused = False

    def _on_tick(self):
        """更新倒计时进度，到点发出 timeout_reached 信号。"""
        elapsed = self._elapsed_before + (0 if self._paused else self._clock.elapsed())
        if self._timeout <= 0:
            return
        self._progress = min(1.0, elapsed / self._timeout)
        if self._show_progress:
            self.update()
        if elapsed >= self._timeout:
            self._timer.stop()
            self.timeout_reached.emit()

    # ============================================================
    # 交互
    # ============================================================

    def enterEvent(self, event):
        """进入卡片时发出 hover_changed(True) 信号。"""
        self.hover_changed.emit(True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        """离开卡片时发出 hover_changed(False) 信号；拖拽中跳过。"""
        if self._drag_origin is not None:
            super().leaveEvent(event)
            return
        self.hover_changed.emit(False)
        super().leaveEvent(event)

    def _hits_body(self, global_pos: QPoint) -> bool:
        """全局坐标点是否落在本卡的可见主体内（不含透明的阴影留白）。"""
        local = self.mapFromGlobal(global_pos)
        return self._content_rect().contains(local.x(), local.y())

    def _card_at(self, global_pos: QPoint) -> Toast | None:
        """找出全局坐标点下真正被点中的卡片：可见主体包含该点、层级最高的那张。"""
        parent = self.parentWidget()
        if parent is None:
            return None
        hit = None
        for sib in parent.children():  # 后面的在上层
            if isinstance(sib, Toast) and not sib.isHidden() and sib._hits_body(global_pos):
                hit = sib
        return hit

    def _begin_drag(self, global_pos: QPoint):
        """开始拖拽：记录起点并发出 drag_started。"""
        self._drag_origin = global_pos
        self._drag_delta = QPoint()
        self.drag_started.emit()

    def _move_drag(self, global_pos: QPoint):
        """拖拽中：计算位移并发出 drag_moved。"""
        if self._drag_origin is None:
            return
        self._drag_delta = global_pos - self._drag_origin
        self.drag_moved.emit(self._drag_delta.x(), self._drag_delta.y())

    def _end_drag(self):
        """结束拖拽：发出 drag_finished 并清理拖拽态。"""
        if self._drag_origin is None:
            return
        dx, dy = self._drag_delta.x(), self._drag_delta.y()
        self._drag_origin = None
        self._drag_delta = QPoint()
        self.drag_finished.emit(dx, dy, self._should_close_by_drag(dx, dy))

    def mousePressEvent(self, event):
        """记录拖拽起点并发出 drag_started 信号。

        Note:
            卡片控件含透明的阴影留白，相邻卡片的留白会盖住上一张卡的可见区域。
            点在自己可见主体之外时，把拖拽转交给真正被点中的那张卡；
            都没点中（纯透明区）就忽略。
        """
        if event.button() == Qt.MouseButton.LeftButton:
            gpos = event.globalPosition().toPoint()
            if self._hits_body(gpos):
                self._begin_drag(gpos)
            else:
                target = self._card_at(gpos)
                if target is not None and target is not self:
                    self._drag_proxy = target
                    target._begin_drag(gpos)
                else:
                    event.ignore()
                    return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        """拖拽中计算位移并发出 drag_moved 信号。"""
        gpos = event.globalPosition().toPoint()
        if self._drag_proxy is not None and shiboken6.isValid(self._drag_proxy):
            self._drag_proxy._move_drag(gpos)
        elif self._drag_origin is not None:
            self._move_drag(gpos)
        else:
            super().mouseMoveEvent(event)
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        """拖拽结束时发出 drag_finished 信号并清理拖拽态。"""
        proxy, self._drag_proxy = self._drag_proxy, None
        if proxy is not None:
            if shiboken6.isValid(proxy):
                proxy._end_drag()
        elif self._drag_origin is not None:
            self._end_drag()
        super().mouseReleaseEvent(event)

    def _should_close_by_drag(self, dx: int, dy: int) -> bool:
        """按 placement 判定拖拽是否越过阈值（HeroUI SWIPE_THRESHOLD）。"""
        if self._placement == "top-center":
            return dy <= -TOAST_SPEC["swipe_threshold_y"]
        if self._placement == "bottom-center":
            return dy >= TOAST_SPEC["swipe_threshold_y"]
        if "right" in self._placement:
            return dx >= TOAST_SPEC["swipe_threshold_x"]
        return dx <= -TOAST_SPEC["swipe_threshold_x"]

    def _on_close_clicked(self):
        """关闭按钮点击：停倒计时、执行回调并发出 closed 信号。"""
        self.stop_countdown()
        if self._on_close:
            self._on_close()
        self.closed.emit()

    # ============================================================
    # 对外控制
    # ============================================================

    def _alive(self) -> bool:
        """卡片被关闭销毁后，外部回调（如异步完成）仍可能调用 setter。"""
        return shiboken6.isValid(self)

    def set_opacity(self, value: float):
        """设置整卡绘制透明度。"""
        self._set_paint_opacity(value)

    # ============================================================
    # 整卡淡入淡出（快照模式，替代 QGraphicsOpacityEffect）
    # ============================================================

    def _get_paint_opacity(self) -> float:
        """返回当前整卡绘制透明度。"""
        return self._paint_opacity

    def _set_paint_opacity(self, value: float):
        """钳制并应用整卡绘制透明度，必要时启用或结束快照。"""
        value = max(0.0, min(1.0, float(value)))
        if abs(value - self._paint_opacity) < 0.001:
            return
        self._paint_opacity = value
        if value >= 0.999:
            self._end_fade_snapshot()
        elif value <= 0.001 and self._fade_pixmap is None and not self._fade_pending:
            self._fade_pending = True
            self._snapshot_visible = [w for w in self._content_children if not w.isHidden()]
            for w in self._snapshot_visible:
                w.hide()
        else:
            self._take_fade_snapshot()
        self.update()

    paint_opacity = Property(float, _get_paint_opacity, _set_paint_opacity)

    def _take_fade_snapshot(self):
        """把当前完整外观（含子件）渲染成快照，然后隐藏子件。"""
        if self._fade_pixmap is not None:
            return
        if self.width() <= 0 or self.height() <= 0:
            return
        if self._fade_pending:
            self._fade_pending = False
            for w in self._snapshot_visible:
                w.show()
        pm = transparent_pixmap(self.size(), self.devicePixelRatioF())
        # 禁用默认的 DrawWindowBackground：它会把窗口底色（palette window，
        # 亮色=白/暗色=黑）整矩形不透明地画进快照，四周阴影留白区变成一圈
        # 实色底，半透明绘制时就是用户看到的「主题色矩形块（像边距一样）」
        opacity = self._paint_opacity
        self._paint_opacity = 1.0
        try:
            self.render(pm, QPoint(), QRect(), QWidget.RenderFlag.DrawChildren)
        finally:
            self._paint_opacity = opacity
        self._fade_pixmap = pm
        # 只隐藏快照前可见的子件；故意隐藏的（Spinner/icon）恢复时不能被强拉出来
        self._snapshot_visible = [w for w in self._content_children if not w.isHidden()]
        for w in self._snapshot_visible:
            w.hide()
        self.update()

    def _apply_child_visible(self, w, visible: bool):
        """快照淡入淡出期间只记录子件显隐意图，不动 widget（防实心 X 重影）。"""
        if self._fade_pixmap is not None or self._fade_pending:
            if visible and w not in self._snapshot_visible:
                self._snapshot_visible.append(w)
            elif not visible and w in self._snapshot_visible:
                self._snapshot_visible.remove(w)
            return
        w.setVisible(visible)

    def _end_fade_snapshot(self):
        """结束快照：恢复快照前可见的子件。"""
        if self._fade_pixmap is None and not self._fade_pending:
            return
        self._fade_pixmap = None
        self._fade_pending = False
        for w in self._snapshot_visible:
            w.show()
        self._snapshot_visible = []
        self._relayout()
        self.update()

    def set_width_inset(self, inset: float):
        """折叠堆叠时让背景左右内缩（近似 HeroUI scaleX），不触发文字重排。"""
        if abs(inset - self._width_inset) < 0.01:
            return
        self._width_inset = inset
        self.update()

    def _get_width_inset(self) -> float:
        """返回当前背景左右内缩量。"""
        return self._width_inset

    def _set_width_inset_prop(self, value: float):
        """设置背景左右内缩量，供 Qt 属性动画调用。"""
        self.set_width_inset(value)

    width_inset = Property(float, _get_width_inset, _set_width_inset_prop)

    def animate_width_inset(self, target: float):
        """把背景内缩量动画过渡到目标值。"""
        if self._inset_anim is not None and self._inset_anim.endValue() == float(target):
            return
        tween_property(
            self,
            "_inset_anim",
            b"width_inset",
            float(target),
            duration=TOAST_SPEC["duration_move"],
            easing=QEasingCurve.Type.Linear,
        )

    def sync_height(self):
        """宽度变化后立即按新宽度重算高度（入列前调用，避免显示时高度跳变）。"""
        self._relayout()

    def set_placement(self, placement: str):
        """设置卡片弹出方位。"""
        self._placement = placement

    def set_loading(self, loading: bool):
        """loading 时图标换 Spinner 并停掉倒计时（对齐 HeroUI promise 行为）。"""
        if not self._alive():
            return
        self._loading = loading
        self._apply_child_visible(self._spinner, loading)
        if loading:
            self.stop_countdown()
        else:
            self.start_countdown()
        self._refresh_icon()
        self._relayout()
        self.content_changed.emit()

    def set_title(self, title: str):
        """更新标题文本并重排、通知外层。"""
        if not self._alive():
            return
        self._title_text = title
        self._apply_title_elide()
        self._relayout()
        self.content_changed.emit()

    def set_description(self, description: str):
        """更新描述文本并重排、通知外层。"""
        if not self._alive():
            return
        self._desc_label.setText(description)
        self._apply_child_visible(self._desc_label, bool(description))
        self._relayout()
        self.content_changed.emit()

    def set_end_content(self, widget: QWidget | None):
        """替换卡片右侧的自定义控件并重排。"""
        if not self._alive():
            return
        if self._end_content is not None:
            self._root.removeWidget(self._end_content)
            if self._end_content in self._content_children:
                self._content_children.remove(self._end_content)
            safe_delete(self._end_content)
        self._end_content = widget
        if widget is not None:
            widget.setParent(self)
            self._root.addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)
            widget.show()
            self._content_children.append(widget)
        self._relayout()
        self.content_changed.emit()

    def set_color(self, color: str):
        """更新语义配色并重新应用样式。"""
        if not self._alive():
            return
        self._color = color
        self._apply_styles()

    def set_variant(self, variant: str):
        """更新外观变体并重新应用样式。"""
        if not self._alive():
            return
        self._variant = variant
        self._apply_styles()

    def set_radius(self, radius: str):
        """更新圆角档位并请求重绘。"""
        if not self._alive():
            return
        self._radius = radius
        self.update()

    def set_shadow(self, shadow: str):
        """更新阴影档位并重排、请求重绘。"""
        if not self._alive():
            return
        self._shadow = shadow
        self._apply_root_margins()
        self._relayout()
        self.update()

    def set_hide_icon(self, hide: bool):
        """设置是否隐藏图标并刷新图标显示。"""
        if not self._alive():
            return
        self._hide_icon = hide
        self._refresh_icon()
        self._relayout()

    def set_hide_close_button(self, hide: bool):
        """设置是否隐藏关闭按钮并刷新其可见性。"""
        if not self._alive():
            return
        self._hide_close = hide
        self._refresh_close_visibility()

    def set_folded(self, folded: bool):
        """折叠堆叠时隐藏非最新卡的关闭按钮：露出边条不该带出 X，
        且旧卡的 X 会被最新卡的整体命中区挡住、点了没反应。"""
        if not self._alive():
            return
        if self._folded == folded:
            return
        self._folded = folded
        self._refresh_close_visibility()

    def _refresh_close_visibility(self):
        """按隐藏标志与折叠态刷新关闭按钮可见性。"""
        self._apply_child_visible(self._close_btn, not self._hide_close and not self._folded)

    def set_show_timeout_progress(self, show: bool):
        """设置是否绘制倒计时进度覆层并请求重绘。"""
        if not self._alive():
            return
        self._show_progress = show
        self.update()

    def set_theme(self, theme: str):
        """切换主题模式，auto 时向 ThemeProvider 注册或注销。"""
        if not self._alive():
            return
        if theme == "auto":
            self._theme_mode = "auto"
            resolved = ThemeProvider.instance().current_theme
            ThemeProvider.instance().register(self)
        else:
            if self._theme_mode == "auto":
                ThemeProvider.instance().unregister(self)
            self._theme_mode = theme
            resolved = theme
        self._apply_provider_theme(resolved)

    def _apply_provider_theme(self, theme: str):
        """应用主题到各子控件并重建样式。"""
        if self._theme == theme:
            return
        self._theme = theme
        self._title_label.set_theme(theme)
        self._desc_label.set_theme(theme)
        self._close_btn.set_theme(theme)
        self._apply_styles()

    @staticmethod
    def _resolve_theme(mode: str) -> str:
        """把主题模式解析为具体的 light 或 dark 值。"""
        if mode in ("light", "dark"):
            return mode
        return ThemeProvider.instance().current_theme
