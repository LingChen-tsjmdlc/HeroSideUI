"""Calendar 渲染层测试（P2：Calendar 单选组件）。

构造/参数遍历/信号/API，走 pytest-qt。纯日期逻辑见 test_calendar_logic.py。
"""

import pytest
from PySide6.QtCore import Qt

from hero_side_ui import Calendar
from hero_side_ui.components.calendar import CalendarDate


def _make(qtbot, **kwargs) -> Calendar:
    c = Calendar(**kwargs)
    qtbot.addWidget(c)
    return c


def test_construct_default(qtbot):
    c = _make(qtbot)
    assert c.value() is None


def test_construct_all_colors(qtbot):
    for color in ("foreground", "primary", "secondary", "success", "warning", "danger"):
        c = _make(qtbot, color=color)
        assert c is not None


def test_invalid_color_falls_back(qtbot):
    c = _make(qtbot, color="nope")
    assert c._color == "primary"


def test_preset_value(qtbot):
    v = CalendarDate(2026, 7, 15)
    c = _make(qtbot, value=v)
    assert c.value().is_same_day(v)


def test_change_signal_on_select(qtbot):
    c = _make(qtbot)
    received = []
    c.change.connect(received.append)
    c._on_date_clicked(CalendarDate(2026, 7, 10))
    assert len(received) == 1
    assert received[0].is_same_day(CalendarDate(2026, 7, 10))
    assert c.value().is_same_day(CalendarDate(2026, 7, 10))


def test_reused_cell_click_emits_current_month_date(qtbot):
    """验证翻月后真实日期按钮发出重新绑定的日期。"""
    calendar = _make(qtbot, value=CalendarDate(2026, 7, 15), disable_animation=True)
    calendar._on_next()
    date = CalendarDate(2026, 8, 10)
    cell = next(cell for row in calendar._months[0]._cells for cell in row if cell.date == date)
    with qtbot.waitSignal(calendar.change) as received:
        cell.click()
    assert received.args == [date]


def test_sixth_week_is_added_on_paging_and_reused(qtbot):
    """翻页按月显示第六周，并在切回较长的月份时复用。"""
    calendar = _make(
        qtbot, value=CalendarDate(2026, 7, 15), first_day_of_week="sun", disable_animation=True
    )
    month = calendar._months[0]
    viewport_size = calendar._viewport.size()
    assert len(month._cells) == 5

    calendar._on_next()
    sixth_week = month._cells[5]
    assert sixth_week[0].date == CalendarDate(2026, 8, 30)
    assert not sixth_week[0].isHidden()

    calendar._on_next()
    assert all(cell.isHidden() for cell in sixth_week)
    calendar._on_prev()
    assert month._cells[5] is sixth_week
    assert not sixth_week[0].isHidden()
    assert calendar._viewport.size() == viewport_size


def test_day_buttons_mirror_and_keep_selection_after_paging(qtbot):
    """显示后切换布局方向，新出现的第六周也能用真实按钮选中。"""
    calendar = _make(qtbot, value=CalendarDate(2026, 7, 10), disable_animation=True)
    calendar.show()
    month = calendar._months[0]
    old_right = month._cells[0][-1].x()

    calendar.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    assert month._cells[0][0].x() == old_right
    calendar._on_next()
    button = month._cells[5][0]
    assert button.x() == old_right
    assert button.isVisible()
    button.setFocus()
    with qtbot.waitSignal(calendar.change) as received:
        qtbot.keyClick(button, Qt.Key.Key_Space)
    assert received.args == [CalendarDate(2026, 8, 30)]


def test_paging_changes_title(qtbot):
    c = _make(qtbot, value=CalendarDate(2026, 7, 15))
    before = c._header._titles[0].text()
    c._on_next()
    after = c._header._titles[0].text()
    assert before != after


def test_readonly_blocks_select(qtbot):
    c = _make(qtbot, value=CalendarDate(2026, 7, 15), is_readonly=True)
    c._on_date_clicked(CalendarDate(2026, 7, 20))
    assert c.value().is_same_day(CalendarDate(2026, 7, 15))  # 未变


def test_set_color_runtime(qtbot):
    c = _make(qtbot)
    c.set_color("danger")
    assert c._color == "danger"


