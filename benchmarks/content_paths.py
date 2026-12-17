"""记录内容批次的长文档、色域、资源复用和原生帧专项。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from time import perf_counter

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.environ.get("HSUI_SOURCE_ROOT", str(Path(__file__).resolve().parents[1])))

from environment import collect
from fixtures import ASSETS, make_fixture
from metrics import discard, drain, host_window, render, stats_of
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import QApplication

import hero_side_ui as ui


def measure(action, repeats: int) -> dict:
    """测量重复执行的专项，保留所有样本。

    Args:
        action: 接收样本序号的实际操作。
        repeats: 包含一次额外预热之后的样本数。

    Returns:
        耗时分布和原始毫秒样本。
    """
    samples = []
    for index in range(repeats + 1):
        start = perf_counter()
        action(index)
        if index:
            samples.append((perf_counter() - start) * 1000)
    return {"stats": stats_of(samples), "samples": samples}


def image_digest(image: QImage) -> str:
    """记录统一 RGBA 像素摘要供改前改后对照。

    Args:
        image: 原生绘制或生成图像。

    Returns:
        包含物理尺寸的 SHA256 摘要。
    """
    image = image.convertToFormat(QImage.Format.Format_RGBA8888)
    return hashlib.sha256(str(image.size()).encode() + bytes(image.constBits())).hexdigest()


def planes(repeats: int) -> dict:
    """测量 Lab 唯一切片、缓存绘制及全部轴的像素摘要。

    Args:
        repeats: 唯一切片数量。

    Returns:
        切片与控件绘制分布、跨模式摘要。
    """
    from hero_side_ui.components.color_picker._plane import PLANE_MODES, ColorPlane, _plane_image

    mode = PLANE_MODES["lab-l"]
    _plane_image.cache_clear()
    unique = measure(lambda index: _plane_image(mode, 10 + index * 0.37), repeats)
    cached = measure(lambda _index: _plane_image(mode, 10.37), repeats)
    plane = ColorPlane("dark")
    plane.resize(360, 240)
    plane.set_channels(mode, (50.0, 10.0, -10.0))
    plane.show()
    drain()
    painting = render(plane, repeats, 2.0)
    digests = {}
    for name, definition in PLANE_MODES.items():
        _, low, high, _ = definition.axes[definition.axis]
        for value in (low, (low + high) / 2, high):
            digests[f"{name}:{value}"] = image_digest(_plane_image(definition, value))
    discard([plane])
    return {
        "unique_slice": unique,
        "cached_lookup": cached,
        "cached_render_dpr2": {"stats": stats_of(painting), "samples": painting},
        "pixel_digests": digests,
    }


def documents(repeats: int) -> dict:
    """通过编辑器和 Markdown 公共入口测量长文档变化。

    Args:
        repeats: 各操作重复次数。

    Returns:
        首次构建、单段修改、主题变化和复用块数。
    """
    source = "\n".join(f'value_{index} = "中文😀" + {index}' for index in range(1000))
    start = perf_counter()
    editor = ui.CodeEditor(source, language="python", max_lines=2000)
    editor_build = (perf_counter() - start) * 1000
    editor.resize(640, 440)
    start = perf_counter()
    editor.show()
    drain()
    editor_first_show = (perf_counter() - start) * 1000

    def edit(index):
        """提交一行变化并完成词法刷新。

        Args:
            index: 当前样本序号。
        """
        editor.set_value(source + f"\n# change {index}")
        editor._rescan_timer.stop()
        editor._rescan_highlight()
        drain()

    edited = measure(edit, repeats)

    def edit_line(index):
        """通过原生光标编辑末行并完成防抖后的高亮。

        Args:
            index: 当前样本序号。
        """
        from PySide6.QtGui import QTextCursor

        cursor = editor._edit.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.select(QTextCursor.SelectionType.LineUnderCursor)
        cursor.insertText(f"# cursor change {index}")
        editor._rescan_timer.stop()
        editor._rescan_highlight()
        drain()

    line_edited = measure(edit_line, repeats)
    themed = measure(lambda index: editor.set_theme("light" if index % 2 else "dark"), repeats)
    bar = editor._edit.verticalScrollBar()

    def scroll_line(index):
        """沿同一条真实滚动条往返更新可见行。

        Args:
            index: 连续样本序号。
        """
        span = max(1, bar.maximum() - bar.minimum())
        distance = index % (2 * span)
        bar.setValue(bar.minimum() + min(distance, 2 * span - distance))
        drain()

    scrolled = measure(scroll_line, 1000)
    text = "\n\n".join(f"### 章节 {index}\n\n中文😀 **加粗** 与 `inline`。" for index in range(50))
    start = perf_counter()
    markdown = ui.Markdown(text)
    markdown_build = (perf_counter() - start) * 1000
    markdown.resize(640, 440)
    start = perf_counter()
    markdown.show()
    drain()
    markdown_first_show = (perf_counter() - start) * 1000
    original = [
        markdown.layout().itemAt(index).widget() for index in range(markdown.layout().count())
    ]
    updated = measure(lambda index: markdown.set_markdown(text + f"\n\n尾注 {index}"), repeats)
    retained = sum(
        markdown.layout().itemAt(index).widget() is widget for index, widget in enumerate(original)
    )
    markdown_theme = measure(
        lambda index: markdown.set_theme("light" if index % 2 else "dark"), repeats
    )
    discard([editor, markdown])
    return {
        "code_lines": 1000,
        "editor_initial": {
            "build_ms": editor_build,
            "first_show_ms": editor_first_show,
            "samples": 1,
        },
        "editor_replace_and_highlight": edited,
        "editor_one_line_and_highlight": line_edited,
        "editor_theme": themed,
        "editor_scroll": scrolled,
        "markdown_blocks": len(original),
        "markdown_initial": {
            "build_ms": markdown_build,
            "first_show_ms": markdown_first_show,
            "samples": 1,
        },
        "markdown_one_block": updated,
        "markdown_retained": retained,
        "markdown_theme": markdown_theme,
    }


def resources(repeats: int) -> dict:
    """测量本地图片、模糊预处理和启动背光复用。

    Args:
        repeats: 各操作重复次数。

    Returns:
        公共加载、内部处理分布及图像摘要。
    """
    from hero_side_ui._shared.images.loader import ImageLoader
    from hero_side_ui.components.image._blurred import BlurredImage
    from hero_side_ui.components.splash_screen._logo_glow import logo_backlight

    loader = ImageLoader()
    path = str(ASSETS / "mountain-sunrise.jpg")
    pixmap = QPixmap(path)
    loaded = measure(lambda _index: (loader.load(path), drain()), repeats)
    blurred = BlurredImage()
    processed = measure(lambda _index: blurred.set_source(pixmap), repeats)
    glow = measure(lambda _index: logo_backlight(pixmap, 64, 8), repeats)
    digests = {
        "blurred": image_digest(blurred.pixmap().toImage()),
        "glow": image_digest(logo_backlight(pixmap, 64, 8).toImage()),
    }
    discard([loader, blurred])
    return {
        "local_image": loaded,
        "blurred_reuse": processed,
        "glow_reuse": glow,
        "digests": digests,
    }


def native_frame(repeats: int) -> dict:
    """把有效 QVideoFrame 交给实际表面，测量 DPR2 绘制。

    Args:
        repeats: 完整表面绘制次数。

    Returns:
        帧绘制与设置面板首开、重开耗时。
    """
    from PySide6.QtMultimedia import QVideoFrame, QVideoSink

    from hero_side_ui.components.media_player._video_surface import VideoSurface

    sink = QVideoSink()
    surface = VideoSurface(sink, theme="dark")
    surface.resize(640, 360)
    frame = QImage(1280, 720, QImage.Format.Format_RGB32)
    frame.fill(QColor("#2678b9"))
    sink.setVideoFrame(QVideoFrame(frame))
    surface.show()
    drain()
    samples = render(surface, repeats, 2.0)
    digests = {"video_frame": image_digest(surface.grab().toImage())}
    host = host_window()
    player = ui.VideoPlayer(disable_animation=True, parent=host)
    host.layout().addWidget(player)
    host.show()
    drain()

    def first_open(_index):
        """独立播放器从实际按钮首次打开设置面板。

        Args:
            _index: 当前样本序号。

        Returns:
            从按钮点击到设置内容完成事件处理的毫秒耗时。
        """
        first_host = host_window()
        first_player = ui.VideoPlayer(disable_animation=True, parent=first_host)
        first_host.layout().addWidget(first_player)
        first_host.show()
        drain()
        start = perf_counter()
        first_player._controls.settings_button.click()
        drain()
        elapsed = (perf_counter() - start) * 1000
        discard([first_host])
        return elapsed

    first_samples = [first_open(index) for index in range(repeats + 1)][1:]
    player._controls.settings_button.click()
    drain()
    player._controls.settings.close()
    drain()

    def reopen(_index):
        """从实际按钮重新打开设置并关闭。

        Args:
            _index: 当前样本序号。
        """
        player._controls.settings_button.click()
        drain()
        player._controls.settings.close()
        drain()

    reopened = measure(reopen, repeats)
    discard([surface, host])
    return {
        "frame_size": [1280, 720],
        "surface_size": [640, 360],
        "paint_dpr2": {"stats": stats_of(samples), "samples": samples},
        "settings_first_open": {"stats": stats_of(first_samples), "samples": first_samples},
        "settings_reopen_and_close": reopened,
        "digests": digests,
    }


def picker_modes(repeats: int) -> dict:
    """分别测量基础和专业颜色编辑器的完整首开与重开。

    Args:
        repeats: 各模式独立构建数量。

    Returns:
        不同容器和专业模式下的原始样本及分布。
    """
    results = {}
    for presentation in ("window", "popover"):
        for professional in (False, True):
            samples = {name: [] for name in ("build", "first_open", "reopen")}
            for index in range(repeats + 1):
                host = host_window()
                start = perf_counter()
                picker = ui.ColorPicker(
                    "#FF3388CC",
                    show_alpha=True,
                    professional=professional,
                    presentation=presentation,
                    disable_animation=True,
                    parent=host,
                )
                build = (perf_counter() - start) * 1000
                host.layout().addWidget(picker)
                host.show()
                drain()
                start = perf_counter()
                picker.open()
                drain()
                first = (perf_counter() - start) * 1000
                picker.close()
                drain()
                start = perf_counter()
                picker.open()
                drain()
                reopened = (perf_counter() - start) * 1000
                picker.close()
                drain()
                if index:
                    for name, elapsed in zip(samples, (build, first, reopened), strict=True):
                        samples[name].append(elapsed)
                discard([host])
            results[f"{presentation}-{'professional' if professional else 'basic'}"] = {
                "stats": {name: stats_of(values) for name, values in samples.items()},
                "samples": samples,
            }
    return results


def desktop(repeats: int) -> dict:
    """测量真实桌面采集、局部采样和原生托盘回收。

    Args:
        repeats: 采集与生命周期重复次数。

    Returns:
        后端可用状态、实际像素采样和原始耗时。
    """
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QSystemTrayIcon

    from hero_side_ui.components.screen_color_picker.screen_color_picker import (
        _capture_desktop,
        _capture_pixel,
    )

    if QApplication.platformName() not in ("windows", "xcb", "cocoa"):
        return {"unavailable": "当前平台缺少真实桌面采集入口"}
    screen = QApplication.primaryScreen()
    geometry = screen.geometry()
    capture = measure(lambda _index: _capture_desktop(), repeats)
    frames = _capture_desktop()
    if not frames:
        return {"unavailable": "原生采集返回空图像", "capture": capture}
    point = QPointF(geometry.width() / 2, geometry.height() / 2)
    static = measure(lambda _index: frames[0].color_at(point), repeats)
    live = measure(lambda _index: _capture_pixel(screen, geometry, point), repeats)
    available = QSystemTrayIcon.isSystemTrayAvailable()

    def tray_cycle(_index):
        """创建、显示并销毁真实系统托盘对象。

        Args:
            _index: 当前样本序号。
        """
        host = host_window()
        tray = ui.SystemTray(parent=host)
        tray.show()
        drain()
        tray.hide()
        discard([host])

    cycle = measure(tray_cycle, repeats) if available else None
    return {
        "screens": len(frames),
        "capture": capture,
        "static_sample": static,
        "live_sample": live,
        "live_valid": _capture_pixel(screen, geometry, point).isValid(),
        "tray_available": available,
        "tray_cycle": cycle,
    }


def snapshots(output: Path) -> dict:
    """保存固定主题、尺寸和中间帧的像素摘要与 PNG。

    Args:
        output: 当前测量文件，截图保存在同名目录。

    Returns:
        逐场景物理尺寸与图像摘要。
    """
    from PySide6.QtWidgets import QWidget

    folder = output.with_suffix("")
    folder.mkdir(exist_ok=True)
    results = {}
    for name in (
        "Icon",
        "Image",
        "Avatar",
        "AvatarGroup",
        "CodeBlock",
        "CodeEditor",
        "Markdown",
        "MenuBar",
    ):
        host = host_window()
        fixture = make_fixture(name, host)
        widget = fixture.primary
        if fixture.in_layout:
            host.layout().addWidget(widget)
        host.resize(880, 600)
        host.show()
        drain()
        image = widget.grab().toImage()
        image.save(str(folder / f"{name}.png"))
        results[name] = {"size": [image.width(), image.height()], "digest": image_digest(image)}
        discard([host, *QApplication.topLevelWidgets()])
    for transition in ("scale", "fade", "blur", "spring"):
        pages = [QWidget(), QWidget()]
        pages[0].setStyleSheet("background:#e65a48")
        pages[1].setStyleSheet("background:#2678b9")
        carousel = ui.Carousel(pages, transition=transition, indicator="none")
        carousel.resize(480, 260)
        carousel.show()
        drain()
        carousel.go_next()
        carousel._motion.pause()
        for time in (75, 150, 225):
            carousel._motion.setCurrentTime(time)
            image = carousel.grab().toImage()
            name = f"Carousel-{transition}-{time}"
            image.save(str(folder / f"{name}.png"))
            results[name] = {"size": [image.width(), image.height()], "digest": image_digest(image)}
        discard([carousel])
    from metrics import select_surface
    from PySide6.QtCore import QAbstractAnimation, Qt

    provider = ui.ThemeProvider.instance()
    for theme in ("light", "dark"):
        provider.set_mode(theme)
        for name in (
            "Icon",
            "Image",
            "Avatar",
            "AvatarGroup",
            "CodeBlock",
            "CodeEditor",
            "Markdown",
            "MenuBar",
            "ColorPicker",
            "ColorPalette",
            "ScreenColorPicker",
            "AudioPlayer",
            "VideoPlayer",
            "Window",
            "SplashScreen",
        ):
            initial = set(QApplication.topLevelWidgets())
            host = host_window()
            host.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            fixture = make_fixture(name, host)
            if fixture.in_layout:
                host.layout().addWidget(fixture.primary)
            host.resize(880, 600)
            host.show()
            drain()
            if fixture.open_action is not None:
                fixture.open_action()
                drain()
            for root in QApplication.topLevelWidgets():
                for animation in root.findChildren(QAbstractAnimation):
                    if animation.loopCount() != -1 and animation.state() != animation.State.Stopped:
                        animation.setCurrentTime(animation.totalDuration())
                fade = getattr(root, "_fade", None)
                animation = getattr(fade, "_anim", None)
                if animation is not None and animation.state() != animation.State.Stopped:
                    animation.setCurrentTime(animation.totalDuration())
            drain()
            surface = select_surface(fixture.primary, host, initial)
            for dpr in (1.0, 2.0):
                pixmap = QPixmap(round(surface.width() * dpr), round(surface.height() * dpr))
                pixmap.setDevicePixelRatio(dpr)
                pixmap.fill(Qt.GlobalColor.transparent)
                surface.render(pixmap)
                image = pixmap.toImage()
                key = f"{name}-{theme}-dpr{int(dpr)}"
                image.save(str(folder / f"{key}.png"))
                results[key] = {
                    "size": [image.width(), image.height()],
                    "digest": image_digest(image),
                }
            discard([host, *set(QApplication.topLevelWidgets()).difference(initial)])
    provider.set_mode("dark")
    return results


def main() -> None:
    """按环境保存专项数据及可重复的像素对照。"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=30)
    parser.add_argument("--filter", default="")
    args = parser.parse_args()
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    ui.HeroSideUIProvider.setup(app, theme="dark")
    result = {"environment": collect(app, ui), "paths": {}}
    actions = {
        "planes": planes,
        "documents": documents,
        "resources": resources,
        "native_frame": native_frame,
        "picker_modes": picker_modes,
        "desktop": desktop,
    }
    for name, action in actions.items():
        if args.filter and name not in args.filter.split(","):
            continue
        result["paths"][name] = action(args.repeats)
        print(name, "completed", flush=True)
    if not args.filter or "snapshots" in args.filter.split(","):
        result["snapshots"] = snapshots(args.output)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    discard(list(app.topLevelWidgets()))


if __name__ == "__main__":
    main()
