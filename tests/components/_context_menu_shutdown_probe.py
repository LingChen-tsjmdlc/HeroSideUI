"""在独立进程中验证实际示例的应用退出清理。"""

import runpy
import sys
from pathlib import Path

from PySide6.QtCore import QPoint, QTimer
from PySide6.QtWidgets import QApplication
from shiboken6 import isValid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main():
    """启动示例并验证菜单窗口在退出前释放。

    Returns:
        Qt 主事件循环的退出码。
    """
    from hero_side_ui import HeroSideUIProvider

    app = QApplication([])
    app.setStyle("Fusion")
    HeroSideUIProvider.setup(app, theme="light")
    demo_class = runpy.run_path(str(ROOT / "examples/context_menu/demo.py"))["ContextMenuDemo"]
    demo = demo_class()
    demo.setWindowTitle("ContextMenu shutdown regression")
    windows = {}

    def exercise():
        """依次展开菜单并在勾选动画待执行时退出。"""
        for menu in demo.menus:
            if menu.is_disabled():
                continue
            menu.popup(demo.mapToGlobal(QPoint(350, 200)), source=demo)
            for _ in range(8):
                branch = next(
                    (row for row in menu._chain.stack[-1].view.items() if row.children()), None
                )
                if branch is None:
                    break
                menu._chain.open_child(branch, keyboard=False)
            windows.update((id(window), window) for window in menu._chain.windows.values())
            menu.close()
        # 保留待执行的勾选动画和缓存子菜单窗口后退出。
        menu = demo.menus[4]
        menu.popup(demo.mapToGlobal(QPoint(350, 200)), source=demo)
        menu._activate("rulers")
        callback = demo.close if sys.argv[1] == "close" else app.quit
        QTimer.singleShot(0, callback)

    demo.show()
    QTimer.singleShot(0, exercise)
    watchdog = QTimer(app)
    watchdog.setSingleShot(True)
    watchdog.timeout.connect(lambda: app.exit(70))
    watchdog.start(20000)
    result = app.exec()
    assert result == 0, f"event loop exit code: {result}"
    assert all(menu._chain._disposed for menu in demo.menus), (
        "menu cleanup was deferred past app.exec()"
    )
    assert all(not isValid(window) for window in windows.values()), (
        "native menu windows survived app.exec()"
    )
    print("context-menu-shutdown-clean", flush=True)
    return result


if __name__ == "__main__":
    sys.exit(main())
