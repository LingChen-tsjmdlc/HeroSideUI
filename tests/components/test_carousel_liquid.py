"""验证轮播圆点的间距与融合动画。"""

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtWidgets import QWidget

from hero_side_ui import Carousel
from tests.components._carousel_helpers import _show


def test_two_pages_leave_a_gap_between_the_capsule_and_dot(qtbot):
    """两页时两个标记始终分开且均可点击。"""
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


def test_dot_spring_stretches_and_retargets_without_moving_hit_areas(qtbot):
    """前后缘速度不同，反向时承接当前轮廓。"""
    carousel = Carousel([QWidget(), QWidget(), QWidget()])
    _host = _show(qtbot, carousel)
    indicator = carousel._indicator_surface
    initial = indicator.pill_rect()
    targets = [dot.geometry() for dot in indicator._active_buttons.values()]

    assert carousel.go_next()
    indicator._motion.setCurrentTime(65)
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


@pytest.mark.parametrize("direction", [-1, 1])
def test_short_track_liquid_bridge_fuses_and_releases_the_neighbor(qtbot, direction):
    """双向切页均先融合再分离，反向不跳形。"""
    carousel = Carousel([QWidget(), QWidget(), QWidget()], initial_index=1)
    _host = _show(qtbot, carousel)
    indicator = carousel._indicator_surface
    hit_boxes = [dot.geometry() for dot in indicator._active_buttons.values()]
    destination = 1 + direction
    mark = indicator._marks[destination]

    def liquid():
        """读取当前融合轮廓。

        Returns:
            液面路径及已融合的圆点索引。
        """
        return indicator._liquid_shape(indicator._pill_path()[0])

    def neck_pixels(frame, dot, side):
        """沿竖轴采样液颈厚度。

        Args:
            frame: 动画时间，单位为毫秒。
            dot: 用于定位的圆点。
            side: 圆点相对胶囊的方向。

        Returns:
            液颈内的采样点数。
        """
        indicator._motion.setCurrentTime(frame)
        rect = indicator.pill_rect()
        end = rect.right() if side > 0 else rect.left()
        x = (end + dot.x - side * dot.radius) / 2
        path, merged = liquid()
        assert dot.index in merged and path.contains(QPointF(dot.x, dot.y))
        return sum(path.contains(QPointF(x, dot.y + j / 10)) for j in range(-40, 41))

    assert not liquid()[1]
    assert carousel.set_current_index(destination)
    assert neck_pixels(40, mark, direction) > neck_pixels(28, mark, direction) > 0
    previous = indicator._marks[1]
    assert neck_pixels(125, previous, -direction) > neck_pixels(145, previous, -direction) > 0
    indicator._motion.setCurrentTime(170)
    assert not liquid()[1]
    indicator._motion.setCurrentTime(100)
    shape = liquid()
    assert carousel.set_current_index(1)
    assert liquid() == shape
    assert [dot.geometry() for dot in indicator._active_buttons.values()] == hit_boxes
    indicator._motion.setCurrentTime(indicator._motion.duration())
    rest = indicator.pill_rect()
    assert (rest.width(), rest.height()) == (24, 8)
    assert not liquid()[1]
