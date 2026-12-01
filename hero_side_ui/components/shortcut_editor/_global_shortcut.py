"""通过 Windows 原生消息注册和分发系统级快捷键。"""

from __future__ import annotations

import ctypes
import sys
from collections.abc import Callable
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, QObject, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication, QKeySequence

_WM_HOTKEY = 0x0312
_MOD_NOREPEAT = 0x4000
_MAX_ID = 0xBFFF
_UNAVAILABLE = "当前平台未提供系统快捷键注册"
_KEYS = Qt.Key
_MODIFIERS = Qt.KeyboardModifier
_MODIFIER_FLAGS = {
    _MODIFIERS.AltModifier: 0x0001,
    _MODIFIERS.ControlModifier: 0x0002,
    _MODIFIERS.ShiftModifier: 0x0004,
    _MODIFIERS.MetaModifier: 0x0008,
}
_VIRTUAL_KEYS = {
    _KEYS.Key_Backspace: 0x08,
    _KEYS.Key_Tab: 0x09,
    _KEYS.Key_Clear: 0x0C,
    _KEYS.Key_Return: 0x0D,
    _KEYS.Key_Pause: 0x13,
    _KEYS.Key_CapsLock: 0x14,
    _KEYS.Key_Escape: 0x1B,
    _KEYS.Key_Space: 0x20,
    _KEYS.Key_PageUp: 0x21,
    _KEYS.Key_PageDown: 0x22,
    _KEYS.Key_End: 0x23,
    _KEYS.Key_Home: 0x24,
    _KEYS.Key_Left: 0x25,
    _KEYS.Key_Up: 0x26,
    _KEYS.Key_Right: 0x27,
    _KEYS.Key_Down: 0x28,
    _KEYS.Key_Print: 0x2C,
    _KEYS.Key_Insert: 0x2D,
    _KEYS.Key_Delete: 0x2E,
    _KEYS.Key_Help: 0x2F,
    _KEYS.Key_Menu: 0x5D,
    _KEYS.Key_NumLock: 0x90,
    _KEYS.Key_ScrollLock: 0x91,
    _KEYS.Key_VolumeMute: 0xAD,
    _KEYS.Key_VolumeDown: 0xAE,
    _KEYS.Key_VolumeUp: 0xAF,
    _KEYS.Key_MediaNext: 0xB0,
    _KEYS.Key_MediaPrevious: 0xB1,
    _KEYS.Key_MediaStop: 0xB2,
    _KEYS.Key_MediaTogglePlayPause: 0xB3,
}
_NUMPAD_KEYS = {
    _KEYS.Key_Asterisk: 0x6A,
    _KEYS.Key_Plus: 0x6B,
    _KEYS.Key_Minus: 0x6D,
    _KEYS.Key_Period: 0x6E,
    _KEYS.Key_Comma: 0x6E,
    _KEYS.Key_Slash: 0x6F,
}
NativeKey = tuple[int, int]


