"""用同一视频接收器绘制内嵌画面和画中画。"""

from os import PathLike, fspath

from PySide6.QtCore import QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QLabel, QWidget

from ..._shared.images import ImageLoader
from ...core import ThemeProvider
from ...themes.theme_values import get_background, get_foreground, get_popup_background
from ._video_glass import VideoGlass

Poster = str | PathLike[str] | QImage | QPixmap | None


class VideoSurface(QWidget):
    """在普通 QWidget 上绘制当前帧，使控制条可作为同级控件叠放。"""

    clicked = Signal()
    picture_geometry_changed = Signal()

    def __init__(self, sink, *, theme: str, parent: QWidget | None = None):
        """绑定视频接收器和纯文字字幕层。

        Args:
            sink: 与共享播放控制器绑定的 QVideoSink。
            theme: auto、light 或 dark。
            parent: Qt 父控件。
        """
        from PySide6.QtMultimedia import QVideoFrame

        super().__init__(parent)
        self._sink = sink
        self._glass = VideoGlass()
        self._paint_options = QVideoFrame.PaintOptions()
        self._paint_options.paintFlags = QVideoFrame.PaintOptions.PaintFlag.DontDrawSubtitles
        self._native_size = QSize()
        self._corner_radius = 0
        self._clip_bounds = QRect()
        self._clip_path = QPainterPath()
        self._poster = QPixmap()
        self._poster_loader: ImageLoader | None = None
        self._caption = self._message_label()
        self._status = self._message_label()
        self._subtitles_enabled = False
        self._bottom_inset = 0
        self._pressed = False
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setMinimumSize(0, 0)
        self.setAccessibleName("视频画面")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        if theme == "auto":
            provider = ThemeProvider.instance()
            provider.theme_changed.connect(self._apply_theme)
            theme = provider.current_theme
        self._apply_theme(theme)
        sink.videoFrameChanged.connect(self.refresh_frame)
        sink.subtitleTextChanged.connect(self._refresh_caption)

    def _message_label(self) -> QLabel:
        """创建浮在画面上的文字提示。

        Returns:
            使用纯文本绘制的提示标签。
        """
        label = QLabel(self)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setWordWrap(True)
        label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        label.hide()
        return label

    def _apply_theme(self, theme: str):
        """更新画面留边、字幕和状态提示的配色。

        Args:
            theme: 已解析的亮色或暗色主题。
        """
        self._paint_options.backgroundColor = QColor(get_background(theme))
        background = QColor(get_popup_background(theme))
        foreground = get_foreground(theme)
        style = (
            f"QLabel {{color: {foreground}; background: rgba("
            f"{background.red()}, {background.green()}, {background.blue()}, 236);"
            " border-radius: 5px; padding: 4px 9px;}"
        )
        for label in (self._caption, self._status):
            label.setStyleSheet(style)
        self._position_labels()
        self.update()

    def set_poster(self, poster: Poster):
        """设置视频首帧之前使用的封面。

        Args:
            poster: 本地路径、图片 URL、图像或 None。
        """
        if self._poster_loader is not None:
            self._poster_loader.load(None)
            self._poster_loader.deleteLater()
            self._poster_loader = None
        self._poster = QPixmap()
        if poster is not None:
            loader = ImageLoader(self)
            self._poster_loader = loader
            loader.loaded.connect(lambda pixmap: self._accept_poster(loader, pixmap))
            loader.load(fspath(poster) if isinstance(poster, PathLike) else poster)
        self.refresh_frame()

    def _accept_poster(self, loader: ImageLoader, pixmap: QPixmap):
        """接收仍属于当前来源的封面。

        Args:
            loader: 发出结果的加载会话。
            pixmap: 加载得到的封面图片。
        """
        if loader is self._poster_loader:
            self._poster = pixmap
            self.refresh_frame()

    def set_fit(self, fit: str):
        """更新画面保持比例的填充方式。

        Args:
            fit: contain 完整显示，cover 裁剪填满。
        """
        modes = {
            "contain": Qt.AspectRatioMode.KeepAspectRatio,
            "cover": Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        }
        mode = modes[fit]
        if mode == self._paint_options.aspectRatioMode:
            return
        self._paint_options.aspectRatioMode = mode
        self._glass.invalidate()
        self.picture_geometry_changed.emit()
        self._position_labels()
        self.update()

    def set_message(self, text: str):
        """设置居中的媒体状态提示。

        Args:
            text: 提示文本，空字符串隐藏。
        """
        if self._status.text() == text:
            return
        self._status.setText(text)
        self._status.setVisible(bool(text))
        self._position_labels()

    def set_subtitle_display(self, enabled: bool):
        """切换当前接收器字幕的显隐。

        Args:
            enabled: 是否在画面下方显示字幕。
        """
        self._subtitles_enabled = enabled
        self._refresh_caption()

    def set_bottom_inset(self, inset: int):
        """为画面内的控制条留出字幕空间。

        Args:
            inset: 控制条占用的逻辑像素。
        """
        if self._bottom_inset == inset:
            return
        self._bottom_inset = inset
        self._position_labels()

    def set_corner_radius(self, radius: int):
        """更新视频和封面的画面圆角。

        Args:
            radius: 逻辑像素半径，0 表示直角。
        """
        if radius != self._corner_radius:
            self._corner_radius = radius
            self._clip_bounds = QRect()
            self.update()

    def picture_path(self, bounds: QRect) -> QPainterPath:
        """返回实际画面的裁剪路径，复用尺寸不变时的路径。

        Args:
            bounds: 画面范围，不含等比显示产生的留边。

        Returns:
            与当前圆角配置对应的画面路径。
        """
        if bounds != self._clip_bounds:
            path = QPainterPath()
            radius = self._corner_radius
            path.addRoundedRect(QRectF(bounds), radius, radius)
            self._clip_bounds, self._clip_path = QRect(bounds), path
        return self._clip_path

    def refresh_frame(self):
        """视频首帧到达时隐藏封面，并合并绘制请求。"""
        self._glass.invalidate()
        frame = self._sink.videoFrame()
        native_size = QSize()
        if frame.isValid():
            native_size = frame.size()
            rotation = frame.rotation().value + frame.surfaceFormat().rotation().value
            if rotation % 180:
                native_size.transpose()
        elif not self._poster.isNull():
            native_size = self._poster.size()
        if native_size != self._native_size:
            self._native_size = native_size
            self.picture_geometry_changed.emit()
            self._position_labels()
        self.update()

    def picture_rect(self) -> QRect:
        """计算画面在控件内实际占用的矩形。

        Returns:
            等比留边后的图像范围，填满画布或无尺寸信息时使用整块区域。
        """
        if self._native_size.isEmpty() or self.size().isEmpty():
            return self.rect()
        if self._paint_options.aspectRatioMode != Qt.AspectRatioMode.KeepAspectRatio:
            return self.rect()
        size = self._native_size.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        return QRect(
            (self.width() - size.width()) // 2,
            (self.height() - size.height()) // 2,
            size.width(),
            size.height(),
        )

    def _refresh_caption(self):
        """同步后端字幕文本。"""
        text = self._sink.subtitleText() if self._subtitles_enabled else ""
        if self._caption.text() == text:
            return
        self._caption.setText(text)
        self._caption.setVisible(bool(text))
        self._position_labels()

    def _position_labels(self):
        """根据窗口大小给文字留出边距并允许换行。"""
        available = max(1, self.width() - 24)
        for label in (self._status, self._caption):
            if label.isHidden():
                continue
            metrics = label.fontMetrics()
            natural = max(map(metrics.horizontalAdvance, label.text().splitlines()), default=1)
            width = min(available, natural + 20)
            height = label.heightForWidth(width)
            if height < 0:
                height = label.sizeHint().height()
            y = (
                self.picture_rect().bottom() + 1 - self._bottom_inset - height - 12
                if label is self._caption
                else (self.height() - height) // 2
            )
            label.setGeometry((self.width() - width) // 2, max(0, y), width, height)

    def resizeEvent(self, event):
        """调整字幕和提示的位置。

        Args:
            event: Qt 尺寸事件。
        """
        super().resizeEvent(event)
        self._position_labels()

    def paintEvent(self, event):
        """直接绘制 Qt 解码的视频帧。

        Args:
            event: Qt 绘制事件。
        """
        frame = self._sink.videoFrame()
        picture = self.picture_rect()
        with QPainter(self) as painter:
            painter.fillRect(event.rect(), self._paint_options.backgroundColor)
            if self._corner_radius and not picture.isEmpty():
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setClipPath(self.picture_path(picture))
            self._paint_picture(painter, frame, picture)
            if frame.isValid() or not self._poster.isNull():
                self._glass.paint(
                    painter, picture, lambda capture: self._paint_picture(capture, frame, picture)
                )

    def set_controls_glass(self, height: int, radius: float, opacity: float):
        """将浮层的可见区域和淡变进度同步到视频表面。

        Args:
            height: 控制条所在区域的逻辑像素高度。
            radius: 高斯模糊半径。
            opacity: 浮层显隐动画的进度。
        """
        changed_height = self._glass.configure(height, radius, opacity)
        if changed_height:
            region = self.picture_rect()
            region.setTop(max(region.top(), region.bottom() + 1 - changed_height))
            self.update(region)

    def _paint_picture(self, painter: QPainter, frame, picture: QRect):
        """以同一构图绘制视频和底部条带的采样源。

        Args:
            painter: 视频表面或局部采样的绘图上下文。
            frame: 当前 Qt 视频帧。
            picture: 当前实际显示区域。
        """
        if frame.isValid():
            painter.save()
            painter.setClipRect(picture, Qt.ClipOperation.IntersectClip)
            frame.paint(painter, QRectF(picture), self._paint_options)
            painter.restore()
        elif not self._poster.isNull():
            size = self._poster.size().scaled(self.size(), self._paint_options.aspectRatioMode)
            target = QRect(
                (self.width() - size.width()) // 2,
                (self.height() - size.height()) // 2,
                size.width(),
                size.height(),
            )
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawPixmap(target, self._poster, self._poster.rect())

    def mousePressEvent(self, event):
        """记录画面中的左键按下。

        Args:
            event: Qt 鼠标事件。
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        """释放左键时发送画面播放请求。

        Args:
            event: Qt 鼠标事件。
        """
        if self._pressed and event.button() == Qt.MouseButton.LeftButton:
            self._pressed = False
            if self.rect().contains(event.position().toPoint()):
                self.clicked.emit()
            event.accept()
        else:
            super().mouseReleaseEvent(event)
