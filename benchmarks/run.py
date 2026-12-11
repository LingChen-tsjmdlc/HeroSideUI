"""采集 HeroSideUI 组件性能数据。每类负载使用独立 Qt 进程。"""

from __future__ import annotations

import argparse
import ctypes
import json
import math
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
from ctypes import wintypes
from datetime import datetime
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_MEDIA_BACKEND", "ffmpeg")
sys.path.insert(0, str(ROOT))

from fixtures import make_fixture, mass_widget  # noqa: E402
from PySide6.QtCore import (  # noqa: E402
    QAbstractAnimation,
    QCoreApplication,
    QEvent,
    QEventLoop,
    QObject,
    Qt,
    QTimer,
    qInstallMessageHandler,
    qVersion,
)
from PySide6.QtGui import QPixmap  # noqa: E402
from PySide6.QtWidgets import QAbstractScrollArea, QApplication, QVBoxLayout, QWidget  # noqa: E402

import hero_side_ui as ui  # noqa: E402

EXCLUDED_CORE = {
    "ContextMenuProvider",
    "HeroSideUIProvider",
    "ScrollStyle",
    "SmoothScroll",
    "StatePalette",
    "ThemeProvider",
}
SPECIAL = {"ContextMenu", "FlowLayout", "SystemTray", "ToastProvider"}
ANIMATED = {
    "Accordion",
    "Carousel",
    "CircularProgress",
    "ColorPicker",
    "Drawer",
    "Progress",
    "Slider",
    "Skeleton",
    "Spinner",
    "Switch",
    "Tabs",
    "Tree",
}
MASS = {
    "mixed": (300, 1000, 2000),
    "mixed-visible": (300, 1000),
    "button-visible": (300, 1000),
    "switch-visible": (300, 1000),
    "select": (300, 1000),
    "form": (300, 1000),
    "text": (1000, 3000),
    "flow": (300, 1000, 3000),
    "tree": (300, 1000, 3000),
    "tree-collapsed": (300, 1000, 3000),
    "table-default": (300, 1000),
    "table-virtual": (300, 1000, 3000, 10000),
    "listbox": (300, 1000, 3000),
    "accordion": (300, 1000),
}


class _PaintWaveMeter(QObject):
    """记录顶层窗口的 Qt backing store 更新请求时间。"""

    def __init__(self, windows: list[QWidget]):
        """给此次测量涉及的窗口安装观察器。

        Args:
            windows: 需要计数的宿主和弹层。
        """
        super().__init__()
        self.times: list[float] = []
        self.windows = windows
        for window in windows:
            window.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """累计进入事件循环的更新时间。

        Args:
            watched: 事件的目标对象。
            event: Qt 事件。

        Returns:
            False，允许事件继续交给实际组件。
        """
        if event.type() == QEvent.Type.UpdateRequest:
            self.times.append(perf_counter())
        return False


def _ms(start: float) -> float:
    """计算毫秒耗时。

    Args:
        start: perf_counter 开始值。

    Returns:
        墙钟耗时毫秒。
    """
    return (perf_counter() - start) * 1000


def _stats(samples: list[float]) -> dict | None:
    """汇总分布，p95 取最近秩。

    Args:
        samples: 耗时样本，单位毫秒。

    Returns:
        统计字典。无样本时为 None。
    """
    if not samples:
        return None
    ordered = sorted(samples)
    return {
        "n": len(samples),
        "p50": round(statistics.median(ordered), 3),
        "p95": round(ordered[math.ceil(len(ordered) * 0.95) - 1], 3),
        "max": round(ordered[-1], 3),
    }


def _memory() -> int | None:
    """读取 Windows 进程工作集。

    Returns:
        驻留字节数，其他平台返回 None。
    """
    if sys.platform != "win32":
        return None

    class Counters(ctypes.Structure):
        """对应 Win32 PROCESS_MEMORY_COUNTERS 结构。"""

        _fields_ = [
            ("cb", wintypes.DWORD),
            ("faults", wintypes.DWORD),
            *[(f"counter_{i}", ctypes.c_size_t) for i in range(8)],
        ]

    current = ctypes.windll.kernel32.GetCurrentProcess
    current.restype = wintypes.HANDLE
    get_info = ctypes.windll.psapi.GetProcessMemoryInfo
    get_info.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    if get_info(current(), counters, counters.cb):
        return counters.counter_1
    return None


def _host() -> QWidget:
    """建立位置固定的离屏窗口。

    Returns:
        带垂直布局的宿主。
    """
    widget = QWidget()
    widget.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    widget.move(30, 30)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(0, 0, 0, 0)
    return widget


