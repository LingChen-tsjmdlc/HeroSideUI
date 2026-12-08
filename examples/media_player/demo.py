"""在同一个示例中展示播放控制条和弹性滑块。"""

import math
import struct
import sys
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtWidgets import QApplication, QFileDialog, QHBoxLayout, QVBoxLayout, QWidget

from hero_side_ui import Button, HeroSideUIProvider, Text
from hero_side_ui._shared.sliders.elastic_slider import ElasticSlider
from hero_side_ui.components.media_player import MediaController, MediaControls

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _base import DemoBase


def _write_sample(path: Path):
    """生成演示用的短音频。

    Args:
        path: WAV 文件的保存路径。
    """
    sample_rate = 16_000
    notes = (261.63, 329.63, 392.0, 523.25, 440.0, 392.0, 329.63, 261.63)
    samples = bytearray()
    for frequency in notes:
        for frame in range(sample_rate):
            time = frame / sample_rate
            envelope = min(1, time * 25, (1 - time) * 5)
            sample = round(4000 * envelope * math.sin(math.tau * frequency * time))
            samples.extend(struct.pack("<h", sample))
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
        audio.writeframes(samples)


class MediaControlsDemo(DemoBase):
    """演示本地音频和滑块的多种配置。"""

    component_name = "共享播放控制条"

    def __init__(self, sample: Path):
        """建立示例并预载自动生成的音频。

        Args:
            sample: 可立即播放的 WAV 文件路径。
        """
        self._sample = sample
        super().__init__()
        self.resize(720, 460)
        self._load(sample)

    def build_content(self, layout: QVBoxLayout, labels_bag: list):
        """把播放控制条与弹性滑块样例放入同一窗口。

        Args:
            layout: Demo 内容布局。
            labels_bag: DemoBase 保留的兼容参数。
        """
        self._controller = MediaController(self)
        self._controller.set_volume(0.55)
        self._controller.error_occurred.connect(self._show_error)
        self._source_label = Text(selectable=False)
        controls = MediaControls(self._controller)
        open_file = Button("打开音频", color="default", variant="bordered", size="sm")
        open_file.clicked.connect(self._open_file)
        reset = Button("示例音频", color="default", variant="flat", size="sm")
        reset.clicked.connect(self._reset_sample)
        actions = QHBoxLayout()
        actions.addWidget(self._source_label, 1)
        actions.addWidget(open_file)
        actions.addWidget(reset)
        layout.addLayout(actions)
        layout.addWidget(controls)
        layout.addSpacing(20)

        panel = QWidget()
        samples = QHBoxLayout(panel)
        samples.setContentsMargins(0, 0, 0, 0)
        values = QVBoxLayout()
        result = Text("当前 50%   已提交 50%", selectable=False, size="sm")
        committed = 50

        def update_result(value: float):
            """显示交互中的实时百分比。

            Args:
                value: 可实时变化的音量示例值。
            """
            result.setText(f"当前 {value:.0f}%   已提交 {committed:.0f}%")

        def commit_result(value: float):
            """记录完成一次交互时的百分比。

            Args:
                value: 用户提交的音量示例值。
            """
            nonlocal committed
            committed = value
            update_result(value)

        basic = ElasticSlider(
            step=1, enable_wheel=True, value_formatter=lambda value: f"{value:.0f}%"
        )
        basic.value_changed.connect(update_result)
        basic.change_end.connect(commit_result)
        values.addWidget(Text("越界拉伸与松手回弹", weight="bold", selectable=False))
        values.addWidget(basic)
        values.addWidget(result)
        values.addSpacing(12)
        values.addWidget(Text("起点居中、轨道内数值", weight="bold", selectable=False))
        values.addWidget(
            ElasticSlider(
                -20,
                min_value=-100,
                max_value=100,
                step=10,
                fill_from=0,
                thumb=True,
                ticks=True,
                icon_placement="inside",
                value_position="inside",
                thickness=24,
                active_thickness=30,
                jump_to_click=False,
                start_content=None,
                end_content=None,
                accessible_name="居中起点滑块",
            )
        )
        samples.addLayout(values, 1)
        vertical = ElasticSlider(
            75,
            orientation="vertical",
            thumb=True,
            value_position="bubble",
            step=5,
            ticks=True,
            range_color="#006FEE",
            enable_wheel=True,
            start_content=None,
            end_content=None,
            accessible_name="纵向滑块",
        )
        vertical.setMinimumHeight(215)
        samples.addWidget(vertical)
        layout.addWidget(panel)

    def _load(self, path: Path):
        """更新文件名并将本地文件传给共享控制器。

        Args:
            path: 要打开的音频文件路径。
        """
        self._source_label.setText(path.name)
        self._controller.set_source(path)

    def _open_file(self):
        """让用户从本地选择音频。"""
        path, _ = QFileDialog.getOpenFileName(
            self, "打开音频", "", "音频 (*.wav *.mp3 *.m4a *.aac *.ogg *.flac);;所有文件 (*)"
        )
        if path:
            self._load(Path(path))

    def _reset_sample(self):
        """切换回示例音频。"""
        self._load(self._sample)

    def _show_error(self, error, message: str):
        """把解码或文件读取错误反馈给用户。

        Args:
            error: Qt 错误类型。
            message: 后端返回的错误说明。
        """
        self._source_label.setText(message or f"无法打开音频（{error.name}）")

    def closeEvent(self, event):
        """关闭窗口前释放占用的音频文件。

        Args:
            event: Qt 窗口关闭事件。
        """
        self._controller.set_source(None)
        super().closeEvent(event)


def main():
    """启动可交互的本地演示。

    Returns:
        Qt 事件循环的退出码。
    """
    app = QApplication(sys.argv)
    HeroSideUIProvider.setup(app)
    with TemporaryDirectory(prefix="herosideui-media-") as directory:
        sample = Path(directory) / "示例音频.wav"
        _write_sample(sample)
        window = MediaControlsDemo(sample)
        window.show()
        return app.exec()


if __name__ == "__main__":
    sys.exit(main())
