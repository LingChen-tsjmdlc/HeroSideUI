"""Carousel 的视口叠层、指示器和控件动画。"""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPoint, QSize, Qt, QTimer
from PySide6.QtGui import QIcon, QPainter, QPixmap

from ...animation import tween_value
from ...core import ThemeProvider
from ...icons import get_icon
from ...themes import HEROUI_COLORS
from ._control_layout import (
    _ARROW_SLOTS,
    _BUTTON_SIDE,
    _INDICATOR_SLOT,
    _PLAYBACK_SLOT,
    _minimum_control_size,
    _slot_origin,
)
from ._counter import _PageCounter
from ._dot_track import _TRACK_HEIGHT, _track_width
from ._glass import _CarouselGlass, _GlassButton
from ._indicator import _Indicator

_ICON_SIZE = 16


class _CarouselControls(_CarouselGlass):
    """将箭头、播放按钮和页码放到内容视口上。"""

    def _build_controls(self) -> None:
        """建立独立叠层，让控件区域以外的页面保留交互。"""
        arrow_rotation = 0 if self._horizontal else 90
        icons = ("heroicons--chevron-left", "heroicons--chevron-right")
        if self._axis_sign() < 0:
            icons = icons[::-1]
        self._previous = self._button(icon=icons[0], icon_size=18, icon_rotation=arrow_rotation)
        self._previous.setAccessibleName("上一页")
        self._previous.setToolTip("上一页")
        self._previous.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._previous.clicked.connect(self.go_previous)
        self._next = self._button(icon=icons[1], icon_size=18, icon_rotation=arrow_rotation)
        self._next.setAccessibleName("下一页")
        self._next.setToolTip("下一页")
        self._next.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._next.clicked.connect(self.go_next)
        self._arrows_motion = None

        self._indicator_surface = _Indicator(self)
        self._counter = _PageCounter(theme=self._theme, parent=self._indicator_surface)
        self._counter.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._indicator_surface.hide()

        self._play_button = self._button()
        self._play_button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self._play_button.clicked.connect(self._toggle_autoplay)
        self._play_motion = None
        self._play_visibility = None
        self._play_progress = float(self._autoplay)
        self._play_icons = ()
        self._glass_layers = (
            self._indicator_surface,
            self._previous,
            self._next,
            self._play_button,
        )
        self._capturing_glass = False
        self._glass_timer = QTimer(self, interval=16, singleShot=True)
        self._glass_timer.timeout.connect(self._refresh_glass)
        self._apply_provider_theme(
            ThemeProvider.instance().current_theme if self._theme == "auto" else self._theme
        )
        self._counter.extent_changed.connect(self._position_controls)

    def _button(
        self, *, icon=None, icon_size: int = _ICON_SIZE, icon_rotation: int = 0
    ) -> _GlassButton:
        """创建使用库内扁平变体的毛玻璃图标按钮。

        Args:
            icon: 初始导航图标。
            icon_size: 图标边长，单位为逻辑像素。
            icon_rotation: 图标顺时针旋转的角度。

        Returns:
            已配置图标尺寸、焦点和毛玻璃效果的按钮。
        """
        button = _GlassButton(
            icon=icon,
            icon_rotation=icon_rotation,
            icon_only=True,
            color="default",
            variant="flat",
            size="sm",
            radius="full",
            theme=self._theme,
            disable_animation=self._disable_animation,
            parent=self._viewport,
            icon_only_side=_BUTTON_SIDE,
            icon_size=icon_size,
        )
        if not self._disable_animation:
            # QWidget 只能拥有一个图形效果，复用 Button 的按压效果。
            button.graphicsEffect().setOpacity(0.0)
        button.hide()
        return button

    def _apply_provider_theme(self, theme: str) -> None:
        """刷新指示器色调、播放图标和主题圆角。

        Args:
            theme: 实际应用的亮色或暗色主题。
        """
        self._indicator_surface.set_theme(theme)
        neutral = HEROUI_COLORS["default"][300 if theme == "dark" else 700]
        size = QSize(_ICON_SIZE, _ICON_SIZE)
        self._play_icons = (
            get_icon("herosideui--play", size=size, color=neutral),
            get_icon("herosideui--pause", size=size, color=neutral),
        )
        self._paint_play_icon(self._play_progress)
        self._viewport.apply_radius()

    def _update_direction_icons(self) -> None:
        """使用同一组箭头源图，并按阅读方向交换水平箭头。"""
        icons = ("heroicons--chevron-left", "heroicons--chevron-right")
        if self._axis_sign() < 0:
            icons = icons[::-1]
        self._previous.set_icon(icons[0])
        self._next.set_icon(icons[1])

    def _position_controls(self, *, animate_indicator: bool = False, direction: int = 0) -> None:
        """将导航控件放入已验证的位置，并为各自留足空间。

        Args:
            animate_indicator: 是否为指示器的位置变化播放动画。
            direction: 切页的逻辑方向，正数前进，负数后退。
        """
        indicator = self._indicator_surface
        has_pages = self.count() > 1
        count = self.count() if self._indicator == "dots" and has_pages else 0
        if self._counter.isHidden():
            size = QSize(_track_width(count), _TRACK_HEIGHT)
        else:
            size = self._counter.sizeHint() + QSize(20, 0)
        arrow_slots = _ARROW_SLOTS[self._controls_position]
        if self._axis_sign() < 0:
            arrow_slots = arrow_slots[::-1]
        enabled_sizes = {}
        if has_pages:
            if self._show_controls:
                enabled_sizes[arrow_slots[0]] = self._previous.size()
                enabled_sizes[arrow_slots[1]] = self._next.size()
            if self._show_playback_control:
                enabled_sizes[_PLAYBACK_SLOT] = self._play_button.size()
            if self._indicator != "none":
                enabled_sizes[_INDICATOR_SLOT] = size
        minimum = _minimum_control_size(enabled_sizes)
        if self._viewport.minimumSize() != minimum:
            self._viewport.setMinimumSize(minimum)

        viewport = self._viewport.size()
        for button, slot in zip((self._previous, self._next), arrow_slots, strict=True):
            button.move(_slot_origin(slot, button.size(), viewport))
        self._play_button.move(_slot_origin(_PLAYBACK_SLOT, self._play_button.size(), viewport))
        size.setWidth(min(viewport.width(), size.width()))
        indicator.move(_slot_origin(_INDICATOR_SLOT, size, viewport))
        indicator.resize(size)
        self._counter.setGeometry(indicator.rect())
        indicator.set_dots(
            count,
            self.current_index(),
            loop=self._loop,
            animated=animate_indicator and self.isVisible() and not self._disable_animation,
            direction=direction,
        )
        if self._drag is not None and self._drag.anchor is not None:
            self._scrub_indicator()
        self._schedule_glass()

    def _scrub_indicator(self) -> None:
        """把当前页和邻页之间的实际移动比例传给指示器。"""
        drag = self._drag
        anchor = self._slides.index(drag.anchor)
        neighbor = self._slides.index(drag.neighbor) if drag.neighbor is not None else None
        self._indicator_surface.scrub(anchor, neighbor, drag.offset)

    def _raise_controls(self) -> None:
        """把叠层始终放在新加入的页面上方。"""
        for widget in self._glass_layers:
            widget.raise_()

    def _refresh_controls(
        self, *, animate_indicator: bool = False, animate_counter: bool = True, direction: int = 0
    ) -> None:
        """同步页面数量、首尾状态、指示器和播放按钮。

        Args:
            animate_indicator: 是否播放圆点指示器的切换动画。
            animate_counter: 是否播放数字页码的滚动动画。
            direction: 切页的逻辑方向，供指示器决定滚动方向。
        """
        count = self.count()
        index = self.current_index()
        has_pages = count > 1
        self._previous.set_is_disabled(not (has_pages and (self._loop or index > 0)))
        self._next.set_is_disabled(not (has_pages and (self._loop or index < count - 1)))
        show_counter = has_pages and self._indicator == "counter"
        counter_was_visible = self._counter.isVisible()
        self._counter.setVisible(show_counter)
        self._counter.set_pages(
            index + 1,
            count,
            animate=show_counter
            and counter_was_visible
            and animate_counter
            and not self._disable_animation,
            direction=direction,
        )
        self._indicator_surface.setVisible(has_pages and self._indicator != "none")
        self._indicator_surface.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents, show_counter
        )

        self._sync_play_icon()
        self._position_controls(animate_indicator=animate_indicator, direction=direction)
        self._sync_hover_controls()
        self._indicator_surface.update()

    def _sync_hover_controls(self, *, instant: bool = False) -> None:
        """鼠标进入时显示可用按钮，离开后一起淡出。

        Args:
            instant: 是否立即应用可见性和透明度。
        """
        has_pages = self.count() > 1
        self._fade_controls(
            (self._previous, self._next),
            "_arrows_motion",
            self._show_controls and has_pages,
            instant,
        )
        self._fade_controls(
            (self._play_button,),
            "_play_visibility",
            self._show_playback_control and has_pages,
            instant,
        )
        self._schedule_glass()

    def _fade_controls(self, buttons, channel: str, available: bool, instant: bool) -> None:
        """让一组按钮从当前透明度开始淡入或淡出。

        Args:
            buttons: 透明度始终同步的按钮。
            channel: 保存这组按钮的动画句柄的字段名。
            available: 控件是否启用。
            instant: 是否立即应用最终可见性。
        """
        target = available and self._hovered
        if self._disable_animation:
            for button in buttons:
                button.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, not target)
                button.setVisible(target)
            return
        first = buttons[0]
        opacity = first.graphicsEffect().opacity()
        anim = getattr(self, channel)
        if anim is None and ((not target and first.isHidden()) or (target and opacity == 1.0)):
            return
        if anim is not None and available and not instant and anim.endValue() == float(target):
            return
        for button in buttons:
            button.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, not target)
            if target:
                button.show()

        def step(value: float) -> None:
            """同时更新按钮和它背后的毛玻璃透明度。

            Args:
                value: 当前帧的不透明度。
            """
            for button in buttons:
                button.graphicsEffect().setOpacity(value)

        def finish() -> None:
            """淡出结束后释放命中区域。"""
            if not target:
                for button in buttons:
                    button.hide()

        tween_value(
            self,
            channel,
            opacity,
            float(target),
            step,
            duration=300,
            easing=QEasingCurve.Type.InOutCubic,
            animated=available and not instant and self.isVisible(),
            on_finished=finish,
        )

    def _sync_play_icon(self) -> None:
        """让播放图标跟随手动播放状态，可见时交叉淡化。"""
        label = "暂停自动播放" if self._autoplay else "开始自动播放"
        self._play_button.setToolTip(label)
        self._play_button.setAccessibleName(label)
        target = float(self._autoplay)
        if self._play_motion is not None and self._play_motion.endValue() == target:
            return
        if (
            self._play_motion is None
            and self._play_progress == target
            and self._play_button.icon().cacheKey() == self._play_icons[int(target)].cacheKey()
        ):
            return
        tween_value(
            self,
            "_play_motion",
            self._play_progress,
            target,
            self._paint_play_icon,
            duration=200,
            easing=QEasingCurve.Type.InOutCubic,
            animated=self._hovered
            and self._play_button.isVisible()
            and not self._disable_animation,
        )

    def _paint_play_icon(self, progress: float) -> None:
        """在同一个按钮上交叉淡化两个图标，保留焦点和按压效果。

        Args:
            progress: 从播放图标过渡到暂停图标的比例，范围为 0 到 1。
        """
        self._play_progress = progress
        play, pause = self._play_icons
        size = QSize(_ICON_SIZE, _ICON_SIZE)
        if progress in (0.0, 1.0):
            self._play_button.set_icon(pause if progress else play)
        else:
            dpr = self._play_button.devicePixelRatioF()
            frame = QPixmap(size * dpr)
            frame.setDevicePixelRatio(dpr)
            frame.fill(Qt.GlobalColor.transparent)
            with QPainter(frame) as painter:
                painter.setOpacity(1 - progress)
                painter.drawPixmap(QPoint(), play.pixmap(size, dpr))
                painter.setOpacity(progress)
                painter.drawPixmap(QPoint(), pause.pixmap(size, dpr))
            self._play_button.set_icon(QIcon(frame))
        self._play_button.setIconSize(size)
