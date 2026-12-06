"""验证系统托盘触发器解析、绑定守卫与单击双击判别。"""

import sys
from typing import ClassVar

import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication

from hero_side_ui import SystemTray
from hero_side_ui.components.system_tray._trigger import (
    DoubleClickResolver,
    guard_menu_entry,
    normalize_trigger,
    snapshot_to_trigger,
    split_trigger,
    validate_action,
)
from tests._waits import flush, until

# Windows 专属的 user32 轮询/重放测试：依赖 ctypes.windll，其他平台跳过。
requires_win32 = pytest.mark.skipif(
    sys.platform != "win32", reason="user32 GetAsyncKeyState/mouse_event 仅 Windows"
)
# macOS 原生菜单测试：仅在 darwin 上有意义。
requires_mac = pytest.mark.skipif(sys.platform != "darwin", reason="mac 原生菜单（NSMenu）仅 macOS")
# 原生菜单合法平台（mac/Linux）：auto 路由到 native，native 不告警。
native_platform = sys.platform == "darwin" or sys.platform.startswith("linux")
# Linux 原生菜单测试：StatusNotifier 协议路径（QMenu 由面板代理）。
requires_linux = pytest.mark.skipif(
    not sys.platform.startswith("linux"), reason="Linux 托盘 StatusNotifier 路径仅 Linux"
)


_KEEP_ALIVE: list = []


def _tray(qtbot, **kwargs):
    """建立脱离屏幕的托盘实例。

    Args:
        qtbot: pytest-qt 夹具。
        **kwargs: 透传给 SystemTray 的构造参数。

    Returns:
        已构造未挂载且被测试保活的 SystemTray。
    """
    tray = SystemTray(**kwargs)
    _KEEP_ALIVE.append(tray)
    return tray


class TestNormalizeTrigger:
    """触发器规范化与拆解。"""

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("left", "left"),
            ("RIGHT", "right"),
            ("Middle", "middle"),
            ("ctrl+left", "ctrl+left"),
            ("CTRL+SHIFT+right", "ctrl+shift+right"),
            ("alt+ctrl+shift+middle", "ctrl+shift+alt+middle"),
            ("left@double", "left@double"),
            ("Ctrl+LEFT@Double", "ctrl+left@double"),
        ],
    )
    def test_normalize(self, raw, expected):
        """大小写与修饰键顺序规范化。"""
        assert normalize_trigger(raw) == expected

    @pytest.mark.parametrize(
        "bad",
        [
            "",
            "   ",
            "up",
            "ctrl",
            "ctrl+up",
            "left@triple",
            "left@",
            "ctrl+ctrl+left",
            "win+left",
            "left+right",
            42,
            None,
        ],
    )
    def test_normalize_rejects(self, bad):
        """非法语法、按键、修饰键与类型报错。"""
        with pytest.raises((ValueError, TypeError)):
            normalize_trigger(bad)

    def test_split_roundtrip(self):
        """拆解结果与规范化描述符一致。"""
        assert split_trigger("ctrl+shift+right@double") == (("ctrl", "shift"), "right", True)
        assert split_trigger("left") == ((), "left", False)

    def test_snapshot(self):
        """修饰键集合组合成描述符。"""
        assert snapshot_to_trigger(frozenset({"shift", "ctrl"}), "middle") == "ctrl+shift+middle"
        assert snapshot_to_trigger(frozenset(), "left", True) == "left@double"

    def test_snapshot_rejects(self):
        """非法按键或修饰键报错。"""
        with pytest.raises(ValueError):
            snapshot_to_trigger(frozenset(), "up")
        with pytest.raises(ValueError):
            snapshot_to_trigger(frozenset({"meta"}), "left")


class TestValidateAction:
    """动作取值校验。"""

    def test_open_menu_and_none(self):
        """两个内置字符串动作合法。"""
        validate_action("open_menu")
        validate_action("none")

    def test_callable(self):
        """任意可调用对象合法。"""
        validate_action(lambda: None)
        validate_action(str)

    def test_rejects(self):
        """未知字符串与非可调用对象报错。"""
        with pytest.raises(ValueError):
            validate_action("close_menu")
        with pytest.raises(TypeError):
            validate_action(42)
        with pytest.raises(TypeError):
            validate_action(None)


class TestGuard:
    """菜单入口守卫。"""

    def test_guard_passes_with_left_menu(self):
        """左键开菜单满足守卫。"""
        guard_menu_entry({"left": "open_menu"}, True)

    def test_guard_rejects_middle_or_double_only(self):
        """中键或纯双击入口不满足守卫。"""
        with pytest.raises(ValueError):
            guard_menu_entry({"middle": "open_menu"}, True)
        with pytest.raises(ValueError):
            guard_menu_entry({"left@double": "open_menu"}, True)
        with pytest.raises(ValueError):
            guard_menu_entry({"ctrl+left": "open_menu"}, True)

    def test_guard_skips_empty_menu(self):
        """空菜单不受守卫约束。"""
        guard_menu_entry({}, False)
        guard_menu_entry({"left": "none"}, False)


