"""支持主题色阶、标准色和自定义颜色的弹出式色板。"""

from __future__ import annotations

from collections.abc import Iterable
from functools import partial

from PySide6.QtCore import QEvent, QSignalBlocker, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QScrollBar, QVBoxLayout, QWidget
from shiboken6 import isValid

from ..._shared.color_paint import ColorSwatch, set_color_trigger_icon
from ..._shared.color_selection import (
    HEX_FORMAT_ALIASES,
    HEX_FORMATS,
    ColorValue,
    hex_text,
    normalize_color,
)
from ..._shared.overlays.bounds import popup_area
from ...core import ThemeProvider
from ...themes.component_presets import get_default_color_palette
from ...themes.theme_values import get_foreground
from ..button import Button
from ..color_picker import ColorPicker
from ..icon import Icon
from ..popover import Popover
from ..scroll_shadow import ScrollShadow
from ..text import Text
from ._swatches import _SWATCH_INSET, _PaletteSwatch, _SwatchGrid

_ColorValue = QColor | str
_ColorGroup = _ColorValue | Iterable[_ColorValue]
_SIZES = {"sm": (23, 14), "md": (27, 18), "lg": (33, 22)}


class ColorPalette(QWidget):
    """固定使用 Popover 的快速色板。

    Attributes:
        value_changed: 预设值或自定义颜色的实时预览发生变化时发出的 ColorValue。
        color_selected: 每次确认色块、自动色或自定义颜色时发出的 ColorValue。
        automatic_changed: 自动色模式开启或关闭时发出。
        opened: 色板弹层打开时发出。
        closed: 色板弹层关闭时发出。
    """

    value_changed = Signal(object)
    color_selected = Signal(object)
    automatic_changed = Signal(bool)
    opened = Signal()
    closed = Signal()

    def __init__(
        self,
        value: QColor | str | None = "#006FEE",
        *,
        text: str = "",
        show_trigger: bool = True,
        size: str = "md",
        theme_colors: Iterable[_ColorGroup] | None = None,
        standard_colors: Iterable[_ColorGroup] | None = None,
        show_theme_colors: bool = True,
        show_standard_colors: bool = True,
        hex_format: str = "argb",
        shade_count: int = 5,
        scroll_columns: int = 2,
        sync_scroll: bool = False,
        show_automatic: bool = True,
        automatic_color: QColor | str | None = None,
        allow_custom: bool = True,
        show_more_colors: bool | None = None,
        custom_presentation: str = "window",
        show_alpha: bool = True,
        placement: str = "bottom-start",
        is_disabled: bool = False,
        disable_animation: bool = False,
        theme: str = "auto",
        parent: QWidget | None = None,
    ):
        """创建色板弹层及可选的触发按钮。

        Args:
            value: 初始色，None 代表自动。
            text: 触发按钮的可选文字。
            show_trigger: 是否创建内置触发按钮。
            size: 按钮及色块的尺寸，sm、md 或 lg。
            theme_colors: 主题色列，可提供最多 128 组，每组 1 到 13 色。None 时使用内置色阶。
            standard_colors: 标准色列，合计最多 256 色。None 时使用内置色系的 500 色号。
            show_theme_colors: 是否显示主题色区域。
            show_standard_colors: 是否显示标准色区域。
            hex_format: HEX 通道顺序，默认 argb（AARRGGBB）。
            shade_count: 扁平主题基准色自动生成的色阶行数，0 到 5。
            scroll_columns: 点击滚动箭头或滚轮滚动一格时移动的列数，1 到 10。
            sync_scroll: 是否同步主题色与标准色的横向滚动。
            show_automatic: 是否显示自动入口。
            automatic_color: 自动色覆盖值，None 跟随主题前景。
            allow_custom: 未传 show_more_colors 时是否显示更多颜色。
            show_more_colors: 是否显示更多颜色。None 时沿用 allow_custom。
            custom_presentation: 更多颜色使用的选择器容器。
            show_alpha: 是否总是显示自定义选择器的 Alpha 控件，默认显示。
            placement: Popover 首选位置。
            is_disabled: 初始是否禁用。
            disable_animation: 是否关闭开合动画。
            theme: auto、light 或 dark。
            parent: Qt 父组件。

        Raises:
            ValueError: 尺寸、滚动列数、颜色数量、色阶行数、HEX 格式或自定义容器无效。
        """
        super().__init__(parent)
        if not isinstance(shade_count, int) or not 0 <= shade_count <= 5:
            raise ValueError("色阶行数必须在 0 到 5 之间")
        if type(scroll_columns) is not int or not 1 <= scroll_columns <= 10:
            raise ValueError("色板滚动列数必须是 1 到 10 的整数")
        if custom_presentation not in ("popover", "window"):
            raise ValueError("自定义颜色容器必须为 popover 或 window")
        if size not in _SIZES:
            raise ValueError("色板尺寸必须为 sm、md 或 lg")
        format_key = hex_format.lower().removeprefix("#")
        self._hex_format = HEX_FORMAT_ALIASES.get(format_key, format_key)
        if self._hex_format not in HEX_FORMATS:
            raise ValueError("色板 HEX 格式必须为 RGB、RGBA 或 ARGB")
        if theme_colors is None or standard_colors is None:
            default_theme, default_standard = get_default_color_palette()
            if theme_colors is None:
                theme_colors = default_theme
            if standard_colors is None:
                standard_colors = default_standard
        theme_groups = self._color_columns(theme_colors, limit=128, shade_count=shade_count)
        standard_groups = self._color_columns(standard_colors, limit=256)
        if sum(map(len, standard_groups)) > 256:
            raise ValueError("标准色最多支持 256 个颜色")
        self._theme = theme
        self._show_alpha = show_alpha
        self._scroll_columns = scroll_columns
        self._swatch_side, self._trigger_swatch_side = _SIZES[size]
        self._auto_override = (
            self._parse_color(automatic_color) if automatic_color is not None else None
        )
        self._automatic = value is None
        self._active_theme = ThemeProvider.instance().current_theme if theme == "auto" else theme
        self._value = self._auto_color() if value is None else self._parse_color(value)
        self._current_color = QColor(self._value)
        self._rows_data: list[list[_PaletteSwatch]] = []
        self._picker: ColorPicker | None = None
        self._picker_alpha = False
        self._anchor: QWidget | None = None
        self._next_anchor: QWidget | None = None
        self._pending_more = False
        self._custom_presentation = custom_presentation
        self._disable_animation = disable_animation
        self._trigger: Button | None = None
        if show_trigger:
            self._trigger = Button(
                text,
                color="default",
                variant="flat",
                size=size,
                theme=theme,
                disable_animation=disable_animation,
            )
            self._trigger.setAccessibleName(text or "色板")
            self._trigger.clicked.connect(self._toggle)
            layout = QHBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(self._trigger)

        self._panel_ready = False
        self._popover_widget: Popover | None = None
        self._panel_options = (
            theme_groups,
            standard_groups,
            show_theme_colors,
            show_standard_colors,
            sync_scroll,
            show_automatic,
            allow_custom,
            show_more_colors,
            placement,
        )
        self.setDisabled(is_disabled)
        if self._trigger is None:
            self.hide()
        if theme == "auto":
            ThemeProvider.instance().register(self)
        else:
            self._apply_provider_theme(theme)

    @property
    def _rows(self) -> list[list[_PaletteSwatch]]:
        """在首次访问色块或打开时物化色板。"""
        self._ensure_panel()
        return self._rows_data

    @property
    def _popover(self) -> Popover:
        """返回当前色板的稳定弹层。"""
        self._ensure_panel()
        return self._popover_widget

    def _ensure_panel(self) -> None:
        """按当前主题构建色块、导航和自定义颜色入口。"""
        if self._panel_ready:
            return
        try:
            self._build_panel()
        except Exception:
            self._rows_data.clear()
            if self._popover_widget is not None:
                self._popover_widget.deleteLater()
                self._popover_widget = None
            raise
        self._panel_ready = True
        self._refresh()

    def _build_panel(self) -> None:
        """在最终弹层内装配色块与操作入口。"""
        (
            theme_groups,
            standard_groups,
            show_theme_colors,
            show_standard_colors,
            sync_scroll,
            show_automatic,
            allow_custom,
            show_more_colors,
            placement,
        ) = self._panel_options
        theme = self._theme
        disable_animation = self._disable_animation
        self._popover_widget = Popover(
            parent=self,
            placement=placement,
            theme=theme,
            disable_animation=disable_animation,
            trigger_scale_on_open=False,
        )
        self._popover_widget.opened.connect(self.opened)
        self._popover_widget.closed.connect(self._closed)
        self._scroll = ScrollShadow(is_enabled=False, theme=theme, parent=self._popover_widget)
        content = self._scroll.content()
        panel = self._scroll.layout()
        panel.setContentsMargins(10, 8, 10, 8)
        panel.setSpacing(7)
        self._auto = Button(
            color="default",
            variant="light",
            size="md",
            full_width=True,
            theme=theme,
            disable_animation=disable_animation,
            parent=content,
        )
        self._auto.setAccessibleName("自动")
        auto_row = QHBoxLayout(self._auto)
        auto_row.setContentsMargins(0, 0, 0, 0)
        auto_row.setSpacing(6)
        self._auto_label = Text(
            "自动", size="md", weight="bold", selectable=False, theme=theme, parent=self._auto
        )
        self._auto_swatch = ColorSwatch(self._active_theme, radius="sm", parent=self._auto)
        # ColorSwatch 绘制时会内缩半个像素，使两种色块的可见边长一致。
        auto_swatch_side = self._swatch_side - 2 * _SWATCH_INSET + 1
        self._auto_swatch.setFixedSize(auto_swatch_side, auto_swatch_side)
        for widget in (self._auto_label, self._auto_swatch):
            widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            auto_row.addWidget(widget)
        auto_row.addStretch()
        self._auto.clicked.connect(self._choose_automatic)
        self._auto.setVisible(show_automatic)
        self._auto.setCheckable(True)
        panel.addWidget(self._auto)
        self._labels: list[Text] = []
        self._grids: list[_SwatchGrid] = []
        self._section_buttons: list[Button] = []
        if show_theme_colors and theme_groups:
            self._add_section(panel, "主题色", theme_groups)
        if show_standard_colors and standard_groups:
            self._add_section(panel, "标准色", standard_groups)
        if sync_scroll and len(self._grids) == 2:
            self._link_section_scrolling()
        self._more = Button(
            color="default",
            variant="light",
            size="sm",
            full_width=True,
            theme=theme,
            disable_animation=disable_animation,
            parent=content,
        )
        self._more.setAccessibleName("更多颜色…")
        more_row = QHBoxLayout(self._more)
        more_row.setContentsMargins(0, 0, 8, 0)
        more_label = Text(
            "更多颜色…", size="sm", weight="bold", selectable=False, theme=theme, parent=self._more
        )
        self._more_label = more_label
        self._labels.append(more_label)
        self._more_arrow = Icon("heroicons--chevron-right", size=13, theme=theme, parent=self._more)
        for widget in (more_label, self._more_arrow):
            widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        more_row.addWidget(more_label)
        more_row.addStretch()
        more_row.addWidget(self._more_arrow)
        self._more.setVisible(allow_custom if show_more_colors is None else show_more_colors)
        self._more.clicked.connect(self._open_more)
        panel.addWidget(self._more)
        self._popover_widget.set_content(self._scroll)
        if self._trigger is not None:
            self._popover_widget.attach(self._trigger, event="manual")
        self._escape = QShortcut(QKeySequence(Qt.Key.Key_Escape), content)
        self._escape.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._escape.activated.connect(self.close)

    def _parse_color(self, color: _ColorValue) -> QColor:
        return normalize_color(color, hex_format=self._hex_format)

    def _color_columns(
        self, colors: Iterable[_ColorGroup], *, limit: int, shade_count: int = 0
    ) -> list[tuple[QColor, ...]]:
        """将显式色组和旧的基准色写法解析为可显示的列。"""
        columns = []
        for group in colors:
            if len(columns) >= limit:
                raise ValueError(f"色板区域最多支持 {limit} 列")
            if isinstance(group, (str, QColor)):
                base = self._parse_color(group)
                colors_in_column = (base, *(self._shade(base, row) for row in range(shade_count)))
            else:
                entries = tuple(group)
                if not 1 <= len(entries) <= 13:
                    raise ValueError("色板每列需要 1 到 13 个颜色")
                colors_in_column = tuple(map(self._parse_color, entries))
            columns.append(colors_in_column)
        return columns

    @staticmethod
    def _shade(base: QColor, row: int) -> QColor:
        ratio = (0.78, 0.6, 0.37, -0.2, -0.43)[row]
        if base.value() > 245 and base.hsvSaturation() < 8:
            ratio = -(row + 1) * 0.09
        elif base.value() < 38:
            ratio = (0.57, 0.38, 0.23, 0.11, -0.35)[row]
        target = 255 if ratio > 0 else 0
        rgb = (round(value + (target - value) * abs(ratio)) for value in base.getRgb()[:3])
        return QColor(*rgb, base.alpha())

    def _color_label(self, color: QColor) -> str:
        alpha_format = "rgba" if self._hex_format == "rgba" else "argb"
        return hex_text(color, alpha_format if color.alpha() != 255 else "rgb")

    def _add_section(
        self, panel: QVBoxLayout, title: str, columns: list[tuple[QColor, ...]]
    ) -> None:
        row_count = max(map(len, columns))
        scroll = _SwatchGrid(
            len(columns),
            row_count,
            self._swatch_side,
            self._theme,
            scroll_columns=self._scroll_columns,
            disable_animation=self._disable_animation,
            parent=self._scroll.content(),
        )
        self._grids.append(scroll)
        self._add_section_header(panel, title, scroll)
        for row_index in range(row_count):
            row = []
            for column, colors in enumerate(columns):
                if row_index >= len(colors):
                    continue
                color = colors[row_index]
                swatch = _PaletteSwatch(
                    color, self._color_label(color), self._swatch_side, column, scroll
                )
                swatch.clicked.connect(partial(self._choose_swatch, swatch))
                swatch.navigate.connect(partial(self._navigate, len(self._rows_data), len(row)))
                scroll.grid.addWidget(swatch, row_index, column)
                row.append(swatch)
            self._rows_data.append(row)
        panel.addWidget(scroll)

    def _add_section_header(self, panel: QVBoxLayout, title: str, grid: _SwatchGrid) -> None:
        """在色区标题右侧装配与滚轮共用的滚动按钮。"""
        label = Text(
            title,
            size="sm",
            weight="bold",
            selectable=False,
            theme=self._theme,
            parent=self._scroll.content(),
        )
        self._labels.append(label)
        header = QHBoxLayout()
        header.addWidget(label)
        header.addStretch()
        panel.addLayout(header)

        scroll = grid.wheel_filter
        if scroll is None:
            return
        navigation = QWidget(self._scroll.content())
        buttons = QHBoxLayout(navigation)
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(2)
        controls = []
        for steps, icon, name in (
            (-1, "heroicons--chevron-left", "向左滚动"),
            (1, "heroicons--chevron-right", "向右滚动"),
        ):
            button = Button(
                color="default",
                variant="light",
                radius="sm",
                size="sm",
                icon_only=True,
                icon_only_side=20,
                icon=icon,
                icon_size=12,
                theme=self._theme,
                disable_animation=self._disable_animation,
                parent=navigation,
            )
            button.setAccessibleName(f"{title}{name}")
            button.setToolTip(name)
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            button.clicked.connect(partial(scroll.scroll_horizontal, steps))
            buttons.addWidget(button)
            controls.append(button)
        self._section_buttons.extend(controls)
        header.addWidget(navigation)
        label.setMinimumHeight(20)

        bar = grid.horizontalScrollBar()
        left, right = controls

        def refresh_navigation(*_args):
            """按实际滚动范围同步显隐、可用状态和键盘焦点。"""
            if not isValid(navigation):
                return
            can_scroll = bar.minimum() < bar.maximum()
            can_left = bar.value() > bar.minimum()
            can_right = bar.value() < bar.maximum()
            if can_scroll:
                focused = navigation.window().focusWidget()
                if not can_left and focused is left:
                    right.setEnabled(True)
                    right.setFocus(Qt.FocusReason.TabFocusReason)
                elif not can_right and focused is right:
                    left.setEnabled(True)
                    left.setFocus(Qt.FocusReason.TabFocusReason)
            left.setEnabled(can_left)
            right.setEnabled(can_right)
            navigation.setVisible(can_scroll)

        bar.rangeChanged.connect(refresh_navigation)
        bar.valueChanged.connect(refresh_navigation)
        refresh_navigation()

    def _link_section_scrolling(self) -> None:
        """让两个色区以跨度较大的一侧为基准，共用横向动画。"""
        driver, follower = sorted(self._grids, key=lambda grid: grid.widget().width(), reverse=True)
        if driver.wheel_filter is None or follower.wheel_filter is None:
            return
        follower.wheel_filter.set_horizontal_driver(driver.wheel_filter)
        driver_bar, follower_bar = driver.horizontalScrollBar(), follower.horizontalScrollBar()
        syncing = False

        def follow_position(target: QScrollBar, value: int) -> None:
            """同步两侧的可见位置，保留较短色区自己的边界。"""
            nonlocal syncing
            if syncing or not isValid(target):
                return
            syncing = True
            try:
                target.setValue(value)
            finally:
                syncing = False

        driver_bar.valueChanged.connect(partial(follow_position, follower_bar))
        follower_bar.valueChanged.connect(partial(follow_position, driver_bar))

    def _navigate(self, row: int, column: int, dy: int, dx: int) -> None:
        source = self._rows[row]
        destination = self._rows[(row + dy) % len(self._rows)]
        if dx:
            target = destination[(column + dx) % len(destination)]
        else:
            target = min(destination, key=lambda swatch: abs(swatch.column - source[column].column))
        target.setFocus(Qt.FocusReason.TabFocusReason)
        self._scroll.ensureWidgetVisible(target, 0, 0)

    def _auto_color(self) -> QColor:
        return (
            QColor(self._auto_override)
            if self._auto_override is not None
            else QColor(get_foreground(self._active_theme))
        )

    def trigger_widget(self) -> Button | None:
        """返回内置触发按钮。关闭内置按钮时返回 None。"""
        return self._trigger

    def value(self) -> QColor:
        """返回当前解析后的颜色。"""
        return QColor(self._value)

    def is_automatic(self) -> bool:
        """返回自动色是否开启。"""
        return self._automatic

    def set_value(self, value: QColor | str | None) -> None:
        """设置颜色，传 None 启用自动色。"""
        self._set_value(value)

    def _set_value(self, value: QColor | str | None) -> QColor:
        color = self._auto_color() if value is None else self._parse_color(value)
        was_automatic = self._automatic
        self._automatic = value is None
        self._value = color
        self._refresh()
        if self._picker is not None and self._picker.is_open():
            with QSignalBlocker(self._picker):
                self._picker.set_value(color)
        if was_automatic != self._automatic:
            self.automatic_changed.emit(self._automatic)
        self._publish_color(self._value)
        return color

    def _publish_color(self, color: QColor) -> None:
        """发布与上一次预览不同的颜色。"""
        if self._current_color != color:
            self._current_color = QColor(color)
            self.value_changed.emit(ColorValue(color))

    def set_theme(self, theme: str) -> None:
        """设置主题并同步自动颜色。"""
        self._theme = theme
        if theme == "auto":
            ThemeProvider.instance().register(self)
        else:
            provider = ThemeProvider.peek()
            if provider is not None:
                provider.unregister(self)
            self._apply_provider_theme(theme)
        if self._trigger is not None:
            self._trigger.set_theme(theme)
        if not self._panel_ready:
            return
        for widget in (
            self._auto,
            self._auto_label,
            self._more,
            self._more_arrow,
            self._popover,
            self._scroll,
            *self._grids,
            *self._labels,
            *self._section_buttons,
        ):
            widget.set_theme(theme)
        if self._picker is not None:
            self._picker.set_theme(theme)

    def _apply_provider_theme(self, theme: str) -> None:
        self._active_theme = theme
        if self._automatic:
            self.set_value(None)
        else:
            self._refresh()

    def _refresh(self) -> None:
        if self._trigger is not None:
            set_color_trigger_icon(
                self._trigger,
                self._value,
                self._active_theme,
                swatch_side=self._trigger_swatch_side,
            )
            self._trigger.setToolTip(self._color_label(self._value))
        if not self._panel_ready:
            return
        foreground = get_foreground(self._active_theme)
        label_qss = f"QLabel {{ color: {foreground}; background: transparent; }}"
        for label in (self._auto_label, self._more_label):
            if label.styleSheet() != label_qss:
                label.setStyleSheet(label_qss)
        self._auto_swatch.set_theme(self._active_theme)
        self._auto_swatch.set_color(self._auto_color())
        self._auto.setChecked(self._automatic)
        selected = self._automatic
        for row in self._rows:
            for swatch in row:
                checked = not selected and swatch.color.rgba() == self._value.rgba()
                selected |= checked
                if swatch.selected != checked or swatch.theme != self._active_theme:
                    swatch.selected = checked
                    swatch.theme = self._active_theme
                    swatch.update()

    def is_open(self) -> bool:
        """返回色板是否已经打开。"""
        return self._panel_ready and self._popover.is_open()

    def open(self, near: QWidget | None = None) -> None:
        """在指定控件旁打开色板。

        Args:
            near: 可见的锚点控件。省略时使用内置按钮。
        """
        anchor = near if near is not None else self._trigger
        if not self.isEnabled() or anchor is None or not isValid(anchor) or not anchor.isVisible():
            return
        self._ensure_panel()
        if not self._rows and self._auto.isHidden() and self._more.isHidden():
            return
        if self._anchor is not None:
            if anchor is not self._anchor:
                self._pending_more = False
                self._next_anchor = anchor
                self._popover.close()
                return
            if not self._popover.is_closing():
                return
        else:
            self._anchor = anchor
            anchor.installEventFilter(self)
        self._pending_more = False
        self._next_anchor = None
        self._fit_palette(anchor)
        self._popover.open(near=anchor)
        if self._anchor is not anchor or self._popover.is_closing():
            return
        self._popover.activateWindow()
        target = next((swatch for row in self._rows for swatch in row if swatch.selected), None)
        if target is None:
            target = (
                self._auto
                if self._auto.isVisible()
                else self._rows[0][0]
                if self._rows
                else self._more
            )
        target.setFocus(Qt.FocusReason.PopupFocusReason)
        self._scroll.ensureWidgetVisible(target, 0, 0)

    def _fit_palette(self, anchor: QWidget) -> None:
        """按触发器所在屏幕的可用空间限制色板视口。

        Args:
            anchor: 触发色板弹层的控件。
        """
        bounds = popup_area(anchor, self._popover.frame_margins())
        hint = self._scroll.content().sizeHint()
        scrollbar_width = (
            self._scroll.verticalScrollBar().sizeHint().width()
            if hint.height() > bounds.height()
            else 0
        )
        self._scroll.setFixedSize(
            max(1, min(bounds.width(), hint.width() + scrollbar_width)),
            max(1, min(bounds.height(), hint.height())),
        )

    def close(self) -> bool:
        """收起色板并把焦点交回当前锚点。"""
        self._pending_more = False
        self._next_anchor = None
        anchor = self._anchor
        if self._panel_ready:
            self._popover.close()
        if (
            anchor is not None
            and isValid(anchor)
            and anchor.isVisible()
            and (self._anchor is None or self._popover.is_closing())
        ):
            anchor.setFocus(Qt.FocusReason.PopupFocusReason)
        return True

    def _toggle(self) -> None:
        if self.is_open() and not self._popover.is_closing():
            self.close()
        else:
            self.open()

    def _choose_automatic(self) -> None:
        self._select_color(None)

    def _choose_swatch(self, swatch: _PaletteSwatch) -> None:
        self._select_color(swatch.color)

    def _select_color(self, value: _ColorValue | None) -> None:
        """提交用户确认的色块、自动色或自定义颜色。"""
        color = self._set_value(value)
        self.close()
        self.color_selected.emit(ColorValue(color))

    def _open_more(self) -> None:
        self._next_anchor = None
        self._pending_more = True
        self._popover.close()

    def _closed(self) -> None:
        anchor, self._anchor = self._anchor, None
        open_more, self._pending_more = self._pending_more, False
        if anchor is not None and isValid(anchor):
            anchor.removeEventFilter(self)
        self.closed.emit()
        if self._anchor is not None:
            return
        if self._next_anchor is not None:
            # 等当前弹层完成隐藏和动画清理，再用新的锚点打开。
            QTimer.singleShot(0, self, self._open_next_anchor)
            return
        if not open_more or anchor is None or not isValid(anchor) or not anchor.isVisible():
            return
        show_alpha = self._show_alpha or self._value.alpha() != 255
        if self._picker is None or self._picker_alpha != show_alpha:
            if self._picker is not None:
                self._picker.close()
                self._picker.deleteLater()
            self._picker_alpha = show_alpha
            self._picker = ColorPicker(
                self._value,
                show_trigger=False,
                presentation=self._custom_presentation,
                show_alpha=show_alpha,
                hex_format=self._hex_format,
                disable_animation=self._disable_animation,
                theme=self._theme,
                parent=self,
            )
            self._picker.value_changed.connect(self._preview_custom_color)
            self._picker.color_selected.connect(self._select_color)
        with QSignalBlocker(self._picker):
            self._picker.set_value(self._value)
        self._picker.open(near=anchor)

    def _preview_custom_color(self, color: ColorValue) -> None:
        """转发自定义选择器的实时色值。"""
        self._publish_color(color.to_qcolor())

    def _open_next_anchor(self) -> None:
        """使用切换时保留的锚点重新打开色板。"""
        anchor, self._next_anchor = self._next_anchor, None
        if anchor is not None:
            self.open(near=anchor)

    def eventFilter(self, watched, event):
        """跟随当前锚点的几何变化，在锚点隐藏时关闭色板。

        Args:
            watched: 收到事件的 Qt 对象。
            event: 需要检查的 Qt 事件。

        Returns:
            父类对该事件的处理结果。
        """
        if watched is self._anchor:
            event_type = event.type()
            if event_type == QEvent.Type.Hide:
                self.close()
            elif event_type in (QEvent.Type.Move, QEvent.Type.Resize):
                self._popover.reposition()
        return super().eventFilter(watched, event)

    def hideEvent(self, event):
        self.close()
        if self._picker is not None:
            self._picker.close()
        super().hideEvent(event)
