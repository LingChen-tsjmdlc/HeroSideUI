"""验证 SplitView 的面板分配、拖动、键盘和主题。"""

import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QEnterEvent, QMouseEvent
from PySide6.QtWidgets import QApplication, QWidget

from hero_side_ui import Divider, HeroSideUIProvider, SplitView, ThemeProvider
from tests._waits import flush, until

_LEFT = Qt.MouseButton.LeftButton


@pytest.fixture(scope="module", autouse=True)
def _theme_provider(qapp):
    """为分隔线使用的字体和主题提供统一的初始配置。"""
    HeroSideUIProvider.setup(qapp, theme="light", filter_libpng_warnings=False)
    yield
    HeroSideUIProvider.teardown()


def _show_split(qtbot, **options):
    """显示两个有最小尺寸的面板并完成首轮布局。"""
    preceding = QWidget()
    following = QWidget()
    preceding.setMinimumSize(96, 96)
    following.setMinimumSize(96, 96)
    view = SplitView([preceding, following], initial_sizes=(200, 400), **options)
    qtbot.addWidget(view)
    view.resize(608, 608)
    view.show()
    flush(qtbot)
    return view


@pytest.mark.parametrize(
    "orientation, offset", [("horizontal", QPoint(60, 0)), ("vertical", QPoint(0, 60))]
)
@pytest.mark.parametrize("opaque_resize", [True, False])
def test_drag_uses_native_layout(qtbot, orientation, offset, opaque_resize):
    """两种排列都支持实时调整或松开后提交，拖动热区宽于分隔线。"""
    view = _show_split(qtbot, orientation=orientation, opaque_resize=opaque_resize)
    handle = view.handle(1)
    divider = handle.findChild(Divider)
    assert divider.isVisible()
    assert view.sizes() == [200, 400]
    if orientation == "horizontal":
        assert 0 < divider.width() < handle.width()
        assert divider.height() == handle.height()
        grip = QPoint(0, handle.rect().center().y())
    else:
        assert 0 < divider.height() < handle.height()
        assert divider.width() == handle.width()
        grip = QPoint(handle.rect().center().x(), 0)
    stop = handle.mapToGlobal(grip) + offset

    qtbot.mousePress(handle, _LEFT, pos=grip)
    qtbot.mouseMove(handle, handle.mapFromGlobal(stop))
    flush(qtbot)
    assert view.sizes() == ([260, 340] if opaque_resize else [200, 400])
    qtbot.mouseRelease(handle, _LEFT, pos=handle.mapFromGlobal(stop))
    assert view.sizes() == [260, 340]


def _drag_to(view, qtbot, x):
    """拖动第一个分隔条至 SplitView 内的横坐标。"""
    handle = view.handle(1)
    origin = handle.rect().center()
    target = view.mapToGlobal(QPoint(x, handle.geometry().center().y()))
    qtbot.mousePress(handle, _LEFT, pos=origin)
    qtbot.mouseMove(handle, handle.mapFromGlobal(target))
    qtbot.mouseRelease(handle, _LEFT, pos=handle.mapFromGlobal(target))


def _hover(handle, position):
    """发送悬停事件，避免系统指针已在同一处时省略移动事件。"""
    QApplication.sendEvent(
        handle,
        QMouseEvent(
            QEvent.Type.MouseMove,
            position,
            handle.mapToGlobal(position),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        ),
    )


