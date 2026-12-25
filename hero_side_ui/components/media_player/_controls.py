"""为音频和视频提供统一的播放控制条。"""

from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ..._shared.media import MediaController
from ..._shared.sliders.elastic_slider import ElasticSlider
from ..button import Button
from ..dropdown import Dropdown
from ..text import Text
from ._play_pause_button import PlayPauseButton
from ._rolling_time import format_time

_RATES = (0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0)
_VOLUME_ICON = "fluent-mdl2--volume-3"
_MUTE_ICON = "herosideui--volume-muted"


class MediaControls(QWidget):
    """组合播放、进度、静音、音量及倍速控件。"""

    def __init__(
        self,
        controller: MediaController,
        *,
        show_play_tooltip: bool = True,
        show_volume: bool = True,
        show_rate: bool = True,
        compact_sliders: bool = False,
        rate_placement: str = "bottom",
        rate_allow_flip: bool = True,
        theme: str = "auto",
        disable_animation: bool = False,
        parent: QWidget | None = None,
    ):
        """绑定可跨播放器复用的控制条。

        Args:
            controller: 发送播放状态并接收操作的共享控制器。
            show_play_tooltip: 是否显示播放／暂停按钮的悬浮提示。
            show_volume: 是否显示静音按钮和音量滑块。
            show_rate: 是否显示倍速菜单。
            compact_sliders: 是否采用小窗的进度与音量轨道尺寸。
            rate_placement: 倍速菜单相对触发按钮的位置。
            rate_allow_flip: 空间不足时是否允许倍速菜单翻转。
            theme: auto、light 或 dark。
            disable_animation: 是否关闭控制条使用的交互动画。
            parent: Qt 父控件。
        """
        super().__init__(parent)
        self._controller = controller
        self._scrubbing = False
        options = {"theme": theme, "disable_animation": disable_animation}
        slider_sizes = (
            {"thickness": 4, "active_thickness": 8, "min_track_cross_size": 16}
            if compact_sliders
            else {}
        )
        self._timeline = ElasticSlider(
            0,
            min_value=0,
            max_value=1,
            step=1,
            accessible_name="播放进度",
            start_content=None,
            end_content=None,
            value_position="none",
            max_stretch=8,
            value_formatter=lambda value: format_time(round(value)),
            **options,
            **slider_sizes,
        )
        self._status = Text("正在加载…", size="sm", selectable=False, theme=theme)
        self._play = PlayPauseButton(
            playing=controller.is_playing(), show_tooltip=show_play_tooltip, **options
        )
        self._mute = None
        self._volume = None
        self._rate = None
        self._rate_button = None

        if show_volume:
            self._mute = self._make_mute_button(**options)
            self._volume = ElasticSlider(
                controller.volume() * 100,
                step=1,
                value_position="none",
                max_stretch=8,
                enable_wheel=True,
                accessible_name="音量",
                value_formatter=lambda value: f"{value:.0f}%",
                **options,
                **slider_sizes,
            )
            self._volume.setFixedWidth(156)
            self._mute.clicked.connect(self._toggle_muted)
            self._volume.value_changed.connect(self._set_volume)
            controller.volume_changed.connect(self._sync_volume)
            controller.muted_changed.connect(self._sync_muted)
        if show_rate:
            self._rate_button = self._make_rate_button(**options)
            self._rate_button.setToolTip("播放速度")
            self._rate_button.setAccessibleName("播放速度")
            self._rate = Dropdown(
                trigger=self._rate_button,
                placement=rate_placement,
                allow_flip=rate_allow_flip,
                items=[(str(rate), f"{rate:g}×") for rate in _RATES],
                selection_mode="single",
                disallow_empty_selection=True,
                size="sm",
                min_width=88,
                **options,
            )
            self._rate.selection_changed.connect(self._choose_rate)
            controller.rate_changed.connect(self._sync_rate)
        self._assemble(theme, disable_animation)

        self._play.clicked.connect(controller.toggle_playback)
        self._timeline.interaction_started.connect(self._begin_scrub)
        self._timeline.interaction_cancelled.connect(self._cancel_scrub)
        self._timeline.value_changed.connect(self._preview_position)
        self._timeline.change_end.connect(self._seek)
        controller.source_changed.connect(self._source_changed)
        controller.playback_state_changed.connect(self._refresh_playback)
        controller.media_status_changed.connect(self._refresh_media)
        controller.seekable_changed.connect(self._refresh_media)
        controller.duration_changed.connect(self._refresh_media)
        controller.position_changed.connect(self._sync_position)
        self._refresh_media()
        self._sync_muted(controller.is_muted())
        self._sync_rate(controller.rate())

    def _assemble(self, theme: str, disable_animation: bool):
        """装配用于共享示例的平铺控制条。

        Args:
            theme: 子控件所用主题。
            disable_animation: 是否即时更新外观。
        """
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(self._timeline)
        self._position_label = Text("0:00 / —", size="sm", selectable=False, theme=theme)
        row = QHBoxLayout()
        row.setSpacing(8)
        for widget in (self._play, self._position_label, self._status):
            row.addWidget(widget)
        row.addStretch()
        for widget in (self._mute, self._volume, self._rate):
            if widget is not None:
                row.addWidget(widget)
        layout.addLayout(row)

    def _source_changed(self):
        """切换媒体时取消旧文件的拖动预览。"""
        self._timeline.cancel_interaction()
        self._refresh_media()

    def _refresh_playback(self):
        """在播放器确认状态改变后切换播放图标。"""
        self._play.set_playing(self._controller.is_playing())

    def _refresh_media(self):
        """同步可用控件、媒体时长和加载提示。"""
        controller = self._controller
        self._play.setEnabled(controller.can_play())
        self._status.setVisible(controller.is_loading())
        self._timeline.setEnabled(
            controller.can_play() and controller.is_seekable() and controller.duration() > 0
        )
        with QSignalBlocker(self._timeline):
            self._timeline.set_range(0, max(1, controller.duration()))
        if self._scrubbing:
            self._preview_position(self._timeline.value())
        else:
            self._sync_position(controller.position())

    def _begin_scrub(self):
        """拖动期间用用户的位置预览替代后台位置。"""
        self._scrubbing = True

    def _cancel_scrub(self):
        """取消预览并重新读取后台位置。"""
        self._scrubbing = False
        self._sync_position(self._controller.position())

    def _preview_position(self, value: float):
        """更新预览时间。

        Args:
            value: 滑块位置，单位为毫秒。
        """
        self._display_position(round(value))

    def _display_position(self, position: int):
        """更新时间标签，支持未知时长。

        Args:
            position: 当前应展示的位置，单位为毫秒。
        """
        duration = self._controller.duration()
        total = format_time(duration) if duration > 0 else "—"
        label = f"{format_time(position)} / {total}"
        signature = (label, self._position_label.font().key(), self._position_label.logicalDpiX())
        if signature == getattr(self, "_position_signature", None):
            return
        self._position_signature = signature
        metrics = self._position_label.fontMetrics()
        # 预留整段时长的宽度，避免异步载入后首帧裁字。
        width = max(
            metrics.horizontalAdvance(label), metrics.horizontalAdvance(f"{total} / {total}")
        )
        self._position_label.setMinimumWidth(width + 2)
        self._position_label.setText(label)

    def _sync_position(self, position: int):
        """用后台位置更新滑块，但不打断用户拖动。

        Args:
            position: 后台播放位置，单位为毫秒。
        """
        if self._scrubbing:
            return
        with QSignalBlocker(self._timeline):
            self._timeline.set_value(position, animated=self._timeline.isEnabled())
        self._display_position(position)

    def _seek(self, value: float):
        """提交完成的定位操作。

        Args:
            value: 提交的位置，单位为毫秒。
        """
        self._scrubbing = False
        self._controller.seek(round(value))

    def _toggle_muted(self):
        """切换静音状态并保留音量。"""
        self._controller.set_muted(not self._controller.is_muted())

    def _make_mute_button(self, *, theme: str, disable_animation: bool) -> Button:
        """创建共享的扬声器按钮。

        Args:
            theme: 按钮主题。
            disable_animation: 是否关闭按钮动画。

        Returns:
            用于静音和打开音量面板的按钮。
        """
        return Button(
            color="default",
            variant="flat",
            icon_only=True,
            icon=_VOLUME_ICON,
            theme=theme,
            disable_animation=disable_animation,
        )

    def _make_rate_button(self, *, theme: str, disable_animation: bool) -> Button:
        """创建倍速菜单的文本触发器。

        Args:
            theme: 按钮的主题。
            disable_animation: 是否关闭按钮动画。

        Returns:
            显示当前倍速的按钮。
        """
        return Button(
            "1×",
            color="default",
            variant="flat",
            size="sm",
            theme=theme,
            disable_animation=disable_animation,
        )

    def _set_volume(self, value: float):
        """将滑块百分比写入音量。

        Args:
            value: 音量百分比。
        """
        self._controller.set_volume(value / 100)
        if value > 0 and self._controller.is_muted():
            self._controller.set_muted(False)

    def _sync_volume(self, volume: float):
        """同步外部修改的音量。

        Args:
            volume: 0 到 1 的音量。
        """
        percent = round(volume * 100)
        if self._volume.value() != percent:
            with QSignalBlocker(self._volume):
                self._volume.set_value(percent)
        self._sync_muted(self._controller.is_muted())

    def _sync_muted(self, muted: bool):
        """刷新音量图标及可访问名称。

        Args:
            muted: 当前是否静音。
        """
        if self._mute is not None:
            action = "取消静音" if muted else "静音"
            silent = muted or not self._controller.volume()
            state = (silent, action)
            if state == getattr(self, "_mute_state", None):
                return
            self._mute_state = state
            self._set_mute_icon(silent)
            self._mute.setAccessibleName(action)
            self._mute.setToolTip(action)

    def _set_mute_icon(self, muted: bool):
        """同步扬声器绘制状态。

        Args:
            muted: 是否绘制静音状态。
        """
        self._mute.set_icon(_MUTE_ICON if muted else _VOLUME_ICON)

    def _choose_rate(self, key: str):
        """应用菜单中选中的播放速度。

        Args:
            key: 可转换为浮点数的倍速选项。
        """
        self._controller.set_rate(float(key))

    def _sync_rate(self, rate: float):
        """在触发按钮上保留当前倍速，外部倍速同样可见。

        Args:
            rate: 当前播放速度。
        """
        if self._rate is not None:
            self._rate_button.setText(f"{rate:g}×")
            with QSignalBlocker(self._rate):
                self._rate.set_selected_key(str(rate) if rate in _RATES else None)
