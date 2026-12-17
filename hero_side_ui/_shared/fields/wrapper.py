"""输入类组件的外框画布，自绘背景、边框与圆角。"""

from math import ceil

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QPixmapCache
from PySide6.QtWidgets import QFrame, QWidget

from ...animation import tween_property


# ============================================================
# inputWrapper：带背景/边框/圆角的画布
# ============================================================
class InputWrapper(QFrame):
    """输入框背景容器：QPainter 自绘背景/边框/圆角，三颜色 Property 走
    QPropertyAnimation 做 150ms 过渡。
    """

    def __init__(self, parent: QWidget | None = None):
        """创建自绘背景画布。

        Args:
            parent: Qt 父对象。

        Note:
            关闭 WA_StyledBackground 与 AutoFillBackground，
            背景完全由 paintEvent 负责；三个颜色 Property 走 150ms 补间。
        """
        super().__init__(parent)
        self.setObjectName("heroInputWrapper")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        # 自绘，不需要 Qt 默认背景
        self.setAutoFillBackground(False)

        self._bg_color = QColor(0, 0, 0, 0)
        self._border_color = QColor(0, 0, 0, 0)
        self._bottom_line_color = QColor(0, 0, 0, 0)  # underlined 变体底部静态线
        self._border_width = 0  # 0 = 不画边框
        self._radius_px = 8
        self._show_bottom_line = False  # underlined 模式下为 True
        self._frame_pixmap: QPixmap | None = None
        self._frame_spec: tuple[int, int, float] | None = None

        # 动画
        self._bg_anim = None

        self._border_anim = None

        self._bottom_anim = None

    # ---- Qt Properties (动画插值目标) ----
    from PySide6.QtCore import Property as _QtProperty  # 避免和 typing Property 冲突

    def _get_bg(self) -> QColor:
        """Property getter：当前背景色。

        Returns:
            背景 QColor（可含 alpha）。
        """
        return self._bg_color

    def _set_bg(self, c: QColor):
        """Property setter：写入背景色并重绘。

        Args:
            c: 新颜色，由补间每帧调用。
        """
        if self._bg_color == c:
            return
        self._bg_color = c
        self._frame_pixmap = None
        self.update()

    bg_color = _QtProperty(QColor, _get_bg, _set_bg)

    def _get_border(self) -> QColor:
        """Property getter：当前边框色。

        Returns:
            边框 QColor。
        """
        return self._border_color

    def _set_border(self, c: QColor):
        """Property setter：写入边框色并重绘。

        Args:
            c: 新颜色，由补间每帧调用。
        """
        if self._border_color == c:
            return
        self._border_color = c
        self._frame_pixmap = None
        self.update()

    border_color = _QtProperty(QColor, _get_border, _set_border)

    def _get_bottom(self) -> QColor:
        """Property getter：underlined 底部静态线颜色。

        Returns:
            底线的 QColor。
        """
        return self._bottom_line_color

    def _set_bottom(self, c: QColor):
        """Property setter：写入底线颜色并重绘。

        Args:
            c: 新颜色，由补间每帧调用。
        """
        if self._bottom_line_color == c:
            return
        self._bottom_line_color = c
        self.update()

    bottom_line_color = _QtProperty(QColor, _get_bottom, _set_bottom)

    # ---- 配置接口 ----
    def set_static(self, *, border_width: int, radius_px: int, show_bottom_line: bool):
        """设置非动画属性。

        Args:
            border_width: 边框宽度；0 表示不画边框。
            radius_px: 圆角半径（像素）。
            show_bottom_line: underlined 变体是否画底部静态线。
        """
        if (border_width, radius_px, show_bottom_line) != (
            self._border_width,
            self._radius_px,
            self._show_bottom_line,
        ):
            self._border_width = border_width
            self._radius_px = radius_px
            self._show_bottom_line = show_bottom_line
            self._frame_pixmap = None
            self.update()

    def set_bg_color(self, c: QColor, animate: bool = True):
        """设置背景色，按需走 150ms 补间。

        Args:
            c: 目标颜色。
            animate: False 时直达终态。
        """
        if self._bg_anim is None and self._bg_color == c:
            return
        if animate and self._bg_anim is not None and self._bg_anim.endValue() == c:
            return
        tween_property(self, "_bg_anim", b"bg_color", QColor(c), duration=150, animated=animate)

    def set_border_color(self, c: QColor, animate: bool = True):
        """设置边框色，按需走 150ms 补间。

        Args:
            c: 目标颜色。
            animate: False 时直达终态。
        """
        if self._border_anim is None and self._border_color == c:
            return
        if animate and self._border_anim is not None and self._border_anim.endValue() == c:
            return
        tween_property(
            self, "_border_anim", b"border_color", QColor(c), duration=150, animated=animate
        )

    def set_bottom_line_color(self, c: QColor, animate: bool = True):
        """设置 underlined 底部静态线颜色，按需走 150ms 补间。

        Args:
            c: 目标颜色。
            animate: False 时直达终态。
        """
        if self._bottom_anim is None and self._bottom_line_color == c:
            return
        if animate and self._bottom_anim is not None and self._bottom_anim.endValue() == c:
            return
        tween_property(
            self, "_bottom_anim", b"bottom_line_color", QColor(c), duration=150, animated=animate
        )

    # ---- 手绘背景 + 边框 ----
    def paintEvent(self, event):
        """自绘圆角背景与边框。

        Args:
            event: Qt 绘制事件。

        Note:
            underlined 变体只画底部 2px 静态线并提前返回；
            有边框时把矩形内缩半笔宽避免线条被裁，且背景只在
            alpha > 0 时填充。
        """
        painter = QPainter(self)
        w = self.width()
        h = self.height()
        if self._show_bottom_line:
            if self._bottom_line_color.alpha() > 0:
                painter.fillRect(0, h - 2, w, 2, self._bottom_line_color)
        elif self._bg_anim is not None or self._border_anim is not None:
            self._paint_frame(painter)
        elif w > 0 and h > 0:
            # 同尺寸和外观的静止输入框共用一张透明底图；过渡仍按当前颜色逐帧绘制。
            dpr = painter.device().devicePixelRatioF()
            pixmap = self._frame_pixmap
            spec = (w, h, dpr)
            if pixmap is None or self._frame_spec != spec:
                key = (
                    f"HeroSideUI.InputWrapper:{w}:{h}:{dpr}:{self._radius_px}:"
                    f"{self._border_width}:{self._bg_color.rgba()}:{self._border_color.rgba()}"
                )
                pixmap = QPixmapCache.find(key)
                if pixmap is None:
                    pixmap = QPixmap(ceil(w * dpr), ceil(h * dpr))
                    pixmap.setDevicePixelRatio(dpr)
                    pixmap.fill(Qt.GlobalColor.transparent)
                    cache_painter = QPainter(pixmap)
                    self._paint_frame(cache_painter)
                    cache_painter.end()
                    QPixmapCache.insert(key, pixmap)
                # 持有当前底图的共享引用，绘制时无需反复查全局缓存。
                self._frame_pixmap = pixmap
                self._frame_spec = spec
            painter.drawPixmap(0, 0, pixmap)
        painter.end()

    def _paint_frame(self, painter: QPainter) -> None:
        """用当前颜色绘制圆角背景与边线。

        Args:
            painter: 绘制到当前控件或同尺寸的透明位图。
        """
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w = self.width()
        h = self.height()
        bw = self._border_width
        r = self._radius_px

        # 圆角矩形背景
        if bw > 0:
            # 有边框：先画边框底，再画内部背景
            inner_offset = bw / 2.0
            # 画边框（stroke）
            if self._border_color.alpha() > 0:
                painter.setPen(QPen(self._border_color, bw))
                painter.setBrush(
                    self._bg_color if self._bg_color.alpha() > 0 else Qt.BrushStyle.NoBrush
                )
                rect = QRectF(inner_offset, inner_offset, w - bw, h - bw)
                painter.drawRoundedRect(rect, max(0, r - inner_offset), max(0, r - inner_offset))
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(self._bg_color)
                painter.drawRoundedRect(0, 0, w, h, r, r)
        else:
            # 无边框：只画背景
            painter.setPen(Qt.PenStyle.NoPen)
            if self._bg_color.alpha() > 0:
                painter.setBrush(self._bg_color)
                painter.drawRoundedRect(0, 0, w, h, r, r)