class TestBindings:
    """托盘构造绑定与守卫联动（HeroUI 自绘菜单风格）。"""

    # 这组测试锁定既有 HeroUI 菜单语义；mac 上默认路由到原生菜单会
    # 改变行为，因此显式固定 menu_style="custom"。
    _STYLE: ClassVar[dict] = {"menu_style": "custom"}

    def test_default_right_menu(self, qtbot):
        """默认 menu_on=right 建立右键绑定。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        assert tray.bindings() == {"right": "open_menu"}

    def test_menu_on_left_and_both(self, qtbot):
        """menu_on 三种取值建立对应绑定。"""
        items = [{"key": "a", "content": "A"}]
        assert _tray(qtbot, items=items, menu_on="left", **self._STYLE).bindings() == {
            "left": "open_menu"
        }
        both = _tray(qtbot, items=items, menu_on="both", **self._STYLE).bindings()
        assert both == {"left": "open_menu", "right": "open_menu"}

    def test_menu_on_none_with_binds(self, qtbot):
        """menu_on=None 配合 binds 建立绑定。"""
        tray = _tray(
            qtbot,
            items=[{"key": "a", "content": "A"}],
            menu_on=None,
            binds={"left": "open_menu"},
            **self._STYLE,
        )
        assert tray.bindings() == {"left": "open_menu"}

    def test_menu_on_invalid(self, qtbot):
        """非法 menu_on 报错。"""
        with pytest.raises(ValueError):
            SystemTray(menu_on="middle")

    def test_bind_overrides_default(self, qtbot):
        """bind 覆盖 menu_on 的默认绑定。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        handler = lambda: None
        tray.bind("left", handler)
        assert tray.bindings()["left"] is handler
        # 右键默认绑定不受影响。
        assert tray.bindings()["right"] == "open_menu"

    def test_bind_invalid_guard(self, qtbot):
        """把最后的菜单入口改走后守卫拦截。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        with pytest.raises(ValueError):
            tray.bind("right", "none")
        with pytest.raises(ValueError):
            tray.unbind("right")

    def test_bind_normalizes(self, qtbot):
        """bind 接受非规范写法并规范化存储。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        tray.bind("CTRL+LEFT@DOUBLE", lambda: None)
        assert "ctrl+left@double" in tray.bindings()

    def test_unbind_on_empty_menu(self, qtbot):
        """空菜单允许解绑菜单入口。"""
        tray = _tray(qtbot, items=[], menu_on="right", **self._STYLE)
        tray.unbind("right")
        assert tray.bindings() == {}

    def test_none_action_swallows_triggered(self, qtbot):
        """动作 none 吞掉触发，不发 triggered。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        tray.bind("middle", "none")
        seen = []
        tray.triggered.connect(lambda t: seen.append(t))
        tray._dispatch("middle")
        assert seen == []

    def test_unbound_emits_triggered(self, qtbot):
        """未绑定触发器走 triggered 信号。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        seen = []
        tray.triggered.connect(lambda t: seen.append(t))
        tray._dispatch("middle")
        assert seen == ["middle"]

    def test_callback_action_invoked(self, qtbot):
        """回调动作被调用且异常被吞。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        called = []
        tray.bind("middle", lambda: called.append("ok"))
        tray._dispatch("middle")
        assert called == ["ok"]

    def test_callback_exception_not_raised(self, qtbot):
        """回调抛异常不打断分发。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        tray.bind("middle", lambda: 1 / 0)
        tray._dispatch("middle")

    def test_external_menu_route(self, qtbot):
        """menu= 实例路径：set_items 抛 RuntimeError，菜单引用一致。"""
        from hero_side_ui import ContextMenu

        menu = ContextMenu(items=[{"key": "a", "content": "A"}])
        tray = _tray(qtbot, menu=menu, **self._STYLE)
        assert tray.menu() is menu
        with pytest.raises(RuntimeError):
            tray.set_items([{"key": "b", "content": "B"}])

    def test_external_menu_none_guard(self, qtbot):
        """menu= + menu_on=None 无 binds 时构造直接被守卫拒绝。"""
        from hero_side_ui import ContextMenu

        menu = ContextMenu(items=[{"key": "a", "content": "A"}])
        with pytest.raises(ValueError):
            SystemTray(menu=menu, menu_on=None, menu_style="custom")


class TestResolver:
    """单击双击判别器。"""

    def _resolver(self, singles, doubles, interval=80):
        """建立判别器与记录表。

        Args:
            singles: 单击记录列表。
            doubles: 双击记录列表。
            interval: 判别窗口毫秒数。

        Returns:
            DoubleClickResolver 实例。
        """
        return DoubleClickResolver(
            double_interval_ms=interval,
            on_single=singles.append,
            on_double=doubles.append,
        )

    def test_single_immediate_without_double_support(self, qtbot):
        """未绑双击的按键单击立即派发。"""
        singles, doubles = [], []
        resolver = self._resolver(singles, doubles)
        resolver.click("right", supports_double=False)
        assert singles == ["right"]
        assert doubles == []

    def test_double_confirmed(self, qtbot):
        """判别窗口内的第二次点击升级为双击。"""
        singles, doubles = [], []
        resolver = self._resolver(singles, doubles)
        resolver.click("left", supports_double=True)
        assert singles == []
        resolver.click("left", supports_double=True)
        assert doubles == ["left@double"]
        assert singles == []

    def test_single_after_timeout(self, qtbot):
        """超时后单击生效。"""
        singles, doubles = [], []
        resolver = self._resolver(singles, doubles, interval=40)
        resolver.click("left", supports_double=True)
        until(qtbot, lambda: singles == ["left"])
        assert doubles == []

    def test_different_modifier_not_merged(self, qtbot):
        """修饰键不同的第二次点击把前一次冲成单击。"""
        singles, doubles = [], []
        resolver = self._resolver(singles, doubles, interval=200)
        resolver.click("left", supports_double=True)
        resolver.click("ctrl+left", supports_double=True)
        # 前一次 left 被冲掉按单击立即生效；ctrl+left 成为新的待判点击。
        assert singles == ["left"]
        assert doubles == []
        resolver.cancel_pending()
        assert singles == ["left"]

    def test_independent_keys(self, qtbot):
        """不同按键互不干扰。"""
        singles, doubles = [], []
        resolver = self._resolver(singles, doubles, interval=200)
        resolver.click("left", supports_double=True)
        resolver.click("right", supports_double=False)
        assert singles == ["right"]
        resolver.click("left", supports_double=True)
        assert doubles == ["left@double"]
        resolver.cancel_pending()


