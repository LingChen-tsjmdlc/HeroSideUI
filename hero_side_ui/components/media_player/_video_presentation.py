"""协调可重挂载的视频画面、控制条与自动隐藏。"""

from PySide6.QtCore import QEvent, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QPainterPath, QRegion
from PySide6.QtWidgets import QApplication, QGraphicsOpacityEffect, QWidget

from ...animation import tween_property
from ._video_controls import VideoControls
from ._video_surface import VideoSurface


class VideoPresentation(QWidget):
    """让画面与控件共享同一栈，切换容器时复用真实 QWidget。"""

    visible_changed = Signal(bool)

    def __init__(
        self,
        surface: VideoSurface,
        controls: VideoControls,
        *,
        placement: str,
        radius: int,
        overlay_blur_radius: float,
        auto_hide: bool,
        hide_delay: int,
        disable_animation: bool,
        parent: QWidget,
    ):
        """建立画面及控制条的叠放关系。

        Args:
            surface: 视频画面。
            controls: 共享控制条。
            placement: overlay 或 docked。
            radius: 圆角的逻辑像素。
            overlay_blur_radius: 画面浮层的高斯模糊半径。
            auto_hide: 鼠标离开时是否自动收起浮层。
            hide_delay: 离开后开始淡出的等待时间，单位为毫秒。
            disable_animation: 是否关闭渐隐。
            parent: 内嵌播放器。
        """
        super().__init__(parent)
        self.surface = surface
        self.controls = controls
        self.surface.setParent(self)
        self.controls.setParent(self)
        self._placement = placement
        self._radius = radius
        self._overlay_blur_radius = overlay_blur_radius
        self._full = False
        self._auto_hide = auto_hide
        self._hide_delay = hide_delay
        self._animate = not disable_animation
        self._shown = not auto_hide or placement == "docked"
        self._hovered = False
        self._keyboard = False
        self._opacity = QGraphicsOpacityEffect(self.controls)
        self._opacity.setOpacity(float(self._shown))
        self._opacity.opacityChanged.connect(self._sync_glass)
        self.controls.setGraphicsEffect(self._opacity)
        self._opacity.setEnabled(False)
        self.controls.setVisible(self._shown)
        self.controls.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, not self._shown)
        self._timer = QTimer(self, singleShot=True)
        self._timer.timeout.connect(self._hide_if_outside)
        self.controls.activity.connect(self._sync_visibility)
        self.controls.layout_changed.connect(self._apply_layout)
        self.surface.picture_geometry_changed.connect(self._apply_layout)
        QApplication.instance().installEventFilter(self)
        self._apply_layout()

    def set_placement(self, placement: str):
        """更新内嵌时控制条所在位置。

        Args:
            placement: overlay 浮层或 docked 下方固定。
        """
        self._placement = placement
        self._apply_layout()
        self._sync_visibility()

    def set_fullscreen(self, active: bool):
        """全屏时切换到无圆角浮层布局。

        Args:
            active: 是否处于任一种全屏模式。
        """
        self._full = active
        self._apply_layout()
        self._sync_visibility()

    def set_radius(self, radius: int):
        """更新嵌入模式的画面和控件圆角。

        Args:
            radius: 逻辑像素半径，0 表示直角。
        """
        if self._radius != radius:
            self._radius = radius
            self._apply_layout()

    def set_overlay_blur_radius(self, radius: float):
        """更新当前浮层后方的模糊半径。

        Args:
            radius: 高斯模糊半径，0 关闭模糊。
        """
        self._overlay_blur_radius = radius
        self._sync_glass()

    def _sync_glass(self):
        """让模糊条带跟随控制条尺寸和淡变进度。"""
        overlay = self._full or self._placement == "overlay"
        self.surface.set_controls_glass(
            self.controls.height() if overlay else 0,
            self._overlay_blur_radius,
            self._opacity.opacity() if overlay else 0.0,
        )

    def set_auto_hide(self, enabled: bool, delay: int | None):
        """设置浮层在鼠标离开后是否自动隐藏。

        Args:
            enabled: 是否开启。
            delay: 可选的新延时，单位为毫秒。
        """
        self._auto_hide = enabled
        if delay is not None:
            self._hide_delay = delay
        self._sync_visibility()

    def controls_visible(self) -> bool:
        """读取控制条目标状态。

        Returns:
            控制条处于可交互的显示状态时为 True。
        """
        return self._shown

    def reveal(self):
        """主动提示控制条，离开画面时最多保留一段短暂提示。"""
        self._set_shown(True)
        self._timer.stop()
        if not self._should_show():
            self._timer.start(max(1000, self._hide_delay))

    def _should_show(self) -> bool:
        """判断鼠标或正在进行的交互是否需要控制条。

        Returns:
            应保留控制条时为 True。
        """
        if not self._auto_hide or (not self._full and self._placement == "docked"):
            return True
        if self._hovered or self.controls.is_interacting():
            return True
        focused = QApplication.focusWidget()
        return bool(self._keyboard and focused is not None and self.isAncestorOf(focused))

    def _sync_visibility(self):
        """悬停或操作时显示整条控件，离开时调度淡出。"""
        self._timer.stop()
        if self._should_show():
            self._set_shown(True)
        elif self._shown:
            self._timer.start(self._hide_delay)

    def _hide_if_outside(self):
        """等 Qt 处理完相关事件后，确认鼠标和焦点已经离开。"""
        if not self._should_show():
            self._set_shown(False)

    def _set_shown(self, shown: bool):
        """以可反转的透明度过渡切换控制条。

        Args:
            shown: 控制条是否应当显示。
        """
        if self._shown == shown:
            return
        self._shown = shown
        if shown:
            self.controls.show()
        self.controls.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, not shown)
        self._opacity.setEnabled(True)

        def finish():
            """结束淡变后停用额外的合成层。"""
            if not self._shown:
                self.controls.hide()
            self._opacity.setEnabled(False)

        tween_property(
            self._opacity,
            "_video_controls_opacity",
            b"opacity",
            1.0 if shown else 0.0,
            owner=self,
            duration=180,
            animated=self._animate,
            on_finished=finish,
        )
        self._apply_layout()
        self.visible_changed.emit(shown)

    def _apply_layout(self):
        """重新安排视频与控制条，并让字幕留出相应的边距。"""
        overlay = self._full or self._placement == "overlay"
        self.controls.set_overlay(overlay)
        radius = 0 if self._full else self._radius
        self.surface.set_corner_radius(radius)
        if overlay:
            self.surface.setGeometry(self.rect())
        picture = self.surface.picture_rect() if overlay else QRect()
        bounds = picture if overlay else self.rect()
        if overlay:
            required = min(self.width(), self.controls.preferred_overlay_width(bounds.height()))
            if required > bounds.width():
                bounds = QRect(
                    (self.width() - required) // 2, bounds.y(), required, bounds.height()
                )
        self.controls.fit_controls(bounds.width(), bounds.height())
        height = min(bounds.height(), max(0, self.controls.sizeHint().height()))
        if not overlay:
            self.surface.setGeometry(0, 0, self.width(), self.height() - height)
        self.controls.setGeometry(bounds.x(), bounds.bottom() + 1 - height, bounds.width(), height)
        self.controls.raise_()
        self.surface.set_bottom_inset(height if overlay and self._shown else 0)
        self._sync_glass()
        self._apply_corner_masks(radius, picture if bounds == picture else QRect())

    def _apply_corner_masks(self, radius: int, picture: QRect):
        """让贴在画面里的浮层与画面共用圆角，窄幅扩展时保留可用宽度。

        Args:
            radius: 当前实际使用的圆角半径。
            picture: 浮层可裁剪的画面范围，空矩形表示保持布局宽度。
        """
        if radius and not picture.isEmpty() and not self.controls.size().isEmpty():
            region = QRegion(self.surface.picture_path(picture).toFillPolygon().toPolygon())
            region = region.translated(-self.controls.pos()).intersected(self.controls.rect())
            if self.controls.mask() != region:
                self.controls.setMask(region)
        elif not self.controls.mask().isEmpty():
            self.controls.clearMask()
        if radius and not self.size().isEmpty():
            path = QPainterPath()
            path.addRoundedRect(QRectF(self.rect()), radius, radius)
            region = QRegion(path.toFillPolygon().toPolygon())
            if self.mask() != region:
                self.setMask(region)
        elif not self.mask().isEmpty():
            self.clearMask()

    def resizeEvent(self, event):
        """在尺寸变化时重排画面。

        Args:
            event: Qt 尺寸事件。
        """
        super().resizeEvent(event)
        self._apply_layout()

    def showEvent(self, event):
        """重挂载后根据新容器的鼠标状态显示控制条。

        Args:
            event: Qt 显示事件。
        """
        super().showEvent(event)
        self._hovered = self.underMouse()
        self._sync_visibility()

    def hideEvent(self, event):
        """隐藏时丢弃旧窗口的悬停状态。

        Args:
            event: Qt 隐藏事件。
        """
        self._timer.stop()
        self._hovered = False
        self._keyboard = False
        self._set_shown(self._should_show())
        super().hideEvent(event)

    def event(self, event):
        """子控件增减后按新的建议高度重排控制条。

        Args:
            event: Qt 事件。

        Returns:
            继承的事件处理结果。
        """
        if event.type() == QEvent.Type.LayoutRequest and hasattr(self, "controls"):
            self._apply_layout()
        return super().event(event)

    def eventFilter(self, watched, event):
        """监听画面边界及播放器内部的焦点活动。

        Args:
            watched: 接收通知的 Qt 对象。
            event: Qt 事件。

        Returns:
            交互交由原目标处理，返回 False。
        """
        kind = event.type()
        if kind not in (
            QEvent.Type.MouseMove,
            QEvent.Type.MouseButtonPress,
            QEvent.Type.Enter,
            QEvent.Type.Leave,
            QEvent.Type.KeyPress,
            QEvent.Type.FocusIn,
            QEvent.Type.FocusOut,
        ):
            return False
        if not self.isVisible() or not isinstance(watched, QWidget):
            return False
        if watched is not self and not self.isAncestorOf(watched):
            return False
        if kind == QEvent.Type.Leave:
            if watched is self:
                self._hovered = False
                self._sync_visibility()
            return False
        if kind == QEvent.Type.FocusOut:
            QTimer.singleShot(0, self, self._sync_visibility)
            return False
        if kind == QEvent.Type.FocusIn:
            if event.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason):
                self._keyboard = True
        elif kind == QEvent.Type.KeyPress:
            self._keyboard = True
        elif watched.window() is self.window():
            self._hovered = True
            self._keyboard = False
        self._sync_visibility()
        return False
