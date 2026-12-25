"""全局主题管理器：auto/light/dark 三模式、一键切换与系统主题实时跟随。"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication
from shiboken6 import isValid

from ..themes.theme_values import get_background, get_foreground
from ._registry import WidgetRegistry
from ._theme_update import DeferredThemeUpdates

VALID_MODES = ("auto", "light", "dark")
VALID_THEMES = ("light", "dark")

# 全局调色板同步涉及的颜色组与角色，还原时逐组写回
_PALETTE_GROUPS = (
    QPalette.ColorGroup.Active,
    QPalette.ColorGroup.Inactive,
    QPalette.ColorGroup.Disabled,
)
_PALETTE_ROLES = (QPalette.ColorRole.Window, QPalette.ColorRole.WindowText)


def _apply_app_palette(app: QApplication, palette: QPalette) -> None:
    """更新应用调色板，并同步受全局样式表影响的控件。

    Args:
        app: 当前 Qt 应用。
        palette: 要应用的调色板。
    """
    app.setPalette(palette)
    if not app.styleSheet():
        return

    # 宿主全局 QSS 会阻断调色板继承，需要让 Qt 重新解析。
    event = QEvent(QEvent.Type.ApplicationPaletteChange)
    for widget in app.allWidgets():
        if isValid(widget) and (
            widget.isWindow() or widget.testAttribute(Qt.WidgetAttribute.WA_StyleSheet)
        ):
            app.sendEvent(widget, event)


class ThemeProvider(QObject):
    """全局主题管理器（单例）。

    Note:
        组件 theme="auto" 自动注册并跟随全局切换；"light"/"dark" 硬锁不注册。
        register 使用 weakref，组件销毁时自动清理。
    """

    # 当实际生效主题变化时发射 ("light" / "dark")
    theme_changed = Signal(str)

    # 当模式（用户设定）变化时发射 ("auto" / "light" / "dark")
    mode_changed = Signal(str)

    _instance: ThemeProvider | None = None

    def __init__(self):
        """初始化主题模式、系统检测结果与组件弱引用集合。"""
        super().__init__()

        self._mode: str = "auto"
        self._current_theme: str = self._detect_system_theme()

        # 弱引用登记簿：组件销毁后自动剔除，C++ 已删对象广播时自动注销
        self._widgets = WidgetRegistry("ThemeProvider")
        self._broadcast_theme: str | None = None
        self._deferred = DeferredThemeUpdates(self)

        # 是否在主题变化时自动同步 QApplication 全局 palette
        # 默认开启 → 用户写普通 QWidget/QMainWindow 也能开箱即用
        self._auto_app_palette: bool = True
        # 首次改动前 Window/WindowText 在各颜色组的画刷，release_app_palette 据此还原
        self._original_palette: (
            dict[tuple[QPalette.ColorGroup, QPalette.ColorRole], QBrush] | None
        ) = None
        # release 前的自动同步开关，acquire 时恢复；None 表示未处于释放状态
        self._auto_before_release: bool | None = None

        # 监听系统主题变化（Qt 6.5+ 提供 colorSchemeChanged）
        self._connect_system_signals()

        # 立刻把当前主题同步到 app palette（让首屏背景就是对的）
        self._sync_app_palette()

    # ============================================================
    # 单例
    # ============================================================

    @classmethod
    def instance(cls) -> ThemeProvider:
        """获取全局单例，首次调用懒初始化并触发 core 基础设施启动。

        Returns:
            ThemeProvider 单例。

        Note:
            启动钩子见 core/_boot.py；钩子必须在 _instance 赋值后调用，
            避免兄弟模块初始化时的无限递归。
        """
        if cls._instance is None:
            cls._instance = ThemeProvider()
            from ._boot import ensure_core_ready

            ensure_core_ready()
        return cls._instance

    @classmethod
    def peek(cls) -> ThemeProvider | None:
        """返回已存在的单例；尚未创建时返回 None，不触发初始化。"""
        return cls._instance

    # ============================================================
    # 公共属性
    # ============================================================

    @property
    def mode(self) -> str:
        """当前模式：'auto' | 'light' | 'dark'"""
        return self._mode

    @property
    def current_theme(self) -> str:
        """返回当前实际生效的主题。

        Returns:
            "light" 或 "dark"；auto 模式时取系统检测结果。
        """
        return self._current_theme

    # ============================================================
    # 公共方法
    # ============================================================

    def set_mode(self, mode: str) -> None:
        """设置主题模式并广播给已注册组件。

        Args:
            mode: "auto"（跟随系统）、"light" 或 "dark"。
        """
        if mode not in VALID_MODES:
            raise ValueError(f"Invalid mode: {mode!r}, expected one of {VALID_MODES}")

        if mode == self._mode:
            return

        self._mode = mode
        self.mode_changed.emit(mode)
        self._refresh_theme()

    def toggle(self) -> None:
        """在 light 与 dark 间反转；切换后退出 auto 模式。"""
        new_mode = "dark" if self._current_theme == "light" else "light"
        self.set_mode(new_mode)

    def register(self, widget) -> None:
        """注册组件以跟随全局主题切换。

        Args:
            widget: 需提供 set_theme(theme) 方法；推荐同时实现
                _apply_provider_theme(theme) 供广播路径使用。

        Note:
            新登记的组件通常刚在构造函数里按当前主题建好，此时再推一次主题
            会白跑一遍完整的样式与布局重算。这里只登记，仅在组件当前主题与
            全局主题不一致时才补推一次，保证不会残留旧主题。
        """
        if not hasattr(widget, "set_theme"):
            raise TypeError(
                f"Widget {widget!r} has no set_theme() method, cannot register to ThemeProvider"
            )
        self._widgets.add(widget)
        # 组件已按当前主题构建则无需重算；只有主题确实不一致时才同步一次
        if self._theme_pending(widget):
            self._widgets.broadcast_to(
                widget, lambda w: self._push_theme_to_widget(w, self._current_theme)
            )

    def _theme_pending(self, widget) -> bool:
        """判断组件的有效主题是否落后于全局主题。

        Args:
            widget: 已登记的组件。

        Returns:
            需要补推主题时为 True。组件没有可读的主题状态时按需要补推处理。
        """
        current = getattr(widget, "_theme", None)
        if current is None:
            return True
        return current != self._current_theme

    def unregister(self, widget) -> None:
        """从主题管理器中移除组件"""
        self._widgets.discard(widget)
        self._deferred.discard(widget)

    def is_registered(self, widget) -> bool:
        """检查组件是否已注册"""
        return widget in self._widgets

    @property
    def registered_count(self) -> int:
        """当前已注册组件数量（活动引用）"""
        return len(self._widgets)

    # ============================================================
    # 系统检测
    # ============================================================

    def _detect_system_theme(self) -> str:
        """检测系统亮暗色：优先 Qt 6.5+ colorScheme()，回退 QPalette 亮度。"""
        app = QApplication.instance() or QGuiApplication.instance()
        if app is not None:
            # Qt 6.5+ 提供原生 colorScheme()
            style_hints = app.styleHints()
            if hasattr(style_hints, "colorScheme"):
                scheme = style_hints.colorScheme()
                if scheme == Qt.ColorScheme.Dark:
                    return "dark"
                if scheme == Qt.ColorScheme.Light:
                    return "light"
                # ColorScheme.Unknown → 退回 palette 判断

            # 回退方案：用 QPalette 亮度判断
            palette = app.palette()
            bg = palette.color(QPalette.ColorRole.Window)
            return "dark" if bg.lightness() < 128 else "light"

        return "light"

    def _connect_system_signals(self) -> None:
        """连接系统主题变化信号（Qt 6.5+）"""
        app = QApplication.instance() or QGuiApplication.instance()
        if app is None:
            return

        style_hints = app.styleHints()
        if hasattr(style_hints, "colorSchemeChanged"):
            try:
                style_hints.colorSchemeChanged.connect(self._on_system_theme_changed)
            except (AttributeError, TypeError):
                # 老版本 Qt 没有这个信号
                pass

    def _on_system_theme_changed(self, *args) -> None:
        """系统主题变化回调（仅在 auto 模式下生效）"""
        if self._mode == "auto":
            self._refresh_theme()

    # ============================================================
    # 内部：重新计算并广播主题
    # ============================================================

    def _resolve_current_theme(self) -> str:
        """根据 mode 计算实际主题"""
        if self._mode == "auto":
            return self._detect_system_theme()
        return self._mode  # "light" or "dark"

    def _refresh_theme(self) -> None:
        """重算 current_theme，如有变化则广播给所有已注册组件"""
        new_theme = self._resolve_current_theme()
        if new_theme == self._current_theme:
            return

        self._current_theme = new_theme

        # 先同步 QApplication 全局 palette,再广播给组件。
        # 原因: 部分组件(如 ScrollShadow 的 _fade_color)在 _apply_provider_theme
        # 里会读 self.palette().color(Window) —— 它会继承自 QApplication palette,
        # 必须先把 QApplication palette 设成新主题的值,组件读到才是正确的。
        # 顺序反了会导致组件读到旧主题色一帧。
        if self._auto_app_palette:
            self._sync_app_palette()

        # 广播给所有已注册组件
        previous = self._broadcast_theme
        self._broadcast_theme = new_theme
        self._deferred.begin()
        try:
            self._widgets.broadcast(lambda w: self._schedule_theme(w, new_theme))
        finally:
            self._broadcast_theme = previous
            self._deferred.end()

        if self._current_theme == new_theme:
            self.theme_changed.emit(new_theme)

    def _schedule_theme(self, widget, theme: str) -> None:
        """可见组件同步写入，滚动视口外的组件分批更新。

        Args:
            widget: 已注册的目标组件。
            theme: 当前有效主题。
        """
        if theme != self._current_theme:
            return
        if not self._theme_pending(widget):
            self._deferred.discard(widget)
        elif not self._deferred.defer(widget):
            self._deferred.discard(widget)
            self._push_theme_to_widget(widget, theme)

    def _sync_app_palette(self) -> None:
        """把当前主题同步到 QApplication 全局 palette（仅 Window/WindowText）。

        Note:
            使未注册的原生窗口也跟随主题；不碰 Base/Text/Button 等 role，
            避免干预组件自绘与原生按钮。
        """
        app = QApplication.instance()
        if app is None:
            return

        theme = self._current_theme
        bg, fg = get_background(theme, mark=False), get_foreground(theme, mark=False)

        pal = app.palette()
        if self._original_palette is None:
            self._original_palette = {
                (group, role): pal.brush(group, role)
                for group in _PALETTE_GROUPS
                for role in _PALETTE_ROLES
            }
        pal.setColor(QPalette.ColorRole.Window, QColor(bg))
        pal.setColor(QPalette.ColorRole.WindowText, QColor(fg))
        _apply_app_palette(app, pal)

    def release_app_palette(self) -> None:
        """停止同步，并按颜色组还原 Window/WindowText 的首次改动前的值。

        Note:
            只写回这两个角色，宿主后来改动的其他角色保持不变。
            未改动过调色板时只停止同步。
        """
        if self._auto_before_release is None:
            self._auto_before_release = self._auto_app_palette
        self._auto_app_palette = False
        app = QApplication.instance()
        if app is None or self._original_palette is None:
            return
        pal = app.palette()
        for (group, role), brush in self._original_palette.items():
            pal.setBrush(group, role, brush)
        _apply_app_palette(app, pal)
        self._original_palette = None

    def acquire_app_palette(self) -> None:
        """恢复 release_app_palette 之前的同步开关，并按当前主题重新同步。

        Note:
            未释放过时不做任何事，不会覆盖用户用 set_auto_app_palette 设定的开关。
        """
        if self._auto_before_release is None:
            return
        self._auto_app_palette = self._auto_before_release
        self._auto_before_release = None
        if self._auto_app_palette:
            self._sync_app_palette()

    def set_auto_app_palette(self, enabled: bool) -> None:
        """开关"主题变化时自动同步 QApplication palette"。

        Args:
            enabled: False 时 ThemeProvider 不再改全局 palette。
        """
        self._auto_before_release = None  # 显式设置优先于 release 前的旧值
        self._auto_app_palette = bool(enabled)
        if self._auto_app_palette:
            self._sync_app_palette()

    def _push_theme_to_widget(self, widget, theme: str) -> None:
        """推送主题，父容器已同步的子件跳过本轮重复通知。

        Args:
            widget: 已注册的目标组件。
            theme: 当前有效主题。
        """
        if self._broadcast_theme == theme and getattr(widget, "_theme", None) == theme:
            return
        if hasattr(widget, "_apply_provider_theme"):
            widget._apply_provider_theme(theme)
        else:
            widget.set_theme(theme)

    # ============================================================
    # 测试用：重置单例（仅用于单元测试）
    # ============================================================

    @classmethod
    def _reset_for_test(cls) -> None:
        """重置单例。仅供测试使用。"""
        if cls._instance is not None:
            cls._instance._deferred.clear()
            cls._instance._widgets.clear()
            cls._instance.deleteLater()
        cls._instance = None
