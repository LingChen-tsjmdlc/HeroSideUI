"""提供右键菜单行为测试共用的夹具与弹出辅助。"""

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication, QWidget
from shiboken6 import delete, isValid

from hero_side_ui import ContextMenu
from tests._waits import LIMIT_MS, flush


@pytest.fixture
def host(qtbot):
    """创建可见的菜单测试宿主。

    Args:
        qtbot: pytest-qt 交互夹具。

    Returns:
        已显示并由夹具清理的宿主控件。
    """
    widget = QWidget()
    widget.setGeometry(80, 80, 900, 650)
    qtbot.addWidget(widget)
    widget.show()
    qtbot.waitExposed(widget)
    return widget


@pytest.fixture
def make_menu(qtbot):
    """提供自动清理菜单的构造夹具。

    Args:
        qtbot: pytest-qt 交互夹具。

    Yields:
        登记所创建菜单并在测试结束后释放的构造函数。
    """
    menus = []

    def make(*args, **kwargs):
        """构造菜单并登记到当前测试。

        Args:
            *args: 菜单构造的位置参数。
            **kwargs: 菜单构造的关键字参数。

        Returns:
            新创建的菜单控制器。
        """
        menu = ContextMenu(*args, **kwargs)
        menus.append(menu)
        return menu

    yield make
    for menu in menus:
        if isValid(menu):
            menu.close()
            delete(menu)
    flush(qtbot)


def show_menu(menu, host, pos=None):
    """在宿主内指定位置弹出菜单并处理事件。

    Args:
        menu: 待弹出的菜单。
        host: 本次会话借用的来源控件。
        pos: 宿主内的局部坐标；None 表示使用默认位置。

    Returns:
        已展开的根菜单窗口。
    """
    pos = QPoint(100, 100) if pos is None else pos
    menu.popup(host.mapToGlobal(pos), source=host)
    window = menu._chain.stack[0]
    QApplication.processEvents()
    return window


def click_visible_item(qtbot, menu, key):
    """在菜单项与视口的交集内发送点击。

    Args:
        qtbot: Qt 交互夹具。
        menu: 当前显示的菜单控制器。
        key: 目标菜单项键。
    """
    item = menu.item_by_key(key)
    layer = menu._chain.window_for(item)
    assert layer is not None and item.isVisible(), key
    qtbot.waitExposed(layer, timeout=LIMIT_MS)
    visible = layer.row_rect(item)
    assert visible.isValid(), key
    point = layer.mapFromGlobal(visible.center())
    qtbot.mouseClick(layer.windowHandle(), Qt.MouseButton.LeftButton, pos=point)