class TestActivatedFeed:
    """activated 信号到触发器的整链路（HeroUI 自绘菜单风格）。"""

    # mac 默认路由原生菜单会绕开自绘弹窗链路；本组锁定既有行为。
    _STYLE: ClassVar[dict] = {"menu_style": "custom"}

    def _feed(self, qtbot, tray, reason, modifiers=Qt.KeyboardModifier.NoModifier):
        """直接调用内部激活处理，注入修饰键。

        Args:
            qtbot: pytest-qt 夹具。
            tray: 待测托盘。
            reason: QSystemTrayIcon.ActivationReason。
            modifiers: 注入的修饰键。
        """
        # _on_activated 调用 QGuiApplication 上的方法；替换子类 QApplication
        # 的属性不影响查找结果，必须替换定义处的类。
        from PySide6.QtGui import QGuiApplication

        original = QGuiApplication.queryKeyboardModifiers
        QGuiApplication.queryKeyboardModifiers = staticmethod(lambda: modifiers)
        try:
            tray._on_activated(reason)
        finally:
            QGuiApplication.queryKeyboardModifiers = original

    def test_left_dispatches_callback(self, qtbot):
        """左键激活派发到绑定回调。"""
        from PySide6.QtWidgets import QSystemTrayIcon

        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        called = []
        tray.bind("left", lambda: called.append("left"))
        self._feed(qtbot, tray, QSystemTrayIcon.ActivationReason.Trigger)
        assert called == ["left"]

    def test_ctrl_right_with_modifier(self, qtbot):
        """Ctrl+右键走修饰键触发器。"""
        from PySide6.QtWidgets import QSystemTrayIcon

        tray = _tray(
            qtbot,
            items=[{"key": "open", "content": "打开"}, {"key": "quit", "content": "退出"}],
            binds={"ctrl+right": "open_menu"},
            **self._STYLE,
        )
        seen = []
        tray.triggered.connect(lambda t: seen.append(t))
        # Ctrl+右键（Context）绑定的是 open_menu，菜单应弹出。
        self._feed(
            qtbot,
            tray,
            QSystemTrayIcon.ActivationReason.Context,
            modifiers=Qt.KeyboardModifier.ControlModifier,
        )
        until(qtbot, tray.menu().is_open)
        tray.menu().close()
        # Shift+右键未绑定，走 triggered；默认无修饰右键仍是菜单入口。
        self._feed(
            qtbot,
            tray,
            QSystemTrayIcon.ActivationReason.Context,
            modifiers=Qt.KeyboardModifier.ShiftModifier,
        )
        assert seen == ["shift+right"]

    def test_middle_unbound_emits(self, qtbot):
        """中键未绑定走 triggered。"""
        from PySide6.QtWidgets import QSystemTrayIcon

        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        seen = []
        tray.triggered.connect(lambda t: seen.append(t))
        self._feed(qtbot, tray, QSystemTrayIcon.ActivationReason.MiddleClick)
        assert seen == ["middle"]
        QApplication.processEvents()

    def test_open_menu_opens(self, qtbot):
        """open_menu 动作真正弹出菜单窗口。"""
        from PySide6.QtWidgets import QSystemTrayIcon

        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], menu_on="right", **self._STYLE)
        # offscreen 下 tray.geometry() 无效，锚点回退到光标位置，仍应正常弹出。
        self._feed(qtbot, tray, QSystemTrayIcon.ActivationReason.Context)
        # Context 不在映射内；直接调用内部路径确认弹出。
        tray._dispatch("right")
        until(qtbot, tray.menu().is_open)
        tray.menu().close()
        flush(qtbot)

    def test_open_menu_via_dispatch_direct(self, qtbot):
        """open_menu 直接派发弹出菜单。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        tray._dispatch("right")
        until(qtbot, tray.menu().is_open)
        tray.menu().close()
        flush(qtbot)

    def test_open_menu_uses_active_mode(self, qtbot):
        """托盘菜单以激活模式弹出（修复：被动模式导致外部点击不关闭）。

        被动模式的菜单窗口带 WindowDoesNotAcceptFocus，应用永远不会激活，
        失活关闭链路失效；激活模式下点应用外部应触发 release。
        """
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        tray._dispatch("right")
        until(qtbot, tray.menu().is_open)
        chain = tray.menu()._chain
        assert chain.passive is False
        assert tray.menu().is_open()
        tray.menu().close()
        flush(qtbot)

    def test_popup_tray_invalid_rect_falls_back(self, qtbot):
        """锚矩形无效时 popup_tray 退回鼠标位置按点弹出且仍为激活模式。"""
        from PySide6.QtCore import QRect

        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        tray.menu().popup_tray(QRect(0, 0, 0, 0))
        until(qtbot, tray.menu().is_open)
        assert tray.menu()._chain.passive is False
        tray.menu().close()
        flush(qtbot)

    def test_popup_tray_windows_are_topmost(self, qtbot):
        """托盘菜单窗口置顶（回归：菜单被系统托盘面板盖住）。

        系统托盘溢出面板是置顶窗口，普通层级菜单即使拿到前台也会被
        它整个盖住（真机截图实锤：菜单只露出左边缘一条）。托盘会话
        的根层与子菜单都必须带 WindowStaysOnTopHint。
        """
        from PySide6.QtCore import Qt

        tray = _tray(
            qtbot,
            items=[
                {"key": "a", "content": "A", "children": [{"key": "a1", "content": "A1"}]},
            ],
            **self._STYLE,
        )
        tray._dispatch("right")
        until(qtbot, tray.menu().is_open)
        chain = tray.menu()._chain
        topmost = Qt.WindowType.WindowStaysOnTopHint
        assert chain.topmost is True
        for window in chain.stack:
            assert window.windowFlags() & topmost, "菜单窗口缺少置顶标志"
        # 展开子菜单后同样置顶。
        root = chain.stack[0]
        item = root.view.items()[0]
        chain.open_child(item)
        flush(qtbot)
        assert len(chain.stack) == 2
        assert chain.stack[1].windowFlags() & topmost, "子菜单窗口缺少置顶标志"
        tray.menu().close()
        flush(qtbot)

    def test_normal_popup_not_topmost(self, qtbot):
        """普通弹出路径不受托盘置顶影响。"""
        from PySide6.QtCore import Qt

        from hero_side_ui import ContextMenu

        menu = ContextMenu(items=[{"key": "a", "content": "A"}])
        _KEEP_ALIVE.append(menu)
        menu.popup()
        until(qtbot, menu.is_open)
        chain = menu._chain
        assert chain.topmost is False
        assert not (chain.stack[0].windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        menu.close()
        flush(qtbot)

    @requires_win32
    def test_outside_press_closes_menu(self, qtbot, monkeypatch):
        """菜单外的鼠标按下关闭菜单（不依赖应用失活）。

        点到不抢前台的窗口时应用不失活，失活关闭链路不触发；原生规则是
        菜单外任何鼠标按下都关闭，这里用按键状态轮询补齐。
        """
        from PySide6.QtCore import QPoint

        import hero_side_ui.components.system_tray.system_tray as module

        state = {"down": True}

        class FakeUser32:
            """按需报告鼠标按下状态的 user32 替身。"""

            @staticmethod
            def GetAsyncKeyState(_):
                """菜单外按下时报告按键按下。"""
                return 0x8000 if state["down"] else 0

        monkeypatch.setattr(module.sys, "platform", "win32")
        monkeypatch.setattr(module.ctypes, "windll", type("W", (), {"user32": FakeUser32}))
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        tray._dispatch("right")
        until(qtbot, tray.menu().is_open)
        tray._start_outside_watch()
        root = tray.menu()._chain.stack[0]
        outside = QPoint(root.geometry().right() + 500, root.geometry().bottom() + 300)
        monkeypatch.setattr(module.QCursor, "pos", staticmethod(lambda: outside))
        tray._check_outside_press()
        flush(qtbot)
        until(qtbot, lambda: not tray.menu().is_open())

    @requires_win32
    def test_margin_press_closes_and_replays_click(self, qtbot, monkeypatch):
        """阴影留白上的按下：立即关菜单、让出前台并重放这次点击。

        留白属于菜单窗口但传不到别的进程（资源管理器托盘面板），
        右键相邻托盘图标会被吞掉。重放必须赶在用户的物理抬起之前——
        孤立的抬起先落到对方图标会打乱它的事件状态，之后的完整点击
        也不再弹菜单（表现为第一次只关菜单、第二次才弹）。托盘菜单
        弹出时本进程持有前台授权，重放前要让给资源管理器，否则对面
        的菜单会因前台锁定被拒绝弹出。
        """
        from PySide6.QtCore import QPoint

        import hero_side_ui.components.system_tray.system_tray as module

        replayed = []
        replayed_times = []
        foregrounded = []

        class FakeUser32:
            """报告右键按下、记录重放与前台的 user32 替身。"""

            @staticmethod
            def GetAsyncKeyState(_key):
                """始终报告右键按住（模拟看守抓到按下那一刻）。"""
                return 0x8000

            @staticmethod
            def FindWindowW(_class, _parent):
                """假装溢出面板存在。"""
                return 12345

            @staticmethod
            def SetForegroundWindow(hwnd):
                """记录前台转移。"""
                foregrounded.append(hwnd)

            @staticmethod
            def mouse_event(flags, *_):
                """记录重放及其时刻。"""
                import time

                replayed.append(flags)
                replayed_times.append(time.monotonic() * 1000)

        monkeypatch.setattr(module.sys, "platform", "win32")
        monkeypatch.setattr(module.ctypes, "windll", type("W", (), {"user32": FakeUser32}))
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        tray._dispatch("right")
        until(qtbot, tray.menu().is_open)
        tray._start_outside_watch()
        root = tray.menu()._chain.stack[0]
        body, window = root._body_global(), root.geometry()
        assert body.right() < window.right(), "留白不足，用例前提不成立"
        margin = QPoint(body.right() + 10, body.center().y())
        assert window.contains(margin)
        monkeypatch.setattr(module.QCursor, "pos", staticmethod(lambda: margin))
        import time

        check_time = time.monotonic() * 1000
        tray._check_outside_press()
        flush(qtbot)
        assert not tray.menu().is_open()
        assert foregrounded == [12345], "重放前没有把前台让给资源管理器"
        until(qtbot, lambda: len(replayed) == 2)
        assert replayed == [0x0008, 0x0010], "没有把右键重放给下层"
        gap = replayed_times[1] - replayed_times[0]
        assert 100 <= gap <= 400, f"重放按下与抬起间隔 {gap}ms 不在真人节奏范围"
        buffer = replayed_times[0] - check_time
        assert buffer >= 300, f"重放缓冲 {buffer}ms 过短，输入管线未恢复会被吞"

    @requires_win32
    def test_inside_press_keeps_menu(self, qtbot, monkeypatch):
        """菜单窗口内的鼠标按下不关闭菜单。"""
        import hero_side_ui.components.system_tray.system_tray as module

        class FakeUser32:
            """报告鼠标按下的 user32 替身。"""

            @staticmethod
            def GetAsyncKeyState(_):
                """始终报告按下。"""
                return 0x8000

        monkeypatch.setattr(module.sys, "platform", "win32")
        monkeypatch.setattr(module.ctypes, "windll", type("W", (), {"user32": FakeUser32}))
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        tray._dispatch("right")
        until(qtbot, tray.menu().is_open)
        tray._start_outside_watch()
        root = tray.menu()._chain.stack[0]
        monkeypatch.setattr(module.QCursor, "pos", staticmethod(lambda: root.geometry().center()))
        tray._check_outside_press()
        flush(qtbot)
        assert tray.menu().is_open()
        tray.menu().close()
        flush(qtbot)

    def test_tray_menu_not_confined_by_main_window(self, qtbot):
        """托盘菜单不受主窗口范围约束（回归：菜单被夹进主窗口边界里）。

        菜单链默认把弹出范围限制在当前激活窗口内；托盘会话锚在系统托盘，
        必须按整屏定位，否则主窗口不在托盘附近时菜单会跑到窗口边上。

        锚点与断言全部相对屏幕几何：CI runner 屏幕分辨率不定（老版
        macos-latest 可用区高 870+，新版可能更矮），硬编码 y=740 在小屏
        上会越出可用区被 clamp，造成假失败。
        """
        from PySide6.QtCore import QRect
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtWidgets import QWidget

        host = QWidget()
        _KEEP_ALIVE.append(host)
        host.setGeometry(0, 0, 300, 200)
        host.show()
        host.activateWindow()
        flush(qtbot)
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        # 锚点放可用区垂直中点偏下：任何屏幕都放得下上方展开的菜单。
        screen = QGuiApplication.primaryScreen().availableGeometry()
        anchor_y = screen.top() + screen.height() // 2
        tray.menu().popup_tray(QRect(400, anchor_y, 40, 40))
        until(qtbot, tray.menu().is_open)
        chain = tray.menu()._chain
        body = chain.stack[0]._body_global()
        assert abs(body.center().x() - 420) <= 2, f"菜单水平未居中于图标: {body}"
        expected_bottom = anchor_y - 6  # 锚顶 - gap
        assert abs(body.bottom() - expected_bottom) <= 2, (
            f"菜单底边没有贴着图标上方: {body} 期望 bottom={expected_bottom}"
        )
        tray.menu().close()
        flush(qtbot)

    def test_application_deactivate_closes_tray_menu(self, qtbot):
        """应用失活链路关闭托盘菜单（回归：菜单常挂 bug）。

        真实平台上用户点击应用外部时：窗口系统翻转 applicationState →
        菜单链 eventFilter 收到 ApplicationDeactivate → 0ms 定时器延后
        检查 → applicationState 非 Active → release 关闭整串菜单。
        offscreen 平台 applicationState 恒为 Active 且只读（Qt 8 的平台
        属性没有公开 setter），四步链路里只有状态翻转无法模拟；本测试
        驱动链路终点（_check_activation 的判据分支），验证被动→激活模式
        修复后 release 路径畅通，状态翻转本身留给真机验证。
        """
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication

        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        tray._dispatch("right")
        until(qtbot, tray.menu().is_open)
        chain = tray.menu()._chain
        app = QApplication.instance()
        # 模拟状态已翻转（外部点击已发生）：临时替换只读的 applicationState。
        original = QApplication.applicationState
        QApplication.applicationState = staticmethod(
            lambda: Qt.ApplicationState.ApplicationInactive
        )
        try:
            chain._check_activation()
            until(qtbot, lambda: not tray.menu().is_open())
        finally:
            QApplication.applicationState = original
        assert app is not None

    def test_theme_rerender_icon(self, qtbot):
        """主题切换重渲染托盘图标。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], **self._STYLE)
        tray._tray.icon()
        tray.set_theme("dark")
        QApplication.processEvents()
        after = tray._tray.icon()
        assert after is not None


