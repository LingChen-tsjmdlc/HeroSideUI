"""独立的快速启动窗口和主界面交接。"""

from __future__ import annotations

from collections.abc import Callable
from math import isfinite
from sys import modules
from typing import TYPE_CHECKING, Literal

from PySide6.QtCore import (
    QEasingCurve,
    QElapsedTimer,
    QEvent,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
    Slot,
)
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QImage,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QPixmap,
    QRegion,
    QScreen,
)
from PySide6.QtWidgets import QApplication, QWidget
from shiboken6 import isValid

from ..._shared.theme_surfaces import DEFAULT_SURFACES
from ._startup import StartupContent

if TYPE_CHECKING:
    from ._transition import Expansion

_Transition = Literal["none", "fade", "expand"]
_TRANSITIONS = ("none", "fade", "expand")


class SplashScreen(QWidget):
    """先显示品牌首帧，再接入启动进度和应用主窗口。

    Attributes:
        first_frame_ready: 首帧已完成绘制且窗口已暴露。
        entrance_finished: 内置品牌入场结束，适合开始需要占用 GUI 线程的初始化。
        content_ready: 自定义内容已挂载，参数为内容 QWidget。
        stage_changed: 阶段键变化。
        status_changed: 状态文本变化。
        progress_changed: 进度变化，None 表示未知。
        failed: 启动或交接失败，参数为说明文字。
        handoff_started: 主窗口已经暴露并完成绘制，参数为主窗口。
        closed: 启动画面关闭，参数为 finished、cancelled 或 failed。
    """

    first_frame_ready = Signal()
    entrance_finished = Signal()
    content_ready = Signal(QWidget)
    stage_changed = Signal(str)
    status_changed = Signal(str)
    progress_changed = Signal(object)
    failed = Signal(str)
    handoff_started = Signal(QWidget)
    closed = Signal(str)

    def __init__(
        self,
        *,
        size: tuple[int, int] = (480, 280),
        screen: QScreen | None = None,
        theme: Literal["auto", "light", "dark"] = "auto",
        background: QColor | str | None = None,
        foreground: QColor | str | None = None,
        title: str | None = None,
        subtitle: str = "",
        logo: QImage | QPixmap | None = None,
        animate_logo: bool = False,
        animate_text: bool = False,
        entrance_duration: int = 250,
        logo_glow: bool = True,
        logo_glow_radius: float = 20.0,
        first_frame: QImage | QPixmap | None = None,
        image_fit: Literal["contain", "cover"] = "contain",
        content_mode: Literal["default", "custom"] = "default",
        content_factory: Callable[[SplashScreen], QWidget] | None = None,
        show_status: bool = False,
        show_progress: bool = False,
        transition: _Transition = "expand",
        transition_duration: int = 600,
        transition_scale: float = 0.9,
        blur_radius: float = 8.0,
        fade_out_ms: int = 0,
        disable_animation: bool = False,
        parent: QWidget | None = None,
    ):
        """创建可在 Provider 初始化之前显示的启动窗口。

        Args:
            size: 初始宽高，单位为逻辑像素。
            screen: 指定屏幕，省略时随父窗口或主屏幕。
            theme: 启动窗口的主题，auto 跟随应用调色板。
            background: 显式覆盖窗口底色。
            foreground: 显式覆盖内置文字色。
            title: 产品名称，None 使用应用显示名。
            subtitle: 可选品牌说明。
            logo: 已准备好的品牌标志。
            animate_logo: 是否播放标志从中心缩放淡入的动画。
            animate_text: 是否播放标题和副标题同步上浮的动画。
            entrance_duration: 内置品牌元素的入场时长，单位为毫秒。
            logo_glow: 是否在标志后绘制彩色背光。
            logo_glow_radius: 背光的模糊半径，单位为逻辑像素。
            first_frame: 可选全幅首帧图。
            image_fit: 全幅图适配方式。
            content_mode: 内置布局或全窗空槽。
            content_factory: 首帧后在 GUI 线程创建整窗内容的工厂。
            show_status: 内置布局显示状态文字。
            show_progress: 内置布局显示进度条及百分比。
            transition: 关闭方式，支持 none、fade、expand。
            transition_duration: 扩张或淡出的时长，单位为毫秒。
            transition_scale: 扩张退场时内容缩放系数。
            blur_radius: 扩张退场时最大模糊半径，单位为逻辑像素。
            fade_out_ms: 单独指定淡出时长；大于零且 transition 为 none 时启用淡出。
            disable_animation: 同时关闭入场、交接和内置进度动画。
            parent: 可选 Qt 所有者。

        Raises:
            ValueError: 尺寸、颜色、样式或动画参数无效。
        """
        if (
            len(size) != 2
            or any(type(length) is not int or length <= 0 for length in size)
            or theme not in ("auto", "light", "dark")
            or content_mode not in ("default", "custom")
            or image_fit not in ("contain", "cover")
            or transition not in _TRANSITIONS
        ):
            raise ValueError("invalid SplashScreen size, theme, content or transition")
        if (
            type(transition_duration) is not int
            or type(fade_out_ms) is not int
            or not 0 <= transition_duration <= 2_147_483_647
            or not 0 <= fade_out_ms <= 2_147_483_647
            or not 0 < transition_scale <= 1
            or not 0 <= blur_radius <= 32
        ):
            raise ValueError("invalid SplashScreen transition duration, scale or blur")
        if (
            type(entrance_duration) is not int
            or not 0 <= entrance_duration <= 2_147_483_647
            or not 0 <= logo_glow_radius <= 64
        ):
            raise ValueError("invalid SplashScreen entrance duration or logo glow radius")
        self._background_override = QColor(background) if background is not None else None
        self._foreground_override = QColor(foreground) if foreground is not None else None
        if any(
            color is not None and not color.isValid()
            for color in (self._background_override, self._foreground_override)
        ):
            raise ValueError("invalid SplashScreen color")

        flags = (
            Qt.WindowType.SplashScreen
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        super().__init__(parent, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        app = QApplication.instance()
        self._theme_mode = theme
        self._custom = content_mode == "custom" or content_factory is not None
        self._content_factory = content_factory
        self._content = None
        self._enable_status = show_status
        self._enable_progress = show_progress
        self._disable_animation = disable_animation
        self._transition = "fade" if transition == "none" and fade_out_ms else transition
        self._duration = transition_duration
        self._fade_duration = fade_out_ms or transition_duration
        self._scale = transition_scale
        self._blur = blur_radius
        self._stage = ""
        self._status = ""
        self._progress = None
        self._painted = False
        self._ready = False
        self._mounted = False
        self._closed = False
        self._result = "cancelled"
        self._error = None
        self._main_window = None
        self._mode: _Transition = "none"
        self._expansion: Expansion | None = None
        self._waiting_preview = False
        self._source_hidden = False
        self._transition_animation = None
        self._restore_native_transitions = None
        self._main_painted = False
        self._handoff_clock = QElapsedTimer()
        self._startup = StartupContent(
            self,
            app.applicationDisplayName() if title is None else title,
            subtitle,
            logo,
            first_frame,
            image_fit,
            animate_logo=animate_logo and not disable_animation,
            animate_text=animate_text and not disable_animation,
            entrance_duration=entrance_duration,
            glow_radius=logo_glow_radius if logo_glow else 0,
        )
        self._startup.set_custom(self._custom, False)
        self._startup.entrance_finished.connect(self._queue_entrance_completion)
        self._refresh_theme()
        self._first_timer = QTimer(self, singleShot=True)
        self._first_timer.timeout.connect(self._check_first_frame)
        self._handoff_timer = QTimer(self, interval=8)
        self._handoff_timer.timeout.connect(self._check_main_window)

        anchor = screen or (parent.screen() if parent is not None else app.primaryScreen())
        if screen is not None:
            self.setScreen(screen)
        area = anchor.availableGeometry() if anchor is not None else QRect(0, 0, 480, 280)
        initial = QRect(area.topLeft(), QSize(*size).boundedTo(area.size()))
        initial.moveCenter(area.center())
        self.setGeometry(initial)
        self._startup.setGeometry(self.rect())

    def content_widget(self) -> QWidget:
        """获取整窗的自定义内容容器。

        Returns:
            带零边距 QVBoxLayout 的 QWidget。
        """
        return self._startup.host()

    def set_content(self, widget: QWidget | None) -> None:
        """替换自定义内容并转交 Qt 所有权。

        Args:
            widget: 要放入的控件；None 清空槽并保留自定义模式。

        Raises:
            ValueError: 不能将窗口或其内容槽放进自身。
        """
        host = self.content_widget()
        if widget is host or (widget is not None and widget.isAncestorOf(host)):
            raise ValueError("invalid SplashScreen content")
        layout = host.layout()
        if widget is not self._content or not self._custom or widget is None:
            while layout.count():
                child_layout = layout.takeAt(0).layout()
                if child_layout is not None:
                    child_layout.deleteLater()
            self._content = widget
            if widget is not None:
                layout.addWidget(widget)
                widget.show()
            for old in host.findChildren(
                QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly
            ):
                if old is not widget:
                    old.hide()
                    old.deleteLater()
            self._custom = True
            self._content_factory = None
            self._startup.set_custom(True, self._ready)
            if self._mounted and widget is not None:
                self.content_ready.emit(widget)

    @Slot(str)
    def set_stage(self, key: str) -> None:
        """更新启动阶段键。

        Args:
            key: 应用定义的稳定阶段名。
        """
        if key != self._stage:
            self._stage = key
            self.stage_changed.emit(key)

    def stage(self) -> str:
        """读取当前阶段键。

        Returns:
            阶段名，初始为空字符串。
        """
        return self._stage

    @Slot(str)
    def set_status(self, text: str) -> None:
        """更新启动状态文字。

        Args:
            text: 可展示的本地化文字。
        """
        if text != self._status:
            self._status = text
            self._startup.set_state(text, self._progress)
            self.status_changed.emit(text)

    def status(self) -> str:
        """读取当前状态说明。

        Returns:
            状态文字，初始为空字符串。
        """
        return self._status

    @Slot(object)
    def set_progress(self, value: float | None) -> None:
        """更新百分比进度并通知自定义内容。

        Args:
            value: 百分比，有限数值被夹在 0 到 100；None 表示未知。

        Raises:
            ValueError: 进度是无穷或 NaN。
        """
        if value is not None:
            if not isfinite(value):
                raise ValueError("SplashScreen progress must be finite")
            value = min(100.0, max(0.0, float(value)))
        if value != self._progress:
            self._progress = value
            self._startup.set_state(self._status, value)
            self.progress_changed.emit(value)

    def progress(self) -> float | None:
        """读取当前百分比。

        Returns:
            0 到 100 的数值，或表示未知的 None。
        """
        return self._progress

    def finish(self, main_window: QWidget, *, transition: _Transition | None = None) -> None:
        """交接给准备好的主窗口，等待实际绘制后退出。

        Args:
            main_window: 独立的主窗口。未显示时由组件显示。
            transition: 可选的本次过渡类型。

        Raises:
            ValueError: 目标无效或过渡类型不受支持。
        """
        if (
            not isinstance(main_window, QWidget)
            or not isValid(main_window)
            or main_window is self
            or not main_window.isWindow()
            or self.isAncestorOf(main_window)
        ):
            raise ValueError("SplashScreen requires a separate main window")
        mode = self._transition if transition is None else transition
        if mode not in _TRANSITIONS:
            raise ValueError("invalid SplashScreen transition")
        if self._closed or self._main_window is not None:
            return
        self._main_window = main_window
        self._error = None
        self._result = "cancelled"
        self._mode = "none" if self._disable_animation else mode
        if self._mounted:
            self._begin_handoff()

    @Slot(str)
    def fail(self, message: str) -> None:
        """报告启动失败，保留启动窗口供应用呈现错误。

        Args:
            message: 可展示的失败原因。
        """
        if self._closed or self._error == message:
            return
        self._result = "failed"
        self._error = message
        self._cancel_handoff(restore_source=True)
        self.failed.emit(message)

    def _refresh_theme(self) -> None:
        """从现有应用调色板读取主题，不启动全局 Provider。"""
        theme = self._theme_mode
        if theme == "auto":
            lightness = QApplication.palette().color(QPalette.ColorRole.Window).lightness()
            theme = "dark" if lightness < 128 else "light"
        values = modules.get("hero_side_ui.themes.theme_values")
        if values is None:
            background = DEFAULT_SURFACES["content_background"][theme]
            foreground = DEFAULT_SURFACES["foreground"][theme]
        else:
            background = values.get_content_background(theme, mark=False)
            foreground = values.get_foreground(theme, mark=False)
        self._background = self._background_override or QColor(background)
        self._border = QColor("#343438" if theme == "dark" else "#e4e4e7")
        self._startup.set_theme(theme, self._foreground_override or QColor(foreground))
        self.update()

    def changeEvent(self, event) -> None:
        """响应应用调色板变化。

        Args:
            event: Qt 变更事件。
        """
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and hasattr(self, "_startup"):
            self._refresh_theme()

    @staticmethod
    def _window_path(rect: QRectF) -> QPainterPath:
        """生成窗口圆角路径。

        Args:
            rect: 当前窗口或转场轮廓的绘制区域。

        Returns:
            与绘制区域大小一致的圆角路径。
        """
        path = QPainterPath()
        path.addRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)
        return path

    def paintEvent(self, event) -> None:
        """绘制独立的窗口表面，并预约首帧通知。

        Args:
            event: Qt 重绘事件。
        """
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            painter.fillRect(event.rect(), Qt.GlobalColor.transparent)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            path = self._window_path(QRectF(self.rect()))
            painter.fillPath(path, self._background)
            painter.strokePath(path, QPen(self._border))
        if not self._painted and self.isVisible():
            self._painted = True
            self._first_timer.start(0)

    def resizeEvent(self, event) -> None:
        """调整启动内容的圆角裁剪范围。

        Args:
            event: Qt 尺寸变化事件。
        """
        super().resizeEvent(event)
        self._startup.setGeometry(self.rect())
        path = self._window_path(QRectF(self.rect()))
        self._startup.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def showEvent(self, event) -> None:
        """在重新显示时恢复首帧会话。

        Args:
            event: Qt 显示事件。
        """
        super().showEvent(event)
        if self._source_hidden:
            return
        self._closed = False
        if self.windowOpacity() != 1.0:
            self.setWindowOpacity(1.0)
        self._startup.show()
        self._startup.set_custom(self._custom, False)
        self._startup.reset_entrance()

    def hideEvent(self, event) -> None:
        """停止已隐藏窗口的首帧与交接任务。

        Args:
            event: Qt 隐藏事件。
        """
        if self._source_hidden:
            super().hideEvent(event)
            return
        self._first_timer.stop()
        self._cancel_handoff()
        self._ready = self._painted = self._mounted = False
        super().hideEvent(event)

    def closeEvent(self, event) -> None:
        """在 Qt 完成关闭后通知调用方。

        Args:
            event: Qt 关闭事件。
        """
        super().closeEvent(event)
        if self._closed or not event.isAccepted():
            return
        self._closed = True
        result = self._result
        self._result = "cancelled"
        self._error = None
        if self._source_hidden:
            self._cancel_handoff()
            self._ready = self._painted = self._mounted = False
        QTimer.singleShot(0, self, lambda: self.closed.emit(result))

    def _check_first_frame(self) -> None:
        """等待 Qt 完成首绘及窗口暴露，再调度延迟内容。"""
        if not self.isVisible() or self._closed:
            return
        handle = self.windowHandle()
        if handle is None or not handle.isExposed():
            self._first_timer.start(8)
            return
        self._ready = True
        self.first_frame_ready.emit()
        QTimer.singleShot(0, self, self._mount_content)

    def _mount_content(self) -> None:
        """挂载品牌自定义内容并同步已有的启动状态。"""
        if self._closed or not self._ready or self._mounted:
            return
        factory, self._content_factory = self._content_factory, None
        if factory is not None:
            try:
                widget = factory(self)
                if not isinstance(widget, QWidget):
                    raise TypeError("content_factory must return QWidget")
                if self.isVisible() and not self._closed:
                    self.set_content(widget)
            except Exception as error:
                self.fail(str(error) or type(error).__name__)
        if self._closed or not self.isVisible():
            return
        self._startup.set_custom(self._custom, True)
        self._mounted = True
        slot = self._startup.host() if self._custom else None
        if slot is not None and slot.layout().count():
            widget = self._content
            self.content_ready.emit(widget if widget is not None and isValid(widget) else slot)
        if self._main_window is not None:
            self._begin_handoff()
        elif not self._closed and self.isVisible():
            self._startup.play_entrance()

    def _queue_entrance_completion(self) -> None:
        """在动画时钟回调之外处理入场完成。"""
        QTimer.singleShot(0, self, self._complete_entrance)

    def _complete_entrance(self) -> None:
        """先绘制品牌终态，再挂载会占用 GUI 线程的控件。"""
        if self._closed or not self._mounted or self._main_window is not None:
            return
        self._startup.repaint()
        self.entrance_finished.emit()
        if not self._closed and self.isVisible() and not self._custom and self._main_window is None:
            self._startup.enable_details(
                self._enable_status, self._enable_progress, self._disable_animation
            )

    def _begin_handoff(self) -> None:
        """准备主窗口最终矩形及可选的扩张快照。"""
        main = self._main_window
        if not self.isVisible() or self._handoff_timer.isActive() or self._expansion is not None:
            return
        if main is None or not isValid(main):
            self.fail("主窗口已销毁")
            return
        main.ensurePolished()
        if main.layout() is not None:
            main.layout().activate()
        special_state = main.isMaximized() or main.isFullScreen()
        position_controlled = not QGuiApplication.platformName().startswith("wayland")
        if (
            position_controlled
            and not main.isVisible()
            and not special_state
            and not main.testAttribute(Qt.WidgetAttribute.WA_Moved)
        ):
            area = self.screen().availableGeometry()
            geometry = main.geometry()
            geometry.moveCenter(area.center())
            main.move(geometry.topLeft())
        if (
            self._mode != "expand"
            or not self._duration
            or main.isVisible()
            or special_state
            or not position_controlled
        ):
            self._show_main_window()
            return

        from ..._shared.overlays.native_frame import suspend_native_window_transitions
        from ._transition import Expansion

        # Windows 在启动画面仍可见时准备隐藏的主窗口句柄。
        self._restore_native_transitions = suspend_native_window_transitions(main)
        expansion = Expansion(
            self._startup,
            main,
            self.geometry(),
            main.geometry(),
            self._scale,
            self._blur,
            path_for=self._window_path,
            background=self._background,
            border=self._border,
        )
        self._expansion = expansion
        self._waiting_preview = True
        self.destroyed.connect(expansion.deleteLater)
        expansion.first_frame_ready.connect(self._start_expansion)
        # 临时窗口的生命周期仅覆盖本次交接，关闭前一直抑制系统显隐过渡。
        suspend_native_window_transitions(expansion)
        # Cocoa 可能在 show() 返回前通知首帧，计时器须提前启动供回调停止。
        self._handoff_clock.start()
        self._handoff_timer.start()
        expansion.show()

    def _start_expansion(self) -> None:
        """转场窗口画出同一帧后移交可见画面。"""
        expansion = self._expansion
        if expansion is None or not self.isVisible() or not self._waiting_preview:
            return
        from ..._shared.overlays.native_frame import flush_native_window_updates
        from ...animation import tween_value

        self._waiting_preview = False
        self._handoff_timer.stop()
        flush_native_window_updates()
        self._source_hidden = True
        self.hide()
        tween_value(
            self,
            "_transition_animation",
            0.0,
            1.0,
            expansion.set_progress,
            duration=self._duration,
            easing=QEasingCurve.Type.Linear,
            on_finished=self._show_main_window,
        )

    def _show_main_window(self) -> None:
        """显示主窗口并等待其第一个可用帧。"""
        main = self._main_window
        if main is None or not isValid(main):
            self.fail("主窗口已销毁")
            return
        cover = self._expansion
        animate = cover is not None or self._mode == "fade"
        if cover is not None:
            from ..._shared.overlays.native_frame import flush_native_window_updates

            # 先提交最后一张转场图，再创建或显示真实主窗口。
            cover.repaint()
            flush_native_window_updates()
        without_activation = Qt.WidgetAttribute.WA_ShowWithoutActivating
        temporarily_no_activate = (
            animate and not main.isVisible() and not main.testAttribute(without_activation)
        )
        if not main.isVisible() and animate and self._restore_native_transitions is None:
            from ..._shared.overlays.native_frame import suspend_native_window_transitions

            self._restore_native_transitions = suspend_native_window_transitions(main)
        self._main_painted = False
        main.installEventFilter(self)
        self._handoff_clock.start()
        if temporarily_no_activate:
            main.setAttribute(without_activation)
        try:
            if main.isMinimized():
                main.showNormal()
            else:
                main.show()
        finally:
            if temporarily_no_activate and isValid(main):
                main.setAttribute(without_activation, False)
        if self._main_window is not main or not isValid(main):
            return
        if animate and (cover is None or QGuiApplication.platformName() != "windows"):
            (cover or self).raise_()
        main.update()
        self._handoff_timer.start()

    def eventFilter(self, watched, event) -> bool:
        """记录主窗口真正进入绘制事件的时刻。

        Args:
            watched: 收到事件的 Qt 对象。
            event: 当前 Qt 事件。

        Returns:
            是否拦截该事件，始终交回 Qt 处理。
        """
        if watched is self._main_window and event.type() == QEvent.Type.Paint:
            self._main_painted = True
        return False

    def _check_main_window(self) -> None:
        """主窗口完成绘制后关闭或淡出启动画面。"""
        if self._waiting_preview:
            if self._handoff_clock.elapsed() > 3000:
                self.fail("转场窗口未能完成首帧绘制")
            return
        main = self._main_window
        if main is None or not isValid(main):
            self.fail("主窗口已销毁")
            return
        handle = main.windowHandle()
        if (
            not self._main_painted
            or not main.isVisible()
            or handle is None
            or not handle.isExposed()
        ):
            if self._handoff_clock.elapsed() > 3000:
                self.fail("主窗口未能完成首帧绘制")
            return
        self._handoff_timer.stop()
        main.removeEventFilter(self)
        self._result = "finished"
        self.handoff_started.emit(main)
        if self._closed or self._main_window is not main:
            return
        if self._mode == "fade" and self._fade_duration:
            from ...animation import tween_property

            tween_property(
                self,
                "_transition_animation",
                b"windowOpacity",
                0.0,
                duration=self._fade_duration,
                on_finished=self._complete_handoff,
            )
        else:
            self._complete_handoff()

    def _complete_handoff(self) -> None:
        """关闭启动窗口并把焦点交给主窗口。"""
        main = self._main_window
        if main is None or not isValid(main) or not main.isVisible():
            self.fail("主窗口已关闭")
            return
        if self._expansion is not None:
            from ..._shared.overlays.native_frame import flush_native_window_updates

            # 主窗口已经绘制，等合成器接收这帧后再撤掉覆盖层。
            flush_native_window_updates()
        self.close()
        if isValid(main):
            main.raise_()
            main.activateWindow()

    def _cancel_handoff(self, *, restore_source: bool = False) -> None:
        """释放快照、监听和临时窗口。

        Args:
            restore_source: 交接失败时重新显示原启动画面。
        """
        active, self._main_window = self._main_window, None
        restore, self._restore_native_transitions = self._restore_native_transitions, None
        self._waiting_preview = False
        self._handoff_timer.stop()
        if active is not None and isValid(active):
            active.removeEventFilter(self)
            if restore is not None:
                # 让桌面合成器先完成这次交接，再恢复该窗口的原生动画。
                QTimer.singleShot(40, active, restore)
        if self._transition_animation is not None:
            from ...animation import stop_tween

            stop_tween(self, "_transition_animation")
        expansion, self._expansion = self._expansion, None
        if self._source_hidden and restore_source:
            self.show()
        self._source_hidden = False
        if self.isVisible() and not self._closed and self.windowOpacity() != 1.0:
            self.setWindowOpacity(1.0)
        if expansion is not None and isValid(expansion):
            expansion.close()
            expansion.deleteLater()
