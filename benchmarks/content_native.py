"""记录内容和原生路径批次的正常入口耗时。"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from time import perf_counter

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.environ.get("HSUI_SOURCE_ROOT", str(Path(__file__).resolve().parents[1])))

from environment import collect
from fixtures import make_fixture
from metrics import discard, drain, host_window, stats_of
from PySide6.QtWidgets import QApplication
from shared import component

import hero_side_ui as ui

COMPONENTS = (
    "ColorPicker",
    "ColorPalette",
    "ScreenColorPicker",
    "Icon",
    "Image",
    "Avatar",
    "AvatarGroup",
    "CodeBlock",
    "CodeEditor",
    "Markdown",
    "AudioPlayer",
    "VideoPlayer",
    "Window",
    "SplashScreen",
    "SystemTray",
    "Carousel",
    "MenuBar",
)


def tray(repeats: int) -> dict:
    """测量托盘服务构建，原生可用状态单独记录。

    Args:
        repeats: 独立构建次数。

    Returns:
        构建分布和原始样本。
    """
    from PySide6.QtWidgets import QSystemTrayIcon

    samples = []
    for iteration in range(repeats + 1):
        host = host_window()
        start = perf_counter()
        fixture = make_fixture("SystemTray", host)
        elapsed = (perf_counter() - start) * 1000
        if iteration:
            samples.append(elapsed)
        fixture.primary.hide()
        discard([host])
    return {
        "stats": {"build": stats_of(samples)},
        "samples": {"build": samples},
        "native_available": QSystemTrayIcon.isSystemTrayAvailable(),
    }


def main() -> None:
    """按组件保存同一测量边界的结果，支持改前源码目录。"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--filter", default="")
    parser.add_argument("--repeats", type=int, default=30)
    args = parser.parse_args()
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    ui.HeroSideUIProvider.setup(app, theme="dark")
    results = {"environment": collect(app, ui), "components": {}}
    for name in COMPONENTS:
        if args.filter and name not in args.filter.split(","):
            continue
        try:
            result = (
                tray(args.repeats)
                if name == "SystemTray"
                else component(name, args.repeats, record_reopen=True)
            )
        except Exception as error:
            result = {"error": repr(error)}
        results["components"][name] = result
        args.output.write_text(
            json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        print(name, result["error"] if "error" in result else result["stats"]["build"], flush=True)
    discard(list(app.topLevelWidgets()))
    drain()


if __name__ == "__main__":
    main()
