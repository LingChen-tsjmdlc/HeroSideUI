"""原生托盘菜单（mac/Linux 共用）：把 HeroUI 语义菜单树转成原生 QMenu。

两个平台共用本模块的转换逻辑（产纯 Qt QMenu，无平台专有代码），差异
只在菜单的呈现主体——mac 由 AppKit 渲染、Linux 由桌面面板渲染：

mac（Qt 6.4+，qtcocoasystemtrayicon.mm）：
- ``QSystemTrayIcon.setContextMenu(QMenu)`` 在 cocoa 平台把 QMenu 转成
  NSMenu 挂到 NSStatusItem 上，由 AppKit 全原生渲染——行高、圆角、
  阴影、勾选、子菜单、快捷键符号（⌘ ⌃ ⌥ ⇧）全部系统绘制，与本库
  HeroUI 风格完全解耦。
- 原生菜单模板：左键或右键点图标都弹菜单（NSStatusItem 标准行为），
  activated 只报告 Trigger/DoubleClick/MiddleClick（无 Context）。

Linux（AppIndicator / StatusNotifierItem 协议）：
- 托盘图标由桌面面板代管，右键时面板经 D-Bus（dbusmenu）把菜单**数据
  树**拉过去、用 GNOME Shell 等面板控件渲染——Qt 的控件行为（悬停展开
  子菜单、快捷键拦截）不适用，交互策略随面板（实测 Ubuntu 24.04：子
  菜单点击展开）。QMenu 的 parent 链必须完整：面板异步拉树时无 parent
  的子菜单可能已被 Python GC，面板拿到残缺树。
- 挂菜单只拦右键；左键/中键照常发 activated（与 mac 的 AppKit 行为不同）。

与 HeroUI 菜单树（ContextMenu 数据格式）的差异处理：
- ContextMenuItem 的五个区域在原生菜单里收敛为「图标 + 文案 + 快捷键」
  三件套；description 拼进文案次要行，其余区域（自定义控件等）降级
  忽略——原生菜单不放自定义控件是各平台 HIG 的地盘。
- 快捷键符号形态（仅 mac）：Qt 在 mac 菜单里 ``Ctrl`` 显示 ⌘、``Meta``
  显示 ⌃。HeroUI 语义（Kbd 的 ctrl/command token）与之相反，做 token
  交换保持两边语义一致；Linux 无符号交换，ctrl 直通 Qt Ctrl。
- color="danger"：文案无法逐项上色（QAction 无独立 palette，QMenu 按
  menu 级渲染）——mac 灰阶降级（NSMenu HIG 不允许语义色），Linux 把
  该行图标染 danger 红保留视觉信号。

非 mac/Linux 平台导入本模块不会炸：平台相关调用全部延迟到运行时。
"""

from __future__ import annotations

import sys

from PySide6.QtGui import QAction, QIcon, QKeySequence
from PySide6.QtWidgets import QMenu

from ...icons import get_icon

# 原生菜单图标渲染尺寸（macOS 状态栏/菜单 17pt 标准行高）。
_MENU_ICON_PX = 18

# Linux 原生菜单 danger 项文字色（HeroUI 语义红，与自绘菜单 danger 一族）。
_DANGER_TEXT_HEX = "#f31260"

# HeroUI 修饰键 token ↔ Qt(mac 菜单显示) 对照表。
# Qt 在 macOS 菜单显示：Ctrl→⌘、Meta→⌃、Alt→⌥、Shift→⇧。
# HeroUI 语义期望：ctrl→⌃(Control)、command/cmd→⌘、alt/option→⌥。
# 所以 HeroUI 的 ctrl 必须喂 Qt 的 Meta，HeroUI 的 command 必须喂 Qt
# 的 Ctrl，其余直通。未列出的键原样返回。
_MODIFIER_SWAPS = {
    "ctrl": "Meta",
    "control": "Meta",
    "command": "Ctrl",
    "cmd": "Ctrl",
    "meta": "Meta",
}

# 不参与交换、直通的修饰键。
_PASSTHROUGH_MODIFIERS = {"shift", "alt", "option"}

