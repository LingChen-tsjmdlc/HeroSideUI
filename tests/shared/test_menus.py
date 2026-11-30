"""验证共享菜单尺寸计算与下拉菜单的实际消费。"""

from PySide6.QtWidgets import QLabel

from hero_side_ui import Dropdown
from hero_side_ui._shared.menus import content_height, frame_radius, height_cap, menu_min_width


def test_menu_limits():
    assert height_cap(None, None) == 0
    assert height_cap(400, 80) == 80
    assert content_height(45, height_cap(400, 80)) == 45
    assert content_height(450, height_cap(400, 80)) == 80
    assert frame_radius("full") == "lg"
    assert menu_min_width("md", 250) == 250


def test_dropdown_measures_visible_header_and_footer(qtbot):
    top, bottom = QLabel("Header"), QLabel("Footer")
    top.setFixedHeight(33)
    bottom.setFixedHeight(27)
    menu = Dropdown(items=[("copy", "Copy")], top_content=top, bottom_content=bottom)
    qtbot.addWidget(menu)
    full = menu.menu().visible_content_height()
    assert menu._visible_menu_height() == full
    top.hide()
    bottom.hide()
    assert full - menu.menu().visible_content_height() == 33 + 27 + 2 * 4
