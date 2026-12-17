"""按显示器捕获桌面并交互采样颜色。"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import ClassVar
from weakref import ReferenceType, ref

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QImage, QPainter, QScreen
from PySide6.QtWidgets import QApplication, QHBoxLayout, QWidget
from shiboken6 import isValid

from ..._shared.color_paint import paint_swatch, set_color_trigger_icon
from ..._shared.color_selection import (
    COLOR_MODELS,
    ColorValue,
    color_channels,
    hex_text,
    normalize_color,
)
from ..._shared.overlays.native_frame import suppress_native_frame
from ...core import ThemeProvider
from ...themes.theme_values import get_foreground, get_popup_background
from ..button import Button

_COLOR_FORMATS = ("hex", "rgb", *COLOR_MODELS)
_LIVE_INTERVAL_MS = 33
_OVERLAY_FLAGS = (
    Qt.WindowType.Tool
    | Qt.WindowType.FramelessWindowHint
    | Qt.WindowType.WindowStaysOnTopHint
    | Qt.WindowType.NoDropShadowWindowHint
)


def _format_color(color: QColor, format: str) -> str:
    """将采样色转换为浮标和剪贴板共用的文本。"""
    if format == "hex":
        return hex_text(color)
    if format == "rgb":
        r, g, b, _ = color.getRgb()
        return f"rgb({r}, {g}, {b})"
    hue = max(0.0, color.hsvHueF())
    channels = color_channels(color, format, hue)
    values = [f"{round(value, 2) or 0:.2f}".rstrip("0").rstrip(".") for value in channels]
    if format == "lab":
        return f"lab({values[0]}% {values[1]} {values[2]})"
    if format == "cmyk":
        return "cmyk(" + ", ".join(f"{value}%" for value in values) + ")"
    h, s, third = values
    return f"{format}({h}, {s}%, {third}%)"


def _capture_pixel(screen: QScreen, geometry: QRect, position: QPointF) -> QColor:
    """只读取屏幕上的一个逻辑像素，保留底层像素的颜色。"""
    x = max(0, min(int(position.x()), geometry.width() - 1))
    y = max(0, min(int(position.y()), geometry.height() - 1))
    if QGuiApplication.platformName() == "cocoa":
        # Cocoa 的局部抓取接口接收虚拟桌面的全局坐标。
        x += geometry.x()
        y += geometry.y()
    image = screen.grabWindow(0, x, y, 1, 1).toImage()
    if image.isNull():
        return QColor()
    color = image.pixelColor(0, 0)
    color.setAlpha(255)
    return color


def _exclude_windows_overlay(widget: QWidget) -> bool:
    """从 Windows 桌面抓取中排除仅用于接收点击的遮罩。"""
    if sys.getwindowsversion().build < 19041:
        return False
    import ctypes
    from ctypes import wintypes

    set_affinity = ctypes.windll.user32.SetWindowDisplayAffinity
    set_affinity.argtypes = (wintypes.HWND, wintypes.DWORD)
    set_affinity.restype = wintypes.BOOL
    return bool(set_affinity(widget.winId(), 0x11))  # WDA_EXCLUDEFROMCAPTURE


@dataclass(frozen=True)
class _DesktopFrame:
    """保存一个显示器的逻辑坐标及可选的静态桌面帧。"""

    screen: QScreen
    geometry: QRect
    image: QImage | None = None

    def color_at(self, point: QPointF) -> QColor:
        """按局部逻辑坐标采样对应的物理像素。"""
        if self.image is None:
            return _capture_pixel(self.screen, self.geometry, point)
        x = min(
            self.image.width() - 1,
            max(0, int(point.x() * self.image.width() / self.geometry.width())),
        )
        y = min(
            self.image.height() - 1,
            max(0, int(point.y() * self.image.height() / self.geometry.height())),
        )
        rgb = self.image.pixelColor(x, y)
        rgb.setAlpha(255)
        return rgb


def _capture_desktop() -> list[_DesktopFrame]:
    """在覆盖层出现前读取各显示器的真实桌面。"""
    frames = []
    for screen in QGuiApplication.screens():
        geometry = screen.geometry()
        pixmap = screen.grabWindow(0)
        if not pixmap.isNull() and not geometry.isEmpty():
            frames.append(_DesktopFrame(screen, geometry, pixmap.toImage()))
    return frames


def _live_screens() -> list[_DesktopFrame]:
    """从支持即时抓取的显示器开始实时会话。"""
    frames = []
    for screen in QGuiApplication.screens():
        geometry = screen.geometry()
        frame = _DesktopFrame(screen, geometry)
        if not geometry.isEmpty() and frame.color_at(QPointF()).isValid():
            frames.append(frame)
    return frames


class _SampleTip(QWidget):
    """按实际文字宽度显示色块和格式化的色值。"""

    def __init__(self, overlay: _SamplingOverlay, theme: str, live: bool):
        flags = Qt.WindowType.Widget
        if live:
            flags = _OVERLAY_FLAGS | Qt.WindowType.WindowTransparentForInput
            flags |= Qt.WindowType.WindowDoesNotAcceptFocus
        super().__init__(overlay, flags)
        self._theme = theme
        self._color = QColor()
        self._label = ""
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        if live:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
            self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
            self.setScreen(overlay.frame.screen)

    def set_sample(self, position: QPointF, color: QColor, label: str) -> None:
        """更新提示的内容，并在屏幕边缘将提示挪到指针另一边。"""
        overlay = self.parentWidget()
        margin = 4
        font = self.font().key()
        key = (label, font, self.logicalDpiX(), self.devicePixelRatioF())
        if getattr(self, "_width_key", None) != key:
            self._width_key = key
            self._label_width = self.fontMetrics().horizontalAdvance(label) + 49
        width = min(self._label_width, max(1, overlay.width() - 8))
        height = 34
        x, y = int(position.x()), int(position.y())
        left = x + 16 if x + 16 + width <= overlay.width() - margin else x - width - 14
        top = y + 18 if y + 18 + height <= overlay.height() - margin else y - height - 8
        origin = QPoint(max(margin, left), max(margin, top))
        if self.isWindow():
            origin = overlay.mapToGlobal(origin)
        self.setGeometry(origin.x(), origin.y(), width, height)
        if self._label != label or self._color != color:
            self._label = label
            self._color = color
            self.update()
        if self.isHidden():
            self.show()

    def covers(self, position: QPointF) -> bool:
        """判断实时浮标是否还占据了当前采样位置。"""
        point = self.parentWidget().mapToGlobal(QPoint(int(position.x()), int(position.y())))
        return self.isVisible() and self.geometry().contains(point)

    def showEvent(self, event):
        suppress_native_frame(self)
        super().showEvent(event)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(QColor(128, 128, 128, 85))
            painter.setBrush(QColor(get_popup_background(self._theme)))
            painter.drawRoundedRect(rect, 7, 7)
            chip = QRectF(7, 7, 20, 20)
            paint_swatch(painter, chip, self._color, self._theme, 4)
            painter.setPen(QColor(get_foreground(self._theme)))
            painter.drawText(
                rect.adjusted(35, 0, -6, 0), Qt.AlignmentFlag.AlignVCenter, self._label
            )


class _SamplingOverlay(QWidget):
    """接收屏幕上的取色操作，按需绘制静态帧。"""

    chosen = Signal(QColor)
    sampled = Signal(QColor)
    canceled = Signal()
    cursor_requested = Signal()

    def __init__(self, frame: _DesktopFrame, theme: str, format: str, owner: QWidget):
        super().__init__(owner, _OVERLAY_FLAGS)
        self.frame = frame
        self._format = format
        self._pending_sample = False
        live = frame.image is None
        if live and QGuiApplication.platformName() == "windows":
            # Windows 会让 Alpha 为零的分层窗口放行点击，保留最小非零透明度。
            self.setWindowOpacity(1 / 255)
            self.setAutoFillBackground(True)
        else:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, live)
            self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, not live)
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName("屏幕取色")
        self.setAccessibleDescription("单击或按回车确认，按 Esc 取消")
        self.setScreen(frame.screen)
        self.setGeometry(frame.geometry)
        self._tip = _SampleTip(self, theme, live)

    def prepare_live(self) -> bool:
        """准备透明输入层，使它能接收点击且不影响颜色采样。"""
        platform = QGuiApplication.platformName()
        if platform == "windows":
            return _exclude_windows_overlay(self)
        if platform == "cocoa":
            # Cocoa 的透明窗口默认可能放行点击，显式切换原生输入状态。
            window = self.windowHandle()
            window.setFlag(Qt.WindowType.WindowTransparentForInput, True)
            window.setFlag(Qt.WindowType.WindowTransparentForInput, False)
        return True

    def show_sample(self, position: QPointF) -> None:
        """更新光标旁的色值提示。"""
        if self._pending_sample:
            return
        if self.frame.image is None and self._tip.covers(position):
            self.hide_sample()
            return
        color = self.frame.color_at(position)
        if color.isValid():
            label = (
                self._tip._label
                if color == self._tip._color
                else _format_color(color, self._format)
            )
            self._tip.set_sample(position, color, label)
            self.sampled.emit(color)
        else:
            self.hide_sample()

    def hide_sample(self) -> None:
        """在指针移出当前显示器时隐藏色值提示。"""
        self._tip.hide()

    def confirm_at(self, position: QPointF) -> None:
        """在确认时重新取样，等待可能遮住该像素的旧浮标移开。"""
        if self._pending_sample:
            return
        if self.frame.image is None and self._tip.covers(position):
            self._pending_sample = True
            self.hide_sample()
            QTimer.singleShot(_LIVE_INTERVAL_MS, self, lambda: self._emit_sample(position))
        else:
            self._emit_sample(position)

    def _emit_sample(self, position: QPointF) -> None:
        self._pending_sample = False
        if self.isVisible():
            self.chosen.emit(self.frame.color_at(position))

    def paintEvent(self, event):
        if (image := self.frame.image) is not None:
            with QPainter(self) as painter:
                painter.drawImage(QRectF(self.rect()), image, QRectF(image.rect()))

    def mouseMoveEvent(self, event):
        if self.frame.image is not None:
            self.show_sample(event.position())
        event.accept()

    def leaveEvent(self, event):
        self.hide_sample()
        super().leaveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.confirm_at(event.position())
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self.canceled.emit()
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.canceled.emit()
            event.accept()
        elif event.key() in (Qt.Key.Key_Enter, Qt.Key.Key_Return, Qt.Key.Key_Space):
            self.cursor_requested.emit()
            event.accept()
        else:
            super().keyPressEvent(event)


class ScreenColorPicker(QWidget):
    """从真实桌面选择一个像素颜色。

    Attributes:
        color_selected: 每次确认时发出的 ColorValue，即使颜色相同。
        value_changed: 光标下的颜色实时变化时发出的 ColorValue，取消时恢复到上次确认色。
        canceled: 激活的取色会话被取消时发出。
        failed: 无法取得屏幕图像时发出原因。
    """

    color_selected = Signal(object)
    value_changed = Signal(object)
    canceled = Signal()
    failed = Signal(str)
    _current: ClassVar[ReferenceType[ScreenColorPicker] | None] = None

    def __init__(
        self,
        value: QColor | str = "#006FEE",
        *,
        text: str = "",
        show_trigger: bool = True,
        live: bool = False,
        color_format: str = "hex",
        copy: bool = False,
        is_disabled: bool = False,
        theme: str = "auto",
        parent: QWidget | None = None,
    ):
        """创建屏幕取色器及可选的取色入口。

        Args:
            value: 初始 QColor、ColorValue、六位 HEX 或八位 ARGB。
            text: 触发按钮的可选文字。默认只显示色块和滴管。
            show_trigger: 是否创建内置取色按钮。
            live: 是否即时读取光标下的像素。默认使用一帧静态画面。
            color_format: 浮标和复制使用的格式，支持 hex、rgb、cmyk、hsl、hsb 和 lab。
            copy: 是否在确认时把色值写入剪贴板。
            is_disabled: 初始是否禁用。
            theme: auto、light 或 dark。
            parent: Qt 父组件。

        Raises:
            ValueError: 初始颜色或显示格式无效。
        """
        super().__init__(parent)
        self._value = normalize_color(value, False)
        self._current_color = QColor(self._value)
        color_format = color_format.casefold()
        if color_format == "l*a*b*":
            color_format = "lab"
        if color_format not in _COLOR_FORMATS:
            raise ValueError(f"不支持的屏幕取色格式：{color_format!r}")
        self._color_format = color_format
        self._live = live
        self._copy = copy
        self._theme = theme
        self._active_theme = ThemeProvider.instance().current_theme if theme == "auto" else theme
        self._overlays: list[_SamplingOverlay] = []
        self._session_host: QWidget | None = None
        self._return_focus: QWidget | None = None
        self._live_timer = QTimer(self)
        self._live_timer.setInterval(_LIVE_INTERVAL_MS)
        self._live_timer.timeout.connect(self._update_live_sample)
        self._trigger: Button | None = None
        if show_trigger:
            self._trigger = Button(
                text,
                color="default",
                variant="flat",
                theme=theme,
                parent=self,
            )
            self._trigger.setAccessibleName(text or "屏幕取色")
            self._trigger.clicked.connect(self.start)
            row = QHBoxLayout(self)
            row.setContentsMargins(0, 0, 0, 0)
            row.addWidget(self._trigger)
        else:
            self.hide()
        self.setDisabled(is_disabled)
        if theme == "auto":
            ThemeProvider.instance().register(self)
        else:
            self._refresh()

    def trigger_widget(self) -> Button | None:
        """返回内置取色按钮。关闭内置按钮时返回 None。"""
        return self._trigger

    def value(self) -> QColor:
        """返回最近选择的颜色副本。"""
        return QColor(self._value)

    def set_value(self, value: QColor | str) -> None:
        """更新当前颜色和内置预览。"""
        color = normalize_color(value, False)
        if self._value != color:
            self._value = color
            self._refresh()
        self._publish_color(color)

    def _publish_color(self, color: QColor) -> None:
        """只在取色浮标或提交值的颜色实际变化时发送信号。"""
        if self._current_color != color:
            self._current_color = QColor(color)
            self.value_changed.emit(ColorValue(color))

    def set_theme(self, theme: str) -> None:
        """同步触发器与预览的主题。"""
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

    def _apply_provider_theme(self, theme: str) -> None:
        self._active_theme = theme
        self._refresh()

    def _refresh(self) -> None:
        if self._trigger is not None:
            set_color_trigger_icon(
                self._trigger, self._value, self._active_theme, glyph="lucide--pipette"
            )
            self._trigger.setToolTip(_format_color(self._value, self._color_format))

    def is_active(self) -> bool:
        """返回屏幕取色会话是否在运行。"""
        return bool(self._overlays)

    def start(self) -> bool:
        """抓取桌面并进入取色，返回是否成功进入会话。"""
        if self._overlays or not self.isEnabled():
            return False
        previous = self._current() if self._current is not None else None
        if previous is not None and isValid(previous):
            previous.cancel()
        frames = _live_screens() if self._live else _capture_desktop()
        if not frames:
            self.failed.emit("无法读取桌面像素，请检查系统屏幕录制权限或显示后端。")
            return False

        focus = self._trigger
        if focus is None or not focus.isVisible():
            focus = QApplication.focusWidget()
        self._return_focus = focus
        host = self.window()
        if host is self and focus is not None:
            host = focus.window()
        if host is not self:
            self._session_host = host
            host.installEventFilter(self)

        ScreenColorPicker._current = ref(self)
        cursor = QCursor.pos()
        active = None
        for frame in frames:
            overlay = _SamplingOverlay(frame, self._active_theme, self._color_format, self)
            self._overlays.append(overlay)
            overlay.chosen.connect(self._choose)
            overlay.sampled.connect(self._publish_color)
            overlay.canceled.connect(self.cancel)
            overlay.cursor_requested.connect(self._choose_cursor)
            frame.screen.geometryChanged.connect(self._screen_changed)
            if frame.geometry.contains(cursor):
                active = overlay
            overlay.show()
        QGuiApplication.instance().screenRemoved.connect(self._screen_changed)
        if self._live and not all(overlay.prepare_live() for overlay in self._overlays):
            self._end()
            self.failed.emit("当前 Windows 桌面无法排除取色遮罩，请使用静态取色。")
            return False
        active = active or self._overlays[0]
        active.raise_()
        active.activateWindow()
        active.setFocus(Qt.FocusReason.PopupFocusReason)
        if self._live:
            self._live_timer.start()
            self._update_live_sample()
        elif active.frame.geometry.contains(cursor):
            active.show_sample(QPointF(cursor - active.frame.geometry.topLeft()))
        return True

    def _update_live_sample(self) -> None:
        """即使指针保持不动，也读取当前像素并更新浮标。"""
        cursor = QCursor.pos()
        active = None
        for overlay in self._overlays:
            if active is None and overlay.frame.geometry.contains(cursor):
                active = overlay
            else:
                overlay.hide_sample()
        if active is not None:
            active.show_sample(QPointF(cursor - active.frame.geometry.topLeft()))

    def _choose_cursor(self) -> None:
        cursor = QCursor.pos()
        for overlay in self._overlays:
            frame = overlay.frame
            if frame.geometry.contains(cursor):
                overlay.confirm_at(QPointF(cursor - frame.geometry.topLeft()))
                return

    def _choose(self, color: QColor) -> None:
        if not self._end():
            return
        if not color.isValid():
            self._publish_color(self._value)
            self.failed.emit("无法读取确认位置的桌面像素。")
            return
        if self._copy:
            QGuiApplication.clipboard().setText(_format_color(color, self._color_format))
        self.set_value(color)
        self.color_selected.emit(ColorValue(color))

    def _screen_changed(self, *_args) -> None:
        self.cancel()

    def _end(self) -> bool:
        if not self._overlays:
            return False
        self._live_timer.stop()
        overlays, self._overlays = self._overlays, []
        ScreenColorPicker._current = None
        host, self._session_host = self._session_host, None
        focus, self._return_focus = self._return_focus, None
        if host is not None and isValid(host):
            host.removeEventFilter(self)
        app = QGuiApplication.instance()
        if app is not None:
            app.screenRemoved.disconnect(self._screen_changed)
        for overlay in overlays:
            if isValid(overlay.frame.screen):
                overlay.frame.screen.geometryChanged.disconnect(self._screen_changed)
            overlay.hide_sample()
            overlay.hide()
            overlay.deleteLater()
        if focus is not None and isValid(focus) and focus.isVisible():
            focus.window().activateWindow()
            focus.setFocus(Qt.FocusReason.PopupFocusReason)
        return True

    def cancel(self) -> None:
        """取消活动会话并释放桌面帧。"""
        if self._end():
            self._publish_color(self._value)
            self.canceled.emit()

    def eventFilter(self, watched, event):
        """在宿主隐藏时取消屏幕取色会话。

        Args:
            watched: 收到事件的 Qt 对象。
            event: 需要检查的 Qt 事件。

        Returns:
            父类对该事件的处理结果。
        """
        if watched is self._session_host and event.type() == QEvent.Type.Hide:
            self.cancel()
        return super().eventFilter(watched, event)

    def hideEvent(self, event):
        self.cancel()
        super().hideEvent(event)
