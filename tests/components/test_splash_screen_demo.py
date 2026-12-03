"""验证启动画面的命令行、展厅加载和重播。"""

import re
import runpy
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

_DEMO = Path(__file__).resolve().parents[2] / "examples" / "splash_screen" / "demo.py"


@pytest.fixture(scope="module")
def demo_module():
    """从可直接执行的演示脚本加载入口。

    Returns:
        包含演示控制器和参数解析函数的模块命名空间。
    """
    return runpy.run_path(str(_DEMO))


@pytest.fixture(scope="module")
def parse_args(demo_module):
    """取得独立的示例参数解析函数。

    Args:
        demo_module: 已加载的演示入口。

    Returns:
        可以独立运行的参数解析函数。
    """
    return demo_module["_parse_args"]


@pytest.mark.parametrize(
    ("argv", "mode", "custom", "animate", "duration"),
    [
        ([], "success", False, True, None),
        (["--success"], "success", False, True, None),
        (["--failure"], "failure", False, True, None),
        (["--custom", "--duration-ms", "900"], "success", True, True, 900),
        (["--success", "--no-animation"], "success", False, False, None),
        (["--measure-first-frame"], "measure", False, True, None),
    ],
)
def test_splash_screen_demo_options(parse_args, argv, mode, custom, animate, duration):
    """各启动场景和动画选项都通过同一个命令入口。"""
    args = parse_args(argv)
    assert (args.mode, args.custom, not args.no_animation, args.duration_ms) == (
        mode,
        custom,
        animate,
        duration,
    )


@pytest.mark.parametrize(
    "argv", [["--success", "--failure"], ["--duration-ms", "-1"], ["--duration-ms", "2147483648"]]
)
def test_splash_screen_demo_invalid_options(parse_args, argv):
    """互斥场景和超出 Qt 范围的时长在启动前报错。"""
    with pytest.raises(SystemExit) as error:
        parse_args(argv)
    assert error.value.code == 2


@pytest.mark.parametrize(
    ("argv", "logo", "text"),
    [
        ([], False, False),
        (["--logo-entrance"], True, False),
        (["--text-entrance"], False, True),
        (["--logo-entrance", "--text-entrance"], True, True),
        (["--logo-entrance", "--no-logo-entrance", "--text-entrance"], False, True),
        (["--text-entrance", "--no-text-entrance", "--logo-entrance"], True, False),
    ],
)
def test_demo_accepts_independent_entrance_flags(parse_args, argv, logo, text):
    """示例默认关闭入场动画，两项动画可独立开启和关闭。"""
    args = parse_args(argv)
    assert (args.logo_entrance, args.text_entrance) == (logo, text)
    assert not args.no_logo_glow
    assert not args.no_animation


def test_demo_can_disable_logo_glow_with_entrance_enabled(parse_args):
    """关闭背光时仍可播放 Logo 入场。"""
    args = parse_args(["--logo-entrance", "--no-logo-glow"])
    assert args.logo_entrance
    assert args.no_logo_glow
    assert not args.no_animation


def test_catalog_covers_documented_components(demo_module):
    """每个已完成的组件都有对应的展厅入口和独立示例。"""
    from splash_screen._catalog import read_catalog

    import hero_side_ui

    entries = read_catalog(demo_module["_CATALOG"])
    readme = (_DEMO.parents[2] / "README.md").read_text(encoding="utf-8")
    documented = re.findall(r"^\|\s*([A-Za-z0-9 ]+)[^|\n]*\|[^|\n]+\|\s*✅", readme, re.M)
    expected = {name.replace(" ", "").casefold() for name in documented}
    assert expected == {entry.name.casefold() for entry in entries}
    assert {entry.name for entry in entries} <= set(hero_side_ui.__all__)


