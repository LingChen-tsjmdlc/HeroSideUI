"""支持弹层与独立窗口的颜色选择器。"""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QWidget
from shiboken6 import isValid

from ..._shared.color_paint import set_color_trigger_icon
from ..._shared.color_selection import (
    COLOR_MODELS,
    HEX_FORMATS,
    ColorValue,
    hex_text,
    normalize_color,
)
from ..._shared.overlays.bounds import popup_area
from ...animation import tween_value
from ...core import ThemeProvider
from ...themes.theme_values import get_content_background
from ..button import Button
from ..popover import Popover
from ..window import Window
from ._editor import ColorEditor


class _PickerPopover(Popover):
    """让编辑器坐在内容面上，保留标准输入框的填充色。"""

    closing = Signal()

    def _bg_color(self) -> QColor:
        return QColor(get_content_background(self._theme))

    def close(self):
        """在淡出开始时通知触发按钮，涵盖点击外部等关闭路径。"""
        if self.is_open() and not self.is_closing():
            self.closing.emit()
        super().close()


class _PickerWindow(Window):
    """复用 Window 的标题栏并统一处理关闭。"""

    hidden = Signal()

    def hideEvent(self, event):
        super().hideEvent(event)
        self.hidden.emit()


class ColorPicker(QWidget):
    """通过色域、滑块或颜色通道精确编辑颜色。

    Attributes:
        value_changed: 当前颜色实时变化时发出的 ColorValue，取消时恢复到提交色。
        color_selected: 每次确认时发出的 ColorValue，即使与上次确认色相同。
        preview_changed: 草稿变化时发出 QColor，取消时恢复到提交色。
        opened: 调色面板打开时发出。
        closed: 调色面板关闭时发出。
    """

    value_changed = Signal(object)
    color_selected = Signal(object)
    preview_changed = Signal(QColor)
    opened = Signal()
    closed = Signal()

    def __init__(
        self,
        value: QColor | str = "#006FEE",
        *,
        text: str = "",
        title: str = "自定义颜色",
        show_trigger: bool = True,
        presentation: str = "window",
        placement: str = "bottom-start",
        show_alpha: bool = False,
        professional: bool = False,
        show_mode_switch: bool = True,
        color_models: Iterable[str] = COLOR_MODELS,
        hex_format: str = "rgb",
        slider_track_thickness: int = 14,
        is_disabled: bool = False,
        disable_animation: bool = False,
        theme: str = "auto",
        parent: QWidget | None = None,
    ):
        """创建颜色选择器及其可选的色块按钮。

        Args:
            value: 初始 QColor、ColorValue、六位 HEX 或八位 ARGB。
            text: 触发按钮的可选文字。默认只显示色块和箭头。
            title: 编辑面板及独立窗口的标题。
            show_trigger: 是否创建内置触发按钮。
            presentation: 编辑面板容器，window 或 popover。
            placement: 弹层的首选方向。
            show_alpha: 是否允许编辑透明度。
            professional: 是否初始显示专业通道与色域切换。
            show_mode_switch: 是否显示专业模式开关。
            color_models: 专业模式可用模型及显示顺序。
            hex_format: 初始 HEX 格式，rgb、rgba 或 argb。
            slider_track_thickness: 明度与透明度滑轨的逻辑像素厚度。
            is_disabled: 初始是否禁用。
            disable_animation: 是否关闭组件的开关动画。
            theme: auto、light 或 dark。
            parent: Qt 父组件。

        Raises:
            ValueError: 容器、颜色模型、HEX 格式或初始颜色无效。
        """
        super().__init__(parent)
        if presentation not in ("popover", "window"):
            raise ValueError("颜色选择器容器必须为 popover 或 window")
        if hex_format not in HEX_FORMATS:
            raise ValueError("HEX 格式必须为 rgb、rgba 或 argb")
        if slider_track_thickness < 1:
            raise ValueError("颜色选择器滑轨厚度必须大于 0")
        models = tuple(dict.fromkeys(color_models))
        if any(model not in COLOR_MODELS for model in models):
            raise ValueError("颜色模型必须为 hsb、hsl、lab 或 cmyk")

        self._value = normalize_color(value, show_alpha)
        self._last_preview = QColor(self._value)
        self._active = False
        self._show_alpha = show_alpha
        self._origin: QWidget | None = None
        self._visibility_source: QWidget | None = None
        self._presentation = presentation
        self._theme = theme
        self._disable_animation = disable_animation
        self._arrow_expanded = False
        self._arrow_angle = 0.0
        self._trigger: Button | None = None
        if show_trigger:
            self._trigger = Button(
                text,
                color="default",
                variant="flat",
                theme=theme,
                disable_animation=disable_animation,
            )
            self._trigger.setAccessibleName(text or "颜色选择器")
            self._trigger.clicked.connect(self._toggle)
            layout = QHBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(self._trigger)
        else:
            self.hide()

        self._editor_widget: ColorEditor | None = None
        self._container_widget: _PickerPopover | _PickerWindow | None = None
        self._placement = placement
        self._editor_options = dict(
            title=title,
            show_alpha=show_alpha,
            professional=professional,
            show_mode_switch=show_mode_switch,
            color_models=models,
            hex_format=hex_format,
            slider_track_thickness=slider_track_thickness,
            theme=theme,
            disable_animation=disable_animation,
        )
        self.setDisabled(is_disabled)
        if theme == "auto":
            ThemeProvider.instance().register(self)
        else:
            self._apply_provider_theme(theme)

    @property
    def _editor(self) -> ColorEditor:
        """在首次打开或访问编辑器时创建并复用面板。"""
        self._ensure_panel()
        return self._editor_widget

    @property
    def _container(self) -> _PickerPopover | _PickerWindow:
        """返回编辑器共用的稳定容器。"""
        self._ensure_panel()
        return self._container_widget

    def _ensure_panel(self) -> None:
        """物化当前颜色和主题对应的编辑面板。"""
        if self._editor_widget is not None:
            return
        if self._presentation == "popover":
            container = _PickerPopover(
                placement=self._placement,
                parent=self,
                theme=self._theme,
                disable_animation=self._disable_animation,
                trigger_scale_on_open=False,
            )
            editor_parent = container
        else:
            container = _PickerWindow(
                parent=self,
                theme=self._theme,
                width=430,
                height=460,
                min_width=365,
                show_minimize=False,
                show_maximize=False,
                show_close=False,
                resizable=False,
            )
            container.setWindowTitle(self._editor_options["title"])
            editor_parent = container.content_widget()
        try:
            editor = ColorEditor(**self._editor_options, parent=editor_parent)
            container.set_content(editor)
            editor.begin(self._value)
            editor.apply_swatch_theme(self._active_theme)
        except Exception:
            container.deleteLater()
            raise
        self._container_widget = container
        self._editor_widget = editor
        editor.preview_changed.connect(self._preview)
        editor.accepted.connect(self._accept)
        editor.rejected.connect(self.close)
        editor.size_changed.connect(self._fit_container)
        if self._presentation == "popover":
            if self._trigger is not None:
                container.attach(self._trigger, event="manual")
                container.closing.connect(self._collapse_arrow)
            container.closed.connect(self._finish)
        else:
            container.hidden.connect(self._finish)
        self._escape = QShortcut(QKeySequence(Qt.Key.Key_Escape), editor)
        self._escape.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._escape.activated.connect(self.close)

    def trigger_widget(self) -> Button | None:
        """返回内置触发按钮。关闭内置按钮时返回 None。"""
        return self._trigger

    def value(self) -> QColor:
        """返回已提交颜色的副本。"""
        return QColor(self._value)

    def set_value(self, value: QColor | str) -> None:
        """更新已提交的颜色，并以新颜色重建当前草稿。"""
        color = normalize_color(value, self._show_alpha)
        changed = self._value != color
        self._value = color
        if self._editor_widget is not None:
            self._editor_widget.begin(color)
        self._refresh_trigger()
        self._publish_color(color, preview=self._active and not changed)

    def set_professional(self, enabled: bool) -> None:
        """切换专业通道显示。"""
        self._editor_options["professional"] = bool(enabled)
        if self._editor_widget is not None:
            self._editor_widget.set_professional(enabled)

    def set_theme(self, theme: str) -> None:
        """设置主题并同步所有现有子控件。"""
        self._theme = theme
        self._editor_options["theme"] = theme
        if theme == "auto":
            ThemeProvider.instance().register(self)
        else:
            provider = ThemeProvider.peek()
            if provider is not None:
                provider.unregister(self)
            self._apply_provider_theme(theme)
        if self._container_widget is not None:
            self._container_widget.set_theme(theme)
        if self._trigger is not None:
            self._trigger.set_theme(theme)
        if self._editor_widget is not None:
            self._editor_widget.set_theme(theme)

    def _apply_provider_theme(self, theme: str) -> None:
        self._active_theme = theme
        self._refresh_trigger()
        if self._editor_widget is not None:
            self._editor_widget.apply_swatch_theme(theme)

    def _refresh_trigger(self) -> None:
        if self._trigger is None:
            return
        self._trigger.setToolTip(
            hex_text(self._value, "rgba" if self._value.alpha() != 255 else "rgb")
        )
        set_color_trigger_icon(
            self._trigger, self._value, self._active_theme, angle=self._arrow_angle
        )

    def _rotate_arrow(self, expanded: bool) -> None:
        """在弹层开合时更新箭头，连续操作从当前角度接续。

        Args:
            expanded: 弹层是否展开。
        """
        if self._trigger is None or self._arrow_expanded == expanded:
            return
        self._arrow_expanded = expanded
        tween_value(
            self,
            "_arrow_animation",
            self._arrow_angle,
            180.0 if expanded else 0.0,
            self._set_arrow_angle,
            duration=150,
            animated=not self._disable_animation,
        )

    def _set_arrow_angle(self, angle: float) -> None:
        self._arrow_angle = angle
        set_color_trigger_icon(self._trigger, self._value, self._active_theme, angle=angle)

    def _collapse_arrow(self) -> None:
        self._rotate_arrow(False)

    def is_open(self) -> bool:
        """返回是否正在编辑草稿。"""
        return self._active

    def open(self, near: QWidget | None = None) -> None:
        """打开颜色选择器。

        Args:
            near: 定位参考控件。弹层需要可用锚点，默认为内置按钮。
                独立窗口优先在参考控件所在的窗口居中，否则使用父窗口或屏幕。
        """
        if self._active or not self.isEnabled():
            return
        origin = near if near is not None else self._trigger
        if origin is not None and not isValid(origin):
            return
        if self._presentation == "popover" and origin is None:
            return
        self._origin = origin
        ready = self._editor_widget is not None
        self._ensure_panel()
        reference = origin or self
        host = reference.window()
        source = reference if self._presentation == "popover" else host
        if source is not self:
            self._visibility_source = source
            source.installEventFilter(self)
        if ready:
            self._editor_widget.begin(self._value)
        self._last_preview = QColor(self._value)
        self._active = True
        self._fit_container()
        if self._presentation == "popover":
            self._container.open(self._origin)
            if self._container.is_open() and not self._container.is_closing():
                self._rotate_arrow(True)
        else:
            bounds = reference.screen().availableGeometry()
            center = host.frameGeometry().center() if host.isVisible() else bounds.center()
            position = center - self._container.rect().center()
            self._move_window_inside(position, bounds)
            self._container.show()
            self._container.raise_()
        self._container.activateWindow()
        self._editor.focus_plane()
        self.opened.emit()

    def _fit_container(self) -> None:
        """适配弹层可用区域，或用标题栏与编辑器高度直接调整窗口。"""
        if not self._active:
            return
        origin = self._origin
        if self._presentation == "popover":
            if origin is None or not isValid(origin):
                return
            bounds = popup_area(origin, self._container.frame_margins())
            self._editor.fit(bounds.size())
            self._container.reposition()
        else:
            window = self._container
            visible = window.isVisible()
            reference = origin if origin is not None and isValid(origin) else self
            screen = window.screen() if visible else reference.screen()
            bounds = screen.availableGeometry()
            frame_height = window.resolved_title_bar_height()
            size = self._editor.fit(QSize(bounds.width(), bounds.height() - frame_height))
            window.resize(size.width(), size.height() + frame_height)
            if visible:
                self._move_window_inside(window.pos(), bounds)

    def _move_window_inside(self, position: QPoint, bounds: QRect) -> None:
        size = self._container.size()
        x = max(bounds.left(), min(position.x(), bounds.right() - size.width() + 1))
        y = max(bounds.top(), min(position.y(), bounds.bottom() - size.height() + 1))
        self._container.move(x, y)

    def _toggle(self) -> None:
        if self._active:
            self.close()
        else:
            self.open()

    def _preview(self, color: QColor) -> None:
        if self._active:
            self._publish_color(color, preview=True)

    def _publish_color(self, color: QColor, *, preview: bool = False) -> None:
        """同步当前颜色，按需兼容旧的预览信号。

        Args:
            color: 当前可供应用预览的颜色。
            preview: 是否同时发出原有的草稿预览信号。
        """
        if self._last_preview == color:
            return
        self._last_preview = QColor(color)
        self.value_changed.emit(ColorValue(color))
        if preview and self._last_preview == color:
            self.preview_changed.emit(QColor(color))

    def _accept(self) -> None:
        if not self._active:
            return
        color = self._editor.color()
        self.set_value(color)
        self.close()
        self.color_selected.emit(ColorValue(color))

    def close(self) -> bool:
        """关闭调色面板并放弃尚未提交的草稿。"""
        if not self._active:
            return True
        origin = self._origin
        self._container.close()
        self._finish()
        if origin is not None and isValid(origin) and origin.isVisible():
            origin.setFocus(Qt.FocusReason.PopupFocusReason)
        return True

    def _finish(self) -> None:
        if not self._active:
            return
        self._active = False
        self._collapse_arrow()
        self._origin = None
        source, self._visibility_source = self._visibility_source, None
        if source is not None and isValid(source):
            source.removeEventFilter(self)
        self._publish_color(self._value, preview=True)
        self.closed.emit()

    def eventFilter(self, watched, event):
        """在弹层锚点或独立窗口的宿主隐藏时结束编辑。

        Args:
            watched: 收到事件的 Qt 对象。
            event: 需要检查的 Qt 事件。

        Returns:
            父类对该事件的处理结果。
        """
        if watched is self._visibility_source and event.type() == QEvent.Type.Hide:
            self.close()
        return super().eventFilter(watched, event)

    def hideEvent(self, event):
        if self._active:
            self.close()
        super().hideEvent(event)
