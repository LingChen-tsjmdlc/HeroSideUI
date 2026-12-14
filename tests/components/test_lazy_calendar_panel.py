"""日期选择器的延迟构建与预热测试。"""

import pytest

from hero_side_ui import DatePicker, DateRangePicker
from hero_side_ui.components.calendar import CalendarDate
from hero_side_ui.components.date_input import DateTimeValue


def _dt(day):
    """构造指定日的测试日期值。

    Args:
        day: 测试日期的日号。

    Returns:
        测试日期值。
    """
    return DateTimeValue.from_date(CalendarDate(2026, 12, day), has_time=False)


@pytest.fixture(params=[DatePicker, DateRangePicker])
def cls(request):
    """提供当前参数化的日期选择器。

    Returns:
        当前日期选择器类。
    """
    return request.param


class TestClosedPickerIsLight:
    """检查闭合态的面板构建时机。"""

    def test_construct_does_not_build_panel(self, qtbot, cls):
        """验证构造时不会创建面板。"""
        w = cls(label="x", disable_animation=True)
        qtbot.addWidget(w)
        assert w._panel_built is False

    def test_closed_apis_keep_panel_unbuilt(self, qtbot, cls):
        """验证闭合态操作不会创建面板。"""
        w = cls(label="x", disable_animation=True)
        qtbot.addWidget(w)
        w.close_calendar()
        assert w.is_calendar_open() is False
        w.set_is_disabled(True)
        w.set_is_disabled(False)
        if cls is DatePicker:
            w.set_value(_dt(5))
        else:
            w.set_range_value((_dt(5), _dt(9)))
        w.clear()
        assert w._panel_built is False

    def test_open_builds_once_and_reopen_reuses(self, qtbot, cls):
        """验证首次打开创建面板，重开复用。"""
        w = cls(label="x", disable_animation=True)
        qtbot.addWidget(w)
        w.open_calendar()
        built = w._panel_parts
        assert w.is_calendar_open() is True
        w.close_calendar()
        assert w.is_calendar_open() is False
        w.open_calendar()
        assert w._panel_parts is built

    def test_calendar_widget_access_materializes(self, qtbot, cls):
        """验证访问日历属性时创建面板。"""
        w = cls(label="x", disable_animation=True)
        qtbot.addWidget(w)
        assert w.calendar_widget is w.calendar_widget
        assert w._panel_built is True

    def test_disabled_blocks_open(self, qtbot, cls):
        """验证禁用时不能打开日历。"""
        w = cls(label="x", is_disabled=True)
        qtbot.addWidget(w)
        w.open_calendar()
        assert w.is_calendar_open() is False


class TestValueReachesCalendarOnMaterialize:
    """检查日历面板与输入值同步。"""

    def test_single_value_set_while_closed(self, qtbot):
        """验证闭合时设置的日期能同步到面板。"""
        dp = DatePicker(label="x")
        qtbot.addWidget(dp)
        dp.set_value(_dt(8))
        assert dp.calendar_widget.value() == CalendarDate(2026, 12, 8)

    def test_initial_value_reaches_calendar(self, qtbot):
        """验证初始日期传入日历面板。"""
        dp = DatePicker(label="x", value=_dt(3))
        qtbot.addWidget(dp)
        assert dp.calendar_widget.value() == CalendarDate(2026, 12, 3)

    def test_range_set_while_closed(self, qtbot):
        """验证闭合时设置的范围能同步到面板。"""
        rp = DateRangePicker(label="x")
        qtbot.addWidget(rp)
        rp.set_range_value((_dt(5), _dt(9)))
        assert rp.calendar_widget.value() == (CalendarDate(2026, 12, 5), CalendarDate(2026, 12, 9))

    def test_calendar_pick_writes_back_after_materialize(self, qtbot):
        """验证首次建成面板后能回写选中日期。"""
        dp = DatePicker(label="x")
        qtbot.addWidget(dp)
        got = []
        dp.value_changed.connect(got.append)
        dp.calendar_widget.set_value(CalendarDate(2026, 12, 20))
        dp._on_calendar_change(CalendarDate(2026, 12, 20))
        assert got and dp.value().date == CalendarDate(2026, 12, 20)


class TestPrewarm:
    """检查面板预热的调度条件。"""

    def test_shown_picker_prewarms_when_idle(self, qtbot, cls):
        """验证已显示组件在空闲时创建面板。"""
        w = cls(label="x", disable_animation=True)
        qtbot.addWidget(w)
        w.show()
        qtbot.waitUntil(lambda: w._panel_built, timeout=3000)

    def test_hidden_picker_is_not_prewarmed(self, qtbot, cls):
        """验证未显示的组件不预热。"""
        w = cls(label="x", disable_animation=True)
        qtbot.addWidget(w)
        qtbot.wait(700)
        assert w._panel_built is False

    def test_many_pickers_do_not_all_prewarm(self, qtbot):
        """验证大量组件同时显示时限制预热队列。"""
        from hero_side_ui._shared import idle_prewarm

        pickers = [DatePicker(label=str(i), disable_animation=True) for i in range(20)]
        for p in pickers:
            qtbot.addWidget(p)
            p.show()
        assert idle_prewarm.queue_length() <= idle_prewarm.PREWARM_LIMIT
