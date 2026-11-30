"""验证菜单过渡、输入释放与动画中断后的窗口清理。"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from shiboken6 import delete, isValid

from hero_side_ui import HeroSideUIProvider, Select
from tests._waits import flush, until
from tests.components._context_menu_fixtures import host as host
from tests.components._context_menu_fixtures import make_menu as make_menu
from tests.components._context_menu_fixtures import show_menu


def test_default_window_fades_in_and_out(make_menu, host, qtbot):
    menu = make_menu(items=["A"])
    window = show_menu(menu, host)
    until(qtbot, lambda: 0 < window._fade_value < 1)
    until(qtbot, lambda: window._fade_value == 1)
    events = []
    menu.closed.connect(lambda: events.append("closed"))
    menu.close()
    assert not menu.is_open() and window.isVisible() and events == ["closed"]
    until(qtbot, lambda: 0 < window._fade_value < 1)
    until(qtbot, window.isHidden)
    assert window._fade_value == 0 and events == ["closed"]


def test_disable_animation_is_immediate(make_menu, host):
    menu = make_menu(items=["A"], disable_animation=True)
    window = show_menu(menu, host)
    assert window._fade_value == 1 and window._fade_runner is None
    menu.close()
    assert window.isHidden() and window._fade_runner is None


def test_reopen_cancels_stale_fade_out(make_menu, host, qtbot):
    menu = make_menu(items=["A"])
    window = show_menu(menu, host)
    until(qtbot, lambda: window._fade_value == 1)
    menu.close()
    until(qtbot, lambda: 0 < window._fade_value < 1)
    show_menu(menu, host)
    until(qtbot, lambda: window._fade_value == 1)
    assert menu.is_open() and window.isVisible() and not window._closing


def test_deletion_during_fade_disposes_windows_immediately(make_menu, host, qtbot):
    menu = make_menu(items=["A"])
    window = show_menu(menu, host)
    until(qtbot, lambda: window._fade_value == 1)
    menu.close()
    delete(menu)
    flush(qtbot)
    assert not isValid(window)


def test_submenu_fades_without_repeating_session_signals(make_menu, host, qtbot):
    menu = make_menu(items=[dict(content="More", children=["Child"])])
    opened, closed = [], []
    menu.opened.connect(lambda: opened.append(True))
    menu.closed.connect(lambda: closed.append(True))
    show_menu(menu, host)
    menu._chain.open_child(menu.item_by_key("More"))
    child = menu._chain.stack[-1]
    until(qtbot, lambda: child._fade_value == 1)
    menu._chain.close_last()
    assert menu.is_open() and opened == [True] and closed == []
    until(qtbot, child.isHidden)


def test_provider_teardown_stops_an_existing_fade_out(make_menu, host, qtbot):
    menu = make_menu(items=["A"])
    window = show_menu(menu, host)
    until(qtbot, lambda: window._fade_value == 1)
    menu.close()
    HeroSideUIProvider.teardown()
    assert window.isHidden() and window._fade_runner is None
    show_menu(menu, host)
    until(qtbot, lambda: window._fade_value == 1)
    assert menu.is_open()


def test_own_select_popup_receives_escape_before_the_menu(make_menu, host, qtbot):
    select = Select(items=[("a", "A"), ("b", "B")], disable_animation=True)
    select.setFixedWidth(180)
    menu = make_menu(items=[dict(key="select", content=select)])
    show_menu(menu, host)
    select.open()
    assert select.is_open() and menu.is_open()
    qtbot.keyClick(QApplication.focusWidget(), Qt.Key.Key_Escape)
    until(qtbot, lambda: not select.is_open())
    assert menu.is_open()
