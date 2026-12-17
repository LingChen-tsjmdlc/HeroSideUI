"""验证轮播导航互斥、自动播放和内置效果的独立配置。"""

from itertools import combinations

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QTransform
from PySide6.QtWidgets import QWidget

from hero_side_ui import Carousel
from tests._waits import flush
from tests.components._carousel_helpers import _finish, _hover, _in_view, _show


def test_counter_reuses_widths_and_refreshes_after_font_change(qtbot):
    """相同字体复用数字宽度，字体变化后重新测量。"""
    carousel = Carousel([QWidget(), QWidget()], indicator="counter")
    qtbot.addWidget(carousel)
    counter = carousel._counter
    widths = counter._widths()
    assert counter._widths() is widths
    font = counter.font()
    font.setPixelSize(font.pixelSize() + 8)
    counter.setFont(font)
    changed = counter._widths()
    assert changed is not widths
    assert changed[0] > widths[0]
    assert counter._width_font_key == font.key()


def test_unchanged_controls_keep_playback_icon(qtbot):
    """重复刷新控件保留播放图标，播放状态变化仍更新图标。"""
    carousel = Carousel([QWidget(), QWidget()])
    qtbot.addWidget(carousel)
    initial = carousel._play_button.icon().cacheKey()
    carousel._refresh_controls()
    assert carousel._play_button.icon().cacheKey() == initial
    carousel.set_autoplay(True)
    assert carousel._play_button.icon().cacheKey() != initial
    assert carousel._play_button.icon().cacheKey() == carousel._play_icons[1].cacheKey()


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_vertical_arrows_rotate_horizontal_chevrons(qapp, theme):
    """竖向箭头保持横向箭头的轮廓、尺寸和主题色。"""
    horizontal = Carousel(theme=theme)
    vertical = Carousel(orientation="vertical", theme=theme)
    for original, turned in (
        (horizontal._previous, vertical._previous),
        (horizontal._next, vertical._next),
    ):
        size = original.iconSize()
        expected = original.icon().pixmap(size, 1.0).transformed(QTransform().rotate(90)).toImage()
        actual = turned.icon().pixmap(size, 1.0).toImage()
        assert size == turned.iconSize() and expected.size() == actual.size()
        expected_pixels = {
            (x, y): expected.pixelColor(x, y).name()
            for y in range(expected.height())
            for x in range(expected.width())
            if expected.pixelColor(x, y).alpha() >= 128
        }
        actual_pixels = {
            (x, y): actual.pixelColor(x, y).name()
            for y in range(actual.height())
            for x in range(actual.width())
            if actual.pixelColor(x, y).alpha() >= 128
        }
        shared = expected_pixels.keys() & actual_pixels.keys()
        assert shared and len(shared) >= 0.9 * max(len(expected_pixels), len(actual_pixels))
        assert all(expected_pixels[point] == actual_pixels[point] for point in shared)


def test_playback_visibility_and_autoplay_can_be_changed_separately(qtbot):
    """隐藏播放按钮时仍可自动播放，初始暂停时也可显示播放按钮。"""
    carousel = Carousel(
        [QWidget(), QWidget()],
        pause_on_hover=False,
        pause_on_focus=False,
        autoplay=True,
        show_controls=False,
        disable_animation=True,
    )
    _host = _show(qtbot, carousel)
    button = carousel._play_button
    states = []
    carousel.autoplay_changed.connect(states.append)
    _hover(carousel, True)
    assert carousel.is_playing() and button.isHidden()
    assert carousel._previous.isHidden() and carousel._next.isHidden()
    carousel.set_show_playback_control(True)
    assert carousel.is_playing() and button.isVisible()
    carousel.set_autoplay(False)
    assert button.isVisible() and not carousel.is_playing()
    assert button.accessibleName() == "开始自动播放"
    button.click()
    carousel.set_show_playback_control(False)
    assert carousel.is_playing() and button.isHidden()
    assert states == [False, True]


@pytest.mark.parametrize(
    ("orientation", "position", "indicator", "playback"),
    [
        ("horizontal", "horizontal_top", "dots", True),
        ("horizontal", "horizontal_center", "dots", True),
        ("horizontal", "horizontal_bottom", "dots", True),
        ("vertical", "vertical_left", "dots", True),
        ("vertical", "vertical_right", "counter", True),
        ("vertical", "vertical_center", "none", False),
    ],
)
def test_control_regions_remain_disjoint_on_resize(
    qtbot, orientation, position, indicator, playback
):
    """六种布局在控件齐全或视口缩小时均为各自预留空间。"""
    carousel = Carousel(
        [QWidget() for _ in range(12)],
        orientation=orientation,
        controls_position=position,
        indicator=indicator,
        show_playback_control=playback,
        disable_animation=True,
    )
    host = _show(qtbot, carousel)
    host.resize(205, 96)
    flush(qtbot)
    _hover(carousel, True)
    view = carousel._viewport.rect()
    previous, following = carousel._previous.geometry(), carousel._next.geometry()
    controls = [previous, following]
    if playback:
        assert carousel._play_button.isVisible()
        controls.append(carousel._play_button.geometry())
    if indicator != "none":
        controls.append(carousel._indicator_surface.geometry())
    assert all(view.contains(rect) for rect in controls)
    assert all(not first.intersects(second) for first, second in combinations(controls, 2))

    if position.startswith("horizontal_"):
        assert previous.left() == 12 and following.right() == view.right() - 12
        assert previous.top() == following.top()
        if position.endswith("top"):
            assert previous.top() == 12
        elif position.endswith("bottom"):
            assert previous.bottom() == view.bottom() - 12
        else:
            assert abs(previous.center().y() - view.center().y()) <= 1
        carousel.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        assert carousel._previous.geometry() == following
    else:
        assert previous.top() == 12 and following.bottom() == view.bottom() - 12
        assert previous.left() == following.left()
        if position.endswith("left"):
            assert previous.left() == 12
        elif position.endswith("right"):
            assert previous.right() == view.right() - 12
        else:
            assert abs(previous.center().x() - view.center().x()) <= 1