class _WindowsHotkeys(QAbstractNativeEventFilter):
    """为同一 Qt 应用分配原生热键 ID 并分发消息。"""

    def __init__(self, app: QGuiApplication):
        super().__init__()
        self._entries: dict[int, tuple[NativeKey, Callable[[], None]]] = {}
        self._next_id = 0
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._register = user32.RegisterHotKey
        self._register.argtypes = (wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT)
        self._register.restype = wintypes.BOOL
        self._unregister = user32.UnregisterHotKey
        self._unregister.argtypes = (wintypes.HWND, ctypes.c_int)
        self._unregister.restype = wintypes.BOOL
        self._scan = user32.VkKeyScanW
        self._scan.argtypes = (wintypes.WCHAR,)
        self._scan.restype = ctypes.c_short
        app.aboutToQuit.connect(self.close)

    def native_key(self, sequence: QKeySequence) -> NativeKey:
        """将一段 Qt 组合键转换为 Windows 修饰位和虚拟键码。"""
        if sequence.count() != 1:
            raise ValueError("系统快捷键只支持单段组合键")
        part = sequence[0]
        key, modifiers = part.key(), part.keyboardModifiers()
        if key == _KEYS.Key_F12:
            raise ValueError("F12 由 Windows 保留，不能注册为系统快捷键")
        flags = sum(flag for modifier, flag in _MODIFIER_FLAGS.items() if modifiers & modifier)
        if modifiers & _MODIFIERS.KeypadModifier:
            virtual_key = (
                0x60 + key - _KEYS.Key_0
                if _KEYS.Key_0 <= key <= _KEYS.Key_9
                else _NUMPAD_KEYS.get(key)
            )
        elif _KEYS.Key_F1 <= key <= _KEYS.Key_F24:
            virtual_key = 0x70 + key - _KEYS.Key_F1
        elif _KEYS.Key_0 <= key <= _KEYS.Key_9 or _KEYS.Key_A <= key <= _KEYS.Key_Z:
            virtual_key = int(key)
        else:
            virtual_key = _VIRTUAL_KEYS.get(key)
            if virtual_key is None and 0x21 <= key <= 0xFF:
                scan = self._scan(chr(key))
                if scan != -1 and not scan & ~0x07FF:
                    virtual_key = scan & 0xFF
                    shift = scan >> 8
                    flags |= ((shift & 1) << 2) | (shift & 2) | ((shift & 4) >> 2)
        if virtual_key is None or modifiers & _MODIFIERS.GroupSwitchModifier:
            raise ValueError("此按键无法注册为 Windows 系统快捷键")
        return flags, virtual_key

    def register(self, key: NativeKey, activate: Callable[[], None]) -> int:
        """在 Qt 主线程注册热键，失败时保留已注册项。"""
        for _ in range(_MAX_ID):
            self._next_id = self._next_id % _MAX_ID + 1
            if self._next_id not in self._entries:
                break
        else:
            raise ValueError("已达到 Windows 系统快捷键注册上限")
        identity = self._next_id
        modifiers, virtual_key = key
        if not self._register(None, identity, modifiers | _MOD_NOREPEAT, virtual_key):
            error = ctypes.get_last_error()
            if error == 1409:
                raise ValueError("此系统快捷键已被占用")
            raise ValueError(f"Windows 无法注册此系统快捷键（错误 {error}）")
        if not self._entries:
            QGuiApplication.instance().installNativeEventFilter(self)
        self._entries[identity] = (key, activate)
        return identity

    def unregister(self, identity: int) -> None:
        """释放一个热键，已经释放的 ID 可以安全忽略。"""
        if identity in self._entries:
            self._unregister(None, identity)
            self._entries.pop(identity, None)
            app = QGuiApplication.instance()
            if not self._entries and app is not None:
                app.removeNativeEventFilter(self)

    def contains(self, identity: int) -> bool:
        return identity in self._entries

    def close(self) -> None:
        """在退出 Qt 事件循环前释放应用占用的全部热键。"""
        for identity in tuple(self._entries):
            self.unregister(identity)

    def nativeEventFilter(self, event_type, message):
        """接收已注册的 WM_HOTKEY，并将回调排入 Qt 事件循环。"""
        if event_type not in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
            return False, 0
        msg = wintypes.MSG.from_address(int(message))
        if msg.hWnd or msg.message != _WM_HOTKEY or msg.wParam not in self._entries:
            return False, 0
        identity = msg.wParam
        key, activate = self._entries[identity]
        if key == (msg.lParam & 0xF, (msg.lParam >> 16) & 0xFFFF):
            QTimer.singleShot(0, lambda: self._deliver(identity, activate))
        # 无 HWND 的线程消息不会被 DispatchMessage 交给任何窗口。
        return False, 0

    def _deliver(self, identity: int, activate: Callable[[], None]) -> None:
        entry = self._entries.get(identity)
        if entry is not None and entry[1] is activate:
            activate()


def _windows_hotkeys() -> _WindowsHotkeys:
    """按需创建当前应用的 Windows 热键注册表。"""
    app = QGuiApplication.instance()
    if not GlobalShortcut.is_supported():
        raise ValueError(_UNAVAILABLE)
    registry = getattr(app, "_hero_windows_hotkeys", None)
    if registry is None:
        registry = app._hero_windows_hotkeys = _WindowsHotkeys(app)
    return registry


class GlobalShortcut(QObject):
    """保存单个编辑器的原生注册及其生命周期。"""

    activated = Signal()

    def __init__(self, parent: QObject):
        super().__init__(parent)
        self._registry: _WindowsHotkeys | None = None
        self._identity: int | None = None
        self._key: NativeKey | None = None
        parent.destroyed.connect(self.clear)

    @staticmethod
    def is_supported() -> bool:
        """判断当前 Qt 应用能否接受 Windows 原生热键消息。"""
        return (
            sys.platform == "win32"
            and QGuiApplication.instance() is not None
            and QGuiApplication.platformName() == "windows"
            and not QGuiApplication.testAttribute(Qt.ApplicationAttribute.AA_PluginApplication)
        )

    @staticmethod
    def validate(sequence: QKeySequence) -> None:
        """检查非空绑定能否用原生热键表示，注册冲突由系统检查。"""
        if not sequence.isEmpty():
            _windows_hotkeys().native_key(sequence)

    def apply(self, sequence: QKeySequence) -> None:
        """注册新绑定成功后再释放旧绑定。"""
        if sequence.isEmpty():
            self.clear()
            return
        registry = _windows_hotkeys()
        key = registry.native_key(sequence)
        if key == self._key and self.is_registered():
            return
        identity = registry.register(key, self.activated.emit)
        self.clear()
        self._registry, self._identity, self._key = registry, identity, key

    def is_registered(self) -> bool:
        """返回热键是否仍在系统中注册。"""
        return self._identity is not None and self._registry.contains(self._identity)

    def clear(self) -> None:
        """取消注册。"""
        if self._identity is not None:
            self._registry.unregister(self._identity)
        self._identity = self._key = self._registry = None