@pytest.mark.parametrize("orientation", ["horizontal", "vertical"])
def test_hover_animates_line_width_without_resizing_handle(qtbot, orientation):
    """悬停产生中间线宽，提前移开时从当前帧平滑恢复。"""
    view = _show_split(qtbot, orientation=orientation)
    handle = view.handle(1)
    handle.clearFocus()
    QApplication.sendEvent(handle, QEvent(QEvent.Type.Leave))
    if animation := handle._line_width_animation:
        animation.setCurrentTime(animation.duration())
    bounds, sizes = handle.geometry(), view.sizes()
    position = handle.rect().center()
    QApplication.sendEvent(handle, QEnterEvent(position, position, handle.mapToGlobal(position)))

    growing = handle._line_width_animation
    assert growing.startValue() == handle._line_width == 1.0
    assert growing.endValue() == 3.0
    growing.setCurrentTime(growing.duration() // 2)
    intermediate = handle._line_width
    assert 1.0 < intermediate < 3.0

    QApplication.sendEvent(handle, QEvent(QEvent.Type.Leave))
    shrinking = handle._line_width_animation
    assert shrinking.startValue() == intermediate
    shrinking.setCurrentTime(shrinking.duration() // 2)
    assert 1.0 < handle._line_width < intermediate
    shrinking.setCurrentTime(shrinking.duration())
    assert handle._line_width == 1.0
    assert handle.geometry() == bounds
    assert view.sizes() == sizes


def test_drag_respects_limits_and_per_panel_collapse(qtbot):
    """默认拖到两侧边界仍保留面板，单项开启后可以折叠和拖回。"""
    view = _show_split(qtbot)
    assert not view.childrenCollapsible()
    assert view.opaqueResize()
    view.widget(0).setMaximumWidth(270)
    _drag_to(view, qtbot, 520)
    assert view.sizes()[0] == 270
    _drag_to(view, qtbot, 4)
    assert view.sizes()[0] == 96

    view.setCollapsible(0, True)
    _drag_to(view, qtbot, 4)
    until(qtbot, lambda: view.sizes()[0] == 0)
    qtbot.keyClick(view.handle(1), Qt.Key.Key_Right)
    until(qtbot, lambda: view.sizes()[0] >= 96)
    _drag_to(view, qtbot, 4)
    _drag_to(view, qtbot, 190)
    until(qtbot, lambda: view.sizes()[0] > 96)


@pytest.mark.parametrize(
    "orientation, rtl, side, opaque_resize",
    [
        ("horizontal", False, 0, True),
        ("horizontal", True, 0, False),
        ("vertical", False, 1, True),
        ("vertical", False, 0, False),
    ],
)
def test_drag_can_collapse_and_reopen_with_spring_before_release(
    qtbot, orientation, rtl, side, opaque_resize
):
    """按住鼠标即可触发折叠和展开，两个方向都有回弹。"""
    view = _show_split(qtbot, orientation=orientation, opaque_resize=opaque_resize)
    view.setCollapsible(side, True)
    if rtl:
        view.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    pane = view.widget(side)
    minimum = pane.minimumSize()
    handle = view.handle(1)
    origin = handle.rect().center()
    first_edge = side == int(rtl)
    target = view.rect().center()
    if orientation == "horizontal":
        target.setX(4 if first_edge else view.width() - 5)
    else:
        target.setY(4 if first_edge else view.height() - 5)
    global_target = view.mapToGlobal(target)
    before = view.sizes()[side]

    qtbot.mousePress(handle, _LEFT, pos=origin)
    qtbot.mouseMove(handle, handle.mapFromGlobal(global_target))
    assert view.sizes()[side] == before
    animation = handle._collapse_animation

    animation.setCurrentTime(round(animation.duration() * 0.23))
    near_edge = view.sizes()[side]
    assert 0 < near_edge < 96
    animation.setCurrentTime(round(animation.duration() * 0.38))
    assert near_edge < view.sizes()[side] < 96
    animation.setCurrentTime(animation.duration())
    assert view.sizes()[side] == 0
    assert pane.minimumSize() == minimum
    assert handle._dragging

    if orientation == "horizontal":
        target.setX(180 if first_edge else view.width() - 181)
    else:
        target.setY(180 if first_edge else view.height() - 181)
    global_target = view.mapToGlobal(target)
    qtbot.mouseMove(handle, handle.mapFromGlobal(global_target))
    assert view.sizes()[side] == 0
    animation = handle._collapse_animation
    opening = abs(handle._spring_target - handle._fold_boundary.edge)
    animation.setCurrentTime(round(animation.duration() * 0.1))
    assert 0 < view.sizes()[side] < opening
    animation.setCurrentTime(round(animation.duration() * 0.38))
    assert view.sizes()[side] > opening
    animation.setCurrentTime(animation.duration())
    assert view.sizes()[side] == opening
    assert pane.minimumSize() == minimum
    qtbot.mouseRelease(handle, _LEFT, pos=handle.mapFromGlobal(global_target))
    assert handle._collapse_animation is None


def test_reversing_drag_retargets_spring_from_current_size(qtbot):
    """回弹中改变拖动方向时，尺寸从当前帧接续。"""
    view = _show_split(qtbot, collapsible=True)
    handle = view.handle(1)
    edge = view.mapToGlobal(QPoint(4, view.rect().center().y()))
    middle = view.mapToGlobal(QPoint(180, view.rect().center().y()))
    qtbot.mousePress(handle, _LEFT, pos=handle.rect().center())
    qtbot.mouseMove(handle, handle.mapFromGlobal(edge))
    closing = handle._collapse_animation
    closing.setCurrentTime(closing.duration() // 5)
    partial = view.sizes()[0]
    assert 0 < partial < 96

    qtbot.mouseMove(handle, handle.mapFromGlobal(middle))
    opening = handle._collapse_animation
    assert opening is not closing
    assert view.sizes()[0] == partial
    opening.setCurrentTime(opening.duration() // 4)
    assert view.sizes()[0] > partial
    partial = view.sizes()[0]

    qtbot.mouseMove(handle, handle.mapFromGlobal(edge))
    assert view.sizes()[0] == partial
    closing = handle._collapse_animation
    assert closing is not opening
    qtbot.mouseRelease(handle, _LEFT, pos=handle.mapFromGlobal(edge))
    assert handle._collapse_animation is closing
    closing.setCurrentTime(closing.duration())
    assert view.sizes()[0] == 0
    assert view.widget(0).minimumWidth() == 96


@pytest.mark.parametrize("minimum_width", [0, 1])
def test_pane_without_snap_gap_can_still_collapse_and_expand(qtbot, minimum_width):
    """单独开启折叠后，几乎没有吸附间隔的面板也能播放弹簧。"""
    view = _show_split(qtbot, opaque_resize=False)
    pane = view.widget(0)
    pane.setMinimumWidth(minimum_width)
    view.setCollapsible(0, True)
    handle = view.handle(1)
    edge = view.mapToGlobal(QPoint(2, view.rect().center().y()))
    inside = view.mapToGlobal(QPoint(160, view.rect().center().y()))
    qtbot.mousePress(handle, _LEFT, pos=handle.rect().center())
    qtbot.mouseMove(handle, handle.mapFromGlobal(edge))
    animation = handle._collapse_animation
    assert animation is not None
    animation.setCurrentTime(animation.duration())
    assert view.sizes()[0] == 0

    qtbot.mouseMove(handle, handle.mapFromGlobal(inside))
    animation = handle._collapse_animation
    assert animation is not None
    animation.setCurrentTime(animation.duration())
    assert view.sizes()[0] > 0
    assert pane.minimumWidth() == minimum_width
    qtbot.mouseRelease(handle, _LEFT, pos=handle.mapFromGlobal(inside))


def test_setting_sizes_during_collapse_restores_minimum(qtbot):
    """重置尺寸时中断回弹并交还原来的最小尺寸。"""
    view = _show_split(qtbot, collapsible=True)
    handle = view.handle(1)
    _drag_to(view, qtbot, 4)
    animation = handle._collapse_animation
    animation.setCurrentTime(animation.duration() // 4)
    assert 0 < view.sizes()[0] < 96

    view.setSizes([200, 400])
    assert handle._collapse_animation is None
    assert view.sizes() == [200, 400]
    assert view.widget(0).minimumWidth() == 96


@pytest.mark.parametrize(
    "orientation, layout, forward, backward, delta",
    [
        ("horizontal", Qt.LayoutDirection.LeftToRight, Qt.Key.Key_Right, Qt.Key.Key_Left, 1),
        ("horizontal", Qt.LayoutDirection.RightToLeft, Qt.Key.Key_Right, Qt.Key.Key_Left, -1),
        ("vertical", Qt.LayoutDirection.RightToLeft, Qt.Key.Key_Down, Qt.Key.Key_Up, 1),
    ],
)
def test_arrow_keys_respect_axis_and_layout(qtbot, orientation, layout, forward, backward, delta):
    """方向键沿屏幕轴移动，在 RTL 中正确调整逻辑顺序。"""
    view = _show_split(qtbot, orientation=orientation, opaque_resize=False)
    view.setLayoutDirection(layout)
    handle = view.handle(1)
    flush(qtbot)
    original = view.sizes()
    with qtbot.waitSignal(view.splitterMoved):
        qtbot.keyClick(handle, forward)
    assert (view.sizes()[0] - original[0]) * delta > 0
    qtbot.keyClick(handle, backward)
    until(qtbot, lambda: view.sizes() == original)


def test_repeated_arrow_keys_accumulate_from_current_animation_frame(qtbot):
    """连续按键累加目标，过渡从当前可见位置继续。"""
    view = _show_split(qtbot)
    handle = view.handle(1)
    qtbot.keyClick(handle, Qt.Key.Key_Right)
    first = handle._key_position_animation
    assert view.sizes() == [200, 400]
    assert first.endValue() == 208

    first.setCurrentTime(first.duration() // 3)
    intermediate = view.sizes()[0]
    assert 200 < intermediate < 208
    qtbot.keyClick(handle, Qt.Key.Key_Right)
    second = handle._key_position_animation
    assert second.startValue() == intermediate
    assert second.endValue() == 216
    assert view.sizes()[0] == intermediate
    second.setCurrentTime(second.duration())
    assert view.sizes() == [216, 384]


def test_tab_reaches_visible_handle(qtbot):
    """键盘遍历可聚焦分隔条，并跳过隐式创建的第零条。"""
    view = _show_split(qtbot)
    pane = view.widget(0)
    pane.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    hints = QApplication.styleHints()
    previous = hints.tabFocusBehavior()
    try:
        hints.setTabFocusBehavior(Qt.TabFocusBehavior.TabFocusAllControls)
        view.activateWindow()
        pane.setFocus(Qt.FocusReason.TabFocusReason)
        until(qtbot, pane.hasFocus)
        qtbot.keyClick(pane, Qt.Key.Key_Tab)
        until(qtbot, view.handle(1).hasFocus)
    finally:
        hints.setTabFocusBehavior(previous)


def test_multiple_panes_nesting_and_saved_sizes(qtbot):
    """支持后续添加、嵌套，以及用 Qt API 保存与恢复尺寸和方向。"""
    inner = SplitView([QWidget(), QWidget()], orientation="vertical")
    view = SplitView([QWidget(), inner, QWidget()], initial_sizes=(120, 360, 120))
    qtbot.addWidget(view)
    view.resize(616, 500)
    view.show()
    flush(qtbot)
    assert view.count() == 3
    assert view.widget(1) is inner
    assert inner.handle(1).isVisible()
    assert view.sizes() == [120, 360, 120]
    view.setSizes([180, 300, 120])
    assert view.sizes() == [180, 300, 120]
    state = view.saveState()
    view.setOrientation(Qt.Orientation.Vertical)
    flush(qtbot)
    line = view.handle(1).findChild(Divider)
    assert line.height() == 1
    assert view.restoreState(state)
    flush(qtbot)
    assert line.width() == 1
    assert view.sizes() == [180, 300, 120]

    view.addWidget(QWidget())
    flush(qtbot)
    assert view.count() == 4
    assert view.handle(3).isVisible()


@pytest.mark.parametrize("opaque_resize", [True, False])
@pytest.mark.parametrize("axes", [("horizontal", "vertical"), ("vertical", "horizontal")])
def test_junction_drags_both_axes_and_aligned_panes(qtbot, opaque_resize, axes):
    """交点使用四向光标，并在同一次拖动中调整对齐的两条内部分隔线。"""
    outer_axis, inner_axis = axes
    sides = [
        SplitView(
            [QWidget(), QWidget()],
            orientation=inner_axis,
            initial_sizes=(300, 300),
            opaque_resize=opaque_resize,
        )
        for _ in range(2)
    ]
    view = SplitView(
        sides,
        orientation=outer_axis,
        initial_sizes=(300, 300),
        opaque_resize=opaque_resize,
    )
    qtbot.addWidget(view)
    view.resize(608, 608)
    view.show()
    flush(qtbot)
    handle = view.handle(1)
    origin = handle.rect().center()
    _hover(handle, origin)
    assert handle.cursor().shape() == Qt.CursorShape.SizeAllCursor

    target = handle.mapToGlobal(origin) + QPoint(24, 24)
    qtbot.mousePress(handle, _LEFT, pos=origin)
    qtbot.mouseMove(handle, handle.mapFromGlobal(target))
    expected = [324, 276]
    assert [split.sizes() for split in (view, *sides)] == [
        expected if opaque_resize else [300, 300]
    ] * 3
    qtbot.mouseRelease(handle, _LEFT, pos=handle.mapFromGlobal(target))
    assert [split.sizes() for split in (view, *sides)] == [expected] * 3


def test_drag_away_from_junction_moves_only_outer_split(qtbot):
    """远离交点的普通分隔条仍只调整自己的排列方向。"""
    inner = SplitView([QWidget(), QWidget()], orientation="vertical", initial_sizes=(200, 400))
    outer = SplitView([QWidget(), inner], initial_sizes=(300, 300))
    qtbot.addWidget(outer)
    outer.resize(608, 608)
    outer.show()
    flush(qtbot)
    handle = outer.handle(1)
    _hover(handle, handle.rect().center())
    assert handle.cursor().shape() == Qt.CursorShape.SplitHCursor
    _drag_to(outer, qtbot, 350)
    assert outer.sizes()[0] > 300
    assert inner.sizes() == [200, 400]


def test_theme_tracks_provider_and_applies_to_new_handles(qtbot):
    """既有和动态创建的分隔线都采用配置的实际主题。"""
    view = _show_split(qtbot)
    divider = view.handle(1).findChild(Divider)
    light = divider.styleSheet()
    provider = ThemeProvider.instance()
    try:
        provider.set_mode("dark")
        dark = divider.styleSheet()
        assert light != dark
        view.set_theme("light")
        assert divider.styleSheet() == light
        provider.set_mode("light")
        provider.set_mode("dark")
        assert divider.styleSheet() == light
        view.set_theme("auto")
        view.addWidget(QWidget())
        assert divider.styleSheet() == dark
        assert view.handle(2).findChild(Divider).styleSheet() == dark
    finally:
        provider.set_mode("light")


@pytest.mark.parametrize(
    "options",
    [
        {"orientation": "diagonal"},
        {"theme": "unknown"},
        {"initial_sizes": (150,)},
        {"initial_sizes": (-1, 200)},
        {"initial_sizes": (True, 200)},
    ],
)
def test_invalid_options_preserve_widget_ownership(options):
    """构造校验失败时，调用者的控件仍未转交给 SplitView。"""
    first, second = QWidget(), QWidget()
    with pytest.raises(ValueError):
        SplitView([first, second], **options)
    assert first.parentWidget() is None
    assert second.parentWidget() is None


def test_invalid_widgets_preserve_widget_ownership():
    """成员校验会在接管控件前完成。"""
    first = QWidget()
    with pytest.raises(TypeError):
        SplitView([first, None])
    with pytest.raises(ValueError):
        SplitView([first, first])
    assert first.parentWidget() is None
