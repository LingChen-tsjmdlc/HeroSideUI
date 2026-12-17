"""可内嵌并支持两种全屏和画中画的 Qt 视频播放器。"""

from collections.abc import Sequence

from PySide6.QtCore import QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QSizePolicy, QVBoxLayout, QWidget

from ..._shared.media import MediaController, MediaSource
from ..._shared.media.controller import _source_url
from ...themes import RADIUS
from ..window import Window
from ._audio_slots import stretch_factors
from ._playback import PlaybackApi
from ._video_controls import PIP_CONTROLS, VIDEO_SLOTS, VideoControls
from ._video_modes import PictureInPictureWindow, VideoModes
from ._video_presentation import VideoPresentation
from ._video_surface import Poster, VideoSurface


def _validate_overlay_blur_radius(radius: float):
    """验证高斯模糊半径是否在可用范围内。

    Args:
        radius: 要验证的逻辑像素半径。

    Raises:
        ValueError: 半径不是 0 到 64 的有限数值。
    """
    if isinstance(radius, bool) or not isinstance(radius, (int, float)) or not 0 <= radius <= 64:
        raise ValueError("overlay_blur_radius 必须是 0 到 64 的有限数值")


def _radius_pixels(radius: str) -> int:
    """解析内嵌视频和控制条的圆角档位。

    Args:
        radius: none、sm、md 或 lg。

    Returns:
        逻辑像素半径。

    Raises:
        ValueError: 圆角档位无效。
    """
    if radius not in ("none", "sm", "md", "lg"):
        raise ValueError("radius 必须是 none、sm、md 或 lg")
    return int(RADIUS[radius].removesuffix("px"))


