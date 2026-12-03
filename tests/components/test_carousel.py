"""验证 Carousel 的页面管理、交互和过渡。"""

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QEnterEvent, QPainter
from PySide6.QtWidgets import QApplication, QGraphicsOpacityEffect, QVBoxLayout, QWidget

from hero_side_ui import Button, Carousel, CarouselTransitionFrame, Input, ThemeProvider
from tests._waits import flush, until
from tests.components._carousel_helpers import _finish, _hover, _in_view, _pointer, _show


class TestSlides:
    """验证首尾索引、页面所有权与导航控件。"""

    def test_empty_single_and_loop(self, qtbot):
        """验证空轮播、单页和循环切页的索引与信号。"""
        carousel = Carousel(autoplay=True, loop=False, disable_animation=True)
        _host = _show(qtbot, carousel)
        changed, finished = [], []
        carousel.index_changed.connect(changed.append)
        carousel.transition_finished.connect(finished.append)
        assert (carousel.count(), carousel.current_index(), carousel.current_widget()) == (
            0,
            -1,
            None,
        )
        assert carousel.take_slide(0) is None
        assert not carousel.go_next()
        assert carousel._indicator_surface.isHidden()

        first, second = QWidget(), QWidget()
        carousel.add_slide(first)
        assert carousel.current_widget() is first
        assert carousel._indicator_surface.isHidden()
        assert not carousel.is_playing()
        assert not carousel.set_current_index(-1)
        carousel.add_slide(second)
        _hover(carousel, True)
        assert carousel._previous.isVisible() and not carousel._previous.isEnabled()
        assert carousel._next.isEnabled()
        assert carousel._next.icon().isNull() is False

        carousel._next.click()
        assert carousel.current_widget() is second
        assert not carousel.go_next()
        assert not carousel._next.isEnabled()
        carousel.set_loop(True)
        assert carousel.go_next()
        assert carousel.current_index() == 0
        assert carousel.go_previous()
        assert carousel.current_index() == 1
        assert changed == [0, 1, 0, 1]
        assert finished == [1, 0, 1]
        assert not carousel._next.graphicsEffect().isEnabled()

    def test_page_filters_follow_host_visibility(self, qtbot):
        """隐藏时移除页面的事件过滤器，再显示后恢复拖动。"""
        page = QWidget()
        carousel = Carousel([page, QWidget()], disable_animation=True)
        host = _show(qtbot, carousel)
        host.hide()
        child = QWidget(page)
        child.setGeometry(10, 10, 180, 100)
        child.show()
        host.show()
        flush(qtbot)
        start = QPoint(150, 50)
        _pointer(child, QEvent.Type.MouseButtonPress, start)
        _pointer(child, QEvent.Type.MouseMove, start - QPoint(135, 0))
        _pointer(child, QEvent.Type.MouseButtonRelease, start - QPoint(135, 0))
        assert carousel.current_index() == 1

    def test_mutations_preserve_selected_page_and_return_detached_widget(self, qtbot):
        """验证增删页面保留选中项并交还取出的页面。"""
        pages = [QWidget() for _ in range(3)]
        carousel = Carousel(pages, initial_index=1)
        _host = _show(qtbot, carousel)
        changed = []
        carousel.index_changed.connect(changed.append)
        inserted = QWidget()
        carousel.insert_slide(0, inserted)
        assert (carousel.current_index(), carousel.current_widget()) == (2, pages[1])
        assert carousel.take_slide(2) is pages[1]
        qtbot.addWidget(pages[1])
        assert pages[1].parentWidget() is None and pages[1].isHidden()
        assert carousel.current_widget() is pages[2]
        assert changed == [2, 2]

        pages[2].deleteLater()
        flush(qtbot)
        until(qtbot, lambda: carousel.count() == 2)
        assert carousel.current_widget() is pages[0]
        assert changed == [2, 2, 1]
        with pytest.raises(ValueError):
            carousel.add_slide(pages[0])
        with pytest.raises(ValueError):
            carousel.add_slide(carousel)

    def test_dots_counter_and_controls(self, qtbot):
        """验证圆点、页码和导航箭头的配置。"""
        carousel = Carousel(
            [QWidget() for _ in range(12)], initial_index=99, disable_animation=True
        )
        host = _show(qtbot, carousel)
        assert carousel.current_index() == 11
        indicator = carousel._indicator_surface
        assert list(indicator._active_buttons) == list(range(12))
        assert all(mark.opacity > 0.5 for mark in indicator._marks)
        host.resize(242, 250)
        assert indicator.width() < 320
        assert all(
            indicator.rect().contains(button.geometry())
            for button in indicator._active_buttons.values()
        )
        assert list(indicator._active_buttons) == list(range(12))
        indicator._active_buttons[0].click()
        assert carousel.current_index() == 0
        carousel.set_indicator("counter")
        assert carousel._counter.isVisible()
        assert carousel._counter.text() == "1 / 12"
        carousel.set_show_controls(False)
        assert carousel._previous.isHidden() and carousel._next.isHidden()
        carousel.set_indicator("none")
        assert carousel._indicator_surface.isHidden()

    @pytest.mark.parametrize(
        "options",
        [
            {"interval": 0},
            {"orientation": "unknown"},
            {"indicator": "unknown"},
            {"radius": "full"},
            {"transition_duration": -1},
            {"transition_duration": 0.5},
            {"transition": "unregistered"},
            {"theme": "unknown"},
        ],
    )
    def test_invalid_configurations(self, options):
        """构造轮播时拒绝无效的选项。"""
        with pytest.raises(ValueError):
            Carousel(**options)


