"""验证颜色选择器、颜色值与三个颜色组件的集成。"""

from __future__ import annotations

import json
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt
from PySide6.QtGui import QColor, QFocusEvent, QGuiApplication, QImage
from PySide6.QtWidgets import QApplication, QWidget

from hero_side_ui import (
    Button,
    ColorPalette,
    ColorPicker,
    ColorValue,
    ContextMenu,
    ContextMenuItem,
    Divider,
    Input,
    NumberInput,
    Popover,
    ScreenColorPicker,
    Slider,
    Window,
)
from hero_side_ui._shared.color_selection import color_channels, color_from_channels
from hero_side_ui._shared.overlays import bounds as overlay_bounds
from hero_side_ui._shared.overlays.bounds import popup_area
from hero_side_ui.components.screen_color_picker import screen_color_picker as screen_module
from hero_side_ui.themes.theme_values import get_background, get_content_background
from tests.components._color_selection_helpers import _edit, _host


def _choose(qtbot, editor, dropdown, key: str) -> None:
    """用实际下拉触发器与对应菜单项完成一次选择。"""
    editor.scroll.ensureWidgetVisible(dropdown, 0, 4)
    qtbot.mouseClick(dropdown.trigger_widget(), Qt.MouseButton.LeftButton)
    qtbot.waitUntil(dropdown.is_open)
    row = dropdown.item_by_key(key)
    dropdown._scroll.ensureWidgetVisible(row, 0, 2)
    qtbot.mouseClick(row, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: not dropdown.is_open())
    assert dropdown.selected_keys() == {key}


def _trigger_image(widget) -> QImage:
    """读取内置触发器的组合图标，统一为逻辑像素尺寸。"""
    button = widget.trigger_widget()
    return button.icon().pixmap(button.iconSize(), 1.0).toImage()


def test_color_value_exposes_hex_and_color_channels_as_a_string():
    color = ColorValue(QColor(255, 0, 0, 128))
    assert isinstance(color, str)
    assert json.loads(json.dumps(color)) == "#80FF0000"
    assert color.get_HEX() == "#80FF0000"
    assert color.get_HEX("#RRGGBBAA") == "#FF000080"
    assert color.get_HEX("rgb") == "#FF0000"
    assert color.get_RGB() == (255, 0, 0)
    assert color.get_RGBA() == (255, 0, 0, 128)
    assert color.get_alpha() == 128
    assert ColorValue("#00FF0000").get_alpha() == 0
    assert ColorValue("#FF0000").get_alpha() == 255
    assert color.get_HSL() == pytest.approx((0, 100, 50), abs=0.01)
    assert color.get_HSB() == pytest.approx((0, 100, 100))
    assert color.get_CMYK() == pytest.approx((0, 100, 100, 0))
    assert color.get_LAB() == pytest.approx((54.29, 80.8, 69.89), abs=0.01)
    with pytest.raises(ValueError, match="HEX 格式"):
        color.get_HEX("xyz")


def test_color_value_preserves_precision_and_can_be_used_as_a_component_value(qtbot):
    original = QColor.fromRgbF(0.18, 0.35, 0.53, 0.61)
    color = ColorValue(original)
    copy = color.to_qcolor()
    copy.setAlpha(0)
    assert color.to_qcolor() == original
    picker = ColorPicker(show_alpha=True)
    palette = ColorPalette(hex_format="rgba")
    qtbot.addWidget(picker)
    qtbot.addWidget(palette)
    picker.value_changed.connect(palette.set_value)
    picker.set_value(color)
    assert picker.value() == palette.value() == original
    picker.set_value("#805A6EF5")
    assert picker.value().getRgb() == palette.value().getRgb() == (90, 110, 245, 128)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_default_triggers_share_swatch_size_and_show_the_expected_glyph(qtbot, theme):
    palette = ColorPalette(theme=theme)
    window = ColorPicker(theme=theme, disable_animation=True)
    popup = ColorPicker(theme=theme, presentation="popover", disable_animation=True)
    screen = ScreenColorPicker(theme=theme)
    _host(qtbot, palette, window, popup, screen)

    for widget in (palette, window, popup, screen):
        button = widget.trigger_widget()
        assert button.text() == ""
        assert button.accessibleName()
        assert button._variant == "flat"
        assert button.size() == palette.trigger_widget().size()

    arrow = _trigger_image(palette)
    eyedropper = _trigger_image(screen)
    assert _trigger_image(window) == _trigger_image(popup) == arrow
    assert eyedropper.size() == arrow.size()
    assert eyedropper.copy(0, 0, 18, 18) == arrow.copy(0, 0, 18, 18)
    pipette = eyedropper.copy(24, 0, 12, 18)
    assert pipette != arrow.copy(24, 0, 12, 18)
    assert any(pipette.pixelColor(x, y).alpha() for x in range(12) for y in range(18))

    window.trigger_widget().click()
    assert window.is_open()
    assert _trigger_image(window) == arrow
    window.close()

    popup.trigger_widget().click()
    assert popup.is_open()
    assert _trigger_image(popup) != arrow
    popup.close()
    assert _trigger_image(popup) == arrow

    screen.set_value("#F31260")
    assert _trigger_image(screen).pixelColor(9, 9) == QColor("#F31260")
    assert _trigger_image(screen).copy(24, 0, 12, 18) == pipette


