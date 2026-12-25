"""Carousel 内部的页面落位和共享过渡。"""

from __future__ import annotations

from math import floor

from PySide6.QtCore import QEasingCurve, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QPainterPath, QRegion
from PySide6.QtWidgets import QSizePolicy, QWidget
from shiboken6 import isValid

from ...animation import stop_tween, tween_value
from ...themes import RADIUS
from ._transition import (
    _CLEAR,
    _Appearance,
    _appearance,
    _make_sampler,
    _retarget_position,
    _slide_time,
)


class _Viewport(QWidget):
    """在固定的可视范围内显示真实页面控件。"""

    def __init__(self, carousel: QWidget) -> None:
        """创建由轮播容器管理的视口。

        Args:
            carousel: 拥有该视口的轮播。
        """
        super().__init__(carousel)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def sizeHint(self) -> QSize:
        """根据所有页面给出稳定的建议尺寸。

        Returns:
            可以容纳页面建议尺寸的视口大小。
        """
        hint = QSize(240, 136)
        for page in self.parentWidget()._slides:
            if isValid(page):
                hint = hint.expandedTo(page.sizeHint()).expandedTo(page.minimumSize())
        return hint

    def resizeEvent(self, event) -> None:
        """视口变化时以相同的滚动进度重新摆放页面。

        Args:
            event: Qt 尺寸变化事件。
        """
        super().resizeEvent(event)
        self.apply_radius()
        carousel = self.parentWidget()
        carousel._render_pages()
        carousel._position_controls()

    def apply_radius(self) -> None:
        """按主题档位裁剪视口和子控件的绘制与命中范围。"""
        radius = self.corner_radius()
        if radius <= 0 or self.size().isEmpty():
            self.clearMask()
            return
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), radius, radius)
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def corner_radius(self) -> float:
        """返回当前视口使用的主题圆角半径。

        Returns:
            当前主题圆角半径，单位为逻辑像素。
        """
        return float(RADIUS[self.parentWidget()._radius].removesuffix("px"))


