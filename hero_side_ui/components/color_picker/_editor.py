"""颜色选择器的共用编辑面板。"""

from __future__ import annotations

from functools import partial
from math import isfinite

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFontMetrics, QValidator
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from ..._shared.color_paint import ColorSwatch
from ..._shared.color_selection import (
    color_channels,
    color_from_channels,
    hex_text,
    parse_hex,
)
from ...core import FontProvider, make_text_qfont
from ...themes import LISTBOX_SIZES
from ..button import Button
from ..divider import Divider
from ..dropdown import Dropdown
from ..input import Input
from ..number_input import NumberInput
from ..scroll_shadow import ScrollShadow
from ..slider import Slider
from ..switch import Switch
from ..text import Text
from ._copy_button import CopyButton
from ._plane import PLANE_MODES, ColorPlane

_CHANNELS = {
    "hsb": ("HSB", (("H °", 0, 360), ("S %", 0, 100), ("B %", 0, 100))),
    "hsl": ("HSL", (("H °", 0, 360), ("S %", 0, 100), ("L %", 0, 100))),
    "lab": ("Lab", (("L*", 0, 100), ("a*", -128, 127), ("b*", -128, 127))),
    "cmyk": ("CMYK", (("C %", 0, 100), ("M %", 0, 100), ("Y %", 0, 100), ("K %", 0, 100))),
}
_FORMAT_LABELS = {"rgb": "RGB", "rgba": "RGBA", "argb": "ARGB"}
_FORMAT_PATTERNS = {"rgb": "#RRGGBB", "rgba": "#RRGGBBAA", "argb": "#AARRGGBB"}
_PREFERRED_WIDTH = 560
_HEX_MENU_MIN_WIDTH = 160
_CHANNEL_GAP = 5


class _HexValidator(QValidator):
    """保留井号并规范化 HEX 字符，使用普通文本输入的光标。"""

    digit_count = 6

    def validate(self, text: str, position: int) -> tuple[QValidator.State, str, int]:
        text = text.upper()
        if not text.startswith("#"):
            text = "#" + text
            position += 1
        digits = text[1:]
        if len(digits) > self.digit_count or any(char not in "0123456789ABCDEF" for char in digits):
            return self.State.Invalid, text, position
        # 数字尚未填满时允许继续编辑，提交仍由颜色解析器验证。
        return self.State.Acceptable, text, max(1, position)


