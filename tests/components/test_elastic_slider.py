"""覆盖弹性滑块的值、输入与动画边界。"""

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QMouseEvent, QPainter, QWheelEvent
from PySide6.QtTest import QSignalSpy

from hero_side_ui._shared.sliders._elastic_paint import (
    THUMB_MAX_RADIUS,
    _bounds,
    _position,
    paint_slider,
)
from hero_side_ui._shared.sliders.elastic_slider import ElasticSlider


def _mouse(qapp, slider, kind, position):
    """将合成事件发送给滑块，不移动系统光标。

    Args:
        qapp: 当前 QApplication。
        slider: 目标滑块。
        kind: 鼠标事件类型。
        position: 滑块内的坐标。
    """
    left = Qt.MouseButton.LeftButton
    button = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseMove else left
    buttons = Qt.MouseButton.NoButton if kind == QEvent.Type.MouseButtonRelease else left
    qapp.sendEvent(
        slider,
        QMouseEvent(
            kind,
            position,
            slider.mapToGlobal(position),
            button,
            buttons,
            Qt.KeyboardModifier.NoModifier,
        ),
    )


def test_elastic_slider_only_commits_user_input(qtbot):
    """程序传值会实时通知，方向键调值时额外发送提交。"""
    slider = ElasticSlider(0, min_value=-50, max_value=50, step=5, disable_animation=True)
    qtbot.addWidget(slider)
    values, commits = QSignalSpy(slider.value_changed), QSignalSpy(slider.change_end)
    slider.set_value(18)
    slider.set_value(20)
    assert values.count() == 1
    assert commits.count() == 0
    qtbot.keyClick(slider, Qt.Key.Key_Right)
    assert commits.at(0) == [25.0]
    qtbot.keyClick(slider, Qt.Key.Key_End)
    assert slider.value() == 50
    slider.set_range(0, 22)
    assert slider.value() == 22