class TestVisibility:
    """显隐与可用性。"""

    def test_show_without_tray_support_warns(self, qtbot, monkeypatch):
        """无托盘支持时 show 发 warning 不崩溃。"""
        from PySide6.QtWidgets import QSystemTrayIcon

        monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", staticmethod(lambda: False))
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}])
        with pytest.warns(UserWarning):
            tray.show()

    def test_is_available_static(self):
        """is_available 返回布尔值。"""
        assert isinstance(SystemTray.is_available(), bool)

    def test_set_tooltip_and_icon(self, qtbot):
        """tooltip 与图标可更新。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}])
        tray.set_tooltip("新提示")
        tray.set_icon("mdi:home")
        tray.set_icon(None)
        QApplication.processEvents()
        assert tray.is_visible() is False


class TestTrayPreview:
    """托盘图标悬停预览：原生 tooltip 让位与矩形计算。"""

    def test_preview_clears_native_tooltip(self, qtbot):
        """传 preview 时原生 tooltip 清空，避免两套提示同弹。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], tooltip="原生", preview="文字")
        assert tray._preview_value == "文字"
        assert tray._tray.toolTip() == ""

    def test_no_preview_keeps_tooltip(self, qtbot):
        """不传 preview 时原生 tooltip 保留。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], tooltip="保留")
        assert tray._preview_value is None
        assert tray._tray.toolTip() == "保留"

    def test_set_preview_none_closes(self, qtbot):
        """set_preview(None) 关闭浮层并清空引用。"""
        tray = _tray(qtbot, preview="文字")
        tray.set_preview(None)
        assert tray._preview_value is None
        assert tray._preview_popup is None
        assert tray.preview_visible() is False

    def test_close_preview_clears_state(self, qtbot):
        """close_preview 后浮层引用与悬停状态复位。"""
        tray = _tray(qtbot, preview="文字")
        tray._preview_popup = None
        tray._hover_inside = True
        tray.close_preview()
        assert tray._preview_popup is None
        assert tray._hover_inside is False

    def test_preview_uses_popover_with_arrow(self, qtbot, monkeypatch):
        """托盘预览复用 Popover 组件：气泡箭头 + 置顶 + 禁翻转。

        阴影档位按平台分叉：mac 用 none（贴菜单栏弹出时阴影留白会被
        可用区钳制撑成大空隙），其余平台 sm——断言取两档之一。
        """
        from PySide6.QtCore import QPoint, QRect, Qt

        import hero_side_ui.components.system_tray.system_tray as mod
        from hero_side_ui.components.popover import Popover

        cursor = QPoint(960, 1008)
        monkeypatch.setattr(mod.QCursor, "pos", staticmethod(lambda: cursor))
        tray = _tray(qtbot, preview="文字")
        anchor = QRect(cursor.x() - 8, 1000, 16, 16)
        monkeypatch.setattr(tray._tray, "geometry", lambda: anchor)
        monkeypatch.setattr(tray._tray, "isVisible", lambda: True)
        tray._hover_inside = True
        tray._show_preview_if_still_hovering()
        popup = tray._preview_popup
        assert isinstance(popup, Popover)
        assert popup._arrow is True
        assert popup._shadow in ("none", "sm")
        assert popup._allow_flip is False
        assert popup.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
        assert popup._content is not None
        assert popup.isVisible()
        tray.close_preview()
        assert tray.preview_visible() is False

    def test_preview_placement_above_icon(self, qtbot, monkeypatch):
        """屏幕正常时浮层在图标上方（placement=top），贴顶换 bottom。"""
        from PySide6.QtCore import QPoint, QRect

        import hero_side_ui.components.system_tray.system_tray as mod

        tray = _tray(qtbot, preview="文字")
        # 底部任务栏场景：图标包住光标且 y 很大 → top
        cursor = QPoint(960, 1008)
        monkeypatch.setattr(mod.QCursor, "pos", staticmethod(lambda: cursor))
        anchor = QRect(cursor.x() - 8, 1000, 16, 16)
        monkeypatch.setattr(tray._tray, "geometry", lambda: anchor)
        monkeypatch.setattr(tray._tray, "isVisible", lambda: True)
        tray._hover_inside = True
        tray._show_preview_if_still_hovering()
        assert tray._preview_popup._actual_placement == "top"
        tray.close_preview()

        # 顶部任务栏场景：图标贴顶 → bottom
        tray2 = _tray(qtbot, preview="文字")
        cursor2 = QPoint(960, 18)
        monkeypatch.setattr(mod.QCursor, "pos", staticmethod(lambda: cursor2))
        anchor2 = QRect(cursor2.x() - 8, 10, 16, 16)
        monkeypatch.setattr(tray2._tray, "geometry", lambda: anchor2)
        monkeypatch.setattr(tray2._tray, "isVisible", lambda: True)
        tray2._hover_inside = True
        tray2._show_preview_if_still_hovering()
        assert tray2._preview_popup._actual_placement == "bottom"
        tray2.close_preview()

    def test_preview_anchor_shims_tray_icon(self, qtbot, monkeypatch):
        """隐形垫片钉在托盘图标矩形上，作为 Popover 的几何锚点。"""
        from PySide6.QtCore import QPoint, QRect

        import hero_side_ui.components.system_tray.system_tray as mod

        cursor = QPoint(960, 1008)
        monkeypatch.setattr(mod.QCursor, "pos", staticmethod(lambda: cursor))
        tray = _tray(qtbot, preview="文字")
        anchor = QRect(cursor.x() - 8, 1000, 16, 16)
        monkeypatch.setattr(tray._tray, "geometry", lambda: anchor)
        monkeypatch.setattr(tray._tray, "isVisible", lambda: True)
        tray._hover_inside = True
        tray._show_preview_if_still_hovering()
        shim = tray._preview_anchor
        assert shim is not None
        assert shim.geometry() == anchor
        assert not shim.isVisible()  # 垫片永不显示
        tray.close_preview()

    def test_show_preview_keeps_visible_popup(self, qtbot, monkeypatch):
        """浮层已显示时重复触发不销毁重建（半秒闪烁循环的防线）。"""
        from PySide6.QtCore import QPoint, QRect

        import hero_side_ui.components.system_tray.system_tray as mod

        cursor = QPoint(960, 1008)
        monkeypatch.setattr(mod.QCursor, "pos", staticmethod(lambda: cursor))
        tray = _tray(qtbot, preview="文字")
        anchor = QRect(cursor.x() - 8, 1000, 16, 16)
        monkeypatch.setattr(tray._tray, "geometry", lambda: anchor)
        monkeypatch.setattr(tray._tray, "isVisible", lambda: True)
        tray._hover_inside = True
        tray._show_preview_if_still_hovering()
        assert tray.preview_visible()
        popup = tray._preview_popup
        # 模拟延迟期满后的再次触发：修复前这里会杀浮层重建并把
        # _hover_inside 打回 False，下一拍轮询误判「新进入」再排延迟，
        # 形成「关了又开」的半秒周期闪烁。
        tray._show_preview_if_still_hovering()
        assert tray._preview_popup is popup
        assert popup.isVisible()
        assert tray._hover_inside is True
        tray.close_preview()


class TestMacNativeMenu:
    """mac 原生菜单：路由、快捷键语义、挂载策略与动作回发。"""

    def test_default_style_routes_by_platform(self, qtbot):
        """mac/Linux 上 auto 路由到原生；其余平台自绘。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}])
        if native_platform:
            assert tray.menu_style() == "native"
            assert tray.menu() is None
        else:
            assert tray.menu_style() == "custom"
            assert tray.menu() is not None

    def test_custom_style_forces_heroui_menu(self, qtbot):
        """menu_style='custom' 在原生平台也用 HeroUI ContextMenu。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], menu_style="custom")
        assert tray.menu_style() == "custom"
        assert tray.menu() is not None
        assert tray.native_menu() is None

    def test_native_style_unsupported_warns_and_falls_back(self, qtbot):
        """不支持原生菜单的平台强制 native：告警并回退 auto。"""
        if native_platform:
            pytest.skip("mac/Linux 上 native 是合法取值，不触发回退")
        with pytest.warns(UserWarning, match="only supported on macOS"):
            tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], menu_style="native")
        assert tray.menu_style() == "custom"

    def test_invalid_menu_style_rejected(self, qtbot):
        """非法 menu_style 取值报错。"""
        with pytest.raises(ValueError):
            SystemTray(items=[{"key": "a", "content": "A"}], menu_style="system")

    def test_default_menu_style_static(self):
        """default_menu_style 按平台返回 native / custom。"""
        assert SystemTray.default_menu_style() == ("native" if native_platform else "custom")

    @requires_mac
    def test_native_menu_structure(self, qtbot):
        """原生 QMenu 结构：文案、图标、勾选、禁用、分割线、子菜单。"""
        tray = _tray(
            qtbot,
            items=[
                {"key": "open", "content": "打开", "icon": "mdi:window-open"},
                {
                    "key": "theme",
                    "content": "主题",
                    "children": [
                        {"key": "light", "content": "浅色", "is_checked": True},
                        {"key": "dark", "content": "深色", "show_divider": True},
                    ],
                },
                {"key": "quit", "content": "退出", "show_divider": True},
            ],
            menu_style="native",
        )
        menu = tray.native_menu()
        # 构造期未构建（无挂载动作）；show 才 build。这里直接驱动内部构建。
        menu = tray._ensure_native_menu()
        texts = [a.text() for a in menu.actions() if not a.isSeparator()]
        assert texts == ["打开", "主题", "退出"]
        seps = [a for a in menu.actions() if a.isSeparator()]
        assert len(seps) == 1  # quit 的前置分割线
        theme = next(a for a in menu.actions() if a.text() == "主题")
        assert theme.menu() is not None
        sub_texts = [a.text() for a in theme.menu().actions() if not a.isSeparator()]
        assert sub_texts == ["浅色", "深色"]
        light = next(a for a in theme.menu().actions() if a.text() == "浅色")
        assert light.isCheckable() and light.isChecked()
        assert menu.actions()[0].icon().isNull() is False

    # ---- Linux StatusNotifier 路径（QMenu 纯 Qt 结构，结构断言与 mac 共通）----

    @requires_linux
    def test_linux_menu_structure_matches_mac(self, qtbot):
        """Linux 原生菜单结构与 mac 用例同款断言（纯 Qt QMenu 平台无关）。"""
        tray = _tray(
            qtbot,
            items=[
                {"key": "open", "content": "打开", "icon": "mdi:window-open"},
                {
                    "key": "theme",
                    "content": "主题",
                    "children": [
                        {"key": "light", "content": "浅色", "is_checked": True},
                        {"key": "dark", "content": "深色", "show_divider": True},
                    ],
                },
                {"key": "quit", "content": "退出", "show_divider": True},
            ],
            menu_style="native",
        )
        menu = tray._ensure_native_menu()
        texts = [a.text() for a in menu.actions() if not a.isSeparator()]
        assert texts == ["打开", "主题", "退出"]
        theme = next(a for a in menu.actions() if a.text() == "主题")
        assert theme.menu() is not None
        light = next(a for a in theme.menu().actions() if a.text() == "浅色")
        assert light.isCheckable() and light.isChecked()

    @requires_linux
    def test_linux_shortcut_passthrough(self, qtbot):
        """Linux 无 mac 符号交换：ctrl 直通 Qt Control。"""
        from PySide6.QtGui import QKeySequence

        from hero_side_ui.components.system_tray._native_menu import mac_key_sequence

        seq = mac_key_sequence(["ctrl", "O"])
        assert seq.toString() == "Ctrl+O"
        seq = mac_key_sequence(["command", "D"])
        # command 在 Linux 无 ⌘ 语义，原样映射 Qt Ctrl（HeroUI command=⌘=Ctrl）
        assert seq.toString() == "Ctrl+D"
        assert mac_key_sequence([]) is None

    @requires_linux
    def test_linux_mount_always_on(self, qtbot):
        """Linux 挂载规则：有菜单数据恒挂载，绑定不卸载（右键无其他投递路径）。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], menu_style="native")
        tray.show()
        assert tray._tray.contextMenu() is not None
        # mac 规则会因 left/right 绑定卸载菜单；Linux 必须保持挂载。
        tray.bind("left", lambda: None)
        assert tray._tray.contextMenu() is not None
        tray.bind("right", lambda: None)
        assert tray._tray.contextMenu() is not None
        tray.hide()

    @requires_linux
    def test_linux_about_hide_resets_session(self, qtbot):
        """Linux 菜单关闭走 aboutToHide 复位会话，不依赖鼠标轮询。"""
        from PySide6.QtCore import QPoint

        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], menu_style="native")
        menu = tray._ensure_native_menu()
        menu.popup(QPoint(10, 10))
        until(lambda: tray._native_menu_open is True)
        menu.close()
        until(lambda: tray._native_menu_open is False)
        assert tray._native_poll is None or not tray._native_poll.isActive()

    @requires_mac
    def test_native_shortcut_symbols(self, qtbot):
        """快捷键 token 经交换后落位正确：ctrl→⌃、command→⌘。"""
        from PySide6.QtGui import QKeySequence

        from hero_side_ui.components.system_tray._native_menu import mac_key_sequence

        # HeroUI 语义 ctrl = Control 键 = Qt Meta（mac 显示 ⌃）
        seq = mac_key_sequence(["ctrl", "O"])
        assert seq.toString() == "Meta+O"
        # HeroUI 语义 command = ⌘ = Qt Ctrl（mac 显示 ⌘）
        seq = mac_key_sequence(["command", "D"])
        assert seq.toString() == "Ctrl+D"
        seq = mac_key_sequence(["ctrl", "alt", "L"])
        assert seq.toString() == "Meta+Alt+L"
        assert mac_key_sequence([]) is None
        assert QKeySequence.count(mac_key_sequence(["ctrl"])) > 0

    @requires_mac
    def test_native_menu_mount_policy(self, qtbot):
        """挂载策略：无 left/right 绑定时挂菜单，绑定后卸载。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], menu_style="native")
        tray.show()
        assert tray._tray.contextMenu() is not None
        tray.bind("left", lambda: None)
        assert tray._tray.contextMenu() is None
        tray.bind("middle", lambda: None)
        assert tray._tray.contextMenu() is None
        tray.unbind("left")
        assert tray._tray.contextMenu() is not None
        # 修饰键绑定不影响挂载判定
        tray.bind("ctrl+left", lambda: None)
        assert tray._tray.contextMenu() is not None
        tray.hide()

    @requires_mac
    def test_native_menu_action_routing(self, qtbot):
        """菜单项激活：menu: 键绑定回调优先，否则 triggered 信号（mac 版）。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], menu_style="native")
        called = []
        tray.bind("menu:a", lambda: called.append("hit"))
        tray._on_native_menu_action("a")
        assert called == ["hit"]
        seen = []
        tray.triggered.connect(lambda t: seen.append(t))
        tray._on_native_menu_action("nope")
        assert seen == ["menu:nope"]

    @requires_linux
    def test_linux_action_routing_matches_mac(self, qtbot):
        """菜单项激活路由在 Linux 同样成立（纯 Qt 信号逻辑）。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], menu_style="native")
        called = []
        tray.bind("menu:a", lambda: called.append("hit"))
        tray._on_native_menu_action("a")
        assert called == ["hit"]
        seen = []
        tray.triggered.connect(lambda t: seen.append(t))
        tray._on_native_menu_action("nope")
        assert seen == ["menu:nope"]

    @requires_linux
    def test_native_set_items_rebuilds(self, qtbot):
        """set_items 置空缓存并重建原生菜单（Linux 同款，mac 版见上）。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], menu_style="native")
        tray.show()
        before = tray.native_menu()
        tray.set_items([{"key": "b", "content": "B"}])
        after = tray.native_menu()
        assert after is not before
        texts = [a.text() for a in tray._tray.contextMenu().actions() if a.text()]
        assert texts == ["B"]
        tray.hide()

    @requires_linux
    def test_native_menu_from_context_menu_items(self, qtbot):
        """ContextMenuSection / ContextMenuItem 实例树也能转原生菜单。"""
        from hero_side_ui import ContextMenuItem, ContextMenuSection

        section = ContextMenuSection("分组")
        section.add_item(ContextMenuItem(key="s1", content="项一"))
        section.add_item(ContextMenuItem(key="s2", content="项二", is_disabled=True))
        tray = _tray(qtbot, items=[section], menu_style="native")
        menu = tray._ensure_native_menu()
        acts = [a for a in menu.actions() if a.text()]
        assert acts[0].text() == "分组"
        assert acts[0].isEnabled() is False  # 分组标题禁用
        assert acts[1].text() == "项一"
        assert acts[2].text() == "项二"
        assert acts[2].isEnabled() is False

    @requires_linux
    def test_native_menu_guard_relaxed(self, qtbot):
        """原生风格不套用左/右键守卫（点击语义由平台协议接管）。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], menu_style="native")
        # 原生风格下菜单非空但没有 left/right open_menu 绑定也不报错。
        assert tray.bindings() == {}
        tray.bind("middle", lambda: None)
        tray.unbind("middle")

    @requires_linux
    def test_native_style_ignores_external_menu(self, qtbot):
        """原生风格下 menu= 实例被忽略并告警。"""
        from hero_side_ui import ContextMenu

        menu = ContextMenu(items=[{"key": "a", "content": "A"}])
        with pytest.warns(UserWarning, match="ignored"):
            tray = _tray(qtbot, menu=menu, menu_style="native")
        assert tray.menu() is None

    @requires_mac
    def test_mac_brand_icon_colored(self, qtbot):
        """mac 托盘品牌图标保持彩色（不模板化）：品牌色彩在菜单栏成立。"""
        tray = _tray(qtbot, items=[{"key": "a", "content": "A"}], menu_style="native")
        assert tray._tray_icon.isMask() is False
        # 品牌蓝底色方块真实渲染（采样中心像素应为品牌蓝）。
        from PySide6.QtGui import QColor

        pixmap = tray._tray_icon.pixmap(36, 36)
        center = pixmap.toImage().pixelColor(18, 18)
        assert center.alpha() > 200
        # custom 风格同款彩色渲染。
        tray2 = _tray(qtbot, items=[{"key": "a", "content": "A"}], menu_style="custom")
        assert tray2._tray_icon.isMask() is False
