"""采集 HeroSideUI 组件性能数据。每类负载使用独立 Qt 进程。"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_MEDIA_BACKEND", "ffmpeg")
sys.path.insert(0, str(ROOT))

from environment import collect as collect_environment  # noqa: E402
from fixtures import MASS_CASES, component_cases, make_fixture, mass_widget  # noqa: E402
from instrument import ClassHooks, Meter  # noqa: E402
from metrics import (  # noqa: E402
    PaintWaveMeter,
    discard,
    drain,
    host_window,
    measure_ms,
    native_step,
    process_memory,
    render,
    select_surface,
    stats_of,
    wait_ms,
)
from PySide6.QtCore import QCoreApplication, Qt, qInstallMessageHandler  # noqa: E402
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402
from variants import NAMES as VARIANT_NAMES  # noqa: E402
from variants import make_variant  # noqa: E402

import hero_side_ui as ui  # noqa: E402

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


def _single(name: str, repeats: int, factory=None, *, scroll_steps: int | None = None) -> dict:
    """测量单组件首次构建、暖构建、首开、重绘和代表性交互。

    Args:
        name: 公开组件名或真实内容变体名。
        repeats: 每个样本独立重建的次数。
        factory: 构造入口，缺省使用组件夹具。
        scroll_steps: 最后一轮的滚动采样数，缺省沿用原样本数。

    Returns:
        场景统计、工作量计数及原始耗时。
    """
    build = factory or make_fixture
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
    counts: dict[str, dict] = {}
    attrs = {}
    for rep in range(repeats):
        last = rep == repeats - 1
        initial = set(QApplication.topLevelWidgets())
        host = host_window()
        hooks = ClassHooks(ui)
        hooks.install()
        start = perf_counter()
        try:
            fixture = build(name, host)
        finally:
            data["build"].append(measure_ms(start))
            hooks.restore()
        if last:
            counts["build"] = hooks.snapshot()
        if fixture.in_layout:
            host.layout().addWidget(fixture.primary)
        host.resize(540, 420)
        if last:
            attrs["widgets"] = len(host.findChildren(QWidget))
        events = Meter()
        events.watch(host)
        top_level_only = name in {"Window", "SplashScreen", "Dialog"}
        if not top_level_only:
            # 输入型弹层可能在窗口分配初始焦点时提前首开。
            host.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            host.setFocus(Qt.FocusReason.OtherFocusReason)
            start = perf_counter()
            host.show()
            QCoreApplication.processEvents()
            if fixture.in_layout:
                data["first_paint"].append(measure_ms(start))
            if last:
                attrs["window"] = [host.width(), host.height()]
                counts["first_paint"] = events.snapshot()
        preopen = {window for window in QApplication.topLevelWidgets() if window.isVisible()}
        if fixture.open_action:
            events.watch(host)
            start = perf_counter()
            fixture.open_action()
            data["open_call"].append(measure_ms(start))
            QCoreApplication.processEvents()
            opened_ms = measure_ms(start)
            if _popup_surface(host, preopen) is not None or not fixture.close_action:
                data["open_paint"].append(opened_ms)
            if last:
                counts["open"] = events.snapshot()
        surface = select_surface(fixture.primary, host, preopen)
        if surface is not None:
            events.watch(surface)
            attrs["surface"] = type(surface).__name__
            attrs["size"] = [surface.width(), surface.height()]
            data["render"].extend(render(surface, 15))
            if last:
                events.reset()
                scroll, maximum, viewport = native_step(surface, scroll_steps or 45)
                data["scroll"].extend(scroll)
                if scroll:
                    attrs["scroll_range"] = maximum
                    attrs["scroll_viewport"] = viewport
                    counts["scroll"] = events.snapshot()
        if (
            fixture.close_action
            and fixture.open_action
            and name not in {"SplashScreen", "Dialog", "Window"}
        ):
            fixture.close_action()
            wait_ms(330)
            # 关闭动画或延迟焦点回调可能把弹层留在打开态。
            gone = _popup_surface(host, preopen) is None
            is_open = getattr(fixture.primary, "is_open", None)
            if gone and (not callable(is_open) or not is_open()):
                events.reset()
                start = perf_counter()
                fixture.open_action()
                QCoreApplication.processEvents()
                reopened_ms = measure_ms(start)
                popup = _popup_surface(host, preopen)
                if popup is not None and (not callable(is_open) or is_open()):
                    data["reopen_paint"].append(reopened_ms)
                    if last:
                        counts["reopen"] = events.snapshot()
        if last and (fixture.action or name in ANIMATED) and surface is not None:
            root = surface.window()
            wave = PaintWaveMeter([root])
            if fixture.action:
                attrs["action_name"] = fixture.action_name
                events.reset()
                for index in range(12):
                    start = perf_counter()
                    fixture.action(index)
                    QCoreApplication.processEvents()
                    data["action"].append(measure_ms(start))
                    wait_ms(28)
                counts["action"] = events.snapshot()
            if name in ANIMATED:
                wave.times.clear()
                if fixture.action:
                    fixture.action(14)
                wait_ms(500)
                data["animation_gap"] = [
                    (b - a) * 1000 for a, b in zip(wave.times, wave.times[1:], strict=False)
                ]
            root.removeEventFilter(wave)
        discard([*set(QApplication.topLevelWidgets()).difference(initial), host, fixture.primary])
    return {
        "kind": "variant" if factory else "component",
        "attributes": attrs,
        "counts": counts,
        "stats": {key: stats_of(samples) for key, samples in data.items()},
        "samples": {key: [round(x, 3) for x in samples] for key, samples in data.items()},
    }


def _popup_surface(host: QWidget, shown_before: set[QWidget]) -> QWidget | None:
    """找到本次动作打开的顶层弹层。

    Args:
        host: 承载触发器的窗口。
        shown_before: 操作前已显示的窗口。

    Returns:
        当前可见的新弹层，或 None。
    """
    return next(
        (
            window
            for window in QApplication.topLevelWidgets()
            if window is not host and window not in shown_before and window.isVisible()
        ),
        None,
    )


def _visible_count(root: QWidget, *, listbox: bool = False) -> int:
    """计算真实出现在视口内的直接压测对象。

    Args:
        root: 压测场景根部件。
        listbox: 按真实列表项类型统计，沿用原逐项装配入口。

    Returns:
        可见区域非空的顶层业务控件数量。
    """
    widgets = root.findChildren(ui.ListboxItem) if listbox else root.findChildren(QWidget)
    return sum(
        not child.visibleRegion().isEmpty()
        for child in widgets
        if listbox or child.property("benchmark_root")
    )


def _local_repaint(host: QWidget, events: Meter, samples: list) -> dict:
    """对一个真实可见的业务控件请求一次局部重绘。

    Args:
        host: 已显示的场景宿主。
        events: 事件计数器，调用前会被重置。
        samples: 追加一次耗时的样本列表。

    Returns:
        这次局部重绘的工作量计数，找不到目标时为空。
    """
    candidates = [
        child
        for child in host.findChildren(QWidget)
        if child.width() > 1 and not child.visibleRegion().isEmpty()
    ]
    marked = [child for child in candidates if child.property("benchmark_root")]
    target = (marked or candidates or [None])[0]
    if target is None:
        return {}
    events.reset()
    start = perf_counter()
    target.update()
    QCoreApplication.processEvents()
    samples.append(measure_ms(start))
    return events.snapshot()


def _mass(name: str, count: int, repeats: int, *, scroll_steps: int | None = None) -> dict:
    """测量多组件或大数据量场景。

    Args:
        name: 混合或单类工作负载。
        count: 场景逻辑元素总数。
        repeats: 独立运行轮数。
        scroll_steps: 每轮的滚动采样数，缺省沿用原样本数。

    Returns:
        第一帧、渲染、滚动等阶段的时间分布与工作量计数。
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
            "local_update",
            "scroll_ranges",
            "rss_mib",
        )
    }
    counts: dict[str, dict] = {}
    attrs = {}
    for repeat in range(repeats):
        last = repeat == repeats - 1
        initial = set(QApplication.topLevelWidgets())
        host = host_window()
        mem_before = process_memory()
        hooks = ClassHooks(ui)
        hooks.install()
        start = perf_counter()
        try:
            widget = mass_widget(name, count)
        finally:
            samples["build"].append(measure_ms(start))
            hooks.restore()
        host.layout().addWidget(widget)
        if name.endswith("-visible"):
            host.resize(3840, 2160)
        else:
            host.resize(1280, 760)
        events = Meter()
        events.watch(host)
        start = perf_counter()
        host.show()
        drain()
        samples["first_paint"].append(measure_ms(start))
        mem_after = process_memory()
        if mem_before is not None and mem_after is not None:
            samples["rss_mib"].append((mem_after - mem_before) / 1048576)
        attrs["window"] = [host.width(), host.height()]
        attrs["widgets"] = len(host.findChildren(QWidget))
        attrs["visible_bench_widgets"] = _visible_count(host, listbox=name == "listbox")
        attrs["dpr"] = host.devicePixelRatioF()
        if last:
            counts["build"] = hooks.snapshot()
            counts["first_paint"] = events.snapshot()
            counts["local_update"] = _local_repaint(host, events, samples["local_update"])
        samples["render"].extend(render(host, 25))
        if host.width() * host.height() <= 3840 * 2160:
            samples["render_dpr2"].extend(render(host, 15, dpr=2))
        events.reset()
        scroll, maximum, viewport = native_step(host, scroll_steps or 45)
        samples["scroll"].extend(scroll)
        samples["scroll_ranges"].append(maximum)
        attrs["scroll_viewport"] = viewport
        if last:
            counts["scroll"] = events.snapshot()
        if (
            repeat == 0
            and (count <= 1000 and (name != "select" or count <= 300))
            and name in {"mixed", "form", "select", "button-visible", "switch-visible"}
        ):
            provider = ui.ThemeProvider.instance()
            previous = provider.current_theme
            for theme in ("light", "dark"):
                events.reset()
                start = perf_counter()
                provider.set_mode(theme)
                QCoreApplication.processEvents()
                if theme != previous:
                    samples["theme"].append(measure_ms(start))
                    counts["theme"] = events.snapshot()
                previous = theme
        discard([*set(QApplication.topLevelWidgets()).difference(initial)])
    return {
        "kind": "mass",
        "attributes": attrs,
        "counts": counts,
        "stats": {key: stats_of(values) for key, values in samples.items()},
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
    setup = measure_ms(start)
    start = perf_counter()
    if not args.count and args.kind != "variant":
        getattr(ui, args.case)
    lookup = measure_ms(start)
    if args.count:
        result = _mass(args.case, args.count, args.repeat, scroll_steps=args.scroll_steps)
    elif args.kind == "variant":
        result = _single(args.case, args.repeat, make_variant, scroll_steps=args.scroll_steps)
    else:
        result = _single(args.case, args.repeat, scroll_steps=args.scroll_steps)
    result["environment"] = {
        **collect_environment(app, ui),
        "setup_ms": round(setup, 3),
        "post_setup_import_ms": round(lookup, 3),
        "repeats": args.repeat,
    }
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    discard(list(app.topLevelWidgets()))


def _run(args: argparse.Namespace) -> None:
    """调度串行隔离进程，并逐条保存结果。

    Args:
        args: 选择范围、重复次数及输出位置。
    """
    app = QApplication([])
    cases = []
    if args.suite in {"single", "all"}:
        cases.extend((name, 0, "component") for name in component_cases())
    if args.suite in {"fixture", "all"}:
        cases.extend((name, 0, "variant") for name in VARIANT_NAMES)
    if args.suite in {"mass", "all"}:
        cases.extend(
            (name, count, "mass") for name, counts in MASS_CASES.items() for count in counts
        )
    if args.filter:
        cases = [case for case in cases if re.search(args.filter, f"{case[0]}:{case[1]}")]
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    output = {
        "recorded": datetime.now().astimezone().isoformat(),
        "commit": commit,
        "suite": args.suite,
        "cases": {},
    }
    target = Path(args.output)
    summary_env = None
    with tempfile.TemporaryDirectory(prefix="herosideui-bench-") as tmp:
        scratch = Path(tmp) / "result.json"
        for name, count, kind in cases:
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
                "--kind",
                kind,
                "--repeat",
                str(args.repeat),
                "--output",
                str(scratch),
            ]
            if args.scroll_steps is not None:
                command.extend(("--scroll-steps", str(args.scroll_steps)))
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
                result["process_ms"] = round(measure_ms(launch), 3)
            except subprocess.TimeoutExpired:
                result = {"error": {"timeout_s": args.timeout}}
            key = f"{name}:{count}" if count else name
            output["cases"][key] = result
            if summary_env is None and isinstance(result.get("environment"), dict):
                summary_env = result["environment"]
                output["environment"] = summary_env
            target.write_text(
                json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n",
                encoding="utf-8",
            )
            print(f"{key}: {'ERROR' if 'error' in result else 'OK'}", flush=True)
    del app


def main() -> None:
    """解析命令行并启动基准工具。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("all", "single", "mass", "fixture"), default="all")
    parser.add_argument("--filter", default="")
    parser.add_argument("--case", default="")
    parser.add_argument("--count", type=int, default=0)
    parser.add_argument(
        "--kind",
        choices=("component", "variant", "mass"),
        default="component",
        help=argparse.SUPPRESS,
    )
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--scroll-steps", type=int)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat 至少为 1")
    if args.scroll_steps is not None and args.scroll_steps < 1:
        parser.error("--scroll-steps 至少为 1")
    if args.case:
        _worker(args)
    else:
        _run(args)


if __name__ == "__main__":
    main()
