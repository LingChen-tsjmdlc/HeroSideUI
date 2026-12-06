"""演示系统托盘的图标挂载、点击分发与菜单弹出。

在仓库根目录运行：uv run python examples/system_tray/demo.py。

Windows 10 注意：新应用的托盘图标默认收在任务栏 ``^`` 溢出区，第一次运行
请展开溢出区找图标；想固定常驻需在任务栏设置里手动拖出。

macOS 注意：默认走系统原生菜单（AppKit NSMenu，快捷键为 ⌘⌃⌥⇧ 符号形态，
形如 Docker 等原生应用）；可用下方切换按钮换成 HeroSideUI 自绘风格。
"""

import os
import sys

from PySide6.QtCore import QTimer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _base import DemoBase

from hero_side_ui import Button, Caption, SystemTray, Textarea

_TRAY_ITEMS = [
    {
        "key": "open",
        "content": "打开主窗口",
        "description": "把演示窗口拉回前台",
        "icon": "mdi:window-open",
        "shortcut": ["ctrl", "O"],
        "preview": "悬停片刻就会弹出这块预览：可以放一段说明文字，"
        "也可以放任意控件，移开鼠标或收起菜单后自动关闭。",
    },
    {
        "key": "notify",
        "content": "显示提示",
        "icon": "mdi:bell-outline",
        "shortcut": ["ctrl", "N"],
    },
    {
        "key": "theme",
        "content": "主题",
        "icon": "mdi:palette-outline",
        "shortcut": ["ctrl", "T"],
        "children": [
            {"key": "theme-light", "content": "浅色", "shortcut": ["ctrl", "alt", "L"]},
            {"key": "theme-dark", "content": "深色", "shortcut": ["ctrl", "alt", "D"]},
            {
                "key": "theme-auto",
                "content": "跟随系统",
                "shortcut": ["ctrl", "alt", "A"],
                "show_divider": True,
            },
            {"key": "theme-more", "content": "更多主题设置…"},
        ],
    },
    {
        "key": "tools",
        "content": "工具",
        "icon": "mdi:tools",
        "children": [
            {"key": "tools-capture", "content": "截取屏幕", "shortcut": ["PrtSc"]},
            {
                "key": "tools-pin",
                "content": "置顶窗口",
                "shortcut": ["ctrl", "P"],
                "show_divider": True,
            },
            {"key": "tools-calc", "content": "计算器", "icon": "mdi:calculator"},
        ],
    },
    {"key": "none", "content": "不可用示例", "is_disabled": True},
    {
        "key": "quit",
        "content": "退出",
        "description": "结束演示进程",
        "icon": "mdi:logout",
        "color": "danger",
        "shortcut": ["ctrl", "Q"],
        "show_divider": True,
    },
]

_TRAY_PREVIEW = "HeroSideUI SystemTray\n悬停图标会弹出这块预览，右键打开菜单；移开鼠标自动关闭。"

# macOS 原生菜单下的快捷键语义演示：⌘ 与 ⌃ 的对照项。
_MAC_TRAY_ITEMS = [
    {
        "key": "open",
        "content": "打开主窗口",
        "description": "把演示窗口拉回前台",
        "icon": "mdi:window-open",
        # mac 惯例：主快捷键用 ⌘（command）
        "shortcut": ["command", "O"],
    },
    {
        "key": "notify",
        "content": "显示提示",
        "icon": "mdi:bell-outline",
        "shortcut": ["command", "N"],
    },
    {
        "key": "theme",
        "content": "主题",
        "icon": "mdi:palette-outline",
        "children": [
            {"key": "theme-light", "content": "浅色", "shortcut": ["command", "L"]},
            {"key": "theme-dark", "content": "深色", "shortcut": ["command", "D"]},
            {"key": "theme-auto", "content": "跟随系统", "show_divider": True},
            {"key": "theme-more", "content": "更多主题设置…"},
        ],
    },
    {
        "key": "tools",
        "content": "工具",
        "children": [
            {"key": "tools-capture", "content": "截取屏幕", "shortcut": ["command", "shift", "5"]},
            {"key": "tools-calc", "content": "计算器", "icon": "mdi:calculator"},
        ],
    },
    {"key": "none", "content": "不可用示例", "is_disabled": True},
    {
        "key": "quit",
        "content": "退出",
        "description": "结束演示进程",
        "icon": "mdi:logout",
        "shortcut": ["command", "Q"],
        "show_divider": True,
    },
]


