"""通过实际示例入口验证 Windows 原生窗口关闭。"""

import ctypes
import os
import runpy
import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QTimer, qInstallMessageHandler
from PySide6.QtWidgets import QApplication, QMainWindow

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def install_diagnostics(path):
    # 同步记录 Qt 消息，并保留继承的标准错误输出。
    # 诊断描述符保留到进程退出，覆盖 Qt 的析构阶段。
    """同步记录 Qt 消息并保留标准错误输出。

    Args:
        path: 诊断日志的目标路径。
    """
    diagnostic = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC)
    terminal = os.dup(2)

    def message_handler(_kind, _context, message, write=os.write):
        """将 Qt 消息同步写入诊断文件和标准错误。"""
        data = (message + "\n").encode("utf-8", errors="replace")
        write(diagnostic, data)
        write(terminal, data)

    qInstallMessageHandler(message_handler)


def main():
    """启动实际示例并注入原生关闭操作。

    Raises:
        SystemExit: 实际示例入口通过退出码结束运行。
    """
    mode, diagnostic_path = sys.argv[1:]
    install_diagnostics(diagnostic_path)
    post_message = ctypes.windll.user32.PostMessageW
    post_message.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    post_message.restype = ctypes.c_int
    original_show = QMainWindow.show

    def show_demo(window):
        """显示目标示例并安排菜单交互序列。

        Args:
            window: 调用显示方法的主窗口。
        """
        original_show(window)
        if type(window).__name__ != "ContextMenuDemo":
            return
        app = QApplication.instance()
        watchdog = QTimer(app)
        watchdog.setSingleShot(True)
        watchdog.timeout.connect(lambda: app.exit(70))
        watchdog.start(25000)
        menus = iter(window.menus)

        def native_close():
            """按场景保留活动菜单并发送原生关闭消息。"""
            if mode == "active":
                selected = next(menu for menu in window.menus if menu.item_by_key("rulers"))
                selected.popup(window.mapToGlobal(QPoint(350, 200)), source=window)
                selected._activate("rulers")
                assert selected.is_open()
            elif mode == "active-horizontal":
                selected = next(menu for menu in window.menus if menu.item_by_key("text-color"))
                selected.popup(window.mapToGlobal(QPoint(350, 200)), source=window)
                for key in ("text-color", "color-families"):
                    selected._chain.open_child(selected.item_by_key(key), keyboard=False)
                assert len(selected._chain.stack) == 3
            # 发送原生关闭消息，覆盖标题栏关闭窗口的路径。
            print(f"native-close-requested:{mode}", flush=True)
            assert post_message(int(window.winId()), 0x0010, 0, 0)

        def next_menu():
            """逐个展开示例菜单及其嵌套子菜单。"""
            menu = next(menus, None)
            if menu is None:
                native_close()
                return
            if menu.is_disabled():
                QTimer.singleShot(0, next_menu)
                return
            menu.popup(window.mapToGlobal(QPoint(350, 200)), source=window)
            for _ in range(8):
                branch = next(
                    (row for row in menu._chain.stack[-1].view.items() if row.children()), None
                )
                if branch is None:
                    break
                menu._chain.open_child(branch, keyboard=False)

            def close_menu():
                """关闭当前菜单并安排下一个交互步骤。"""
                menu.close()
                QTimer.singleShot(0, next_menu)

            # 在菜单开合之间交还事件循环。
            QTimer.singleShot(0, close_menu)

        QTimer.singleShot(0, next_menu)

    QMainWindow.show = show_demo
    # 通过真实示例入口管理应用与窗口生命周期。
    runpy.run_path(str(ROOT / "examples/context_menu/demo.py"), run_name="__main__")


if __name__ == "__main__":
    main()