def _drain() -> None:
    """按顺序提交 Qt 事件和挂起的删除。"""
    QCoreApplication.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def _discard(roots: list[QObject]) -> None:
    """停止活动动画，释放离屏场景。

    Args:
        roots: 需释放的宿主和浮窗。
    """
    from shiboken6 import isValid

    for root in roots:
        if not isValid(root):
            continue
        for timer in root.findChildren(QTimer):
            timer.stop()
        for animation in root.findChildren(QAbstractAnimation):
            animation.stop()
        if isinstance(root, QWidget):
            root.hide()
        root.deleteLater()
    _drain()


def _wait(milliseconds: int) -> None:
    """运行实际 Qt 事件循环一个固定时段。

    Args:
        milliseconds: 采样时段。
    """
    loop = QEventLoop()
    timer = QTimer(loop)
    timer.setTimerType(Qt.TimerType.PreciseTimer)
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    timer.start(milliseconds)
    loop.exec()


def _render(widget: QWidget, repeat: int, dpr: float = 1.0) -> list[float]:
    """测量将完整控件绘制到复用的 QPixmap 的 CPU 耗时。

    Args:
        widget: 已显示的控件或宿主。
        repeat: 重绘次数。
        dpr: pixmap 设备像素比。

    Returns:
        重绘时间样本。
    """
    if widget.width() <= 0 or widget.height() <= 0:
        return []
    target = QPixmap(round(widget.width() * dpr), round(widget.height() * dpr))
    target.setDevicePixelRatio(dpr)
    widget.render(target)
    samples = []
    for _ in range(repeat):
        started = perf_counter()
        widget.render(target)
        samples.append(_ms(started))
    return samples


def _select_surface(primary: QObject, host: QWidget, initial: set[QWidget]) -> QWidget | None:
    """查找当前可见的浮层或业务组件。

    Args:
        primary: 要压测的公开组件。
        host: 所在的离屏宿主。
        initial: 准备显示之前可见的顶层窗口。

    Returns:
        要绘制的组件。仅原生服务时可能没有窗口。
    """
    candidates = [
        window
        for window in QApplication.topLevelWidgets()
        if window not in initial
        and window is not host
        and window.isVisible()
        and window.width() > 1
    ]
    if candidates:
        return max(candidates, key=lambda w: w.width() * w.height())
    if isinstance(primary, QWidget) and primary.isVisible() and primary.width() > 1:
        return primary
    visible = [
        child for child in host.findChildren(QWidget) if child.isVisible() and child.width() > 1
    ]
    if visible:
        return max(visible, key=lambda w: w.width() * w.height())
    return None