def test_demo_loads_catalog_then_opens_interactive_gallery(demo_module, qapp, qtbot, monkeypatch):
    """首帧后在后台加载目录，交接后可以搜索、预览和打开独立示例。"""
    from splash_screen import _catalog
    from splash_screen._gallery import ComponentGallery

    from hero_side_ui import Button, Card, SplashScreen

    calls = []
    entrances = []
    open_calls = []
    gui_thread = threading.get_ident()
    read_catalog = _catalog.read_catalog
    show_splash = SplashScreen.show

    def observe_first_frame(splash):
        """覆盖显示请求返回前就已收到首帧的情况。

        Args:
            splash: 即将显示的启动画面。
        """
        splash.first_frame_ready.connect(lambda: calls.append(("first", threading.get_ident())))
        splash.entrance_finished.connect(lambda: entrances.append(True))
        splash.failed.connect(failures.append)
        with qtbot.waitSignal(splash.first_frame_ready, timeout=5000):
            show_splash(splash)

    def record_read(path):
        """记录读取目录的线程，并执行实际文件读取。

        Args:
            path: 组件目录所在的文件。

        Returns:
            读到的组件目录。
        """
        calls.append(("read", threading.get_ident()))
        return read_catalog(path)

    def open_demo(program, arguments, working_directory):
        """记录独立进程的解释器、参数和工作目录。

        Args:
            program: 当前 Python 解释器。
            arguments: 示例脚本的路径。
            working_directory: 执行示例的仓库目录。

        Returns:
            成功启动及进程编号。
        """
        open_calls.append((program, arguments, working_directory))
        return True, 42

    monkeypatch.setattr(_catalog, "read_catalog", record_read)
    monkeypatch.setattr(
        sys.modules[ComponentGallery.__module__],
        "QProcess",
        SimpleNamespace(startDetached=open_demo),
    )
    clock = [0.0]
    failures = []
    monkeypatch.setattr(SplashScreen, "show", observe_first_frame)
    controller = demo_module["LaunchDemo"]
    monkeypatch.setitem(controller.start.__globals__, "perf_counter", lambda: clock[0])
    demo = controller(qapp, animate=False)
    demo.start()
    splash = demo._splash
    qtbot.waitUntil(lambda: demo._window is not None or bool(failures), timeout=8000)
    assert not failures

    window = demo._window
    qtbot.addWidget(window)
    clock[0] = 2.5
    qtbot.waitUntil(lambda: 0 < splash.progress() < 100)
    assert not window.isVisible()
    assert splash.isVisible()
    with qtbot.waitSignal(splash.closed, timeout=5000):
        clock[0] = 5.0

    assert window.isVisible()
    assert [phase for phase, _ in calls] == ["first", "read"]
    assert calls[0][1] == gui_thread != calls[1][1]
    gallery = window.findChild(ComponentGallery)
    assert gallery.tabs.current_key() == "catalog"
    assert gallery.search.width() > window.width() / 2
    assert gallery.findChild(Card, "ColorPalette") is None
    gallery.pages.set_page(gallery.pages.total())
    assert gallery.findChild(Card, "ScreenColorPicker").isVisible()
    gallery.search.set_text("色板")
    assert gallery.pages.current_page() == 1
    assert gallery.findChild(Card, "ColorPalette").isVisible()
    assert not gallery.findChild(Card, "ColorPicker").isVisible()
    gallery.categories.set_selected_keys({"基础与展示"})
    assert not gallery.findChild(Card, "ColorPalette").isVisible()
    gallery.search.set_text("button")
    button_card = gallery.findChild(Card, "Button")
    assert button_card.isVisible()
    button_card.findChild(Button).click()
    assert open_calls == [
        (sys.executable, [str(_DEMO.parents[1] / "button" / "demo.py")], str(_DEMO.parents[2]))
    ]

    gallery.tabs.set_selected("overview", animate=False)
    assert gallery.tabs.panel_at(1).layout().itemAt(0).widget().isVisible()
    gallery.tabs.set_selected("startup", animate=False)
    failure = next(
        button
        for button in gallery.tabs.panel_at(2).findChildren(Button)
        if button.text() == "模拟启动失败"
    )
    calls.clear()
    failure.click()
    replay = demo._splash
    qtbot.waitUntil(lambda: len(entrances) == 2, timeout=5000)
    with qtbot.waitSignal(replay.failed, timeout=5000):
        clock[0] = 10.0
    back = next(button for button in replay.findChildren(Button) if button.text() == "返回展厅")
    with qtbot.waitSignal(replay.closed, timeout=5000):
        back.click()
    assert demo._window is window
    assert window.isVisible()
    assert gallery.tabs.current_key() == "startup"
    assert gallery.search.text() == "button"
    assert calls == [("first", gui_thread)]


def test_demo_reports_a_missing_catalog(demo_module, qapp, qtbot, monkeypatch, tmp_path):
    """真实的索引读取失败显示原因，并提供关闭启动画面的按钮。"""
    from hero_side_ui import Button, SplashScreen

    controller = demo_module["LaunchDemo"]
    monkeypatch.setitem(controller.start.__globals__, "_CATALOG", tmp_path / "missing.json")
    quit_calls = []
    errors = []
    show_splash = SplashScreen.show

    def observe_error(splash):
        """在显示前记录后台加载可能立即报告的错误。

        Args:
            splash: 即将显示的启动画面。
        """
        splash.failed.connect(errors.append)
        show_splash(splash)

    monkeypatch.setattr(SplashScreen, "show", observe_error)
    monkeypatch.setattr(qapp, "quit", lambda: quit_calls.append(True))
    demo = controller(qapp, animate=False)
    demo.start()
    splash = demo._splash
    qtbot.waitUntil(lambda: bool(errors), timeout=5000)
    assert "missing.json" in errors[0]
    assert demo._window is None
    close = next(button for button in splash.findChildren(Button) if button.text() == "关闭示例")
    with qtbot.waitSignal(splash.closed, timeout=5000):
        close.click()
    assert quit_calls == [True]
