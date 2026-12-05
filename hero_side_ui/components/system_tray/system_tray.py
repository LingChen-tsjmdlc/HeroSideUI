"""包装 QSystemTrayIcon 的系统托盘壳。

系统托盘的本体（图标绘制、悬浮提示、点击行为）归操作系统；本组件只做
图标注入、触发器分发和"在正确的时机弹 ContextMenu"。菜单能力整层复用
ContextMenu，托盘是它的瘦子。
"""

from __future__ import annotations

import ctypes
import sys
import weakref

from PySide6.QtCore import QObject, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QCursor, QGuiApplication, QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QWidget
from shiboken6 import isValid

from ..._shared.brand import brand_image
from ...core import ThemeProvider
from ...icons import IconSource, get_icon
from ..context_menu import ContextMenu
from ..popover import Popover, PopoverContent
from ..text import Text
from ._trigger import (
    DoubleClickResolver,
    NONE,
    OPEN_MENU,
    guard_menu_entry,
    normalize_trigger,
    snapshot_to_trigger,
    validate_action,
    split_trigger,
)

_MENU_ON_CHOICES = ("left", "right", "both", None)

# Windows 任务栏托盘图标的目标尺寸（系统按 DPI 选 16/20/24），渲染一版全尺寸
# 交给系统缩放，保证高分屏下清晰。
_TRAY_ICON_PX = 64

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
        preview=None,
        parent: QObject | None = None,
    ):
        """初始化托盘壳并建立触发器绑定。

        Args:
            icon: 托盘图标；Iconify 名、内置名或文件路径。None 用内置默认图标。
            tooltip: 悬浮提示；None 不设置。
            items: 菜单项或分组序列，格式与 ContextMenu 一致。
            menu: 自建 ContextMenu 实例；与 items 二选一，同传时以 menu 为准并告警。
            menu_on: 快捷菜单绑定：left / right / both / None；None 交给 bind() 接管。
            binds: 触发器到动作的初始绑定表，等价于逐个 bind()。
            menu_size: 自建菜单的尺寸档位，默认 sm。托盘菜单贴着系统原生菜单
                （行高紧凑、字号 12-13px），应用内 md 档在托盘旁边显得肥大；
                仅自建菜单生效，外部 menu= 实例的档位归调用方管。
            menu_shortcut_labels: 自建菜单的数组快捷键是否用可读文字名渲染；
                False 用符号或图标形态。仅自建菜单生效。
            preview: 悬停托盘图标弹出的预览内容（文字或控件）。传入后组件
                轮询鼠标位置检测悬停，弹出自定义浮层替代系统原生提示；
                仍想保留原生提示就别传 preview、只设 tooltip。
            parent: 生命周期所有者。

        Raises:
            ValueError: menu_on、binds 键或菜单入口守卫校验失败。
            TypeError: binds 的键或动作类型不合法。
        """
        super().__init__(parent)
        if menu_on not in _MENU_ON_CHOICES:
            raise ValueError(f"menu_on must be one of {list(_MENU_ON_CHOICES)}")
        if menu is not None and items:
            import warnings

            warnings.warn("both menu and items given; using menu and ignoring items", stacklevel=2)
        self._external_menu = menu is not None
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
        if menu_on == "right":
            self._binds["right"] = OPEN_MENU
        elif menu_on == "left":
            self._binds["left"] = OPEN_MENU
        elif menu_on == "both":
            self._binds["left"] = OPEN_MENU
            self._binds["right"] = OPEN_MENU
        for trigger, action in (binds or {}).items():
            self.bind(trigger, action)
        guard_menu_entry(self._binds, self._has_items())
        ThemeProvider.instance().register(self)

    # ---- 公开 API ----

    @staticmethod
    def is_available() -> bool:
        """预检当前系统是否支持托盘。

        Returns:
            QSystemTrayIcon.isSystemTrayAvailable() 的结果。
        """
        return QSystemTrayIcon.isSystemTrayAvailable()

    def show(self) -> None:
        """把图标挂上系统托盘。

        系统不支持托盘时发 Python warning，不崩溃。
        """
        if not self.is_available():
            import warnings

            warnings.warn("system tray is not available on this platform. \n 此系统平台还不支持托盘这个组件。", stacklevel=2)
            return
        self._tray.show()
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
        if self._external_menu:
            raise RuntimeError(
                "set_items() is unavailable when the tray uses an external menu= instance \n 当托盘使用外部菜单等于 instance 时，Set_items（）不可用"
            )
        self._menu.set_items(items)
        guard_menu_entry(self._binds, self._has_items())

    def menu(self) -> ContextMenu:
        """返回托盘正在使用的 ContextMenu 引用。

        Returns:
            托盘菜单的 ContextMenu 实例。
        """
        return self._menu

    def bind(self, trigger: str, action) -> None:
        """绑定或覆盖一个触发器动作。

        Args:
            trigger: 触发器描述符，语法 [修饰键+]按键[@双击]。
            action: "open_menu"、"none" 或可调用对象。

        Raises:
            ValueError / TypeError: 触发器或动作非法；或覆盖后违反菜单入口守卫。
        """
        normalized = normalize_trigger(trigger)
        validate_action(action)
        next_binds = dict(self._binds)
        if action == NONE:
            next_binds[normalized] = NONE
        else:
            next_binds[normalized] = action
        guard_menu_entry(next_binds, self._has_items())
        self._binds = next_binds

    def unbind(self, trigger: str) -> None:
        """移除一个触发器绑定。

        Args:
            trigger: 触发器描述符。

        Raises:
            ValueError / TypeError: 触发器非法或移除后违反菜单入口守卫。
        """
        normalized = normalize_trigger(trigger)
        next_binds = dict(self._binds)
        next_binds.pop(normalized, None)
        guard_menu_entry(next_binds, self._has_items())
        self._binds = next_binds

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

    # ---- 内部实现 ----

    def _start_hover_watch(self) -> None:
        """开始轮询鼠标位置检测托盘图标悬停。

        QSystemTrayIcon 没有 hover 事件，只能定时比对鼠标坐标与图标
        矩形。图标收在未展开的溢出区里时 geometry 无效，此时自然跳过。
        """
        if sys.platform != "win32" or not self._tray.isVisible():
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

    def _show_preview_if_still_hovering(self) -> None:
        """延迟期满后确认鼠标仍在图标上才真正弹出预览。"""
        if self._preview_value is None or not self._hover_inside:
            return
        anchor = self._tray.geometry()
        if anchor is None or not anchor.isValid() or not anchor.contains(QCursor.pos()):
            return
        if not self._tray.isVisible():
            return
        if isValid(self._menu) and self._menu.is_open():
            # 菜单开着时不弹预览，避免盖住菜单。
            return
        if self.preview_visible():
            # 已在显示：绝不能走 close_preview——它会把 _hover_inside
            # 重置为 False，下一拍轮询误判为「新进入」再排一次延迟，
            # 形成「杀浮层→重开」的半秒周期闪烁循环。
            return
        self._ensure_anchor(anchor)
        if self._preview_popup is None:
            popup = Popover(
                shadow="sm",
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
        if self._external_menu:
            return bool(self._menu.items())
        entries = getattr(self._menu, "_entries", None)
        return bool(entries)

    def _render_icon(self, icon: IconSource | None, *, theme: str | None = None) -> QIcon:
        """渲染托盘图标；None 时使用 HeroSideUI 品牌标志。

        品牌标志与 SplashScreen 示例同源（蓝色圆角方块 + 白色双竖条
        横档），带白色图案，任务栏明暗两种背景下都可读，不随主题切换。

        Args:
            icon: 图标来源；None 用品牌标志。
            theme: 预留的主题参数；品牌标志不随主题变化。

        Returns:
            渲染好的 QIcon。
        """
        if icon is None:
            image = brand_image(_TRAY_ICON_PX, device_pixel_ratio=2.0)
            return QIcon(QPixmap.fromImage(image))
        return get_icon(icon, size=_TRAY_ICON_PX)

    def _on_activated(self, reason) -> None:
        """处理托盘激活：快照修饰键后交给双击判别器。

        Args:
            reason: QSystemTrayIcon.ActivationReason。
        """
        # Qt 语义：Trigger=左键单击、DoubleClick=左键双击、Context=右键、
        # MiddleClick=中键。右键没有独立的系统双击事件，右键双击触发器
        # 会在两次 Context 到来时由判别器合成。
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
        """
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
        QTimer.singleShot(
            _REPLAY_DELAY_MS, lambda: user32.mouse_event(down, 0, 0, 0, 0)
        )
        QTimer.singleShot(
            _REPLAY_DELAY_MS + _REPLAY_GAP_MS, lambda: user32.mouse_event(up, 0, 0, 0, 0)
        )
