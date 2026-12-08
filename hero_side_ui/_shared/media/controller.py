"""共享 Qt Multimedia 播放状态及音频输出。"""

import math
import os
import re
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QObject, QUrl, Signal

MediaSource = str | os.PathLike[str] | QUrl | None
_URL_SCHEME = re.compile(r"^(?:file:|[a-z][a-z0-9+.-]+://)", re.IGNORECASE)


def _source_url(source: MediaSource) -> QUrl:
    """将媒体路径或 URL 转为 Qt 可用的数据源。

    Args:
        source: 本地路径、URL 或 None。

    Returns:
        绝对文件 URL、输入 URL 的副本或空 URL。
    """
    if isinstance(source, QUrl):
        return QUrl(source)
    if source is None or source == "":
        return QUrl()
    if isinstance(source, str) and _URL_SCHEME.match(source):
        return QUrl(source)
    return QUrl.fromLocalFile(str(Path(source).absolute()))


class MediaController(QObject):
    """持有播放引擎并提供与 QWidget 无关的播放操作。

    Qt Multimedia 在实例化时加载，可以随媒体功能按需安装。

    Attributes:
        source_changed: 当前媒体源的 QUrl。
        playback_state_changed: Qt 播放状态。
        media_status_changed: Qt 媒体加载、缓冲或结束状态。
        position_changed: 当前播放位置，单位为毫秒。
        duration_changed: 媒体时长，单位为毫秒。
        seekable_changed: 媒体是否支持定位。
        buffer_progress_changed: 缓冲进度，范围 0 到 1。
        volume_changed: 音量，范围 0 到 1。
        muted_changed: 静音状态。
        rate_changed: 播放速率。
        tracks_changed: 后端报告可用媒体轨道变化。
        ended: 播放到结尾。
        error_occurred: Qt 错误枚举和错误描述。
    """

    source_changed = Signal(QUrl)
    playback_state_changed = Signal(object)
    media_status_changed = Signal(object)
    position_changed = Signal("qlonglong")
    duration_changed = Signal("qlonglong")
    seekable_changed = Signal(bool)
    buffer_progress_changed = Signal(float)
    volume_changed = Signal(float)
    muted_changed = Signal(bool)
    rate_changed = Signal(float)
    tracks_changed = Signal()
    ended = Signal()
    error_occurred = Signal(object, str)

    def __init__(self, parent: QObject | None = None):
        """创建播放引擎与音频输出，并连接 Qt 信号。

        Args:
            parent: Qt 父对象。

        Raises:
            ImportError: 尚未安装媒体可选依赖。
            RuntimeError: 应用尚未创建。
        """
        try:
            from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
        except ModuleNotFoundError as error:
            if error.name != "PySide6.QtMultimedia":
                raise
            raise ImportError(
                "The media function requires the installation of herosideui[media]. \n媒体功能需要安装 herosideui[media]"
            ) from error
        if QCoreApplication.instance() is None:
            raise RuntimeError(
                "Please create the QApplication first, and then create the media player controller. \n请先创建 QApplication，再创建媒体播放控制器"
            )
        super().__init__(parent)
        self._player = QMediaPlayer(self)
        self._output = QAudioOutput(self._player)
        self._player.setAudioOutput(self._output)

        player = self._player
        player.sourceChanged.connect(self.source_changed)
        player.playbackStateChanged.connect(self.playback_state_changed.emit)
        player.mediaStatusChanged.connect(self._notify_status)
        player.positionChanged.connect(self.position_changed)
        player.durationChanged.connect(self.duration_changed)
        player.seekableChanged.connect(self.seekable_changed)
        player.bufferProgressChanged.connect(self.buffer_progress_changed.emit)
        player.playbackRateChanged.connect(self.rate_changed)
        player.tracksChanged.connect(self.tracks_changed)
        player.errorOccurred.connect(self.error_occurred.emit)
        self._output.volumeChanged.connect(self.volume_changed.emit)
        self._output.mutedChanged.connect(self.muted_changed)

    def _notify_status(self, status):
        """转发媒体状态与播放结束事件。

        Args:
            status: Qt 当前媒体状态。
        """
        self.media_status_changed.emit(status)
        if status == self._player.MediaStatus.EndOfMedia and self._player.mediaStatus() == status:
            self.ended.emit()

    def source(self) -> QUrl:
        """读取当前媒体源。

        Returns:
            当前文件或流的 URL。
        """
        return self._player.source()

    def set_source(self, source: MediaSource):
        """异步加载来源，None 释放原来占用的媒体。

        Args:
            source: 本地文件路径或媒体 URL。
        """
        self._player.setSource(_source_url(source))

    def can_play(self) -> bool:
        """读取是否可以请求播放。

        Returns:
            已设置媒体源且没有无效媒体错误时为 True。
        """
        return (
            not self.source().isEmpty()
            and self._player.mediaStatus() != self._player.MediaStatus.InvalidMedia
        )

    def is_loading(self) -> bool:
        """读取当前是否在加载媒体或等待缓冲。

        Returns:
            加载中或播放因缓冲不足暂停时为 True。
        """
        status = self._player.MediaStatus
        return self._player.mediaStatus() in (status.LoadingMedia, status.StalledMedia)

    def is_playing(self) -> bool:
        """读取 Qt 报告的播放状态。

        Returns:
            处于播放状态时为 True。
        """
        return self._player.isPlaying()

    def is_ended(self) -> bool:
        """读取当前媒体是否已经自然播放结束。

        Returns:
            Qt 后端仍处于播放结束状态时为 True。
        """
        return self._player.mediaStatus() == self._player.MediaStatus.EndOfMedia

    def play(self):
        """开始或继续播放。"""
        self._player.play()

    def pause(self):
        """在当前位置暂停。"""
        self._player.pause()

    def stop(self):
        """停止播放并重置播放位置。"""
        self._player.stop()

    def toggle_playback(self):
        """按实际状态切换播放或暂停。"""
        if self.is_playing():
            self.pause()
        else:
            self.play()

    def is_seekable(self) -> bool:
        """读取当前媒体是否允许定位。

        Returns:
            Qt 支持调整该媒体的播放位置时为 True。
        """
        return self._player.isSeekable()

    def position(self) -> int:
        """读取当前位置。

        Returns:
            毫秒数。
        """
        return self._player.position()

    def duration(self) -> int:
        """读取当前媒体时长。

        Returns:
            毫秒数。时长未知时返回 0。
        """
        return self._player.duration()

    def seek(self, position: int):
        """定位到指定毫秒。超出值域时使用最近的端点。

        Args:
            position: 相对媒体起点的毫秒数。
        """
        if self.is_seekable():
            duration = self.duration()
            self._player.setPosition(
                min(max(0, position), duration) if duration > 0 else max(0, position)
            )

    def volume(self) -> float:
        """读取当前音量。

        Returns:
            0 到 1 的音量值。
        """
        return self._output.volume()

    def set_volume(self, volume: float):
        """设置音量。

        Args:
            volume: 音量值，自动限制到 0 到 1。

        Raises:
            ValueError: volume 不是有限数。
        """
        if not math.isfinite(volume):
            raise ValueError("volume 必须是有限数")
        self._output.setVolume(max(0.0, min(1.0, volume)))

    def is_muted(self) -> bool:
        """读取静音状态。

        Returns:
            音频输出处于静音时为 True。
        """
        return self._output.isMuted()

    def set_muted(self, muted: bool):
        """设置静音状态并保留音量值。

        Args:
            muted: 是否静音。
        """
        self._output.setMuted(muted)

    def rate(self) -> float:
        """读取当前倍速。

        Returns:
            当前播放速率，1 表示原速。
        """
        return self._player.playbackRate()

    def set_rate(self, rate: float):
        """设置正向播放的倍速。

        Args:
            rate: 正的有限速率。特定媒体的限制由 Qt 后端决定。

        Raises:
            ValueError: rate 不是正的有限数。
        """
        if rate <= 0 or not math.isfinite(rate):
            raise ValueError("rate 必须是正的有限数")
        self._player.setPlaybackRate(rate)

    def set_loop(self, enabled: bool):
        """设置是否循环播放当前媒体。

        Args:
            enabled: True 时循环播放。
        """
        loops = self._player.Loops.Infinite if enabled else self._player.Loops.Once
        self._player.setLoops(loops.value)

    def set_video_output(self, output: QObject | None):
        """绑定视频渲染控件或移除视频输出。

        Args:
            output: QVideoWidget、带 videoSink 属性的 Qt 对象或 None。
        """
        self._player.setVideoOutput(output)

    def set_video_sink(self, sink: QObject | None):
        """将解码帧发往视频接收器。

        Args:
            sink: Qt QVideoSink，None 解除绑定。
        """
        self._player.setVideoSink(sink)

    def subtitle_tracks(self) -> tuple:
        """读取媒体提供的字幕轨道。

        Returns:
            按 Qt 轨道索引排列的 QMediaMetaData 元组。
        """
        return tuple(self._player.subtitleTracks())

    def set_subtitle_track(self, index: int):
        """按索引选择字幕轨道。

        Args:
            index: 从零开始的字幕轨索引，-1 关闭字幕。
        """
        self._player.setActiveSubtitleTrack(index)

    def active_subtitle_track(self) -> int:
        """读取当前字幕索引。

        Returns:
            从零开始的字幕索引，关闭字幕时为 -1。
        """
        return self._player.activeSubtitleTrack()
