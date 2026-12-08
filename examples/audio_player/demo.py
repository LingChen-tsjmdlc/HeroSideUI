"""展示语音导览、追加插槽与语音附件。"""

import sys
from functools import partial
from pathlib import Path

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QFileDialog, QGridLayout, QHBoxLayout, QVBoxLayout

from hero_side_ui import (
    AudioPlayer,
    AudioTrack,
    Button,
    Dropdown,
    HeroSideUIProvider,
    Select,
    Switch,
    Text,
    Title,
)
from hero_side_ui.components.media_player._play_pause_button import PlayPauseButton

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _base import DemoBase

_ASSETS = Path(__file__).with_name("assets")
_VOLUME_HINT = "悬停扬声器调整音量。"
_STATIONS = (
    ("高山湖畔", "环湖步道语音导览", (0, 0)),
    ("山间观景台", "高山湖区语音导览", (1, 0)),
    ("海岸步道", "临海步道语音导览", (1, 1)),
)


class AudioPlayerDemo(DemoBase):
    """使用同一个播放器切换导览站点和本地音频。"""

    component_name = "AudioPlayer 音频播放器"

    def __init__(self):
        """建立导览并预载第二个站点。"""
        super().__init__()
        self.resize(710, 690)

    def build_content(self, layout: QVBoxLayout, labels_bag: list):
        """添加导览卡片、插槽开关和语音附件。

        Args:
            layout: 演示页面的内容布局。
            labels_bag: DemoBase 保留的兼容参数。
        """
        layout.setSpacing(12)
        actions = QHBoxLayout()
        actions.addWidget(Title("语音导览", level=3), 1)
        auto_advance = Switch("自动续播", size="sm", is_selected=True)
        repeat_playlist = Switch("列表循环", size="sm")
        remaining = Switch("显示剩余时间", size="sm")
        actions.addWidget(auto_advance)
        actions.addWidget(repeat_playlist)
        actions.addWidget(remaining)
        local_file = Button("添加本地音频", size="sm", variant="bordered", color="default")
        local_file.clicked.connect(self._open_file)
        actions.addWidget(local_file)
        layout.addLayout(actions)

        self._counter = Text(size="sm", transparency=0.7, selectable=False)
        self._station_select = Select(
            items=[],
            placeholder="选择音频",
            size="sm",
            disallow_empty_selection=True,
        )
        self._station_select.setFixedWidth(122)
        self._station_select.selection_changed.connect(self._select_station)
        cover_toggle = Button(
            icon="heroicons--eye-solid", icon_only=True, size="sm", variant="light", color="default"
        )
        cover_toggle.setCheckable(True)
        cover_toggle.setChecked(True)
        cover_toggle.setToolTip("显示或隐藏封面")
        cover_toggle.setAccessibleName("显示封面")
        mini_play = PlayPauseButton(icon_size=14)
        mini_play.set_icon_only_side(28)
        self._playlist = Dropdown(
            trigger=Button("播放列表", size="sm", variant="faded", color="default"),
            items=[],
            placement="bottom-end",
            size="sm",
            variant="faded",
            selection_mode="single",
            disallow_empty_selection=True,
        )
        self._playlist.selection_changed.connect(self._select_station)
        restart = Button("重播", size="sm", variant="light", color="default")
        restart.setToolTip("回到开头")
        restart.setAccessibleName("回到开头")
        repeat = Switch("单段循环", size="sm")
        rate = Button("倍速", size="sm", variant="light", color="default")
        rate.setCheckable(True)

        self._slot_widgets = {
            "header_left": ("顶部左侧 · 站点编号", self._counter),
            "header_center": ("顶部中间 · 站点选择", self._station_select),
            "header_right": ("顶部右侧 · 封面显隐", cover_toggle),
            "middle_left": ("中部左侧 · 小号播放按钮", mini_play),
            "middle_right": ("中部右侧 · 播放列表", self._playlist),
            "controls_left": ("底部左侧 · 重播", restart),
            "controls_center": ("底部中间 · 单段循环", repeat),
            "controls_right": ("底部右侧 · 倍速", rate),
        }
        self.player = AudioPlayer(width=520, volume=0.65)
        auto_advance.toggled.connect(self.player.set_auto_advance)
        repeat_playlist.toggled.connect(self.player.set_repeat_playlist)
        remaining.toggled.connect(
            lambda enabled: self.player.set_end_time_mode("remaining" if enabled else "duration")
        )
        self.player.playlist_changed.connect(self._update_playlist)
        self.player.current_track_changed.connect(self._update_current_track)
        self.player.error_occurred.connect(self._show_error)
        mini_play.clicked.connect(self.player.toggle_playback)
        self.player.playback_state_changed.connect(
            lambda _: mini_play.set_playing(self.player.is_playing())
        )
        cover_toggle.toggled.connect(self._show_cover)
        restart.clicked.connect(self._restart)
        repeat.toggled.connect(self.player.set_loop)
        rate.toggled.connect(self._show_rate)
        self._feedback = Text(_VOLUME_HINT, size="sm")
        self.player.set_playlist(self._guide_tracks(), start_key="guide-1")
        layout.addWidget(self.player, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self._feedback)
        layout.addWidget(Title("自定义插槽", level=3))
        switches = QGridLayout()
        for name, (label, _) in self._slot_widgets.items():
            section, side = name.split("_")
            row = ("header", "middle", "controls").index(section)
            column = ("left", "center", "right").index(side)
            switch = Switch(label, size="sm")
            switch.toggled.connect(partial(self._toggle_example_slot, name))
            switches.addWidget(switch, row, column)
            switches.setColumnStretch(column, 1)
        layout.addLayout(switches)
        layout.addSpacing(12)
        layout.addWidget(Title("语音附件", level=3))
        self.attachment = AudioPlayer(
            _ASSETS / "guide-0.ogg",
            show_previous=False,
            show_next=False,
            show_volume=False,
            volume=0.65,
            width=520,
        )
        layout.addWidget(self.attachment, alignment=Qt.AlignmentFlag.AlignHCenter)

    def _toggle_example_slot(self, name: str, enabled: bool):
        """挂载或移除指定插槽的示例控件。

        Args:
            name: 目标插槽名称。
            enabled: 是否显示该插槽。
        """
        widget = self._slot_widgets[name][1]
        if not enabled and isinstance(widget, (Select, Dropdown)):
            widget.close()
        self.player.set_slot(name, widget if enabled else None)

    def _guide_tracks(self) -> tuple[AudioTrack, ...]:
        """读取离线导览的曲目与封面。

        Returns:
            按导览顺序排列的曲目。
        """
        sheet = QPixmap(str(Path(__file__).resolve().parents[1] / "carousel" / "gallery.jpg"))
        width, height = sheet.width() // 2, sheet.height() // 2
        return tuple(
            AudioTrack(
                key=f"guide-{index}",
                source=_ASSETS / f"guide-{index}.ogg",
                title=title,
                description=description,
                cover=sheet.copy(x * width, y * height, width, height),
            )
            for index, (title, description, (x, y)) in enumerate(_STATIONS)
        )

    def _select_station(self, key: str | None):
        """用菜单选中的键切换曲目。

        Args:
            key: 选择的曲目键。
        """
        if key is not None:
            self.player.select_track(key)

    def _update_playlist(self, tracks: tuple[AudioTrack, ...]):
        """把当前的曲目顺序同步给两个菜单。

        Args:
            tracks: 播放器提供的有序曲目。
        """
        items = [{"key": track.key, "label": track.title or track.key} for track in tracks]
        for menu in (self._station_select, self._playlist):
            with QSignalBlocker(menu):
                menu.set_items(items)
        self._update_current_track(self.player.current_track())

    def _update_current_track(self, track: AudioTrack | None):
        """同步当前曲目、列表位置与菜单选中状态。

        Args:
            track: 当前曲目。None 表示没有选中曲目。
        """
        index = self.player.current_track_index()
        self._counter.setText(
            f"曲目 {index + 1} / {len(self.player.playlist())}" if index is not None else ""
        )
        key = track.key if track is not None else None
        with QSignalBlocker(self._station_select):
            self._station_select.set_disallow_empty_selection(key is not None)
            self._station_select.set_selected_key(key)
        with QSignalBlocker(self._playlist):
            self._playlist.set_selected_key(key)
        self._feedback.setText(_VOLUME_HINT)

    def _restart(self):
        """将当前音频定位到起点。"""
        self.player.seek(0)

    def _show_cover(self, visible: bool):
        """更新内置封面的显隐。

        Args:
            visible: 是否显示封面。
        """
        self.player.set_control_visible("cover", visible)

    def _show_rate(self, visible: bool):
        """更新音量浮层中的倍速控件。

        Args:
            visible: 是否显示倍速。
        """
        self.player.set_control_visible("rate", visible)

    def _open_file(self):
        """把选中的本地音频追加到列表，并切到第一首。"""
        filenames, _ = QFileDialog.getOpenFileNames(
            self, "添加音频", "", "音频 (*.wav *.mp3 *.m4a *.aac *.ogg *.flac);;所有文件 (*)"
        )
        if not filenames:
            return
        paths = [Path(filename).resolve() for filename in filenames]
        tracks = {track.key: track for track in self.player.playlist()}
        for path in paths:
            key = path.as_uri()
            tracks.setdefault(key, AudioTrack(key, path, title=path.stem))
        self.player.set_playlist(tracks.values(), start_key=paths[0].as_uri())

    def _show_error(self, error, message: str):
        """显示后端返回的错误详情。

        Args:
            error: Qt 媒体错误。
            message: 后端提供的原因。
        """
        self._feedback.setText(message or f"无法播放（{error.name}）")

    def closeEvent(self, event):
        """关闭示例时释放播放会话。

        Args:
            event: Qt 窗口关闭事件。
        """
        self.player.set_source(None)
        self.attachment.set_source(None)
        super().closeEvent(event)


def main() -> int:
    """启动 AudioPlayer 演示。

    Returns:
        Qt 事件循环的退出码。
    """
    app = QApplication(sys.argv)
    HeroSideUIProvider.setup(app)
    demo = AudioPlayerDemo()
    demo.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
