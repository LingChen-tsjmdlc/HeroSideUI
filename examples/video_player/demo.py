"""演示视频播放、可选按钮和左中右插槽。"""

import sys
from functools import partial
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)

from hero_side_ui import (
    Button,
    Dropdown,
    HeroSideUIProvider,
    PopoverContent,
    Select,
    Switch,
    Text,
    Title,
    VideoPlayer,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _base import DemoBase

_SAMPLE = Path(__file__).with_name("assets") / "mountain-sunrise.mkv"


class VideoPlayerDemo(DemoBase):
    """播放内置的带字幕片段或调用方选择的本地文件。"""

    component_name = "VideoPlayer 视频播放器"

    def __init__(self):
        """建立演示窗口并给影片分配初始显示空间。"""
        super().__init__()
        self.resize(880, 720)

    def build_content(self, layout: QVBoxLayout, labels_bag: list):
        """装配播放器和独立的展示开关。

        Args:
            layout: 页面布局。
            labels_bag: DemoBase 保留的兼容参数。
        """
        header = QHBoxLayout()
        header.addWidget(Title("视频预览", level=3), 1)
        reload = Button("载入示例", size="sm", variant="flat", color="default")
        reload.clicked.connect(self._open_sample)
        header.addWidget(reload)
        open_file = Button("打开本地视频", size="sm", variant="flat", color="default")
        open_file.clicked.connect(self._open_file)
        header.addWidget(open_file)
        layout.addLayout(header)

        self.player = VideoPlayer(volume=0.65)
        layout.addWidget(self.player, 1)
        self._source_label = Text(size="sm", selectable=False)
        layout.addWidget(self._source_label)
        self.player.error_occurred.connect(self._show_error)

        display_options = QGridLayout()
        for index, (name, label) in enumerate(
            (
                ("subtitles", "字幕"),
                ("settings", "设置"),
                ("picture_in_picture", "画中画"),
                ("software_fullscreen", "软件全屏"),
            )
        ):
            switch = Switch(label, size="sm")
            switch.toggled.connect(partial(self.player.set_control_visible, name))
            display_options.addWidget(switch, 0, index)
        docked = Switch("下方固定", size="sm")
        docked.toggled.connect(
            lambda value: self.player.set_controls_placement("docked" if value else "overlay")
        )
        display_options.addWidget(docked, 1, 0)
        automatic = Switch("离开时隐藏浮层", size="sm", is_selected=True)
        automatic.toggled.connect(self.player.set_auto_hide)
        display_options.addWidget(automatic, 1, 1)
        remaining = Switch("显示剩余时间", size="sm")
        remaining.toggled.connect(
            lambda value: self.player.set_end_time_mode("remaining" if value else "duration")
        )
        display_options.addWidget(remaining, 1, 2)
        custom_settings = Switch("自定义设置内容", size="sm")
        custom_settings.toggled.connect(self._set_custom_settings)
        display_options.addWidget(custom_settings, 1, 3)
        layout.addLayout(display_options)

        blur = Select(
            label="浮层模糊",
            items=[("0", "关闭"), ("12", "12 px"), ("20", "20 px"), ("32", "32 px")],
            default_selected_keys=[f"{self.player.overlay_blur_radius():g}"],
            disallow_empty_selection=True,
            size="sm",
        )
        blur.selection_changed.connect(lambda key: self.player.set_overlay_blur_radius(float(key)))
        display_options.addWidget(blur, 2, 0, 1, 2)

        corners = Select(
            label="画面圆角",
            items=[("none", "直角"), ("sm", "小"), ("md", "中"), ("lg", "大")],
            default_selected_keys=[self.player.radius()],
            disallow_empty_selection=True,
            size="sm",
        )
        corners.selection_changed.connect(self.player.set_radius)
        display_options.addWidget(corners, 2, 2, 1, 2)

        layout.addWidget(Title("自定义插槽", level=4))
        slots = QHBoxLayout()
        restart = Button("回到开头", size="sm", variant="flat", color="default")
        restart.clicked.connect(lambda: self.player.seek(0))
        chapters = Dropdown(
            trigger=Button("章节", size="sm", variant="flat", color="default"),
            placement="top",
            size="sm",
            items=[("0", "晨雾"), ("5000", "山脊"), ("10000", "日光")],
        )
        chapters.action.connect(lambda key: self.player.seek(int(key)))
        loop = Button("循环", size="sm", variant="flat", color="default")
        loop.setCheckable(True)
        loop.toggled.connect(self.player.set_loop)
        self.player.loop_changed.connect(loop.setChecked)
        for name, label, widget in (
            ("controls_left", "左侧 · 回到开头", restart),
            ("controls_center", "中间 · 章节", chapters),
            ("controls_right", "右侧 · 循环", loop),
        ):
            switch = Switch(label, size="sm")
            switch.toggled.connect(partial(self._set_example_slot, name, widget))
            slots.addWidget(switch)
        slots.addStretch()
        layout.addLayout(slots)
        self._add_picture_in_picture_example(layout)
        self._open_sample()

    def _add_picture_in_picture_example(self, layout: QVBoxLayout):
        """演示最小化主窗口和独立配置小窗。

        Args:
            layout: 页面布局。
        """
        actions = QHBoxLayout()
        actions.addWidget(Title("画中画", level=4))
        actions.addWidget(Text("鼠标移入小窗显示控制条", size="sm", selectable=False), 1)
        button_options = {"size": "sm", "variant": "flat", "color": "default"}
        pip = Button("打开画中画", **button_options)
        pip.clicked.connect(
            lambda: self.player.set_picture_in_picture(not self.player.is_picture_in_picture())
        )
        self.player.picture_in_picture_changed.connect(
            lambda opened: pip.setText("关闭画中画" if opened else "打开画中画")
        )
        minimize = Button("最小化主窗口", **button_options)
        minimize.clicked.connect(self.showMinimized)
        actions.addWidget(pip)
        actions.addWidget(minimize)
        layout.addLayout(actions)

        options = QHBoxLayout()
        for name, label in (
            ("play", "播放"),
            ("time", "时间"),
            ("progress", "进度条"),
            ("volume", "音量"),
        ):
            switch = Switch(label, size="sm", is_selected=True)
            switch.toggled.connect(partial(self.player.set_pip_control_visible, name))
            options.addWidget(switch)
        restart = Button("片头", **button_options)
        restart.clicked.connect(lambda: self.player.seek(0))
        chapter = Button("看日出", **button_options)
        chapter.clicked.connect(lambda: self.player.seek(10_000))
        loop = Button("循环", **button_options)
        loop.setCheckable(True)
        loop.toggled.connect(self.player.set_loop)
        self.player.loop_changed.connect(loop.setChecked)
        slots = Switch("左中右自定义插槽", size="sm")
        for name, widget in (
            ("controls_left", restart),
            ("controls_center", chapter),
            ("controls_right", loop),
        ):
            slots.toggled.connect(partial(self._set_pip_example_slot, name, widget))
        options.addWidget(slots)
        options.addStretch()
        layout.addLayout(options)

    def _set_pip_example_slot(self, name: str, widget: QWidget, enabled: bool):
        """按开关设置小窗的追加控件。

        Args:
            name: 画中画插槽名称。
            widget: 要添加的控件。
            enabled: 是否挂载。
        """
        self.player.set_pip_slot(name, widget if enabled else None)

    def _set_example_slot(self, name, widget, enabled: bool):
        """按开关挂载或摘出追加控件。

        Args:
            name: 左、中、右分区的接口名。
            widget: 要挂载的示例控件。
            enabled: 是否加入分区。
        """
        if not enabled and isinstance(widget, Dropdown):
            widget.close()
        self.player.set_slot(name, widget if enabled else None)

    def _set_custom_settings(self, enabled: bool):
        """用一个开关和下拉菜单演示设置插槽。

        Args:
            enabled: 是否用 Demo 内容替换默认设置。
        """
        if not enabled:
            self.player.set_settings_content(None)
            return
        content = PopoverContent()
        muted = Switch("静音", size="sm", color="default", is_selected=self.player.is_muted())
        muted.toggled.connect(self.player.set_muted)
        self.player.muted_changed.connect(muted.set_is_selected)
        times = Dropdown(
            trigger=Button("时间显示", size="sm", variant="flat", color="default"),
            size="sm",
            placement="bottom-end",
            selection_mode="single",
            selected_keys=[self.player.end_time_mode()],
            items=[("duration", "总时长"), ("remaining", "剩余时间")],
            disallow_empty_selection=True,
        )
        times.selection_changed.connect(self.player.set_end_time_mode)
        content.layout().addWidget(muted)
        content.layout().addWidget(times)
        self.player.set_settings_content(content)

    def _open_sample(self):
        """恢复自带的字幕示例影片。"""
        self._source_label.setText("山间日出")
        self.player.set_source(_SAMPLE, poster=_SAMPLE.with_suffix(".jpg"))

    def _open_file(self):
        """载入用户选择的视频文件。"""
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "打开视频",
            "",
            "视频 (*.mp4 *.mkv *.webm *.mov *.avi);;所有文件 (*)",
        )
        if filename:
            path = Path(filename)
            self._source_label.setText(path.name)
            self.player.set_source(path)

    def _show_error(self, error, message: str):
        """显示后端错误文字。

        Args:
            error: Qt 媒体错误。
            message: 后端提供的错误说明。
        """
        self._source_label.setText(message or error.name)

    def closeEvent(self, event):
        """释放演示所用媒体和窗口。

        Args:
            event: Qt 关闭事件。
        """
        self.player.set_source(None)
        super().closeEvent(event)


def main() -> int:
    """启动视频播放器演示。

    Returns:
        Qt 事件循环退出码。
    """
    app = QApplication(sys.argv)
    HeroSideUIProvider.setup(app)
    demo = VideoPlayerDemo()
    demo.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
