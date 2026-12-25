"""记录共享样式与动画批次的逐组件数据和调度负载。"""

from __future__ import annotations

import argparse
import json
import os
import sys
from itertools import pairwise
from pathlib import Path
from time import perf_counter

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.environ.get("HSUI_SOURCE_ROOT", str(Path(__file__).resolve().parents[1])))

from environment import collect
from fixtures import make_fixture, mass_widget
from metrics import discard, drain, host_window, render, select_surface, stats_of, wait_ms
from PySide6.QtCore import QAbstractAnimation, QEvent, QObject, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QWidget

import hero_side_ui as ui
from hero_side_ui.themes.theme_values import get_background

COMPONENTS = (
    "Button",
    "ButtonGroup",
    "Link",
    "Input",
    "InputOtp",
    "Textarea",
    "NumberInput",
    "DateInput",
    "TimeInput",
    "ShortcutEditor",
    "Checkbox",
    "CheckboxGroup",
    "Radio",
    "RadioBase",
    "RadioGroup",
    "Text",
    "Title",
    "Subtitle",
    "Body",
    "Caption",
    "Kbd",
    "Card",
    "CardHeader",
    "CardBody",
    "CardFooter",
    "Spacer",
    "Divider",
    "Badge",
    "Chip",
    "Alert",
    "ThemeSwitcher",
    "Switch",
    "Slider",
    "Progress",
    "CircularProgress",
    "Spinner",
    "Skeleton",
    "SplitView",
    "Carousel",
    "Dialog",
    "Drawer",
    "Popover",
    "PopoverContent",
    "Tooltip",
    "Toast",
    "ToastProvider",
    "ToastRegion",
)


def component(name: str, repeats: int, *, record_reopen: bool = False) -> dict:
    """测量组件构建、主题及重复样式请求。

    Args:
        name: 公开组件名。
        repeats: 独立构建次数。
        record_reopen: 是否在关闭后测量已构建弹层的再次打开。

    Returns:
        各项毫秒分布和原始样本。
    """
    samples = {
        key: []
        for key in (
            "build",
            "first_show",
            "theme",
            "theme_settle",
            "same_style",
            "paint_dpr1",
            "paint_dpr2",
            "action",
            "open",
            "close",
        )
    }
    provider = ui.ThemeProvider.instance()
    if record_reopen:
        samples["reopen"] = []
    for iteration in range(repeats + 1):
        provider.set_mode("dark")
        initial = set(QApplication.topLevelWidgets())
        host = host_window()
        host.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        start = perf_counter()
        fixture = make_fixture(name, host)
        build = (perf_counter() - start) * 1000
        widget = fixture.primary
        if fixture.in_layout:
            host.layout().addWidget(widget)
        host.resize(880, 600)
        start = perf_counter()
        host.show()
        drain()
        shown = (perf_counter() - start) * 1000
        if iteration:
            samples["build"].append(build)
            samples["first_show"].append(shown)
        apply = next(
            (
                getattr(widget, method)
                for method in ("_apply_styles", "_apply_style", "_apply_color")
                if callable(getattr(widget, method, None))
            ),
            None,
        )
        if apply is not None:
            start = perf_counter()
            for _ in range(20):
                apply()
            same = (perf_counter() - start) * 50
            if iteration:
                samples["same_style"].append(same)
        for theme in ("light", "dark"):
            start = perf_counter()
            provider.set_mode(theme)
            switched = (perf_counter() - start) * 1000
            drain()
            settled = (perf_counter() - start) * 1000
            if iteration:
                samples["theme"].append(switched)
                samples["theme_settle"].append(settled)
        if fixture.action is not None:
            for index in range(3):
                start = perf_counter()
                fixture.action(index)
                drain()
                if iteration:
                    samples["action"].append((perf_counter() - start) * 1000)
        if fixture.open_action is not None:
            start = perf_counter()
            fixture.open_action()
            drain()
            if iteration:
                samples["open"].append((perf_counter() - start) * 1000)
        # 终态绘制使用实际组件及浮层，动画生命周期在独立负载中验证。
        for root in QApplication.topLevelWidgets():
            for animation in root.findChildren(QAbstractAnimation):
                if animation.loopCount() != -1 and animation.state() != animation.State.Stopped:
                    animation.setCurrentTime(animation.totalDuration())
            # 浮层的 FadeScale 驱动由 Python 持有，也需显式完成原生句柄。
            fade = getattr(root, "_fade", None)
            animation = getattr(fade, "_anim", None)
            if animation is not None and animation.state() != animation.State.Stopped:
                animation.setCurrentTime(animation.totalDuration())
        drain()
        # Toast 队列的卡片是宿主子件，完整绘制需要包含宿主。
        surface = (
            host
            if name in {"ToastRegion", "ToastProvider"}
            else select_surface(widget, host, initial)
        )
        if surface is not None and iteration:
            samples["paint_dpr1"].extend(render(surface, 2, 1.0))
            samples["paint_dpr2"].extend(render(surface, 2, 2.0))
        if fixture.close_action is not None:
            start = perf_counter()
            fixture.close_action()
            drain()
            if iteration:
                samples["close"].append((perf_counter() - start) * 1000)
            if record_reopen and fixture.open_action is not None:
                start = perf_counter()
                fixture.open_action()
                drain()
                if iteration:
                    samples["reopen"].append((perf_counter() - start) * 1000)
                fixture.close_action()
                drain()
        for root in QApplication.topLevelWidgets():
            for animation in root.findChildren(QAbstractAnimation):
                animation.stop()
        discard([*set(QApplication.topLevelWidgets()).difference(initial), host])
    return {"stats": {key: stats_of(value) for key, value in samples.items()}, "samples": samples}


