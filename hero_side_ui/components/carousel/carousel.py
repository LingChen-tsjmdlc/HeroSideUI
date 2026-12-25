"""可承载图片、卡片和其他控件的 Carousel。"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace

from PySide6.QtCore import QEvent, Qt, QTimer, Signal, Slot
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from shiboken6 import isValid

from ...core import ThemeProvider
from ...themes import RADIUS
from ._control_layout import _validate_control_layout
from ._controls import _CarouselControls
from ._input import _CarouselInput
from ._motion import _CarouselMotion, _Viewport
from ._transition import (
    _DEFAULT_TRANSITION_OPTIONS,
    _TRANSITIONS,
    _Appearance,
    _PageHost,
    _Transition,
    _TransitionOptions,
)


class Carousel(_CarouselControls, _CarouselInput, _CarouselMotion, QWidget):
    """管理可拖动切换的页面与可选的自动轮播。

    Attributes:
        index_changed: 当前页面或其索引发生变化时发出当前索引。
        transition_finished: 未被替代的显式切页完成时发出当前索引。
        autoplay_changed: 自动播放开关改变时发出最新状态。
    """

    index_changed = Signal(int)
    transition_finished = Signal(int)
    autoplay_changed = Signal(bool)

    def __init__(
        self,
        slides: Iterable[QWidget] = (),
        *,
        initial_index: int = 0,
        orientation: str = "horizontal",
        loop: bool = False,
        autoplay: bool = False,
        show_playback_control: bool = False,
        interval: int = 4000,
        pause_on_hover: bool = True,
        pause_on_focus: bool = True,
        draggable: bool = True,
        show_controls: bool = True,
        controls_position: str = "horizontal_center",
        indicator: str = "dots",
        radius: str = "md",
        transition: _Transition = "slide",
        transition_duration: int = 300,
        blur_radius: float = _DEFAULT_TRANSITION_OPTIONS.blur_radius,
        scale_factor: float = _DEFAULT_TRANSITION_OPTIONS.scale_factor,
        fade_opacity: float = _DEFAULT_TRANSITION_OPTIONS.fade_opacity,
        spring_strength: float = _DEFAULT_TRANSITION_OPTIONS.spring_strength,
        disable_animation: bool = False,
        theme: str = "auto",
        parent: QWidget | None = None,
    ) -> None:
        """创建轮播并接管所有页面。

        Args:
            slides: 按顺序展示的页面控件。
            initial_index: 初始页索引，从零开始，越界时钳制。
            orientation: horizontal 或 vertical。
            loop: 是否允许越过首尾循环切换。
            autoplay: 是否在满足播放条件时自动切页。
            show_playback_control: 是否在悬停时显示播放和暂停按钮。
            interval: 两次自动切页间的停留时间，单位为毫秒。
            pause_on_hover: 悬停时是否暂缓自动切页。
            pause_on_focus: 轮播内有键盘焦点时是否暂缓自动切页。
            draggable: 是否接受鼠标拖动手势。
            show_controls: 是否在指针悬停时显示前进和后退按钮。
            controls_position: 箭头排布位置，默认是 horizontal_center。
            indicator: dots、counter 或 none。
            radius: 视口圆角档位，支持 none、sm、md、lg 及对应长名。
            transition: 切页效果名称，或将时间进度映射为画面的回调。
            transition_duration: 一次切页的总时长，单位为毫秒。
            blur_radius: blur 效果的最大高斯模糊半径，0 到 32 个逻辑像素。
            scale_factor: scale 效果平移阶段的缩放比例，大于 0 且不超过 1。
            fade_opacity: fade 效果的最小不透明度，0 到 1。
            spring_strength: spring 效果的回弹强度，0.25 到 2。
            disable_animation: 是否立即应用切页、回弹及控件的过渡终态。
            theme: auto、light 或 dark。
            parent: Qt 父控件。

        Raises:
            ValueError: 选项无效，或页面重复和形成父子循环。
            TypeError: 页面不是 QWidget。
        """
        super().__init__(parent)
        if orientation not in ("horizontal", "vertical"):
            raise ValueError(f"无效的轮播方向：{orientation!r}")
        self._check_indicator(indicator)
        _validate_control_layout(
            controls_position,
            horizontal=orientation == "horizontal",
            arrows=show_controls,
            playback=show_playback_control,
            indicator=indicator,
        )
        self._check_radius(radius)
        self._check_interval(interval)
        self._check_transition(transition)
        self._check_transition_duration(transition_duration)
        transition_options = _TransitionOptions(
            blur_radius, scale_factor, fade_opacity, spring_strength
        )
        if theme not in ("auto", "light", "dark"):
            raise ValueError(f"无效的轮播主题：{theme!r}")

        pages = list(slides)
        registered = set()
        for page in pages:
            self._check_slide(page, registered)
            registered.add(page)

        self._horizontal = orientation == "horizontal"
        self._loop = loop
        self._autoplay = autoplay
        self._show_playback_control = show_playback_control
        self._pause_on_hover = pause_on_hover
        self._pause_on_focus = pause_on_focus
        self._draggable = draggable
        self._show_controls = show_controls
        self._controls_position = controls_position
        self._indicator = indicator
        self._radius = radius
        self._transition = transition
        self._transition_duration = transition_duration
        self._transition_options = transition_options
        self._disable_animation = disable_animation
        self._theme = theme

        self._slides: list[QWidget] = []
        self._current: QWidget | None = None
        self._positions: dict[QWidget, float] = {}
        self._page_hosts: dict[QWidget, _PageHost] = {}
        self._page_visuals: dict[QWidget, _Appearance] = {}
        self._shown_pages: set[QWidget] = set()
        self._motion = None
        self._motion_active = False
        self._motion_velocity = 0.0
        self._navigation_revision = 0
        self._drag = None
        self._hovered = False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName("轮播")

        self._timer = QTimer(self, singleShot=True, interval=interval)
        self._timer.timeout.connect(self._advance_autoplay)
        QApplication.instance().focusChanged.connect(self._on_focus_changed)

        self._viewport = _Viewport(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._viewport, 1)
        self._build_controls()

        for page in pages:
            self._adopt(page)
            self._slides.append(page)
        self._raise_controls()
        if self._slides:
            self._current = self._slides[min(max(initial_index, 0), len(self._slides) - 1)]
        self._refresh_pages()
        if theme == "auto":
            ThemeProvider.instance().theme_changed.connect(self._apply_provider_theme)

    def _check_slide(self, page: QWidget, existing) -> None:
        """拒绝重复页面和父子循环。

        Args:
            page: 待加入的页面。
            existing: 已经登记的页面集合。

        Raises:
            TypeError: 页面不是 QWidget。
            ValueError: 页面已销毁、已加入轮播或会形成父子循环。
        """
        if not isinstance(page, QWidget):
            raise TypeError("Carousel 页面须为 QWidget")
        viewport = getattr(self, "_viewport", None)
        if (
            not isValid(page)
            or page in existing
            or page is self
            or page is viewport
            or page.isAncestorOf(self)
        ):
            raise ValueError("Carousel 页面须为独立且不重复的控件")

    @staticmethod
    def _check_indicator(indicator: str) -> None:
        """校验指示器类型。

        Args:
            indicator: 待校验的指示器模式。

        Raises:
            ValueError: 指示器模式无效。
        """
        if indicator not in ("dots", "counter", "none"):
            raise ValueError(f"无效的轮播指示器：{indicator!r}")

    @staticmethod
    def _check_interval(interval: int) -> None:
        """校验自动播放间隔。

        Args:
            interval: 每页停留的毫秒数。

        Raises:
            ValueError: 停留时间不为正数。
        """
        if interval <= 0:
            raise ValueError("自动播放间隔须为正数")

    @staticmethod
    def _check_radius(radius: str) -> None:
        """校验与全局主题一致的圆角档位。

        Args:
            radius: 待校验的圆角档位。

        Raises:
            ValueError: 圆角档位无效。
        """
        if radius not in RADIUS:
            raise ValueError(f"无效的轮播圆角：{radius!r}")

    @staticmethod
    def _check_transition(transition: _Transition) -> None:
        """接受已注册的效果名称或自定义帧回调。

        Args:
            transition: 待校验的效果名或帧回调。

        Raises:
            ValueError: 效果名无效或传入对象不可调用。
        """
        valid = transition in _TRANSITIONS if isinstance(transition, str) else callable(transition)
        if not valid:
            raise ValueError(f"无效的轮播切页效果：{transition!r}")

    @staticmethod
    def _check_transition_duration(duration: int) -> None:
        """校验可交给 Qt 动画计时器的毫秒值。

        Args:
            duration: 切页的毫秒数。

        Raises:
            ValueError: 时长不为 Qt 支持的非负整数。
        """
        if not isinstance(duration, int) or not 0 <= duration <= 2_147_483_647:
            raise ValueError("切页时长须为范围内的非负整数毫秒值")

    def count(self) -> int:
        """查询已登记的页面数量。

        Returns:
            空轮播返回 0。
        """
        return len(self._slides)

    def current_index(self) -> int:
        """查询当前选中页的索引。

        Returns:
            从零开始的索引，空轮播返回 −1。
        """
        return self._slides.index(self._current) if self.current_widget() is not None else -1

    def current_widget(self) -> QWidget | None:
        """获取当前选中的页面。

        Returns:
            当前页面控件，空轮播返回 None。
        """
        return self._current if self._current is not None and isValid(self._current) else None

    def set_current_index(self, index: int, *, animate: bool = True) -> bool:
        """请求切换到指定页面。

        Args:
            index: 从零开始的目标页索引。
            animate: 当前切换是否使用动画。

        Returns:
            已切换为 True，越界或已经选择该页时为 False。
        """
        current = self.current_index()
        if not 0 <= index < self.count() or index == current:
            return False
        return self._navigate(self._slides[index], 1 if index > current else -1, animate)

    def _relative_page(self, page: QWidget, step: int) -> QWidget | None:
        """读取逻辑相邻页，必要时处理首尾循环。

        Args:
            page: 作为参照的页面。
            step: 要沿逻辑顺序移动的页数，可为负数。

        Returns:
            有效的目标页面，越过非循环边界时返回 None。
        """
        count = self.count()
        if count < 2 or page not in self._slides:
            return None
        index = self._slides.index(page) + step
        if self._loop:
            index %= count
        return self._slides[index] if 0 <= index < count and isValid(self._slides[index]) else None

    def go_next(self) -> bool:
        """前进一页。

        Returns:
            目标页发生变化时返回 True。
        """
        return self._go_relative(1)

    def go_previous(self) -> bool:
        """后退一页。

        Returns:
            目标页发生变化时返回 True。
        """
        return self._go_relative(-1)

    def _go_relative(self, step: int) -> bool:
        """沿指定逻辑方向切换相邻页。

        Args:
            step: 相对当前页的逻辑偏移。

        Returns:
            找到有效目标并发生切换时返回 True。
        """
        page = self.current_widget()
        target = self._relative_page(page, step) if page is not None else None
        return self._navigate(target, step, True) if target is not None else False

    def _navigate(self, page: QWidget, direction: int, animate: bool, *, settle=False) -> bool:
        """统一处理手势、按钮与程序发起的切换。

        Args:
            page: 目标页面。
            direction: 切页的逻辑方向。
            animate: 是否播放切页动画。
            settle: 是否完成拖动手势，即使目标仍是当前页。

        Returns:
            选中的页面发生变化时返回 True。
        """
        changed = page is not self._current
        if not changed and not settle:
            return False
        self._navigation_revision += 1
        revision = self._navigation_revision
        velocity = self._motion_velocity if self._motion_active else None
        self._stop_motion()
        self._timer.stop()
        self._clear_drag()
        self._current = page
        animate = animate and self._transition_duration > 0
        if changed or settle:
            self._refresh_controls(
                animate_indicator=animate, animate_counter=animate, direction=direction
            )
        if changed:
            self.index_changed.emit(self.current_index())
        if isValid(self) and revision == self._navigation_revision:
            self._animate_to(page, direction, animate, changed, from_drag=settle, velocity=velocity)
        return changed

    def add_slide(self, widget: QWidget) -> None:
        """在轮播末尾追加页面。

        Args:
            widget: 要追加到末尾的页面。

        Raises:
            TypeError: 页面不是 QWidget。
            ValueError: 页面无效、已经存在或会形成父子循环。
        """
        self.insert_slide(self.count(), widget)

    def insert_slide(self, index: int, widget: QWidget) -> None:
        """插入页面，保留当前控件。

        Args:
            index: 目标位置，越界时追加。
            widget: 将由 Carousel 持有的页面。

        Raises:
            TypeError: 页面不是 QWidget。
            ValueError: 页面无效、已经存在或会形成父子循环。
        """
        self._check_slide(widget, self._slides)
        previous_index = self.current_index()
        previous_page = self.current_widget()
        self._adopt(widget)
        if 0 <= index < self.count():
            self._slides.insert(index, widget)
        else:
            self._slides.append(widget)
        if previous_page is None:
            self._current = widget
        self._after_edit(previous_index, previous_page)

    def take_slide(self, index: int) -> QWidget | None:
        """移出页面并将控件交还调用方。

        Args:
            index: 从零开始的页面索引。

        Returns:
            已隐藏并解除父对象的页面，越界时返回 None。
        """
        if not 0 <= index < self.count():
            return None
        page = self._slides[index]
        if not isValid(page):
            self._prune_deleted()
            return None
        previous_index = self.current_index()
        previous_page = self.current_widget()
        self._slides.pop(index)
        if page is previous_page:
            self._current = self._slides[min(index, self.count() - 1)] if self._slides else None
        self._after_edit(previous_index, previous_page, notify=False)
        page.destroyed.disconnect(self._schedule_prune)
        self._watch_drag_widgets(page, watch=False)
        page.hide()
        page.setParent(None)
        self._page_hosts.pop(page).deleteLater()
        self._emit_index_change(previous_index, previous_page)
        return page

    def _adopt(self, widget: QWidget) -> None:
        """把页面挂到可视区域并监听外部销毁。

        Args:
            widget: 要交由轮播管理的页面。
        """
        widget.hide()
        host = _PageHost(self._viewport)
        self._page_hosts[widget] = host
        widget.setParent(host)
        if self.isVisible():
            self._watch_drag_widgets(widget)
            self._raise_controls()
        widget.destroyed.connect(self._schedule_prune)

    @Slot()
    def _schedule_prune(self) -> None:
        """在页面销毁后排队清理，避免接收正在析构的对象。"""
        QTimer.singleShot(0, self, self._prune_deleted)

    def _prune_deleted(self) -> None:
        """使直接销毁页面也能重新选择有效内容。"""
        pages = [page for page in self._slides if isValid(page)]
        if len(pages) == len(self._slides):
            return
        previous_page = self._current
        previous_index = self._slides.index(previous_page) if previous_page in self._slides else -1
        for page in self._slides:
            if not isValid(page):
                self._page_hosts.pop(page).deleteLater()
        self._slides = pages
        if self.current_widget() is None:
            self._current = pages[min(max(previous_index, 0), len(pages) - 1)] if pages else None
        self._after_edit(previous_index, previous_page)

    def _refresh_pages(self) -> None:
        """根据页面集合刷新可视区尺寸、控件和计时。"""
        self._settle_pages()
        self._viewport.updateGeometry()
        self._refresh_controls()
        self._sync_autoplay()

    def _after_edit(self, index: int, page: QWidget | None, *, notify: bool = True) -> None:
        """终止已失效的过渡并刷新编辑后的页面集合。

        Args:
            index: 编辑前的当前页索引。
            page: 编辑前的当前页。
            notify: 是否立即发出索引变化信号。
        """
        self._navigation_revision += 1
        self._stop_motion()
        self._timer.stop()
        self._clear_drag()
        self._refresh_pages()
        if notify:
            self._emit_index_change(index, page)

    def _emit_index_change(self, index: int, page: QWidget | None) -> None:
        """结构变更后仅在索引或当前控件改变时通知。

        Args:
            index: 用于比较的旧索引。
            page: 用于比较的旧页面。
        """
        current = self.current_index()
        if current != index or self.current_widget() is not page:
            self.index_changed.emit(current)

    def play(self) -> None:
        """允许自动播放，从下一次满足条件时开始计时。"""
        self.set_autoplay(True)

    def pause(self) -> None:
        """手动暂停自动播放，直到再次调用 play。"""
        self.set_autoplay(False)

    def set_autoplay(self, enabled: bool) -> None:
        """开启或关闭自动播放。

        Args:
            enabled: 是否自动切页。
        """
        enabled = bool(enabled)
        changed = self._autoplay != enabled
        self._autoplay = enabled
        self._refresh_controls()
        self._sync_autoplay()
        if changed and self._autoplay == enabled:
            self.autoplay_changed.emit(enabled)

    def is_playing(self) -> bool:
        """查询自动轮播计时状态。

        Returns:
            自动切页计时器正在运行时返回 True。
        """
        return self._timer.isActive()

    def set_interval(self, interval: int) -> None:
        """设置自动播放停留时间，单位为毫秒。

        Args:
            interval: 每页停留的毫秒数。

        Raises:
            ValueError: 停留时间不为正数。
        """
        self._check_interval(interval)
        self._timer.setInterval(interval)
        self._sync_autoplay()

    def set_loop(self, loop: bool) -> None:
        """设置首尾是否互相衔接。

        Args:
            loop: 是否允许从首尾环绕切页。
        """
        self._loop = loop
        self._refresh_controls()
        self._sync_autoplay()

    def set_indicator(self, indicator: str) -> None:
        """切换圆点、计数或隐藏指示器。

        Args:
            indicator: 指示器模式，可选 dots、counter 或 none。

        Raises:
            ValueError: 模式无效或启用后与箭头位置冲突。
        """
        self._check_indicator(indicator)
        self._validate_navigation(self._controls_position, indicator=indicator)
        self._indicator = indicator
        self._refresh_controls()

    def set_show_controls(self, show: bool) -> None:
        """控制前进和后退按钮的显示。

        Args:
            show: 是否启用悬停时显示的前后箭头。

        Raises:
            ValueError: 启用箭头后与其他导航控件位置冲突。
        """
        self._validate_navigation(self._controls_position, arrows=bool(show))
        self._show_controls = bool(show)
        self._refresh_controls()

    def set_show_playback_control(self, show: bool) -> None:
        """设置悬停时是否显示播放和暂停按钮。

        Args:
            show: 是否启用播放按钮。

        Raises:
            ValueError: 播放按钮与已启用的箭头占用同一区域。
        """
        self._validate_navigation(self._controls_position, playback=bool(show))
        self._show_playback_control = bool(show)
        self._refresh_controls()

    def set_controls_position(self, position: str) -> None:
        """设置前进和后退按钮的位置。

        Args:
            position: 水平上、中、下，或垂直左、中、右对应的位置名。

        Raises:
            ValueError: 位置无效，或启用的控件占用同一区域。
        """
        self._validate_navigation(position)
        self._controls_position = position
        self._refresh_controls()

    def _validate_navigation(
        self,
        position: str,
        *,
        arrows: bool | None = None,
        playback: bool | None = None,
        indicator: str | None = None,
    ) -> None:
        """在修改任何控件前校验更新后的组合。

        Args:
            position: 更新后的箭头位置。
            arrows: 前后箭头的启用状态。None 表示沿用当前值。
            playback: 播放按钮的启用状态。None 表示沿用当前值。
            indicator: 指示器模式。None 表示沿用当前值。

        Raises:
            ValueError: 位置无效或启用的控件处于同一区域。
        """
        _validate_control_layout(
            position,
            horizontal=self._horizontal,
            arrows=self._show_controls if arrows is None else arrows,
            playback=self._show_playback_control if playback is None else playback,
            indicator=self._indicator if indicator is None else indicator,
        )

    def set_transition(self, transition: _Transition) -> None:
        """设置下一次切页使用的效果。

        Args:
            transition: slide、blur、scale、fade、spring 或自定义帧回调。

        Raises:
            ValueError: 效果名无效或传入对象不可调用。
        """
        self._check_transition(transition)
        self._transition = transition

    def set_transition_duration(self, duration: int) -> None:
        """设置下一次切页的总时长。

        Args:
            duration: 以毫秒计，0 表示立即切页。

        Raises:
            ValueError: 时长不为 Qt 支持的非负整数。
        """
        self._check_transition_duration(duration)
        self._transition_duration = duration

    def set_transition_options(
        self,
        *,
        blur_radius: float | None = None,
        scale_factor: float | None = None,
        fade_opacity: float | None = None,
        spring_strength: float | None = None,
    ) -> None:
        """更新下一次使用的内置动画参数。

        Args:
            blur_radius: 模糊效果的最大高斯模糊半径，单位为逻辑像素。
            scale_factor: 缩放效果在平移阶段的比例。
            fade_opacity: 淡入淡出中的最小不透明度。
            spring_strength: 弹簧效果的回弹强度。

        Raises:
            ValueError: 传入的参数超出有效范围，所有参数都保留原值。

        Note:
            省略或传 None 的参数保持原值。已启动的动画继续使用启动时的参数。
        """
        changes = {
            key: value
            for key, value in (
                ("blur_radius", blur_radius),
                ("scale_factor", scale_factor),
                ("fade_opacity", fade_opacity),
                ("spring_strength", spring_strength),
            )
            if value is not None
        }
        self._transition_options = replace(self._transition_options, **changes)

    def set_radius(self, radius: str) -> None:
        """更改视口圆角，并重新裁切当前页面和叠层。

        Args:
            radius: none、sm、md、lg 或对应长名。

        Raises:
            ValueError: 圆角档位无效。
        """
        self._check_radius(radius)
        self._radius = radius
        self._viewport.apply_radius()
        self._render_pages()

    def _toggle_autoplay(self) -> None:
        """响应播放和暂停按钮。"""
        if self._autoplay:
            self.pause()
        else:
            self.play()

    def _can_autoplay(self) -> bool:
        """判断是否允许启动或继续自动切页。

        Returns:
            满足播放、焦点、悬停及下一页条件时返回 True。
        """
        focus = QApplication.focusWidget()
        has_focus = focus is self or (focus is not None and self.isAncestorOf(focus))
        page = self.current_widget()
        return (
            self._autoplay
            and self.isVisible()
            and self.isEnabled()
            and self._drag is None
            and not self._motion_active
            and (not self._pause_on_hover or not self._hovered)
            and (not self._pause_on_focus or not has_focus)
            and page is not None
            and self._relative_page(page, 1) is not None
        )

    def _sync_autoplay(self) -> None:
        """只在允许时计时，重复事件保留同一轮倒计时。"""
        if self._can_autoplay():
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()

    def _advance_autoplay(self) -> None:
        """计时结束后转入正常的下一页切换路径。"""
        if self._can_autoplay():
            self.go_next()

    def _on_focus_changed(self) -> None:
        """根据轮播及其子控件的聚焦情况同步计时。"""
        self._sync_autoplay()

    def enterEvent(self, event) -> None:
        """在指针进入轮播时应用悬停暂停策略。

        Args:
            event: Qt 指针进入事件。
        """
        self._hovered = True
        self._sync_hover_controls()
        self._sync_autoplay()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        """在指针离开轮播时恢复具备条件的播放。

        Args:
            event: Qt 指针离开事件。
        """
        self._hovered = False
        self._sync_hover_controls()
        self._sync_autoplay()
        super().leaveEvent(event)

    def showEvent(self, event) -> None:
        """显示时监听页面事件并检查自动播放。

        Args:
            event: Qt 显示事件。
        """
        super().showEvent(event)
        self._raise_controls()
        self._watch_page_events(True)
        self._schedule_glass()
        self._sync_autoplay()

    def hideEvent(self, event) -> None:
        """隐藏时停止计时和手势，并稳定选中页。

        Args:
            event: Qt 隐藏事件。
        """
        self._timer.stop()
        self._watch_page_events(False)
        self._hovered = False
        self._sync_hover_controls(instant=True)
        self._glass_timer.stop()
        self._clear_drag()
        self._navigation_revision += 1
        self._stop_motion()
        self._settle_pages()
        self._position_controls()
        super().hideEvent(event)

    def changeEvent(self, event) -> None:
        """应用 Qt 的方向或禁用状态变化。

        Args:
            event: Qt 布局方向或启用状态等变化事件。
        """
        super().changeEvent(event)
        if not hasattr(self, "_indicator_surface"):
            return
        if event.type() == QEvent.Type.LayoutDirectionChange:
            self._update_direction_icons()
            self._position_controls()
            self._render_pages()
        elif event.type() == QEvent.Type.EnabledChange:
            if not self.isEnabled() and self._drag is not None:
                self._clear_drag()
                self._settle_pages()
                self._position_controls()
            self._sync_autoplay()
