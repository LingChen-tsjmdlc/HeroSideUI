"""在本机 Qt 窗口中测量预览夹具的真实滚动成本。"""

from __future__ import annotations

import argparse
import ctypes
import json
import subprocess
import sys
from pathlib import Path
from time import perf_counter

from environment import collect
from fixtures import make_fixture
from metrics import discard, host_window, measure_ms, stats_of, wait_ms
from preview import _PreviewWindow
from PySide6.QtCore import QCoreApplication, QEvent, QSize, Qt
from PySide6.QtWidgets import QApplication, QWidget

import hero_side_ui as ui

_POPUP_CASES = {
    "autocomplete-popup": "Autocomplete",
    "dropdown-popup": "Dropdown",
    "select-popup": "Select",
}


def _flush() -> None:
    """处理布局、更新请求及随后生成的 Qt 绘制事件。"""
    QCoreApplication.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.UpdateRequest)
    QCoreApplication.processEvents()


def _scroll_samples(pane: ui.ScrollShadow, steps: int) -> dict:
    """按固定的位移序列采样滚动和 Qt 更新处理。

    Args:
        pane: 预览窗口的主要滚动区。
        steps: 每种窗口尺寸采集的位移数。

    Returns:
        原始样本、分位数及超预算的样本数量。
    """
    scrollbar = pane.verticalScrollBar()
    minimum, maximum = scrollbar.minimum(), scrollbar.maximum()
    scrollbar.setValue(minimum + (maximum - minimum) // 3)
    _flush()
    samples = []
    for index in range(steps):
        delta = (24 + (index % 3) * 8) * (-1 if (index // 5) % 2 else 1)
        before = scrollbar.value()
        target = min(maximum, max(minimum, before + delta))
        if target == before:
            target = min(maximum, max(minimum, before - delta))
        if target == before:
            break
        started = perf_counter()
        scrollbar.setValue(target)
        _flush()
        if before != scrollbar.value():
            samples.append(measure_ms(started))
    return {
        "stats_ms": stats_of(samples),
        "over_6_5_ms": sum(value > 6.5 for value in samples),
        "over_8_33_ms": sum(value > 8.33 for value in samples),
        "samples_ms": [round(value, 3) for value in samples],
    }


def _show_preview(window: QWidget) -> float:
    """显示预览但保留用户的鼠标和键盘焦点。

    Args:
        window: 已装配完成的预览窗口。

    Returns:
        首次完成 Qt 绘制的耗时，单位为毫秒。
    """
    window.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    window.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    window.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    started = perf_counter()
    window.show()
    if QApplication.platformName() == "windows":
        flags = 0x0001 | 0x0002 | 0x0010 | 0x0200
        ctypes.windll.user32.SetWindowPos(
            ctypes.c_void_p(int(window.winId())), ctypes.c_void_p(1), 0, 0, 0, 0, flags
        )
    _flush()
    return measure_ms(started)


def _window_size(window: QWidget) -> dict:
    """记录窗口尺寸与屏幕信息。

    Args:
        window: 待测窗口。

    Returns:
        逻辑尺寸、物理尺寸、DPR 及屏幕名称。
    """
    scale = window.devicePixelRatioF()
    return {
        "window": window.size().toTuple(),
        "window_physical": (round(window.width() * scale), round(window.height() * scale)),
        "dpr": scale,
        "screen": window.screen().name(),
    }


def measure(case: str, count: int, steps: int) -> dict:
    """测量默认窗口与工作区尺寸，记录实际装配和 Qt 更新。

    Args:
        case: 压测场景。
        count: 要创建的真实控件数量。
        steps: 每种尺寸的滚动样本数。

    Returns:
        窗口尺寸、控件数、耗时及各档滚动样本。
    """
    started = perf_counter()
    window = _PreviewWindow(case, count)
    construction_ms = measure_ms(started)
    first_paint_ms = _show_preview(window)
    wait_ms(280)
    pane = window.findChild(ui.ScrollShadow)
    widget_type = ui.Autocomplete if case == "autocomplete" else ui.Select
    widgets = pane.findChildren(widget_type)
    if len(widgets) != count or pane.widget().layout().columnCount() != min(10, count):
        raise RuntimeError("预览夹具必须包含指定数量的实际控件并保留 10 列。")
    result = {
        "construction_ms": construction_ms,
        "fixture_build_ms": window.fixture_build_ms,
        "first_paint_ms": first_paint_ms,
        "widgets": len(widgets),
    }
    work_area = window.screen().availableGeometry()
    scale = window.devicePixelRatioF()
    target_2k = QSize(round(2560 / scale), round(1440 / scale))
    sizes = [("default", None), ("native_work_area", work_area.size())]
    if target_2k != work_area.size() and target_2k.boundedTo(work_area.size()) == target_2k:
        sizes.append(("native_2k", target_2k))
    for label, size in sizes:
        if size is not None:
            margin_x = (work_area.width() - size.width()) // 2
            margin_y = (work_area.height() - size.height()) // 2
            window.setGeometry(
                work_area.x() + margin_x, work_area.y() + margin_y, size.width(), size.height()
            )
            _flush()
            wait_ms(230)
        visible = sum(not widget.visibleRegion().isEmpty() for widget in widgets)
        if not window.windowHandle().isExposed():
            raise RuntimeError(f"{label} 的原生窗口未暴露。")
        samples = _scroll_samples(pane, steps)
        if len(samples["samples_ms"]) != steps or not window.windowHandle().isExposed():
            raise RuntimeError(f"{label} 未完成 {steps} 次有效的原生滚动位移。")
        result[label] = {
            **_window_size(window),
            "viewport": pane.viewport().size().toTuple(),
            "visible_widgets": visible,
            **samples,
        }
    window.close()
    window.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    return result


def measure_scroll_shadow(count: int) -> dict:
    """测量装配真实 ScrollShadow 和 Text 的原生预览。

    Args:
        count: 要创建的 ScrollShadow 数量，每个包含 80 行。

    Returns:
        夹具构建、窗口构造、首绘耗时和实际装配的控件数量。
    """
    started = perf_counter()
    window = _PreviewWindow("ScrollShadow", count)
    construction_ms = measure_ms(started)
    try:
        first_paint_ms = _show_preview(window)
        preview = window.findChild(ui.ScrollShadow)
        content = preview.widget()
        panes = content.findChildren(ui.ScrollShadow)
        labels = content.findChildren(ui.Text)
        selection_flag = Qt.TextInteractionFlag.TextSelectableByMouse
        if len(panes) != count or any(pane.layout().count() != 80 for pane in panes):
            raise RuntimeError("ScrollShadow 夹具必须保留指定数量的容器，每个含 80 行。")
        if len(labels) != 80 * count or any(
            not label.textInteractionFlags() & selection_flag for label in labels
        ):
            raise RuntimeError("ScrollShadow 夹具必须保留全部可选中的 Text。")
        return {
            "fixture_build_ms": window.fixture_build_ms,
            "construction_ms": construction_ms,
            "first_paint_ms": first_paint_ms,
            "scroll_shadows": len(panes),
            "selectable_text_widgets": len(labels),
        }
    finally:
        window.close()
        window.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def measure_popup(case: str, steps: int) -> dict:
    """测量真实下拉弹层的滚动。

    Args:
        case: 使用标准夹具的组件名称。
        steps: 有效滚动位移样本数。

    Returns:
        弹层滚动范围、视口尺寸和本机 Qt 更新耗时。
    """
    host = host_window()
    host.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    fixture = make_fixture(case, host)
    if fixture.in_layout:
        host.layout().addWidget(fixture.primary)
    host.resize(540, 420)
    host.show()
    _flush()
    popup = fixture.primary._popover
    popup.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
    popup.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    try:
        fixture.open_action()
        wait_ms(330)
        pane = fixture.primary._scroll
        bar = pane.verticalScrollBar()
        if not (fixture.primary.is_open() and popup.isVisible() and pane.isVisible()):
            raise RuntimeError(f"{case} 未成功打开弹层。")
        scroll_range = bar.maximum() - bar.minimum()
        result = _scroll_samples(pane, steps)
        if scroll_range <= 0 or len(result["samples_ms"]) != steps:
            raise RuntimeError(f"{case} 弹层未完成 {steps} 次有效滚动位移。")
        return {"range": scroll_range, "viewport": pane.viewport().size().toTuple(), **result}
    finally:
        fixture.close_action()
        wait_ms(160)
        discard([popup, host])


def main() -> int:
    """解析夹具参数并保存原生 Qt 压测样本。

    Returns:
        运行完成后返回 0。
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--case",
        default="autocomplete",
        choices=("autocomplete", "select", "scroll-shadow", *_POPUP_CASES),
    )
    parser.add_argument("--count", default=1000, type=int)
    parser.add_argument("--steps", default=1000, type=int)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.count < 1 or args.steps < 1:
        parser.error("控件数量和滚动步数必须大于 0。")
    app = QApplication(sys.argv[:1])
    if app.platformName() in {"offscreen", "minimal"}:
        parser.error("请使用本机 Qt 平台运行。")
    app.setQuitOnLastWindowClosed(False)
    ui.HeroSideUIProvider.setup(app, theme="dark")
    if args.case in _POPUP_CASES:
        result = measure_popup(_POPUP_CASES[args.case], args.steps)
    elif args.case == "scroll-shadow":
        result = measure_scroll_shadow(args.count)
    else:
        result = measure(args.case, args.count, args.steps)
    root = Path(__file__).resolve().parents[1]
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    changed = subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=root, text=True
    ).splitlines()
    report = {
        "environment": collect(app, ui),
        "case": args.case,
        "head": commit,
        "working_tree_changes": len(changed),
        **result,
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