def clock_load(count: int) -> dict:
    """测量同时活跃的 Tween 回调间隔与提交耗时。

    Args:
        count: 同时运行的动画数。

    Returns:
        提交时间、回调间隔、完成数量和 Qt 子对象数。
    """
    from hero_side_ui.animation import tween_value

    owner = QObject()
    times = []
    finished = []
    start = perf_counter()
    for index in range(count):
        tween_value(
            owner,
            f"motion_{index}",
            0.0,
            1.0,
            lambda value, index=index: times.append(perf_counter()) if index == 0 else None,
            duration=500,
            on_finished=lambda: finished.append(True),
        )
    request = (perf_counter() - start) * 1000
    times.clear()
    wait_ms(650)
    gaps = [(right - left) * 1000 for left, right in pairwise(times)]
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    result = {
        "count": count,
        "request_ms": request,
        "gap_ms": stats_of(gaps),
        "finished": len(finished),
        "children_after": len(owner.children()),
        "gap_samples": gaps,
    }
    owner.deleteLater()
    drain()
    return result


class LoopHost(QWidget):
    """统计循环宿主的更新请求，保持真实 Qt 更新路径。"""

    def update(self, *args):
        """记录重绘请求并交给 QWidget。

        Args:
            *args: Qt 更新区域参数。
        """
        self.update_count = getattr(self, "update_count", 0) + 1
        super().update(*args)


def loop_load(count: int) -> dict:
    """测量同宿主多循环的构建、启动、回调及空闲停止。

    Args:
        count: 同时运行的循环数。

    Returns:
        各阶段毫秒、回调间隔和宿主更新次数。
    """
    from hero_side_ui.animation import LoopDriver

    owner = LoopHost()
    owner.resize(120, 60)
    owner.show()
    drain()
    start = perf_counter()
    drivers = [LoopDriver(owner, duration=500) for _ in range(count)]
    build = (perf_counter() - start) * 1000
    times = []
    drivers[0]._anim.valueChanged.connect(lambda _: times.append(perf_counter()))
    start = perf_counter()
    for driver in drivers:
        driver.start()
    request = (perf_counter() - start) * 1000
    times.clear()
    owner.update_count = 0
    wait_ms(3000)
    updates = owner.update_count
    gaps = [(right - left) * 1000 for left, right in pairwise(times)]
    wave_ms = []
    clock = getattr(drivers[0], "_clock", None)
    for index in range(1000):
        if clock is not None:
            for driver in drivers:
                driver._started_at -= 0.008
        start = perf_counter()
        if clock is not None:
            clock._advance()
        else:
            for driver in drivers:
                driver._anim.setCurrentTime(600 + index * 8)
        wave_ms.append((perf_counter() - start) * 1000)
    owner.hide()
    stopped = all(not driver.is_running() for driver in drivers)
    discard([owner])
    return {
        "count": count,
        "build_ms": build,
        "request_ms": request,
        "gap_ms": stats_of(gaps),
        "update_requests": updates,
        "wave_cpu_ms": stats_of(wave_ms),
        "stopped_hidden": stopped,
        "gap_samples": gaps,
        "wave_cpu_samples": wave_ms,
    }