class TestOverlays:
    """验证控件留在视口内并按要求切换外观。"""

    def test_arrows_fade_reversibly_on_opposite_edges(self, qtbot):
        """验证两侧箭头能从当前透明度反向淡入淡出。"""
        carousel = Carousel([QWidget(), QWidget()], loop=True)
        _host = _show(qtbot, carousel)
        _hover(carousel, False)
        if carousel._arrows_motion is not None:
            carousel._arrows_motion.setCurrentTime(300)
        assert carousel._previous.isHidden() and carousel._next.isHidden()
        before = carousel.current_widget().geometry()

        _hover(carousel, True)
        motion = carousel._arrows_motion
        assert motion.duration() == 300
        assert carousel._next.graphicsEffect() is carousel._next._press_scale._effect
        motion.setCurrentTime(150)
        opacity = carousel._previous.graphicsEffect().opacity()
        assert 0 < opacity < 1
        assert carousel._next.graphicsEffect().opacity() == opacity
        view = carousel._viewport
        assert carousel._previous.parentWidget() is carousel._next.parentWidget() is view
        assert carousel._previous.x() == 12
        assert view.width() - carousel._next.geometry().right() - 1 == 12
        assert abs(carousel._next.geometry().center().y() - view.rect().center().y()) <= 1
        assert carousel.current_widget().geometry() == before

        _hover(carousel, False)
        exit_motion = carousel._arrows_motion
        assert exit_motion.duration() == 300 and exit_motion.startValue() == opacity
        exit_motion.setCurrentTime(150)
        _hover(carousel, True)
        assert carousel._arrows_motion.startValue() == carousel._previous.graphicsEffect().opacity()
        carousel.set_show_controls(False)
        assert carousel._previous.isHidden() and carousel._next.isHidden()

    def test_two_pages_leave_a_gap_between_the_capsule_and_dot(self, qtbot):
        """两页时保留完整间距，两个标记各自可见且可点击。"""
        carousel = Carousel([QWidget(), QWidget()], disable_animation=True)
        _host = _show(qtbot, carousel)
        indicator = carousel._indicator_surface
        first, second = indicator._marks
        assert second.x - first.x == pytest.approx(25)

        for index in (0, 1, 0):
            qtbot.mouseClick(indicator._active_buttons[index], Qt.MouseButton.LeftButton)
            assert carousel.current_index() == index
            pill, _ = indicator._pill_path()
            other = indicator._marks[1 - index]
            bounds = pill.boundingRect()
            assert abs(other.x - bounds.center().x()) > bounds.width() / 2 + other.radius

    def test_counter_rolls_digits_and_keeps_latest_requested_page(self, qtbot):
        """跨十进位只滚动变化的位，快速切换时继续最新页码。"""
        carousel = Carousel([QWidget() for _ in range(12)], indicator="counter", initial_index=8)
        _host = _show(qtbot, carousel)
        counter = carousel._counter
        assert counter.text() == "9 / 12"
        assert carousel.go_next()
        assert counter._target == (10, 12)
        assert [column[3] for column in counter._columns] == [18, 0, 0, 0]
        assert all(old == new for old, new, _, _ in counter._columns[2:])
        roll = counter._roll
        roll.setCurrentTime(80)
        assert counter._elapsed == pytest.approx(80)

        carousel.go_next()
        carousel.go_next()
        roll.setCurrentTime(roll.duration())
        assert counter._target == (12, 12)
        assert counter.text() == "12 / 12"
        roll = counter._roll
        roll.setCurrentTime(roll.duration())
        assert carousel.go_previous()
        assert counter._columns[1][2] == -1
        carousel.set_current_index(2, animate=False)
        assert counter._roll is None and counter._start == counter._target == (3, 12)

    def test_indicator_stays_bottom_center_and_selected_dot_lengthens(self, qtbot):
        """验证指示器底部居中并拉长选中的圆点。"""
        carousel = Carousel([QWidget(), QWidget(), QWidget()], disable_animation=True)
        host = _show(qtbot, carousel)
        view, indicator = carousel._viewport, carousel._indicator_surface
        first, second, third = indicator._active_buttons.values()
        assert first.isChecked() and first.width() == second.width() == third.width()
        initial = indicator.pill_rect()
        assert initial.width() == 24
        second.click()
        assert second.isChecked() and indicator.pill_rect().center().x() > initial.center().x()
        second.click()
        assert second.isChecked()
        until(qtbot, lambda: not indicator.glass.blurred.isNull())
        for mode in ("dots", "counter"):
            carousel.set_indicator(mode)
            bounds = indicator.geometry()
            assert indicator.parentWidget() is view and view.rect().contains(bounds)
            assert abs(bounds.center().x() - view.rect().center().x()) <= 1
            assert view.height() - bounds.bottom() - 1 == 12
            assert carousel.current_widget().geometry() == view.rect()
        old = indicator.x()
        host.resize(680, 340)
        assert indicator.x() > old

    def test_dot_spring_stretches_and_retargets_without_moving_hit_areas(self, qtbot):
        """前后缘有速度差，反向时延续当前画面和速度。"""
        carousel = Carousel([QWidget(), QWidget(), QWidget()])
        _host = _show(qtbot, carousel)
        indicator = carousel._indicator_surface
        initial = indicator.pill_rect()
        targets = [dot.geometry() for dot in indicator._active_buttons.values()]

        assert carousel.go_next()
        runner = indicator._motion
        runner.setCurrentTime(65)
        moving = indicator.pill_rect()
        assert moving.width() > initial.width()
        assert moving.center().x() > initial.center().x()
        assert [dot.geometry() for dot in indicator._active_buttons.values()] == targets

        edges = indicator._edges
        assert carousel.go_previous()
        assert indicator.pill_rect() == moving and indicator._edges == edges
        runner = indicator._motion
        runner.setCurrentTime(runner.duration())
        assert indicator.pill_rect() == initial
        carousel.set_current_index(2, animate=False)
        assert indicator._motion is None

    def test_wheel_rolls_and_fades_at_both_edges(self, qtbot):
        """中央圆点随翻页移动，两侧同时缩小、压缩间距并淡出。"""
        carousel = Carousel([QWidget() for _ in range(18)], initial_index=8)
        _host = _show(qtbot, carousel)
        indicator = carousel._indicator_surface
        initial = indicator.pill_rect()
        marks = {mark.index: mark for mark in indicator._marks}
        center, outer = marks[8], marks[13]
        assert outer.radius < center.radius and 0 < outer.opacity < center.opacity
        assert outer.y > center.y
        assert center.x - marks[7].x > outer.x - marks[12].x
        assert carousel.go_next()
        assert indicator._target == (9, initial.center().x())
        assert indicator._phase == 8
        runner = indicator._phase_motion
        runner.setCurrentTime(90)
        assert 8 < indicator._phase < 9
        moved = next(mark for mark in indicator._marks if mark.index == 8)
        assert moved.x < center.x
        indicator._motion.setCurrentTime(42)
        assert indicator.pill_rect().width() > initial.width()
        runner.setCurrentTime(runner.duration())
        assert indicator._phase == 9
        assert len(indicator._buttons) <= 13

    def test_wheel_threshold_wrap_and_real_click_targets(self, qtbot):
        """第十三页启用滚轮，首尾点击遵循可见方向。"""
        carousel = Carousel([QWidget() for _ in range(12)], disable_animation=True)
        _host = _show(qtbot, carousel)
        indicator = carousel._indicator_surface
        carousel.add_slide(QWidget())
        assert all(mark.index >= 0 for mark in indicator._marks)
        assert indicator._marks[0].x == indicator.width() / 2
        carousel.set_loop(True)
        assert len({mark.index for mark in indicator._marks}) == len(indicator._marks)
        trailing = indicator._active_buttons[12]
        qtbot.mouseClick(trailing, Qt.MouseButton.LeftButton)
        assert carousel.current_index() == 12 and indicator._phase == -1
        assert carousel.go_next()
        assert carousel.current_index() == 0 and indicator._phase == 0
        taken = carousel.take_slide(12)
        taken.deleteLater()
        assert list(indicator._active_buttons) == list(range(12))

    def test_dot_curvature_and_edge_fade_build_from_five_pages(self, qtbot):
        """从平直到弧形逐档过渡，十二页以内保留所有点击目标。"""
        carousel = Carousel([QWidget() for _ in range(4)], disable_animation=True)
        _host = _show(qtbot, carousel)
        indicator = carousel._indicator_surface
        previous = (0.0, 4.0, 1.0)
        for count in range(4, 13):
            if count > 4:
                carousel.add_slide(QWidget())
            center = indicator._marks[count // 2]
            edge = indicator._marks[0]
            profile = (edge.y - center.y, edge.radius, edge.opacity)
            if count == 4:
                assert profile == previous
            else:
                assert profile[0] > previous[0]
                assert profile[1] < previous[1]
                assert profile[2] < previous[2]
            assert list(indicator._active_buttons) == list(range(count))
            previous = profile

    def test_seven_page_capsule_rotates_scales_and_fades_along_the_arc(self, qtbot):
        """七页时，胶囊在两侧倾斜缩小，回到中央恢复完整外观。"""
        carousel = Carousel([QWidget() for _ in range(7)], disable_animation=True)
        _host = _show(qtbot, carousel)
        indicator = carousel._indicator_surface
        frames = []
        for page in range(7):
            carousel.set_current_index(page, animate=False)
            rect, pose = indicator._pill_geometry()
            path, opacity = indicator._pill_path()
            mark = indicator._marks[page]
            assert rect.center().y() == pytest.approx(mark.y, abs=1e-4)
            assert opacity == pytest.approx(mark.opacity, abs=1e-4)
            assert (
                path.boundingRect().height() > rect.height()
                if pose.angle
                else (path.boundingRect().height() == pytest.approx(rect.height()))
            )
            frames.append((rect.size(), pose))

        left, middle, right = frames[0], frames[3], frames[-1]
        assert left[1].angle < frames[1][1].angle < middle[1].angle == 0
        assert 0 < frames[5][1].angle < right[1].angle
        assert left[1].angle == pytest.approx(-right[1].angle)
        assert left[0].width() < middle[0].width() and right[0].width() < middle[0].width()
        assert left[0].height() < middle[0].height() and right[0].height() < middle[0].height()
        assert left[1].opacity < middle[1].opacity and right[1].opacity < middle[1].opacity

    @pytest.mark.parametrize("count", [4, 7, 18])
    def test_drag_scrubs_indicator_forwards_and_back_before_release(self, qtbot, count):
        """拖拽比例实时控制胶囊和滚轮，取消与提交都承接当前进度。"""
        carousel = Carousel([QWidget() for _ in range(count)], initial_index=1)
        _host = _show(qtbot, carousel)
        indicator, view = carousel._indicator_surface, carousel._viewport
        start = view.rect().center()
        far, near = view.width() // 2, view.width() // 8

        def check_progress(distance: int) -> None:
            """检查滚轮进度或胶囊在弧线上的坐标。

            Args:
                distance: 从拖动起点移动的水平像素数。
            """
            progress = distance / view.width()
            if count > 12:
                assert indicator._phase == pytest.approx(1 + progress)
            else:
                current = indicator._marks[1]
                neighbor = indicator._marks[2 if distance > 0 else 0]
                rect, pose = indicator._pill_geometry()
                center = rect.center()
                assert center.x() == pytest.approx(
                    current.x + (neighbor.x - current.x) * abs(progress)
                )
                if count == 4:
                    assert pose.angle == 0 and pose.scale == 1 and pose.opacity == 1
                else:
                    assert min(current.y, neighbor.y) < center.y() < max(current.y, neighbor.y)
                    assert (
                        min(current.opacity, neighbor.opacity)
                        < pose.opacity
                        < max(current.opacity, neighbor.opacity)
                    )

        _pointer(view, QEvent.Type.MouseButtonPress, start)
        _pointer(view, QEvent.Type.MouseMove, start - QPoint(far, 0))
        assert carousel.current_index() == 1
        check_progress(far)
        _pointer(view, QEvent.Type.MouseMove, start + QPoint(near, 0))
        check_progress(-near)
        _pointer(view, QEvent.Type.MouseMove, start - QPoint(near, 0))
        check_progress(near)
        before = indicator.pill_rect()
        phase = indicator._phase
        _pointer(view, QEvent.Type.MouseButtonRelease, start - QPoint(near, 0))
        assert carousel.current_index() == 1
        assert indicator.pill_rect() == before and indicator._phase == phase
        if count > 12:
            runner = indicator._phase_motion
            runner.setCurrentTime(runner.duration())
            assert indicator._phase == 1
        runner = indicator._motion
        runner.setCurrentTime(runner.duration())
        _finish(qtbot, carousel)

        _pointer(view, QEvent.Type.MouseButtonPress, start)
        _pointer(view, QEvent.Type.MouseMove, start - QPoint(far, 0))
        before, phase = indicator.pill_rect(), indicator._phase
        _pointer(view, QEvent.Type.MouseButtonRelease, start - QPoint(far, 0))
        assert carousel.current_index() == 2
        assert indicator.pill_rect() == before and indicator._phase == phase
        if count > 12:
            runner = indicator._phase_motion
            runner.setCurrentTime(runner.duration())
            assert indicator._phase == 2

    def test_radius_clips_viewport_and_updates_at_runtime(self, qtbot):
        """验证运行时调整圆角会更新视口裁切。"""
        carousel = Carousel([QWidget()], radius="lg")
        _host = _show(qtbot, carousel)
        viewport = carousel._viewport
        assert not viewport.mask().contains(QPoint(0, 0))
        assert viewport.mask().contains(viewport.rect().center())
        carousel.set_radius("none")
        assert viewport.mask().isEmpty()
        carousel.set_radius("sm")
        assert not viewport.mask().isEmpty()

    def test_dots_blur_the_slide_and_follow_the_theme(self, qtbot):
        """高斯模糊采样页面的真实像素，主题变化只更新中性色。"""

        class SplitColor(QWidget):
            """绘制一条可用于观察模糊效果的黑白边界。"""

            def paintEvent(self, event):
                """绘制供模糊效果采样的测试图案。

                Args:
                    event: Qt 绘制事件。
                """
                with QPainter(self) as painter:
                    painter.fillRect(self.rect(), Qt.GlobalColor.white)
                    painter.fillRect(0, 0, self.width() // 2, self.height(), Qt.GlobalColor.black)

        provider = ThemeProvider.instance()
        original_mode = provider.mode
        carousel = Carousel([SplitColor(), QWidget()], disable_animation=True, draggable=False)
        _host = _show(qtbot, carousel)
        indicator = carousel._indicator_surface
        try:
            until(qtbot, lambda: not indicator.glass.blurred.isNull())
            raw, blurred = indicator.glass.raw, indicator.glass.blurred.toImage()
            midpoint = raw.rect().center()
            assert raw.pixelColor(midpoint) in (QColor("black"), QColor("white"))
            assert 0 < blurred.pixelColor(midpoint).value() < 255
            provider.set_mode("dark")
            dark_tint = indicator.tint
            provider.set_mode("light")
            assert dark_tint.value() < 64 and indicator.tint.value() > 223
            for tint in (dark_tint, indicator.tint):
                channels = (tint.red(), tint.green(), tint.blue())
                assert max(channels) - min(channels) <= 4
                assert 192 < tint.alpha() < 224
        finally:
            provider.set_mode(original_mode)

    def test_play_button_at_top_blends_only_icons_for_200_ms(self, qtbot):
        """验证顶部按钮用 200 毫秒交叉淡化图标。"""
        carousel = Carousel(
            [QWidget(), QWidget()], loop=True, show_controls=False, show_playback_control=True
        )
        _host = _show(qtbot, carousel)
        button = carousel._play_button
        _hover(carousel, False)
        assert button.isHidden()
        carousel.play()
        assert button.isHidden()
        _hover(carousel, True)
        assert carousel._play_visibility.duration() == 300
        carousel._play_visibility.setCurrentTime(300)
        assert button.isVisible() and not button.icon().isNull()
        assert button.text() == "" and button.accessibleName() == "暂停自动播放"
        assert abs(button.geometry().center().x() - carousel._viewport.rect().center().x()) <= 1
        assert button.y() == 12
        pause_key = button.icon().cacheKey()
        button.click()
        motion = carousel._play_motion
        assert motion.duration() == 200
        motion.setCurrentTime(100)
        assert 0 < carousel._play_progress < 1 and button.icon().cacheKey() != pause_key
        motion.setCurrentTime(200)
        assert button.isVisible() and button.accessibleName() == "开始自动播放"
        assert carousel._play_progress == 0
        button.click()
        assert carousel._play_motion.duration() == 200
        _hover(carousel, False)
        assert button.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        carousel._play_visibility.setCurrentTime(300)
        assert button.isHidden()

    def test_flat_buttons_sample_live_descendant_updates(self, qtbot):
        """箭头和播放按钮随页面内部控件重绘刷新真实模糊。"""

        class Stripes(QWidget):
            """在一次局部更新后改变玻璃背后的内容。"""

            dark = Qt.GlobalColor.black

            def paintEvent(self, event):
                """绘制供模糊效果采样的测试图案。

                Args:
                    event: Qt 绘制事件。
                """
                with QPainter(self) as painter:
                    for x in range(0, self.width(), 10):
                        color = Qt.GlobalColor.white if x % 20 == 0 else self.dark
                        painter.fillRect(x, 0, 10, self.height(), color)

        page = QWidget()
        stripes = Stripes()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(stripes)
        carousel = Carousel(
            [page, QWidget()],
            autoplay=True,
            show_playback_control=True,
            loop=True,
            disable_animation=True,
        )
        _host = _show(qtbot, carousel)
        _hover(carousel, True)
        buttons = (carousel._previous, carousel._next, carousel._play_button)
        until(qtbot, lambda: all(not button.glass.blurred.isNull() for button in buttons))
        assert all(button._variant == "flat" and button._color == "default" for button in buttons)
        snapshots = [button.glass.raw for button in buttons]
        assert all(
            button.glass.blurred.toImage() != raw
            for button, raw in zip(buttons, snapshots, strict=True)
        )
        stripes.dark = Qt.GlobalColor.red
        stripes.update()
        until(
            qtbot,
            lambda: all(
                button.glass.raw != raw for button, raw in zip(buttons, snapshots, strict=True)
            ),
        )


class TestMotion:
    """验证动画进度、窗口缩放和中途反向切换。"""

    def test_resize_and_reverse_continue_from_visible_pages(self, qtbot):
        """验证缩放宿主与反向切页延续当前可见位置。"""
        pages = [QWidget() for _ in range(3)]
        carousel = Carousel(pages)
        host = _show(qtbot, carousel)
        finished = []
        carousel.transition_finished.connect(finished.append)
        assert carousel.go_next()
        carousel._motion.setCurrentTime(90)
        assert pages[0].isVisible() and pages[1].isVisible()
        view = carousel._viewport
        assert _in_view(pages[0], view).right() + 1 == _in_view(pages[1], view).left()

        old_runner = carousel._motion
        host.resize(610, 300)
        assert carousel._motion is old_runner
        assert pages[0].width() == carousel._viewport.width()
        assert _in_view(pages[0], view).right() + 1 == _in_view(pages[1], view).left()

        visible = [_in_view(page, view) for page in pages[:2]]
        assert carousel.go_next()
        assert [_in_view(page, view) for page in pages[:2]] == visible
        assert carousel.current_index() == 2
        assert carousel.go_previous()
        assert [_in_view(page, view) for page in pages[:2]] == visible
        _finish(qtbot, carousel)
        assert carousel.current_widget() is pages[1]
        assert pages[1].geometry() == carousel._viewport.rect()
        assert pages[0].isHidden() and pages[2].isHidden()
        assert finished == [1]

    def test_reentrant_navigation_only_completes_last_target(self, qtbot):
        """验证重入切页只为最后一个目标发出完成信号。"""
        carousel = Carousel([QWidget() for _ in range(3)], disable_animation=True)
        _host = _show(qtbot, carousel)
        signals = []

        def on_change(index):
            """收到目标页索引后发起后续切页。

            Args:
                index: 当前选中的页索引。
            """
            signals.append(("changed", index))
            if index == 1:
                carousel.set_current_index(2)

        carousel.index_changed.connect(on_change)
        carousel.transition_finished.connect(lambda index: signals.append(("finished", index)))
        carousel.go_next()
        assert signals == [("changed", 1), ("changed", 2), ("finished", 2)]
        assert carousel.current_widget().geometry() == carousel._viewport.rect()

    def test_page_show_can_redirect_navigation(self, qtbot):
        """页面显示时请求再切一页，旧过渡不会留下可见页面。"""

        class RedirectingPage(QWidget):
            """在首次进入视口时触发另一次导航。"""

            redirect = None

            def showEvent(self, event):
                """页面首次显示时调用待执行的切页动作。

                Args:
                    event: Qt 显示事件。
                """
                super().showEvent(event)
                if self.redirect is not None:
                    callback, self.redirect = self.redirect, None
                    callback()

        pages = [QWidget(), RedirectingPage(), QWidget()]
        carousel = Carousel(pages, disable_animation=True)
        _host = _show(qtbot, carousel)
        finished = []
        carousel.transition_finished.connect(finished.append)
        pages[1].redirect = carousel.go_next
        assert carousel.go_next()
        assert finished == [2]
        assert [page.isVisible() for page in pages] == [False, False, True]
        assert carousel.current_widget().geometry() == carousel._viewport.rect()

    def test_drag_threshold_resistance_and_child_click(self, qtbot):
        """验证拖动阈值、边界阻尼与子控件点击。"""
        first = QWidget()
        child = Button("执行", parent=first, disable_animation=True)
        child.move(10, 10)
        carousel = Carousel([first, QWidget()], disable_animation=False)
        _host = _show(qtbot, carousel)
        clicked = []
        child.clicked.connect(lambda: clicked.append(True))
        qtbot.mouseClick(child, Qt.MouseButton.LeftButton)
        assert clicked == [True]
        assert carousel.current_index() == 0

        viewport = carousel._viewport
        start = QPoint(viewport.width() // 2, viewport.height() // 2)
        _pointer(viewport, QEvent.Type.MouseButtonPress, start)
        _pointer(viewport, QEvent.Type.MouseMove, start - QPoint(1, 0))
        assert _in_view(first, viewport).x() == 0
        _pointer(viewport, QEvent.Type.MouseMove, start - QPoint(36, 0))
        assert _in_view(first, viewport).x() == -36
        _pointer(viewport, QEvent.Type.MouseButtonRelease, start - QPoint(36, 0))
        assert carousel.current_index() == 0
        _finish(qtbot, carousel)
        assert _in_view(first, viewport).x() == 0

        _pointer(viewport, QEvent.Type.MouseButtonPress, start)
        _pointer(viewport, QEvent.Type.MouseMove, start + QPoint(135, 0))
        assert 0 < _in_view(first, viewport).x() < 135
        _pointer(viewport, QEvent.Type.MouseButtonRelease, start + QPoint(135, 0))
        _finish(qtbot, carousel)
        assert carousel.current_index() == 0

        _pointer(viewport, QEvent.Type.MouseButtonPress, start)
        _pointer(viewport, QEvent.Type.MouseMove, start - QPoint(140, 0))
        _pointer(viewport, QEvent.Type.MouseButtonRelease, start - QPoint(140, 0))
        assert carousel.current_index() == 1
        _finish(qtbot, carousel)
        assert first.isHidden()

    def test_vertical_rtl_and_keyboard_focus(self, qtbot):
        """验证垂直方向、从右到左布局和键盘焦点。"""
        field = Input(value="abc")
        carousel = Carousel([field, QWidget()], orientation="vertical", disable_animation=True)
        host = _show(qtbot, carousel)
        QApplication.setActiveWindow(host)
        carousel.setFocus()
        until(qtbot, carousel.hasFocus)
        qtbot.keyClick(carousel, Qt.Key.Key_Down)
        assert carousel.current_index() == 1
        qtbot.keyClick(carousel, Qt.Key.Key_Up)
        assert carousel.current_index() == 0
        field.line_edit.setFocus()
        until(qtbot, field.line_edit.hasFocus)
        qtbot.keyClick(field.line_edit, Qt.Key.Key_Down)
        assert carousel.current_index() == 0

        mirrored = Carousel([QWidget(), QWidget()], disable_animation=True)
        mirrored.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        other = _show(qtbot, mirrored)
        QApplication.setActiveWindow(other)
        mirrored.setFocus()
        until(qtbot, mirrored.hasFocus)
        qtbot.keyClick(mirrored, Qt.Key.Key_Left)
        assert mirrored.current_index() == 1

    def test_vertical_drag_moves_pages_along_vertical_axis(self, qtbot):
        """验证垂直拖动时页面沿纵轴移动。"""
        slides = [QWidget(), QWidget()]
        carousel = Carousel(slides, orientation="vertical", disable_animation=True)
        _host = _show(qtbot, carousel)
        viewport = carousel._viewport
        start = viewport.rect().center()
        end = start - QPoint(0, viewport.height() // 3)
        _pointer(viewport, QEvent.Type.MouseButtonPress, start)
        _pointer(viewport, QEvent.Type.MouseMove, end)
        assert _in_view(slides[0], viewport).y() == end.y() - start.y()
        assert _in_view(slides[0], viewport).x() == 0
        _pointer(viewport, QEvent.Type.MouseButtonRelease, end)
        assert carousel.current_widget() is slides[1]

    def test_drag_from_child_added_after_page_is_visible(self, qtbot):
        """拖动能从动态加入的后代开始，并可越过整页后释放。"""
        first, second = QWidget(), QWidget()
        carousel = Carousel([first, second], disable_animation=True)
        _host = _show(qtbot, carousel)
        child = QWidget(first)
        child.show()
        flush(qtbot)
        start = child.rect().center()
        _pointer(child, QEvent.Type.MouseButtonPress, start)
        assert carousel._drag is not None
        viewport = carousel._viewport
        end = QPoint(-viewport.width() - 10, start.y())
        _pointer(viewport, QEvent.Type.MouseMove, end)
        assert first.isHidden() and second.geometry() == viewport.rect()
        _pointer(viewport, QEvent.Type.MouseButtonRelease, end)
        assert carousel.current_widget() is second
        assert carousel._drag is None


class TestTransitionEffects:
    """验证切页阶段、实时绘制与自定义接口。"""

    @pytest.mark.parametrize("duration", [300, 600])
    def test_scale_has_three_phases(self, qtbot, duration):
        """缩放段保持位置，平移段保持 95%，最后回到完整尺寸。"""
        first, second = QWidget(), QWidget()
        carousel = Carousel([first, second], transition="scale", transition_duration=duration)
        _host = _show(qtbot, carousel)
        view = carousel._viewport
        assert carousel.go_next()
        motion = carousel._motion
        assert motion.duration() == duration
        motion.setCurrentTime(duration // 4)
        assert _in_view(first, view).x() == 0
        assert carousel._page_visuals[first][0] == pytest.approx(0.95)
        motion.setCurrentTime(duration // 2)
        assert _in_view(second, view).x() == pytest.approx(view.width() / 2, abs=1)
        assert all(look[0] == pytest.approx(0.95) for look in carousel._page_visuals.values())
        motion.setCurrentTime(7 * duration // 8)
        assert _in_view(second, view).x() == 0
        assert 0.95 < carousel._page_visuals[second][0] < 1
        _finish(qtbot, carousel)
        assert first.isHidden() and not carousel._page_hosts[second].effect.isEnabled()

    def test_scale_keeps_the_corner_radius_as_the_page_shrinks(self, qtbot):
        """在实际缩放图像的角落采样，确认圆角随页面移动。"""
        first = QWidget()
        first.setStyleSheet("background: #ff0000")
        carousel = Carousel([first, QWidget()], transition="scale", radius="lg", indicator="none")
        _host = _show(qtbot, carousel)
        carousel.go_next()
        carousel._motion.pause()
        carousel._motion.setCurrentTime(75)
        view = carousel._viewport
        dpr = view.devicePixelRatioF()
        corner = QPoint(
            round((view.width() * 0.025 + 1) * dpr), round((view.height() * 0.025 + 1) * dpr)
        )
        dpr_step = max(1, round(16 * dpr))
        rounded = view.grab().toImage()
        assert rounded.pixelColor(corner) != QColor("red")
        assert rounded.pixelColor(corner + QPoint(dpr_step, dpr_step)) == QColor("red")
        carousel.set_radius("none")
        square = view.grab().toImage()
        assert square.pixelColor(corner) == QColor("red")

    @pytest.mark.parametrize("transition", ["blur", "fade"])
    def test_opacity_effects_continue_from_current_frame(self, qtbot, transition):
        """动画与页面自带效果可以共存，反向从当前显示状态开始。"""
        first, second = QWidget(), QWidget()
        own_effect = QGraphicsOpacityEffect(first, opacity=0.8)
        first.setGraphicsEffect(own_effect)
        carousel = Carousel([first, second], transition=transition, indicator="none")
        _host = _show(qtbot, carousel)
        carousel.go_next()
        assert carousel._motion.duration() == 300
        carousel._motion.setCurrentTime(45)
        initial = carousel._page_visuals.copy()
        assert 0 < initial[first][1] < 1 and 0 < initial[second][1] < 1
        if transition == "blur":
            assert 0 < initial[first][2] < initial[second][2]
        else:
            assert initial[first][2] == initial[second][2] == 0
        carousel.go_previous()
        assert all(
            carousel._page_visuals[page] == pytest.approx(look) for page, look in initial.items()
        )
        carousel.set_transition("slide")
        carousel.set_transition_duration(500)
        assert carousel._motion.duration() == 300
        _finish(qtbot, carousel)
        assert first.graphicsEffect() is own_effect
        carousel.go_next()
        assert carousel._motion.duration() == 500
        assert not carousel._page_hosts[first].effect.isEnabled()

    def test_blur_samples_live_page_paints(self, qtbot):
        """在模糊帧中检查高反差图案的边缘和更新后的颜色。"""

        class Pattern(QWidget):
            """绘制一条可改变颜色的横向边界。"""

            color = QColor("white")

            def paintEvent(self, event):
                """绘制供模糊效果采样的测试图案。

                Args:
                    event: Qt 绘制事件。
                """
                with QPainter(self) as painter:
                    painter.fillRect(self.rect(), QColor("black"))
                    painter.fillRect(0, 0, self.width(), self.height() // 2, self.color)

        first = Pattern()
        carousel = Carousel([first, QWidget()], transition="blur", indicator="none", radius="none")
        _host = _show(qtbot, carousel)
        carousel.go_next()
        motion = carousel._motion
        motion.pause()
        motion.setCurrentTime(45)
        view = carousel._viewport
        middle = view.height() // 2
        raster = view.grab().toImage()
        dpr = raster.devicePixelRatio()
        top = QPoint(round(25 * dpr), round((middle - 25) * dpr))
        near_edge = QPoint(top.x(), round((middle - 1) * dpr))
        assert raster.pixelColor(top).green() - raster.pixelColor(near_edge).green() > 25

        first.color = QColor("red")
        first.update()
        flush(qtbot)
        color = view.grab().toImage().pixelColor(top)
        assert color.red() - color.green() > 150

    def test_spring_overshoots_then_lands(self, qtbot):
        """纵向切页会越过中心再回弹，最终精确落位。"""
        carousel = Carousel([QWidget(), QWidget()], transition="spring", orientation="vertical")
        _host = _show(qtbot, carousel)
        carousel.go_next()
        carousel._motion.setCurrentTime(105)
        page = carousel.current_widget()
        assert _in_view(page, carousel._viewport).y() < 0
        _finish(qtbot, carousel)
        assert _in_view(page, carousel._viewport) == carousel._viewport.rect()

    @pytest.mark.parametrize("effect", ["blur", "scale", "fade"])
    def test_drag_scrubs_visual_effect_and_resumes_without_jumping(self, qtbot, effect):
        """拖住页面时同步效果，松手时承接现有位置和样式。"""
        first, second = QWidget(), QWidget()
        carousel = Carousel([first, second], transition=effect)
        _host = _show(qtbot, carousel)
        view = carousel._viewport
        origin = view.rect().center()
        _pointer(view, QEvent.Type.MouseButtonPress, origin)
        _pointer(view, QEvent.Type.MouseMove, origin - QPoint(view.width() // 2, 0))
        looks = carousel._page_visuals.copy()
        assert carousel.current_index() == 0
        if effect == "blur":
            assert looks[first][2] == pytest.approx(7, abs=0.05)
            assert looks[second][2] == pytest.approx(7, abs=0.05)
        elif effect == "scale":
            assert looks[first][0] == looks[second][0] == pytest.approx(0.95)
        else:
            assert looks[first][1] == pytest.approx(0.5, abs=0.005)
        position = _in_view(second, view).x()
        _pointer(view, QEvent.Type.MouseButtonRelease, origin - QPoint(view.width() // 2, 0))
        assert _in_view(second, view).x() == position
        assert carousel._page_visuals[second] == pytest.approx(looks[second])
        carousel._motion.setCurrentTime(70)
        assert _in_view(second, view).x() < position
        _finish(qtbot, carousel)
        assert carousel.current_index() == 1 and not carousel._page_visuals

    def test_custom_transition_respects_duration_and_immediate_updates(self, qtbot):
        """回调可控制进度、缩放和透明度，时长为零时直接落位。"""
        times = []

        def custom(t: float) -> CarouselTransitionFrame:
            """记录采样时刻并返回自定义页面效果。

            Args:
                t: 归一化时间进度。

            Returns:
                具有缩放和进入页透明度的过渡帧。
            """
            times.append(t)
            return CarouselTransitionFrame(t, scale=1 - 0.2 * t * (1 - t), incoming_opacity=t)

        carousel = Carousel([QWidget(), QWidget()], transition=custom, transition_duration=420)
        _host = _show(qtbot, carousel)
        carousel.go_next()
        carousel._motion.setCurrentTime(210)
        page = carousel.current_widget()
        assert times[-1] == 0.5
        assert carousel._page_visuals[page] == pytest.approx((0.95, 0.5, 0.0))
        carousel.set_transition_duration(0)
        times.clear()
        carousel.go_previous()
        assert times == [] and carousel._motion is None
        assert _in_view(carousel.current_widget(), carousel._viewport) == carousel._viewport.rect()
        assert all(
            host.effect is None or not host.effect.isEnabled()
            for host in carousel._page_hosts.values()
        )


class TestAutoplay:
    """直接驱动计时器以验证播放状态。"""

    def test_autoplay_runs_to_last_page_and_loop_can_resume(self, qtbot):
        """验证自动轮播在末页暂停并随循环设置恢复。"""
        carousel = Carousel(
            [QWidget() for _ in range(3)],
            autoplay=True,
            pause_on_focus=False,
            pause_on_hover=False,
            disable_animation=True,
        )
        _host = _show(qtbot, carousel)
        assert carousel.is_playing()
        carousel.set_interval(27)
        assert carousel._timer.interval() == 27
        carousel._timer.timeout.emit()
        assert carousel.current_index() == 1 and carousel.is_playing()
        carousel._timer.timeout.emit()
        assert carousel.current_index() == 2 and not carousel.is_playing()
        carousel.set_loop(True)
        assert carousel.is_playing()
        carousel._timer.timeout.emit()
        assert carousel.current_index() == 0 and carousel.is_playing()

    def test_hover_focus_hide_and_manual_pause(self, qtbot):
        """验证悬停、聚焦、窗口隐藏和手动暂停的计时行为。"""
        carousel = Carousel([QWidget(), QWidget()], autoplay=True, loop=True)
        other = Button("其他控件", disable_animation=True)
        host = _show(qtbot, carousel, trailing=other)
        QApplication.setActiveWindow(host)
        other.setFocus()
        until(qtbot, other.hasFocus)
        QApplication.sendEvent(carousel, QEvent(QEvent.Type.Leave))
        assert carousel.is_playing()

        QApplication.sendEvent(carousel, QEnterEvent(QPointF(), QPointF(), QPointF()))
        assert not carousel.is_playing()
        carousel.pause()
        QApplication.sendEvent(carousel, QEvent(QEvent.Type.Leave))
        assert not carousel.is_playing()
        carousel.play()
        assert carousel.is_playing()

        carousel.setFocus()
        assert not carousel.is_playing()
        other.setFocus()
        assert carousel.is_playing()
        host.hide()
        assert not carousel.is_playing()
        host.show()
        other.setFocus()
        QApplication.sendEvent(carousel, QEvent(QEvent.Type.Leave))
        assert carousel.is_playing()
