"""补充动画、真实滚轮、取色切片和离线媒体负载。"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
from cProfile import Profile
from itertools import pairwise
from pathlib import Path
from pstats import Stats
from time import perf_counter

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_MEDIA_BACKEND", "ffmpeg")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fixtures import ASSETS, OPTIONS, make_fixture, mass_widget
from instrument import ClassHooks
from metrics import (
    PaintWaveMeter,
    discard,
    drain,
    host_window,
    measure_ms,
    render,
    stats_of,
    wait_ms,
)
from PySide6.QtCore import QObject, QPoint, QPointF, QRect, Qt, QTimer, qInstallMessageHandler
from PySide6.QtGui import QColor, QImage, QWheelEvent
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QWidget

import hero_side_ui as ui


def _gaps(timestamps: list[float]) -> dict | None:
    """按事件时间计算更新间隔分布。

    Args:
        timestamps: 单调时钟上的事件时刻。

    Returns:
        间隔分布，单位毫秒。
    """
    return stats_of([(b - a) * 1000 for a, b in pairwise(timestamps)])


def _animation_clock() -> dict:
    """测量共享动画驱动的默认节奏以及精确定时器对照。

    Returns:
        Qt 动画和定时器间隔分布。
    """
    from hero_side_ui.animation import tween_value

    owner = QObject()
    times = []
    tween_value(
        owner, "curve", 0.0, 1.0, lambda _value: times.append(perf_counter()), duration=1200
    )
    wait_ms(1260)

    timer = QTimer(owner)
    timer.setTimerType(Qt.TimerType.PreciseTimer)
    timed = []
    timer.timeout.connect(lambda: timed.append(perf_counter()))
    timer.start(8)
    wait_ms(1200)
    timer.stop()
    return {
        "tween_value_gap_ms": _gaps(times),
        "precise_8ms_gap_ms": _gaps(timed),
        "tween_callbacks": len(times),
    }


def _switch_storm(count: int) -> dict:
    """同步切换指定数量的开关，保持预设弹性及颜色动画。

    Args:
        count: 同屏开关数量。

    Returns:
        切换提交、首轮和动画波次统计。
    """
    host = host_window()
    widget = mass_widget("switch-visible", count)
    host.layout().addWidget(widget)
    host.resize(3840, 2160)
    host.show()
    drain()
    switches = widget.findChildren(ui.Switch)
    meter = PaintWaveMeter([host])
    calls = []
    first = []
    gaps = []
    waves = []
    for index in range(6):
        meter.times.clear()
        start = perf_counter()
        for switch in switches:
            switch.set_is_selected(index % 2 == 0)
        calls.append(measure_ms(start))
        drain()
        first.append(measure_ms(start))
        wait_ms(420)
        gaps.extend((b - a) * 1000 for a, b in pairwise(meter.times))
        waves.append(len(meter.times))
    host.removeEventFilter(meter)
    discard([host])
    return {
        "switches": len(switches),
        "request_ms": stats_of(calls),
        "first_update_ms": stats_of(first),
        "update_gap_ms": stats_of(gaps),
        "update_requests_median": statistics.median(waves),
    }


def _wheel(count: int) -> dict:
    """投递真实 Qt 滚轮事件，测量 ScrollShadow 的平滑滚动。

    Args:
        count: 滚动容器中的文本数量。

    Returns:
        首次可见滚动、步进间隔、速度和移动距离。
    """
    host = host_window()
    pane = mass_widget("text", count)
    host.layout().addWidget(pane)
    host.resize(880, 440)
    host.show()
    drain()
    viewport = pane.viewport()
    bar = pane.verticalScrollBar()
    start_latencies = []
    distances = []
    velocities = []
    settled = []
    steps = []
    dispatched = []
    changes = []
    bar.valueChanged.connect(lambda value: changes.append((perf_counter(), value)))
    for index in range(12):
        bar.setValue(bar.maximum() // 3)
        drain()
        changes.clear()
        point = QPointF(viewport.rect().center())
        event = QWheelEvent(
            point,
            QPointF(viewport.mapToGlobal(point.toPoint())),
            QPoint(),
            QPoint(0, -120 if index % 2 else 120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        position = bar.value()
        start = perf_counter()
        QApplication.sendEvent(viewport, event)
        dispatched.append(measure_ms(start))
        wait_ms(520)
        if changes:
            start_latencies.append((changes[0][0] - start) * 1000)
            motion_duration = changes[-1][0] - start
            distance = abs(changes[-1][1] - position)
            distances.append(distance)
            velocities.append(distance / motion_duration)
            settled.append(motion_duration * 1000)
            steps.extend((b[0] - a[0]) * 1000 for a, b in pairwise(changes))
    discard([host])
    return {
        "input_dispatch_ms": stats_of(dispatched),
        "input_to_first_scroll_ms": stats_of(start_latencies),
        "settle_ms": stats_of(settled),
        "step_gap_ms": stats_of(steps),
        "distance_px": stats_of(distances),
        "speed_px_s": stats_of(velocities),
    }


def _lab_plane() -> dict:
    """比较专业调色平面缓存命中和重新生成的成本。

    Returns:
        LAB 平面生成和绘制时间统计。
    """
    from hero_side_ui.components.color_picker._plane import PLANE_MODES, ColorPlane

    plane = ColorPlane("dark")
    plane.resize(520, 346)
    plane.show()
    drain()
    unique = []
    cached = []
    for i in range(20):
        plane.set_channels(PLANE_MODES["lab-l"], (35.789 + i * 0.9, 0, 0))
        unique.extend(_render_unique(plane))
        cached.extend(render(plane, 3))
    discard([plane])
    return {"first_unique_slice_ms": stats_of(unique), "cached_slice_ms": stats_of(cached)}


def _render_unique(plane: QWidget) -> list[float]:
    """对当前状态执行首次渲染，避免在计时前预热切片。

    Args:
        plane: 专业色域控件。

    Returns:
        单条首次渲染耗时。
    """
    from PySide6.QtGui import QPixmap

    pixmap = QPixmap(plane.size())
    started = perf_counter()
    plane.render(pixmap)
    return [measure_ms(started)]


def _screen_sample() -> dict:
    """直接压测静态屏幕取色的采样与浮标，不调用全局取色会话。

    Returns:
        两种颜色格式的采样更新时间和浮标渲染时间。
    """
    from hero_side_ui.components.screen_color_picker.screen_color_picker import (
        _DesktopFrame,
        _SamplingOverlay,
    )

    host = host_window()
    frame_image = QImage(2560, 1440, QImage.Format.Format_RGB32)
    frame_image.fill(QColor("#548689"))
    frame = _DesktopFrame(QApplication.primaryScreen(), QRect(0, 0, 1280, 720), frame_image)
    report = {}
    for form in ("hex", "lab"):
        overlay = _SamplingOverlay(frame, "dark", form, host)
        overlay.show()
        drain()
        elapsed = []
        for i in range(100):
            start = perf_counter()
            overlay.show_sample(QPointF(20 + i * 3, 60 + i))
            drain()
            elapsed.append(measure_ms(start))
        report[form] = {
            "sample_and_ui_ms": stats_of(elapsed),
            "tooltip_render_ms": stats_of(render(overlay._tip, 40)),
        }
        discard([overlay])
    discard([host])
    return report


def _media(kind: str, source: Path) -> dict:
    """用静音本地媒体测量 Qt 加载、首帧和 UI 绘制。

    Args:
        kind: AudioPlayer 或 VideoPlayer。
        source: 本地文件。

    Returns:
        加载时间、视频帧波次和播放器渲染。
    """
    if not source.exists():
        return {"error": f"文件不存在 {source.name}"}
    host = host_window()
    player = getattr(ui, kind)(muted=True)
    host.layout().addWidget(player)
    host.resize(1280 if kind == "VideoPlayer" else 560, 720 if kind == "VideoPlayer" else 230)
    host.show()
    drain()
    video_times = []
    video_sizes = []
    if kind == "VideoPlayer":

        def received(frame):
            """记录有效视频帧到达的时刻。

            Args:
                frame: 由视频输出产生的 Qt 帧。
            """
            if frame.isValid():
                video_times.append(perf_counter())
                video_sizes.append(
                    [frame.width(), frame.height(), frame.surfaceFormat().streamFrameRate()]
                )

        player._sink.videoFrameChanged.connect(received)
    start = perf_counter()
    player.set_source(source)
    player.play()
    duration_available = None
    start_playing = None
    while measure_ms(start) < 1600 and (duration_available is None or start_playing is None):
        wait_ms(5)
        if duration_available is None and player.duration() > 0:
            duration_available = measure_ms(start)
        if start_playing is None and player.is_playing():
            start_playing = measure_ms(start)
    wait_ms(1300)
    is_playing = player.is_playing()
    frame_times = video_times.copy()
    volume = []
    for i in range(25):
        tick = perf_counter()
        player.set_volume((50 + i) / 100)
        drain()
        volume.append(measure_ms(tick))
    result = {
        "duration_available_ms": duration_available,
        "playing_state_ms": start_playing,
        "playing_during_sample": is_playing,
        "first_video_frame_ms": round((video_times[0] - start) * 1000, 3) if video_times else None,
        "video_frames": len(frame_times),
        "video_size_and_source_rate": video_sizes[0] if video_sizes else None,
        "video_frame_gap": _gaps(frame_times),
        "ui_render_ms": stats_of(render(player, 45)),
        "volume_update_ms": stats_of(volume),
        "position_ms": player.position(),
        "duration_ms": player.duration(),
    }
    if kind == "VideoPlayer":
        player.pause()
        player.set_auto_hide(False)
        player.reveal_controls()
        wait_ms(180)
        result["overlay_controls_render_ms"] = stats_of(render(player, 40))
    player.stop()
    player.set_source(None)
    discard([host])
    return result


def _profile(name: str) -> dict:
    """定位组件构造中的 Python 与 Qt 调用热区。

    Args:
        name: 需要剖析的组件。

    Returns:
        暖态构建分布及按累计时间排序的函数列表。
    """
    plain = []
    profile = Profile()
    for i in range(5):
        host = host_window()
        start = perf_counter()
        if i == 4:
            with profile:
                fixture = make_fixture(name, host)
        else:
            fixture = make_fixture(name, host)
            plain.append(measure_ms(start))
        discard([host, fixture.primary])
    rows = []
    for (filename, line, function), (primitive, total, self_time, cumulative, _callers) in sorted(
        Stats(profile).stats.items(), key=lambda item: item[1][3], reverse=True
    ):
        if len(rows) == 28:
            break
        short = (
            filename.replace(str(Path.cwd()) + "\\", "")
            .replace(str(Path.home()), "~")
            .replace("\\", "/")
        )
        rows.append(
            {
                "source": short,
                "line": line,
                "function": function,
                "calls": total,
                "primitive": primitive,
                "self_ms": round(self_time * 1000, 3),
                "cumulative_ms": round(cumulative * 1000, 3),
            }
        )
    return {"unprofiled_ms": stats_of(plain), "profile": rows}


def _select_comparison() -> dict:
    """区分选项条目成本和关闭状态仍创建的弹层外壳。

    Returns:
        带 12 项、空菜单和等价输入外观的构建分布。
    """
    factories = {
        "select_12": lambda: ui.Select(label="分类", items=OPTIONS),
        "select_0": lambda: ui.Select(label="分类"),
        "input_trigger_control": lambda: ui.Input(label="分类", is_readonly=True),
    }
    for factory in factories.values():
        discard([factory()])
    result = {}
    for name, factory in factories.items():
        values = []
        for _ in range(30):
            start = perf_counter()
            widget = factory()
            values.append(measure_ms(start))
            discard([widget])
        result[name] = stats_of(values)
    return result


def _tray() -> dict:
    """测量系统托盘的离屏构建与本机能力检测。

    Returns:
        原生后端可用性以及菜单构建耗时。
    """
    host = host_window()
    create = []
    dispose = []
    for _ in range(12):
        began = perf_counter()
        instance = ui.SystemTray(tooltip="素材", items=OPTIONS, parent=host)
        create.append(measure_ms(began))
        began = perf_counter()
        discard([instance])
        dispose.append(measure_ms(began))
    discard([host])
    return {
        "native_tray_available": QSystemTrayIcon.isSystemTrayAvailable(),
        "create_ms": stats_of(create),
        "dispose_ms": stats_of(dispose),
    }


def _fill_listbox(count: int, *, batch: bool) -> QWidget:
    """压测普通追加与只在尾部统一提交样式的原型。

    Args:
        count: 待加入的纯数据列表行数。
        batch: 是否需要将样式传播与空态更新合并到末尾。

    Returns:
        装配完成的 Listbox。
    """
    widget = ui.Listbox(selection_mode="single")
    if batch:
        propagate = widget._propagate_style
        refresh_empty = widget._refresh_empty
        widget._propagate_style = lambda: None
        widget._refresh_empty = lambda: None
    try:
        for i in range(count):
            widget.add_item(f"素材 {i:04d}", key=str(i))
    finally:
        if batch:
            del widget._propagate_style
            del widget._refresh_empty
            propagate()
            refresh_empty()
    return widget


def _listbox_batch() -> dict:
    """验证 Listbox 尾部合并的耗时、样式下发次数与静态外观。

    Returns:
        各档构建样本、样式下发计数、未合并对照与预览像素比较。
    """
    batch_samples = {}
    style_calls = {}
    for count in (300, 1000, 3000):
        timings = []
        counted = {}
        for run in range(3):
            hooks = ClassHooks(ui)
            hooks.install(("style_propagate", "style_apply_item", "empty_rebuild"))
            start = perf_counter()
            try:
                widget = _fill_listbox(count, batch=True)
            finally:
                timings.append(measure_ms(start))
                hooks.restore()
            if run == 0:
                counted = {key: value for key, value in hooks.snapshot().items() if value}
            if len(widget.items()) != count:
                raise RuntimeError("批量装配缺少列表项")
            discard([widget])
        batch_samples[str(count)] = stats_of(timings)
        style_calls[str(count)] = counted
    # 未合并只在 300 项上对照，1000 项以上单次要数十秒
    hooks = ClassHooks(ui)
    hooks.install(("style_propagate", "style_apply_item", "empty_rebuild"))
    start = perf_counter()
    try:
        plain_widget = _fill_listbox(300, batch=False)
    finally:
        plain_build = round(measure_ms(start), 3)
        hooks.restore()
    plain_calls = {key: value for key, value in hooks.snapshot().items() if value}
    discard([plain_widget])
    snapshots = []
    for batch in (False, True):
        pane = ui.ScrollShadow()
        widget = _fill_listbox(40, batch=batch)
        pane.add_widget(widget)
        pane.resize(480, 380)
        pane.show()
        drain()
        snapshots.append(pane.grab().toImage())
        discard([pane])
    return {
        "batched_build_ms": batch_samples,
        "batched_style_calls": style_calls,
        "unbatched_300": {"build_ms": plain_build, "calls": plain_calls},
        "initial_view_pixels_equal": snapshots[0] == snapshots[1],
    }


def _video_120(dest: Path) -> bool:
    """生成可重复的本地高帧率视频。

    Args:
        dest: 输出临时文件路径。

    Returns:
        FFmpeg 是否生成了测试视频。
    """
    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        "testsrc2=size=1280x720:rate=120",
        "-t",
        "3",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-threads",
        "2",
        "-pix_fmt",
        "yuv420p",
        str(dest),
    ]
    try:
        return subprocess.run(command, timeout=30, check=False, capture_output=True).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _carousel(transition: str) -> dict:
    """测量轮播指定转场中的提交和真实更新波次。

    Args:
        transition: 组件公开的转场名称。

    Returns:
        切换接口、过渡绘制和更新间隔。
    """
    host = host_window()
    slides = [
        ui.Image(src=str(ASSETS / "mountain-sunrise.jpg"), width=640, height=360) for _ in range(4)
    ]
    carousel = ui.Carousel(slides=slides, transition=transition)
    host.layout().addWidget(carousel)
    host.resize(700, 410)
    host.show()
    drain()
    meter = PaintWaveMeter([host])
    calls = []
    frames = []
    paints = []
    for index in range(4):
        meter.times.clear()
        began = perf_counter()
        carousel.set_current_index((index + 1) % len(slides))
        calls.append(measure_ms(began))
        wait_ms(355)
        frames.extend((b - a) * 1000 for a, b in pairwise(meter.times))
    host.removeEventFilter(meter)
    for index in range(4):
        carousel.set_current_index((index + 1) % len(slides))
        wait_ms(105)
        paints.extend(render(carousel, 10))
        wait_ms(250)
    discard([host])
    return {
        "change_call_ms": stats_of(calls),
        "draw_mid_transition_ms": stats_of(paints),
        "update_gap_ms": stats_of(frames),
    }


def _splash() -> dict:
    """量化默认启动窗首帧与扩展交接的请求耗时。

    Returns:
        首帧和转场开始以及主窗完成显示的分布。
    """
    first = []
    finish_call = []
    complete = []
    for _ in range(5):
        splash = ui.SplashScreen(title="HeroSideUI", subtitle="性能测试")
        target = ui.Window(width=980, height=650)
        splash_start = perf_counter()
        splash.show()
        drain()
        first.append(measure_ms(splash_start))
        splash.set_progress(100)
        start = perf_counter()
        splash.finish(target)
        finish_call.append(measure_ms(start))
        while not target.isVisible() and measure_ms(start) < 1800:
            wait_ms(8)
        if target.isVisible():
            complete.append(measure_ms(start))
        discard([splash, target])
    return {
        "first_frame_ms": stats_of(first),
        "finish_call_ms": stats_of(finish_call),
        "window_visible_ms": stats_of(complete),
    }


def main() -> None:
    """运行补充负载并在每一项结束后保留结果。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--filter", default="", help="只运行名称包含该值的工作负载")
    args = parser.parse_args()
    qInstallMessageHandler(lambda *_: None)
    app = QApplication([])
    if app.platformName() != "offscreen":
        raise RuntimeError("此工具仅使用离屏后端。")
    app.setQuitOnLastWindowClosed(False)
    ui.HeroSideUIProvider.setup(app, theme="dark")
    results = {}
    with tempfile.TemporaryDirectory(prefix="hero-media-bench-") as tmp:
        fast = Path(tmp) / "test-720p-120.mp4"
        tasks = {
            "animation": _animation_clock,
            **{
                f"carousel_{mode}": lambda mode=mode: _carousel(mode)
                for mode in ("slide", "scale", "fade", "spring", "blur")
            },
            "splash": _splash,
            "switch_20": lambda: _switch_storm(20),
            "switch_300": lambda: _switch_storm(300),
            "switch_1000": lambda: _switch_storm(1000),
            "wheel_1000": lambda: _wheel(1000),
            "lab_plane": _lab_plane,
            "screen_sample": _screen_sample,
            "system_tray": _tray,
            "audio": lambda: _media(
                "AudioPlayer", ASSETS.parents[1] / "audio_player" / "assets" / "guide-0.ogg"
            ),
            "video": lambda: _media("VideoPlayer", ASSETS / "mountain-sunrise.mkv"),
            "video_120": lambda: (
                _media("VideoPlayer", fast)
                if _video_120(fast)
                else {"error": "FFmpeg 生成视频失败"}
            ),
            "select_comparison": _select_comparison,
            "listbox_batch": _listbox_batch,
            **{
                f"profile_{name}": lambda name=name: _profile(name)
                for name in (
                    "Select",
                    "Autocomplete",
                    "ColorPicker",
                    "Table",
                    "DateRangePicker",
                    "VideoPlayer",
                    "MenuBar",
                    "Markdown",
                )
            },
        }
        for name, case in tasks.items():
            if args.filter and args.filter not in name:
                continue
            try:
                result = case()
            except Exception as error:  # 每个独立负载都保留异常数据。
                result = {"error": repr(error)}
            results[name] = result
            args.output.write_text(
                json.dumps(results, ensure_ascii=False, separators=(",", ":")) + "\n",
                encoding="utf-8",
            )
            print(name, "ERROR" if "error" in result else "OK", flush=True)
    discard(list(app.topLevelWidgets()))


if __name__ == "__main__":
    main()
