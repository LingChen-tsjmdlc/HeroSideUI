"""快速绘制品牌首帧，按需挂载启动状态和自定义内容。"""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFontMetrics, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QVBoxLayout, QWidget

_LOGO_SIZE = 62


class StartupContent(QWidget):
    """在原位切换启动占位画面和全窗自定义内容。"""

    entrance_finished = Signal()

    def __init__(
        self,
        parent: QWidget,
        title: str,
        subtitle: str,
        logo: QImage | QPixmap | None,
        first_frame: QImage | QPixmap | None,
        image_fit: str,
        *,
        animate_logo: bool,
        animate_text: bool,
        entrance_duration: int,
        glow_radius: float,
    ):
        """保存已准备好的品牌素材，稍后按窗口尺寸绘制。

        Args:
            parent: 启动窗口。
            title: 产品名。
            subtitle: 产品副标题。
            logo: 默认布局中的标记。
            first_frame: 整窗占位图。
            image_fit: 占位图的适配方式。
            animate_logo: 是否播放标志的缩放淡入。
            animate_text: 是否播放标题区的上浮。
            entrance_duration: 内容入场动画时长，单位为毫秒。
            glow_radius: 标志背光的模糊半径，零表示关闭。
        """
        super().__init__(parent)
        self._title = title
        self._subtitle = subtitle
        self._logo = logo if logo is not None and not logo.isNull() else None
        self._first_frame = first_frame
        self._image_fit = image_fit
        self._host = None
        self._custom = False
        self._ready = False
        self._progress = None
        self._indeterminate = False
        self._disable_animation = False
        self._show_status = False
        self._status = ""
        self._value = None
        self._animate_logo = animate_logo and self._logo is not None
        self._animate_text = animate_text and bool(title or subtitle)
        self._entrance_duration = entrance_duration
        self._entrance_progress = 1.0
        self._entrance_animation = None
        self._glow_radius = glow_radius
        self._glow = None
        self._glow_pending = False
        self._glow_fade_from = 0.0

    def host(self) -> QWidget:
        """按需获取带有零边距布局的全窗内容槽。

        Returns:
            在启动内容生命周期内保持同一对象的容器。
        """
        if self._host is None:
            self._host = QWidget(self)
            layout = QVBoxLayout(self._host)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)
            self._place_children()
            self._host.setVisible(self._custom and self._ready)
        return self._host

    def set_custom(self, enabled: bool, ready: bool) -> None:
        """同步内容槽可见性和品牌占位图。

        Args:
            enabled: 当前会话是否使用自定义模式。
            ready: 首帧是否已经完成。
        """
        self._custom = enabled
        self._ready = ready
        if enabled:
            self._stop_entrance()
        if self._host is not None:
            self._host.setVisible(enabled and ready)
        if self._progress is not None:
            self._progress.setVisible(not enabled and ready)
        self.set_state(self._status, self._value)
        self.update()

    def set_theme(self, theme: str, foreground: QColor) -> None:
        """更新文字色以及已创建的进度控件。

        Args:
            theme: 当前有效的亮色或暗色。
            foreground: 内置文字色。
        """
        self._theme = theme
        self._foreground = foreground
        if self._progress is not None:
            self._progress.set_theme(theme)
        self.update()

    def enable_details(
        self, show_status: bool, show_progress: bool, disable_animation: bool
    ) -> None:
        """在首帧完成后挂载可选的内置进度。

        Args:
            show_status: 显示状态说明。
            show_progress: 显示线性进度。
            disable_animation: 未知进度使用静态状态。
        """
        self._show_status = show_status
        self._disable_animation = disable_animation
        if show_progress and self._progress is None:
            from ..progress import Progress

            self._progress = Progress(
                size="sm", theme=self._theme, disable_animation=disable_animation, parent=self
            )
            self._place_children()
        self.set_custom(self._custom, self._ready)
        if self._title or self._subtitle or show_status or show_progress:
            from ...core import FontProvider

            provider = FontProvider.instance()
            if not provider.is_registered(self):
                provider.register(self)
                self._apply_font()

    def _apply_font(self) -> None:
        """首帧之后同步全局字体，供品牌文字和进度说明绘制。"""
        from ...core import make_qfont

        self.setFont(make_qfont(style_name=False))
        self.update()

    def set_state(self, text: str, value: float | None) -> None:
        """同步内置状态行与进度值。

        Args:
            text: 状态文字。
            value: 0 到 100 的值或未知进度。
        """
        changed = self._status != text or self._value != value
        self._status = text
        self._value = value
        if self._progress is not None:
            indeterminate = value is None and not self._disable_animation and not self._custom
            self._progress.set_value(0 if value is None else value)
            if indeterminate != self._indeterminate:
                self._indeterminate = indeterminate
                self._progress.set_is_indeterminate(indeterminate)
        if changed:
            self.update()

    def reset_entrance(self) -> None:
        """把内置品牌元素恢复为首帧的入场位置。"""
        self._stop_entrance()
        self._glow_fade_from = 0.0
        if (
            not self._custom
            and self._first_frame is None
            and self._entrance_duration
            and (self._animate_logo or self._animate_text)
        ):
            self._entrance_progress = 0.0
        self.update()

    def play_entrance(self) -> None:
        """在首帧之后生成背光并启动共享过渡。"""
        if self._custom or self._first_frame is not None:
            self.entrance_finished.emit()
            return
        needs_glow = self._logo is not None and bool(self._glow_radius) and self._glow is None
        animated = self._entrance_progress < 1.0
        if animated:
            from ...animation import tween_value

            self._glow_pending = needs_glow
            tween_value(
                self,
                "_entrance_animation",
                self._entrance_progress,
                1.0,
                self._set_entrance_progress,
                duration=self._entrance_duration,
                easing=QEasingCurve.Type.OutQuad,
                on_finished=self.entrance_finished.emit,
            )
        else:
            if needs_glow:
                self._prepare_glow()
            self.entrance_finished.emit()

    def _prepare_glow(self) -> None:
        """生成背光，并从生成时的进度开始显现。"""
        if not self.isVisible() or self._custom or self._entrance_progress == 0:
            return
        from ._logo_glow import logo_backlight

        self._glow = logo_backlight(self._logo, _LOGO_SIZE, self._glow_radius)
        self._glow_fade_from = self._entrance_progress
        if self._entrance_progress == 1.0:
            self.update()

    def _set_entrance_progress(self, value: float) -> None:
        """同步共享的入场进度和品牌绘制。

        Args:
            value: 0 到 1 的缓动进度。
        """
        self._entrance_progress = value
        self.update()

    def _stop_entrance(self) -> None:
        """结束已隐藏或让出绘制区的入场动画。"""
        if self._entrance_animation is not None:
            from ...animation import stop_tween

            stop_tween(self, "_entrance_animation")
        self._glow_pending = False
        self._entrance_progress = 1.0

    def _place_children(self) -> None:
        """把内容槽铺满并将进度固定在底部。"""
        if self._host is not None:
            self._host.setGeometry(self.rect())
        if self._progress is not None:
            inset = min(38, self.width() // 12)
            height = self._progress.sizeHint().height()
            self._progress.setGeometry(
                inset, self.height() - 26 - height, self.width() - 2 * inset, height
            )

    def resizeEvent(self, event) -> None:
        """调整内部布局。

        Args:
            event: Qt 尺寸变化事件。
        """
        super().resizeEvent(event)
        self._place_children()

    def hideEvent(self, event) -> None:
        """品牌内容隐藏时停止入场。

        Args:
            event: Qt 隐藏事件。
        """
        self._stop_entrance()
        super().hideEvent(event)

    def paintEvent(self, event) -> None:
        """绘制轻量品牌图、文字和可选状态行。

        Args:
            event: Qt 重绘事件。
        """
        if self._custom and self._ready and self._host is not None and self._host.layout().count():
            return
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            if self._first_frame is not None:
                self._draw_image(painter, self._first_frame, QRectF(self.rect()), self._image_fit)
            elif not self._custom:
                self._draw_brand(painter)
            if self._ready and not self._custom:
                self._draw_status(painter)
        if self._glow_pending and self._entrance_progress > 0:
            # 先提交真正发生位移的一帧，再生成背光。
            self._glow_pending = False
            QTimer.singleShot(0, self, self._prepare_glow)

    def _draw_brand(self, painter: QPainter) -> None:
        """居中绘制可选标志和品牌文字。

        Args:
            painter: 当前内容层的绘制器。
        """
        title = self.font()
        title.setPixelSize(27)
        title.setWeight(title.Weight.DemiBold)
        subtitle = self.font()
        subtitle.setPixelSize(13)
        logo_size = min(_LOGO_SIZE, self.height() // 3, self.width() // 3)
        gap = 15 if self._logo is not None and self._title else 0
        title_height = QFontMetrics(title).height() if self._title else 0
        subtitle_height = QFontMetrics(subtitle).height() + 5 if self._subtitle else 0
        total = (logo_size + gap if self._logo is not None else 0) + title_height + subtitle_height
        top = (self.height() - total) / 2 - min(21, self.height() // 10)
        if self._logo is not None:
            rect = QRectF((self.width() - logo_size) / 2, top, logo_size, logo_size)
            self._draw_logo(painter, rect)
            top += logo_size + gap
        title_offset = subtitle_offset = 0.0
        if self._animate_text:
            remaining = 1 - self._entrance_progress
            title_offset = 12 * remaining
            subtitle_offset = 15 * remaining
        self._draw_text(painter, self._title, title, top + title_offset, title_height)
        self._draw_text(
            painter,
            self._subtitle,
            subtitle,
            top + title_height + 5 + subtitle_offset,
            subtitle_height,
        )

    def _draw_logo(self, painter: QPainter, rect: QRectF) -> None:
        """同心缩放标志和背光，将清晰标志叠在上面。

        Args:
            painter: 内容绘制器。
            rect: 标志在入场完成后的区域。
        """
        progress = self._entrance_progress if self._animate_logo else 1.0
        scale = 0.82 + 0.18 * progress
        opacity = 0.35 + 0.65 * progress
        target = QRectF(rect.topLeft(), rect.size() * scale)
        target.moveCenter(rect.center())
        painter.save()
        if self._glow is not None:
            glow_size = self._glow.deviceIndependentSize() * (target.width() / _LOGO_SIZE)
            glow_rect = QRectF(target.topLeft(), glow_size)
            glow_rect.moveCenter(target.center())
            fade_from = self._glow_fade_from
            strength = (
                max(0.0, (self._entrance_progress - fade_from) / (1 - fade_from))
                if fade_from < 1.0
                else 1.0
            )
            painter.setOpacity(opacity * strength)
            painter.drawPixmap(glow_rect, self._glow, QRectF(self._glow.rect()))
        painter.setOpacity(opacity)
        self._draw_image(painter, self._logo, target, "contain")
        painter.restore()

    def _draw_text(self, painter, text, font, top, height) -> None:
        """在品牌区居中绘制单行并裁掉超长文字。

        Args:
            painter: 内容绘制器。
            text: 待显示的文本。
            font: 文本字体。
            top: 文字区域起点。
            height: 文字区域高度。
        """
        if text:
            painter.setFont(font)
            painter.setPen(self._foreground)
            rect = QRectF(12, top, max(0, self.width() - 24), height)
            value = QFontMetrics(font).elidedText(
                text, Qt.TextElideMode.ElideRight, int(rect.width())
            )
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, value)

    def _draw_status(self, painter: QPainter) -> None:
        """绘制进度条上方的状态行。

        Args:
            painter: 内容绘制器。
        """
        if not self._show_status and self._progress is None:
            return
        inset = min(38, self.width() // 12)
        top = self._progress.y() - 22 if self._progress is not None else self.height() - 42
        font = self.font()
        font.setPixelSize(12)
        painter.setFont(font)
        painter.setPen(self._foreground)
        width = self.width() - 2 * inset
        rect = QRectF(inset, top, width, 17)
        if self._progress is not None and self._value is not None:
            painter.drawText(rect, Qt.AlignmentFlag.AlignRight, f"{self._value:g}%")
            rect.setWidth(max(0, width - 64))
        if self._show_status:
            text = QFontMetrics(font).elidedText(
                self._status, Qt.TextElideMode.ElideRight, int(rect.width())
            )
            painter.drawText(rect, Qt.AlignmentFlag.AlignLeft, text)

    @staticmethod
    def _draw_image(painter, image, bounds, fit) -> None:
        """保持宽高比绘制像素图或图像。

        Args:
            painter: 内容绘制器。
            image: 已准备好的图像。
            bounds: 目标区域。
            fit: contain 或 cover。
        """
        if image.isNull():
            return
        mode = Qt.AspectRatioMode.KeepAspectRatio
        if fit == "cover":
            mode = Qt.AspectRatioMode.KeepAspectRatioByExpanding
        size = image.deviceIndependentSize().scaled(bounds.size(), mode)
        paint_rect = QRectF(bounds.topLeft(), size)
        paint_rect.moveCenter(bounds.center())
        painter.save()
        painter.setClipRect(bounds)
        if isinstance(image, QImage):
            painter.drawImage(paint_rect, image, QRectF(image.rect()))
        else:
            painter.drawPixmap(paint_rect, image, QRectF(image.rect()))
        painter.restore()
