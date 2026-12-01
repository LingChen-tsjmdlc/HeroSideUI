"""演示颜色选择器、色板和真实屏幕取色。"""

from __future__ import annotations

import sys

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtWidgets import QApplication, QHBoxLayout, QVBoxLayout, QWidget

from hero_side_ui import (
    Body,
    Button,
    ColorPalette,
    ColorPicker,
    ColorValue,
    HeroSideUIProvider,
    ScreenColorPicker,
    Subtitle,
    Text,
    ThemeSwitcher,
    Title,
    Window,
)

_DEMO_COLORS = (
    "006FEE",
    "7828C8",
    "18A860",
    "EFB805",
    "C50F1F",
    "3C9BC5",
    "71717A",
    "143771",
    "70A94F",
    "F22236",
    "FFAA08",
    "08B4D1",
    "C936A5",
    "7A5946",
    "A4CA38",
    "5878DB",
)
_DEMO_THEME_COLUMNS = tuple((f"#{rgb}", f"#80{rgb}", f"#40{rgb}") for rgb in _DEMO_COLORS)
_DEMO_STANDARD_COLORS = tuple(f"#{rgb}" for rgb in _DEMO_COLORS)


class ColorDemo(Window):
    """用同一个文字与背景预览对比三个组件。"""

    def __init__(self, *, disable_animation: bool = False):
        """装配 Windows 或其他桌面平台的颜色设置示例。

        Args:
            disable_animation: 是否关闭弹层动画。
        """
        super().__init__(width=930, height=760, min_width=650, min_height=530)
        self.setWindowTitle("颜色选择")
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 22, 28, 24)
        layout.setSpacing(15)

        heading = QHBoxLayout()
        heading.addWidget(Title("颜色选择"))
        heading.addStretch()
        heading.addWidget(ThemeSwitcher(size="sm"))
        layout.addLayout(heading)

        layout.addWidget(Subtitle("文字颜色"))
        triggers = QHBoxLayout()
        self.palette = ColorPalette(
            show_trigger=False,
            scroll_columns=4,
            show_theme_colors=False,
            show_automatic=False,
            show_more_colors=False,
            disable_animation=disable_animation,
            parent=root,
        )
        self.palette_trigger = Button(
            "标准色板", color="default", variant="flat", disable_animation=disable_animation
        )
        self.palette_trigger.clicked.connect(lambda: self.palette.open(near=self.palette_trigger))
        self.picker = ColorPicker(
            presentation="popover",
            show_alpha=True,
            professional=False,
            disable_animation=disable_animation,
        )
        self.default_screen_picker = ScreenColorPicker()
        self.screen_picker = ScreenColorPicker(
            show_trigger=False, live=True, color_format="rgb", copy=True, parent=root
        )
        self.screen_trigger = Button(
            "实时 RGB 取色并复制",
            color="default",
            variant="flat",
            disable_animation=disable_animation,
        )
        self.screen_trigger.clicked.connect(self.screen_picker.start)
        for widget in (
            self.palette_trigger,
            Text("弹层选色", selectable=False),
            self.picker,
            Text("静态取色", selectable=False),
            self.default_screen_picker,
            self.screen_trigger,
        ):
            triggers.addWidget(widget)
        triggers.addStretch()
        layout.addLayout(triggers)

        layout.addWidget(Subtitle("预设色板"))
        layout.addWidget(
            Text(
                "滚动鼠标或点击标题旁的箭头来浏览。自定义色板演示同步滚动和半透明色。",
                size="sm",
                selectable=False,
            )
        )
        palette_sizes = QHBoxLayout()
        self.palette_sizes = []
        for size in ("sm", "md", "lg"):
            sample = QVBoxLayout()
            sample.addWidget(Text(size, size="sm", selectable=False))
            palette = ColorPalette(
                size=size,
                disable_animation=disable_animation,
            )
            self.palette_sizes.append(palette)
            sample.addWidget(palette)
            palette_sizes.addLayout(sample)
            palette_sizes.setAlignment(sample, Qt.AlignmentFlag.AlignTop)
        custom_sample = QVBoxLayout()
        custom_sample.addWidget(Text("自定义", size="sm", selectable=False))
        self.custom_palette = ColorPalette(
            theme_colors=_DEMO_THEME_COLUMNS,
            standard_colors=_DEMO_STANDARD_COLORS,
            sync_scroll=True,
            disable_animation=disable_animation,
        )
        custom_sample.addWidget(self.custom_palette)
        palette_sizes.addLayout(custom_sample)
        palette_sizes.setAlignment(custom_sample, Qt.AlignmentFlag.AlignTop)
        palette_sizes.addStretch()
        layout.addLayout(palette_sizes)

        layout.addWidget(Subtitle("背景颜色"))
        self.window_picker = ColorPicker(
            "#F4F4F5",
            title="选择背景颜色",
            show_alpha=True,
            professional=True,
            disable_animation=disable_animation,
        )
        self.background_picker = ColorPicker(
            "#F4F4F5",
            title="选择背景颜色",
            show_trigger=False,
            show_alpha=True,
            professional=True,
            disable_animation=disable_animation,
            parent=root,
        )
        self.background_trigger = Button(
            "自定义窗口按钮", color="default", variant="flat", disable_animation=disable_animation
        )
        self.background_trigger.clicked.connect(
            lambda: self.background_picker.open(near=self.background_trigger)
        )
        background_triggers = QHBoxLayout()
        background_triggers.addWidget(Text("窗口选色", selectable=False))
        background_triggers.addWidget(self.window_picker)
        background_triggers.addWidget(self.background_trigger)
        background_triggers.addStretch()
        layout.addLayout(background_triggers)
        self.preview = QWidget()
        self.preview.setObjectName("heroColorPreview")
        preview_layout = QVBoxLayout(self.preview)
        preview_layout.setContentsMargins(24, 20, 24, 22)
        self.example_title = Title("项目概览")
        self.example_text = Body("Aa　从这里开始。")
        preview_layout.addWidget(self.example_title)
        preview_layout.addWidget(self.example_text)
        layout.addWidget(self.preview)
        self.info = Text("", size="sm", selectable=False)
        layout.addWidget(self.info)
        layout.addStretch()
        self.set_content(root)

        for picker in (
            self.palette,
            self.picker,
            self.default_screen_picker,
            self.screen_picker,
            *self.palette_sizes,
            self.custom_palette,
        ):
            picker.value_changed.connect(self._preview_foreground)
            picker.color_selected.connect(self._foreground_changed)
        for screen_picker in (self.default_screen_picker, self.screen_picker):
            screen_picker.failed.connect(self.info.setText)
            screen_picker.canceled.connect(self._update_info)
        for picker in (self.window_picker, self.background_picker):
            picker.value_changed.connect(self._preview_background)
            picker.color_selected.connect(self._background_changed)
        self._preview_foreground(ColorValue(self.picker.value()))
        self._preview_background(ColorValue(self.background_picker.value()))
        self._update_info()

    def _foreground_changed(self, color: ColorValue) -> None:
        """提交文字颜色，并同步所有预览同一颜色的入口。"""
        committed = color.to_qcolor()
        for widget in (
            self.palette,
            self.picker,
            self.default_screen_picker,
            self.screen_picker,
            *self.palette_sizes,
            self.custom_palette,
        ):
            if widget.value() != committed:
                with QSignalBlocker(widget):
                    widget.set_value(color)
        self._preview_foreground(color)
        self._update_info()

    def _preview_foreground(self, color: ColorValue) -> None:
        preview = color.to_qcolor()
        self.example_title.set_color(preview)
        self.example_text.set_color(preview)

    def _background_changed(self, color: ColorValue) -> None:
        """提交背景色并同步内置按钮和自定义按钮的选择器。

        Args:
            color: 任一选择器提交的新背景色。
        """
        committed = color.to_qcolor()
        for picker in (self.window_picker, self.background_picker):
            if picker.value() != committed:
                with QSignalBlocker(picker):
                    picker.set_value(color)
        self._preview_background(color)
        self._update_info()

    def _preview_background(self, color: ColorValue) -> None:
        self.preview.setStyleSheet(
            f"QWidget#heroColorPreview {{ background: {color.get_HEX('rgb')}; border-radius: 10px; }}"
        )

    def _update_info(self, *_args) -> None:
        text = ColorValue(self.picker.value())
        background = ColorValue(self.background_picker.value())
        self.info.setText(f"文字 {text} · 不透明度 {text.get_alpha() / 255:.0%}　背景 {background}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    HeroSideUIProvider.setup(app)
    demo = ColorDemo()
    demo.show()
    sys.exit(app.exec())
