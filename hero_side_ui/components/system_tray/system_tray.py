"""包装 QSystemTrayIcon 的系统托盘壳。

系统托盘的本体（图标绘制、悬浮提示、点击行为）归操作系统；本组件只做
图标注入、触发器分发和"在正确的时机弹 ContextMenu"。菜单能力整层复用
ContextMenu，托盘是它的瘦子。

菜单风格分叉（menu_style 参数）：
- ``"auto"``（默认）：mac 用原生 AppKit 菜单（setContextMenu → NSMenu，
  完全系统渲染，形如 Docker / 系统 menubar 三件套）；Linux 桌面（GNOME
  等）经 StatusNotifierItem 协议由面板代管托盘，右键时面板主动向应用
  请求菜单——不给 setContextMenu 就没菜单，因此 Linux 同样走原生
  QMenu（由面板绘制，形如系统托盘应用）；Windows 用 HeroUI 自绘
  ContextMenu——保持既有行为不变。
- ``"native"``：强制原生菜单（仅 macOS/Linux 支持，Windows 上回退 auto
  并告警）。
- ``"custom"``：强制 HeroUI 自绘菜单（mac/Linux 上也用我们这一套；
  注意 Linux 下自绘路径右键仍被面板拦截，无法弹出——见托盘协议说明）。

原生路径下 ContextMenu 数据树被转换成 QMenu（图标、文案、快捷键符号、
勾选、禁用、分割线、子菜单全保留），点击回发统一的 action 语义。mac
的 Ctrl→⌘ 符号交换仅 mac 生效，Linux 快捷键直通 Qt 修饰键。
"""

from __future__ import annotations

import ctypes
import sys
import warnings

from PySide6.QtCore import QObject, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QCursor, QGuiApplication, QIcon, QPixmap, QPixmapCache
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget
from shiboken6 import isValid

from ..._shared.brand import brand_image
from ...core import ThemeProvider
from ...icons import IconSource, get_icon
from ..context_menu import ContextMenu
from ..popover import Popover, PopoverContent
from ..text import Text
from ._native_menu import NativeMenuBuilder, is_linux, is_mac
from ._trigger import (
    NONE,
    OPEN_MENU,
    DoubleClickResolver,
    guard_menu_entry,
    normalize_trigger,
    snapshot_to_trigger,
    split_trigger,
    validate_action,
)

_MENU_ON_CHOICES = ("left", "right", "both", None)
_MENU_STYLE_CHOICES = ("auto", "native", "custom")

# Windows 任务栏托盘图标的目标尺寸（系统按 DPI 选 16/20/24），渲染一版全尺寸
# 交给系统缩放，保证高分屏下清晰。
_TRAY_ICON_PX = 64

# macOS 状态栏图标目标尺寸（NSStatusItem 标准约 16-18pt；取 18 保证
# 品牌图案在菜单栏里清晰可辨）。
_MAC_TRAY_ICON_PX = 18

# 菜单外鼠标按下监视：轮询间隔与要查的虚拟键（左键、右键、中键）。
_OUTSIDE_POLL_MS = 30
_MOUSE_KEYS = (0x01, 0x02, 0x04)
# 重放点击用的按下/抬起标志：左键、右键、中键。
_REPLAY_FLAGS = {0x01: (0x0002, 0x0004), 0x02: (0x0008, 0x0010), 0x04: (0x0020, 0x0040)}
# 重放点击的按下与抬起间隔（毫秒）：模仿真人的慢节奏，太短对面弹不出菜单。
_REPLAY_GAP_MS = 150
# 重放前的缓冲（毫秒）：菜单窗口收到真实按下又销毁后，鼠标输入管线要
# 这么久才恢复投递，短于此的注入点击会被吞掉。
_REPLAY_DELAY_MS = 350

# 托盘图标悬停检测的轮询间隔与进入图标后的预览延迟（毫秒）。
_HOVER_POLL_MS = 120
_HOVER_SHOW_DELAY_MS = 400

# 原生菜单会话关闭检测的轮询间隔（毫秒）。
_NATIVE_MENU_POLL_MS = 80


class _TrayAnchor(QWidget):
    """托盘图标的隐形垫片：给 Popover 提供几何锚点。

    托盘图标是 QSystemTrayIcon 不是 QWidget，Popover 的定位/翻转/
    裁剪都以 trigger 的 geometry() 为准——垫片按图标矩形摆位且从不
    show()，仅作为几何载体存在。生命周期由 SystemTray._preview_anchor
    强引用持有，托盘析构时随 Python 引用一起释放。
    """

    def __init__(self):
        """创建垫片并设为不参与交互的隐藏顶层。"""
        super().__init__(None)
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.hide()