class _CarouselMotion:
    """用页宽或页高的比例表示过渡，尺寸变化时无需重启动画。"""

    def _axis_extent(self) -> int:
        """返回当前切页轴的像素长度。

        Returns:
            当前方向的有效视口长度，单位为逻辑像素。
        """
        return self._viewport.width() if self._horizontal else self._viewport.height()

    def _axis_sign(self) -> int:
        """水平时把逻辑前进方向映射到右或左。

        Returns:
            逻辑方向到屏幕坐标的符号，从右到左的水平轮播返回 −1。
        """
        return (
            -1
            if self._horizontal and self.layoutDirection() == Qt.LayoutDirection.RightToLeft
            else 1
        )

    def _render_pages(self) -> None:
        """按当前页位置设置几何，并隐藏已经离开视口的页面。"""
        positions = self._positions
        extent = self._axis_extent()
        sign = self._axis_sign()
        width, height = self._viewport.width(), self._viewport.height()
        radius = self._viewport.corner_radius()
        shown = set()
        shown_changed = False
        for page, position in positions.items():
            if not -1 < position < 1 or not isValid(page):
                continue
            # 对齐相邻两页的像素边缘，也允许越位后新页面单独从视口外加入。
            offset = floor(position * extent + 0.5 + 1e-9) * sign
            if extent > 0 and abs(offset) >= extent:
                continue
            shown.add(page)
            size = QSize(width, height).boundedTo(page.maximumSize()).expandedTo(page.minimumSize())
            x = (width - size.width()) // 2 + (offset if self._horizontal else 0)
            y = (height - size.height()) // 2 + (0 if self._horizontal else offset)
            host = self._page_hosts[page]
            host.apply(self._page_visuals.get(page, _CLEAR), radius)
            geometry = QRect(x, y, size.width(), size.height())
            if host.geometry() != geometry:
                host.setGeometry(geometry)
            if page.geometry() != host.rect():
                page.setGeometry(host.rect())
            # 页面自己的 resizeEvent 和 showEvent 也可能请求切页。
            if not isValid(self) or positions is not self._positions:
                return
            if not isValid(page):
                shown.discard(page)
                continue
            self._shown_pages.add(page)
            if page.isHidden():
                page.show()
            if not isValid(self) or positions is not self._positions:
                return
            if host.isHidden():
                shown_changed = True
                host.show()
                if not isValid(self) or positions is not self._positions:
                    return
        for page in self._shown_pages - shown:
            self._shown_pages.discard(page)
            host = self._page_hosts.get(page)
            if host is not None:
                host.hide()
                if not isValid(self) or positions is not self._positions:
                    return
                host.apply(_CLEAR)
            if isValid(page):
                page.hide()
                if not isValid(self) or positions is not self._positions:
                    return
        if shown_changed:
            self._raise_controls()
        self._schedule_glass()

    def _set_page_positions(
        self, positions: dict[QWidget, float], visuals: dict[QWidget, _Appearance] | None = None
    ) -> None:
        """应用以视口尺寸为单位的页面位置和当帧视觉效果。

        Args:
            positions: 各页面相对视口中心的偏移，以页长为单位。
            visuals: 各页面的缩放、不透明度和模糊半径。
        """
        self._positions = positions
        self._page_visuals = visuals if visuals is not None else {}
        self._render_pages()

    def _visible_positions(self) -> dict[QWidget, float]:
        """读取仍可见的页面，供插入新目标或接管拖动使用。

        Returns:
            仍可见的页面及其相对偏移。
        """
        return {p: x for p, x in self._positions.items() if p in self._shown_pages and isValid(p)}

    def _stop_motion(self) -> None:
        """中止过渡并保留当前显示位置。"""
        stop_tween(self, "_motion")
        self._motion_active = False
        self._motion_velocity = 0.0

    def _settle_pages(self) -> None:
        """让当前页面停在视口中心。"""
        page = self.current_widget()
        self._set_page_positions({page: 0.0} if page is not None else {})

    def _animate_to(
        self,
        page: QWidget,
        direction: int,
        animate: bool,
        notify: bool,
        *,
        from_drag: bool,
        velocity: float | None,
    ) -> None:
        """将目标移到视口中心，并从当前画面继续切换。

        Args:
            page: 要移到视口中心的页面。
            direction: 新页面进入方向，正值表示逻辑后方。
            animate: 当前请求是否使用动画。
            notify: 是否在正常落位后发出切页完成信号。
            from_drag: 是否从用户拖动中的画面继续落位。
            velocity: 被打断的位移速度，单位为页长每毫秒。None 表示新过渡。
        """
        revision = self._navigation_revision
        duration = self._transition_duration
        if not animate or self._disable_animation or not self.isVisible() or not duration:
            self._finish_motion(revision, notify)
            return

        positions = self._visible_positions()
        visuals = {widget: self._page_visuals.get(widget, _CLEAR) for widget in positions}
        if page not in positions:
            if positions:
                edge = max(position * direction for position in positions.values())
                # 弹簧越位时视口边缘可能有留白，新页面要从视口外进入。
                positions[page] = max(1.0, edge + 1) * direction
            else:
                positions[page] = 0.0

        offset = positions[page]
        if not offset and all(look == _CLEAR for look in visuals.values()):
            self._finish_motion(revision, notify)
            return

        transition = self._transition
        options = self._transition_options
        sample = _make_sampler(transition, options)
        start = 0.0
        if transition == "scale" and (from_drag or velocity is not None):
            # 接管运动中的页面时从位移段开始。目标已居中时直接恢复大小。
            start = 0.25 if offset else 0.75
            if not offset:
                duration = max(1, round(duration / 4))
        initial = sample(start)
        if not isValid(self) or revision != self._navigation_revision:
            return
        last_progress = last_shift = 0.0
        slope = -velocity * duration / offset if velocity is not None and offset else 0.0
        continue_motion = velocity is not None and bool(offset)

        def step(progress: float) -> None:
            """从当前显示状态滑向目标，渐消被打断的视觉属性差值。

            Args:
                progress: 当前动画的归一化时间进度。
            """
            nonlocal last_progress, last_shift
            frame = initial if progress == 0 else sample(start + (1 - start) * progress)
            position = frame.position
            if continue_motion:
                if isinstance(transition, str):
                    position = _retarget_position(
                        progress, slope, transition, options.spring_strength
                    )
                    if transition in ("blur", "fade"):
                        frame = sample(_slide_time(position))
                else:
                    position -= initial.position * (1 - progress) ** 2
            if not isValid(self) or revision != self._navigation_revision:
                return
            shift = -offset * position
            elapsed = (progress - last_progress) * duration
            if elapsed > 0:
                self._motion_velocity = (shift - last_shift) / elapsed
            last_progress, last_shift = progress, shift
            current = {}
            for widget in positions:
                incoming = widget is page
                scale, opacity, blur = _appearance(frame, incoming)
                if widget in visuals:
                    first_scale, first_opacity, first_blur = _appearance(initial, incoming)
                    old_scale, old_opacity, old_blur = visuals[widget]
                    if transition in ("blur", "fade"):
                        carry = 1 - frame.position
                    elif start == 0.75 and initial.scale < 1:
                        carry = (1 - frame.scale) / (1 - initial.scale)
                    else:
                        carry = max(0.0, 1 - progress * 4)
                    scale = max(0.0, min(1.0, scale + (old_scale - first_scale) * carry))
                    opacity = max(0.0, min(1.0, opacity + (old_opacity - first_opacity) * carry))
                    blur = max(0.0, min(32.0, blur + (old_blur - first_blur) * carry))
                current[widget] = (scale, opacity, blur)
            self._set_page_positions({w: x + shift for w, x in positions.items()}, current)

        self._motion_active = True
        self._motion_velocity = velocity if velocity is not None else 0.0
        self._timer.stop()
        step(0.0)
        if not isValid(self) or revision != self._navigation_revision:
            return
        tween_value(
            self,
            "_motion",
            0.0,
            1.0,
            step,
            duration=duration,
            easing=QEasingCurve.Type.Linear,
            on_finished=lambda: self._finish_motion(revision, notify),
        )

    def _finish_motion(self, revision: int, notify: bool) -> None:
        """完成最近一次仍有效的过渡。

        Args:
            revision: 请求版本，用于识别已被接管的过渡。
            notify: 是否发出切页完成信号。
        """
        if revision != self._navigation_revision:
            return
        self._motion_active = False
        self._motion_velocity = 0.0
        self._settle_pages()
        if not isValid(self) or revision != self._navigation_revision:
            return
        self._sync_autoplay()
        if notify:
            self.transition_finished.emit(self.current_index())