# 单键 token → QKeySequence 名称（QKeySequence 直接认 Shift/Alt 等，
# 但 command/cmd 等需要规范化）。只放普通键名——修饰键（ctrl/command/
# meta 等带平台语义的）一律走 _MODIFIER_SWAPS / 直通分支，不进此表：
# mac/Linux 的修饰键落位不同（mac 交换后 ctrl=Meta，Linux 直通 Ctrl），
# 烘焙进查表会让 Linux 分支命中 mac 交换值（已踩过：Linux 菜单快捷键
# 显示成 Meta+O）。
_KEY_TOKENS = {
    "shift": "Shift",
    "alt": "Alt",
    "option": "Alt",
    "opt": "Alt",
    "esc": "Esc",
    "escape": "Esc",
    "tab": "Tab",
    "space": "Space",
    "enter": "Return",
    "return": "Return",
    "backspace": "Backspace",
    "delete": "Del",
    "del": "Del",
    "pgup": "PgUp",
    "pageup": "PgUp",
    "pgdn": "PgDown",
    "pagedown": "PgDown",
    "home": "Home",
    "end": "End",
    "up": "Up",
    "down": "Down",
    "left": "Left",
    "right": "Right",
    "prtsc": "Print",
    "printscreen": "Print",
    "f1": "F1",
    "f2": "F2",
    "f3": "F3",
    "f4": "F4",
    "f5": "F5",
    "f6": "F6",
    "f7": "F7",
    "f8": "F8",
    "f9": "F9",
    "f10": "F10",
    "f11": "F11",
    "f12": "F12",
}


def normalize_shortcut_tokens(shortcut) -> list[str] | None:
    """把菜单项 shortcut 规范化为 QKeySequence 可识别的 token 序列。

    Args:
        shortcut: HeroUI 菜单 shortcut 字段；str（自由文本）或 list[str]。

    Returns:
        规范化 token 列表；自由文本原样单元素返回；None/空返回 None。
    """
    if shortcut is None:
        return None
    if isinstance(shortcut, str):
        text = shortcut.strip()
        return [text] if text else None
    tokens = []
    for key in shortcut:
        text = str(key).strip()
        if text:
            tokens.append(text)
    return tokens or None


def mac_key_sequence(tokens: list[str]) -> QKeySequence | None:
    """把 token 序列转成当前平台原生菜单语义的 QKeySequence。

    token 大小写不敏感。修饰键平台分派：mac 做 HeroUI→Qt(mac) 交换
    （菜单里 Ctrl 显示 ⌘）；Linux/Windows 直通 Qt 标准修饰键（面板
    按文字渲染，无 ⌘ 符号）。普通按键查 _KEY_TOKENS 规范化（f1-f12/
    PgUp 等大小写形式不限），查不到的键名原样交给 QKeySequence——它
    认得 A-Z/0-9 和绝大多数 Qt 键名。

    Args:
        tokens: 快捷键 token 序列，如 ["ctrl", "shift", "N"]。

    Returns:
        可用的 QKeySequence；无有效内容时返回 None。
    """
    if not tokens:
        return None
    # 修饰键平台分派：mac 做 HeroUI→Qt(mac) 交换（ctrl=Meta、command=Ctrl）；
    # Linux/Windows 直通 Qt 标准名（ctrl=Ctrl、command=Ctrl）。修饰键
    # 不进 _KEY_TOKENS 查表——表是平台无关的普通键名，混入交换值会让
    # Linux 命中 mac 落位。
    if is_mac():
        modifier_map = dict(_MODIFIER_SWAPS)
    else:
        modifier_map = {
            "ctrl": "Ctrl",
            "control": "Ctrl",
            "command": "Ctrl",
            "cmd": "Ctrl",
            "meta": "Meta",
        }
    parts = []
    for token in tokens:
        name = token.strip()
        if not name:
            continue
        lowered = name.lower()
        if lowered in modifier_map:
            parts.append(modifier_map[lowered])
        elif lowered in _PASSTHROUGH_MODIFIERS:
            parts.append(name.capitalize() if len(name) > 1 else name)
        elif lowered in _KEY_TOKENS:
            parts.append(_KEY_TOKENS[lowered])
        else:
            parts.append(name)
    if not parts:
        return None
    sequence = QKeySequence("+".join(parts))
    # 解析失败时 count() 为 0。
    return sequence if sequence.count() > 0 else None


