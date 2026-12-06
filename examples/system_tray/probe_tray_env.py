"""Linux 桌面托盘环境探针：区分「桌面环境限制」与「组件缺陷」。

在仓库根目录运行：uv run python examples/system_tray/probe_tray_env.py

按顺序回答三件事（把终端输出完整带回）：
1. Qt 实际跑在哪个窗口系统上（platformName: xcb=Xorg / wayland=Wayland）
2. 原生 QSystemTrayIcon 的 activated 信号在本桌面是否触发（点图标看打印）
3. setContextMenu 的原生菜单能否由 GNOME 面板代为弹出（右键看现象）

判读：
- activated 有打印 + 原生菜单能弹 → 环境链路正常，问题在组件的
  自绘菜单弹出路径（popup_tray / activateWindow），继续往库里查
- activated 无打印或原生菜单也不弹 / 指针转圈 → 环境层问题
  （Wayland 会话 / AppIndicator 扩展），换 Xorg 会话或补扩展后重测
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

_SESSION = os.environ.get("XDG_SESSION_TYPE", "<未设置>")

app = QApplication(sys.argv)
print(f"XDG_SESSION_TYPE = {_SESSION}")
print(f"platformName     = {app.platformName()}  (xcb=Xorg / wayland=Wayland)")

tray = QSystemTrayIcon()
icon = QIcon.fromTheme("computer")
if icon.isNull():
    icon = app.windowIcon()
tray.setIcon(icon)
tray.setToolTip("托盘环境探针")

menu = QMenu()
menu.addAction("原生菜单探针（能看到我说明面板代弹正常）")
tray.setContextMenu(menu)


def _on_activated(reason):
    """打印激活原因，验证 activated 信号是否到达应用。"""
    names = {
        QSystemTrayIcon.ActivationReason.Trigger: "Trigger(左键)",
        QSystemTrayIcon.ActivationReason.DoubleClick: "DoubleClick",
        QSystemTrayIcon.ActivationReason.Context: "Context(右键)",
        QSystemTrayIcon.ActivationReason.MiddleClick: "MiddleClick",
    }
    print(f">>> activated: {names.get(reason, reason)}")


tray.activated.connect(_on_activated)
tray.show()
print(f"tray.isVisible() = {tray.isVisible()}")
print(f"tray.geometry()  = {tray.geometry()}  (Linux 下无效矩形属正常)")
print("-" * 50)
print("请操作：左键点图标、右键点图标、中键点图标，然后 Ctrl+C 退出")
sys.exit(app.exec())
