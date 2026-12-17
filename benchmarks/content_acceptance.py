"""验收七项内容专项的公开操作、连续更新与复杂文档首屏。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from time import perf_counter

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from content_paths import image_digest, measure
from environment import collect
from fixtures import ASSETS
from metrics import discard, drain, host_window, render, stats_of
from PySide6.QtCore import QAbstractAnimation, QEvent, Qt
from PySide6.QtGui import QPixmap, QTextCursor, QTransform
from PySide6.QtWidgets import QApplication, QScrollArea, QWidget

import hero_side_ui as ui


class RasterIcon(ui.Icon):
    """用受控设备比验收图标内部栅格，实际呈现另测。"""

    def devicePixelRatioF(self) -> float:
        """返回本轮模拟的设备像素比。

        Returns:
            当前设备像素比。
        """
        return getattr(self, "test_dpr", 1.0)


def distribution(samples: list[float], p95: float, p99: float | None = None) -> dict:
    """保留实际样本并按已有预算判断。

    Args:
        samples: 毫秒样本。
        p95: 已有 p95 预算。
        p99: 已有 p99 预算，单次操作可省略。

    Returns:
        分布、阈值、通过状态及超预算比例。
    """
    stats = stats_of(samples)
    ordered = sorted(samples)
    from math import ceil

    passed = bool(samples) and ordered[ceil(len(ordered) * 0.95) - 1] <= p95
    if p99 is not None:
        passed = passed and ordered[ceil(len(ordered) * 0.99) - 1] <= p99
    return {
        "stats": stats,
        "samples": [round(value, 6) for value in samples],
        "target_p95_ms": p95,
        "target_p99_ms": p99,
        "passed": passed,
        "over_p95_budget_percent": round(
            100 * sum(value > p95 for value in samples) / len(samples), 3
        ),
    }


def timed_updates(action, count: int) -> dict:
    """测连续操作，包含事件处理和调用方指定的完整绘制。

    Args:
        action: 接收序号的实际组件操作。
        count: 预热后连续样本数量。

    Returns:
        120 Hz CPU 分布。
    """
    result = measure(action, count)
    return distribution(result["samples"], 6.5, 8.33)


def canvas(widget: QWidget, dpr: float = 2.0) -> QPixmap:
    """创建实际物理分辨率的重用绘制目标。

    Args:
        widget: 待绘制控件。
        dpr: 输出设备像素比。

    Returns:
        清空后的目标画布。
    """
    target = QPixmap(round(widget.width() * dpr), round(widget.height() * dpr))
    target.setDevicePixelRatio(dpr)
    target.fill(Qt.GlobalColor.transparent)
    return target


def shown(widget: QWidget, width: int = 420, height: int = 280) -> QWidget:
    """建立固定尺寸的真实宿主并处理首轮事件。

    Args:
        widget: 加入宿主的组件。
        width: 宿主逻辑宽度。
        height: 宿主逻辑高度。

    Returns:
        负责持有组件的宿主。
    """
    host = host_window()
    host.layout().addWidget(widget)
    host.resize(width, height)
    host.show()
    drain()
    return host


def avatar_group(repeats: int, frames: int) -> dict:
    """验收堆叠、网格、溢出与单成员公开属性更新。

    Args:
        repeats: 各配置独立构建次数。
        frames: 单成员连续更新次数。

    Returns:
        各配置计时、成员身份与未实现能力记录。
    """
    results = {}
    for grid in (False, True):
        for count in (3, 8, 12):
            samples = []
            for index in range(repeats + 1):
                start = perf_counter()
                members = [
                    ui.Avatar(name=f"用户 {number}", theme="dark") for number in range(count)
                ]
                group = ui.AvatarGroup(members, max=5, is_grid=grid, disable_animation=True)
                elapsed = (perf_counter() - start) * 1000
                if index:
                    samples.append(elapsed)
                assert group.avatars() == members
                assert group.remaining_count() == count - 5
                discard([group, *members])
            results[f"{'grid' if grid else 'stack'}-{count}"] = distribution(samples, 10)
    members = [ui.Avatar(name=f"用户 {index}", theme="dark") for index in range(8)]
    group = ui.AvatarGroup(members, max=5, disable_animation=True)
    host = shown(group)
    original = [member.geometry() for member in members[:5]]
    counter = group.count_widget()

    def update(index):
        """更新一个成员并完成自然事件处理。

        Args:
            index: 当前样本。
        """
        members[2].set_color("primary" if index % 2 else "danger")
        drain()

    results["one_member_update"] = timed_updates(update, frames)
    results["paint_dpr2"] = distribution(render(group, repeats, 2), 3.2)
    results["identity_and_geometry_preserved"] = (
        group.avatars() == members
        and original == [member.geometry() for member in members[:5]]
        and group.count_widget() is counter
    )
    assert results["identity_and_geometry_preserved"]
    results["dynamic_members_api"] = "当前公开接口只提供构造与成员访问，动态成员差量算法尚未实现"
    discard([host, *members])
    return results


def icons(repeats: int, frames: int) -> dict:
    """验收同源多尺寸、分数 DPR、主题及图标切换。

    Args:
        repeats: 每个栅格配置绘制次数。
        frames: 连续公开属性更新次数。

    Returns:
        配置矩阵、状态更新与像素摘要。
    """
    results = {}
    widgets = [
        RasterIcon("heroicons--check-solid", size=size, theme="dark") for size in (16, 24, 32, 48)
    ]
    hosts = [shown(widget, 80, 80) for widget in widgets]
    for widget in widgets:
        size = widget.sizeHint().width()
        for theme in ("light", "dark"):
            widget.set_theme(theme)
            drain()
            for dpr in (1.0, 1.25, 1.5, 2.0):
                widget.test_dpr = dpr
                QApplication.sendEvent(widget, QEvent(QEvent.Type.DevicePixelRatioChange))
                target = canvas(widget, dpr)
                widget.render(target)
                key = f"{size}-{theme}-dpr{dpr}"
                results[key] = distribution(render(widget, repeats, dpr), 3.2)
                results[key]["pixel_digest"] = image_digest(target.toImage())
                results[key]["physical_size"] = [target.width(), target.height()]
                pixmap = widget._pixmap()
                assert pixmap.devicePixelRatioF() == dpr
                assert pixmap.width() == round(size * dpr)
                duplicate = RasterIcon("heroicons--check-solid", size=size, theme=theme)
                duplicate.test_dpr = dpr
                other = duplicate._pixmap()
                assert pixmap.cacheKey() == other.cacheKey()
                results[key]["shared_raster_verified"] = True
                discard([duplicate])
    widget = widgets[1]

    def update(index):
        """通过公开入口交替颜色、主题与图标。

        Args:
            index: 连续样本序号。
        """
        widget.set_color("danger" if index % 2 else "primary")
        widget.set_theme("dark" if index % 2 else "light")
        widget.set_icon("heroicons--check-solid" if index % 2 else "heroicons--eye-solid")
        drain()

    results["public_state_updates"] = timed_updates(update, frames)
    results["raster_sharing_implementation"] = (
        "当前 pyside-iconify 依赖已有按尺寸、DPR 和状态共享的栅格缓存，本轮核对实际 cacheKey"
    )
    discard(hosts)
    return results


def images(repeats: int, frames: int) -> dict:
    """验收共享来源、多尺寸、object-fit、旋转图源和 DPR。

    Args:
        repeats: 每个配置的绘制次数。
        frames: 连续尺寸及图源更新次数。

    Returns:
        实际图像操作与缓存能力记录。
    """
    source = QPixmap(str(ASSETS / "mountain-sunrise.jpg"))
    assert not source.isNull()
    rotated = [source.transformed(QTransform().rotate(angle)) for angle in (0, 90, 180, 270)]
    results = {}
    widgets = [
        ui.Image(src=source, width=width, height=height, shadow="none", disable_animation=True)
        for width, height in ((80, 60), (160, 100), (320, 200))
    ]
    hosts = [shown(widget) for widget in widgets]
    for widget in widgets:
        assert widget.status() == "loaded"
        for fit in ("cover", "contain", "fill", "none", "scale-down"):
            widget.set_object_fit(fit)
            for angle, pixmap in zip((0, 90, 180, 270), rotated, strict=True):
                widget.set_src(pixmap)
                drain()
                assert widget.status() == "loaded"
                assert widget.pixmap().size() == pixmap.size()
                for dpr in (1.0, 1.25, 2.0):
                    key = f"{widget.width()}x{widget.height()}-{fit}-rotation{angle}-dpr{dpr}"
                    results[key] = distribution(render(widget, repeats, dpr), 3.2)
    widget = widgets[1]

    def update(index):
        """更新有效图源与裁剪，完成自然异步交付。

        Args:
            index: 当前样本。
        """
        widget.set_src(rotated[index % 4])
        widget.set_object_fit("cover" if index % 2 else "contain")
        drain()
        assert widget.pixmap().size() == rotated[index % 4].size()

    results["source_and_fit_updates"] = timed_updates(update, frames)

    def resize_image(index):
        """通过 QWidget 几何入口改变显示尺寸并完成自然重绘。

        Args:
            index: 当前样本序号。
        """
        widget.setFixedSize(160 + index % 5 * 8, 100 + index % 3 * 6)
        drain()

    results["size_updates"] = timed_updates(resize_image, frames)
    results["orientation_boundary"] = (
        "通过公开 QPixmap 图源输入旋转结果，EXIF 元数据自动方向另列功能验证"
    )
    results["scaling_cache_implementation"] = (
        "现有路径缓存解码与适配几何，完整共享缩放及方向结果尚未实现"
    )
    discard(hosts)
    return results


def carousels(repeats: int, frames: int) -> dict:
    """验收连续切页、反向接管、尺寸变化与真实中间帧 CPU。

    Args:
        repeats: 每种过渡的打断操作数量。
        frames: 每种过渡的连续动画帧数量。

    Returns:
        各过渡帧与接管操作的耗时。
    """
    source = QPixmap(str(ASSETS / "mountain-sunrise.jpg"))
    results = {}
    for transition in ("slide", "fade", "spring", "scale", "blur"):
        pages = [ui.Image(src=source, disable_animation=True, shadow="none") for _ in range(4)]
        widget = ui.Carousel(pages, transition=transition, loop=True, theme="dark")
        host = shown(widget)
        target = canvas(widget)
        painting = []

        def frame(index, widget=widget):
            """推进既有动画，周期性从当前帧继续切换。

            Args:
                index: 当前连续帧序号。
                widget: 本轮固定的轮播。
            """
            phase = index % 20
            if phase == 0:
                widget.go_next()
            if phase == 10:
                widget.go_previous()
            motion = widget._motion
            if motion is not None:
                if motion.state() == QAbstractAnimation.State.Running:
                    motion.pause()
                motion.setCurrentTime((phase % 10 + 1) * 16)
            drain()

        results[transition] = {"continuous_frames": timed_updates(frame, frames)}
        for index in range(frames):
            frame(index)
            start = perf_counter()
            widget.render(target)
            painting.append((perf_counter() - start) * 1000)
        results[transition]["moving_paint_dpr2"] = distribution(painting, 3.2)

        def retarget(index, widget=widget, host=host):
            """从中间帧反向并调整尺寸，保留最后目标。

            Args:
                index: 当前接管操作序号。
                widget: 本轮固定的轮播。
                host: 本轮宿主。
            """
            widget.go_next() if index % 2 else widget.go_previous()
            if widget._motion is not None:
                widget._motion.pause()
                widget._motion.setCurrentTime(80)
            host.resize(420 + index % 2 * 24, 280 + index % 3 * 8)
            drain()

        results[transition]["retarget_and_resize"] = timed_updates(retarget, repeats)
        if widget._motion is not None:
            widget._motion.setCurrentTime(widget._motion.duration())
        drain()
        assert widget.current_widget() in pages
        assert not widget._motion_active
        results[transition]["settled"] = True
        discard([host])
    results["presentation_boundary"] = "动画时间由测试推进，CPU 数据不包含物理显示器呈现帧间隔"
    results["snapshot_implementation"] = "当前实时页面效果保留单次源图，跨连续过渡快照复用尚未实现"
    return results


def color_planes(repeats: int, frames: int) -> dict:
    """验收三个 Lab 固定轴的唯一切片与连续变化。

    Args:
        repeats: 每个模式唯一切片数量。
        frames: 每个模式连续更新数量。

    Returns:
        切片计算、完整平面更新与缓存边界。
    """
    from hero_side_ui.components.color_picker._plane import PLANE_MODES, ColorPlane, _plane_image

    results = {}
    for name in ("lab-l", "lab-a", "lab-b"):
        mode = PLANE_MODES[name]
        _, low, high, _ = mode.axes[mode.axis]
        _plane_image.cache_clear()
        unique = measure(
            lambda index, mode=mode, low=low, high=high: _plane_image(
                mode, low + (high - low) * (index + 1) / (repeats + 3)
            ),
            repeats,
        )
        plane = ColorPlane("dark")
        plane.resize(360, 240)
        plane.show()
        drain()

        def update(index, mode=mode, low=low, high=high, plane=plane):
            """提交新固定轴数值并完成自然绘制。

            Args:
                index: 连续样本序号。
                mode: 当前 Lab 轴定义。
                low: 固定轴下限。
                high: 固定轴上限。
                plane: 本轮颜色平面。
            """
            values = [50.0, 0.0, 0.0]
            values[mode.axis] = low + (high - low) * ((index * 37) % 997) / 997
            plane.set_channels(mode, tuple(values))
            drain()

        results[name] = {
            "unique_slice": distribution(unique["samples"], 6),
            "axis_update_and_events": timed_updates(update, frames),
            "paint_dpr2": distribution(render(plane, repeats, 2), 3.2),
        }
        results[name]["cache_info"] = _plane_image.cache_info()._asdict()
        discard([plane])
    results["background_scheduler"] = "当前同步切片，后台版本调度尚未实现"
    picker = ui.ColorPicker(
        "#4682B4", presentation="popover", professional=True, disable_animation=True, theme="dark"
    )
    host = shown(picker, 800, 600)
    picker.open()
    drain()
    editor = picker._editor
    results["professional_panel"] = {}
    for name in ("lab-l", "lab-a", "lab-b"):
        editor._plane_modes.set_selected_key(name)
        drain()
        assert editor._plane_key == name
        mode = PLANE_MODES[name]
        _, low, high, _ = mode.axes[mode.axis]

        def slide(index, low=low, high=high, editor=editor, mode=mode):
            """通过真实滑块公开值入口提交固定轴更新。

            Args:
                index: 连续样本序号。
                low: 当前轴下限。
                high: 当前轴上限。
                editor: 本轮真实编辑器。
                mode: 当前固定轴定义。
            """
            value = low + (high - low) * ((index * 37) % 997) / 997
            editor._brightness.set_value(value)
            drain()
            assert editor._active_model is not None
            assert editor._active_model[0] == "lab"
            assert abs(editor._active_model[1][mode.axis] - editor._brightness.value()) < 0.01

        results["professional_panel"][name] = timed_updates(slide, frames)
        assert editor._plane._mode == mode
        assert editor.color().isValid()
    picker.close()
    drain()
    discard([host])
    return results


def editors(repeats: int, frames: int) -> dict:
    """验收长文首中末行编辑、多行词法传播与滚动。

    Args:
        repeats: 各编辑位置的实际修改数量。
        frames: 每个位置与滚动的连续样本数量。

    Returns:
        编辑路径分布、完整高亮正确性及滚动计时。
    """
    from hero_side_ui.components.code_editor._pygments_highlighter import PygmentsHighlighter

    source = "\n".join(f'value_{index} = "中文😀" + {index}' for index in range(1000))
    editor = ui.CodeEditor(source, language="python", max_lines=2000, theme="dark")
    host = shown(editor, 640, 440)
    results = {}
    for name, number in (("first", 0), ("middle", 500), ("last", 999)):

        def edit(index, number=number):
            """通过 QTextCursor 更改一行并完成防抖后的自然事件处理。

            Args:
                index: 当前样本序号。
                number: 本轮固定的行号。
            """
            block = editor._edit.document().findBlockByNumber(number)
            cursor = QTextCursor(block)
            cursor.select(QTextCursor.SelectionType.LineUnderCursor)
            cursor.insertText(f'value_{number} = "中文😀" + {index}')
            assert editor._edit.document().blockCount() == 1000
            editor._rescan_timer.stop()
            editor._rescan_highlight()
            drain()

        results[f"{name}_line_edit_and_highlight"] = timed_updates(edit, frames)
        reference = ui.CodeEditor(editor.value(), language="python", max_lines=2000, theme="dark")
        assert isinstance(reference._highlighter, PygmentsHighlighter)
        assert editor._highlighter._cache == reference._highlighter._cache
        discard([reference])
    results["multiline_changes"] = {}
    for number, replacement in ((300, 'text = """'), (305, 'end"""'), (300, "# remove opener")):
        start = perf_counter()
        cursor = QTextCursor(editor._edit.document().findBlockByNumber(number))
        cursor.select(QTextCursor.SelectionType.LineUnderCursor)
        cursor.insertText(replacement)
        editor._rescan_timer.stop()
        editor._rescan_highlight()
        drain()
        assert editor._edit.document().blockCount() == 1000
        elapsed = (perf_counter() - start) * 1000
        reference = ui.CodeEditor(editor.value(), language="python", max_lines=2000, theme="dark")
        assert editor._highlighter._cache == reference._highlighter._cache
        results["multiline_changes"][replacement] = {
            "elapsed_ms": elapsed,
            "matches_full_highlighting": True,
        }
        discard([reference])
    bar = editor._edit.verticalScrollBar()

    def scroll(index):
        """通过原生滚动条往返滚动并完成自然事件处理。

        Args:
            index: 当前连续样本。
        """
        span = max(1, bar.maximum())
        distance = index % (2 * span)
        bar.setValue(min(distance, 2 * span - distance))
        drain()

    results["scroll_and_events"] = timed_updates(scroll, frames)
    results["paint_dpr2"] = distribution(render(editor, repeats, 2), 3.2)
    results["suffix_reuse"] = "目前安全前缀复用，词法状态收敛后停止扫描并复用后缀尚未实现"
    results["debounce_boundary"] = "编辑计时含修改、高亮及自然事件，另有正常入口 150 ms 防抖等待"
    discard([host])
    return results


def markdowns(repeats: int, frames: int) -> dict:
    """验收混合复杂块长文首屏、内容变化、锚点和滚动。

    Args:
        repeats: 每档独立首屏样本数量。
        frames: 连续局部更新及滚动次数。

    Returns:
        首屏完整分布、局部更新与滚动结果。
    """
    image = (ASSETS / "mountain-sunrise.jpg").resolve().as_posix()
    blocks = [
        f"## 章节 {index}\n\n正文中文😀 **加粗** [链接](https://example.com/{index})。\n\n"
        + (
            f"```python\nvalue_{index} = '中文😀'\n```"
            if index % 3 == 0
            else f"![本地图片 {index}]({image})"
            if index % 3 == 1
            else "| 名称 | 数值 |\n| --- | --- |\n| 中文😀 | 123 |\n\n> 引用\n\n- 条目一\n- 条目二"
        )
        for index in range(20)
    ]
    text = "\n\n".join(blocks)
    results = {}
    for custom in (False, True):
        samples = []
        builds = []
        shows = []
        block_counts = []
        for index in range(repeats + 1):
            host = host_window()
            area = QScrollArea(host)
            area.setWidgetResizable(True)
            host.layout().addWidget(area)
            host.resize(640, 440)
            start = perf_counter()
            options = (
                {
                    "block_renderers": {
                        "fence": lambda context: ui.CodeBlock(
                            context.node.content, language="python", parent=context.parent
                        )
                    }
                }
                if custom
                else {}
            )
            widget = ui.Markdown(text, theme="dark", **options)
            area.setWidget(widget)
            build = (perf_counter() - start) * 1000
            host.show()
            drain()
            # 首屏还包含本地图片的实际异步加载交付。
            drain()
            elapsed = (perf_counter() - start) * 1000
            assert all(child.status() == "loaded" for child in widget.findChildren(ui.Image))
            if index:
                samples.append(elapsed)
                builds.append(build)
                shows.append(elapsed - build)
                block_counts.append(widget.layout().count())
            discard([host])
        results["custom_code_blocks" if custom else "default_complex_blocks"] = {
            "first_screen": distribution(samples, 200),
            "initial_stage_800ms": distribution(samples, 800),
            "build": {"stats": stats_of(builds), "samples": builds},
            "show_and_load": {"stats": stats_of(shows), "samples": shows},
            "block_counts": block_counts,
        }
    widget = ui.Markdown(text, theme="dark")
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(widget)
    host = shown(area, 640, 440)
    identities = [
        widget.layout().itemAt(index).widget() for index in range(widget.layout().count())
    ]

    def change(index):
        """改动末尾正文并完成自然布局、图像交付及绘制。

        Args:
            index: 连续样本序号。
        """
        widget.set_markdown(text + f"\n\n尾部更新 {index}")
        drain()

    results["one_block_update"] = timed_updates(change, frames)
    results["unchanged_blocks_retained"] = all(
        widget.layout().itemAt(index).widget() is original
        for index, original in enumerate(identities)
    )
    assert results["unchanged_blocks_retained"]
    bar = area.verticalScrollBar()

    def scroll(index):
        """沿实际滚动区往返更新可见内容并处理自然事件。

        Args:
            index: 当前连续样本。
        """
        span = max(1, bar.maximum())
        distance = index * 24 % (2 * span)
        bar.setValue(min(distance, 2 * span - distance))
        drain()

    results["scroll_and_events"] = timed_updates(scroll, frames)
    results["visible_paint_dpr2"] = distribution(render(area.viewport(), repeats, 2), 3.2)
    results["staged_materialization"] = "当前同步装配完整文档，复杂块首屏分阶段物化尚未实现"
    discard([host])
    return results


CASES = {
    "AvatarGroup": avatar_group,
    "Icon": icons,
    "Image": images,
    "Carousel": carousels,
    "ColorPicker": color_planes,
    "CodeEditor": editors,
    "Markdown": markdowns,
}


def source_hashes() -> dict:
    """记录全部生产源码及当前基准入口的 SHA256。

    Returns:
        相对路径与源码哈希。
    """
    root = Path(__file__).resolve().parents[1]
    paths = sorted((root / "hero_side_ui").rglob("*.py"))
    paths.extend(
        root / "benchmarks" / name
        for name in (
            "content_acceptance.py",
            "content_paths.py",
            "metrics.py",
            "environment.py",
            "fixtures.py",
        )
    )
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in paths
    }


def main() -> None:
    """逐项保存结果，保留失败与测量源码边界。"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--filter", default="")
    parser.add_argument("--repeats", type=int, default=30)
    parser.add_argument("--frames", type=int, default=1000)
    args = parser.parse_args()
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    ui.HeroSideUIProvider.setup(app, theme="dark")
    results = {
        "started_local": datetime.now().astimezone().isoformat(),
        "environment": collect(app, ui),
        "repeats": args.repeats,
        "frames": args.frames,
        "source_before": source_hashes(),
        "cases": {},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    for name, action in CASES.items():
        if args.filter and name not in args.filter.split(","):
            continue
        print(f"开始 {name}", flush=True)
        try:
            results["cases"][name] = action(args.repeats, args.frames)
        except Exception as error:
            import traceback

            results["cases"][name] = {"error": repr(error), "traceback": traceback.format_exc()}
        results["source_after"] = source_hashes()
        results["source_unchanged"] = results["source_before"] == results["source_after"]
        results["finished_local"] = datetime.now().astimezone().isoformat()
        args.output.write_text(
            json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(
            f"完成 {name}"
            + (f" {results['cases'][name]['error']}" if "error" in results["cases"][name] else ""),
            flush=True,
        )
    discard(list(app.topLevelWidgets()))
    drain()
    if any("error" in case for case in results["cases"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