class SystemTray(QObject):
    """管理系统托盘图标、点击触发器与托盘菜单。

    Attributes:
        triggered: 未绑定触发器的统一出口，参数为规范化描述符（如 "ctrl+middle"）。
    """

    triggered = Signal(str)

    def __init__(
        self,
        icon: IconSource | None = None,
        tooltip: str | None = None,
        items=None,
        *,
        menu: ContextMenu | None = None,
        menu_on: str | None = "right",
        binds: dict | None = None,
        menu_size: str = "sm",
        menu_shortcut_labels: bool = False,
        menu_style: str = "auto",
        preview=None,
        parent: QObject | None = None,
    ):
        """初始化托盘壳并建立触发器绑定。

        Args:
            icon: 托盘图标；Iconify 名、内置名或文件路径。None 用内置默认图标。
            tooltip: 悬浮提示；None 不设置。
            items: 菜单项或分组序列，格式与 ContextMenu 一致。
            menu: 自建 ContextMenu 实例；与 items 二选一，同传时以 menu 为准并告警。
                原生风格（mac native）下忽略此参数（原生菜单由 items 转换而来）。
            menu_on: 快捷菜单绑定：left / right / both / None；None 交给 bind() 接管。
                原生风格（mac/Linux）下此参数不参与默认绑定：mac 点击图标即弹
                菜单（系统消费点击）；Linux 右键由面板代理弹菜单、左键保持
                触发器语义，bind 的其余绑定仍生效。
            binds: 触发器到动作的初始绑定表，等价于逐个 bind()。
            menu_size: 自建菜单的尺寸档位，默认 sm。托盘菜单贴着系统原生菜单
                （行高紧凑、字号 12-13px），应用内 md 档在托盘旁边显得肥大；
                仅自建菜单生效，外部 menu= 实例的档位归调用方管。
            menu_shortcut_labels: 自建菜单的数组快捷键是否用可读文字名渲染；
                False 用符号或图标形态。仅自建菜单生效；原生菜单恒为符号形态。
            menu_style: 菜单风格：auto（mac/Linux 原生 / Windows HeroUI 自绘）、
                native（仅 mac/Linux，强制原生）、custom（恒用 HeroUI 自绘）。
                原生风格菜单完全由系统渲染（mac 为 AppKit 样式；Linux 经
                StatusNotifierItem 协议由桌面面板绘制），不可定制外观。
            preview: 悬停托盘图标弹出的预览内容（文字或控件）。传入后组件
                轮询鼠标位置检测悬停，弹出自定义浮层替代系统原生提示；
                仍想保留原生提示就别传 preview、只设 tooltip。
            parent: 生命周期所有者。

        Raises:
            ValueError: menu_on、menu_style、binds 键或菜单入口守卫校验失败。
            TypeError: binds 的键或动作类型不合法。
        """
        super().__init__(parent)
        if menu_on not in _MENU_ON_CHOICES:
            raise ValueError(f"menu_on must be one of {list(_MENU_ON_CHOICES)}")
        if menu_style not in _MENU_STYLE_CHOICES:
            raise ValueError(f"menu_style must be one of {list(_MENU_STYLE_CHOICES)}")
        if menu_style == "native" and not (is_mac() or is_linux()):
            warnings.warn(
                "menu_style='native' is only supported on macOS/Linux; falling back to 'auto'\n"
                "menu_style='native' 仅支持 macOS/Linux，已回退为 auto",
                stacklevel=2,
            )
            menu_style = "auto"
        if menu is not None and items:
            warnings.warn("both menu and items given; using menu and ignoring items", stacklevel=2)

        # 解析最终菜单风格：auto 在 mac/Linux 上取原生，Windows 取自绘。
        # Linux 桌面托盘走 AppIndicator/StatusNotifierItem 协议，面板代管
        # 菜单（右键时面板向应用要菜单）——不给 setContextMenu 面板要不到
        # 菜单，右键表现为无响应；挂上 QMenu 后由面板按系统样式渲染。
        self._menu_style = menu_style
        self._native = (menu_style == "auto" and (is_mac() or is_linux())) or menu_style == "native"
        self._external_menu = menu is not None
        self._items_source = items
        if self._native:
            # 原生风格：menu= 实例被忽略（原生菜单由 items 树转换而来）。
            if menu is not None:
                warnings.warn(
                    "menu= instance is ignored with native menu style\n"
                    "原生菜单风格下 menu= 实例不生效，请改用 items",
                    stacklevel=2,
                )
            self._menu = None
            self._native_menu = None
            self._native_builder = NativeMenuBuilder(self)
            self._binds: dict[str, object] = {}
        else:
            self._native_menu = None
            self._native_builder = None
            if menu is not None:
                self._menu = menu
            else:
                self._menu = ContextMenu(
                    items=items,
                    size=menu_size,
                    shortcut_labels=menu_shortcut_labels,
                    parent=self,
                )
            self._binds: dict[str, object] = {}

        self._outside_watch: QTimer | None = None
        self._button_down = False
        self._preview_value = preview
        self._preview_popup: Popover | None = None
        self._preview_anchor: _TrayAnchor | None = None
        self._hover_watch: QTimer | None = None
        self._hover_inside = False
        self._icon_source: IconSource | None = icon
        self._tray = QSystemTrayIcon(self)
        self._tray_icon = self._render_icon(icon)
        self._tray.setIcon(self._tray_icon)
        if tooltip is not None:
            self._tray.setToolTip(tooltip)
        if preview is not None:
            # 自定义预览接管悬停提示：原生 tooltip 与自绘浮层同弹很怪。
            self._tray.setToolTip("")
        self._double_resolver = DoubleClickResolver(
            double_interval_ms=QApplication.doubleClickInterval(),
            on_single=self._dispatch,
            on_double=self._dispatch,
        )
        self._tray.activated.connect(self._on_activated)
        # 默认绑定在显式 binds 之前建立，保证后者可以覆盖 menu_on。
        if not self._native:
            if menu_on == "right":
                self._binds["right"] = OPEN_MENU
            elif menu_on == "left":
                self._binds["left"] = OPEN_MENU
            elif menu_on == "both":
                self._binds["left"] = OPEN_MENU
                self._binds["right"] = OPEN_MENU
        for trigger, action in (binds or {}).items():
            self.bind(trigger, action)
        if not self._native:
            guard_menu_entry(self._binds, self._has_items())
        # 原生菜单风格下 mac 主题联动：系统明暗切换时刷新模板图标。
        self._color_scheme_connected = False
        # 原生菜单会话登记：aboutToShow 置位，鼠标按下轮询清位。
        self._native_menu_open = False
        self._native_poll: QTimer | None = None
        if self._native:
            self._connect_color_scheme()
            # mac 原生默认行为：点击图标弹菜单（AppKit 消费点击）。
            # 若用户绑定了 left/right 触发器则不挂菜单，把点击还给触发器。
            self._sync_native_menu_mount()
        ThemeProvider.instance().register(self)

    # ---- 公开 API ----

    @staticmethod
    def is_available() -> bool:
        """预检当前系统是否支持托盘。

        Returns:
            QSystemTrayIcon.isSystemTrayAvailable() 的结果。
        """
        return QSystemTrayIcon.isSystemTrayAvailable()

    @staticmethod
    def default_menu_style() -> str:
        """返回当前平台的默认菜单风格。

        Returns:
            macOS/Linux 返回 "native"，Windows 返回 "custom"。
        """
        return "native" if (is_mac() or is_linux()) else "custom"

    def menu_style(self) -> str:
        """读取生效的菜单风格。

        Returns:
            "native" 或 "custom"（构造后即固定，不做运行时切换）。
        """
        return "native" if self._native else "custom"

    def show(self) -> None:
        """把图标挂上系统托盘。

        系统不支持托盘时发 Python warning，不崩溃。
        """
        if not self.is_available():
            warnings.warn(
                "system tray is not available on this platform. \n 此系统平台还不支持托盘这个组件。",
                stacklevel=2,
            )
            return
        self._tray.show()
        if self._native:
            self._sync_native_menu_mount()
        if self._preview_value is not None:
            self._start_hover_watch()

    def hide(self) -> None:
        """从系统托盘撤下图标。"""
        self._stop_outside_watch()
        self._stop_hover_watch()
        self.close_preview()
        self._tray.hide()

    def is_visible(self) -> bool:
        """返回托盘图标当前是否挂载。

        Returns:
            托盘图标当前是否可见。
        """
        return self._tray.isVisible()

    def set_icon(self, icon: IconSource | None = None) -> None:
        """更换托盘图标。

        Args:
            icon: 新图标来源；None 恢复内置默认图标。
        """
        self._icon_source = icon
        self._tray_icon = self._render_icon(icon)
        self._tray.setIcon(self._tray_icon)

    def set_tooltip(self, text: str | None) -> None:
        """更新悬浮提示。

        Args:
            text: 新提示文本；None 清除。
        """
        self._tray.setToolTip(text or "")

    def set_preview(self, value) -> None:
        """设置悬停托盘图标弹出的自定义预览内容。

        Args:
            value: 文字、控件或 None。None 恢复系统原生 tooltip 行为；
                传内容后组件会清空原生 tooltip 改弹 Popover 气泡。
        """
        self._preview_value = value
        self.close_preview()
        if value is None:
            return
        self._tray.setToolTip("")
        self._start_hover_watch()

    def close_preview(self) -> None:
        """立即关闭当前托盘预览浮层。"""
        if self._preview_popup is not None and isValid(self._preview_popup):
            self._preview_popup.close()
        self._preview_popup = None
        self._hover_inside = False

    def preview_visible(self) -> bool:
        """返回托盘预览浮层当前是否可见。

        Returns:
            预览浮层是否正在显示。
        """
        return (
            self._preview_popup is not None
            and isValid(self._preview_popup)
            and self._preview_popup.isVisible()
        )

    def set_items(self, items) -> None:
        """重建托盘菜单内容并重跑守卫。

        Args:
            items: 新的菜单项或分组序列。

        Raises:
            RuntimeError: 菜单来自构造时传入的 menu= 实例，内容归调用方管。
            ValueError: 新内容让菜单失去左/右键入口。
        """
        if self._native:
            self._items_source = items
            self._native_menu = None
            if self._tray.contextMenu() is not None:
                # 已挂载状态：立即重建并重新挂载。
                self._tray.setContextMenu(None)
                self._tray.setContextMenu(self._ensure_native_menu())
            return
        if self._external_menu:
            raise RuntimeError(
                "set_items() is unavailable when the tray uses an external menu= instance \n"
                " 当托盘使用外部菜单等于 instance 时，Set_items（）不可用"
            )
        self._menu.set_items(items)
        guard_menu_entry(self._binds, self._has_items())

    def menu(self) -> ContextMenu:
        """返回托盘正在使用的 ContextMenu 引用。

        原生菜单风格（mac native）下没有 ContextMenu 实例，返回 None。

        Returns:
            托盘菜单的 ContextMenu 实例；原生风格返回 None。
        """
        return self._menu

    def native_menu(self) -> QMenu | None:
        """返回托盘正在使用的原生 QMenu（原生风格专用，mac/Linux）。

        Returns:
            原生菜单 QMenu；非原生风格返回 None。
        """
        return self._native_menu

    def bind(self, trigger: str, action) -> None:
        """绑定或覆盖一个触发器动作。

        Args:
            trigger: 触发器描述符，语法 [修饰键+]按键[@双击]；原生
                风格额外支持 ``menu:<key>``（菜单项动作，key 为菜单项键）。
            action: "open_menu"、"none" 或可调用对象。

        Raises:
            ValueError / TypeError: 触发器或动作非法；或覆盖后违反菜单入口守卫。

        Note:
            mac 原生风格下绑定 left/right 鼠标触发器会把点击从原生菜单
            手里拿回来（菜单改由右键触发的场景：右键绑定后右键归你、
            左键归菜单；两个都绑则菜单只能经 native_menu() 程序化弹出）。
            Linux 原生风格下 right 绑定收不到（右键被面板代理消费，
            用于弹菜单），left/中键/修饰键绑定照常生效。
        """
        validate_action(action)
        if trigger.startswith("menu:"):
            # 原生菜单项动作：键形如 menu:open；不做触发器解析。
            key = trigger[5:]
            if not key or ":" in key:
                raise ValueError(f"menu action trigger {trigger!r} must be 'menu:<item-key>'")
            next_binds = dict(self._binds)
            next_binds[trigger] = NONE if action == NONE else action
            self._binds = next_binds
            return
        normalized = normalize_trigger(trigger)
        next_binds = dict(self._binds)
        if action == NONE:
            next_binds[normalized] = NONE
        else:
            next_binds[normalized] = action
        if not self._native:
            guard_menu_entry(next_binds, self._has_items())
        self._binds = next_binds
        if self._native:
            self._sync_native_menu_mount()

    def unbind(self, trigger: str) -> None:
        """移除一个触发器绑定。

        Args:
            trigger: 触发器描述符（或 menu:<key>）。

        Raises:
            ValueError: 触发器非法或移除后违反菜单入口守卫。
        """
        if trigger.startswith("menu:"):
            next_binds = dict(self._binds)
            next_binds.pop(trigger, None)
            self._binds = next_binds
            return
        normalized = normalize_trigger(trigger)
        next_binds = dict(self._binds)
        next_binds.pop(normalized, None)
        if not self._native:
            guard_menu_entry(next_binds, self._has_items())
        self._binds = next_binds
        if self._native:
            self._sync_native_menu_mount()

    def bindings(self) -> dict:
        """返回当前绑定的只读快照。

        Returns:
            规范化触发器到动作的字典副本。
        """
        return dict(self._binds)

    def set_theme(self, theme: str) -> None:
        """ThemeProvider 注册入口：主题变化时重渲染托盘图标。

        Args:
            theme: 新主题，light 或 dark。
        """
        self._tray_icon = self._render_icon(self._icon_source, theme=theme)
        self._tray.setIcon(self._tray_icon)

    # ---- macOS 原生菜单 ----

    def _ensure_native_menu(self) -> QMenu:
        """构建原生菜单（按需）并返回。

        构建源为最近一次 set_items/items 的数据树；已构建时直接复用，
        set_items 会置空缓存触发重建。挂 aboutToShow 信号登记会话状态：
        NSMenu 的跟踪循环不回传 Qt 信号（aboutToHide 在托盘路径不发射），
        关闭时机靠 activated（点菜单项）与轮询鼠标左键按下兜底推断。

        Returns:
            原生 QMenu 实例。
        """
        if self._native_menu is None:
            items = self._items_source
            if items is None:
                items = []
            self._native_menu = self._native_builder.build(items)
            self._native_menu.aboutToShow.connect(self._on_native_menu_about)
            self._native_menu.aboutToHide.connect(self._on_native_menu_hidden)
        return self._native_menu

    def _on_native_menu_about(self) -> None:
        """原生菜单即将弹出：登记会话并停掉悬停预览。

        菜单与预览互斥；会话结束（菜单关闭）mac 由 _poll_native_menu_closed
        的鼠标按下轮询检测后清理（NSMenu 关闭不回传 Qt 信号）；Linux 的
        QMenu 有正常 aboutToHide，走 _on_native_menu_hidden 复位，无需轮询。
        """
        self._native_menu_open = True
        self.close_preview()
        if is_mac():
            if self._native_poll is None:
                poll = QTimer(self)
                poll.setInterval(_NATIVE_MENU_POLL_MS)
                poll.timeout.connect(self._poll_native_menu_closed)
                self._native_poll = poll
            self._native_poll.start()

    def _on_native_menu_hidden(self) -> None:
        """原生菜单关闭（Linux 路径）：复位会话登记。

        mac 不走这里——aboutToHide 在 NSMenu 托盘路径不发射，关闭由
        _poll_native_menu_closed 轮询推断。
        """
        self._native_menu_open = False

    def _poll_native_menu_closed(self) -> None:
        """原生菜单会话的关闭轮询（mac 专属，仅会话登记期运行）。

        NSMenu 关闭不回传 Qt 信号。菜单跟踪期间任何鼠标左键按下（点
        菜单项、点外部、点其他图标）都会先结束 AppKit 的菜单跟踪——
        以 80ms 轮询检测"会话登记后的首次左键按下"来结束登记。误差
        一轮无碍：用途只是重新允许悬停预览弹出。
        """
        if not self._native_menu_open:
            self._native_poll.stop()
            return
        buttons = QApplication.mouseButtons()
        if buttons & Qt.MouseButton.LeftButton:
            self._native_menu_open = False
            self._native_poll.stop()

    def _sync_native_menu_mount(self) -> None:
        """按当前触发器绑定同步原生菜单的挂载状态（mac / Linux 规则分叉）。

        mac AppKit 规则：NSStatusItem 挂了 menu 后，左键点击被系统
        消费用于弹菜单（activated 不再发 Trigger）。所以：

        - 没有任何 left/right（无修饰、单击）绑定 → 挂菜单（原生默认：
          点击弹菜单，等价 Docker 等原生应用）。
        - 绑定了 left 或 right 单击触发器 → 卸载菜单把点击还给触发器
          （菜单仍可通过 native_menu() 程序化弹出；open_menu 动作在
          原生风格下触发 popup）。

        修饰键绑定（ctrl+left 等）与双击、中键不影响挂载判定。

        Linux StatusNotifier 规则不同：挂菜单只拦右键（面板右键时向
        应用请求菜单），左键/中键照常发 activated Trigger；且右键菜单
        没有其他投递路径——不挂菜单右键就是死键（面板请求不到菜单，
        指针转圈）。所以 Linux 有菜单数据就恒挂载，绑定不参与判定；
        right 绑定在 Linux 原生风格下收不到（右键被面板消费）。
        """
        if not self._native:
            return
        if is_linux():
            # StatusNotifier 规则：挂菜单只拦右键（面板右键时向应用请求
            # 菜单），左键/中键照常发 activated；右键菜单没有其他投递
            # 路径，不挂菜单右键就是死键（面板请求不到菜单，指针转圈）。
            # 所以有菜单数据就恒挂载，绑定不参与判定（right 绑定在
            # Linux 原生风格下收不到，右键被面板消费）。
            should_mount = self._items_source is not None
        else:
            # AppKit 规则：挂菜单吃掉左键点击（activated 不再发 Trigger），
            # 绑了 left/right 就得卸载菜单把点击还给触发器。
            plain = [k for k in ("left", "right") if k in self._binds]
            should_mount = not plain
        mounted = self._tray.contextMenu() is not None
        if should_mount and not mounted:
            self._tray.setContextMenu(self._ensure_native_menu())
        elif not should_mount and mounted:
            self._tray.setContextMenu(None)

    def _on_native_menu_action(self, key: str) -> None:
        """接收原生菜单项激活并转发给 action 语义回调。

        Args:
            key: 被激活菜单项的键。
        """
        binding = self._binds.get(f"menu:{key}")
        if callable(binding):
            try:
                binding()
            except Exception:
                import traceback

                traceback.print_exc()
            return
        # 未绑定 menu: 前缀回调时走 triggered 信号携带 menu:<key>，
        # 开发者统一接住即可（与 triggered 的兜底语义对齐）。
        self.triggered.emit(f"menu:{key}")

    def _connect_color_scheme(self) -> None:
        """连接系统配色方案变化信号以刷新模板图标。

        mac 状态栏模板图标（isMask）由系统自动反色，无需手动重渲染；
        此方法保留给非模板彩色图标的刷新时机。当前实现仅登记状态。
        """
        self._color_scheme_connected = True

    # ---- 内部实现 ----

    def _start_hover_watch(self) -> None:
        """开始轮询鼠标位置检测托盘图标悬停。

        QSystemTrayIcon 没有 hover 事件，只能定时比对鼠标坐标与图标
        矩形。图标收在未展开的溢出区里时 geometry 无效，此时自然跳过。
        """
        if not self._tray.isVisible():
            return
        if self._hover_watch is None:
            watch = QTimer(self)
            watch.setInterval(_HOVER_POLL_MS)
            watch.timeout.connect(self._check_hover)
            self._hover_watch = watch
        self._hover_watch.start()

    def _stop_hover_watch(self) -> None:
        """停止托盘图标悬停监视。"""
        if self._hover_watch is not None:
            self._hover_watch.stop()

    def _check_hover(self) -> None:
        """按鼠标与图标的相对位置维护预览浮层的开与关。"""
        if self._preview_value is None or not self._tray.isVisible():
            self._stop_hover_watch()
            self.close_preview()
            return
        anchor = self._tray.geometry()
        if anchor is None or not anchor.isValid():
            self.close_preview()
            return
        inside = anchor.contains(QCursor.pos())
        if inside == self._hover_inside:
            return
        self._hover_inside = inside
        if not inside:
            self.close_preview()
            return
        # 进出图标都要等稳定延迟：鼠标扫过任务栏时会瞬时掠过图标。
        QTimer.singleShot(_HOVER_SHOW_DELAY_MS, self._show_preview_if_still_hovering)

    def _menu_session_open(self) -> bool:
        """返回当前是否处于菜单会话（自绘菜单展开或原生菜单跟踪中）。

        原生菜单打开时 NSMenu 处于模态跟踪循环，且 macOS 规定状态项
        的提示与菜单互斥——菜单开着绝不能再弹悬停预览。
        """
        if self._menu is not None and isValid(self._menu) and self._menu.is_open():
            return True
        return bool(self._native_menu_open)

    def _show_preview_if_still_hovering(self) -> None:
        """延迟期满后确认鼠标仍在图标上才真正弹出预览。"""
        if self._preview_value is None or not self._hover_inside:
            return
        anchor = self._tray.geometry()
        if anchor is None or not anchor.isValid() or not anchor.contains(QCursor.pos()):
            return
        if not self._tray.isVisible():
            return
        if self._menu_session_open():
            # 菜单开着时不弹预览（原生菜单与提示互斥，见上）。
            return
        if self.preview_visible():
            # 已在显示：绝不能走 close_preview——它会把 _hover_inside
            # 重置为 False，下一拍轮询误判为「新进入」再排一次延迟，
            # 形成「杀浮层→重开」的半秒周期闪烁循环。
            return
        self._ensure_anchor(anchor)
        if self._preview_popup is None:
            popup = Popover(
                # macOS 贴顶场景窗口被限制在菜单栏下方，阴影留白会被算成
                # 额外空隙——none 档零留白，气泡紧贴图标（与原生 tooltip
                # 观感一致）；Windows 任务栏无此限制，维持 sm 阴影。
                shadow="none" if is_mac() else "sm",
                placement="top",
                arrow=True,
                allow_flip=False,
                disable_animation=True,
                close_on_scroll=False,
                backdrop="transparent",
            )
            # 托盘溢出面板是系统置顶窗口，气泡不加置顶会被压在面板后面
            popup.setWindowFlags(popup.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
            popup.set_content(self._build_preview_content(self._preview_value))
            # manual：显隐完全由托盘的悬停轮询驱动，不绑触发事件
            popup.attach(self._preview_anchor, event="manual")
            self._preview_popup = popup
        # 方向自管：下方任务栏弹上方，贴顶任务栏弹下方。160px 保证
        # 气泡主体加阴影放得下，余下场景交给下方（任务栏下方必有空间）。
        placement = "top" if anchor.top() >= 160 else "bottom"
        self._preview_popup._placement = placement
        self._preview_popup._actual_placement = placement
        self._preview_popup.open(near=self._preview_anchor)

    def _ensure_anchor(self, anchor: QRect) -> None:
        """把隐形垫片挪到托盘图标的当前矩形上。

        Args:
            anchor: 托盘图标的全局矩形。
        """
        if self._preview_anchor is None:
            self._preview_anchor = _TrayAnchor()
        self._preview_anchor.setGeometry(anchor)

    @staticmethod
    def _build_preview_content(value):
        """按预览值构造 Popover 内容控件。

        Args:
            value: 字符串或任意控件。

        Returns:
            包装好的内容控件（PopoverContent 或用户控件原样）。
        """
        if isinstance(value, str):
            content = PopoverContent()
            label = Text(value, selectable=False, theme=ThemeProvider.instance().current_theme)
            label.setWordWrap(True)
            label.setMaximumWidth(320)
            content.layout().addWidget(label)
            return content
        return value

    def _has_items(self) -> bool:
        """判断托盘菜单当前是否有菜单项。

        Returns:
            菜单含至少一个菜单项时为 True。
        """
        if self._native:
            return bool(self._items_source)
        if self._external_menu:
            return bool(self._menu.items())
        entries = getattr(self._menu, "_entries", None)
        return bool(entries)

    def _render_icon(self, icon: IconSource | None, *, theme: str | None = None) -> QIcon:
        """渲染托盘图标；None 时使用 HeroSideUI 品牌标志。

        品牌标志与 SplashScreen 示例同源（蓝色圆角方块 + 白色双竖条
        横档），带白色图案，任务栏/菜单栏明暗两种背景下都可读，不随
        主题切换。mac 与其他平台共用同一套彩色品牌渲染——彩色图标在
        macOS 菜单栏同样成立（Docker 鲸鱼等），用户要求保留品牌色彩。

        Args:
            icon: 图标来源；None 用品牌标志。
            theme: 预留的主题参数；品牌标志不随主题变化。

        Returns:
            渲染好的 QIcon。
        """
        if icon is None:
            size = _MAC_TRAY_ICON_PX if is_mac() else _TRAY_ICON_PX
            key = f"hsui:tray-brand:{size}:2"
            pixmap = QPixmapCache.find(key)
            if pixmap is None:
                pixmap = QPixmap.fromImage(brand_image(size, device_pixel_ratio=2.0))
                QPixmapCache.insert(key, pixmap)
            return QIcon(pixmap)
        if is_mac():
            return get_icon(icon, size=_MAC_TRAY_ICON_PX)
        return get_icon(icon, size=_TRAY_ICON_PX)

    def _on_activated(self, reason) -> None:
        """处理托盘激活：快照修饰键后交给双击判别器。

        Args:
            reason: QSystemTrayIcon.ActivationReason。
        """
        # Qt 语义：Trigger=左键单击、DoubleClick=左键双击、Context=右键、
        # MiddleClick=中键。右键没有独立的系统双击事件，右键双击触发器
        # 会在两次 Context 到来时由判别器合成。
        # mac 原生菜单行为：有 contextMenu 时左/右键都被 AppKit 消费来
        # 开菜单，activated 只报告 Trigger（单击/双击由双击判别器合成）、
        # DoubleClick 与 MiddleClick。
        mapping = {
            QSystemTrayIcon.ActivationReason.Trigger: ("left", False),
            QSystemTrayIcon.ActivationReason.DoubleClick: ("left", True),
            QSystemTrayIcon.ActivationReason.Context: ("right", False),
            QSystemTrayIcon.ActivationReason.MiddleClick: ("middle", False),
        }
        entry = mapping.get(reason)
        if entry is None:
            return
        key, as_double = entry
        modifiers = QGuiApplication.queryKeyboardModifiers()
        modifier_names = set()
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            modifier_names.add("ctrl")
        if modifiers & Qt.KeyboardModifier.ShiftModifier:
            modifier_names.add("shift")
        if modifiers & Qt.KeyboardModifier.AltModifier:
            modifier_names.add("alt")
        trigger = snapshot_to_trigger(frozenset(modifier_names), key, as_double)
        self._feed_resolver(trigger)

    def _feed_resolver(self, trigger: str) -> None:
        """按触发器查找绑定并决定是否需要双击判别。

        Args:
            trigger: 规范化触发器描述符（可能带 @double）。
        """
        modifiers, key, double = split_trigger(trigger)
        single = snapshot_to_trigger(frozenset(modifiers), key, False)
        if double:
            # Windows 双击时序可能为 Trigger,Trigger,DoubleClick：判别器已从
            # 两次单击合成了双击动作，系统的 DoubleClick 事件属于重复派发，
            # 以判别器最近一次双击代币为准吞掉。
            if self._double_resolver.take_recent_double(single):
                return
            binding = self._binds.get(f"{single}@double")
            if binding is None or binding == NONE:
                return
            self._double_resolver.cancel_pending(key)
            self._invoke(binding, f"{single}@double")
            return
        supports_double = f"{single}@double" in self._binds
        self._double_resolver.click(single, supports_double=supports_double)

    def _dispatch(self, trigger: str) -> None:
        """执行判别器确认后的单击或双击触发器。

        Args:
            trigger: 规范化触发器描述符。
        """
        binding = self._binds.get(trigger)
        if binding is None:
            self.triggered.emit(trigger)
            return
        if binding == NONE:
            return
        self._invoke(binding, trigger)

    def _invoke(self, binding, trigger: str) -> None:
        """执行一个已确认的绑定动作。

        Args:
            binding: "open_menu" 或可调用对象。
            trigger: 规范化触发器描述符，用于定位弹出锚点。
        """
        if binding == OPEN_MENU:
            self._open_menu()
            return
        if callable(binding):
            try:
                binding()
            except Exception:
                import traceback

                traceback.print_exc()
            return

    def _open_menu(self) -> None:
        """计算托盘图标锚点并以激活模式弹出 ContextMenu。

        激活模式（popup_tray）下菜单接管焦点，点击应用外部任何区域（桌面、
        其他程序、任务栏）都会触发应用失活并关闭菜单，对齐原生托盘菜单
        行为。锚矩形无效时（部分平台 geometry 不可用）退回鼠标位置按点弹出。

        原生风格下 open_menu 动作程序化弹出原生 QMenu（贴图标位置）。
        """
        if self._native:
            # 原生菜单正常由 NSStatusItem 的点击消费（AppKit 行为）；
            # 程序化弹出只在 open_menu 被显式触发（如绑定了触发器的
            # 用户）时需要：把 QMenu 按 Qt 路径贴图标弹出。
            menu = self._ensure_native_menu()
            anchor = self._tray.geometry()
            if anchor is None or not anchor.isValid():
                anchor = QRect(QCursor.pos(), QSize(1, 1))
            menu.popup(QPoint(anchor.center().x(), anchor.bottom()))
            return
        if not isValid(self._menu):
            return
        if self._menu.is_open():
            return
        self.close_preview()
        anchor = self._tray.geometry()
        if anchor is None or not anchor.isValid():
            anchor = QRect(QCursor.pos(), QSize(1, 1))
        # 不动系统的溢出面板：对齐原生托盘菜单，面板保持展开，菜单置顶浮在其上。
        self._menu.popup_tray(QRect(anchor))
        # 托盘协议：激活信号到达时系统允许本进程短暂取得前台授权；
        # 菜单窗口 activateWindow() 消费这次授权成为前台窗口，随后
        # 用户点击应用外部任何区域（桌面、其他程序、任务栏）都会触发
        # 应用失活 → 菜单链 _check_activation → release 关闭整串菜单。
        root = self._menu._chain.stack[0] if self._menu._chain.stack else None
        if root is not None:
            root.activateWindow()
        self._start_outside_watch()

    # ---- 菜单外的鼠标按下关闭菜单 ----

    def _start_outside_watch(self) -> None:
        """菜单打开后开始监视菜单外的鼠标按下（仅已挂载的 Windows 托盘）。

        失活关闭只覆盖"点击会抢前台的窗口"；点到不激活的窗口（工具面板、
        悬浮条等）时应用不会失活，菜单会一直挂着。原生规则是"菜单外任何
        鼠标按下都关闭"，这里用 30ms 按键状态轮询补齐，不装全局钩子。
        """
        if sys.platform != "win32" or not self._tray.isVisible():
            return
        if self._outside_watch is None:
            watch = QTimer(self)
            watch.setInterval(_OUTSIDE_POLL_MS)
            watch.timeout.connect(self._check_outside_press)
            self._menu.closed.connect(self._stop_outside_watch)
            self._outside_watch = watch
        self._button_down = False
        self._outside_watch.start()

    def _stop_outside_watch(self) -> None:
        """停止菜单外按键监视。"""
        if self._outside_watch is not None:
            self._outside_watch.stop()

    def _check_outside_press(self) -> None:
        """发现菜单主体之外的鼠标按下时关闭菜单，并转发被留白吞掉的点击。

        菜单窗口四周有看不见的阴影留白，点在留白上的点击会被我们的窗口
        收下而传不到下层窗口；托盘旁边是资源管理器的面板（别的进程），
        库里的留白穿透对它无效。所以留白上的按下要先瞬时关掉菜单，再把
        同一次点击原样重放给下层真正的目标。
        """
        chain = self._menu._chain if isValid(self._menu) else None
        if chain is None or not chain.stack:
            self._stop_outside_watch()
            return
        user32 = ctypes.windll.user32
        pressed = {key for key in _MOUSE_KEYS if user32.GetAsyncKeyState(key) & 0x8000}
        if not pressed:
            self._button_down = False
            return
        if self._button_down:
            return
        self._button_down = True
        pos = QCursor.pos()
        windows = [window for window in chain.stack if isValid(window)]
        if any(window._body_global().contains(pos) for window in windows):
            return
        # 瞬时关闭：不给退场动画留残影，随后马上重放这次点击。
        chain.release(restore=False, animated=False)
        if any(window.geometry().contains(pos) for window in windows):
            key = 0x02 if 0x02 in pressed else 0x04 if 0x04 in pressed else 0x01
            self._replay_after_release(key)

    def _replay_after_release(self, key: int) -> None:
        """把被留白吞掉的点击重放给下层窗口。

        重放不是立刻做：点击相邻图标时本进程的菜单窗口刚收到过真实按下
        又随即销毁，系统的鼠标输入管线要约 300ms 才恢复"正常投递"状态，
        期间注入的点击会被吞掉——表现为对方图标只亮不弹、第二次点击才
        弹。缓冲足够久之后再注入完整的按下加抬起就能一次生效。

        注入前还要把前台让给点击目标所在的资源管理器：托盘菜单弹出时
        本进程借托盘协议取得过前台授权，菜单关闭后授权仍在本进程手里，
        此时注入的点击请求别的进程弹菜单会被系统前台锁定机制拒绝。

        Args:
            key: 被按下的鼠标按键虚拟键。
        """
        down, up = _REPLAY_FLAGS[key]
        user32 = ctypes.windll.user32
        panel = user32.FindWindowW("NotifyIconOverflowWindow", None)
        if panel:
            user32.SetForegroundWindow(panel)
        QTimer.singleShot(_REPLAY_DELAY_MS, lambda: user32.mouse_event(down, 0, 0, 0, 0))
        QTimer.singleShot(
            _REPLAY_DELAY_MS + _REPLAY_GAP_MS, lambda: user32.mouse_event(up, 0, 0, 0, 0)
        )
