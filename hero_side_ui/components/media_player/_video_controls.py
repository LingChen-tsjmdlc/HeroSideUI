"""装配可浮在视频画面上或固定在下方的三段控制条。"""

from PySide6.QtCore import QPoint, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from ..._shared.media import MediaController
from ..._shared.sliders.thumb_tip import SliderThumbTip
from ...core import ThemeProvider
from ...themes import HEROUI_COLORS
from ...themes.theme_values import get_content_background
from ..popover import Popover, PopoverContent
from ..text import Text
from ._audio_slots import SlotRow
from ._controls import MediaControls
from ._rolling_time import RollingTimeLabel, format_time
from ._video_options import (
    VIDEO_ACTION_SIDE,
    VideoIconButton,
    VideoRateButton,
    VideoSettingsContent,
)
from ._video_time import VideoTimeButton
from ._video_tooltip import VideoActionTooltip
from ._volume_popover import VolumePopover

VIDEO_SLOTS = ("controls_left", "controls_center", "controls_right")
PIP_CONTROLS = ("play", "time", "progress", "volume")
VIDEO_CONTROLS = (
    *PIP_CONTROLS,
    "rate",
    "subtitles",
    "settings",
    "picture_in_picture",
    "software_fullscreen",
    "fullscreen",
)
_CONTROLS_PADDING = 12
_ACTION_GAP = 3


class _SettingsPopover(Popover):
    """在任何打开入口中准备播放器当前的内置设置。"""

    def __init__(self, prepare, **kwargs):
        """绑定按需内容入口并创建弹层。

        Args:
            prepare: 返回当前真实设置内容的回调。
            **kwargs: Popover 构造选项。
        """
        self._prepare = prepare
        super().__init__(**kwargs)

    def open(self, near: QWidget | None = None):
        """准备内容后沿用 Popover 的定位和过渡。

        Args:
            near: 可选定位锚点。
        """
        self._prepare()
        super().open(near)


