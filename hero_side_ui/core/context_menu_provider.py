"""路由文本组件的统一右键菜单，不依赖具体菜单组件。"""

from __future__ import annotations

import weakref
from collections.abc import Callable
from typing import ClassVar

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QApplication, QLabel, QLineEdit, QPlainTextEdit, QTextEdit, QWidget
from shiboken6 import isValid

from .._shared.menus.context_menu_config import TEXT_MENU_DEFAULTS
from ._app_events import register_app_events, unregister_app_events

_MENU_EVENTS = (QEvent.Type.ContextMenu, QEvent.Type.KeyPress)


class ContextMenuProvider(QObject):
    """统一管理文本菜单的自动启用、局部策略和显式菜单优先级。

    库内文本控件自动登记；原生文本控件可用 register() 显式接入。
    set_policy() 可作用于单个控件或整个复合组件。
    """

    _instance = None
    _factory: Callable | None = None
    _targets: ClassVar = weakref.WeakSet()
    _policies: ClassVar = weakref.WeakKeyDictionary()
    _claims: ClassVar = weakref.WeakKeyDictionary()
    _options: ClassVar = dict(TEXT_MENU_DEFAULTS)

    def __init__(self, app):
        """创建由应用持有的事件路由器。

        Args:
            app: 当前 QApplication。
        """
        super().__init__(app)
        self._renderer = None
        self._enabled = False
        app.aboutToQuit.connect(self.disable_global)

    @classmethod
    def register(cls, widget: QWidget) -> None:
        """登记需要自动菜单的文本控件。

        Args:
            widget: QLabel、QLineEdit、QTextEdit 或 QPlainTextEdit。

        Raises:
            TypeError: 控件不支持标准文本操作。
        """
        if not isinstance(widget, (QLabel, QLineEdit, QTextEdit, QPlainTextEdit)):
            raise TypeError("widget must be a supported Qt text widget")
        cls._targets.add(widget)

    @classmethod
    def unregister(cls, widget: QWidget) -> None:
        """撤销文本控件的自动菜单登记。

        Args:
            widget: 已登记的文本控件。
        """
        cls._targets.discard(widget)
        cls._close_current()

    @classmethod
    def set_policy(cls, widget: QWidget, policy: str = "auto") -> None:
        """设置控件及其后代的菜单策略。

        Args:
            widget: 文本控件或 Input 等复合组件。
            policy: auto 使用统一菜单，native 恢复原生，disabled 禁止菜单。
                auto 会清除局部覆盖并继承最近祖先的策略。

        Raises:
            TypeError: widget 不是 QWidget。
            ValueError: policy 不在支持范围内。
        """
        if not isinstance(widget, QWidget):
            raise TypeError("widget must be a QWidget")
        if policy not in ("auto", "native", "disabled"):
            raise ValueError("policy must be auto, native or disabled")
        if policy == "auto":
            cls._policies.pop(widget, None)
        else:
            cls._policies[widget] = policy
        cls._close_current()

    @classmethod
    def policy(cls, widget: QWidget) -> str:
        """读取最近祖先生效的菜单策略。

        Args:
            widget: 待读取的控件。

        Returns:
            auto、native 或 disabled。
        """
        current = widget
        while current is not None and isValid(current):
            if current in cls._policies:
                return cls._policies[current]
            current = current.parentWidget()
        return "auto"

    @classmethod
    def apply_global(cls) -> None:
        """启用应用级菜单路由，可重复调用。"""
        app = QApplication.instance()
        if app is None:
            raise RuntimeError("create a QApplication before enabling text context menus")
        if cls._instance is None or not isValid(cls._instance):
            cls._instance = cls(app)
        router = cls._instance
        if not router._enabled:
            register_app_events(app, _MENU_EVENTS, router.eventFilter)
            router._enabled = True

    @classmethod
    def disable_global(cls) -> None:
        """移除路由并释放自动菜单，保留控件登记与局部策略。"""
        router = cls._instance
        if router is None or not isValid(router):
            return
        app = QApplication.instance()
        if app is not None and isValid(app) and router._enabled:
            unregister_app_events(app, _MENU_EVENTS)
        router._enabled = False
        if router._renderer is not None:
            renderer, router._renderer = router._renderer, None
            renderer.dispose()
            renderer.deleteLater()

    @classmethod
    def _close_current(cls):
        """在策略变化时结束现有自动菜单会话。"""
        router = cls._instance
        if router is not None and isValid(router) and router._renderer is not None:
            router._renderer.close()

    @classmethod
    def _set_options(cls, options=None):
        """替换已校验的全局选项，后续弹出使用新菜单。

        Args:
            options: 完整菜单配置；None 表示恢复默认值。
        """
        cls._options = dict(TEXT_MENU_DEFAULTS if options is None else options)
        router = cls._instance
        if router is not None and isValid(router) and router._renderer is not None:
            renderer, router._renderer = router._renderer, None
            renderer.dispose()
            renderer.deleteLater()

    @classmethod
    def is_menu_source(cls, widget: QWidget) -> bool:
        """判断控件是否正在被自动菜单借用。

        Args:
            widget: 待判断的文本控件。

        Returns:
            是否需要在菜单转移焦点时保留其选区。
        """
        router = cls._instance
        return bool(
            router is not None
            and isValid(router)
            and router._renderer is not None
            and router._renderer.owns_source(widget)
        )

    @classmethod
    def _claim(cls, widget, owner):
        """登记显式菜单，供自动路由判断优先级。

        Args:
            widget: 显式挂接的触发控件。
            owner: 不延长其生命周期的菜单链。
        """
        cls._claims.setdefault(widget, weakref.WeakSet()).add(owner)

    @classmethod
    def _unclaim(cls, widget, owner):
        """撤销显式菜单的优先级登记。

        Args:
            widget: 原触发控件。
            owner: 原菜单链。
        """
        owners = cls._claims.get(widget)
        if owners is not None:
            owners.discard(owner)

    @classmethod
    def _claimed(cls, widget):
        """判断控件或祖先是否仍有有效的显式菜单。

        Args:
            widget: 原始事件接收控件。

        Returns:
            是否应让显式菜单先处理事件。
        """
        while widget is not None and isValid(widget):
            if any(isValid(owner) for owner in cls._claims.get(widget, ())):
                return True
            widget = widget.parentWidget()
        return False

    def eventFilter(self, obj, event):
        """只拦截已登记文本控件的右键与菜单快捷键。

        Args:
            obj: Qt 事件接收对象。
            event: Qt 事件。

        Returns:
            是否已处理本次菜单请求。
        """
        kind = event.type()
        if kind not in _MENU_EVENTS:
            return False
        keyboard = kind == QEvent.Type.KeyPress
        if keyboard and not (
            event.key() == Qt.Key.Key_Menu
            or (
                event.key() == Qt.Key.Key_F10
                and event.modifiers() == Qt.KeyboardModifier.ShiftModifier
            )
        ):
            return False
        if not isinstance(obj, QWidget) or not isValid(obj) or self._claimed(obj):
            return False
        source = obj
        while source is not None and source not in self._targets:
            source = source.parentWidget()
        if source is None or not source.isEnabled():
            return False
        if source.contextMenuPolicy() != Qt.ContextMenuPolicy.DefaultContextMenu:
            return False
        policy = self.policy(source)
        if policy == "native":
            return False
        if isinstance(source, QLabel) and not source.textInteractionFlags() & (
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.TextSelectableByKeyboard
        ):
            return False
        if policy == "disabled":
            event.accept()
            return True
        if self._renderer is None:
            factory = type(self)._factory
            if factory is None:
                from .._text_context_menu import TextContextMenu

                factory = TextContextMenu
            self._renderer = factory(self, options=dict(self._options))
        keyboard = keyboard or event.reason() == event.Reason.Keyboard
        if not (keyboard and self._renderer.is_open(source)):
            pos = self._keyboard_pos(source) if keyboard else event.globalPos()
            self._renderer.popup(source, pos)
        event.accept()
        return True

    @staticmethod
    def _keyboard_pos(source):
        """将键盘触发点放在文本光标或控件中心。

        Args:
            source: 本次操作的文本控件。

        Returns:
            菜单锚点的全局坐标。
        """
        if hasattr(source, "cursorRect"):
            origin = source.viewport() if hasattr(source, "viewport") else source
            return origin.mapToGlobal(source.cursorRect().bottomLeft())
        return source.mapToGlobal(source.rect().center())