@pytest.mark.parametrize(
    ("options", "message"),
    [
        (dict(controls_position="invalid"), "无效"),
        (dict(controls_position="vertical_left"), "只支持垂直轮播"),
        (dict(orientation="vertical", controls_position="vertical_center"), "指示器重叠"),
        (
            dict(
                orientation="vertical",
                controls_position="vertical_center",
                indicator="none",
                show_playback_control=True,
            ),
            "播放按钮重叠",
        ),
    ],
)
def test_constructor_reports_conflicting_control_positions(qapp, options, message):
    """构造阶段同步拒绝无效的箭头位置或同槽位控件。"""
    with pytest.raises(ValueError, match=message):
        Carousel(**options)


def test_navigation_changes_validate_before_mutating(qtbot):
    """运行时拒绝冲突，且不会留下半更新的布局。"""
    carousel = Carousel([QWidget(), QWidget()], orientation="vertical", disable_animation=True)
    _host = _show(qtbot, carousel)
    _hover(carousel, True)
    with pytest.raises(ValueError, match="指示器重叠"):
        carousel.set_controls_position("vertical_center")
    assert carousel._controls_position == "horizontal_center"
    carousel.set_indicator("none")
    carousel.set_controls_position("vertical_center")
    with pytest.raises(ValueError, match="指示器重叠"):
        carousel.set_indicator("counter")
    with pytest.raises(ValueError, match="播放按钮重叠"):
        carousel.set_show_playback_control(True)
    assert carousel._indicator_surface.isHidden() and carousel._play_button.isHidden()
    carousel.set_show_controls(False)
    carousel.set_show_playback_control(True)
    with pytest.raises(ValueError, match="播放按钮重叠"):
        carousel.set_show_controls(True)
    assert carousel._previous.isHidden() and carousel._play_button.isVisible()


def test_auto_transition_applies_fade_opacity_duration_and_restarts_interval(qtbot):
    """定时切页使用配置的动画，页面落位后才重新计时。"""
    pages = [QWidget(), QWidget()]
    carousel = Carousel(
        pages,
        loop=True,
        autoplay=True,
        pause_on_hover=False,
        pause_on_focus=False,
        transition="fade",
        transition_duration=420,
        fade_opacity=0.35,
        interval=2500,
    )
    _host = _show(qtbot, carousel)
    assert carousel.is_playing()
    carousel._timer.timeout.emit()
    assert carousel.current_index() == 1 and not carousel.is_playing()
    assert carousel._motion.duration() == 420
    carousel._motion.setCurrentTime(100)
    outgoing, incoming = (carousel._page_visuals[page][1] for page in pages)
    assert 0.35 < incoming < 1 and outgoing + incoming == pytest.approx(1.35)
    _finish(qtbot, carousel)
    assert carousel.is_playing() and carousel._timer.interval() == 2500


def test_transition_options_are_used_and_validated_as_one_update(qtbot):
    """检查模糊半径、缩放系数和弹簧强度都影响实际帧。"""
    pages = [QWidget(), QWidget()]
    carousel = Carousel(pages, transition="blur", blur_radius=24)
    _host = _show(qtbot, carousel)
    carousel.go_next()
    carousel.set_transition_options(blur_radius=4, scale_factor=0.8, spring_strength=2)
    carousel._motion.setCurrentTime(75)
    assert sum(look[2] for look in carousel._page_visuals.values()) == pytest.approx(24)
    _finish(qtbot, carousel)

    carousel.go_previous()
    carousel._motion.setCurrentTime(75)
    assert sum(look[2] for look in carousel._page_visuals.values()) == pytest.approx(4)
    _finish(qtbot, carousel)
    carousel.set_transition("scale")
    with pytest.raises(ValueError, match="弹簧强度"):
        carousel.set_transition_options(scale_factor=0.7, spring_strength=9)
    carousel.go_next()
    carousel._motion.setCurrentTime(75)
    assert carousel._page_visuals[pages[0]][0] == pytest.approx(0.8)
    _finish(qtbot, carousel)

    carousel.set_transition("spring")
    carousel.set_current_index(0, animate=False)
    carousel.go_next()
    carousel._motion.setCurrentTime(105)
    strong = _in_view(pages[1], carousel._viewport).x()
    carousel.set_current_index(0, animate=False)
    carousel.set_transition_options(spring_strength=0.25)
    carousel.go_next()
    carousel._motion.setCurrentTime(105)
    weak = _in_view(pages[1], carousel._viewport).x()
    assert strong < weak - 10


@pytest.mark.parametrize(
    "options",
    [
        dict(blur_radius=-1),
        dict(scale_factor=0),
        dict(fade_opacity=1.01),
        dict(spring_strength=0.1),
    ],
)
def test_transition_options_reject_out_of_range_defaults(qapp, options):
    """即使尚未选择对应效果，越界参数也会立即报错。"""
    with pytest.raises(ValueError):
        Carousel(**options)
