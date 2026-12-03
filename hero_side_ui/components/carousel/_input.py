"""Carousel 的键盘与鼠标手势。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractScrollArea,
    QApplication,
    QLabel,
    QWidget,
)
from shiboken6 import isValid

from ._transition import CarouselTransitionFrame, _appearance, _make_sampler, _slide_time

_DRAG_COMMIT = 0.25
_EDGE_RESISTANCE = 0.28


@dataclass(slots=True)
class _Drag:
    """记录按下时的位置和当前拖动轨迹。"""

    origin: QPointF
    pages: dict[QWidget, float] = field(default_factory=dict)
    anchor: QWidget | None = None
    neighbor: QWidget | None = None
    offset: float = 0.0
    sample: Callable[[float], CarouselTransitionFrame] | None = None
    use_slide_easing: bool = False


class _CarouselInput:
    """在手势成立后接管事件，保留页面内控件的点击和输入。"""

    def _watch_page_events(self, watch: bool) -> None:
        """在轮播显示期间监听视口与页面，隐藏时停止监听。

        Args:
            watch: 为 True 时安装监听，为 False 时移除。
        """
        if watch:
            self._viewport.installEventFilter(self)
        else:
            self._viewport.removeEventFilter(self)
        for page in self._slides:
            if isValid(page):
                self._watch_drag_widgets(page, watch=watch)

    def _watch_drag_widgets(self, root: QWidget, *, watch: bool = True) -> None:
        """为视口子树监听拖动和页面重绘。

        Args:
            root: 要监听的子树根控件。
            watch: 为 False 时移除已有监听。
        """
        for widget in (root, *root.findChildren(QWidget)):
            if watch:
                widget.installEventFilter(self)
            else:
                widget.removeEventFilter(self)

    def _can_drag_from(self, widget: QWidget) -> bool:
        """判断视口内的命中位置是否可以启动翻页拖动。

        Args:
            widget: 接收鼠标按下事件的控件。

        Returns:
            控件所在区域允许拖动时返回 True。
        """
        if widget is not self._viewport and not self._viewport.isAncestorOf(widget):
            return False
        while widget is not self._viewport:
            if isinstance(widget, (QAbstractButton, QAbstractScrollArea)):
                return False
            if isinstance(widget, QLabel):
                if widget.textInteractionFlags() != Qt.TextInteractionFlag.NoTextInteraction:
                    return False
            elif widget.focusPolicy() != Qt.FocusPolicy.NoFocus:
                return False
            widget = widget.parentWidget()
        return True

    def eventFilter(self, watched, event) -> bool:
        """监听新加入的子控件和视口内发起的拖动。

        Args:
            watched: 被监听的 Qt 对象。
            event: 收到的 Qt 事件。

        Returns:
            事件由轮播接管时返回 True。
        """
        kind = event.type()
        if kind == QEvent.Type.ChildPolished and watched is not self._viewport:
            child = event.child()
            if isinstance(child, QWidget) and self._viewport.isAncestorOf(child):
                self._watch_drag_widgets(child)
        elif (
            kind == QEvent.Type.ParentChange
            and watched is not self._viewport
            and not self._viewport.isAncestorOf(watched)
        ):
            self._watch_drag_widgets(watched, watch=False)
        elif (
            kind == QEvent.Type.Paint
            and watched is not self._viewport
            and not self._capturing_glass
        ):
            page = watched
            while page not in self._shown_pages and (parent := page.parentWidget()) is not None:
                if parent is self._viewport:
                    break
                page = parent
            if page in self._shown_pages:
                offset = watched.mapTo(self._viewport, QPoint())
                self._schedule_glass(event.region().boundingRect().translated(offset))

        if (
            not self._draggable
            or len(self._slides) < 2
            or not self.isVisible()
            or not self.isEnabled()
        ):
            return super().eventFilter(watched, event)
        if (
            kind == QEvent.Type.MouseButtonPress
            and self._drag is None
            and event.button() == Qt.MouseButton.LeftButton
            and isinstance(watched, QWidget)
            and self._can_drag_from(watched)
        ):
            self._drag = _Drag(event.globalPosition())
            self._sync_autoplay()
        elif self._drag is not None:
            if kind == QEvent.Type.MouseMove and event.buttons() & Qt.MouseButton.LeftButton:
                if self._drag_motion(event.globalPosition(), capture=event.spontaneous()):
                    return True
            elif (
                kind == QEvent.Type.MouseButtonRelease
                and event.button() == Qt.MouseButton.LeftButton
            ):
                if self._release_drag():
                    return True
            elif kind == QEvent.Type.UngrabMouse and watched is self._viewport:
                self._clear_drag()
                self._settle_pages()
                self._position_controls()
                self._sync_autoplay()
        return super().eventFilter(watched, event)

    def _clear_drag(self) -> None:
        """清除手势并归还拖动期间由视口保管的鼠标事件。"""
        if self._drag is None:
            return
        self._drag = None
        if QWidget.mouseGrabber() is self._viewport:
            self._viewport.releaseMouse()

    def _drag_motion(self, point: QPointF, *, capture: bool) -> bool:
        """过阈值后让页面从当前过渡位置跟随鼠标。

        Args:
            point: 鼠标的全局位置。
            capture: 是否由窗口系统的指针事件发起，允许接管后续移动和放开事件。

        Returns:
            拖动满足阈值且由轮播接管时返回 True。
        """
        drag = self._drag
        delta = point - drag.origin
        along, across = (delta.x(), delta.y()) if self._horizontal else (delta.y(), delta.x())
        extent = self._axis_extent()
        if extent <= 0:
            return False

        if drag.anchor is None:
            threshold = QApplication.startDragDistance()
            if abs(across) >= threshold and abs(across) > abs(along):
                self._drag = None
                self._sync_autoplay()
                return False
            if abs(along) < threshold:
                return False
            self._stop_motion()
            drag.pages = self._visible_positions()
            if not drag.pages:
                drag.pages = {self._current: 0.0}
            drag.anchor = min(drag.pages, key=lambda page: abs(drag.pages[page]))
            if not self._disable_animation and self._transition_duration:
                drag.sample = _make_sampler(self._transition, self._transition_options)
                drag.use_slide_easing = self._transition in ("blur", "fade")
            if capture:
                # 拖出视口的页面可能隐藏，由视口接收之后的释放事件。
                self._viewport.grabMouse()

        origin = drag.pages[drag.anchor]
        offset = max(-1.0, min(1.0, origin + self._axis_sign() * along / extent))
        direction = 1 if offset < 0 else -1
        neighbor = next((w for w, x in drag.pages.items() if (x - origin) * direction > 0.5), None)
        if neighbor is None:
            neighbor = self._relative_page(drag.anchor, direction)
        if neighbor is None:
            offset *= _EDGE_RESISTANCE

        drag.neighbor = neighbor
        drag.offset = offset
        positions = {drag.anchor: offset}
        if neighbor is not None:
            positions[neighbor] = offset + direction
        looks = None
        if drag.sample is not None:
            progress = abs(offset)
            if drag.use_slide_easing:
                # 模糊和透明度使用实际位移比例，拖拽时不额外加速。
                progress = _slide_time(progress)
            frame = drag.sample(progress)
            if not isValid(self) or self._drag is not drag:
                return True
            looks = {page: _appearance(frame, page is neighbor) for page in positions}
        self._scrub_indicator()
        self._set_page_positions(positions, looks)
        return True

    def _release_drag(self) -> bool:
        """根据拖动幅度切页，或将当前页回弹到中心。

        Returns:
            已提交切页或回到原页时返回 True。
        """
        drag = self._drag
        self._clear_drag()
        if drag.anchor is None:
            self._sync_autoplay()
            return False
        direction = 1 if drag.offset < 0 else -1
        if drag.neighbor is not None and abs(drag.offset) >= _DRAG_COMMIT:
            self._navigate(drag.neighbor, direction, animate=True, settle=True)
        else:
            self._navigate(drag.anchor, -direction, animate=True, settle=True)
        return True

    def keyPressEvent(self, event) -> None:
        """轮播本身聚焦时才处理切页键。

        Args:
            event: Qt 键盘按下事件。
        """
        if QApplication.focusWidget() is self and self._slides:
            key = event.key()
            previous, follow = (
                (Qt.Key.Key_Left, Qt.Key.Key_Right)
                if self._horizontal
                else (Qt.Key.Key_Up, Qt.Key.Key_Down)
            )
            if self._axis_sign() < 0:
                previous, follow = follow, previous
            if key == previous:
                self.go_previous()
            elif key == follow:
                self.go_next()
            elif key == Qt.Key.Key_Home:
                self.set_current_index(0)
            elif key == Qt.Key.Key_End:
                self.set_current_index(self.count() - 1)
            else:
                super().keyPressEvent(event)
                return
            event.accept()
            return
        super().keyPressEvent(event)