class SystemTrayDemo(DemoBase):
    """集中展示托盘挂载、触发器绑定与事件记录。"""

    component_name = "SystemTray"

    def build_content(self, layout, labels_bag):
        """构建托盘演示区与事件日志。

        Args:
            layout: 示例内容的纵向布局。
            labels_bag: 基类保留的兼容参数。
        """
        self.events = Textarea(is_readonly=True, min_rows=8, max_rows=8, disable_autosize=True)
        # 原生菜单平台（mac/Linux）走组件自己的判定，别用平台名硬编码。
        self._native_default = SystemTray.default_menu_style() == "native"
        if sys.platform == "darwin":
            layout.addWidget(
                Caption(
                    "托盘图标在屏幕顶部菜单栏右侧（mac 原生 NSMenu：点击图标弹菜单，"
                    "快捷键为 ⌘⌃⌥⇧ 符号形态，勾选、子菜单、分割线全为系统样式，"
                    "形如 Docker）。下方按钮可切换 HeroSideUI 自绘风格菜单；"
                    "中键与修饰键点击走 triggered 信号；悬停图标弹自定义预览。"
                )
            )
        elif sys.platform.startswith("linux"):
            layout.addWidget(
                Caption(
                    "托盘图标由桌面面板代管（StatusNotifier 协议，GNOME 常收在顶栏右侧）。"
                    "右键弹面板代理的原生菜单（面板渲染系统样式）；左键/中键照常发"
                    "触发器信号；悬停预览依赖图标矩形，部分环境拿不到则不弹。"
                )
            )
        else:
            layout.addWidget(
                Caption(
                    "托盘图标在任务栏右下角（Win10 新应用默认收在 ^ 溢出区）。"
                    "右键弹菜单：菜单带图标、快捷键指示（文字名形态）、描述、子菜单与分区；"
                    "悬停「打开主窗口」可见预览浮层；悬停托盘图标约半秒也弹同款预览；"
                    "左键单击有回调；中键走 triggered 信号。"
                )
            )
        layout.addWidget(self.events)

        self._build_tray()
        self.tray.triggered.connect(self._log_triggered)
        self.tray.show()
        if sys.platform == "darwin":
            self._log("托盘已挂载（菜单风格：native），去屏幕顶栏右侧找图标")
        elif sys.platform.startswith("linux"):
            self._log(f"托盘已挂载（菜单风格：{self.tray.menu_style()}），去桌面面板托盘区找图标")
        else:
            self._log("托盘已挂载，去任务栏右下角找图标")

        if self._native_default:
            # 风格切换按钮仅 mac 提供：Linux 自绘菜单的右键触发路径被
            # 面板拦截（StatusNotifier 协议：右键归面板代理弹菜单），
            # 切过去右键永远弹不出——不提供这个入口避免误导。
            if sys.platform == "darwin":
                switch = Button("切换为 HeroSideUI 菜单风格")
                switch.clicked.connect(self._switch_menu_style)
                layout.addWidget(switch)
            else:
                layout.addWidget(
                    Caption(
                        "Linux 下右键由桌面面板代理弹原生菜单，HeroUI 自绘风格不适用（右键路径被面板拦截）。"
                    )
                )

        for label, handler in (
            ("隐藏托盘图标", lambda: self.tray.hide()),
            ("恢复托盘图标", lambda: self.tray.show()),
            ("关闭悬停预览", lambda: self.tray.set_preview(None)),
            ("恢复悬停预览", lambda: self.tray.set_preview(_TRAY_PREVIEW)),
            ("关窗不退程序（托盘常驻）", self._hide_window),
        ):
            button = Button(label)
            button.clicked.connect(handler)
            layout.addWidget(button)

    def _build_tray(self):
        """按当前平台默认风格构建托盘。"""
        if self._native_default:
            # mac/Linux 原生：菜单由系统代理（mac 点击弹、Linux 右键弹），
            # 菜单项动作统一走 triggered("menu:<key>")。
            items = _MAC_TRAY_ITEMS if sys.platform == "darwin" else _TRAY_ITEMS
            self.tray = SystemTray(
                preview=_TRAY_PREVIEW,
                items=items,
                binds={"middle": self._log_middle},
            )
        else:
            self.tray = SystemTray(
                preview=_TRAY_PREVIEW,
                items=_TRAY_ITEMS,
                binds={
                    "left": self._on_left_click,
                    "middle": self._log_middle,
                },
                menu_shortcut_labels=True,
            )
            self.tray.menu().action.connect(self._on_menu_action)

    def _switch_menu_style(self):
        """mac 上切换到 HeroSideUI 自绘菜单风格。"""
        self.tray.hide()
        self._native_default = False
        self.tray = SystemTray(
            preview=_TRAY_PREVIEW,
            items=_TRAY_ITEMS,
            binds={
                "left": self._on_left_click,
                "middle": self._log_middle,
            },
            menu_shortcut_labels=True,
            menu_style="custom",
        )
        self.tray.menu().action.connect(self._on_menu_action)
        self.tray.triggered.connect(self._log_triggered)
        self.tray.show()
        self._log("已切换为 HeroSideUI 自绘菜单风格（右键弹菜单）")

    def _restore_window(self):
        """把窗口拉回前台：最小化解除、隐藏显示、置顶激活。"""
        if self.isMinimized():
            # 最小化状态 isVisible() 仍为 True，show() 是 no-op。
            self.showNormal()
        else:
            self.show()
        self.raise_()
        self.activateWindow()

    def _on_left_click(self):
        """左键单击回调：把窗口拉回前台。"""
        self._log("left: 恢复窗口")
        self._restore_window()

    def _log_middle(self):
        """中键绑定回调。"""
        self._log("middle: 回调被调用")

    def _on_menu_action(self, key):
        """托盘菜单动作分发。

        Args:
            key: 被激活菜单项的键。
        """
        self._log(f"menu action: {key}")
        self._handle_action(key)

    def _handle_action(self, key):
        """执行菜单动作（两种菜单风格共用）。

        mac 原生菜单的激活回调发生在 NSMenu 模态跟踪循环内，此时
        show/raise_ 等窗口系统操作会被忽略——统一延迟到菜单关闭后执行。

        Args:
            key: 被激活菜单项的键。
        """

        def run():
            """菜单关闭后执行动作。"""
            if key == "open":
                self._restore_window()
            elif key == "notify":
                self._log("notify 菜单项（通知归 Notification 组件，此处只记录）")
            elif key.startswith("theme-"):
                name = {
                    "theme-light": "浅色",
                    "theme-dark": "深色",
                    "theme-auto": "跟随系统",
                }.get(key)
                self._log(f"主题切换：{name or '更多设置'}（主题归 ThemeProvider，此处只记录）")
            elif key == "quit":
                self.close()

        QTimer.singleShot(0, run)

    def _log_triggered(self, trigger):
        """未绑定触发器与原生菜单动作的统一出口。

        Args:
            trigger: 规范化触发器描述符；mac 原生菜单项为 "menu:<key>"。
        """
        self._log(f"triggered: {trigger}")
        if trigger.startswith("menu:"):
            self._handle_action(trigger[5:])

    def _hide_window(self):
        """演示常驻后台：只藏窗口，托盘仍在。"""
        self._log("窗口隐藏，托盘常驻（左键可唤回）")
        self.hide()

    def _log(self, line):
        """追加一行事件日志。

        Args:
            line: 日志文本。
        """
        self.events.set_value(self.events.text() + line + "\n")

    def closeEvent(self, event):
        """窗口关闭时撤下托盘，不留孤儿图标。"""
        self.tray.hide()
        super().closeEvent(event)


if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication

    import hero_side_ui

    app = QApplication(sys.argv)
    hero_side_ui.HeroSideUIProvider.setup(app, theme="auto")
    demo = SystemTrayDemo()
    demo.show()

    def _teardown():
        """进程退出前撤下托盘图标，避免任务栏残留孤儿图标。"""
        demo.tray.hide()

    app.aboutToQuit.connect(_teardown)
    sys.exit(app.exec())
