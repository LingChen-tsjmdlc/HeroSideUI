"""将共享播放控件装配为音频播放器的界面。"""

from collections.abc import Sequence
from os import PathLike, fspath
from typing import Literal

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from ..._shared.media import MediaController
from ..button import Button
from ..image import Image
from ..popover import PopoverContent
from ..text import Text
from ._audio_slots import SlotRow, TimelineRow
from ._controls import MediaControls
from ._rolling_time import RollingTimeLabel
from ._volume_popover import VolumePopover

Cover = str | PathLike[str] | QPixmap | QImage | QWidget | None
EndTimeMode = Literal["duration", "remaining"]
POSITIONS = {
    row + "_" + side: (row, index)
    for row, sides in (
        ("header", ("left", "center", "right")),
        ("middle", ("left", "right")),
        ("controls", ("left", "center", "right")),
    )
    for index, side in enumerate(sides)
}


class AudioControls(MediaControls):
    """显示可追加内容的音频界面。"""

    def __init__(
        self,
        controller: MediaController,
        *,
        header_stretch: Sequence[float],
        controls_stretch: Sequence[float],
        visibility: dict[str, bool],
        cover_size: int,
        end_time_mode: EndTimeMode,
        theme: str,
        disable_animation: bool,
        parent: QWidget | None = None,
    ):
        """保存布局参数，再构建共享控件。

        Args:
            controller: 播放控制器。
            header_stretch: 顶部三段宽度权重。
            controls_stretch: 底部三段宽度权重。
            visibility: 内置控件显隐配置。
            cover_size: 图片封面的正方形尺寸。
            end_time_mode: 时间轴右侧显示总时长或剩余时间。
            theme: 主题模式。
            disable_animation: 是否禁用动画。
            parent: Qt 父控件。
        """
        self._header_weights, self._control_weights = header_stretch, controls_stretch
        self._visibility = visibility.copy()
        self._cover_size = cover_size
        self.end_time_mode = end_time_mode
        self._cover_value: Cover = None
        self._extras: dict[str, QWidget] = {}
        self._error = ""
        super().__init__(
            controller,
            show_volume=True,
            show_rate=True,
            theme=theme,
            disable_animation=disable_animation,
            parent=parent,
        )
        self._controller.error_occurred.connect(self._report_error)

    def _assemble(self, theme: str, disable_animation: bool):
        """装配顶部、时间轴和底部的内置控件与插槽。

        Args:
            theme: 子控件主题。
            disable_animation: 是否禁用浮层和按钮动画。
        """
        stack = QVBoxLayout(self)
        stack.setContentsMargins(0, 0, 0, 0)
        stack.setSpacing(12)
        self.header_row = SlotRow(self._header_weights, theme=theme, stack_left=True)
        self.controls_row = SlotRow(self._control_weights, theme=theme)
        self._title = Text(weight="bold", size="lg", selectable=False, theme=theme)
        self._description = Text(size="sm", transparency=0.72, selectable=False, theme=theme)
        self._metadata = QWidget()
        labels = QVBoxLayout(self._metadata)
        labels.setContentsMargins(0, 0, 0, 0)
        labels.setSpacing(2)
        labels.addWidget(self._title)
        labels.addWidget(self._description)
        self._cover_image = Image(
            width=self._cover_size,
            height=self._cover_size,
            radius="md",
            disable_animation=disable_animation,
        )
        self.header_row.add_builtin(0, self._metadata)
        self.header_row.add_builtin(2, self._cover_image)
        self._metadata.hide()
        self._cover_image.hide()
        stack.addWidget(self.header_row)

        self._timeline_box = QWidget()
        time_box = QVBoxLayout(self._timeline_box)
        time_box.setContentsMargins(0, 0, 0, 0)
        time_box.setSpacing(0)
        self._timeline.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        time_box.addWidget(self._timeline)
        self._info = QWidget()
        labels = QHBoxLayout(self._info)
        labels.setContentsMargins(2, 0, 2, 0)
        self._position_label = RollingTimeLabel(theme=theme, disable_animation=disable_animation)
        self._end_label = RollingTimeLabel(
            theme=theme, disable_animation=disable_animation, total=True
        )
        self._status.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        labels.addWidget(self._position_label)
        labels.addStretch(1)
        labels.addWidget(self._status)
        labels.addStretch(1)
        labels.addWidget(self._end_label)
        time_box.addWidget(self._info)
        self.middle_row = TimelineRow(self._timeline_box, theme=theme)
        stack.addWidget(self.middle_row)
        self._options_row = self._make_transport(theme, disable_animation)
        stack.addWidget(self.controls_row)
        self._refresh_visibility()

    def _make_transport(self, theme: str, disable_animation: bool) -> QWidget:
        """建立播放按钮组与音量浮层。

        Args:
            theme: 按钮与浮层主题。
            disable_animation: 是否禁用过渡。

        Returns:
            音量和倍速所在的右侧内置控件。
        """
        options = {
            "color": "default",
            "variant": "light",
            "icon_only": True,
            "theme": theme,
            "disable_animation": disable_animation,
        }
        self.previous = Button(icon="herosideui--skip-back", **options)
        self.next = Button(icon="herosideui--skip-forward", **options)
        self._transport = QWidget()
        layout = QHBoxLayout(self._transport)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        for widget, label in ((self.previous, "上一首"), (self.next, "下一首")):
            widget.setToolTip(label)
            widget.setAccessibleName(label)
            widget.setEnabled(False)
        for widget in (self.previous, self._play, self.next, self._mute):
            widget.set_icon_only_side(42)
        for widget in (self.previous, self._play, self.next):
            layout.addWidget(widget)
        self.controls_row.add_builtin(0, self._transport)

        row = QWidget()
        right = QHBoxLayout(row)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(4)
        right.addWidget(self._mute)
        self.controls_row.add_builtin(2, row)
        self._volume_popup = VolumePopover(
            self._mute,
            self._volume,
            self._rate,
            theme=theme,
            disable_animation=disable_animation,
            parent=self,
        )
        self._volume_panel = PopoverContent()
        panel = self._volume_panel.layout()
        panel.setSpacing(3)
        self._volume.setFixedWidth(204)
        panel.addWidget(self._volume)
        panel.addWidget(self._rate)
        self._volume.installEventFilter(self._volume_popup)
        self._rate.trigger_widget().installEventFilter(self._volume_popup)
        self._volume_popup.set_content(self._volume_panel)
        self._rate.closed.connect(self._volume_popup._maybe_dismiss)
        return row

    def reset_feedback(self):
        """切源时清除旧媒体的错误提示。"""
        self._error = ""
        self._status.setToolTip("")
        self._refresh_media()

    def _report_error(self, error, message: str):
        """显示媒体读取错误。

        Args:
            error: Qt 媒体错误类型。
            message: 后端返回的具体信息。
        """
        self._error = message or "无法播放"
        self._status.setToolTip(self._error)
        self._refresh_media()

    def _display_position(self, position: int, *, animated: bool = True):
        """更新时间轴两侧的时间显示。

        Args:
            position: 毫秒表示的当前显示位置。
            animated: 是否滚动到新的读数。
        """
        self._position_label.set_time(position, animated=animated, scrubbing=self._scrubbing)
        self._display_end_time(position, animated=animated)

    def _display_end_time(self, position: int, *, animated: bool):
        """按配置显示总时长或当前预览位置的剩余时间。

        Args:
            position: 正在显示的位置，单位为毫秒。
            animated: 是否滚动到新的读数。
        """
        duration = self._controller.duration()
        remaining = self.end_time_mode == "remaining"
        value = duration - position if remaining else duration
        self._end_label.set_time(
            value if duration > 0 else None,
            animated=animated,
            scrubbing=self._scrubbing,
            remaining=remaining,
        )

    def set_end_time_mode(self, mode: EndTimeMode):
        """切换右侧读数，并按当前播放或拖动位置立即更新。

        Args:
            mode: 总时长或剩余时间。
        """
        if mode == self.end_time_mode:
            return
        self.end_time_mode = mode
        position = round(self._timeline.value()) if self._scrubbing else self._controller.position()
        self._display_end_time(position, animated=False)

    def _cancel_scrub(self):
        """取消拖动时直接同步后台时间，丢弃未完成的预览动画。"""
        self._display_position(self._controller.position(), animated=False)
        super()._cancel_scrub()

    def _source_changed(self):
        """切换音频时同步新时间，清除旧音频尚未完成的滚动。"""
        self._display_position(self._controller.position(), animated=False)
        super()._source_changed()

    def _refresh_media(self):
        """同步播放能力、缓冲提示及时间轴可见性。"""
        super()._refresh_media()
        busy = self._controller.is_loading()
        self._status.setText("无法播放" if self._error else "正在加载…")
        self._status.setVisible(busy or bool(self._error))
        self._refresh_timeline()

    def _refresh_timeline(self):
        """为未知时长和只读进度选择恰当的显示状态。"""
        controller = self._controller
        has_track = (
            controller.duration() > 0 or controller.is_loading() or not controller.can_play()
        )
        self._timeline.setVisible(self._visibility["progress"] and has_track)
        self._position_label.setVisible(self._visibility["time"])
        self._end_label.setVisible(self._visibility["time"])
        self._info.setVisible(self._visibility["time"] or not self._status.isHidden())
        self._timeline_box.setVisible(not (self._timeline.isHidden() and self._info.isHidden()))
        self.middle_row.setVisible(
            not self._timeline_box.isHidden()
            or "middle_left" in self._extras
            or "middle_right" in self._extras
        )

    def _refresh_visibility(self):
        """仅按显隐参数更新内置控件，并保留追加内容。"""
        visible = self._visibility
        self._play.setVisible(visible["play"])
        self.previous.setVisible(visible["previous"])
        self.next.setVisible(visible["next"])
        transport = any(visible[name] for name in ("play", "previous", "next"))
        self._transport.setVisible(transport)
        self._mute.setVisible(visible["volume"])
        if not visible["volume"]:
            self._volume_popup.close()
        if visible["rate"]:
            target = self._volume_panel if visible["volume"] else self._options_row
            if self._rate.parentWidget() is not target:
                self._rate.close()
                target.layout().addWidget(self._rate)
        self._rate.setVisible(visible["rate"])
        self._options_row.setVisible(visible["volume"] or visible["rate"])
        self._title.setVisible(visible["title"] and bool(self._title.text()))
        self._description.setVisible(visible["description"] and bool(self._description.text()))
        self._metadata.setVisible(not (self._title.isHidden() and self._description.isHidden()))
        show_cover = visible["cover"] and self._cover_value is not None
        if isinstance(self._cover_value, QWidget):
            self._cover_value.setVisible(show_cover)
        self._cover_image.setVisible(show_cover and not isinstance(self._cover_value, QWidget))
        self.header_row.setVisible(
            not self._metadata.isHidden()
            or show_cover
            or any(name.startswith("header_") for name in self._extras)
        )
        self.controls_row.setVisible(
            transport
            or visible["volume"]
            or visible["rate"]
            or any(name.startswith("controls_") for name in self._extras)
        )
        self._refresh_timeline()

    def set_visible_control(self, name: str, visible: bool):
        """调整指定内置控件的显隐。

        Args:
            name: 控件名称。
            visible: 是否显示。

        Raises:
            ValueError: 未知控件名称。
        """
        if name not in self._visibility:
            raise ValueError(f"未知音频控件：{name}")
        self._visibility[name] = bool(visible)
        self._refresh_visibility()

    def set_slot(self, name: str, widget: QWidget | None):
        """给指定位置追加一个自定义控件。

        Args:
            name: 顶部、中部或底部的插槽名。
            widget: 自定义控件，None 移除旧控件。

        Raises:
            ValueError: 插槽名无效或控件已经用于另一位置。
        """
        if name not in POSITIONS:
            raise ValueError(f"未知音频插槽：{name}")
        previous = self._extras.get(name)
        if widget is previous:
            return
        if widget is not None and (widget is self._cover_value or widget in self._extras.values()):
            raise ValueError("同一个控件只能装配到一个位置")
        row, index = POSITIONS[name]
        rows = {"header": self.header_row, "middle": self.middle_row, "controls": self.controls_row}
        rows[row].set_extra(index, widget, previous)
        if widget is None:
            self._extras.pop(name, None)
        else:
            self._extras[name] = widget
        self._refresh_visibility()

    def set_metadata(self, title: str | None, description: str | None, cover: Cover):
        """一起更新标题、描述与封面。

        Args:
            title: 可选标题。
            description: 可选描述。
            cover: 图片来源、自定义 QWidget 或 None。

        Raises:
            ValueError: 封面控件已经用于其他插槽。
        """
        if isinstance(cover, QWidget) and cover in self._extras.values():
            raise ValueError("封面控件已经装配到另一个插槽")
        if cover is not self._cover_value:
            if isinstance(self._cover_value, QWidget):
                area = self.header_row.areas[2]
                area.layout().removeWidget(self._cover_value)
                self._cover_value.hide()
                self._cover_value.setParent(None)
            self._cover_value = cover
            if isinstance(cover, QWidget):
                self.header_row.add_builtin(2, cover)
                cover.show()
            else:
                self._cover_image.set_src(fspath(cover) if isinstance(cover, PathLike) else cover)
        self._title.setText(title or "")
        self._description.setText(description or "")
        self._refresh_visibility()