def test_popover_trigger_rotates_and_reverses_when_the_popover_closes(qtbot):
    picker = ColorPicker(presentation="popover")
    _host(qtbot, picker)
    closed_icon = _trigger_image(picker)
    button = picker.trigger_widget()
    size = button.size()

    button.click()
    rotation = picker._arrow_animation
    rotation.setCurrentTime(rotation.duration() // 2)
    assert 0 < picker._arrow_angle < 180
    assert _trigger_image(picker) != closed_icon
    qtbot.waitUntil(lambda: picker._arrow_angle == 180)
    opened_icon = _trigger_image(picker)
    assert opened_icon.copy(0, 0, 18, 18) == closed_icon.copy(0, 0, 18, 18)

    picker._container.close()
    assert picker._container.is_closing()
    rotation = picker._arrow_animation
    rotation.setCurrentTime(rotation.duration() // 2)
    assert 0 < picker._arrow_angle < 180
    qtbot.waitUntil(lambda: not picker.is_open() and picker._arrow_angle == 0)
    assert _trigger_image(picker) == closed_icon
    assert button.size() == size


@pytest.mark.parametrize(
    "options, container_type", [({"presentation": "popover"}, Popover), ({}, Window)]
)
def test_picker_reuses_container_and_commits_only_when_accepted(qtbot, options, container_type):
    picker = ColorPicker("#006FEE", show_alpha=True, disable_animation=True, **options)
    _host(qtbot, picker)
    drafts = []
    values = []
    selected = []
    picker.preview_changed.connect(drafts.append)
    picker.value_changed.connect(values.append)
    picker.color_selected.connect(selected.append)
    picker.trigger_widget().click()
    assert picker.is_open()
    assert picker.trigger_widget()._variant == "flat"
    assert isinstance(picker._container, container_type)
    _edit(qtbot, picker._editor._hex, "#56F29D")
    assert drafts[-1].name() == "#56f29d"
    assert values == ["#FF56F29D"]
    assert values[0].get_RGBA() == (86, 242, 157, 255)
    assert not selected
    assert picker.value().name() == "#006fee"

    buttons = {button.text(): button for button in picker._editor.findChildren(Button)}
    cancel, confirm = buttons["取消"], buttons["确定"]
    assert cancel._color == "default"
    assert confirm._color == "success"
    assert cancel._icon_src == "heroicons--x-mark-16-solid"
    assert confirm._icon_src == "heroicons--check-solid"
    assert not cancel.icon().isNull() and not confirm.icon().isNull()
    cancel.click()
    assert drafts[-1].name() == "#006fee"
    assert values[-1] == "#FF006FEE"
    assert not selected
    assert not picker.is_open()
    picker.open()
    _edit(qtbot, picker._editor._hex, "#56F29D")
    confirm.click()
    assert values == ["#FF56F29D", "#FF006FEE", "#FF56F29D"]
    assert selected == ["#FF56F29D"]
    assert selected[0].to_qcolor() == picker.value()
    assert picker.value().name() == "#56f29d"
    assert not picker.is_open()
    picker.open()
    confirm.click()
    assert selected == ["#FF56F29D"] * 2
    assert len(values) == 3
    picker.set_value("#393939")
    assert values[-1] == "#FF393939"
    assert len(selected) == 2


@pytest.mark.parametrize("presentation", ["window", "popover"])
def test_picker_can_use_a_caller_owned_button(qtbot, presentation):
    button = Button("背景颜色", variant="flat", color="success")
    host = _host(qtbot, button)
    picker = ColorPicker(
        show_trigger=False, presentation=presentation, disable_animation=True, parent=host
    )
    assert picker.trigger_widget() is None
    assert not picker.isVisible()

    picker.open()
    if presentation == "popover":
        assert not picker.is_open()
    else:
        assert picker.is_open()
        assert picker._container.isVisible()
        picker.close()

    button.clicked.connect(lambda: picker.open(near=button))
    picker.set_theme("dark")
    picker.set_value("#56F29D")
    with qtbot.waitSignal(picker.opened):
        button.click()
    assert picker.is_open()
    assert picker._container.isVisible()
    if presentation == "popover":
        assert picker._container._near is button
    assert button._variant == "flat"
    assert button._color == "success"
    assert button.icon().isNull()
    assert picker.value() == QColor("#56F29D")
    with qtbot.waitSignal(picker.closed):
        host.hide()
    assert not picker.is_open()
    assert not picker._container.isVisible()

    host.show()
    button.click()
    assert picker.is_open()
    picker.close()


def test_picker_numeric_channels_and_hex_formats_preserve_alpha(qtbot):
    picker = ColorPicker("#56F29D", show_alpha=True, professional=True, disable_animation=True)
    _host(qtbot, picker)
    picker.open()
    editor = picker._editor
    assert editor._professional.isVisible()
    _choose(qtbot, editor, editor._formats, "rgba")
    _edit(qtbot, editor._fields["rgb", 3], "60")
    assert editor._hex.text() == "#56F29D99"
    assert editor._alpha.value() == 60
    _choose(qtbot, editor, editor._formats, "argb")
    assert editor._hex.text() == "#9956F29D"
    _edit(qtbot, editor._hex, "#7F56F29D")
    _edit(qtbot, editor._fields["rgb", 3], "50")
    assert editor.color().alpha() == 127
    _edit(qtbot, editor._fields["hsb", 2], "50")
    assert editor._hex.text().startswith("#7F")
    assert editor._brightness.value() == 50
    _edit(qtbot, editor._hex, "坏值")
    editor._confirm()
    assert picker.is_open()
    assert picker.value().name() == "#56f29d"


def test_picker_repositions_on_professional_toggle(qtbot):
    picker = ColorPicker(presentation="popover", show_alpha=True, disable_animation=True)
    _host(qtbot, picker)
    picker.open()
    editor = picker._editor
    original = picker._container.height()
    original_body = editor._body.minimumHeight()
    width = editor.width()
    picker.set_professional(True)
    qtbot.waitUntil(lambda: editor._body.minimumHeight() > original_body)
    assert editor._professional.isVisible()
    assert picker._container.height() >= original
    picker.set_professional(False)
    qtbot.waitUntil(lambda: picker._container.height() == original)
    assert editor._body.minimumHeight() == original_body
    assert editor.width() == width
    picker.set_theme("dark")
    picker.set_professional(True)
    qtbot.waitUntil(lambda: editor._body.minimumHeight() > original_body)
    assert editor.width() >= width


def test_picker_previews_stay_aligned_after_switching_back_to_professional(qtbot):
    picker = ColorPicker(
        presentation="window", show_alpha=True, professional=True, disable_animation=True
    )
    _host(qtbot, picker)
    picker.open()
    editor = picker._editor
    plane = editor._plane
    qtbot.waitUntil(lambda: plane.width() > 0)
    original = editor._body.minimumHeight()

    picker.set_professional(False)
    QApplication.processEvents()
    picker.set_professional(True)
    QApplication.processEvents()

    assert editor._body.minimumHeight() == original
    assert abs(plane.height() - plane.heightForWidth(plane.width())) <= 1
    drawing = plane._drawing_rect().translated(0, plane.y())
    assert abs(editor._old.y() - drawing.top()) <= 2
    assert abs(editor._new.geometry().bottom() + 1 - drawing.bottom()) <= 2


def test_picker_window_fits_both_modes_and_keeps_actions_visible(qtbot):
    picker = ColorPicker(presentation="window", show_alpha=True, disable_animation=True)
    _host(qtbot, picker)
    picker.open()
    window = picker._container
    editor = picker._editor
    button = next(btn for btn in editor.findChildren(Button) if btn.text() == "确定")
    divider = editor.findChild(Divider)
    qtbot.waitUntil(lambda: window.content_widget().height() == editor.height())
    original = window.height()
    available = window.screen().availableGeometry()
    window.move(available.bottomRight() - window.rect().bottomRight())
    qtbot.mouseClick(editor._mode, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(
        lambda: (
            window.height()
            == min(
                available.height(),
                editor.layout().sizeHint().height() + window.resolved_title_bar_height(),
            )
        )
    )
    assert available.contains(window.geometry())
    assert window.height() > original or original == available.height()
    assert window.rect().contains(QRect(button.mapTo(window, QPoint()), button.size()))
    assert not editor.scroll.isAncestorOf(divider)
    assert editor.scroll.geometry().bottom() < divider.y() < button.y()
    assert editor.scroll.viewport().height() + editor.scroll.verticalScrollBar().maximum() >= (
        editor._body.sizeHint().height()
    )
    qtbot.mouseClick(editor._mode, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: window.height() == original)
    assert window.content_widget().size() == editor.size()
    bottom_margin = editor.layout().contentsMargins().bottom()
    assert (
        button.mapTo(window, button.rect().bottomLeft()).y() == window.height() - bottom_margin - 1
    )


def test_picker_window_shows_only_the_host_and_picker(qapp, qtbot):
    shown = []

    class Recorder(QObject):
        """记录显示过的顶层控件，包括布局装配时误显示的子控件。"""

        def eventFilter(self, watched, event):
            if (
                event.type() == QEvent.Type.Show
                and isinstance(watched, QWidget)
                and watched.isWindow()
            ):
                shown.append(watched)
            return False

    recorder = Recorder()
    qapp.installEventFilter(recorder)
    try:
        picker = ColorPicker(presentation="window", professional=True, disable_animation=True)
        assert not shown
        host = _host(qtbot, picker)
        assert shown == [host]
        for _ in range(2):
            picker.trigger_widget().click()
            assert picker.is_open()
            assert picker._editor._plane_modes.trigger_widget().isVisible()
            picker.close()
        assert shown == [host, picker._container, picker._container]
    finally:
        qapp.removeEventFilter(recorder)


def test_picker_fits_short_screen_and_uses_real_hex_dropdown(qtbot, monkeypatch):
    """小屏幕限制编辑器高度，弹层越过宿主后仍可操作嵌套菜单。

    Args:
        qtbot: Qt 交互夹具。
        monkeypatch: 替换可用屏幕范围。
    """
    picker = ColorPicker(
        presentation="popover", show_alpha=True, professional=True, disable_animation=True
    )
    host = _host(qtbot, picker)
    host.resize(380, 260)
    host.move(host.screen().availableGeometry().topLeft() + QPoint(48, 48))
    screen = QRect(0, 0, 560, 460)
    screen.moveTopLeft(host.mapToGlobal(QPoint()))
    monkeypatch.setattr(overlay_bounds, "screen_rect", lambda _widget: screen)
    picker.open()
    editor = picker._editor
    popup = picker._container
    body = popup._body_global()
    assert screen.contains(body)
    assert popup_area(picker.trigger_widget(), popup.frame_margins()).contains(body)
    assert body.bottom() > host.geometry().bottom()
    assert popup.mask().isEmpty()
    bar = editor.scroll.verticalScrollBar()
    qtbot.waitUntil(lambda: bar.maximum() > 0)
    _choose(qtbot, editor, editor._formats, "rgba")
    assert picker.is_open()
    assert editor._hex.text() == "#006FEEFF"
    confirm = next(btn for btn in editor.findChildren(Button) if btn.text() == "确定")
    assert not editor.scroll.isAncestorOf(confirm)
    qtbot.mouseClick(confirm, Qt.MouseButton.LeftButton)
    assert not picker.is_open()


@pytest.mark.parametrize("presentation", ["popover", "window"])
def test_picker_hex_dropdown_has_room_and_stays_inside_right_edge(qtbot, presentation):
    picker = ColorPicker(
        presentation=presentation, hex_format="argb", theme="dark", disable_animation=True
    )
    host = _host(qtbot, picker)
    available = host.screen().availableGeometry()
    host.resize(460, 530)
    host.move(available.right() - host.width() + 1, available.top() + 48)
    picker.open()
    editor = picker._editor
    menu = editor._formats
    editor.scroll.ensureWidgetVisible(menu, 0, 4)
    trigger = menu.trigger_widget()
    qtbot.mouseClick(trigger, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(menu.is_open)
    body = menu._popover._body_global()
    assert popup_area(trigger, menu._popover.frame_margins()).contains(body)
    assert body.width() >= 160
    assert menu.selected_key() == "argb"
    for row in menu.items():
        row_bounds = QRect(row.mapToGlobal(QPoint()), row.size())
        assert body.left() < row_bounds.left() <= row_bounds.right() < body.right()
        assert row.width() >= row.sizeHint().width() + 12
        title = row._title_label
        assert title.width() >= title.sizeHint().width() + 12


@pytest.mark.parametrize("reserve_shadow", [False, True])
@pytest.mark.parametrize("host_width, columns", [(800, 2), (460, 1), (365, 1)])
def test_picker_popover_preserves_flat_fill_plane_ratio_and_channel_width(
    qtbot, monkeypatch, host_width, columns, reserve_shadow
):
    picker = ColorPicker(
        "#060C0F",
        presentation="popover",
        show_alpha=True,
        professional=True,
        theme="dark",
        disable_animation=True,
    )
    standard = Input(variant="flat", theme="dark")
    host = _host(qtbot, picker, standard)
    host.resize(host_width, 530)
    host.move(host.screen().availableGeometry().topLeft() + QPoint(64, 64))
    # 让可用屏幕与宿主客户区重合，两种平台的阴影边距规则都能在本地检查。
    screen = QRect(host.mapToGlobal(QPoint()), host.size())
    monkeypatch.setattr(overlay_bounds, "screen_rect", lambda _widget: screen)
    monkeypatch.setattr(overlay_bounds, "system_confines_windows", lambda: reserve_shadow)
    picker.open()
    editor = picker._editor
    viewport = editor.scroll.viewport()
    qtbot.waitUntil(lambda: editor._body.width() == viewport.width())

    popup = picker._container
    ml, mt, mr, mb = popup.frame_margins()
    available = screen.adjusted(ml, mt, -mr, -mb) if reserve_shadow else screen
    assert available.contains(popup._body_global())
    assert min(available.width(), 560) <= editor.width() <= available.width()
    assert editor._group_columns == columns
    plane = editor._plane._drawing_rect()
    assert plane.width() / plane.height() == pytest.approx(1.5)
    surface = picker._container.current_bg_color()
    assert surface == QColor(get_content_background("dark"))
    assert editor._hex._wrapper.bg_color == standard._wrapper.bg_color
    assert editor._hex._wrapper.bg_color != surface
    assert editor._hex._wrapper.border_color.alpha() == 0

    cmyk = [editor._fields["cmyk", channel] for channel in range(4)]
    editor.scroll.ensureWidgetVisible(cmyk[-1])
    for field in cmyk:
        _edit(qtbot, field, "99.99")
        line = field.line_edit
        assert line.text() == "99.99"
        assert line.fontMetrics().horizontalAdvance(line.text()) < line.contentsRect().width()
        assert line.mapTo(viewport, line.rect().topRight()).x() < viewport.width()
        copy = field.findChild(Button)
        assert copy.mapTo(viewport, copy.rect().topRight()).x() < viewport.width()


def test_picker_copies_each_input_and_keeps_short_group_titles(qtbot, monkeypatch):
    picker = ColorPicker("#56F29D", show_alpha=True, professional=True, disable_animation=True)
    _host(qtbot, picker)
    picker.open()
    editor = picker._editor
    headings = [group.layout().itemAt(0).widget() for group, _ in editor._groups]
    assert [heading.text() for heading in headings] == ["HSB", "HSL", "Lab", "CMYK"]
    assert all(heading.font().bold() for heading in headings)
    assert editor._hex._outside_label.font().bold()
    assert not editor._fields["rgb", 0]._outside_label.font().bold()
    _choose(qtbot, editor, editor._formats, "argb")
    copied = []
    clipboard = SimpleNamespace(setText=copied.append)
    monkeypatch.setattr(QGuiApplication, "clipboard", staticmethod(lambda: clipboard))

    for field in (*editor._fields.values(), editor._hex):
        (button,) = (
            child
            for child in field.findChildren(Button)
            if child.accessibleName().startswith("复制 ")
        )
        editor.scroll.ensureWidgetVisible(field, 0, 4)
        qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
        assert copied[-1] == field.text()
        assert picker.is_open()

    assert len(copied) == len(editor._fields) + 1
    assert copied[-1] == "#FF56F29D"


@pytest.mark.parametrize("theme, disable_animation", [("dark", False), ("light", True)])
def test_picker_copy_button_timing_and_restarts(qtbot, monkeypatch, theme, disable_animation):
    picker = ColorPicker("#56F29D", theme=theme, disable_animation=disable_animation)
    _host(qtbot, picker)
    picker.open()
    field = picker._editor._fields["rgb", 0]
    button = field.findChild(Button)
    original = button.icon().pixmap(button.iconSize()).toImage()
    copied = []
    clipboard = SimpleNamespace(setText=copied.append)
    monkeypatch.setattr(QGuiApplication, "clipboard", staticmethod(lambda: clipboard))
    button.click()
    assert copied == ["86"]
    hold = button._hold_timer
    assert hold.interval() == 1000
    if disable_animation:
        assert button._feedback is None
    else:
        fade_in = button._feedback
        assert fade_in.duration() == 250
        assert not hold.isActive()
        fade_in.setCurrentTime(125)
        assert button._check_opacity == pytest.approx(0.5)
        fade_in.setCurrentTime(fade_in.duration())
    assert hold.isActive()
    assert button._check_opacity == 1
    check = button.icon().pixmap(button.iconSize()).toImage()
    fully_visible = max(
        (check.pixelColor(x, y) for x in range(check.width()) for y in range(check.height())),
        key=QColor.alpha,
    )
    assert fully_visible.alpha() > 0
    assert fully_visible.green() > max(fully_visible.red(), fully_visible.blue())
    # 手动派发单次计时器的到期信号，避免 CI 调度延迟跨过整段淡出。
    hold.stop()
    hold.timeout.emit()
    if not disable_animation:
        fade_out = button._feedback
        assert fade_out.duration() == 250
        fade_out.setCurrentTime(125)
        assert button._check_opacity == pytest.approx(0.5)
        button.click()
        assert copied == ["86", "86"]
        assert button._check_opacity == pytest.approx(0.5)
        fade_in = button._feedback
        assert fade_in is not fade_out
        fade_in.setCurrentTime(fade_in.duration())
        assert hold.isActive()
        assert button._check_opacity == 1
        hold.stop()
        hold.timeout.emit()
        fade_out = button._feedback
        fade_out.setCurrentTime(fade_out.duration())
    assert button._check_opacity == 0
    assert button.icon().pixmap(button.iconSize()).toImage() == original


@pytest.mark.parametrize("presentation", ["window", "popover"])
def test_picker_hex_is_available_without_alpha_and_fields_use_flat_md(qtbot, presentation):
    picker = ColorPicker("#56F29D", presentation=presentation, disable_animation=True)
    _host(qtbot, picker)
    picker.open()
    editor = picker._editor
    assert not editor._alpha.isVisible()
    assert [item.title() for item in editor._formats.items()] == [
        "#RRGGBB",
        "#RRGGBBAA",
        "#AARRGGBB",
    ]
    for field in (editor._hex, *editor._fields.values()):
        assert field._variant == "flat"
        assert field._radius == "md"
    _choose(qtbot, editor, editor._formats, "rgba")
    assert editor._hex.text() == "#56F29DFF"
    _edit(qtbot, editor._hex, "#AABBCC55")
    assert editor._hex.text() == "#AABBCCFF"
    _choose(qtbot, editor, editor._formats, "argb")
    assert editor._hex.text() == "#FFAABBCC"
    _choose(qtbot, editor, editor._formats, "rgb")
    assert editor._hex.text() == "#AABBCC"
    assert picker.is_open()


def test_picker_number_input_clamps_on_enter_and_focus_loss(qtbot):
    picker = ColorPicker(
        presentation="window", show_alpha=True, professional=True, disable_animation=True
    )
    _host(qtbot, picker)
    picker.open()
    editor = picker._editor
    assert all(isinstance(field, NumberInput) for field in editor._fields.values())
    red = editor._fields["rgb", 0]
    _edit(qtbot, red, "999")
    assert red.text() == "255"
    assert editor.color().red() == 255
    red.line_edit.selectAll()
    qtbot.keyClicks(red.line_edit, "-20")
    QApplication.sendEvent(red.line_edit, QFocusEvent(QEvent.Type.FocusOut))
    assert red.text() == "0"
    assert editor.color().red() == 0
    alpha = editor._fields["rgb", 3]
    _edit(qtbot, alpha, "-1")
    assert alpha.text() == "0"
    assert editor.color().alpha() == 0
    lab = editor._fields["lab", 1]
    _edit(qtbot, lab, "-400")
    assert lab.text() == "-128"
    _edit(qtbot, lab, "错误")
    assert editor._status.isVisible()
    assert lab.text() == "错误"


def test_picker_hex_keeps_prefix_and_uppercases_during_typing(qtbot):
    picker = ColorPicker(show_alpha=True, disable_animation=True)
    _host(qtbot, picker)
    picker.open()
    editor = picker._editor
    line = editor._hex.line_edit
    assert line.inputMask() == editor._fields["rgb", 0].line_edit.inputMask() == ""
    line.setCursorPosition(1)
    qtbot.keyClick(line, Qt.Key.Key_Backspace)
    line.setCursorPosition(0)
    qtbot.keyClick(line, Qt.Key.Key_Delete)
    assert line.text() == "#006FEE"
    line.selectAll()
    qtbot.keyClick(line, Qt.Key.Key_Backspace)
    assert line.text() == "#"
    qtbot.keyClicks(line, "af9be1c7")
    assert line.text() == "#AF9BE1"
    assert editor.color().name() == "#006fee"
    qtbot.keyClick(line, Qt.Key.Key_Return)
    assert editor.color().name() == "#af9be1"
    _choose(qtbot, editor, editor._formats, "rgba")
    line.selectAll()
    qtbot.keyClicks(line, "01abcde8")
    assert line.text() == "#01ABCDE8"
    qtbot.keyClick(line, Qt.Key.Key_Return)
    assert editor.color().getRgb() == (1, 171, 205, 232)


def test_picker_all_nine_plane_options_keep_draft_until_axis_or_plane_changes(qtbot):
    original = QColor("#56F29D")
    original.setAlpha(125)
    picker = ColorPicker(
        original, presentation="window", show_alpha=True, professional=True, disable_animation=True
    )
    _host(qtbot, picker)
    picker.open()
    editor = picker._editor
    assert editor._brightness._color == editor._alpha._color == editor._mode._color == "default"
    modes = editor._plane_modes
    trigger = modes.trigger_widget()
    assert trigger._variant == "flat"
    assert trigger._icon_src == "icon-park-outline:setting-config"
    assert not trigger.icon().isNull()
    previews = []
    picker.preview_changed.connect(previews.append)
    for key, title, limits in [
        ("hsb-b", "色相与饱和度", (0, 100)),
        ("hsb-h", "饱和度与明度", (0, 360)),
        ("hsb-s", "色相与明度", (0, 100)),
        ("lab-l", "a* 与 b*", (0, 100)),
        ("lab-a", "b* 与 L*", (-128, 127)),
        ("lab-b", "a* 与 L*", (-128, 127)),
        ("rgb-r", "蓝与绿", (0, 255)),
        ("rgb-g", "蓝与红", (0, 255)),
        ("rgb-b", "红与绿", (0, 255)),
    ]:
        assert modes.item_by_key(key).title() == title
        _choose(qtbot, editor, modes, key)
        assert editor._plane.accessibleName() == title
        assert (editor._brightness._min, editor._brightness._max) == limits
        assert editor._plane.grab().size().width() > 0
        assert editor.color() == original
    assert not previews
    qtbot.keyClick(editor._brightness, Qt.Key.Key_Right)
    assert editor.color().getRgb() == (86, 242, 158, 125)
    qtbot.keyClick(editor._plane, Qt.Key.Key_Right)
    assert editor.color().getRgb() == (87, 242, 158, 125)
    picker.set_professional(False)
    assert not modes.isVisible()
    assert editor._plane.accessibleName() == "色相与饱和度"
    picker.set_professional(True)
    assert editor._plane.accessibleName() == "红与绿"
    assert len(previews) == 2


def test_picker_scroll_body_follows_window_theme_and_track_thickness(qtbot):
    picker = ColorPicker(
        presentation="window",
        show_alpha=True,
        professional=True,
        slider_track_thickness=16,
        theme="dark",
        disable_animation=True,
    )
    _host(qtbot, picker)
    picker.open()
    editor = picker._editor
    for theme in ("dark", "light"):
        picker.set_theme(theme)
        viewport = editor.scroll.viewport()
        pixmap = picker._container.grab()
        sample = viewport.mapTo(picker._container, QPoint(viewport.width() // 2, 6))
        dpr = pixmap.devicePixelRatio()
        color = pixmap.toImage().pixelColor(round(sample.x() * dpr), round(sample.y() * dpr))
        assert color == QColor(get_background(theme))
    assert editor._brightness._track_geom_q().height() == 16
    assert editor._alpha._track_geom_q().height() == 16
    editor._brightness.set_track_colors(())
    assert editor._brightness._track_geom_q().height() == 12


def test_picker_ignores_clicks_in_a_nested_context_menu(qtbot):
    picker = ColorPicker(presentation="popover", disable_animation=True)
    host = _host(qtbot, picker)
    host.move(host.screen().availableGeometry().topLeft() + QPoint(48, 48))
    picker.open()
    body = picker._container._body_global()
    source = picker._editor._hex.line_edit
    row = ContextMenuItem("复制", key="copy")
    menu = ContextMenu(items=[row], max_width=120, disable_animation=True, parent=source)
    menu.popup(body.topRight() + QPoint(12, 50), source=source)
    assert menu.is_open()
    assert not body.contains(row.mapToGlobal(row.rect().center()))
    with qtbot.waitSignal(menu.action):
        qtbot.mouseClick(row, Qt.MouseButton.LeftButton)
    assert picker.is_open()


def test_color_models_use_d50_and_report_clipping():
    assert color_channels(QColor("red"), "lab", 0) == pytest.approx((54.29, 80.81, 69.89), abs=0.03)
    gray, clipped = color_from_channels("lab", (50, 0, 0), 1)
    assert not clipped
    assert gray.name() == "#777777"
    _, clipped = color_from_channels("lab", (50, -128, 0), 1)
    assert clipped
    blue, _ = color_from_channels("hsl", (240, 100, 50), 0.5)
    assert blue.getRgb() == (0, 0, 255, 128)
    mixed, _ = color_from_channels("cmyk", (50, 0, 0, 20), 1)
    assert mixed.name() == "#66cccc"


@pytest.mark.parametrize("checkerboard", [False, True])
def test_dark_gradient_sliders_have_a_subtle_track_outline(qtbot, checkerboard):
    slider = Slider(value=100, size="md", theme="dark", disable_animation=True)
    slider.set_track_colors(("#000000", "#000000"), checkerboard=checkerboard)
    _host(qtbot, slider)
    canvas = slider._canvas
    track = slider._track_geom_q()
    pixmap = canvas.grab()
    image = pixmap.toImage()
    dpr = pixmap.devicePixelRatio()
    x = round((track.left() + track.width() / 4) * dpr)
    edge = image.pixelColor(x, round(track.top() * dpr))
    center = image.pixelColor(x, round(track.center().y() * dpr))
    assert 45 < edge.lightness() < 100
    assert center.lightness() < 30


def test_demo_syncs_the_three_independent_entries(qtbot, monkeypatch):
    source = Path(__file__).resolve().parents[2] / "examples" / "color_picker" / "demo.py"
    spec = spec_from_file_location("color_picker_demo", source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    demo = module.ColorDemo(disable_animation=True)
    qtbot.addWidget(demo)
    demo.show()
    assert demo.palette.trigger_widget() is None
    assert demo.screen_picker.trigger_widget() is None
    demo.palette_trigger.click()
    assert demo.palette.is_open()
    assert demo.palette._popover._near is demo.palette_trigger
    swatch = demo.palette._rows[0][3]
    swatch.click()
    assert demo.picker.value() == demo.screen_picker.value() == swatch.color
    assert demo.default_screen_picker.value() == swatch.color
    monkeypatch.setattr(screen_module, "_capture_desktop", list)
    monkeypatch.setattr(screen_module, "_live_screens", list)
    with qtbot.waitSignal(demo.screen_picker.failed):
        demo.screen_trigger.click()
    with qtbot.waitSignal(demo.default_screen_picker.failed):
        demo.default_screen_picker.trigger_widget().click()
    demo.window_picker.trigger_widget().click()
    assert demo.window_picker.is_open()
    demo.window_picker.close()
    demo.background_trigger.click()
    assert demo.background_picker.is_open()
    assert isinstance(demo.background_picker._container, Window)
    _edit(qtbot, demo.background_picker._editor._hex, "#F0EFEA")
    assert "#f0efea" in demo.preview.styleSheet().lower()
    assert demo.window_picker.value() == QColor("#F4F4F5")
    demo.background_picker._editor._confirm()
    assert demo.window_picker.value() == demo.background_picker.value() == QColor("#F0EFEA")
    assert "#FFF0EFEA" in demo.info.text()
    demo.picker.trigger_widget().click()
    assert demo.picker.is_open()
    assert isinstance(demo.picker._container, Popover)
