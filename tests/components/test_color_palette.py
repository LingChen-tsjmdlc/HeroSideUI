"""验证色板的配置、交互与自定义选色。"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QColor, QWheelEvent
from PySide6.QtWidgets import QApplication, QWidget

from hero_side_ui import (
    Button,
    ColorPalette,
    Popover,
    Window,
)
from hero_side_ui._shared.overlays import bounds as overlay_bounds
from hero_side_ui._shared.overlays.bounds import popup_area
from hero_side_ui.themes import HEROUI_COLORS
from hero_side_ui.themes.theme_values import get_foreground
from tests.components._color_selection_helpers import _edit, _host


def test_palette_automatic_colors_and_keyboard_navigation(qtbot):
    palette = ColorPalette(theme="light", disable_animation=True)
    _host(qtbot, palette)
    palette.open()
    palette._auto.click()
    assert palette.is_automatic()
    assert palette.value().name() == QColor(get_foreground("light")).name()
    palette.set_theme("dark")
    assert palette.value().name() == QColor(get_foreground("dark")).name()
    palette.open()
    initial = palette._rows[0][0]
    target = palette._rows[1][0]
    qtbot.keyClick(initial, Qt.Key.Key_Down)
    assert palette._popover.focusWidget() is target
    qtbot.keyClick(target, Qt.Key.Key_Return)
    assert not palette.is_automatic()
    assert palette.value().rgba() == target.color.rgba()
    assert not palette.is_open()


def test_palette_defaults_use_hero_and_tailwind_ramps_and_scroll_independently(qtbot):
    palette = ColorPalette(disable_animation=True)
    _host(qtbot, palette)
    assert [len(row) for row in palette._rows] == [28] * 12
    for column, ramp in enumerate(HEROUI_COLORS.values()):
        assert [row[column].color for row in palette._rows[:11]] == [
            QColor(ramp[shade]) for shade in sorted(ramp)
        ]
    assert palette._rows[5][11].color == QColor("#ef4444")
    assert palette._rows[10][-1].color == QColor("#4c0519")
    assert [swatch.color for swatch in palette._rows[-1]] == [
        swatch.color for swatch in palette._rows[5]
    ]

    palette.open()
    palette._section_buttons[1].click()
    theme_bar, standard_bar = (grid.horizontalScrollBar() for grid in palette._grids)
    assert theme_bar.value() == 2 * theme_bar.singleStep()
    assert standard_bar.value() == 0


def test_palette_custom_theme_colors_keep_configured_default_standard_colors(qtbot, monkeypatch):
    monkeypatch.setitem(HEROUI_COLORS["primary"], 500, "#274C93")
    palette = ColorPalette(theme_colors=(("#123456",),))
    qtbot.addWidget(palette)
    assert [swatch.color for swatch in palette._rows[0]] == [QColor("#123456")]
    assert palette._rows[1][1].color == QColor("#274C93")
    assert palette._rows[1][11].color == QColor("#ef4444")


@pytest.mark.parametrize(
    "size, button_height, swatch_side", [("sm", 24, 23), ("md", 32, 27), ("lg", 40, 33)]
)
def test_palette_flat_trigger_scaled_swatches_and_full_width_more(
    qtbot, size, button_height, swatch_side
):
    palette = ColorPalette(size=size, disable_animation=True)
    _host(qtbot, palette)
    trigger = palette.trigger_widget()
    assert trigger._variant == "flat"
    assert trigger.text() == ""
    assert trigger.height() == button_height
    assert trigger.iconSize().width() > trigger.iconSize().height()
    assert not trigger.icon().isNull()
    trigger.click()
    assert [label.text() for label in palette._labels[:2]] == ["主题色", "标准色"]
    assert palette._auto._size == "md"
    theme_label, standard_label, more_label = palette._labels
    assert all(label.font().bold() for label in palette._labels)
    assert more_label.mapToGlobal(QPoint()).x() == standard_label.mapToGlobal(QPoint()).x()
    auto_label = palette._auto_label
    auto_swatch = palette._auto_swatch
    assert auto_label.font().bold()
    assert auto_label.mapToGlobal(QPoint()).x() == theme_label.mapToGlobal(QPoint()).x()
    assert auto_swatch.x() > auto_label.geometry().right()
    assert auto_swatch.width() == swatch_side - 5
    assert palette._rows[0][0].size().width() == swatch_side
    assert palette._more.width() == palette._scroll.layout().contentsRect().width()
    assert palette._more_arrow.x() > palette._more.width() // 2
    assert palette._more_arrow.iconName().endswith("chevron-right")


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_palette_swatch_border_tracks_selection_and_ignores_hover(qtbot, theme):
    palette = ColorPalette(
        theme_colors=(("#C50F1F",), ("#18A860",)),
        standard_colors=(),
        disable_animation=True,
        theme=theme,
    )
    _host(qtbot, palette)
    palette.open()
    swatch, other = palette._rows[0]
    unselected = swatch.grab().toImage()
    swatch.setAttribute(Qt.WidgetAttribute.WA_UnderMouse)
    assert swatch.underMouse()
    assert swatch.grab().toImage() == unselected
    palette.set_value(swatch.color)
    assert swatch.selected
    assert swatch.grab().toImage() != unselected
    palette.set_value(other.color)
    assert other.selected
    assert swatch.grab().toImage() == unselected


@pytest.mark.parametrize(
    "options, labels, more_visible",
    [
        ({"show_theme_colors": False}, ["标准色"], True),
        ({"show_standard_colors": False}, ["主题色"], True),
        ({"show_more_colors": False}, ["主题色", "标准色"], False),
        ({"allow_custom": False}, ["主题色", "标准色"], False),
        ({"allow_custom": False, "show_more_colors": True}, ["主题色", "标准色"], True),
    ],
)
def test_palette_sections_can_be_configured_independently(qtbot, options, labels, more_visible):
    palette = ColorPalette(disable_animation=True, **options)
    _host(qtbot, palette)
    palette.open()
    assert [
        label.text() for label in palette._labels if label.text() in ("主题色", "标准色")
    ] == labels
    assert len(palette._grids) == len(labels)
    assert palette._more.isVisible() is more_visible


def test_palette_stays_closed_when_all_sections_are_hidden(qtbot):
    palette = ColorPalette(
        show_automatic=False,
        show_theme_colors=False,
        show_standard_colors=False,
        show_more_colors=False,
    )
    _host(qtbot, palette)
    palette.trigger_widget().click()
    assert not palette.is_open()


@pytest.mark.parametrize(
    "options, blue, white",
    [({}, "#80006FEE", "#40FFFFFF"), ({"hex_format": "RRGGBBAA"}, "#006FEE80", "#FFFFFF40")],
)
def test_palette_alpha_preserved_for_explicit_colors_and_custom_editing(
    qtbot, options, blue, white
):
    palette = ColorPalette(
        blue,
        automatic_color=white,
        theme_colors=((blue, white), ("#18A860",)),
        standard_colors=((white,), (blue, "#7828C8")),
        show_alpha=False,
        disable_animation=True,
        **options,
    )
    _host(qtbot, palette)
    assert [len(row) for row in palette._rows] == [2, 1, 2, 1]
    assert palette.value().getRgb() == (0, 111, 238, 128)
    assert palette._rows[0][0].toolTip() == blue
    assert palette._rows[2][0].color.alpha() == 64
    palette.open()
    with qtbot.waitSignals([palette.value_changed, palette.color_selected], order="strict"):
        palette._rows[2][0].click()
    assert palette.value().getRgb() == (255, 255, 255, 64)
    palette.set_value(None)
    assert palette.value().getRgb() == (255, 255, 255, 64)
    palette.set_value(blue)
    palette.open()
    palette._more.click()
    assert palette._picker.value().getRgb() == (0, 111, 238, 128)
    assert palette._picker._editor._alpha.isVisible()
    palette._picker.close()
    palette.set_value("#FFFFFF")
    palette.open()
    palette._more.click()
    assert palette._picker.value().alpha() == 255
    assert palette._picker._editor._alpha.isHidden()


def test_palette_confirms_same_color_even_when_only_automatic_mode_changes(qtbot):
    color = QColor("#123456")
    palette = ColorPalette(
        color, automatic_color=color, theme_colors=((color,),), disable_animation=True
    )
    _host(qtbot, palette)
    values = []
    selected = []
    palette.value_changed.connect(values.append)
    palette.color_selected.connect(selected.append)
    palette.open()
    palette._rows[0][0].click()
    palette.open()
    palette._auto.click()
    assert palette.is_automatic()
    assert selected == ["#FF123456", "#FF123456"]
    assert selected[0].get_RGB() == (18, 52, 86)
    assert not values
    palette.set_value("#FFFFFF")
    assert values == ["#FFFFFFFF"]
    assert selected == ["#FF123456", "#FF123456"]


@pytest.mark.parametrize("disable_animation", [False, True])
def test_palette_wheel_scrolls_each_overflow_section_and_keeps_ten_columns(
    qtbot, disable_animation
):
    colors = tuple(f"#{value:06X}" for value in range(16))
    palette = ColorPalette(
        theme_colors=tuple((color,) for color in colors),
        standard_colors=colors,
        disable_animation=disable_animation,
    )
    _host(qtbot, palette)
    palette.open()
    theme_grid, standard_grid = palette._grids

    for grid, swatch in zip(
        palette._grids, (palette._rows[0][0], palette._rows[1][0]), strict=True
    ):
        bar = grid.horizontalScrollBar()
        assert bar.maximum() == 6 * bar.singleStep()
        assert not bar.isVisible()
        point = swatch.rect().center()
        event = QWheelEvent(
            QPointF(point),
            QPointF(swatch.mapToGlobal(point)),
            QPoint(),
            QPoint(0, -120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        QApplication.sendEvent(swatch, event)
        target = 2 * bar.singleStep()
        if not disable_animation:
            assert bar.value() == 0
        qtbot.waitUntil(lambda bar=bar, target=target: bar.value() == target)
        if grid is theme_grid:
            assert standard_grid.horizontalScrollBar().value() == 0
    assert palette.is_open()


def test_palette_smooth_scroll_accumulates_wheel_steps_and_honors_touchpad_pixels(qtbot):
    colors = tuple(f"#{value:06X}" for value in range(16))
    palette = ColorPalette(theme_colors=(), standard_colors=colors)
    _host(qtbot, palette)
    palette.open()
    grid = palette._grids[0]
    viewport = grid.viewport()
    bar = grid.horizontalScrollBar()
    point = viewport.rect().center()
    for pixels in (QPoint(), QPoint(), QPoint(0, -17)):
        event = QWheelEvent(
            QPointF(point),
            QPointF(viewport.mapToGlobal(point)),
            pixels,
            QPoint(0, -120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        QApplication.sendEvent(viewport, event)
    assert bar.value() == 0
    qtbot.waitUntil(lambda: bar.value() == 4 * bar.singleStep() + 17)


@pytest.mark.parametrize("columns", [1, 4, 10])
def test_palette_configured_columns_apply_to_arrows_and_wheel(qtbot, columns):
    colors = tuple(f"#{value:06X}" for value in range(24))
    palette = ColorPalette(
        theme_colors=(),
        standard_colors=colors,
        scroll_columns=columns,
        disable_animation=True,
    )
    _host(qtbot, palette)
    palette.open()
    grid = palette._grids[0]
    bar = grid.horizontalScrollBar()
    _, right = palette._section_buttons
    right.click()
    assert bar.value() == columns * bar.singleStep()
    swatch = palette._rows[0][columns]
    point = swatch.rect().center()
    event = QWheelEvent(
        QPointF(point),
        QPointF(swatch.mapToGlobal(point)),
        QPoint(),
        QPoint(0, 120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(swatch, event)
    assert bar.value() == 0


def test_palette_linked_sections_share_scroll_animation_and_own_limits(qtbot):
    colors = tuple(f"#{value:06X}" for value in range(18))
    palette = ColorPalette(
        theme_colors=tuple((color,) for color in colors),
        standard_colors=colors[:15],
        sync_scroll=True,
    )
    _host(qtbot, palette)
    palette.open()
    _, theme_right, standard_left, standard_right = palette._section_buttons
    theme_bar, standard_bar = (grid.horizontalScrollBar() for grid in palette._grids)
    step = theme_bar.singleStep()
    standard_right.click()
    theme_right.click()
    assert theme_bar.value() == standard_bar.value() == 0
    qtbot.waitUntil(lambda: theme_bar.value() == standard_bar.value() == 4 * step)

    theme_right.click()
    theme_right.click()
    qtbot.waitUntil(lambda: theme_bar.value() == 8 * step and standard_bar.value() == 5 * step)
    assert not standard_right.isEnabled()

    standard_left.click()
    qtbot.waitUntil(lambda: theme_bar.value() == 6 * step)
    assert standard_bar.value() == 5 * step
    standard_left.click()
    qtbot.waitUntil(lambda: theme_bar.value() == standard_bar.value() == 4 * step)

    viewport = palette._grids[1].viewport()
    point = viewport.rect().center()
    event = QWheelEvent(
        QPointF(point),
        QPointF(viewport.mapToGlobal(point)),
        QPoint(),
        QPoint(0, 120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(viewport, event)
    qtbot.waitUntil(lambda: theme_bar.value() == standard_bar.value() == 2 * step)


def test_palette_arrows_appear_only_when_their_section_overflows(qtbot):
    colors = tuple(f"#{value:06X}" for value in range(12))
    palette = ColorPalette(
        theme_colors=tuple((color,) for color in colors),
        standard_colors=colors[:5],
        disable_animation=True,
    )
    _host(qtbot, palette)
    palette.open()
    theme_left, theme_right, standard_left, standard_right = palette._section_buttons
    assert theme_left.isVisible() and theme_right.isVisible()
    assert not standard_left.isVisible() and not standard_right.isVisible()
    assert theme_left._icon_src == "heroicons--chevron-left"
    assert theme_right._icon_src == "heroicons--chevron-right"
    assert not theme_left.icon().isNull() and not theme_right.icon().isNull()
    assert theme_right.mapToGlobal(QPoint()).x() > theme_left.mapToGlobal(QPoint()).x()
    assert theme_right.mapToGlobal(QPoint()).y() < palette._grids[0].mapToGlobal(QPoint()).y()

    standard = palette._grids[1]
    standard.setFixedWidth(3 * standard.horizontalScrollBar().singleStep())
    qtbot.waitUntil(standard_right.isVisible)
    assert not standard_left.isEnabled() and standard_right.isEnabled()


@pytest.mark.parametrize("disable_animation", [False, True])
def test_palette_arrows_share_two_column_scroll_and_keep_sections_independent(
    qtbot, disable_animation
):
    colors = tuple(f"#{value:06X}" for value in range(16))
    palette = ColorPalette(
        theme_colors=tuple((color,) for color in colors),
        standard_colors=colors,
        disable_animation=disable_animation,
    )
    _host(qtbot, palette)
    palette.open()
    left, right, standard_left, standard_right = palette._section_buttons
    theme_bar, standard_bar = (grid.horizontalScrollBar() for grid in palette._grids)
    assert not left.isEnabled() and right.isEnabled()
    assert not standard_left.isEnabled() and standard_right.isEnabled()

    qtbot.mouseClick(right, Qt.MouseButton.LeftButton)
    if not disable_animation:
        assert theme_bar.value() == 0
    qtbot.waitUntil(lambda: theme_bar.value() == 2 * theme_bar.singleStep())
    assert left.isEnabled() and right.isEnabled()
    assert standard_bar.value() == 0

    right.setFocus(Qt.FocusReason.TabFocusReason)
    qtbot.keyClick(right, Qt.Key.Key_Space)
    qtbot.keyClick(right, Qt.Key.Key_Space)
    qtbot.waitUntil(lambda: theme_bar.value() == theme_bar.maximum())
    assert not right.isEnabled() and left.isEnabled()
    assert palette._popover.focusWidget() is left
    assert standard_bar.value() == 0
    qtbot.mouseClick(left, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: theme_bar.value() == 4 * theme_bar.singleStep())
    assert right.isEnabled()
    assert palette.is_open()


@pytest.mark.parametrize(
    "options",
    [
        {"size": "xl"},
        {"scroll_columns": 0},
        {"scroll_columns": 11},
        {"scroll_columns": True},
        {"scroll_columns": 2.5},
        {"hex_format": "RGB", "standard_colors": ("#80006FEE",)},
        {"theme_colors": ((),)},
        {"theme_colors": (("#006FEE",) * 14,)},
        {"theme_colors": (("#006FEE",),) * 129},
        {"standard_colors": (("#006FEE",) * 13,) * 20},
        {"standard_colors": ("#006FEE",) * 257},
    ],
)
def test_palette_rejects_out_of_range_configuration(qapp, options):
    with pytest.raises(ValueError):
        ColorPalette(**options)


def test_palette_accepts_maximum_group_and_color_counts(qtbot, monkeypatch):
    """最大规模的色板可超出窗口，达到屏幕高度时内部滚动。

    Args:
        qtbot: Qt 交互夹具。
        monkeypatch: 替换可用屏幕范围。
    """
    anchor = Button("色板")
    host = _host(qtbot, anchor)
    host.resize(320, 160)
    host.move(host.screen().availableGeometry().topLeft() + QPoint(48, 48))
    screen = QRect(0, 0, 540, 320)
    screen.moveTopLeft(host.mapToGlobal(QPoint()))
    monkeypatch.setattr(overlay_bounds, "screen_rect", lambda _widget: screen)
    palette = ColorPalette(
        theme_colors=(("#006FEE",) * 13, *(("#006FEE",),) * 127),
        standard_colors=("#006FEE",) * 256,
        size="lg",
        show_trigger=False,
        disable_animation=True,
        parent=host,
    )
    assert [len(row) for row in palette._rows] == [128, *[1] * 12, 256]
    palette.open(near=anchor)
    bounds = popup_area(anchor, palette._popover.frame_margins())
    body = palette._popover._body_global()
    assert bounds.contains(body)
    assert body.height() == bounds.height()
    assert body.bottom() > host.geometry().bottom()
    assert palette._scroll.verticalScrollBar().maximum() > 0


@pytest.mark.parametrize("disable_animation", [False, True])
def test_palette_opens_at_a_caller_owned_widget(qtbot, disable_animation):
    host = QWidget()
    qtbot.addWidget(host)
    host.resize(620, 510)
    host.move(host.screen().availableGeometry().topLeft() + QPoint(48, 48))
    button = Button("选择颜色", variant="flat", color="success", parent=host)
    button.move(80, 32)
    anchor = QWidget(host)
    anchor.setGeometry(80, 86, 120, 35)
    host.show()
    palette = ColorPalette(
        show_trigger=False,
        theme_colors=(("#56F29D",),),
        standard_colors=("#006FEE",),
        disable_animation=disable_animation,
        parent=host,
    )
    assert palette.trigger_widget() is None
    assert not palette.isVisible()
    palette.set_theme("dark")
    palette.set_value("#56F29D")
    palette.open()
    assert not palette.is_open()

    button.clicked.connect(lambda: palette.open(near=button))
    with qtbot.waitSignal(palette.opened):
        button.click()
    assert palette._popover._near is button
    assert button._variant == "flat" and button._color == "success"
    assert button.icon().isNull()
    popup = palette._popover
    original_y = popup._body_global().top()

    with qtbot.waitSignal(palette.opened):
        palette.open(near=anchor)
    assert popup._near is anchor
    assert popup._body_global().top() > original_y
    assert palette.value() == QColor("#56F29D")
    anchor.move(anchor.pos() + QPoint(18, 0))
    destination = anchor.mapToGlobal(QPoint()).x()
    qtbot.waitUntil(lambda: popup._body_global().left() == destination)
    assert popup_area(anchor, popup.frame_margins()).contains(popup._body_global())
    with qtbot.waitSignal(palette.closed):
        anchor.hide()
    assert not palette.is_open()


@pytest.mark.parametrize("show_trigger", [True, False])
def test_palette_reopens_during_fade_after_selecting_color(qtbot, show_trigger):
    if show_trigger:
        palette = ColorPalette()
        host = _host(qtbot, palette)
        trigger = palette.trigger_widget()
    else:
        trigger = Button("色板")
        host = _host(qtbot, trigger)
        palette = ColorPalette(show_trigger=False, parent=host)
        trigger.clicked.connect(lambda: palette.open(near=trigger))
    popup = palette._popover
    popup.set_fade_durations(80, 240)
    trigger.click()
    qtbot.waitUntil(lambda: popup._fade.progress_value() == 1)

    swatch = palette._rows[0][3]
    swatch.click()
    assert palette.value() == swatch.color
    assert popup.is_closing()
    trigger.click()
    assert not popup.is_closing()
    qtbot.waitUntil(lambda: popup._fade.progress_value() == 1)
    assert popup.isVisible() and palette.is_open()

    with qtbot.waitSignal(palette.closed):
        qtbot.mouseClick(
            host, Qt.MouseButton.LeftButton, pos=QPoint(host.width() - 16, host.height() - 16)
        )
    assert not palette.is_open()


@pytest.mark.parametrize("disable_animation", [False, True])
def test_palette_can_reopen_from_closed_callback_after_color_change(qtbot, disable_animation):
    palette = ColorPalette(disable_animation=disable_animation)
    host = _host(qtbot, palette)
    popup = palette._popover
    popup.set_fade_durations(80, 80)
    palette.open()
    qtbot.waitUntil(lambda: popup._fade.progress_value() == 1)
    closed = []

    def reopen():
        closed.append(None)
        palette.closed.disconnect(reopen)
        palette.open()

    palette.closed.connect(reopen)
    with qtbot.waitSignal(palette.opened):
        palette._rows[0][3].click()
    qtbot.waitUntil(lambda: popup._fade.progress_value() == 1)
    assert len(closed) == 1
    assert popup.isVisible() and palette.is_open()
    assert popup._near is palette.trigger_widget()
    assert popup._watched_host is host
    palette.close()
    qtbot.waitUntil(lambda: not palette.is_open())


def test_palette_stays_unclipped_outside_window_on_same_position_reopen(qtbot):
    """小窗口中原位重开的色板仍应完整显示在屏幕内。

    Args:
        qtbot: Qt 交互夹具。
    """
    palette = ColorPalette(disable_animation=True)
    host = _host(qtbot, palette)
    host.resize(260, 160)
    host.move(host.screen().availableGeometry().topLeft() + QPoint(48, 48))
    palette.open()
    popup = palette._popover
    original = QRect(popup.geometry())
    assert popup._body_global().bottom() > host.geometry().bottom()
    assert popup.mask().isEmpty()
    palette._rows[0][3].click()
    assert not palette.is_open()
    palette.open()
    assert popup.geometry() == original
    assert host.screen().availableGeometry().contains(popup._body_global())
    assert popup.mask().isEmpty()


@pytest.mark.parametrize(
    "options, container_type", [({"custom_presentation": "popover"}, Popover), ({}, Window)]
)
@pytest.mark.parametrize("show_trigger", [True, False])
def test_palette_hands_off_current_color_to_custom_picker(
    qtbot, options, container_type, show_trigger
):
    if show_trigger:
        palette = ColorPalette("#408C56", disable_animation=True, **options)
        _host(qtbot, palette)
        anchor = palette.trigger_widget()
        anchor.click()
    else:
        anchor = Button("应用色板")
        host = _host(qtbot, anchor)
        palette = ColorPalette(
            "#408C56", show_trigger=False, disable_animation=True, parent=host, **options
        )
        palette.open(near=anchor)
    palette._more.click()
    assert not palette.is_open()
    assert palette._picker.is_open()
    assert palette._picker.trigger_widget() is None
    assert isinstance(palette._picker._container, container_type)
    assert palette._picker._container.isVisible()
    assert palette._picker._origin is anchor
    assert palette._picker.value().name() == "#408c56"
    editor = palette._picker._editor
    assert editor._alpha.isVisible()
    assert editor._alpha.value() == 100
    values = []
    selected = []
    palette.value_changed.connect(values.append)
    palette.color_selected.connect(selected.append)
    editor._alpha.set_value(50)
    _edit(qtbot, editor._hex, "#80A0B0")
    assert not selected
    assert palette.value() == QColor("#408C56")
    assert values[-1] == "#8080A0B0"
    assert values[-1].get_RGBA() == (128, 160, 176, 128)
    palette._picker.close()
    assert values[-1] == "#FF408C56"
    assert not selected
    palette.open(near=anchor)
    palette._more.click()
    editor._alpha.set_value(50)
    _edit(qtbot, editor._hex, "#80A0B0")
    change_count = len(values)
    editor._confirm()
    assert palette.value().name() == "#80a0b0"
    assert palette.value().alpha() == 128
    assert selected == ["#8080A0B0"]
    assert selected[0].to_qcolor() == palette.value()
    assert len(values) == change_count