def _native_step(widget: QWidget, count: int = 45) -> tuple[list[float], int, list[int]]:
    """连续变更实际滚动条，等待每一步产生 Qt 重绘。

    Args:
        widget: 含滚动区域的测试控件。
        count: 滚动步数。

    Returns:
        每步耗时、滚动范围及视口像素大小。
    """
    areas = ([widget] if isinstance(widget, QAbstractScrollArea) else []) + widget.findChildren(
        QAbstractScrollArea
    )
    areas = [area for area in areas if area.isVisible() and area.verticalScrollBar().maximum() > 0]
    if not areas:
        return [], 0, []
    area = max(areas, key=lambda item: item.viewport().width() * item.viewport().height())
    bar = area.verticalScrollBar()
    maximum = bar.maximum()
    times = []
    bar.setValue(maximum // 5)
    QCoreApplication.processEvents()
    for i in range(count):
        # 每五步换向，避免采样落在端点或把留白当成有效内容。
        delta = (24 + (i % 3) * 8) * (-1 if (i // 5) % 2 else 1)
        start = perf_counter()
        bar.setValue(min(maximum, max(0, bar.value() + delta)))
        QCoreApplication.processEvents()
        times.append(_ms(start))
    return times, maximum, [area.viewport().width(), area.viewport().height()]


def _single(name: str, repeats: int) -> dict:
    """测量单组件首次构建、暖构建、首开、重绘和代表性交互。

    Args:
        name: 公开组件名。
        repeats: 每个样本独立重建的次数。

    Returns:
        场景统计及原始耗时。
    """
    data = {
        key: []
        for key in (
            "build",
            "first_paint",
            "open_call",
            "open_paint",
            "reopen_paint",
            "render",
            "action",
            "scroll",
            "animation_gap",
        )
    }
    attrs = {}
    for rep in range(repeats):
        initial = set(QApplication.topLevelWidgets())
        host = _host()
        start = perf_counter()
        fixture = make_fixture(name, host)
        data["build"].append(_ms(start))
        if fixture.in_layout:
            host.layout().addWidget(fixture.primary)
        host.resize(540, 420)
        top_level_only = name in {"Window", "SplashScreen", "Dialog"}
        if not top_level_only:
            start = perf_counter()
            host.show()
            QCoreApplication.processEvents()
            if fixture.in_layout:
                data["first_paint"].append(_ms(start))
        preopen = {window for window in QApplication.topLevelWidgets() if window.isVisible()}
        if fixture.open_action:
            start = perf_counter()
            fixture.open_action()
            data["open_call"].append(_ms(start))
            QCoreApplication.processEvents()
            data["open_paint"].append(_ms(start))
        surface = _select_surface(fixture.primary, host, preopen)
        if surface is not None:
            attrs["surface"] = type(surface).__name__
            attrs["size"] = [surface.width(), surface.height()]
            data["render"].extend(_render(surface, 15))
            if rep == repeats - 1:
                scroll, maximum, viewport = _native_step(surface)
                data["scroll"].extend(scroll)
                if scroll:
                    attrs["scroll_range"] = maximum
                    attrs["scroll_viewport"] = viewport
        if (
            rep == repeats - 1
            and fixture.close_action
            and fixture.open_action
            and name not in {"SplashScreen", "Dialog", "Window"}
        ):
            fixture.close_action()
            _wait(330)
            start = perf_counter()
            fixture.open_action()
            QCoreApplication.processEvents()
            data["reopen_paint"].append(_ms(start))
        if rep == repeats - 1 and (fixture.action or name in ANIMATED) and surface is not None:
            root = surface.window()
            meter = _PaintWaveMeter([root])
            if fixture.action:
                attrs["action_name"] = fixture.action_name
                for index in range(12):
                    start = perf_counter()
                    fixture.action(index)
                    QCoreApplication.processEvents()
                    data["action"].append(_ms(start))
                    _wait(28)
            if name in ANIMATED:
                meter.times.clear()
                if fixture.action:
                    fixture.action(14)
                _wait(500)
                data["animation_gap"] = [
                    (b - a) * 1000 for a, b in zip(meter.times, meter.times[1:], strict=False)
                ]
            root.removeEventFilter(meter)
        _discard([*set(QApplication.topLevelWidgets()).difference(initial), host, fixture.primary])
    return {
        "attributes": attrs,
        "stats": {key: _stats(samples) for key, samples in data.items()},
        "samples": {key: [round(x, 3) for x in samples] for key, samples in data.items()},
    }


def _visible_count(root: QWidget) -> int:
    """计算真实出现在视口内的直接压测对象。

    Args:
        root: 压测场景根部件。

    Returns:
        可见区域非空的顶层业务控件数量。
    """
    return sum(
        not child.visibleRegion().isEmpty()
        for child in root.findChildren(QWidget)
        if child.property("benchmark_root")
    )


def _mass(name: str, count: int, repeats: int) -> dict:
    """测量多组件或大数据量场景。

    Args:
        name: 混合或单类工作负载。
        count: 场景逻辑元素总数。
        repeats: 独立运行轮数。

    Returns:
        第一帧、渲染、滚动等阶段的时间分布。
    """
    samples = {
        key: []
        for key in (
            "build",
            "first_paint",
            "render",
            "render_dpr2",
            "scroll",
            "theme",
            "scroll_ranges",
            "rss_mib",
        )
    }
    attrs = {}
    for repeat in range(repeats):
        initial = set(QApplication.topLevelWidgets())
        host = _host()
        mem_before = _memory()
        start = perf_counter()
        widget = mass_widget(name, count)
        samples["build"].append(_ms(start))
        host.layout().addWidget(widget)
        if name.endswith("-visible"):
            host.resize(3840, 2160)
        else:
            host.resize(1280, 760)
        start = perf_counter()
        host.show()
        _drain()
        samples["first_paint"].append(_ms(start))
        mem_after = _memory()
        if mem_before is not None and mem_after is not None:
            samples["rss_mib"].append((mem_after - mem_before) / 1048576)
        attrs["window"] = [host.width(), host.height()]
        attrs["widgets"] = len(host.findChildren(QWidget))
        attrs["visible_bench_widgets"] = _visible_count(host)
        samples["render"].extend(_render(host, 25))
        if host.width() * host.height() <= 3840 * 2160:
            samples["render_dpr2"].extend(_render(host, 15, dpr=2))
        scroll, maximum, viewport = _native_step(host)
        samples["scroll"].extend(scroll)
        samples["scroll_ranges"].append(maximum)
        attrs["scroll_viewport"] = viewport
        if (
            repeat == 0
            and (count <= 1000 and (name != "select" or count <= 300))
            and name in {"mixed", "form", "select", "button-visible", "switch-visible"}
        ):
            provider = ui.ThemeProvider.instance()
            previous = provider.current_theme
            for theme in ("light", "dark"):
                start = perf_counter()
                provider.set_mode(theme)
                QCoreApplication.processEvents()
                if theme != previous:
                    samples["theme"].append(_ms(start))
                previous = theme
        _discard([*set(QApplication.topLevelWidgets()).difference(initial)])
    return {
        "attributes": attrs,
        "stats": {key: _stats(values) for key, values in samples.items()},
        "samples": {key: [round(x, 3) for x in values] for key, values in samples.items()},
    }


def _worker(args: argparse.Namespace) -> None:
    """建立离屏环境，运行并保存一次工作负载。

    Args:
        args: 当前进程测量参数。
    """
    if os.environ.get("QT_QPA_PLATFORM") != "offscreen":
        raise RuntimeError("基准进程仅使用 offscreen。")
    qInstallMessageHandler(lambda *_: None)
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    start = perf_counter()
    ui.HeroSideUIProvider.setup(app, theme="dark")
    setup = _ms(start)
    start = perf_counter()
    if not args.count:
        getattr(ui, args.case)
    lookup = _ms(start)
    if args.count:
        repeats = args.repeat
        if args.count >= 1000 and args.case in {
            "mixed-visible",
            "select",
            "form",
            "listbox",
            "accordion",
        }:
            repeats = min(repeats, 2)
        if (args.count >= 2000 and args.case in {"mixed", "listbox", "tree"}) or (
            args.count >= 1000 and args.case == "select"
        ):
            repeats = 1
        result = _mass(args.case, args.count, repeats)
    else:
        result = _single(args.case, args.repeat)
    result["environment"] = {
        "platform": platform.platform(),
        "qpa": app.platformName(),
        "qt": qVersion(),
        "python": platform.python_version(),
        "library": ui.__version__,
        "setup_ms": round(setup, 3),
        "post_setup_import_ms": round(lookup, 3),
        "screen_dpr": app.primaryScreen().devicePixelRatio(),
    }
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    _discard(list(app.topLevelWidgets()))


def _names() -> list[str]:
    """从实际公开导出找出组件和子组件。

    Returns:
        按名称排序的可视组件及容器类。
    """
    result = set(SPECIAL)
    exports = list(ui.__all__)
    for name in exports:
        if not name[0].isupper() or name in EXCLUDED_CORE:
            continue
        cls = getattr(ui, name)
        if isinstance(cls, type) and issubclass(cls, QWidget):
            result.add(name)
    return sorted(result)


def _run(args: argparse.Namespace) -> None:
    """调度串行隔离进程，并逐条保存结果。

    Args:
        args: 选择范围、重复次数及输出位置。
    """
    app = QApplication([])
    cases = []
    if args.suite in {"single", "all"}:
        cases.extend((name, 0) for name in _names())
    if args.suite in {"mass", "all"}:
        cases.extend((name, count) for name, counts in MASS.items() for count in counts)
    if args.filter:
        cases = [
            (name, count) for name, count in cases if re.search(args.filter, f"{name}:{count}")
        ]
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    output = {
        "recorded": datetime.now().astimezone().isoformat(),
        "commit": commit,
        "suite": args.suite,
        "cases": {},
    }
    target = Path(args.output)
    with tempfile.TemporaryDirectory(prefix="herosideui-bench-") as tmp:
        scratch = Path(tmp) / "result.json"
        for name, count in cases:
            scratch.unlink(missing_ok=True)
            command = [
                sys.executable,
                "-B",
                "-X",
                "faulthandler",
                "-X",
                "utf8",
                str(Path(__file__).resolve()),
                "--case",
                name,
                "--count",
                str(count),
                "--repeat",
                str(args.repeat),
                "--output",
                str(scratch),
            ]
            try:
                launch = perf_counter()
                completed = subprocess.run(
                    command,
                    cwd=ROOT,
                    capture_output=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=args.timeout,
                    check=False,
                )
                result = (
                    json.loads(scratch.read_text(encoding="utf-8")) if scratch.is_file() else {}
                )
                if completed.returncode:
                    result["error"] = {
                        "code": completed.returncode,
                        "stderr": completed.stderr[-2500:],
                    }
                result["process_ms"] = round(_ms(launch), 3)
            except subprocess.TimeoutExpired:
                result = {"error": {"timeout_s": args.timeout}}
            key = f"{name}:{count}" if count else name
            output["cases"][key] = result
            target.write_text(
                json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n",
                encoding="utf-8",
            )
            print(f"{key}: {'ERROR' if 'error' in result else 'OK'}", flush=True)
    del app


def main() -> None:
    """解析命令行并启动基准工具。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("all", "single", "mass"), default="all")
    parser.add_argument("--filter", default="")
    parser.add_argument("--case", default="")
    parser.add_argument("--count", type=int, default=0)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat 至少为 1")
    if args.case:
        _worker(args)
    else:
        _run(args)


if __name__ == "__main__":
    main()
