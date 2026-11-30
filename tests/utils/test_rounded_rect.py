"""验证公共圆角路径的边界与独立圆角。"""

import pytest
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QPainterPath

from hero_side_ui.utils.rounded_rect import rounded_rect_path


def test_each_corner_can_be_rounded_independently():
    """仅指定的两个外侧角应排除矩形角点。"""
    path = rounded_rect_path(QRectF(10, 20, 100, 40), (12, 0, 0, 12))
    assert not path.contains(QPointF(10.5, 20.5))
    assert path.contains(QPointF(109.5, 20.5))
    assert path.contains(QPointF(109.5, 59.5))
    assert not path.contains(QPointF(10.5, 59.5))
    assert path.contains(QPointF(60, 40))


@pytest.mark.parametrize("radius", [0, 12])
def test_uniform_radius_matches_qt_shape(radius):
    """统一半径应与 Qt 标准圆角矩形保持相同可见区域。"""
    rect = QRectF(0, 0, 100, 40)
    expected = QPainterPath()
    expected.addRoundedRect(rect, radius, radius)
    actual = rounded_rect_path(rect, radius)
    for x in range(1, 100, 3):
        for y in range(1, 40, 3):
            point = QPointF(x + 0.5, y + 0.5)
            assert actual.contains(point) == expected.contains(point)


def test_large_or_negative_radii_stay_within_bounds():
    """过大半径应缩放到可用尺寸，负半径应按直角处理。"""
    rect = QRectF(0, 0, 20, 10)
    path = rounded_rect_path(rect, (200, 200, -1, -1))
    assert path.boundingRect() == rect
    assert path.contains(QPointF(10, 5))
    assert path.contains(QPointF(0.5, 9.5))


def test_wrong_corner_count_raises():
    """独立圆角数量错误时应明确报错。"""
    with pytest.raises(ValueError):
        rounded_rect_path(QRectF(0, 0, 10, 10), (1, 2))