def test_theme_switch(qtbot):
    c = _make(qtbot, theme="light")
    c.set_theme("dark")
    assert c._theme == "dark"


def test_first_day_of_week(qtbot):
    c = _make(qtbot, first_day_of_week="mon", weekday_style="short")
    labels = [lbl.text() for lbl in c._weekday_bar._labels[:7]]
    assert labels[0] == "Mon"


def test_min_max_disables_paging(qtbot):
    v = CalendarDate(2026, 7, 15)
    c = _make(qtbot, value=v, min_value=v.first_of_month(), max_value=v.last_of_month())
    assert not c._header._prev_btn.isEnabled()
    assert not c._header._next_btn.isEnabled()


def test_visible_months_multi(qtbot):
    c = _make(qtbot, visible_months=3)
    assert len(c._months) == 3
    assert len(c._header._titles) == 3


def test_visible_months_clamped(qtbot):
    c = _make(qtbot, visible_months=5)
    assert len(c._months) == 3  # clamp 到 3


def test_multi_month_titles(qtbot):
    c = _make(qtbot, value=CalendarDate(2026, 7, 1), visible_months=2)
    titles = [t.text() for t in c._header._titles]
    assert titles[0] != titles[1]  # 两个月标题不同


def test_disable_animation_pages(qtbot):
    c = _make(qtbot, value=CalendarDate(2026, 7, 15), disable_animation=True)
    before = c._header._titles[0].text()
    c._on_next()
    assert c._header._titles[0].text() != before


# ---- P4 月/年选择器 ----


def test_pickers_off_by_default(qtbot):
    c = _make(qtbot)
    assert c._show_pickers is False
    assert c._picker is None


def test_pickers_enabled(qtbot):
    c = _make(qtbot, show_month_and_year_pickers=True)
    assert c._show_pickers is True
    assert c._picker is not None


def test_pickers_disabled_when_multi_month(qtbot):
    c = _make(qtbot, show_month_and_year_pickers=True, visible_months=2)
    assert c._show_pickers is False  # 仅单月生效


def test_header_expand_toggle_and_signal(qtbot):
    c = _make(qtbot, show_month_and_year_pickers=True, value=CalendarDate(2026, 7, 15))
    received = []
    c.header_expanded_change.connect(received.append)
    assert c.is_header_expanded() is False
    c.set_header_expanded(True)
    assert c.is_header_expanded() is True
    assert received == [True]
    c.set_header_expanded(False)
    assert c.is_header_expanded() is False
    assert received == [True, False]


def test_default_expanded(qtbot):
    c = _make(qtbot, show_month_and_year_pickers=True, is_header_default_expanded=True)
    assert c.is_header_expanded() is True


def test_picker_month_change_updates_focus(qtbot):
    c = _make(qtbot, show_month_and_year_pickers=True, value=CalendarDate(2026, 7, 15))
    c._on_picker_month(10)
    assert c._state.focused_date.month == 10


def test_picker_year_change_updates_focus(qtbot):
    c = _make(qtbot, show_month_and_year_pickers=True, value=CalendarDate(2026, 7, 15))
    c._on_picker_year(2030)
    assert c._state.focused_date.year == 2030


# ---- P6 invalid / error / focus ----


def test_invalid_shows_error_message(qtbot):
    c = _make(qtbot, value=CalendarDate(2026, 7, 15), is_invalid=True, error_message="bad date")
    assert c._error_label.text() == "bad date"
    assert c.is_invalid() is True


def test_error_label_hidden_when_valid(qtbot):
    c = _make(qtbot, value=CalendarDate(2026, 7, 15))
    assert c.is_invalid() is False
    assert c._error_label is None


def test_set_invalid_runtime(qtbot):
    c = _make(qtbot, value=CalendarDate(2026, 7, 15))
    c.set_invalid(True, "选到休息日了")
    assert c.is_invalid() is True
    assert c._error_label.text() == "选到休息日了"
    c.set_invalid(False)
    assert c.is_invalid() is False
    assert c._error_label.isHidden()


def test_focus_change_signal_on_paging(qtbot):
    c = _make(qtbot, value=CalendarDate(2026, 7, 15))
    received = []
    c.focus_change.connect(received.append)
    c._on_next()
    assert len(received) >= 1