class ColorEditor(QWidget):
    """在同一个颜色草稿上同步色域、滑块与多个输入模型。"""

    preview_changed = Signal(QColor)
    accepted = Signal()
    rejected = Signal()
    size_changed = Signal()

    def __init__(
        self,
        *,
        title: str,
        show_alpha: bool,
        professional: bool,
        show_mode_switch: bool,
        color_models: tuple[str, ...],
        hex_format: str,
        slider_track_thickness: int,
        theme: str,
        disable_animation: bool,
        parent: QWidget | None = None,
    ):
        """在最终容器内装配颜色编辑区。

        Args:
            title: 面板标题。
            show_alpha: 是否显示透明度字段。
            professional: 是否初始显示专业通道。
            show_mode_switch: 是否显示模式切换按钮。
            color_models: 要装配的专业颜色模型。
            hex_format: HEX 通道排列。
            slider_track_thickness: 滑轨厚度。
            theme: 子控件主题。
            disable_animation: 是否关闭交互过渡。
            parent: 最终内容宿主。
        """
        super().__init__(parent)
        self._color = QColor("black")
        self._hue = self._saturation = 0.0
        self._active_model: tuple[str, tuple[float, ...]] | None = None
        self._show_alpha = show_alpha
        self._is_professional = professional
        self._plane_key = "hsb-b"
        self._format = hex_format
        self._syncing = False
        self._clipped = False
        self._fields: dict[tuple[str, int], NumberInput] = {}
        self._shown: dict[Input, str] = {}
        self._samples: dict[NumberInput, tuple[str, str]] = {}
        self._invalid_fields: set[Input] = set()
        self._theme = theme
        self._disable_animation = disable_animation
        self._slider_track_thickness = slider_track_thickness

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 13, 16, 13)
        layout.setSpacing(10)
        heading = QHBoxLayout()
        heading.addWidget(
            Text(title, size="lg", weight="medium", selectable=False, theme=theme, parent=self)
        )
        heading.addStretch(1)
        self._mode = Switch(
            "专业模式",
            size="sm",
            color="default",
            is_selected=professional,
            theme=theme,
            parent=self,
            disable_animation=disable_animation,
        )
        self._mode.setVisible(show_mode_switch)
        self._mode.selected_changed.connect(self.set_professional)
        heading.addWidget(self._mode)
        layout.addLayout(heading)

        self.scroll = ScrollShadow(is_enabled=False, theme=theme, parent=self)
        layout.addWidget(self.scroll)
        self._body = self.scroll.content()
        body = self.scroll.layout()
        body.setSpacing(8)

        colors = QHBoxLayout()
        plane_heading = QWidget(self._body)
        plane_heading.setMinimumHeight(24)
        plane_row = QHBoxLayout(plane_heading)
        plane_row.setContentsMargins(0, 0, 0, 0)
        self._plane_label = Text(
            "色相与饱和度", size="sm", selectable=False, theme=theme, parent=plane_heading
        )
        plane_row.addWidget(self._plane_label)
        plane_row.addStretch()
        plane_button = Button(
            variant="flat",
            color="default",
            size="sm",
            radius="md",
            icon="icon-park-outline:setting-config",
            icon_only=True,
            icon_only_side=24,
            icon_size=16,
            theme=theme,
            disable_animation=disable_animation,
            parent=plane_heading,
        )
        plane_button.setAccessibleName("色域显示模式")
        self._plane_modes = Dropdown(
            plane_button,
            [(key, mode.title) for key, mode in PLANE_MODES.items()],
            size="sm",
            radius="md",
            selection_mode="single",
            default_selected_keys=[self._plane_key],
            placement="bottom-end",
            min_width=150,
            theme=theme,
            disable_animation=disable_animation,
        )
        self._plane_modes.selection_changed.connect(self._change_plane_mode)
        # 先把下拉加入布局，避免初始专业模式将它显示成独立窗口。
        plane_row.addWidget(self._plane_modes)
        self._plane_modes.setVisible(professional)
        self._plane = ColorPlane(theme, parent=self._body)
        self._plane.moved.connect(self._move_plane)
        plane_column = QVBoxLayout()
        plane_column.addWidget(plane_heading)
        plane_column.addWidget(self._plane, 1)
        colors.addLayout(plane_column, 4)
        self._old = ColorSwatch(theme, radius="md", parent=self._body)
        self._new = ColorSwatch(theme, radius="md", parent=self._body)
        previews = QVBoxLayout()
        old_label = Text("原色", size="sm", selectable=False, theme=theme, parent=self._body)
        old_label.setMinimumHeight(24)
        previews.addWidget(old_label)
        previews.addWidget(self._old, 1)
        previews.addWidget(
            Text("新色", size="sm", selectable=False, theme=theme, parent=self._body)
        )
        previews.addWidget(self._new, 1)
        colors.addLayout(previews, 1)
        body.addLayout(colors)

        self._brightness = Slider(
            label="明度",
            size="md",
            color="default",
            value_formatter=self._percentage,
            disable_animation=disable_animation,
            theme=theme,
            parent=self._body,
        )
        self._alpha = Slider(
            label="透明度",
            size="md",
            color="default",
            value_formatter=self._percentage,
            disable_animation=disable_animation,
            theme=theme,
            parent=self._body,
        )
        self._brightness.value_changed.connect(self._change_plane_axis)
        self._alpha.value_changed.connect(self._change_alpha)
        body.addWidget(self._brightness)
        body.addWidget(self._alpha)
        self._alpha.setVisible(show_alpha)

        self._rgba = QGridLayout()
        self._rgba.setSpacing(_CHANNEL_GAP)
        self._rgba_fields: list[NumberInput] = []
        for index, label in enumerate(("R", "G", "B", "A %") if show_alpha else ("R", "G", "B")):
            field = self._number_field(("rgb", index), label, 0, 100 if index == 3 else 255)
            self._rgba_fields.append(field)
        self._layout_channel_grid(self._rgba, self._rgba_fields, _PREFERRED_WIDTH)
        body.addLayout(self._rgba)
        format_button = Button(
            _FORMAT_LABELS[hex_format],
            variant="light",
            color="default",
            size="sm",
            radius="md",
            icon="heroicons--chevron-down",
            icon_size=10,
            theme=theme,
            disable_animation=disable_animation,
            parent=self._body,
        )
        format_button.setAccessibleName("HEX 格式")
        format_button.setToolTip(_FORMAT_PATTERNS[hex_format])
        format_button.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self._formats = Dropdown(
            format_button,
            _FORMAT_PATTERNS.items(),
            size="sm",
            radius="md",
            selection_mode="single",
            default_selected_keys=[hex_format],
            placement="bottom-end",
            theme=theme,
            disable_animation=disable_animation,
        )
        self._formats.selection_changed.connect(self._change_format)
        self._formats.setSizePolicy(format_button.sizePolicy())
        hex_copy = self._make_copy_button("HEX")
        hex_actions = QWidget(self._body)
        hex_actions_layout = QHBoxLayout(hex_actions)
        hex_actions_layout.setContentsMargins(0, 0, 0, 0)
        hex_actions_layout.setSpacing(4)
        hex_actions_layout.addWidget(hex_copy)
        hex_actions_layout.addWidget(self._formats)
        self._hex = Input(
            label="HEX",
            size="sm",
            variant="flat",
            radius="md",
            label_placement="outside-top",
            theme=theme,
            end_content=hex_actions,
            parent=self._body,
        )
        self._hex._outside_label.set_weight("bold")
        self._hex_validator = _HexValidator(self._hex.line_edit)
        self._hex_validator.digit_count = len(_FORMAT_PATTERNS[hex_format]) - 1
        self._hex.line_edit.setValidator(self._hex_validator)
        hex_copy.clicked.connect(lambda: hex_copy.copy(self._hex.text()))
        self._hex.editing_finished.connect(self._commit_hex)
        body.addWidget(self._hex)

        self._professional = QWidget(self._body)
        grid = QGridLayout(self._professional)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(10)
        self._groups: list[tuple[QWidget, list[NumberInput]]] = []
        self._group_columns = 0
        self._color_models = color_models
        self._professional_ready = False
        self._group_width = None
        self._fit_ready = False
        if professional:
            self._ensure_professional()
        self._professional.setVisible(professional and bool(color_models))
        body.addWidget(self._professional)

        self._status = Text(
            "", size="sm", color="warning", selectable=False, theme=theme, parent=self
        )
        self._status.setFixedHeight(self._status.fontMetrics().height() + 2)
        self._status.hide()
        footer = QHBoxLayout()
        footer.addWidget(self._status)
        footer.addStretch()
        cancel = Button(
            "取消",
            color="default",
            variant="flat",
            radius="md",
            icon="heroicons--x-mark-16-solid",
            icon_size=16,
            theme=theme,
            disable_animation=disable_animation,
            parent=self,
        )
        confirm = Button(
            "确定",
            color="success",
            radius="md",
            icon="heroicons--check-solid",
            icon_size=16,
            theme=theme,
            disable_animation=disable_animation,
            parent=self,
        )
        cancel.clicked.connect(self.rejected)
        confirm.clicked.connect(self._confirm)
        footer.addWidget(cancel)
        footer.addWidget(confirm)
        actions = QVBoxLayout()
        actions.setSpacing(10)
        actions.addWidget(Divider(theme=theme, parent=self))
        actions.addLayout(footer)
        layout.addLayout(actions)
        self._font_fit_timer = QTimer(self, singleShot=True, interval=0)
        self._font_fit_timer.timeout.connect(self.size_changed.emit)
        FontProvider.instance().register(self)

    def _apply_font(self) -> None:
        """全局字体变化后重新适配通道和格式菜单的实际宽度。"""
        self._group_width = None
        if self._fit_ready:
            self._font_fit_timer.start()

    def _ensure_professional(self) -> None:
        """首次启用专业模式时装配通道字段，随后复用同一组控件。"""
        if self._professional_ready:
            return
        for model in self._color_models:
            title_text, channels = _CHANNELS[model]
            group_widget = QWidget(self._professional)
            group = QVBoxLayout(group_widget)
            group.setContentsMargins(0, 0, 0, 0)
            group.setSpacing(3)
            group.addWidget(
                Text(
                    title_text,
                    size="sm",
                    weight="bold",
                    selectable=False,
                    theme=self._theme,
                    parent=group_widget,
                )
            )
            row = QGridLayout()
            row.setSpacing(_CHANNEL_GAP)
            fields = []
            for index, (label, lower, upper) in enumerate(channels):
                field = self._number_field((model, index), label, lower, upper, parent=group_widget)
                fields.append(field)
            group.addLayout(row)
            self._groups.append((group_widget, fields))
        self._professional_ready = True

    @staticmethod
    def _percentage(value: float) -> str:
        return f"{value:.0f}%"

    def _make_copy_button(self, label: str) -> CopyButton:
        """为颜色字段创建同样的内嵌复制按钮。"""
        return CopyButton(
            label, theme=self._theme, disable_animation=self._disable_animation, parent=self._body
        )

    def _number_field(
        self,
        key: tuple[str, int],
        label: str,
        lower: float,
        upper: float,
        *,
        parent: QWidget | None = None,
    ) -> NumberInput:
        """装配一个复用现有键盘和右键菜单的数值输入。

        Args:
            key: 模型与通道下标。
            label: 字段标签。
            lower: 通道下界。
            upper: 通道上界。
            parent: 所属专业色组，缺省使用主体区域。

        Returns:
            绑定提交与复制交互的数值字段。
        """
        integer = key[0] == "rgb"
        copy_button = self._make_copy_button(label)
        field = NumberInput(
            label=label,
            size="sm",
            variant="flat",
            radius="md",
            label_placement="outside-top",
            min_value=lower,
            max_value=upper,
            step=1 if integer else 0.01,
            hide_stepper=True,
            is_wheel_disabled=True,
            full_width=False,
            end_content=copy_button,
            format_options={"maximum_fraction_digits": 0 if integer else 2, "use_grouping": False},
            theme=self._theme,
            parent=parent or self._body,
        )
        copy_button.clicked.connect(lambda: copy_button.copy(field.text()))
        field.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        suffix = "" if integer else ".99"
        self._samples[field] = (f"{lower:g}{suffix}", f"{upper:g}{suffix}")
        # 让 NumberInput 先钳制和格式化，再把提交值写入颜色草稿。
        field.line_edit.editingFinished.connect(partial(self._commit_number, key))
        self._fields[key] = field
        return field

    def sizeHint(self) -> QSize:
        hint = super().sizeHint()
        return QSize(_PREFERRED_WIDTH, hint.height())

    @staticmethod
    def _channel_grid_width(fields: list[NumberInput]) -> int:
        return sum(field.minimumWidth() for field in fields) + (len(fields) - 1) * _CHANNEL_GAP

    def _layout_channel_grid(
        self, grid: QGridLayout, fields: list[NumberInput], width: int
    ) -> None:
        """宽度不足时让通道换行，复制按钮和数值一起保留。"""
        columns = len(fields)
        if self._channel_grid_width(fields) > width:
            pair_width = 2 * max(field.minimumWidth() for field in fields) + _CHANNEL_GAP
            columns = 2 if pair_width <= width else 1
        last_row, last_column = divmod(len(fields) - 1, columns)
        last = grid.itemAtPosition(last_row, last_column)
        if last is not None and last.widget() is fields[-1]:
            return
        for index, field in enumerate(fields):
            grid.removeWidget(field)
            grid.setColumnStretch(index, int(index < columns))
            grid.addWidget(field, index // columns, index % columns)

    def _two_group_columns_width(self) -> int:
        """返回所有专业色组排成两列需要的宽度。"""
        if len(self._groups) < 2:
            return 0
        group_widths = [self._channel_grid_width(fields) for _, fields in self._groups]
        gap = self._professional.layout().horizontalSpacing()
        return max(group_widths[::2]) + max(group_widths[1::2]) + gap

    def _layout_groups(self, width: int) -> None:
        """按字号与内容宽度安排专业色组，空间不足时改为单列。"""
        if not self._groups:
            return
        signature = (
            width,
            tuple(field.minimumWidth() for _, fields in self._groups for field in fields),
        )
        if signature == self._group_width:
            return
        self._group_width = signature
        grid = self._professional.layout()
        columns = 2 if 0 < self._two_group_columns_width() <= width else 1
        if columns != self._group_columns:
            self._group_columns = columns
            grid.setColumnStretch(0, 1)
            grid.setColumnStretch(1, int(columns == 2))
            for index, (group, _) in enumerate(self._groups):
                grid.removeWidget(group)
                grid.addWidget(group, index // columns, index % columns)
        for group, fields in self._groups:
            row = group.layout().itemAt(1).layout()
            row_width = width if columns == 1 else self._channel_grid_width(fields)
            self._layout_channel_grid(row, fields, row_width)
            group.updateGeometry()
        # 模式切换后会立刻测总高度，先使父布局失效，避免沿用单列时的组高度。
        grid.invalidate()
        self._professional.updateGeometry()

    def _body_height_for_width(self, width: int) -> int:
        self._layout_channel_grid(self._rgba, self._rgba_fields, width)
        self._layout_groups(width)
        layout = self._body.layout()
        layout.invalidate()
        return max(layout.totalMinimumSize().height(), layout.totalHeightForWidth(width))

    def fit(self, available: QSize) -> QSize:
        """按内容缩放编辑面板，小屏幕仅滚动中间内容。"""
        self._fit_ready = True
        # 用菜单项实际字号测宽，为格式文字和右侧选中图标留足空间。
        cfg = LISTBOX_SIZES["sm"]
        metrics = QFontMetrics(make_text_qfont(cfg["title_font_size"], "normal"))
        row_width = max(metrics.boundingRect(text).width() for text in _FORMAT_PATTERNS.values())
        row_width = max(80, row_width + cfg["item_padding_x"] * 2 + 32)
        self._formats.set_min_width(
            max(_HEX_MENU_MIN_WIDTH, row_width + 2 * cfg["list_padding"] + 12)
        )
        for field, samples in self._samples.items():
            edit = field.line_edit
            wrapper = field._wrapper.layout()
            padding = wrapper.contentsMargins()
            width = max(edit.fontMetrics().horizontalAdvance(sample) for sample in samples)
            slot = field._end_slot.sizeHint().width() + wrapper.spacing()
            field.setMinimumWidth(width + padding.left() + padding.right() + slot + 6)
        layout = self.layout()
        margins = layout.contentsMargins()
        bar_width = self.scroll.verticalScrollBar().sizeHint().width()
        preferred_width = self.sizeHint().width()
        if self._is_professional:
            two_columns = (
                self._two_group_columns_width() + margins.left() + margins.right() + bar_width
            )
            preferred_width = max(preferred_width, two_columns)
        width = min(preferred_width, available.width())
        body_width = max(1, width - margins.left() - margins.right())
        controls_height = (
            margins.top()
            + margins.bottom()
            + 2 * layout.spacing()
            + layout.itemAt(0).sizeHint().height()
            + layout.itemAt(2).sizeHint().height()
        )
        body_limit = max(1, available.height() - controls_height)
        body_height = self._body_height_for_width(body_width)
        if body_height > body_limit:
            body_height = max(
                body_limit + 1, self._body_height_for_width(max(1, body_width - bar_width))
            )
        self._body.setMinimumHeight(body_height)
        self.scroll.setFixedHeight(min(body_height, body_limit))
        size = QSize(width, controls_height + self.scroll.height())
        self.setFixedSize(size)
        return size

    def begin(self, color: QColor) -> None:
        """以提交色建立新草稿并刷新原色。"""
        self._old.set_color(color)
        self._active_model = None
        self._clipped = False
        self._set_color(color)
        self._refresh()

    def apply_swatch_theme(self, theme: str) -> None:
        """刷新两块预览的透明底纹。"""
        self._old.set_theme(theme)
        self._new.set_theme(theme)
        self._plane.set_theme(theme)

    def set_theme(self, theme: str) -> None:
        """同步各子控件的主题设置。"""
        self._theme = theme
        self.scroll.set_theme(theme)
        for kind in (Button, Divider, Input, Slider, Switch, Dropdown, Text):
            for widget in self.findChildren(kind):
                widget.set_theme(theme)

    def color(self) -> QColor:
        """返回当前草稿的副本。"""
        return QColor(self._color)

    def focus_plane(self) -> None:
        """把键盘焦点移到取色区域。"""
        self._plane.setFocus(Qt.FocusReason.PopupFocusReason)

    def set_professional(self, enabled: bool) -> None:
        """切换专业通道显示，保留草稿。"""
        enabled = bool(enabled)
        if self._mode.is_selected() != enabled:
            self._mode.set_is_selected(enabled)
        if enabled == self._is_professional:
            return
        if enabled:
            self._ensure_professional()
        self._is_professional = enabled
        self._plane_modes.setVisible(enabled)
        self._professional.setVisible(enabled and any(model != "rgb" for model, _ in self._fields))
        self._refresh()
        self.size_changed.emit()

    def _change_plane_mode(self, key: str | None) -> None:
        if key:
            self._plane_key = key
            self._refresh_plane()

    def _refresh_plane(self) -> None:
        """刷新图面与滑轨，保留颜色草稿和字段编辑状态。"""
        key = self._plane_key if self._is_professional else "hsb-b"
        mode = PLANE_MODES[key]
        values = self._model_values(mode.model)[:3]
        was_syncing, self._syncing = self._syncing, True
        try:
            if self._plane_label.text() != mode.title:
                self._plane_label.setText(mode.title)
            if self._plane_modes.trigger_widget().toolTip() != mode.title:
                self._plane_modes.trigger_widget().setToolTip(mode.title)
                _, low, high, unit = mode.axes[mode.axis]
                self._brightness.set_range(low, high)
                self._brightness.set_label(mode.label)
                self._brightness.set_value_formatter(lambda value: f"{value:.0f}{unit}")
            self._plane.set_channels(mode, values)
            self._brightness.set_value(values[mode.axis])
            self._brightness.set_track_colors(
                mode.slider_colors(values), thickness=self._slider_track_thickness
            )
        finally:
            self._syncing = was_syncing

    def _set_color(self, color: QColor, *, keep_saturation: bool = True) -> None:
        self._color = QColor(color)
        hue = color.hsvHueF()
        if hue >= 0:
            self._hue = hue
        if color.valueF() or not keep_saturation:
            self._saturation = color.hsvSaturationF()

    def _refresh(self) -> None:
        self._syncing = True
        try:
            color = self._color
            self._new.set_color(color)
            self._refresh_plane()
            self._alpha.set_value(color.alphaF() * 100)
            solid = QColor(color)
            solid.setAlpha(255)
            transparent = QColor(solid)
            transparent.setAlpha(0)
            self._alpha.set_track_colors(
                (transparent, solid), checkerboard=True, thickness=self._slider_track_thickness
            )
            self._hex.set_value(hex_text(color, self._format))
            self._shown[self._hex] = self._hex.text()
            values = {"rgb": (*color.getRgb()[:3], round(color.alphaF() * 100))}
            for (model, index), field in self._fields.items():
                if model not in values:
                    values[model] = self._model_values(model)
                field.set_value(values[model][index])
                self._shown[field] = field.text()
            for field in self._invalid_fields:
                field.set_is_invalid(False)
            self._invalid_fields.clear()
            self._update_status("超出 sRGB 色域，使用裁切后的颜色" if self._clipped else "")
        finally:
            self._syncing = False

    def _model_values(self, model: str) -> tuple[float, ...]:
        if model == "rgb":
            return self._color.getRgb()[:3]
        if self._active_model is not None and model == self._active_model[0]:
            return self._active_model[1]
        if model == "hsb":
            return self._hue * 360, self._saturation * 100, self._color.valueF() * 100
        return color_channels(self._color, model, self._hue)

    def _edit(self, color: QColor, *, active_model=None, clipped: bool = False) -> None:
        previous = self._color
        self._active_model = active_model
        self._clipped = clipped
        self._set_color(color)
        self._refresh()
        if previous != self._color:
            self.preview_changed.emit(self.color())

    def _move_plane(self, x: float, y: float) -> None:
        mode = PLANE_MODES[self._plane_key if self._is_professional else "hsb-b"]
        values = list(self._model_values(mode.model))
        values[mode.x], values[mode.y] = x, y
        self._edit_channels(mode.model, values)

    def _change_plane_axis(self, value: float) -> None:
        if not self._syncing:
            mode = PLANE_MODES[self._plane_key if self._is_professional else "hsb-b"]
            values = list(self._model_values(mode.model))
            values[mode.axis] = value
            self._edit_channels(mode.model, values)

    def _change_alpha(self, value: float) -> None:
        if not self._syncing and value != round(self._color.alphaF() * 100):
            color = self.color()
            color.setAlpha(round(value * 255 / 100))
            self._edit(color, active_model=self._active_model, clipped=self._clipped)

    def _change_format(self, key: str | None) -> None:
        if not key:
            return
        self._format = key
        button = self._formats.trigger_widget()
        button.setText(_FORMAT_LABELS[self._format])
        button.setToolTip(_FORMAT_PATTERNS[self._format])
        self._hex_validator.digit_count = len(_FORMAT_PATTERNS[self._format]) - 1
        self._hex.set_value(hex_text(self._color, self._format))
        self._hex.set_is_invalid(False)
        self._invalid_fields.discard(self._hex)
        self._shown[self._hex] = self._hex.text()
        self._update_status("超出 sRGB 色域，使用裁切后的颜色" if self._clipped else "")

    def _update_status(self, message: str) -> None:
        self._status.setText(message)
        self._status.setVisible(bool(message))

    def _invalid(self, field: Input, message: str) -> bool:
        field.set_is_invalid(True)
        self._invalid_fields.add(field)
        self._update_status(message)
        return False

    def _commit_hex(self) -> bool:
        if self._syncing or self._hex.text() == self._shown.get(self._hex):
            return True
        color = parse_hex(self._hex.text(), self._format, self._color.alpha())
        if not color.isValid():
            return self._invalid(self._hex, "请输入当前格式的 HEX 颜色")
        if not self._show_alpha:
            color.setAlpha(255)
        keep_model = color.rgb() == self._color.rgb()
        self._edit(
            color,
            active_model=self._active_model if keep_model else None,
            clipped=keep_model and self._clipped,
        )
        return True

    def _commit_number(self, key: tuple[str, int]) -> bool:
        field = self._fields[key]
        if self._syncing or field.text() == self._shown.get(field):
            return True
        model, index = key
        value = field.value()
        if value is None or not isfinite(value):
            return self._invalid(field, "请输入有效的数值")
        # 直接调用确认也可提交，使用同一套数值钳制和精度。
        field.set_value(value)
        value = field.value()
        if model == "rgb" and index == 3:
            self._change_alpha(value)
            self._refresh()
            return True
        channels = list(self._model_values(model))
        channels[index] = value
        self._edit_channels(model, channels)
        return True

    def _edit_channels(self, model: str, channels: list[float]) -> None:
        """把通道编辑提交到同一草稿，保留超出色域的 Lab 数值。"""
        color, clipped = color_from_channels(model, channels, self._color.alphaF())
        if model in ("hsb", "hsl"):
            self._hue = channels[0] % 360 / 360
        if model == "hsb":
            self._saturation = channels[1] / 100
        self._edit(color, active_model=(model, tuple(channels)), clipped=clipped)

    def _confirm(self) -> None:
        # 点击按钮时 Qt 通常已提交焦点字段，键盘调用也走同一校验。
        if not self._commit_hex():
            self._hex.line_edit.setFocus()
            return
        for key, field in self._fields.items():
            if field.isVisible() and not self._commit_number(key):
                field.line_edit.setFocus()
                return
        self.accepted.emit()