class VideoPlayer(QWidget, PlaybackApi):
    """播放本地视频和媒体 URL，并允许在三个分区追加任意控件。

    Attributes:
        source_changed: 媒体来源的 QUrl。
        playback_state_changed: Qt 播放状态。
        media_status_changed: Qt 媒体加载、缓冲或结束状态。
        duration_changed: 后端报告的总时长，单位为毫秒。
        position_changed: 实际播放位置，单位为毫秒。
        seekable_changed: 后端是否允许定位。
        buffer_progress_changed: Qt 后端的 0 到 1 的缓冲进度。
        volume_changed: 0 到 1 的音量。
        muted_changed: 是否静音。
        rate_changed: 当前播放倍速。
        ended: 当前视频自然结束。
        error_occurred: Qt 错误枚举和错误说明。
        subtitle_tracks_changed: 当前视频的字幕轨道。
        subtitle_track_changed: 当前字幕索引，-1 表示关闭。
        fullscreen_changed: 当前全屏模式，normal、software 或 system。
        picture_in_picture_changed: 是否打开画中画窗口。
        controls_visible_changed: 浮层是否处于可交互的显示状态。
        fit_changed: 当前画面填充方式。
        loop_changed: 是否循环播放。
    """

    source_changed = Signal(QUrl)
    playback_state_changed = Signal(object)
    media_status_changed = Signal(object)
    duration_changed = Signal("qlonglong")
    position_changed = Signal("qlonglong")
    seekable_changed = Signal(bool)
    buffer_progress_changed = Signal(float)
    volume_changed = Signal(float)
    muted_changed = Signal(bool)
    rate_changed = Signal(float)
    ended = Signal()
    error_occurred = Signal(object, str)
    subtitle_tracks_changed = Signal(object)
    subtitle_track_changed = Signal(int)
    fullscreen_changed = Signal(str)
    picture_in_picture_changed = Signal(bool)
    controls_visible_changed = Signal(bool)
    fit_changed = Signal(str)
    loop_changed = Signal(bool)

    def __init__(
        self,
        source: MediaSource = None,
        *,
        poster: Poster = None,
        fit: str = "contain",
        controls_placement: str = "overlay",
        overlay_blur_radius: float = 20.0,
        auto_hide: bool = True,
        hide_delay: int = 0,
        controls_stretch: Sequence[float] = (2, 1, 2),
        controls_left: QWidget | None = None,
        controls_center: QWidget | None = None,
        controls_right: QWidget | None = None,
        show_play: bool = True,
        show_time: bool = True,
        show_progress: bool = True,
        show_volume: bool = True,
        show_rate: bool = True,
        show_subtitles: bool = False,
        show_settings: bool = False,
        settings_content: QWidget | None = None,
        show_picture_in_picture: bool = False,
        pip_show_play: bool = True,
        pip_show_time: bool = True,
        pip_show_progress: bool = True,
        pip_show_volume: bool = True,
        pip_controls_left: QWidget | None = None,
        pip_controls_center: QWidget | None = None,
        pip_controls_right: QWidget | None = None,
        show_software_fullscreen: bool = False,
        show_fullscreen: bool = True,
        end_time_mode: str = "duration",
        autoplay: bool = False,
        loop: bool = False,
        volume: float = 1.0,
        muted: bool = False,
        rate: float = 1.0,
        radius: str = "lg",
        theme: str = "auto",
        disable_animation: bool = False,
        parent: QWidget | None = None,
    ):
        """配置媒体、画面和控制条。

        Args:
            source: 文件路径、网络 URL 或 QUrl。None 创建空播放器。
            poster: 首帧之前显示的图片路径、URL、QImage 或 QPixmap。
            fit: contain 完整显示或 cover 裁剪填满。
            controls_placement: 内嵌控制条使用 overlay 画面浮层或 docked 下方固定。
            overlay_blur_radius: 主播放器和画中画的高斯模糊半径，0 至 64 逻辑像素。
            auto_hide: 主播放器和画中画的浮层是否随鼠标进入和离开淡入淡出。
            hide_delay: 鼠标离开后开始淡出的等待毫秒数。
            controls_stretch: 三段控制区的左、中、右正权重。
            controls_left: 追加在播放和时间之后的控件。
            controls_center: 放在中间的控件。
            controls_right: 追加在右侧内置按钮之前的控件。
            show_play: 是否显示播放／暂停按钮。
            show_time: 是否显示位置和时长。
            show_progress: 是否显示进度轨道。
            show_volume: 是否显示音量与静音按钮。
            show_rate: 是否显示独立倍速按钮。
            show_subtitles: 是否显示字幕按钮。
            show_settings: 是否显示设置菜单。
            settings_content: 设置 Popover 的任意 QWidget，None 使用内置内容。
            show_picture_in_picture: 是否显示画中画按钮。
            pip_show_play: 是否在画中画左侧显示播放／暂停。
            pip_show_time: 是否在画中画左侧显示时间。
            pip_show_progress: 是否在画中画按钮上方显示进度条。
            pip_show_volume: 是否在画中画右侧显示音量入口。
            pip_controls_left: 追加在画中画左侧内置操作之后的控件。
            pip_controls_center: 放在画中画中间的控件。
            pip_controls_right: 追加在画中画右侧音量键之前的控件。
            show_software_fullscreen: 是否显示软件全屏按钮。
            show_fullscreen: 是否显示系统全屏按钮。
            end_time_mode: duration 显示总时长，remaining 显示剩余时间。
            autoplay: 含有来源时是否请求自动播放。
            loop: 是否循环当前视频。
            volume: 初始音量，有限值限制到 0 至 1。
            muted: 初始静音状态。
            rate: 初始播放倍速，必须为正的有限值。
            radius: 实际视频和内嵌播放器的圆角档位，none、sm、md 或 lg。
            theme: auto、light 或 dark。用于画面留边、浮层和内置控件。
            disable_animation: 是否即时切换图标、数字和控制条的显隐。
            parent: Qt 父控件。

        Raises:
            ImportError: 未安装媒体可选依赖。
            ValueError: 布局、显示、媒体数值或控件配置无效。
        """
        if controls_placement not in ("overlay", "docked"):
            raise ValueError("controls_placement 必须是 overlay 或 docked")
        _validate_overlay_blur_radius(overlay_blur_radius)
        if fit not in ("contain", "cover"):
            raise ValueError("fit 必须是 contain 或 cover")
        if end_time_mode not in ("duration", "remaining"):
            raise ValueError("end_time_mode 必须是 duration 或 remaining")
        radius_px = _radius_pixels(radius)
        if theme not in ("auto", "light", "dark"):
            raise ValueError("theme 必须是 auto、light 或 dark")
        if type(hide_delay) is not int or not 0 <= hide_delay <= 2_147_483_647:
            raise ValueError("hide_delay 必须是 Qt 定时器范围内的非负整数")
        stretch_factors(controls_stretch)

        super().__init__(parent)
        self._controller = MediaController(self)
        from PySide6.QtMultimedia import QVideoSink

        self._sink = QVideoSink(self)
        self._controller.set_video_sink(self._sink)
        self._controller.set_volume(volume)
        self._controller.set_muted(muted)
        self._controller.set_rate(rate)
        self._controller.set_loop(loop)
        self._autoplay = autoplay
        self._loop = loop
        self._fit = fit
        self._placement = controls_placement
        self._radius = radius
        self._overlay_blur_radius = float(overlay_blur_radius)
        self._auto_hide = auto_hide
        self._hide_delay = hide_delay
        self._end_time_mode = end_time_mode
        self._theme = theme
        self._disable_animation = disable_animation
        self._poster = poster
        self._pip: PictureInPictureWindow | None = None
        self._pip_surface: VideoSurface | None = None
        self._pip_controls: VideoControls | None = None
        self._pip_presentation: VideoPresentation | None = None
        self._pip_visibility = dict(
            play=pip_show_play,
            time=pip_show_time,
            progress=pip_show_progress,
            volume=pip_show_volume,
        )
        self._pip_slots: dict[str, QWidget] = {}
        self._pip_weights = tuple(controls_stretch)
        self._requested_subtitle = -1
        self._active_subtitle = -1
        self._error = ""
        self._source_revision = 0

        self._surface = VideoSurface(self._sink, theme=theme, parent=self)
        self._surface.set_fit(fit)
        self._controls = VideoControls(
            self._controller,
            weights=controls_stretch,
            end_time_mode=end_time_mode,
            theme=theme,
            disable_animation=disable_animation,
            parent=self,
            visibility=dict(
                play=show_play,
                time=show_time,
                progress=show_progress,
                volume=show_volume,
                rate=show_rate,
                subtitles=show_subtitles,
                settings=show_settings,
                picture_in_picture=show_picture_in_picture,
                software_fullscreen=show_software_fullscreen,
                fullscreen=show_fullscreen,
            ),
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._presentation = VideoPresentation(
            self._surface,
            self._controls,
            placement=controls_placement,
            radius=radius_px,
            overlay_blur_radius=self._overlay_blur_radius,
            auto_hide=auto_hide,
            hide_delay=hide_delay,
            disable_animation=disable_animation,
            parent=self,
        )
        layout.addWidget(self._presentation)
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self._modes = VideoModes(self, self._presentation)
        self._loading = QTimer(self, singleShot=True, interval=220)
        self._loading.timeout.connect(self._show_loading)
        for name, widget in (
            ("controls_left", controls_left),
            ("controls_center", controls_center),
            ("controls_right", controls_right),
        ):
            self.set_slot(name, widget)
        for name, widget in zip(
            VIDEO_SLOTS, (pip_controls_left, pip_controls_center, pip_controls_right), strict=True
        ):
            self.set_pip_slot(name, widget)
        self._connect_controls()
        self._connect_media()
        self.set_settings_content(settings_content)
        self._update_subtitles()
        self.set_source(source, poster=poster)

    def _connect_controls(self):
        """连接视频专用按钮、窗口模式和聚焦时的快捷键。"""
        controls = self._controls
        controls.subtitles.clicked.connect(self._toggle_subtitles)
        controls.fit_requested.connect(self.set_fit)
        controls.loop_requested.connect(self.set_loop)
        controls.picture_in_picture.clicked.connect(self._toggle_picture_in_picture)
        controls.software_fullscreen.clicked.connect(self._toggle_software_fullscreen)
        controls.fullscreen.clicked.connect(self._toggle_fullscreen)
        self._surface.clicked.connect(self.toggle_playback)
        self._modes.changed.connect(self._on_mode_changed)
        self._presentation.visible_changed.connect(self.controls_visible_changed)
        controls.layout_changed.connect(self.updateGeometry)
        for key, callback in (
            (Qt.Key.Key_Escape, self._escape),
            (Qt.Key.Key_M, self._toggle_muted),
            (Qt.Key.Key_F, self._toggle_fullscreen),
        ):
            shortcut = QShortcut(QKeySequence(key), self._presentation)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(callback)
        for key, callback in (
            (Qt.Key.Key_Space, self.toggle_playback),
            (Qt.Key.Key_Left, lambda: self.seek(self.position() - 5000)),
            (Qt.Key.Key_Right, lambda: self.seek(self.position() + 5000)),
        ):
            shortcut = QShortcut(QKeySequence(key), self._surface)
            shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
            shortcut.activated.connect(callback)

    def _connect_media(self):
        """转发共享信号，并跟踪视频加载及字幕。"""
        for name in (
            "source_changed",
            "playback_state_changed",
            "media_status_changed",
            "duration_changed",
            "position_changed",
            "seekable_changed",
            "buffer_progress_changed",
            "volume_changed",
            "muted_changed",
            "rate_changed",
            "ended",
            "error_occurred",
        ):
            getattr(self._controller, name).connect(getattr(self, name))
        self._controller.media_status_changed.connect(self._refresh_status)
        self._controller.error_occurred.connect(self._show_error)
        self._controller.tracks_changed.connect(self._tracks_updated)

    def sizeHint(self) -> QSize:
        """返回适合布局初次分配的尺寸。

        Returns:
            640 宽及相应画面高度的建议尺寸。
        """
        return QSize(640, self.heightForWidth(640))

    def heightForWidth(self, width: int) -> int:
        """给出当前控件宽度下的建议高度。

        Args:
            width: 控件宽度，单位为逻辑像素。

        Returns:
            按 16:9 建议画面比例计算的高度，固定控制条另行计入。
        """
        base = round(width * 9 / 16)
        if self._placement == "docked" and hasattr(self, "_controls"):
            base += self._controls.sizeHint().height()
        return base

    def set_source(
        self, source: MediaSource, *, poster: Poster = None, autoplay: bool | None = None
    ):
        """载入视频并清理前一个媒体的预览和错误状态。

        Args:
            source: 文件路径、URL 或 QUrl。传 None 释放媒体。
            poster: 新来源的封面，省略时清空。
            autoplay: 是否开始播放，None 使用实例默认值。
        """
        url = _source_url(source)
        self._source_revision += 1
        revision = self._source_revision
        self._error = ""
        self._loading.stop()
        self._controls.close_popups()
        if self._pip_controls is not None:
            self._pip_controls.close_popups()
        if url != self.source():
            from PySide6.QtMultimedia import QVideoFrame

            self._sink.setSubtitleText("")
            self._sink.setVideoFrame(QVideoFrame())
        self.set_poster(poster)
        self._controller.set_source(url)
        if revision != self._source_revision:
            return
        self._refresh_status()
        self._update_subtitles()
        if url.isEmpty():
            self.set_picture_in_picture(False)
        elif self._autoplay if autoplay is None else autoplay:
            self.play()

    def set_poster(self, poster: Poster):
        """设置首帧到达前的视频封面。

        Args:
            poster: 图片来源，None 清空。
        """
        self._poster = poster
        self._surface.set_poster(poster)
        if self._pip_surface is not None:
            self._pip_surface.set_poster(poster)
        self._refresh_status()

    def fit(self) -> str:
        """读取画面填充方式。

        Returns:
            contain 或 cover。
        """
        return self._fit

    def set_fit(self, fit: str):
        """切换视频和封面的比例适配方式。

        Args:
            fit: contain 完整显示或 cover 裁剪填满。

        Raises:
            ValueError: 填充方式无效。
        """
        if fit not in ("contain", "cover"):
            raise ValueError("fit 必须是 contain 或 cover")
        if self._fit == fit:
            return
        self._fit = fit
        self._surface.set_fit(fit)
        if self._pip_surface is not None:
            self._pip_surface.set_fit(fit)
        self._sync_settings()
        self.fit_changed.emit(fit)

    def controls_placement(self) -> str:
        """读取内嵌播放器的控制条位置。

        Returns:
            overlay 或 docked。
        """
        return self._placement

    def set_controls_placement(self, placement: str):
        """切换内嵌控制条的排列。

        Args:
            placement: overlay 或 docked。

        Raises:
            ValueError: 排列方式无效。
        """
        if placement not in ("overlay", "docked"):
            raise ValueError("controls_placement 必须是 overlay 或 docked")
        self._placement = placement
        self._presentation.set_placement(placement)
        self.updateGeometry()

    def overlay_blur_radius(self) -> float:
        """读取画面浮层当前的高斯模糊半径。

        Returns:
            逻辑像素半径，0 表示关闭。
        """
        return self._overlay_blur_radius

    def set_overlay_blur_radius(self, radius: float):
        """调整主播放器和画中画浮层的局部高斯模糊。

        Args:
            radius: 0 至 64 逻辑像素，0 关闭模糊。

        Raises:
            ValueError: 半径不在有效范围内。
        """
        _validate_overlay_blur_radius(radius)
        self._overlay_blur_radius = float(radius)
        self._presentation.set_overlay_blur_radius(self._overlay_blur_radius)
        if self._pip_presentation is not None:
            self._pip_presentation.set_overlay_blur_radius(self._overlay_blur_radius)

    def radius(self) -> str:
        """读取内嵌播放器的圆角档位。

        Returns:
            当前配置的 none、sm、md 或 lg。
        """
        return self._radius

    def set_radius(self, radius: str):
        """即时调整实际视频画面与内嵌播放器的圆角。

        Args:
            radius: none、sm、md 或 lg。

        Raises:
            ValueError: 圆角档位无效。
        """
        radius_px = _radius_pixels(radius)
        self._radius = radius
        self._presentation.set_radius(radius_px)

    def set_auto_hide(self, enabled: bool, *, delay: int | None = None):
        """配置主播放器和画中画浮层是否随鼠标离开收起。

        Args:
            enabled: 是否自动隐藏浮层。
            delay: 离开后等待的毫秒数，None 保留原值。

        Raises:
            ValueError: 延时不在 Qt 定时器范围内。
        """
        if delay is not None and (type(delay) is not int or not 0 <= delay <= 2_147_483_647):
            raise ValueError("delay 必须是 Qt 定时器范围内的非负整数")
        self._auto_hide = enabled
        if delay is not None:
            self._hide_delay = delay
        self._presentation.set_auto_hide(enabled, delay)
        if self._pip_presentation is not None:
            self._pip_presentation.set_auto_hide(enabled, delay)

    def reveal_controls(self):
        """主动显示控制条，之后按鼠标和焦点状态自动收起。"""
        self._presentation.reveal()

    def controls_visible(self) -> bool:
        """读取控制条的状态。

        Returns:
            控制条当前可交互时为 True。
        """
        return self._presentation.controls_visible()

    def set_slot(self, name: str, widget: QWidget | None):
        """在三段控制区的一个分区内追加控件。

        Args:
            name: controls_left、controls_center 或 controls_right。
            widget: 控件，None 摘出原有控件。

        Raises:
            ValueError: 插槽无效、控件重复或会形成父子循环。
        """
        if widget is not None and self._is_pip_widget(widget):
            raise ValueError("同一控件不能重复挂载到主播放器与画中画")
        self._controls.set_slot(name, widget)

    def set_controls_stretch(self, weights: Sequence[float]):
        """设置主播放器和画中画三个控制区的相对宽度。

        Args:
            weights: 左、中、右的三个正的有限数字。
        """
        self._controls.row.set_weights(weights)
        self._pip_weights = tuple(weights)
        if self._pip_controls is not None:
            self._pip_controls.row.set_weights(self._pip_weights)

    def set_control_visible(self, name: str, visible: bool):
        """单独切换内置控制入口的显隐。

        Args:
            name: 播放器文档中的控件名称。
            visible: 控件是否显示。
        """
        self._controls.set_visible_control(name, visible)

    def settings_content(self) -> QWidget:
        """读取当前设置内容。

        Returns:
            设置 Popover 中的 QWidget。
        """
        return self._controls.settings_content()

    def set_settings_content(self, widget: QWidget | None):
        """替换设置 Popover 的内容，None 恢复内置设置。

        Args:
            widget: 可包含任意布局的独立 QWidget。

        Raises:
            ValueError: 控件已用于播放器或会形成父子循环。
        """
        if (
            widget is not None
            and widget is not self._controls.settings.content()
            and (
                widget is self
                or self.isAncestorOf(widget)
                or widget.isAncestorOf(self)
                or self._is_pip_widget(widget)
            )
        ):
            raise ValueError("设置内容需要独立的 QWidget")
        self._controls.set_settings_content(widget)
        self._sync_settings()

    def end_time_mode(self) -> str:
        """读取右侧时钟显示方式。

        Returns:
            duration 或 remaining。
        """
        return self._end_time_mode

    def set_end_time_mode(self, mode: str):
        """切换总时长或剩余时间。

        Args:
            mode: duration 或 remaining。

        Raises:
            ValueError: 时间显示模式无效。
        """
        if mode not in ("duration", "remaining"):
            raise ValueError("end_time_mode 必须是 duration 或 remaining")
        self._end_time_mode = mode
        self._controls.set_end_time_mode(mode)
        if self._pip_controls is not None:
            self._pip_controls.set_end_time_mode(mode)

    def subtitle_tracks(self) -> tuple:
        """读取当前媒体的内嵌字幕轨道。

        Returns:
            后端提供的 QMediaMetaData 元组。
        """
        return self._controller.subtitle_tracks()

    def subtitle_track(self) -> int:
        """读取正在使用的内嵌字幕轨道。

        Returns:
            从零开始的索引，关闭字幕或无轨道时返回 -1。
        """
        return self._active_subtitle

    def set_subtitle_track(self, index: int):
        """选择内嵌字幕轨道，或通过 -1 关闭字幕。

        Args:
            index: 已加载媒体中从零开始的轨道索引，或 -1。

        Raises:
            IndexError: 指定的字幕轨道不存在。
        """
        if type(index) is not int or not -1 <= index < len(self.subtitle_tracks()):
            raise IndexError(index)
        self._requested_subtitle = index
        self._update_subtitles()

    def set_loop(self, enabled: bool):
        """切换视频循环，并同步设置菜单。

        Args:
            enabled: 是否循环当前媒体。
        """
        if self._loop == enabled:
            return
        self._loop = enabled
        self._controller.set_loop(enabled)
        self._sync_settings()
        self.loop_changed.emit(enabled)

    def fullscreen_mode(self) -> str:
        """读取全屏模式。

        Returns:
            normal、software 或 system。
        """
        return self._modes.mode()

    def set_fullscreen(self, enabled: bool):
        """切换系统全屏，继续使用当前播放器和时间轴。

        Args:
            enabled: 是否使用系统全屏。
        """
        if enabled or self.fullscreen_mode() == "system":
            self._set_mode("system" if enabled else "normal")

    def set_software_fullscreen(self, enabled: bool):
        """让播放器填满应用内容区，并保留系统窗口状态。

        Args:
            enabled: 是否使用软件全屏。
        """
        if enabled or self.fullscreen_mode() == "software":
            self._set_mode("software" if enabled else "normal")

    def is_picture_in_picture(self) -> bool:
        """读取是否正在以独立窗口显示视频。

        Returns:
            画中画窗口已打开时为 True。
        """
        return self._pip is not None

    def set_picture_in_picture(self, enabled: bool):
        """打开或关闭可置顶的视频小窗。

        Args:
            enabled: 是否显示同一会话的画中画。
        """
        if enabled == self.is_picture_in_picture():
            return
        if enabled:
            self._open_picture_in_picture()
        else:
            window, controls = self._pip, self._pip_controls
            self._pip = self._pip_surface = self._pip_controls = None
            self._pip_presentation = None
            controls.close_popups()
            for name in self._pip_slots:
                controls.set_slot(name, None)
            window.dispose()
        self._controls.picture_in_picture.setToolTip("关闭画中画" if enabled else "画中画")
        self._controls.picture_in_picture.setAccessibleName("关闭画中画" if enabled else "画中画")
        self.picture_in_picture_changed.emit(enabled)

    def set_pip_control_visible(self, name: str, visible: bool):
        """独立设置画中画的内置控件显隐。

        Args:
            name: play、time、progress 或 volume。
            visible: 控件是否显示。画中画关闭时记住设置。

        Raises:
            ValueError: 控件名无效。
        """
        if name not in PIP_CONTROLS:
            raise ValueError(f"未知画中画控件：{name}")
        self._pip_visibility[name] = visible
        if self._pip_controls is not None:
            self._pip_controls.set_visible_control(name, visible)

    def set_pip_slot(self, name: str, widget: QWidget | None):
        """为画中画的一个分区追加控件。

        Args:
            name: controls_left、controls_center 或 controls_right。
            widget: 自定义控件，None 摘出旧控件。再次打开时会挂回已配置的控件。

        Raises:
            ValueError: 插槽无效、控件已挂载或会形成父子循环。
        """
        if name not in VIDEO_SLOTS:
            raise ValueError(f"未知画中画插槽：{name}")
        if widget is self._pip_slots.get(name):
            return
        if widget is not None and (
            widget is self
            or widget.isAncestorOf(self)
            or widget is self._presentation
            or self._presentation.isAncestorOf(widget)
            or self._is_pip_widget(widget)
        ):
            raise ValueError("画中画插槽需要独立的控件，不能重复挂载")
        if self._pip_controls is not None:
            self._pip_controls.set_slot(name, widget)
        if widget is None:
            self._pip_slots.pop(name, None)
        else:
            self._pip_slots[name] = widget

    def _is_pip_widget(self, widget: QWidget) -> bool:
        """判断控件是否已由画中画窗口或插槽使用。

        Args:
            widget: 候选控件。

        Returns:
            控件已经由画中画使用时为 True。
        """
        return (
            self._pip is not None and (self._pip is widget or self._pip.isAncestorOf(widget))
        ) or any(slot is widget or slot.isAncestorOf(widget) for slot in self._pip_slots.values())

    def _open_picture_in_picture(self):
        """将同一会话的画面与控制条装入独立的系统窗口。"""
        host = self.window()
        system = host.resolved_system() if isinstance(host, Window) else None
        window = PictureInPictureWindow(theme=self._theme, system=system)
        surface = VideoSurface(self._sink, theme=self._theme, parent=window)
        surface.set_fit(self._fit)
        surface.set_poster(self._poster)
        surface.set_subtitle_display(self._active_subtitle >= 0)
        surface.clicked.connect(self.toggle_playback)
        controls = VideoControls(
            self._controller,
            visibility=self._pip_visibility,
            weights=self._pip_weights,
            end_time_mode=self._end_time_mode,
            theme=self._theme,
            disable_animation=self._disable_animation,
            parent=window,
            picture_in_picture=True,
        )
        for name, widget in self._pip_slots.items():
            controls.set_slot(name, widget)
        presentation = VideoPresentation(
            surface,
            controls,
            placement="overlay",
            radius=0,
            overlay_blur_radius=self._overlay_blur_radius,
            auto_hide=self._auto_hide,
            hide_delay=self._hide_delay,
            disable_animation=self._disable_animation,
            parent=window,
        )
        window.set_content(presentation)
        window.closed.connect(self._toggle_picture_in_picture)
        window.return_requested.connect(self._return_from_picture_in_picture)
        shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), window)
        shortcut.activated.connect(self._escape_pip)
        self.destroyed.connect(window.dispose)
        QApplication.instance().aboutToQuit.connect(window.dispose)
        self._pip, self._pip_surface, self._pip_controls = window, surface, controls
        self._pip_presentation = presentation
        self._refresh_status()
        window.show()

    def _return_from_picture_in_picture(self):
        """先激活原视频所在窗口，再退出小窗。"""
        host = self._presentation.window()
        state = host.windowState()
        if state & Qt.WindowState.WindowMinimized:
            # 只清除最小化状态，保留主窗口原来的最大化或全屏。
            host.setWindowState(state & ~Qt.WindowState.WindowMinimized)
        host.show()
        host.raise_()
        host.activateWindow()
        self.set_picture_in_picture(False)

    def _escape_pip(self):
        """先退出进度或音量交互，再关闭画中画。"""
        if self._pip_controls is not None and self._pip_controls.is_interacting():
            self._pip_controls.close_popups()
        else:
            self.set_picture_in_picture(False)

    def _set_video_message(self, text: str):
        """让两个画面同步显示会话状态。

        Args:
            text: 状态文字，空字符串隐藏提示。
        """
        self._surface.set_message(text)
        if self._pip_surface is not None:
            self._pip_surface.set_message(text)

    def _refresh_status(self):
        """延迟显示加载提示，短时间缓冲不闪烁。"""
        if self._error:
            self._set_video_message(self._error)
        elif self.source().isEmpty():
            self._set_video_message("" if self._poster is not None else "没有视频")
        elif self._controller.is_loading():
            if not self._loading.isActive():
                self._loading.start()
            return
        else:
            self._set_video_message("")
        self._loading.stop()

    def _show_loading(self):
        """显示超过等待阈值的加载状态。"""
        if self._controller.is_loading():
            self._set_video_message("正在加载…")

    def _show_error(self, error, message: str):
        """用普通文字展示 Qt 提供的错误。

        Args:
            error: Qt 错误类型。
            message: 后端提供的说明。
        """
        self._error = message or "无法播放视频"
        self._refresh_status()

    def _update_subtitles(self):
        """按当前媒体的轨道列表应用字幕偏好。"""
        tracks = self.subtitle_tracks()
        index = self._requested_subtitle
        if not tracks:
            index = -1
        elif index >= len(tracks):
            index = 0
        if self._controller.active_subtitle_track() != index:
            self._sink.setSubtitleText("")
            self._controller.set_subtitle_track(index)
        self._controls.subtitles.setEnabled(bool(tracks))
        self._controls.subtitles.setChecked(index >= 0)
        self._surface.set_subtitle_display(index >= 0)
        if self._pip_surface is not None:
            self._pip_surface.set_subtitle_display(index >= 0)
        if index != self._active_subtitle:
            self._active_subtitle = index
            self.subtitle_track_changed.emit(index)

    def _tracks_updated(self):
        """应用轨道变化，再通知调用方刷新轨道菜单。"""
        self._update_subtitles()
        self.subtitle_tracks_changed.emit(self.subtitle_tracks())

    def _toggle_subtitles(self):
        """在关闭与第一个可用字幕轨道之间切换。"""
        if self.subtitle_tracks():
            self.set_subtitle_track(-1 if self._active_subtitle >= 0 else 0)

    def _sync_settings(self):
        """让内置设置反映画面填充和循环状态。"""
        self._controls.sync_settings(self._fit, self._loop)

    def _set_mode(self, mode: str):
        """关闭弹层后移动呈现面。

        Args:
            mode: 目标全屏模式。
        """
        self._controls.close_popups()
        self._modes.set_mode(mode)

    def _on_mode_changed(self, mode: str):
        """更新全屏布局、按钮名称和图标。

        Args:
            mode: 切换后的全屏模式。
        """
        self._presentation.set_fullscreen(mode != "normal")
        for button, active, label in (
            (self._controls.fullscreen, mode == "system", "全屏"),
            (self._controls.software_fullscreen, mode == "software", "软件全屏"),
        ):
            name = f"退出{label}" if active else label
            button.setAccessibleName(name)
            button.setToolTip(name)
        self._controls.fullscreen.set_symbol(
            "lucide:minimize" if mode == "system" else "lucide:maximize"
        )
        self.fullscreen_changed.emit(mode)

    def _toggle_fullscreen(self):
        """切换系统全屏。"""
        self.set_fullscreen(self.fullscreen_mode() != "system")

    def _toggle_software_fullscreen(self):
        """切换软件全屏。"""
        self.set_software_fullscreen(self.fullscreen_mode() != "software")

    def _toggle_picture_in_picture(self):
        """切换画中画窗口。"""
        self.set_picture_in_picture(not self.is_picture_in_picture())

    def _toggle_muted(self):
        """切换静音并保留音量。"""
        self.set_muted(not self.is_muted())

    def _escape(self):
        """先关闭控制条浮层，再退出全屏。"""
        if self._controls.is_interacting():
            self._controls.close_popups()
        else:
            self._modes.restore()

    def hideEvent(self, event):
        """在拥有者隐藏时归还全屏视图，画中画继续播放。

        Args:
            event: Qt 隐藏事件。
        """
        if hasattr(self, "_modes"):
            self._controls.close_popups()
            self._modes.restore()
        super().hideEvent(event)

    def closeEvent(self, event):
        """关闭播放器时释放独立的画中画窗口。

        Args:
            event: Qt 关闭事件。
        """
        super().closeEvent(event)
        if event.isAccepted():
            self.set_picture_in_picture(False)