@pytest.mark.parametrize("orientation", ["horizontal", "vertical"])
@pytest.mark.parametrize("side", [-1, 1])
def test_elastic_slider_stretches_then_returns(qapp, qtbot, orientation, side):
    """端点越界会产生回弹，滑块布局几何保持稳定。"""
    slider = ElasticSlider(orientation=orientation, value_position="none", thumb=True)
    qtbot.addWidget(slider)
    slider.resize(300, 300)
    slider.show()
    qapp.processEvents()
    track = slider._track_bounds()
    size = slider.size()
    commits = QSignalSpy(slider.change_end)
    position = track.center()
    if orientation == "vertical":
        y = track.top() - 1_000 if side > 0 else track.bottom() + 1_000
        endpoint = QPointF(position.x(), y)
    else:
        x = track.right() + 1_000 if side > 0 else track.left() - 1_000
        endpoint = QPointF(x, position.y())
    value = 100 if side > 0 else 0
    _mouse(qapp, slider, QEvent.Type.MouseButtonPress, position)
    _mouse(qapp, slider, QEvent.Type.MouseMove, endpoint)
    assert slider.value() == value
    assert slider._stretch > 0
    assert slider.size() == size
    assert commits.count() == 0
    stretched, _ = _bounds(slider)
    handle = _position(stretched, value / 100, orientation == "vertical")
    pad = THUMB_MAX_RADIUS
    assert QRectF(slider._track_area.geometry()).adjusted(pad, pad, -pad, -pad).contains(handle)
    _mouse(qapp, slider, QEvent.Type.MouseButtonRelease, endpoint)
    assert commits.at(0) == [float(value)]
    tween = slider._stretch_tween
    tween.setCurrentTime(tween.duration() // 3)
    assert slider._stretch < 0
    tween.setCurrentTime(tween.duration())
    assert slider._stretch == 0


def test_elastic_slider_returns_to_thin_track_after_mouse_release(qapp, qtbot):
    """即使鼠标仍在滑块上且焦点尚未离开，鼠标松手后也恢复细轨。"""
    slider = ElasticSlider(value_position="none", disable_animation=True)
    qtbot.addWidget(slider)
    slider.show()
    qapp.processEvents()
    qapp.sendEvent(slider, QEvent(QEvent.Type.Enter))
    point = slider._track_bounds().center()
    _mouse(qapp, slider, QEvent.Type.MouseButtonPress, point)
    assert _bounds(slider)[1] == slider._active_thickness
    _mouse(qapp, slider, QEvent.Type.MouseButtonRelease, point)
    assert _bounds(slider)[1] == slider._thickness
    qapp.sendEvent(slider, QEvent(QEvent.Type.Enter))
    assert _bounds(slider)[1] == slider._active_thickness


def test_elastic_slider_relative_drag_cancelled_on_disable(qapp, qtbot):
    """相对拖动不会跳值，禁用时取消交互。"""
    slider = ElasticSlider(50, jump_to_click=False, disable_animation=True)
    qtbot.addWidget(slider)
    slider.resize(360, slider.sizeHint().height())
    slider.show()
    qapp.processEvents()
    track = slider._track_bounds()
    start = QPointF(track.left(), track.center().y())
    end = QPointF(start.x() + track.width() / 4, start.y())
    cancelled, committed = QSignalSpy(slider.interaction_cancelled), QSignalSpy(slider.change_end)
    _mouse(qapp, slider, QEvent.Type.MouseButtonPress, start)
    assert slider.value() == 50
    _mouse(qapp, slider, QEvent.Type.MouseMove, end)
    assert slider.value() == pytest.approx(75)
    slider.setEnabled(False)
    assert cancelled.count() == 1
    assert committed.count() == 0
    assert slider._stretch == 0


def test_elastic_slider_wheel_completes_only_once(qapp, qtbot):
    """连续滚轮调整立刻传值，空闲后合并为一次提交。"""
    slider = ElasticSlider(10, enable_wheel=True, step=1, disable_animation=True)
    qtbot.addWidget(slider)
    commits = QSignalSpy(slider.change_end)
    for _ in range(2):
        event = QWheelEvent(
            QPointF(0, 0),
            QPointF(0, 0),
            QPoint(),
            QPoint(0, 120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        qapp.sendEvent(slider, event)
        assert event.isAccepted()
    assert slider.value() == 12
    assert commits.count() == 0
    qtbot.waitUntil(lambda: commits.count() == 1)
    assert commits.at(0) == [12.0]


def test_elastic_slider_renders_icons_ticks_and_inside_text(qapp, qtbot):
    """绘制明暗主题、填充、刻度和轨道内文本。"""
    slider = ElasticSlider(
        12,
        fill_from=50,
        value_position="inside",
        icon_placement="inside",
        thickness=24,
        active_thickness=28,
        ticks=(0, 25, 50, 100),
        disable_animation=True,
        theme="light",
    )
    qtbot.addWidget(slider)
    slider.resize(360, slider.sizeHint().height())
    slider.show()
    qapp.processEvents()
    light = slider.grab().toImage()
    assert slider._icon_cache
    assert all(pixmap is not None and not pixmap.isNull() for pixmap in slider._icon_cache.values())
    slider.set_theme("dark")
    dark = slider.grab().toImage()
    assert not light.isNull() and not dark.isNull()
    assert light != dark


@pytest.mark.parametrize("orientation", ["horizontal", "vertical"])
@pytest.mark.parametrize("radius", [None, 0])
def test_elastic_slider_fill_cap_uses_track_radius(qtbot, orientation, radius):
    """填充端点默认圆角，并尊重显式配置的直角。"""
    slider = ElasticSlider(
        50,
        orientation=orientation,
        radius=radius,
        value_position="none",
        start_content=None,
        end_content=None,
        thickness=12,
        rest_opacity=1,
        track_color="#000000",
        range_color="#FFFFFF",
        disable_animation=True,
    )
    qtbot.addWidget(slider)
    slider.resize(240, 240)
    slider.layout().activate()
    image = QImage(slider.size(), QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.black)
    with QPainter(image) as painter:
        paint_slider(painter, slider, 5)

    track, _ = _bounds(slider)
    vertical = orientation == "vertical"
    tip = _position(track, 0.5, vertical)
    inside = tip + (QPointF(0, 1) if vertical else QPointF(-1, 0))
    corner = inside + (QPointF(-5, 0) if vertical else QPointF(0, -5))
    assert image.pixelColor(inside.toPoint()).red() > 200
    assert (image.pixelColor(corner.toPoint()).red() > 128) == (radius == 0)
