"""在真实事件循环中验证按钮组示例的原生退出。"""

import runpy
import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from hero_side_ui import HeroSideUIProvider, Select
from hero_side_ui._shared.overlays.bounds import popup_area


def main():
    """创建阴影、动态成员与浮层后关闭示例。"""
    app = QApplication([])
    app.setStyle("Fusion")
    HeroSideUIProvider.setup(app, theme="light")
    demo_class = runpy.run_path("examples/button_group/demo.py", run_name="button_group_demo")[
        "ButtonGroupDemo"
    ]
    window = demo_class()
    window.show()

    def finish():
        """关闭菜单并结束应用事件循环。"""
        window.publish_menu.close()
        window.close()
        app.quit()

    def verify_bounds():
        """确认原生菜单完整位于宿主内，再执行退出清理。"""
        try:
            menu = window.publish_menu
            assert popup_area(menu.trigger_widget()).contains(menu._popover._body_global())
        finally:
            finish()

    def open_menu():
        """在滚动布局稳定后打开靠近窗口边缘的菜单。"""
        window.publish_menu.open()
        QTimer.singleShot(0, verify_bounds)

    def exercise():
        """建立待清理的阴影、波纹与下拉窗口。"""
        for choice, value in zip(
            window.findChildren(Select), ("secondary", "shadow", "lg", "full"), strict=True
        ):
            choice.set_selected_key(value)
        window._take_last()
        window._put_back()
        QTest.mousePress(window.preview.buttons()[0], Qt.MouseButton.LeftButton)
        window.scroll.ensureWidgetVisible(window.publish_menu)
        QTimer.singleShot(0, open_menu)

    QTimer.singleShot(0, exercise)
    result = app.exec()
    HeroSideUIProvider.teardown()
    print("按钮组示例已正常退出")
    return result


if __name__ == "__main__":
    sys.exit(main())
