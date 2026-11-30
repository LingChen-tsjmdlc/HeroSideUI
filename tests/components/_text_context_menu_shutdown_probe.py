"""在独立进程中验证文本菜单示例的原生关闭。"""

import ctypes
import os
import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QTimer, qInstallMessageHandler
from PySide6.QtGui import QContextMenuEvent
from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from examples.context_menu.demo_text import TextMenuDemo

from hero_side_ui import ContextMenuProvider, HeroSideUIProvider


def write_message(kind, context, message):
    """同步保留 Qt 析构期间的诊断消息。

    Args:
        kind: Qt 消息类型。
        context: 消息来源上下文。
        message: 诊断文案。
    """
    os.write(2, (message + "\n").encode("utf-8", errors="replace"))


def main():
    """验证示例交互后经系统关闭路径退出。"""
    qInstallMessageHandler(write_message)
    app = QApplication([])
    print("text-menu-app-created", flush=True)
    HeroSideUIProvider.setup(app, filter_libpng_warnings=False)
    print("text-menu-provider-ready", flush=True)
    window = TextMenuDemo()
    print("text-menu-demo-created", flush=True)
    window.show()
    print("text-menu-demo-shown", flush=True)
    watchdog = QTimer(app)
    watchdog.setSingleShot(True)
    watchdog.timeout.connect(lambda: app.exit(70))
    watchdog.start(15000)

    def exercise():
        """操作示例策略、动态控件与自动菜单。"""
        window._set_policy("disabled")
        assert ContextMenuProvider.policy(window.policy_field.line_edit) == "disabled"
        window._set_policy("auto")
        window._toggle_custom()
        window._toggle_custom()
        window._add_input()
        editor = window.policy_field.line_edit
        point = QPoint(8, 8)
        app.sendEvent(
            editor,
            QContextMenuEvent(QContextMenuEvent.Reason.Mouse, point, editor.mapToGlobal(point)),
        )
        menu = ContextMenuProvider._instance._renderer.menu
        assert menu.is_open()
        if sys.argv[1] == "cached":
            menu.close()
        print("text-menu-demo-exercised", flush=True)
        QTimer.singleShot(0, close_window)

    def close_window():
        """保留 Windows 的实际 WM_CLOSE 处理路径。"""
        if app.platformName() == "windows":
            post = ctypes.windll.user32.PostMessageW
            post.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
            post.restype = ctypes.c_int
            assert post(int(window.winId()), 0x0010, 0, 0)
        else:
            window.close()

    QTimer.singleShot(0, exercise)
    result = app.exec()
    assert not ContextMenuProvider._instance._enabled
    raise SystemExit(result)


if __name__ == "__main__":
    main()