def theme_load(count: int, repeat: int = 6) -> dict:
    """测量混合页面主题广播及事件队列完成耗时。

    Args:
        count: 混合页面的组件数。
        repeat: 明暗切换次数。

    Returns:
        页面构建时间、主题切换分布及原始样本。
    """
    provider = ui.ThemeProvider.instance()
    provider.set_mode("dark")
    host = host_window()
    start = perf_counter()
    widget = mass_widget("mixed", count)
    build = (perf_counter() - start) * 1000
    host.layout().addWidget(widget)
    host.resize(1000, 700)
    host.show()
    drain()
    roots = [child for child in widget.findChildren(QWidget) if child.property("benchmark_root")]
    deferred = getattr(provider, "_deferred", None)
    calls, visible, complete, visible_counts, pending_counts, scroll_times = [], [], [], [], [], []
    for index in range(repeat):
        theme = "light" if index % 2 == 0 else "dark"
        widget.verticalScrollBar().setValue(0)
        drain()
        start = perf_counter()
        provider.set_mode(theme)
        calls.append((perf_counter() - start) * 1000)
        drain()
        visible.append((perf_counter() - start) * 1000)
        assert widget.palette().window().color() == QColor(get_background(theme, mark=False))
        shown = [child for child in roots if not child.visibleRegion().isEmpty()]
        visible_counts.append(len(shown))
        assert all(getattr(child, "_theme", theme) == theme for child in shown)
        pending_counts.append(len(deferred._pending) if deferred is not None else 0)
        # 滚动接管发生在视口外队列完成之前，核对真实新可见区域。
        scroll_start = perf_counter()
        widget.verticalScrollBar().setValue(widget.verticalScrollBar().maximum())
        drain()
        scroll_times.append((perf_counter() - scroll_start) * 1000)
        shown = [child for child in roots if not child.visibleRegion().isEmpty()]
        assert all(getattr(child, "_theme", theme) == theme for child in shown)
        deadline = perf_counter() + 10
        while deferred is not None and deferred._pending and perf_counter() < deadline:
            wait_ms(1)
        assert deferred is None or not deferred._pending
        drain()
        complete.append((perf_counter() - start) * 1000)
    discard([host])
    return {
        "count": count,
        "build_ms": build,
        "theme_ms": stats_of(calls),
        "visible_ms": stats_of(visible),
        "complete_ms": stats_of(complete),
        "calls": calls,
        "visible": visible,
        "complete": complete,
        "visible_root_counts": visible_counts,
        "pending_after_visible": pending_counts,
        "scroll_ms": stats_of(scroll_times),
        "scroll_samples": scroll_times,
    }


def main() -> None:
    """按组件增量保存本批数据。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeat", type=int, default=12)
    parser.add_argument("--filter", default="")
    parser.add_argument("--clock-only", action="store_true")
    parser.add_argument("--theme-only", action="store_true")
    parser.add_argument("--components-only", action="store_true")
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat 必须大于零")
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    ui.HeroSideUIProvider.setup(app, theme="dark")
    result = {"environment": collect(app, ui), "cases": {}, "clock": {}, "loops": {}, "themes": {}}
    args.output.parent.mkdir(parents=True, exist_ok=True)

    def save():
        """写入当前已完成的样本。"""
        args.output.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    if args.theme_only:
        for count in (300, 1000):
            result["themes"][str(count)] = theme_load(count, args.repeat)
            save()
            print(f"Theme {count} OK", flush=True)
        return
    if not args.clock_only:
        for name in COMPONENTS:
            if args.filter and args.filter.lower() not in name.lower():
                continue
            result["cases"][name] = component(name, args.repeat)
            save()
            print(f"{name} OK", flush=True)
    if args.components_only:
        return
    for count in (20, 300, 1000):
        result["clock"][str(count)] = clock_load(count)
        save()
        print(f"Tween {count} OK", flush=True)
        result["loops"][str(count)] = [loop_load(count) for _ in range(3)]
        save()
        print(f"Loop {count} OK", flush=True)


if __name__ == "__main__":
    main()
