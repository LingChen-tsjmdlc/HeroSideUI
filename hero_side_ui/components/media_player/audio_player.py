"""通用音频播放器，提供独立的追加插槽。"""

from collections.abc import Iterable, Sequence
from functools import partial

from PySide6.QtCore import QSize, QTimer, QUrl, Signal
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..._shared.media import MediaController, MediaSource
from ..._shared.media.controller import _source_url
from ..._shared.windows import QWIDGETSIZE_MAX
from ..card import Card, CardBody
from ._audio_controls import AudioControls, Cover, EndTimeMode
from ._audio_slots import stretch_factors
from ._playback import PlaybackApi
from ._playlist import AudioTrack, checked_playlist, track_index


def _validate_end_time_mode(mode: EndTimeMode) -> None:
    """检查时间轴右侧的显示模式。

    Args:
        mode: 总时长或剩余时间。

    Raises:
        ValueError: 显示模式无效。
    """
    if mode not in ("duration", "remaining"):
        raise ValueError("end_time_mode 必须是 duration 或 remaining")


class AudioPlayer(Card, PlaybackApi):
    """使用 Qt Multimedia 播放本地音频和媒体流。

    Attributes:
        previous_requested: 单源模式下，由调用方处理的上一首请求。
        next_requested: 单源模式下，由调用方处理的下一首请求。
        playlist_changed: 新的有序曲目元组。
        current_track_changed: 当前曲目或其索引变化时发送 AudioTrack，退出列表时发送 None。
        playlist_finished: 最后一首自然播放结束且不会自动回到列表开头。
        navigation_changed: 上一首和下一首的可用状态。
        source_changed: 当前媒体源的 QUrl。
        playback_state_changed: Qt 播放状态。
        media_status_changed: Qt 媒体状态。
        position_changed: 播放位置，单位为毫秒。
        duration_changed: 总时长，单位为毫秒。
        seekable_changed: 当前媒体是否可定位。
        buffer_progress_changed: 0 到 1 的缓冲进度。
        volume_changed: 0 到 1 的音量。
        muted_changed: 是否静音。
        rate_changed: 播放倍速。
        ended: 当前媒体播放结束。
        error_occurred: Qt 错误枚举和错误说明。
    """

    previous_requested = Signal()
    next_requested = Signal()
    playlist_changed = Signal(object)
    current_track_changed = Signal(object)
    playlist_finished = Signal()
    navigation_changed = Signal(bool, bool)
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
    ended = Signal()
    error_occurred = Signal(object, str)

    def __init__(
        self,
        source: MediaSource = None,
        *,
        title: str | None = None,
        description: str | None = None,
        cover: Cover = None,
        cover_size: int = 64,
        width: int | None = None,
        min_width: int | None = None,
        max_width: int | None = None,
        header_stretch: Sequence[float] = (1, 1, 1),
        controls_stretch: Sequence[float] = (2, 1, 2),
        header_left: QWidget | None = None,
        header_center: QWidget | None = None,
        header_right: QWidget | None = None,
        middle_left: QWidget | None = None,
        middle_right: QWidget | None = None,
        controls_left: QWidget | None = None,
        controls_center: QWidget | None = None,
        controls_right: QWidget | None = None,
        show_title: bool = True,
        show_description: bool = True,
        show_cover: bool = True,
        show_play: bool = True,
        show_previous: bool = True,
        show_next: bool = True,
        show_volume: bool = True,
        show_progress: bool = True,
        show_time: bool = True,
        end_time_mode: EndTimeMode = "duration",
        show_rate: bool = False,
        can_go_previous: bool = False,
        can_go_next: bool = False,
        autoplay: bool = False,
        playlist: Iterable[AudioTrack] | None = None,
        start_key: str | None = None,
        auto_advance: bool = True,
        repeat_playlist: bool = False,
        loop: bool = False,
        volume: float = 1.0,
        muted: bool = False,
        rate: float = 1.0,
        radius: str = "lg",
        theme: str = "auto",
        disable_animation: bool = False,
        parent: QWidget | None = None,
    ):
        """初始化播放会话及音频布局。

        Args:
            source: 本地路径、URL 或 None。
            title: 可选标题。
            description: 可选描述。
            cover: 可选图片来源或自定义 QWidget。
            cover_size: 图片封面的边长，单位为逻辑像素。
            width: 固定宽度，None 时由外部布局决定。
            min_width: 可选最小宽度。
            max_width: 可选最大宽度。
            header_stretch: 顶部左中右的三个正权重。
            controls_stretch: 底部左中右的三个正权重。
            header_left: 追加到顶部左侧的控件。
            header_center: 追加到顶部中间的控件。
            header_right: 追加到顶部右侧的控件。
            middle_left: 追加到时间轴左侧的控件。
            middle_right: 追加到时间轴右侧的控件。
            controls_left: 追加到控制区左侧的控件。
            controls_center: 追加到控制区中间的控件。
            controls_right: 追加到控制区右侧的控件。
            show_title: 是否显示内置标题。
            show_description: 是否显示内置描述。
            show_cover: 是否显示封面。
            show_play: 是否显示内置播放／暂停按钮。
            show_previous: 是否显示上一首。
            show_next: 是否显示下一首。
            show_volume: 是否显示静音按钮及音量浮层。
            show_progress: 是否显示进度条。
            show_time: 是否显示时间轴两侧读数。
            end_time_mode: 右侧显示总时长（duration）或剩余时间（remaining）。
            show_rate: 是否提供倍速选项。
            can_go_previous: 单源模式下，调用方是否提供上一首。
            can_go_next: 单源模式下，调用方是否提供下一首。
            autoplay: 默认切源时是否开始播放。
            playlist: 可选曲目序列。设置时从曲目读取来源及显示信息。
            start_key: 初始曲目键，省略时选择第一首。
            auto_advance: 当前曲目自然结束后是否继续播放下一首。
            repeat_playlist: 是否允许从列表末尾回到开头及反向切换。
            loop: 是否循环当前媒体。
            volume: 0 到 1 的初始音量。
            muted: 初始是否静音。
            rate: 初始播放倍速。
            radius: 卡片圆角档位。
            theme: auto、light 或 dark。
            disable_animation: 是否禁用控件动画。
            parent: Qt 父控件。

        Raises:
            KeyError: start_key 不在播放列表中。
            TypeError: 初始播放列表的曲目或字段类型无效。
            ValueError: 布局、播放列表或时间显示参数无效，或控件被重复使用。
            ImportError: 没有安装媒体可选依赖。
        """
        if type(cover_size) is not int or cover_size < 1:
            raise ValueError("cover_size 必须是正整数")
        if playlist is not None and any(
            item is not None for item in (source, title, description, cover)
        ):
            raise ValueError("playlist 与单源的 source、title、description、cover 参数互斥")
        if start_key is not None and playlist is None:
            raise ValueError("start_key 需要同时提供 playlist")
        _validate_end_time_mode(end_time_mode)
        stretch_factors(header_stretch)
        stretch_factors(controls_stretch)
        super().__init__(parent=parent, full_width=True, theme=theme, radius=radius, shadow="none")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.set_width_constraints(width=width, min_width=min_width, max_width=max_width)
        self._autoplay = autoplay
        self._playlist: tuple[AudioTrack, ...] = ()
        self._track_index: int | None = None
        self._source_revision = 0
        self._manual_previous = can_go_previous
        self._manual_next = can_go_next
        self._navigation_state: tuple[bool, bool] | None = None
        self._auto_advance = auto_advance
        self._repeat_playlist = repeat_playlist
        self._loop = loop
        self._controller = MediaController(self)
        self._controller.set_loop(loop)
        self._controller.set_volume(volume)
        self._controller.set_muted(muted)
        self._controller.set_rate(rate)
        body = CardBody()
        self.add_body(body)
        self._controls = AudioControls(
            self._controller,
            header_stretch=header_stretch,
            controls_stretch=controls_stretch,
            cover_size=cover_size,
            end_time_mode=end_time_mode,
            theme=theme,
            disable_animation=disable_animation,
            parent=body,
            visibility={
                "title": show_title,
                "description": show_description,
                "cover": show_cover,
                "play": show_play,
                "previous": show_previous,
                "next": show_next,
                "volume": show_volume,
                "progress": show_progress,
                "time": show_time,
                "rate": show_rate,
            },
        )
        body.layout().addWidget(self._controls)
        for name, widget in (
            ("header_left", header_left),
            ("header_center", header_center),
            ("header_right", header_right),
            ("middle_left", middle_left),
            ("middle_right", middle_right),
            ("controls_left", controls_left),
            ("controls_center", controls_center),
            ("controls_right", controls_right),
        ):
            self.set_slot(name, widget)
        self._controls.previous.clicked.connect(self._on_previous_clicked)
        self._controls.next.clicked.connect(self._on_next_clicked)
        self._sync_navigation()
        self._forward_signals()
        self._controller.ended.connect(self._on_ended)
        if playlist is None:
            self.set_source(source, title=title, description=description, cover=cover)
        else:
            self.set_playlist(playlist, start_key=start_key)

    def _forward_signals(self):
        """将共享控制器的信号公开给调用方。"""
        for name in (
            "source_changed",
            "playback_state_changed",
            "media_status_changed",
            "position_changed",
            "duration_changed",
            "seekable_changed",
            "buffer_progress_changed",
            "volume_changed",
            "muted_changed",
            "rate_changed",
            "error_occurred",
        ):
            getattr(self._controller, name).connect(getattr(self, name))

    def sizeHint(self) -> QSize:
        """建议使用适合媒体卡片的宽度。

        Returns:
            仅调整建议宽度的卡片尺寸。
        """
        size = super().sizeHint()
        size.setWidth(max(360, size.width()))
        return size

    def set_width_constraints(
        self,
        *,
        width: int | None = None,
        min_width: int | None = None,
        max_width: int | None = None,
    ):
        """更新固定宽度与可选宽度上下限。

        Args:
            width: 固定宽度，None 时允许布局伸缩。
            min_width: 最小宽度，None 清除限制。
            max_width: 最大宽度，None 清除限制。

        Raises:
            ValueError: 宽度超出 Qt 范围或最小宽度大于最大宽度。
        """
        if any(
            value is not None and (type(value) is not int or not 0 <= value <= QWIDGETSIZE_MAX)
            for value in (width, min_width, max_width)
        ):
            raise ValueError("宽度必须是 Qt 范围内的非负整数")
        lower = 0 if min_width is None else min_width
        upper = QWIDGETSIZE_MAX if max_width is None else max_width
        if lower > upper:
            raise ValueError("min_width 不能大于 max_width")
        if width is not None:
            self.setFixedWidth(max(lower, min(width, upper)))
        else:
            self.setMinimumWidth(0)
            self.setMaximumWidth(upper)
            self.setMinimumWidth(lower)

    def set_slot(self, name: str, widget: QWidget | None):
        """在指定分区追加、更换或移除一个自定义控件。

        Args:
            name: header 或 controls 加下划线及 left、center、right，或 middle_left、middle_right。
            widget: 待追加的控件。None 将旧控件从播放器摘出。
        """
        if widget is self or (widget is not None and widget.isAncestorOf(self)):
            raise ValueError("插槽不能使用播放器本身或其祖先")
        self._controls.set_slot(name, widget)

    def set_header_stretch(self, weights: Sequence[float]):
        """调整顶部三格的分配比例。

        Args:
            weights: 左中右的三个正权重。
        """
        self._controls.header_row.set_weights(weights)

    def set_controls_stretch(self, weights: Sequence[float]):
        """调整底部三格的分配比例。

        Args:
            weights: 左中右的三个正权重。
        """
        self._controls.controls_row.set_weights(weights)

    def set_control_visible(self, name: str, visible: bool):
        """独立切换一个内置元素的显隐。

        Args:
            name: title、description、cover、play、previous、next、volume、progress、time 或 rate。
            visible: 是否显示。
        """
        self._controls.set_visible_control(name, visible)

    def end_time_mode(self) -> EndTimeMode:
        """读取时间轴右侧的显示模式。

        Returns:
            duration 表示总时长，remaining 表示剩余时间。
        """
        return self._controls.end_time_mode

    def set_end_time_mode(self, mode: EndTimeMode):
        """切换时间轴右侧的读数。

        Args:
            mode: duration 显示总时长，remaining 显示剩余时间。

        Raises:
            ValueError: 显示模式无效。
        """
        _validate_end_time_mode(mode)
        self._controls.set_end_time_mode(mode)

    def set_navigation_enabled(self, *, previous: bool | None = None, next: bool | None = None):
        """设置单源模式中由调用方管理的上下首可用状态。

        Args:
            previous: 上一首是否可用，None 保留当前状态。
            next: 下一首是否可用，None 保留当前状态。
        """
        if previous is not None:
            self._manual_previous = previous
        if next is not None:
            self._manual_next = next
        self._sync_navigation()

    def playlist(self) -> tuple[AudioTrack, ...]:
        """读取当前播放列表。

        Returns:
            按播放顺序排列的曲目元组，单源模式返回空元组。
        """
        return self._playlist

    def current_track(self) -> AudioTrack | None:
        """读取当前曲目。

        Returns:
            列表中的当前曲目，无当前曲目时为 None。
        """
        return self._playlist[self._track_index] if self._track_index is not None else None

    def current_track_index(self) -> int | None:
        """读取当前曲目在列表中的位置。

        Returns:
            从零开始的索引，无当前曲目时为 None。
        """
        return self._track_index

    def set_playlist(
        self,
        tracks: Iterable[AudioTrack],
        *,
        start_key: str | None = None,
        autoplay: bool | None = None,
    ):
        """替换播放列表。相同键和来源的当前曲目保留播放进度。

        Args:
            tracks: 按播放顺序排列的曲目。空列表释放当前媒体。
            start_key: 切到指定曲目。省略时保留当前键，找不到时选第一首。
            autoplay: 是否播放。省略时，首次加载用实例默认值，此后切换保留播放状态。

        Raises:
            KeyError: 指定的曲目键不存在。
            TypeError: 曲目或字段类型无效。
            ValueError: 曲目键为空、重复或媒体来源无效。
        """
        snapshot = checked_playlist(tracks)
        current = self.current_track()
        key = start_key if start_key is not None else (current.key if current else None)
        index = track_index(snapshot, key)
        if index is None and start_key is not None:
            raise KeyError(start_key)
        if snapshot:
            self._apply_playlist(snapshot, index if index is not None else 0, autoplay)
        else:
            self.set_source(None)

    def add_track(self, track: AudioTrack, *, index: int | None = None):
        """插入一首曲目，空列表会选中这首曲目。

        Args:
            track: 待插入的曲目。
            index: 从零开始的插入位置，None 表示追加到末尾。

        Raises:
            IndexError: 索引不在 0 到列表长度之间。
            TypeError: 曲目或字段类型无效。
            ValueError: 曲目键为空、重复或媒体来源无效。
        """
        index = len(self._playlist) if index is None else index
        if not 0 <= index <= len(self._playlist):
            raise IndexError(index)
        self.set_playlist((*self._playlist[:index], track, *self._playlist[index:]))

    def remove_track(self, key: str) -> AudioTrack:
        """移除一首曲目，并在移除当前曲目时选中相邻曲目。

        Args:
            key: 待删除的曲目键。

        Returns:
            被移除的曲目。

        Raises:
            KeyError: 曲目键不存在。
        """
        index = self._require_track_index(key)
        track = self._playlist[index]
        tracks = self._playlist[:index] + self._playlist[index + 1 :]
        successor = tracks[min(index, len(tracks) - 1)] if tracks else None
        if index == self._track_index and successor is not None:
            self.set_playlist(tracks, start_key=successor.key)
        else:
            self.set_playlist(tracks)
        return track

    def move_track(self, key: str, index: int):
        """调整一首曲目的播放顺序，保留当前播放进度。

        Args:
            key: 待移动的曲目键。
            index: 从零开始的目标索引。

        Raises:
            KeyError: 曲目键不存在。
            IndexError: 目标索引不在列表中。
        """
        old_index = self._require_track_index(key)
        if not 0 <= index < len(self._playlist):
            raise IndexError(index)
        if old_index != index:
            tracks = list(self._playlist)
            tracks.insert(index, tracks.pop(old_index))
            self.set_playlist(tracks)

    def select_track(self, key: str, *, autoplay: bool | None = None):
        """按键选择曲目。重复选中当前曲目会保留进度。

        Args:
            key: 播放列表中的曲目键。
            autoplay: 是否播放。省略时保留播放状态。

        Raises:
            KeyError: 曲目键不存在。
        """
        self._apply_playlist(self._playlist, self._require_track_index(key), autoplay)

    def _require_track_index(self, key: str) -> int:
        """解析当前列表中的曲目键。

        Args:
            key: 待查询的曲目键。

        Returns:
            从零开始的索引。

        Raises:
            KeyError: 曲目键不存在。
        """
        index = track_index(self._playlist, key)
        if index is None:
            raise KeyError(key)
        return index

    def can_go_previous(self) -> bool:
        """读取上一首是否可用。

        Returns:
            内置上一首操作当前可用时为 True。
        """
        return (
            self._manual_previous if self._track_index is None else self._neighbor(-1) is not None
        )

    def can_go_next(self) -> bool:
        """读取下一首是否可用。

        Returns:
            内置下一首操作当前可用时为 True。
        """
        return self._manual_next if self._track_index is None else self._neighbor(1) is not None

    def previous_track(self, *, autoplay: bool | None = None) -> bool:
        """切到播放列表的上一首。

        Args:
            autoplay: 是否播放。省略时保留播放状态。

        Returns:
            存在相邻曲目且已切换时为 True。
        """
        return self._step_track(-1, autoplay)

    def next_track(self, *, autoplay: bool | None = None) -> bool:
        """切到播放列表的下一首。

        Args:
            autoplay: 是否播放。省略时保留播放状态。

        Returns:
            存在相邻曲目且已切换时为 True。
        """
        return self._step_track(1, autoplay)

    def set_auto_advance(self, enabled: bool):
        """设置自然播放结束后是否自动播放下一首。

        Args:
            enabled: 是否开启自动续播。
        """
        self._auto_advance = enabled

    def set_repeat_playlist(self, enabled: bool):
        """设置播放列表是否允许首尾衔接。

        Args:
            enabled: 是否循环列表。仅有一首时，只会在自动续播开启时重新播放。
        """
        self._repeat_playlist = enabled
        self._sync_navigation()

    def _neighbor(self, step: int) -> int | None:
        """计算列表中相邻曲目的索引，单曲没有相邻项。

        Args:
            step: -1 表示上一首，1 表示下一首。

        Returns:
            相邻曲目的索引，无法切换时为 None。
        """
        if self._track_index is None or len(self._playlist) < 2:
            return None
        index = self._track_index + step
        if self._repeat_playlist:
            return index % len(self._playlist)
        return index if 0 <= index < len(self._playlist) else None

    def _step_track(self, step: int, autoplay: bool | None) -> bool:
        """沿现有的播放顺序切换一首。

        Args:
            step: -1 表示上一首，1 表示下一首。
            autoplay: 是否播放，None 延续当前播放状态。

        Returns:
            已切换曲目时为 True。
        """
        index = self._neighbor(step)
        if index is None:
            return False
        self._apply_playlist(self._playlist, index, autoplay)
        return True

    def _on_previous_clicked(self):
        """处理上一首按钮，并兼容外部管理的导航。"""
        if self._track_index is None:
            self.previous_requested.emit()
        else:
            self.previous_track()

    def _on_next_clicked(self):
        """处理下一首按钮，并兼容外部管理的导航。"""
        if self._track_index is None:
            self.next_requested.emit()
        else:
            self.next_track()

    def _sync_navigation(self, *, notify: bool = True):
        """同步按钮与当前导航状态。

        Args:
            notify: 是否同时通知自定义导航控件。
        """
        available = self.can_go_previous(), self.can_go_next()
        self._controls.previous.setEnabled(available[0])
        self._controls.next.setEnabled(available[1])
        if notify and available != self._navigation_state:
            self._navigation_state = available
            self.navigation_changed.emit(*available)

    def _apply_playlist(self, tracks: tuple[AudioTrack, ...], index: int, autoplay: bool | None):
        """同步曲目与 Qt 来源，保留重排时正在使用的媒体。

        Args:
            tracks: 已校验的有序曲目。
            index: 新的当前曲目索引。
            autoplay: 是否播放，None 按来源状态推断。
        """
        current = self.current_track()
        track = tracks[index]
        list_changed = tracks != self._playlist
        track_changed = track != current or index != self._track_index
        same_media = (
            current is not None
            and current.key == track.key
            and self.source() == _source_url(track.source)
        )
        should_play = self.is_playing() if not self.source().isEmpty() else self._autoplay
        self._playlist = tracks
        self._track_index = index
        if list_changed or track_changed or not same_media or autoplay is not None:
            self._source_revision += 1
        revision = self._source_revision
        self._sync_navigation(notify=False)
        if not same_media or track != current:
            self.set_metadata(title=track.title, description=track.description, cover=track.cover)
        if not same_media:
            self._load_source(track.source, should_play if autoplay is None else autoplay)
        elif autoplay is not None:
            if autoplay:
                self.play()
            else:
                self.pause()
        self._publish_playlist_changes(revision, list_changed, track_changed)

    def _publish_playlist_changes(self, revision: int, list_changed: bool, track_changed: bool):
        """发送已提交的列表、曲目和导航状态，避免继续发送被回调替换的状态。

        Args:
            revision: 本次提交的播放状态版本号。
            list_changed: 列表内容或顺序是否变化。
            track_changed: 当前曲目内容或位置是否变化。
        """
        if revision == self._source_revision and list_changed:
            self.playlist_changed.emit(self._playlist)
        if revision == self._source_revision and track_changed:
            self.current_track_changed.emit(self.current_track())
        if revision == self._source_revision:
            self._sync_navigation()

    def _on_ended(self):
        """转发单曲结束，并在 Qt 完成停止流程后处理续播。"""
        revision = self._source_revision
        self.ended.emit()
        if self._track_index is not None and revision == self._source_revision:
            QTimer.singleShot(0, self, partial(self._advance_after_end, revision))

    def _advance_after_end(self, revision: int):
        """只在同一曲目仍处于结束状态时续播。

        Args:
            revision: 当前曲目自然结束时记录的版本号。
        """
        if revision != self._source_revision or self._loop or not self._controller.is_ended():
            return
        if self._auto_advance:
            if self.next_track(autoplay=True):
                return
            if self._repeat_playlist and len(self._playlist) == 1:
                self.play()
                return
        if self._track_index == len(self._playlist) - 1:
            self.playlist_finished.emit()

    def set_metadata(
        self, *, title: str | None = None, description: str | None = None, cover: Cover = None
    ):
        """整体更新媒体显示信息。

        Args:
            title: 可选标题。
            description: 可选描述。
            cover: 可选图片或自定义封面。
        """
        if isinstance(cover, QWidget) and (cover is self or cover.isAncestorOf(self)):
            raise ValueError("封面不能使用播放器本身或其祖先")
        self._controls.set_metadata(title, description, cover)

    def set_source(
        self,
        source: MediaSource,
        *,
        title: str | None = None,
        description: str | None = None,
        cover: Cover = None,
        autoplay: bool | None = None,
    ):
        """退出播放列表并切换单一来源及对应的显示信息。

        Args:
            source: 路径或 URL。None 释放当前媒体。
            title: 新来源的标题。
            description: 新来源的描述。
            cover: 新来源的封面。
            autoplay: 是否开始播放。None 使用实例默认值。
        """
        self.set_metadata(title=title, description=description, cover=cover)
        had_playlist = bool(self._playlist)
        self._playlist = ()
        self._track_index = None
        self._source_revision += 1
        revision = self._source_revision
        self._sync_navigation(notify=False)
        self._load_source(source, self._autoplay if autoplay is None else autoplay)
        self._publish_playlist_changes(revision, had_playlist, had_playlist)

    def _load_source(self, source: MediaSource, autoplay: bool):
        """加载媒体并按需播放，回调切源后由新来源接管。

        Args:
            source: 路径、URL 或 None。
            autoplay: 是否在加载后请求播放。
        """
        revision = self._source_revision
        self._controls.reset_feedback()
        self._controller.set_source(source)
        if revision == self._source_revision and autoplay and not self.source().isEmpty():
            self.play()

    def set_loop(self, enabled: bool):
        """设置当前媒体是否循环。

        Args:
            enabled: 是否循环。
        """
        self._loop = enabled
        self._controller.set_loop(enabled)
