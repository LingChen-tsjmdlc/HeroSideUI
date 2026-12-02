"""验证 Carousel 连续切页接管位置、速度与完成信号。"""

import pytest
from PySide6.QtCore import QEvent, QPoint
from PySide6.QtWidgets import QWidget

from hero_side_ui import Carousel, CarouselTransitionFrame
from tests.components._carousel_helpers import _finish, _in_view, _pointer, _show


def test_scale_retargets_in_flight_without_repeating_the_zoom_pause(qtbot):
    """连续点击缩放切页时，新目标立即承接页面运动。"""
    pages = [QWidget() for _ in range(4)]
    carousel = Carousel(pages, transition="scale")
    _host = _show(qtbot, carousel)
    finished = []
    carousel.transition_finished.connect(finished.append)
    view = carousel._viewport
    carousel.go_next()
    initial = carousel._motion
    initial.setCurrentTime(125)
    initial.setCurrentTime(145)
    before = _in_view(pages[1], view).x()
    assert carousel.go_next()
    assert carousel._motion is not initial
    assert _in_view(pages[1], view).x() == before
    assert carousel._page_visuals[pages[1]][0] == pytest.approx(0.95)
    carousel._motion.setCurrentTime(16)
    assert _in_view(pages[1], view).x() < before - 5

    position = _in_view(pages[1], view).x()
    assert carousel.go_previous()
    assert _in_view(pages[1], view).x() == position
    _finish(qtbot, carousel)
    assert carousel.current_widget() is pages[1]
    assert finished == [1]


def test_scale_reversal_during_shrink_restores_current_page(qtbot):
    """目标页尚未移动时反向，当前页从现有比例开始恢复。"""
    pages = [QWidget(), QWidget()]
    carousel = Carousel(pages, transition="scale")
    _host = _show(qtbot, carousel)
    carousel.go_next()
    carousel._motion.setCurrentTime(45)
    scale = carousel._page_visuals[pages[0]][0]
    assert carousel.go_previous()
    assert carousel._page_visuals[pages[0]][0] == scale
    assert carousel._motion.duration() == 75
    carousel._motion.setCurrentTime(20)
    assert carousel._page_visuals[pages[0]][0] > scale
    _finish(qtbot, carousel)
    assert pages[1].isHidden()


@pytest.mark.parametrize("effect", ["slide", "blur", "fade", "spring"])
def test_reverse_gradually_changes_direction(qtbot, effect):
    """反向请求保留当前画面，先减速再调头。"""
    pages = [QWidget(), QWidget()]
    carousel = Carousel(pages, transition=effect)
    _host = _show(qtbot, carousel)
    carousel.go_next()
    carousel._motion.setCurrentTime(45)
    carousel._motion.setCurrentTime(60)
    view = carousel._viewport
    before = _in_view(pages[0], view).x()
    assert carousel.go_previous()
    assert _in_view(pages[0], view).x() == before
    carousel._motion.setCurrentTime(8)
    assert _in_view(pages[0], view).x() < before
    carousel._motion.setCurrentTime(90)
    assert _in_view(pages[0], view).x() > before
    _finish(qtbot, carousel)
    assert carousel.current_index() == 0


def test_spring_retargets_with_new_page_outside_the_viewport(qtbot):
    """在弹簧越位阶段切页时，下一页从视口外连续进入。"""
    pages = [QWidget(), QWidget(), QWidget()]
    carousel = Carousel(pages, transition="spring")
    _host = _show(qtbot, carousel)
    view = carousel._viewport
    carousel.go_next()
    carousel._motion.setCurrentTime(105)
    before = _in_view(pages[1], view).x()
    assert before < 0
    carousel.go_next()
    assert _in_view(pages[1], view).x() == before
    assert pages[2].isHidden()
    carousel._motion.setCurrentTime(60)
    assert pages[2].isVisible()
    _finish(qtbot, carousel)
    assert carousel.current_index() == 2


def test_navigation_can_preempt_the_drag_release_animation(qtbot):
    """松手后再点击下一页，只有最后一个目标发出完成信号。"""
    pages = [QWidget(), QWidget(), QWidget()]
    carousel = Carousel(pages, transition="scale")
    _host = _show(qtbot, carousel)
    finished = []
    carousel.transition_finished.connect(finished.append)
    view = carousel._viewport
    origin = view.rect().center()
    end = origin - QPoint(view.width() // 2, 0)
    _pointer(view, QEvent.Type.MouseButtonPress, origin)
    _pointer(view, QEvent.Type.MouseMove, end)
    _pointer(view, QEvent.Type.MouseButtonRelease, end)
    carousel._motion.setCurrentTime(65)
    carousel._motion.setCurrentTime(82)
    position = _in_view(pages[1], view).x()
    carousel.go_next()
    assert _in_view(pages[1], view).x() == position
    carousel._motion.setCurrentTime(16)
    assert _in_view(pages[1], view).x() < position
    _finish(qtbot, carousel)
    assert finished == [2]


def test_custom_transition_first_frame_starts_at_current_geometry(qtbot):
    """自定义曲线有起始偏移时，接管的第一帧仍保留画面。"""
    pages = [QWidget(), QWidget(), QWidget()]
    carousel = Carousel(pages)
    _host = _show(qtbot, carousel)
    view = carousel._viewport
    carousel.go_next()
    carousel._motion.setCurrentTime(70)
    before = _in_view(pages[1], view).x()
    carousel.set_transition(lambda t: CarouselTransitionFrame(0.12 + 0.88 * t))
    carousel.go_next()
    assert _in_view(pages[1], view).x() == before
    _finish(qtbot, carousel)
    assert carousel.current_index() == 2