class VideoControls(MediaControls):
    """使用共享播放交互并装配视频专用入口。"""

    activity = Signal()
    layout_changed = Signal()
    fit_requested = Signal(str)
    loop_requested = Signal(bool)

    def __init__(
        self,
        controller: MediaController,
        *,
        visibility: dict[str, bool],
        weights,
        end_time_mode: str,
        theme: str,
        disable_animation: bool,
        parent: QWidget,
        picture_in_picture: bool = False,
    ):
        """绑定媒体状态、控件显隐和三段宽度。

        Args:
            controller: 共享媒体控制器。
            visibility: 各内置控件的初始显隐。
            weights: 左、中、右的三个分区权重。
            end_time_mode: duration 显示总时长，remaining 显示剩余时间。
            theme: 画面浮层和固定控制条的主题。
            disable_animation: 是否关闭过渡。
            parent: Qt 父控件。
            picture_in_picture: 是否只装配画中画的播放、进度和音量控件。
        """
        self._theme = theme
        self._overlay = True
        self._picture_in_picture = picture_in_picture
        self._action_side = 24 if picture_in_picture else VIDEO_ACTION_SIDE
        self._padding = 7 if picture_in_picture else _CONTROLS_PADDING
        self._overlay_padding = (7, 4) if picture_in_picture else (14, 7)
        self._visibility = visibility.copy()
        self._weights = weights
        self._end_time_mode = end_time_mode
        self._disable_animation = disable_animation
        self._default_settings: VideoSettingsContent | None = None
        self._settings_pending = False
        self._settings_state = ("contain", False)
        self._button_grid = None
        self._extras: dict[str, QWidget] = {}
        super().__init__(
            controller,
            show_play_tooltip=False,
            show_rate=not picture_in_picture,
            compact_sliders=picture_in_picture,
            theme=theme,
            disable_animation=disable_animation,
            parent=parent,
            rate_placement="top-end",
            rate_allow_flip=False,
        )
        self.setMouseTracking(True)
        if theme == "auto":
            ThemeProvider.instance().theme_changed.connect(self._refresh_surface)
        self._refresh_surface()
        self._sync_visibility()

    def _assemble(self, theme: str, disable_animation: bool):
        """构造上层时间轴和下层三段控制条。

        Args:
            theme: 控制条中的组件主题。
            disable_animation: 是否关闭控制条动画。
        """
        self._status.setParent(self)
        layout = QVBoxLayout(self)
        top, bottom = self._overlay_padding
        layout.setContentsMargins(self._padding, top, self._padding, bottom)
        layout.setSpacing(2 if self._picture_in_picture else 3)
        self._timeline.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        layout.addWidget(self._timeline)

        options = {"theme": theme, "disable_animation": disable_animation}
        time_size = "xs" if self._picture_in_picture else "sm"
        self._position_label = RollingTimeLabel(pad_minutes=True, **options)
        self._position_label.set_size(time_size)
        self._time = VideoTimeButton(self._controller, self._position_label, **options)
        values = QHBoxLayout(self._time)
        values.setContentsMargins(*(4, 1, 4, 1) if self._picture_in_picture else (5, 2, 5, 2))
        values.setSpacing(3 if self._picture_in_picture else 4)
        self._separator = Text(
            "/", size=time_size, theme=theme, transparency=0.65, selectable=False
        )
        self._end_label = RollingTimeLabel(total=True, pad_minutes=True, **options)
        self._end_label.set_size(time_size)
        for widget in (self._position_label, self._separator, self._end_label):
            widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        for widget in (self._time.position_widget(), self._separator, self._end_label):
            values.addWidget(widget)
        self._time_tip = VideoActionTooltip(self._time, **options)
        self._time.editing_changed.connect(self._sync_time_hint)

        self._play.set_icon_only_side(self._action_side if self._picture_in_picture else 34)
        if self._picture_in_picture:
            self._play.set_icon_size(14)
            self._time.setFixedHeight(22)
        self._mute._action_tip.set_placement("left")
        self._volume.setFixedWidth(132 if self._picture_in_picture else 168)
        actions = {"volume": self._mute}
        self._popups = {}
        if self._rate is not None:
            actions.update(self._make_video_actions(theme, disable_animation))
            self._popups.update(rate=self._rate, settings=self.settings)
        self._right = QWidget()
        buttons = QGridLayout(self._right)
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(_ACTION_GAP)
        self._right_buttons = tuple(actions.values())
        for column, widget in enumerate(self._right_buttons):
            buttons.addWidget(widget, 0, column)
        self.row = SlotRow(
            self._weights,
            theme=theme,
            trailing=self._right,
            spacing=3 if self._picture_in_picture else 6,
        )
        layout.addWidget(self.row)
        self.row.add_builtin(0, self._play)
        self.row.add_builtin(0, self._time)
        self.row.areas[0].horizontalScrollBar().valueChanged.connect(self.update)
        self._widgets = dict(play=self._play, time=self._time, progress=self._timeline, **actions)

        self._volume_popup = VolumePopover(
            self._mute, self._volume, self._rate, placement="top", parent=self, **options
        )
        self._popups["volume"] = self._volume_popup
        panel = PopoverContent()
        panel.layout().addWidget(self._volume)
        volume_padding = 6 if self._picture_in_picture else 8
        panel.layout().setContentsMargins(volume_padding, 3, volume_padding, 3)
        self._volume.installEventFilter(self._volume_popup)
        self._volume_popup.set_content(panel)
        self._timeline_tip = SliderThumbTip(self._timeline, size="sm", **options)
        self._timeline.destroyed.connect(self._timeline_tip.deleteLater)
        self._timeline.drag_preview_changed.connect(self._show_time_preview)
        self._timeline.change_end.connect(self._timeline_tip.fade_out)
        self._timeline.interaction_cancelled.connect(self._timeline_tip.fade_out)
        for popup in self._popups.values():
            popup.opened.connect(self.activity)
            popup.closed.connect(self.activity)
        self._timeline.interaction_started.connect(self.activity)
        self._timeline.interaction_cancelled.connect(self.activity)
        self._timeline.change_end.connect(self.activity)

    def _make_video_actions(self, theme: str, disable_animation: bool) -> dict[str, QWidget]:
        """创建主播放器额外的右侧操作。

        Args:
            theme: 控件使用的主题。
            disable_animation: 是否关闭控件过渡。

        Returns:
            按显示顺序排列的主播放器操作。
        """
        options = {"theme": theme, "disable_animation": disable_animation}
        self._rate_button.set_icon_only(True)
        self._rate_button.set_icon_only_side(VIDEO_ACTION_SIDE)
        self._rate_tip = VideoActionTooltip(self._rate_button, **options)
        self.subtitles = VideoIconButton("字幕", "lucide:captions", **options)
        self.subtitles.setCheckable(True)
        self.settings_button = VideoIconButton("设置", "lucide:sliders-horizontal", **options)
        self.settings = _SettingsPopover(
            self.settings_content,
            placement="top-end",
            size="sm",
            color="default",
            trigger_scale_on_open=False,
            parent=self,
            **options,
        )
        self.settings.attach(self.settings_button, event="manual")
        self.settings_button.clicked.connect(self._toggle_settings)
        self.picture_in_picture = VideoIconButton(
            "画中画", "lucide:picture-in-picture-2", **options
        )
        self.software_fullscreen = VideoIconButton("软件全屏", "lucide:app-window", **options)
        self.fullscreen = VideoIconButton("全屏", "lucide:maximize", **options)
        return {
            "rate": self._rate,
            "subtitles": self.subtitles,
            "settings": self.settings_button,
            "picture_in_picture": self.picture_in_picture,
            "software_fullscreen": self.software_fullscreen,
            "fullscreen": self.fullscreen,
        }

    def _make_mute_button(self, *, theme: str, disable_animation: bool) -> VideoIconButton:
        """给视频控制条创建统一线条风格的音量入口。

        Args:
            theme: 按钮主题。
            disable_animation: 是否关闭按钮动画。

        Returns:
            用于静音和打开音量面板的按钮。
        """
        return VideoIconButton(
            "音量",
            "lucide:volume-2",
            theme=theme,
            disable_animation=disable_animation,
            side=self._action_side,
        )

    def _set_mute_icon(self, muted: bool):
        """让图标跟随音量和静音状态。

        Args:
            muted: 是否绘制静音状态。
        """
        self._mute.set_symbol("lucide:volume-x" if muted else "lucide:volume-2")

    def _make_rate_button(self, *, theme: str, disable_animation: bool) -> VideoRateButton:
        """创建与右侧动作一致的方形倍速按钮。

        Args:
            theme: 按钮的主题。
            disable_animation: 是否关闭按钮动画。

        Returns:
            显示倍速读数的方形按钮。
        """
        return VideoRateButton(
            "1×",
            icon_only=True,
            size="sm",
            color="default",
            variant="flat",
            theme=theme,
            disable_animation=disable_animation,
        )

    def _sync_rate(self, rate: float):
        """让倍速和右侧图标按钮保持相同的正方形尺寸。

        Args:
            rate: 当前播放速率。
        """
        if self._rate_button is None:
            return
        super()._sync_rate(rate)
        button = self._rate_button
        label = button.text()
        visible = button.fontMetrics().elidedText(
            label, Qt.TextElideMode.ElideRight, button.width() - 2
        )
        button.setText(visible)
        button.setToolTip(f"播放速度 {label}")
        button.setAccessibleName(f"播放速度 {label}")

    def set_settings_content(self, widget: QWidget | None):
        """安装任意 QWidget，或恢复内置设置。

        Args:
            widget: Popover 内容，None 恢复默认内容。

        Raises:
            ValueError: 控件与播放器的父子关系会形成循环。
        """
        if widget is self.settings.content() and widget is not None:
            return
        if widget is not None and (
            widget is self
            or widget is self.settings
            or widget is self.settings_button
            or widget.isAncestorOf(self.settings)
            or self.isAncestorOf(widget)
        ):
            raise ValueError("设置内容需要独立的 QWidget")
        self.settings.close()
        self._default_settings = None
        self._settings_pending = widget is None
        self.settings.set_content(widget if widget is not None else QWidget(self.settings))

    def settings_content(self) -> QWidget:
        """首次访问时物化内置设置，返回稳定的真实内容控件。

        Returns:
            自定义控件或与当前播放状态同步的内置设置。
        """
        if self._settings_pending:
            default = VideoSettingsContent(
                theme=self._theme, disable_animation=self._disable_animation
            )
            default.sync(*self._settings_state)
            default.fit_requested.connect(self.fit_requested)
            default.loop_requested.connect(self.loop_requested)
            self.settings.set_content(default)
            self._default_settings = default
            self._settings_pending = False
        return self.settings.content()

    def _toggle_settings(self) -> None:
        """在用户打开设置前建立可交互内容。"""
        self.settings_content()
        self.settings.toggle()

    def sync_settings(self, fit: str, loop: bool):
        """同步当前内置设置的画面模式与循环开关。

        Args:
            fit: contain 或 cover。
            loop: 是否循环。
        """
        self._settings_state = (fit, loop)
        if self._default_settings is not None:
            self._default_settings.sync(fit, loop)

    def _show_time_preview(self, point, text: str):
        """显示拖动位置的读数。

        Args:
            point: 滑块局部坐标。
            text: 已格式化的预览时间。
        """
        self._timeline_tip.set_text(text)
        self._timeline_tip.show_at(point)

    def _refresh_media(self):
        """同步通用控件。加载和错误文本由视频画面显示。"""
        super()._refresh_media()
        self._status.hide()
        seekable = self._timeline.isEnabled()
        self._time.setEnabled(seekable)
        self._time_tip.set_is_disabled(not seekable or self._time.is_editing())
        if not seekable:
            self._time.cancel_edit()

    def _sync_time_hint(self, editing: bool):
        """输入期间隐藏动作提示，并刷新自动隐藏状态。

        Args:
            editing: 是否正在输入播放时间。
        """
        self._time_tip.set_is_disabled(editing or not self._time.isEnabled())
        self.activity.emit()

    def _display_position(self, position: int, *, animated: bool = True):
        """更新实际或预览时钟。

        Args:
            position: 需要显示的位置，单位为毫秒。
            animated: 是否滚动数字。
        """
        duration = self._controller.duration()
        remaining = self._end_time_mode == "remaining"
        display_limit = duration + (999 if remaining else 0)
        hours = display_limit // 3_600_000
        hours_width = len(str(hours)) if hours else 0
        reading = format_time(display_limit, pad_minutes=True, hours_width=hours_width)
        total = reading if duration > 0 else "—"
        self._time.set_position_format(self._position_label._text_width(reading) + 4, hours_width)
        self._end_label.setMinimumWidth(
            self._end_label._text_width(("−" if remaining else "") + total) + 2
        )
        self._position_label.set_time(
            position, animated=animated, scrubbing=self._scrubbing, hours_width=hours_width
        )
        self._end_label.set_time(
            (duration - position if remaining else duration) if duration > 0 else None,
            animated=animated,
            scrubbing=self._scrubbing,
            remaining=remaining,
            hours_width=hours_width,
        )
        self._time.setAccessibleDescription(
            f"{self._position_label.text()} / {self._end_label.text()}"
        )

    def _left_controls_width(self) -> int:
        """估算播放键和时间需要的宽度。

        Returns:
            左侧内置控件的布局建议宽度。
        """
        widgets = [widget for widget in (self._play, self._time) if not widget.isHidden()]
        width = sum(min(widget.sizeHint().width(), widget.maximumWidth()) for widget in widgets)
        if len(widgets) > 1:
            width += self.row.areas[0].content().layout().spacing()
        return width

    def _minimum_right_columns(self, height: int, count: int) -> int:
        """根据画面高度估算能容纳全部右侧按钮的最少列数。

        Args:
            height: 画面可提供的高度。
            count: 可见的右侧内置按钮数。

        Returns:
            使右侧按钮能够完整排列的最少列数。
        """
        layout = self.layout()
        margins = layout.contentsMargins()
        available = height - margins.top() - margins.bottom()
        if not self._timeline.isHidden():
            available -= self._timeline.sizeHint().height() + layout.spacing()
        gap = self._right.layout().verticalSpacing()
        rows = max(1, (available + gap) // (self._action_side + gap))
        return (count + rows - 1) // rows

    def preferred_overlay_width(self, height: int) -> int:
        """估算覆盖内置控件所需的浮层宽度。

        Args:
            height: 画面可提供的高度。

        Returns:
            左侧内置控件与右侧分行按钮需要的宽度。
        """
        count = sum(not button.isHidden() for button in self._right_buttons)
        columns = self._minimum_right_columns(height, count)
        button_width = max(0, columns * (self._action_side + _ACTION_GAP) - _ACTION_GAP)
        return self._left_controls_width() + button_width + 2 * self._padding

    def fit_controls(self, width: int, height: int):
        """按实际空间给内置按钮预留位置，按原顺序换行。

        Args:
            width: 控制条可使用的逻辑像素宽度。
            height: 控制条可使用的逻辑像素高度。
        """
        left = self.row.areas[0]
        shown = tuple(not button.isHidden() for button in self._right_buttons)
        count = sum(shown)
        grid = self._right.layout()
        minimum_columns = self._minimum_right_columns(height, count)
        gap = min(
            _ACTION_GAP,
            max(0, (width - minimum_columns * self._action_side) // max(1, minimum_columns - 1)),
        )
        if grid.horizontalSpacing() != gap:
            grid.setHorizontalSpacing(gap)
        step = self._action_side + gap
        reserved = max(0, minimum_columns * step - gap)
        layout = self.layout()
        margins = layout.contentsMargins()
        padding = min(self._padding, max(0, (width - reserved) // 2))
        layout.setContentsMargins(padding, margins.top(), padding, margins.bottom())
        available = max(0, width - 2 * padding)
        left.setMinimumWidth(min(self._left_controls_width(), max(0, available - reserved)))
        columns = max(1, min(count, (available - left.minimumWidth() + gap) // step))
        state = (columns, gap, shown)
        if state == self._button_grid:
            return
        self._button_grid = state
        for button in self._right_buttons:
            grid.removeWidget(button)
        last_row, remainder = divmod(count, columns)
        buttons = (
            button for button, visible in zip(self._right_buttons, shown, strict=True) if visible
        )
        for position, button in enumerate(buttons):
            row, column = divmod(position, columns)
            if row == last_row:
                column += columns - remainder
            grid.addWidget(button, row, column)
        # 同一轮布局就要用新行高，不能等右侧容器异步上报尺寸。
        for widget in (self._right, self._right.parentWidget(), self.row):
            widget.updateGeometry()
        self.update()

    def _source_changed(self):
        """清除已切换媒体的时间预览。"""
        self._time.cancel_edit()
        self._scrubbing = False
        self._display_position(0, animated=False)
        super()._source_changed()

    def set_end_time_mode(self, mode: str):
        """设置结束时间显示并立即更新。

        Args:
            mode: duration 或 remaining。
        """
        self._end_time_mode = mode
        position = round(self._timeline.value()) if self._scrubbing else self._controller.position()
        self._display_position(position, animated=False)

    def set_overlay(self, value: bool):
        """切换浮层渐变或固定控制条底色。

        Args:
            value: True 表示叠放在视频画面上。
        """
        if self._overlay == value:
            return
        self._overlay = value
        top, bottom = self._overlay_padding
        self.layout().setContentsMargins(self._padding, top if value else 4, self._padding, bottom)
        self._refresh_surface()

    def _resolved_theme(self) -> str:
        """获取控制条的实际主题。

        Returns:
            当前生效的 light 或 dark。
        """
        return ThemeProvider.instance().current_theme if self._theme == "auto" else self._theme

    def _refresh_surface(self):
        """同步背景与轨道，让视频上的未播放部分保持可见。"""
        if self._overlay:
            dark = self._resolved_theme() == "dark"
            neutral = HEROUI_COLORS["default"]
            self._timeline.set_track_color(neutral[500 if dark else 300])
        else:
            self._timeline.set_track_color()
        self.update()

    def set_visible_control(self, name: str, visible: bool):
        """单独设置内置控件显隐。

        Args:
            name: VIDEO_CONTROLS 中的接口名称。
            visible: 控件是否显示。

        Raises:
            ValueError: 控件名无效。
        """
        if name not in self._visibility:
            raise ValueError(f"未知视频控件：{name}")
        self._visibility[name] = visible
        self._sync_visibility()

    def _sync_visibility(self):
        """更新实际布局并在隐藏入口时收起相应浮层。"""
        for name, widget in self._widgets.items():
            widget.setVisible(self._visibility[name])
        for name, popup in self._popups.items():
            if not self._visibility[name]:
                popup.close()
        if not self._visibility["time"]:
            self._time.cancel_edit()
        left = self._visibility["play"] or self._visibility["time"]
        right = any(not button.isHidden() for button in self._right_buttons)
        self._right.setVisible(right)
        self.row.setVisible(left or right or bool(self._extras))
        self.updateGeometry()
        self.layout_changed.emit()

    def sizeHint(self) -> QSize:
        """隐藏全部组件后让出固定控制条的空间。

        Returns:
            有可见控件时返回布局的建议尺寸。
        """
        if hasattr(self, "row") and self.row.isHidden() and self._timeline.isHidden():
            return QSize(0, 0)
        return super().sizeHint()

    def set_slot(self, name: str, widget: QWidget | None):
        """在指定区域追加或移除控件，保留内置按钮。

        Args:
            name: controls_left、controls_center 或 controls_right。
            widget: 自定义内容，None 移除旧内容。

        Raises:
            ValueError: 插槽无效或 QWidget 已挂载到另一位置。
        """
        if name not in VIDEO_SLOTS:
            raise ValueError(f"未知视频插槽：{name}")
        previous = self._extras.get(name)
        if widget is previous:
            return
        if widget is not None and (
            widget is self or widget in self._extras.values() or widget.isAncestorOf(self)
        ):
            raise ValueError("同一控件不能重复挂载或作为其子控件")
        self.row.set_extra(VIDEO_SLOTS.index(name), widget, previous)
        if widget is None:
            self._extras.pop(name, None)
        else:
            self._extras[name] = widget
        self._sync_visibility()

    def is_interacting(self) -> bool:
        """读取控制条是否在接受交互。

        Returns:
            拖动进度条或打开浮层时为 True。
        """
        return (
            self._scrubbing
            or self._time.is_editing()
            or any(popup.is_open() for popup in self._popups.values())
        )

    def close_popups(self):
        """关闭浮层并清理拖动预览。"""
        for popup in self._popups.values():
            popup.close()
        self._time.cancel_edit()
        self._timeline.cancel_interaction()
        self._timeline_tip.hide()

    def paintEvent(self, event):
        """绘制固定底色，或浮层的轻渐变与局部衬底。

        Args:
            event: Qt 绘制事件。
        """
        painter = QPainter(self)
        background = QColor(get_content_background(self._resolved_theme(), mark=False))
        if self._overlay:
            gradient = QLinearGradient(0, 0, 0, self.height())
            # 上半部保留画面细节，临近底缘时才逐渐加深衬色。
            for index in range(9):
                stop = index / 8
                background.setAlpha(round(84 * stop**2.4))
                gradient.setColorAt(stop, background)
            painter.fillRect(event.rect(), gradient)
            self._paint_control_surfaces(painter, background)
        else:
            painter.fillRect(event.rect(), background)
        painter.end()

    def _paint_control_surfaces(self, painter: QPainter, background: QColor):
        """只给内置按钮和时间读数增加衬底，裁剪到各自的滚动区域。

        Args:
            painter: 控制条的绘图上下文。
            background: 当前主题的内容面颜色。
        """
        background.setAlpha(92)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(background)
        for viewport, controls in (
            (self.row.areas[0].viewport(), (self._play, self._time)),
            (self._right, self._right_buttons),
        ):
            painter.save()
            painter.setClipRect(
                viewport.rect().translated(viewport.mapTo(self, QPoint())),
                Qt.ClipOperation.IntersectClip,
            )
            for widget in controls:
                if widget is self._rate:
                    widget = self._rate_button
                if widget.isVisibleTo(self):
                    rect = QRectF(widget.rect().translated(widget.mapTo(self, QPoint())))
                    radius = 8 if widget is self._play and not self._picture_in_picture else 4
                    painter.drawRoundedRect(rect, radius, radius)
            painter.restore()