def mac_shortcut_text(tokens: list[str]) -> str | None:
    """按 HeroUI token 序列返回 mac 符号形态文案（⌘⌃⌥⇧）。

    供原生菜单兜底与测试对照：QAction 快捷键在 mac 原生菜单本就显示
    符号，此函数用于把「文字形态 shortcut」转成符号形态。

    Args:
        tokens: HeroUI 快捷键 token 序列。

    Returns:
        符号字符串（如 "⌥⌘N"）；无有效内容返回 None。
    """
    if not tokens:
        return None
    symbols = []
    letters = None
    _SYMBOLS = {
        "command": "⌘",
        "cmd": "⌘",
        "ctrl": "⌃",
        "control": "⌃",
        "alt": "⌥",
        "option": "⌥",
        "opt": "⌥",
        "shift": "⇧",
    }
    for token in tokens:
        name = token.strip()
        if not name:
            continue
        lowered = name.lower()
        if lowered in _SYMBOLS:
            symbols.append(_SYMBOLS[lowered])
        elif len(name) == 1:
            letters = name.upper()
        else:
            # 普通键名（Enter/Delete 等）用原词。
            letters = name if letters is None else letters
    if not symbols and letters is None:
        return None
    return "".join(symbols) + (letters or "")


class NativeMenuBuilder:
    """把 HeroUI 菜单数据构建成原生 QMenu（mac/Linux 共用转换逻辑）。

    原生渲染意味着菜单外观不可定制——这正是需求本意（「用 Mac 原风格，
    不要我们这一套」）；本类的职责是数据转换与信号桥接：
    - QAction.triggered → 每项的键回调
    - 勾选态（is_checked）→ QAction.checkable + setChecked
    - show_divider → addSeparator
    - children → QMenu 子菜单（多级不限）
    - is_disabled → QAction.setEnabled(False)
    - color="danger" → 原生菜单无法逐项上色（QAction 无独立 palette，
      QMenu 按 menu 级 palette 渲染）：mac/Linux 统一降级为灰阶文案；
      Linux 侧额外把该行图标染成 danger 红（图标是我们渲染的 pixmap，
      可控）保留视觉警示。NSMenu 的模板图标会被系统反色，mac 不染。
    """

    def __init__(self, tray):
        """绑定托盘壳以复用其动作回调。

        Args:
            tray: 持有原生菜单的 SystemTray 实例；菜单动作通过
                tray 的 menu action 语义转发（键回调）。
        """
        self._tray = tray

    def build(self, items) -> QMenu:
        """构建或重建原生 QMenu。

        Args:
            items: HeroUI 菜单项或分组序列（dict / ContextMenuItem /
                ContextMenuSection / str / tuple 均可）。

        Returns:
            新建的 QMenu；由调用方持有并 setContextMenu 给托盘。
        """
        self._preload_remote_icons(items)
        # parent 必须挂：Linux 下面板经 D-Bus 异步拉取菜单树，无 parent
        # 的 QMenu 只被 Python 侧引用持有——build 返回后局部子菜单可能
        # 已被 GC，面板拉到残缺树（表现为子菜单打不开/整树为空）。挂上
        # parent 后 Qt 对象树兜底保活，与 Python 引用无关。
        menu = QMenu()
        self._fill(menu, items, level=0)
        return menu

    @staticmethod
    def _preload_remote_icons(items, timeout_ms: int = 3000) -> None:
        """同步预加载菜单用到的远程 Iconify 图标。

        ``mdi:xxx`` 这类远程名走 iconify 在线 API 异步下载；原生 QMenu
        的图标在构建时快照成 pixmap，异步下载完成后**不会自动刷新**
        （转成 NSMenu 后更是完全脱离 Qt 控件树）——不预加载就是空白。
        这里在构建前用 client.load().wait() 同步等一轮，失败（离线/
        名字错误）不阻塞，按现有行为渲染空图标。已有磁盘缓存的图标
        立即返回，不做网络请求。

        Args:
            items: 菜单项或分组序列（与 build 相同格式）。
            timeout_ms: 整批下载的最长等待毫秒数。
        """
        names: list[str] = []

        def collect(values) -> None:
            """递归收集序列中的图标名。"""
            for value in values or []:
                if isinstance(value, dict):
                    icon = value.get("icon")
                    if isinstance(icon, str) and ":" in icon and not icon.startswith("herosideui:"):
                        names.append(icon)
                    collect(value.get("children") or [])
                elif isinstance(value, ContextMenuItem):
                    icon = value._values.get("icon")
                    if isinstance(icon, str) and ":" in icon and not icon.startswith("herosideui:"):
                        names.append(icon)
                    collect(value.children())

        try:
            from ..context_menu import ContextMenuItem
        except ImportError:
            return

        collect(items)
        if not names:
            return
        # 内置别名（foo--bar 形式）已在本地，无需网络；只挑远程名。
        from ...icons import resolve_icon

        remote = []
        for name in dict.fromkeys(names):
            try:
                resolved = resolve_icon(name)
            except Exception:
                continue
            if ":" in resolved and not resolved.startswith("herosideui:"):
                remote.append(name)
        if not remote:
            return
        try:
            from pyside_iconify.network.client import default_client

            client = default_client()
            if client.is_offline():
                return
            request = client.load(remote)
            request.wait(timeout_ms=timeout_ms)
        except Exception:
            # 网络失败不阻塞菜单构建：图标保持空（与旧行为一致）。
            pass

    def _fill(self, menu: QMenu, items, level: int) -> None:
        """递归填充一层菜单。

        Args:
            menu: 待填充的 QMenu。
            items: 当前层条目序列。
            level: 当前深度（根层为 0）。
        """
        from ..context_menu import ContextMenuItem, ContextMenuSection

        for raw in items or []:
            if isinstance(raw, ContextMenuSection):
                # 分组标题转成原生 disabled 标题行。
                title = raw.title() or ""
                if title:
                    heading = menu.addAction(title)
                    heading.setEnabled(False)
                self._fill(menu, raw.items(), level=level)
                if getattr(raw, "_show_divider", False):
                    menu.addSeparator()
                continue
            if isinstance(raw, ContextMenuItem):
                entry = raw
                children = entry.children()
                key = entry.key()
                text = self._item_text(entry)
                icon = self._item_icon(entry)
                shortcut = self._item_shortcut(entry)
                checked = bool(getattr(entry, "_selected", False))
                enabled = not entry.is_disabled()
                divider = bool(getattr(entry, "_show_divider", False))
            elif isinstance(raw, dict):
                key = raw.get("key") or raw.get("content")
                if not isinstance(key, str) or not key:
                    continue
                children = raw.get("children") or []
                text = self._dict_text(raw)
                icon = raw.get("icon")
                tokens = normalize_shortcut_tokens(raw.get("shortcut"))
                shortcut = mac_key_sequence(tokens) if tokens else None
                checked = bool(raw.get("is_checked"))
                enabled = not bool(raw.get("is_disabled"))
                divider = bool(raw.get("show_divider"))
            elif isinstance(raw, str):
                key, text, children = raw, raw, []
                icon = shortcut = None
                checked, enabled, divider = False, True, False
            elif isinstance(raw, tuple) and len(raw) == 2:
                key, text = raw
                children = []
                icon = shortcut = None
                checked, enabled, divider = False, True, False
            else:
                continue
            if children:
                # parent 挂到当前层菜单：同 build() 的保活理由——面板
                # 异步拉树时子菜单不能依赖 Python 引用存活。
                submenu = QMenu(text, menu)
                self._fill(submenu, children, level=level + 1)
                action = menu.addMenu(submenu)
                action.setEnabled(enabled)
                if icon:
                    action.setIcon(self._render_icon(icon))
            else:
                action = QAction(text, menu)
                action.setData(key)
                action.setEnabled(enabled)
                color = (
                    raw.get("color")
                    if isinstance(raw, dict)
                    else (getattr(entry, "_values", {}) or {}).get("color")
                )
                if color and not isinstance(color, str):
                    color = None
                danger = color == "danger"
                if icon:
                    action.setIcon(self._render_icon(icon, danger=danger and is_linux()))
                elif danger and is_linux():
                    # 无图标时给一个红色圆点占位，保持 danger 行有视觉信号。
                    action.setIcon(self._danger_dot_icon())
                if shortcut is not None and shortcut.count() > 0:
                    # 只显示 key equivalent，不真注册拦截（托盘菜单的
                    # 快捷键是视觉指示；真拦截走应用级 QShortcut）。
                    # 不要设 ShortcutContext：cocoa 转 NSMenu 时按默认
                    # context 读取快捷键渲染 ⌘ 符号，设了 WidgetShortcut
                    # 反而不显示。
                    action.setShortcut(shortcut)
                if raw.get("is_checked") if isinstance(raw, dict) else checked:
                    action.setCheckable(True)
                    action.setChecked(checked)
                action.triggered.connect(lambda _=False, k=key: self._on_action(k))
                menu.addAction(action)
            if divider:
                menu.addSeparator()

    # ---- 节点读取 ----

    @staticmethod
    def _dict_text(raw: dict) -> str:
        """读取 dict 菜单项文案（主文案 + 描述拼合）。

        Args:
            raw: dict 菜单项。

        Returns:
            原生菜单文案。
        """
        text = raw.get("content") or raw.get("label") or raw.get("title") or ""
        description = raw.get("description")
        if description:
            return f"{text} — {description}"
        return text

    @staticmethod
    def _item_text(entry) -> str:
        """读取菜单项文案（主文案 + 描述折行拼合）。

        Args:
            entry: ContextMenuItem。

        Returns:
            原生菜单文案。
        """
        content = entry._values.get("content")
        text = content if isinstance(content, str) else entry.key()
        description = getattr(entry, "_description", "")
        if description:
            return f"{text} — {description}"
        return text

    @staticmethod
    def _item_icon(entry):
        """读取菜单项图标名。

        Args:
            entry: ContextMenuItem。

        Returns:
            图标名或 None。
        """
        value = entry._values.get("icon")
        if isinstance(value, str):
            return value
        return None

    @staticmethod
    def _item_shortcut(entry):
        """读取菜单项快捷键并转成 mac QKeySequence。

        Args:
            entry: ContextMenuItem。

        Returns:
            QKeySequence 或 None。
        """
        value = entry._values.get("shortcut")
        tokens = normalize_shortcut_tokens(value)
        if tokens is None:
            return None
        return mac_key_sequence(tokens)

    @staticmethod
    def _render_icon(icon, danger: bool = False) -> QIcon:
        """渲染菜单行图标。

        Args:
            icon: IconSource。
            danger: True 时整图标染 danger 红（Linux 原生菜单的 danger
                视觉信号；文案无法逐项上色的降级路径）。

        Returns:
            QIcon。
        """
        base = get_icon(icon, size=_MENU_ICON_PX)
        if not danger:
            return base
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap

        tinted = QPixmap(_MENU_ICON_PX, _MENU_ICON_PX)
        tinted.fill(Qt.GlobalColor.transparent)
        painter = QPainter(tinted)
        painter.drawPixmap(0, 0, base.pixmap(_MENU_ICON_PX, _MENU_ICON_PX))
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
        painter.fillRect(tinted.rect(), QColor(_DANGER_TEXT_HEX))
        painter.end()
        return QIcon(tinted)

    @staticmethod
    def _danger_dot_icon() -> QIcon:
        """无图标 danger 项的红色圆点占位图标。"""
        from PySide6.QtCore import QPointF, Qt
        from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap

        pm = QPixmap(_MENU_ICON_PX, _MENU_ICON_PX)
        pm.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(_DANGER_TEXT_HEX)))
        painter.setBrush(QColor(_DANGER_TEXT_HEX))
        center = QPointF(_MENU_ICON_PX / 2, _MENU_ICON_PX / 2)
        painter.drawEllipse(center, 3.5, 3.5)
        painter.end()
        return QIcon(pm)

    def _on_action(self, key: str) -> None:
        """把原生菜单动作转发给托盘壳。

        Args:
            key: 被激活菜单项的键。
        """
        tray = self._tray
        if tray is None:
            return
        handler = getattr(tray, "_on_native_menu_action", None)
        if handler is not None:
            handler(key)


def is_mac() -> bool:
    """判断当前是否 macOS 平台。

    Returns:
        sys.platform 是否为 darwin。
    """
    return sys.platform == "darwin"


def is_linux() -> bool:
    """判断当前是否 Linux 平台。

    Linux 桌面（GNOME/KDE 等）托盘走 AppIndicator/StatusNotifierItem
    协议：面板代管图标与菜单，右键时面板向应用请求菜单——与 mac 的
    NSStatusItem「面板消费点击」模型同构，原生菜单语义适用。

    Returns:
        sys.platform 是否为 linux。
    """
    return sys.platform.startswith("linux")


__all__ = [
    "NativeMenuBuilder",
    "is_linux",
    "is_mac",
    "mac_key_sequence",
    "mac_shortcut_text",
    "normalize_shortcut_tokens",
]
