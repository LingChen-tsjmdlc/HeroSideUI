"""提供窗口内和 macOS 系统菜单栏。"""

import weakref
from collections.abc import Iterable
from dataclasses import replace
from functools import partial

from PySide6.QtCore import QEvent, QRect, QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import QApplication, QHBoxLayout, QSizePolicy, QWidget
from shiboken6 import isValid

from ..context_menu import ContextMenu
from ._group import MenuBarGroup
from ._hints import AccessKeyHints
from ._native import NativeMenuBar
from ._strip import MenuButton, MenuStrip


def _uses_native_menu():
    """判断 Qt 当前是否可以挂接 macOS 系统菜单。

    Returns:
        Cocoa 平台插件可用时为 True。
    """
    return QApplication.platformName() == "cocoa"


class MenuBar(QWidget):
    """管理顶层分类与各自的 ContextMenu。

    Attributes:
        action: 菜单激活时发送分类键和命令键。
        active_menu_changed: 发送展开的分类键，收起时发送 None。
    """

    action = Signal(str, str)
    active_menu_changed = Signal(object)

    def __init__(
        self,
        groups: Iterable[MenuBarGroup] = (),
        *,
        leading: QWidget | None = None,
        trailing: QWidget | None = None,
        size: str = "md",
        theme: str = "auto",
        window_shortcuts: bool = True,
        disable_animation: bool = False,
        parent: QWidget | None = None,
    ):
        """创建菜单栏并校验各个分类。

        Args:
            groups: 按显示顺序排列的 MenuBarGroup。
            leading: 分类之前的自定义 QWidget。
            trailing: 分类之后的自定义 QWidget。
            size: 分类按钮尺寸，支持 sm、md、lg，默认为 md。
            theme: 主题模式，支持 auto、light、dark。
            window_shortcuts: 是否响应窗口级 Alt、F10 与访问键。
            disable_animation: 是否关闭内置按钮和弹层的动画。
            parent: Qt 父控件。

        Raises:
            TypeError: 分类项或自定义控件类型非法。
            ValueError: 尺寸、主题、分类键、访问键或控件归属非法。
        """
        if size not in ("sm", "md", "lg") or theme not in ("auto", "light", "dark"):
            raise ValueError("invalid MenuBar size or theme")
        if not isinstance(window_shortcuts, bool) or not isinstance(disable_animation, bool):
            raise ValueError("window_shortcuts and disable_animation must be bools")
        if any(
            widget is not None and not isinstance(widget, QWidget) for widget in (leading, trailing)
        ):
            raise TypeError("MenuBar accessories must be QWidget or None")
        if leading is not None and leading is trailing:
            raise ValueError("widget already belongs to a MenuBar position")
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.setAccessibleName("菜单栏")
        self._size = size
        self._appearance = dict(theme=theme, disable_animation=disable_animation)
        self._window_shortcuts = window_shortcuts
        self._groups = {}
        self._menus = {}
        self._leading = self._trailing = None
        self._active = None
        self._opening_menu = None
        self._alt_pressed = False
        self._access_key_hints = None
        self._keyboard_key = None
        self._previous_focus = None
        self._native = NativeMenuBar(self) if _uses_native_menu() else None

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(4)
        self._overflow_menu = ContextMenu(size="sm", parent=self, **self._appearance)
        self._overflow_menu.action.connect(self.open_menu)
        self._overflow_menu.closed.connect(self._overflow_closed)
        overflow = self._button("…")
        overflow.setAccessibleName("更多菜单")
        overflow.clicked.connect(self._open_overflow)
        self._strip = MenuStrip(overflow, self)
        self._strip.overflow_changed.connect(self._update_overflow)
        self._layout.addWidget(self._strip)
        self._strip.hide()
        # 先用附加控件的身份校验整棵菜单树，校验通过后才接管控件。
        self._leading, self._trailing = leading, trailing
        self.set_groups(groups)
        self._leading = self._trailing = None
        self.set_leading(leading)
        self.set_trailing(trailing)

    def set_groups(self, groups: Iterable[MenuBarGroup]):
        """用经过校验的分类更新菜单栏。

        Args:
            groups: 按显示顺序排列的 MenuBarGroup。

        Raises:
            TypeError: 分类项或子菜单数据类型非法。
            ValueError: 分类键、访问键或菜单节点的所有权冲突。
        """
        new_groups = {}
        access_keys = set()
        for group in groups:
            if not isinstance(group, MenuBarGroup):
                raise TypeError("groups must contain MenuBarGroup values")
            key, access = group.key, group.access_key
            if key in new_groups or access in access_keys:
                raise ValueError("duplicate MenuBar group key or access key")
            if access is not None:
                access_keys.add(access)
            new_groups[key] = group
        validated = ContextMenu.validate_item_groups(
            ((self._menus.get(key), group.items) for key, group in new_groups.items()),
            reserved_widgets=(w for w in (self._leading, self._trailing) if w is not None),
        )
        new_groups = {
            group.key: replace(group, items=items)
            for group, items in zip(new_groups.values(), validated, strict=True)
        }

        self.close_menu()
        old_menus, self._menus = self._menus, {}
        old_buttons = self._strip.buttons
        self._groups = new_groups
        buttons = {}
        for key, group in new_groups.items():
            menu = old_menus.get(key)
            if menu is None:
                menu = ContextMenu(size="sm", parent=self, **self._appearance)
                menu.closed.connect(partial(self._menu_closed, key))
                menu.action.connect(partial(self.action.emit, key))
                menu.root_navigation_requested.connect(self._step)
                menu.model_changed.connect(partial(self._group_changed, key))
            self._menus[key] = menu
            with QSignalBlocker(menu):
                menu.set_items(group.items)
            if self._native is None:
                button = self._button(group.label, self._strip)
                button.clicked.connect(partial(self._clicked, key))
                button.hovered.connect(partial(self._hovered, key))
                buttons[key] = button
        for button in old_buttons.values():
            button.hide()
            button.deleteLater()
        for key in old_menus.keys() - new_groups.keys():
            old_menus[key].deleteLater()
        self._strip.setVisible(bool(buttons))
        self._strip.set_buttons(buttons)
        self._update_overflow()

    def menu(self, group_key: str) -> ContextMenu:
        """读取指定分类的菜单控制器。

        Args:
            group_key: 分类键。

        Returns:
            分类对应的 ContextMenu。

        Raises:
            KeyError: 分类不存在。
        """
        return self._menus[group_key]

    def set_group_enabled(self, group_key: str, enabled: bool):
        """启用或禁用一个分类。

        Args:
            group_key: 分类键。
            enabled: 分类是否可打开。

        Raises:
            KeyError: 分类不存在。
            ValueError: enabled 类型非法。
        """
        self._groups[group_key] = replace(self._groups[group_key], enabled=enabled)
        if not enabled and self._active == group_key:
            self.close_menu()
        self._group_changed(group_key)

    def set_leading(self, widget: QWidget | None):
        """更换分类之前的控件。

        Args:
            widget: 自定义控件，传 None 移除。
        """
        self._set_accessory("_leading", widget)

    def set_trailing(self, widget: QWidget | None):
        """更换分类之后的控件。

        Args:
            widget: 自定义控件，传 None 移除。
        """
        self._set_accessory("_trailing", widget)

    def open_menu(self, group_key: str) -> bool:
        """打开一个可用的窗口内菜单。

        Args:
            group_key: 分类键。

        Returns:
            分类已展开时为 True，macOS 系统菜单交给 AppKit 打开。

        Raises:
            KeyError: 分类不存在。
        """
        menu = self.menu(group_key)
        if self._native is not None or not self._group_available(group_key) or not self.isVisible():
            return False
        if self._opening_menu is menu:
            return False
        anchor = self._strip.anchor(group_key)
        if not anchor.isVisible() or anchor.width() <= 0:
            return False
        if not menu.is_open():
            self._show_menu(menu, anchor, group_key)
        return isValid(menu) and menu.is_open()

    def close_menu(self):
        """收起窗口内正在展开的分类或溢出列表。"""
        if self._native is None:
            if self._opening_menu is not None:
                self._opening_menu.close()
            if self._active in self._menus:
                self._menus[self._active].close()
            self._overflow_menu.close()
            self._restore_focus()

    def active_menu_key(self) -> str | None:
        """读取当前展开的分类。

        Returns:
            展开的分类键，空闲或显示溢出列表时返回 None。
        """
        return self._active

    def _set_accessory(self, name, widget):
        """替换布局两端的控件并释放旧控件。

        Args:
            name: 保存槽内容的内部属性。
            widget: 新控件，传 None 清空。

        Raises:
            TypeError: 不是 QWidget。
            ValueError: 控件已占用菜单栏的另一个位置。
        """
        old = getattr(self, name)
        if old is widget:
            return
        if widget is not None:
            if not isinstance(widget, QWidget):
                raise TypeError("MenuBar accessory must be a QWidget or None")
            if (
                widget in (self, self._leading, self._trailing)
                or widget.isAncestorOf(self)
                or self.isAncestorOf(widget)
            ):
                raise ValueError("widget already belongs to a MenuBar position")
        if old is not None:
            self._layout.removeWidget(old)
            old.hide()
            old.setParent(None)
        setattr(self, name, widget)
        if widget is not None:
            self._layout.insertWidget(0 if name == "_leading" else self._layout.count(), widget)
            widget.show()

    def _button(self, label, parent=None):
        """构造复用 flat 外观的菜单按钮。

        Args:
            label: 按钮展示文字。
            parent: 按钮的父控件。

        Returns:
            配置好的分类按钮。
        """
        button = MenuButton(
            label.replace("&", "&&"),
            parent=parent,
            variant="flat",
            color="default",
            size=self._size,
            disable_ripple=True,
            **self._appearance,
        )
        button.setAccessibleName(label)
        # 点击前保留编辑器焦点，由 ContextMenu 负责临时接管。
        button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        return button

    def _group_available(self, key):
        """判断一个分类能否展示菜单。

        Args:
            key: 分类键。

        Returns:
            分类和菜单已启用且包含条目时为 True。
        """
        menu = self._menus[key]
        return (
            self.isEnabled()
            and self._groups[key].enabled
            and not menu.is_disabled()
            and bool(menu.items())
        )

    def _group_changed(self, key):
        """把分类模型的改动同步到入口。

        Args:
            key: 发生变化的分类键。
        """
        if self._native is not None:
            self._native.refresh(key)
        elif key in self._strip.buttons:
            if self._active == key and not self._group_available(key):
                self.close_menu()
            self._update_overflow()

    def _update_overflow(self):
        """同步各分类可用性和溢出列表顺序。"""
        if self._native is not None:
            self._native.refresh()
            return
        for key, button in self._strip.buttons.items():
            button.setEnabled(self._group_available(key))
        self._overflow_menu.set_items(
            {
                "key": key,
                "content": self._groups[key].label,
                "is_disabled": not self._group_available(key),
                "shortcut": self._overflow_hint(key),
            }
            for key in self._strip.hidden_keys
        )
        if not self._strip.hidden_keys:
            self._overflow_menu.close()
        self._refresh_buttons()
        self._refresh_access_key_hints()

    def _overflow_hint(self, key):
        """读取 Alt 按住时溢出列表中可用分类的访问键。

        Args:
            key: 溢出列表的分类键。

        Returns:
            访问键文字或 None。
        """
        if self._access_key_hints is not None and self._group_available(key):
            return self._groups[key].access_key
        return None

    def _refresh_access_key_hints(self):
        """按当前分类可见性更新窗口内的键帽。"""
        hints = self._access_key_hints
        if hints is not None:
            hints.set_anchors(
                {
                    group.access_key: button
                    for key, button in self._strip.buttons.items()
                    if (group := self._groups[key]).access_key
                    and button.isVisible()
                    and button.isEnabled()
                }
            )

    def _set_access_key_hints(self, visible):
        """切换分类键帽和溢出列表中的访问键提示。

        Args:
            visible: 当前是否按住 Alt。
        """
        hints = self._access_key_hints
        if visible == (hints is not None):
            return
        if visible:
            hints = AccessKeyHints(self.window(), self._appearance["theme"])
            self._access_key_hints = hints
            self.destroyed.connect(hints.deleteLater)
            self._refresh_access_key_hints()
        else:
            self._access_key_hints = None
            hints.set_anchors({})
            hints.deleteLater()
        for item in self._overflow_menu.items():
            item.set_shortcut(self._overflow_hint(item.key()))

    def _clear_alt_state(self):
        """收起访问键并清理单独按 Alt 的状态。"""
        self._alt_pressed = False
        self._set_access_key_hints(False)

    def _refresh_buttons(self):
        """让展开分类的实际入口保持高亮。"""
        overflow = self._strip.overflow
        overflow.set_active(
            self._overflow_menu.is_open() or self._active in self._strip.hidden_keys
        )
        for key, button in self._strip.buttons.items():
            button.set_active(key == self._active)

    def _set_active(self, key):
        """更新展开状态并通知应用。

        Args:
            key: 展开的分类键，None 表示收起。
        """
        if self._active != key:
            self._active = key
            self._refresh_buttons()
            self.active_menu_changed.emit(key)

    def _show_menu(self, menu, anchor, key):
        """在可见的分类入口下方打开菜单。

        Args:
            menu: 本次菜单控制器。
            anchor: 分类或溢出按钮。
            key: 分类键，溢出列表传 None。
        """
        focus = QApplication.focusWidget()
        restore = self._previous_focus if focus and self._strip.isAncestorOf(focus) else None
        self._opening_menu = menu
        menu.popup_near(
            QRect(anchor.mapToGlobal(anchor.rect().topLeft()), anchor.size()),
            source=self._strip,
            placement="bottom",
            alignment="start",
            preserve_focus=False,
            keep_source_open=True,
        )
        if not isValid(self) or self._opening_menu is not menu:
            return
        self._opening_menu = None
        opened = isValid(menu) and menu.is_open()
        if opened and restore is not None:
            # 由菜单会话直接恢复编辑器，窗口激活无需再经过分类按钮。
            menu._chain.focus_ref = restore
        self._set_active(key if opened else None)
        if isValid(self):
            self._refresh_buttons()

    def _menu_closed(self, key):
        """在退出分类且没有开始切换时清理状态。

        Args:
            key: 关闭的分类键。
        """
        if self._active == key and self._opening_menu is None:
            self._restore_focus()
            self._set_active(None)

    def _overflow_closed(self):
        """复位溢出入口及键盘焦点。"""
        if self._opening_menu is None:
            self._restore_focus()
            self._refresh_buttons()

    def _clicked(self, key, _checked=False):
        """在点击同一个分类时收起菜单。

        Args:
            key: 被点击的分类键。
            _checked: Qt 按钮信号附带的勾选状态。
        """
        if key == self._active:
            self.close_menu()
        else:
            self.open_menu(key)

    def _hovered(self, key):
        """在已开启会话中随指针切换分类。

        Args:
            key: 指针进入的分类键。
        """
        if self._active is not None or self._overflow_menu.is_open():
            self.open_menu(key)

    def _open_overflow(self):
        """打开或关闭隐藏分类列表。"""
        if self._overflow_menu.is_open():
            self.close_menu()
        elif self._strip.hidden_keys:
            self._show_menu(self._overflow_menu, self._strip.overflow, None)

    def _step(self, direction):
        """沿分类顺序移动，跳过空菜单或禁用分类。

        Args:
            direction: 向右为 1，向左为 -1。
        """
        keys = [key for key in self._groups if self._group_available(key)]
        current = self._active or self._keyboard_key
        if keys:
            index = keys.index(current) if current in keys else (-1 if direction == 1 else 0)
            key = keys[(index + direction) % len(keys)]
            if self._active is not None:
                self.open_menu(key)
            else:
                self._focus_category(key)

    def _focus_category(self, key):
        """聚焦分类或它的溢出入口。

        Args:
            key: 目标分类键。
        """
        self._keyboard_key = key
        self._strip.anchor(key).setFocus(Qt.FocusReason.MenuBarFocusReason)

    def _restore_focus(self):
        """焦点仍在分类区时恢复进入菜单栏前的焦点。"""
        previous = self._previous_focus() if self._previous_focus is not None else None
        self._previous_focus = self._keyboard_key = None
        current = QApplication.focusWidget()
        if (
            previous is not None
            and isValid(previous)
            and previous.isVisible()
            and previous.isEnabled()
            and current is not None
            and self._strip.isAncestorOf(current)
        ):
            previous.setFocus(Qt.FocusReason.MenuBarFocusReason)

    def _toggle_keyboard(self):
        """在窗口原有焦点与菜单键盘模式之间切换。"""
        focus = QApplication.focusWidget()
        if (
            self._active is not None
            or self._overflow_menu.is_open()
            or (focus is not None and self._strip.isAncestorOf(focus) and self._keyboard_key)
        ):
            self.close_menu()
        else:
            self._previous_focus = weakref.ref(focus) if focus is not None else None
            self._step(1)

    def showEvent(self, event):
        """在显示后绑定本窗口的菜单输入。

        Args:
            event: Qt 显示事件。
        """
        super().showEvent(event)
        if self._native is not None:
            self._native.attach()
        else:
            QApplication.instance().installEventFilter(self)

    def hideEvent(self, event):
        """隐藏时结束菜单会话并解除窗口绑定。

        Args:
            event: Qt 隐藏事件。
        """
        if self._native is not None:
            self._native.detach()
        else:
            QApplication.instance().removeEventFilter(self)
            self._clear_alt_state()
            self.close_menu()
        super().hideEvent(event)

    def changeEvent(self, event):
        """在整个菜单栏禁用或恢复时同步入口。

        Args:
            event: Qt 控件状态事件。
        """
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange and hasattr(self, "_strip"):
            if not self.isEnabled():
                self._clear_alt_state()
                self.close_menu()
            self._update_overflow()

    def eventFilter(self, obj, event):
        """处理本窗口的访问键和分类入口所接收的方向键。

        Args:
            obj: Qt 事件接收对象。
            event: Qt 事件。

        Returns:
            事件是否已经被菜单栏处理。
        """
        kind = event.type()
        if kind == QEvent.Type.ApplicationDeactivate:
            self._clear_alt_state()
        hints = self._access_key_hints
        if (
            hints is not None
            and kind in (QEvent.Type.Move, QEvent.Type.Resize, QEvent.Type.WindowActivate)
            and isinstance(obj, QWidget)
        ):
            if kind in (QEvent.Type.Move, QEvent.Type.Resize) and (
                obj is self or obj.isAncestorOf(self) or self._strip.isAncestorOf(obj)
            ):
                hints.schedule_layout()
            elif kind == QEvent.Type.WindowActivate and obj.window() is not self.window():
                menu = self._opening_menu or self._menus.get(self._active, self._overflow_menu)
                if not menu._chain.belongs(obj):
                    self._clear_alt_state()
        if (
            kind not in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease)
            or not isinstance(obj, QWidget)
            or not self.isEnabled()
        ):
            return False
        active_menu = self._menus.get(self._active, self._overflow_menu)
        if obj.window() is not self.window() and not active_menu._chain.belongs(obj):
            if kind == QEvent.Type.KeyRelease and event.key() == Qt.Key.Key_Alt:
                self._clear_alt_state()
            return False
        key, mods = event.key(), event.modifiers()
        if self._window_shortcuts:
            if key == Qt.Key.Key_Alt:
                if event.isAutoRepeat():
                    return self._access_key_hints is not None
                if kind == QEvent.Type.KeyPress:
                    self._alt_pressed = mods in (
                        Qt.KeyboardModifier.NoModifier,
                        Qt.KeyboardModifier.AltModifier,
                    )
                    if self._alt_pressed:
                        self._set_access_key_hints(True)
                    return self._alt_pressed
                alt_only = self._alt_pressed
                self._clear_alt_state()
                if alt_only:
                    self._toggle_keyboard()
                    return True
            if kind == QEvent.Type.KeyPress:
                self._alt_pressed = False
                if key == Qt.Key.Key_F10 and mods == Qt.KeyboardModifier.NoModifier:
                    self._toggle_keyboard()
                    return True
                if mods == Qt.KeyboardModifier.AltModifier:
                    for group in self._groups.values():
                        if group.access_key is not None and key == ord(group.access_key):
                            return self.open_menu(group.key)
        if kind != QEvent.Type.KeyPress or mods != Qt.KeyboardModifier.NoModifier:
            return False
        if obj is not self._strip.overflow and obj not in self._strip.buttons.values():
            return False
        if obj is not self._strip.overflow:
            self._keyboard_key = next(
                key for key, button in self._strip.buttons.items() if button is obj
            )
        elif self._keyboard_key not in self._strip.hidden_keys:
            self._keyboard_key = next(
                (key for key in self._strip.hidden_keys if self._group_available(key)), None
            )
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            self._step(1 if key == Qt.Key.Key_Right else -1)
        elif key in (Qt.Key.Key_Down, Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            if obj is self._strip.overflow and not self._previous_focus:
                self._open_overflow()
            elif self._keyboard_key is not None:
                self.open_menu(self._keyboard_key)
        elif key == Qt.Key.Key_Escape:
            self.close_menu()
        else:
            return False
        return True
