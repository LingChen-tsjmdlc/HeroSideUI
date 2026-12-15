"""在桌面窗口查看与离屏压测使用同一夹具的场景。"""

from __future__ import annotations

import argparse
import sys
from time import perf_counter

from fixtures import MASS_CASES, component_cases, make_fixture, mass_widget
from PySide6.QtCore import QRect, QRegularExpression, Qt, QTimer
from PySide6.QtGui import QKeySequence, QRegularExpressionValidator, QResizeEvent, QShortcut
from PySide6.QtWidgets import QApplication, QGridLayout, QHBoxLayout, QVBoxLayout, QWidget
from variants import NAMES as VARIANT_CASES
from variants import make_variant

import hero_side_ui as ui


class _GridPreview(ui.ScrollShadow):
    """展示组件画布，并在标题栏报告完全可见的样本数。"""

    def __init__(self, label: str, parent: QWidget) -> None:
        """创建可横向和纵向滚动的预览容器。

        Args:
            label: 标题栏显示的场景名称。
            parent: 预览窗口的内容区。
        """
        super().__init__(parent=parent)
        self._label = label
        self._controls: list[QWidget] = []
        self._refresh_title = QTimer(self)
        self._refresh_title.setSingleShot(True)
        self._refresh_title.setInterval(100)
        self._refresh_title.timeout.connect(self._update_title)
        self._reported_fullscreen = False
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.horizontalScrollBar().valueChanged.connect(self._schedule_title)
        self.verticalScrollBar().valueChanged.connect(self._schedule_title)

    def set_grid(self, content: QWidget, *, reflow: bool = False) -> None:
        """安装装配完成的预览画布。

        Args:
            content: 带有压测控件标记的画布。
            reflow: 是否为全屏画布的标题栏重新分配网格列。
        """
        self._controls = [
            child
            for child in content.children()
            if isinstance(child, QWidget) and child.property("benchmark_root")
        ]
        grid = content.layout()
        if reflow and isinstance(grid, QGridLayout):
            # 多排两列，为全屏时仍然可用的标题栏腾出一行以上的高度。
            for index, control in enumerate(self._controls):
                grid.addWidget(control, index // 32, index % 32)
        content.setMinimumSize(content.minimumSizeHint())
        self.setWidget(content)
        self._schedule_title()

    def resizeEvent(self, event: QResizeEvent) -> None:
        """视口大小改变后刷新可见计数。

        Args:
            event: Qt 的大小变化事件。
        """
        super().resizeEvent(event)
        self._schedule_title()

    def _schedule_title(self) -> None:
        """合并一次布局或滚动中的计数更新。"""
        self._refresh_title.start()

    def _update_title(self) -> None:
        """根据当前视口计算完整可见的控件数。"""
        if not self.isVisible():
            return
        viewport = self.viewport()
        content = self.widget()
        origin = content.mapFrom(viewport, viewport.rect().topLeft())
        visible_rect = QRect(origin, viewport.size())
        visible = sum(
            child.isVisible() and visible_rect.contains(child.geometry())
            for child in self._controls
        )
        title = f"{self._label} · 完整可见 {visible} / {len(self._controls)}"
        window = self.window()
        window.setWindowTitle(title)
        if window.isFullScreen() and not self._reported_fullscreen:
            self._reported_fullscreen = True
            print(title, flush=True)


def _sample_widget(case: str, parent: QWidget) -> QWidget:
    """装配一个可交互的夹具，并让宿主负责释放服务和浮层。

    Args:
        case: 公开组件名或真实内容变体名。
        parent: 样本所属的网格画布。

    Returns:
        包含组件或其打开按钮的样本。
    """
    host = QWidget(parent)
    layout = QVBoxLayout(host)
    layout.setContentsMargins(6, 6, 6, 6)
    # RadioBase 只定义状态机，预览用库中实现绘制的具体子类。
    component = "Radio" if case == "RadioBase" else case
    fixture = (
        make_variant(case, host)
        if case in VARIANT_CASES
        else make_fixture(component, host, attach_on_create=True)
    )
    primary = fixture.primary
    if fixture.in_layout:
        layout.addWidget(primary)
    elif case == "ToastRegion":
        # Toast 从宿主边缘定位，需要给每个样本留出独立的显示区。
        host.setMinimumHeight(124)
    elif case == "SystemTray":
        show = ui.Button("显示托盘图标", size="sm")
        hide = ui.Button("隐藏托盘图标", size="sm")
        show.clicked.connect(primary.show)
        hide.clicked.connect(primary.hide)
        layout.addWidget(show)
        layout.addWidget(hide)
    else:
        if primary.parent() is None:
            # 保留夹具的顶层窗口标记，同时让样本回收时一并关闭它。
            primary.setParent(host, primary.windowFlags())
        for button in host.findChildren(
            ui.Button, options=Qt.FindChildOption.FindDirectChildrenOnly
        ):
            if layout.indexOf(button) < 0:
                layout.addWidget(button)
        if fixture.open_action and (case in {"Popover", "ContextMenu", "contextmenu-asset"}):
            layout.itemAt(0).widget().clicked.connect(fixture.open_action)
        elif fixture.open_action and layout.count() == 0:
            button = ui.Button("打开", size="sm")
            button.clicked.connect(fixture.open_action)
            layout.addWidget(button)
    return host


def _sample_grid(case: str, count: int, parent: QWidget | None = None) -> QWidget:
    """按数量重复单组件夹具或内容变体。

    Args:
        case: 公开组件名或真实内容变体名。
        count: 需要构建的样本数。
        parent: 预览滚动区的视口。

    Returns:
        带有直接样本标记的预览网格。
    """
    grid = QWidget(parent)
    layout = QGridLayout(grid)
    layout.setAlignment(Qt.AlignmentFlag.AlignTop)
    cols = min(8, count)
    for index in range(count):
        sample = _sample_widget(case, grid)
        sample.setProperty("benchmark_root", True)
        layout.addWidget(sample, index // cols, index % cols)
    return grid


class _PreviewWindow(ui.Window):
    """提供主题切换和可重复装配的性能预览窗口。"""

    def __init__(self, case: str, count: int, *, fullscreen: bool = False) -> None:
        """装配标题栏和初始压测场景。

        Args:
            case: 列表场景或混合网格场景。
            count: 初始场景的列表项或混合控件数。
            fullscreen: 是否使用全屏布局。
        """
        super().__init__(width=1280, height=760, title_bar_height=40)
        self._case = case
        self._count = count
        self._fullscreen_preview = fullscreen

        toolbar = QWidget()
        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self._quantity = ui.NumberInput(
            label="数量",
            value=count,
            min_value=1,
            size="sm",
            label_placement="outside-left",
            hide_stepper=True,
            is_wheel_disabled=True,
            format_options={"maximum_fraction_digits": 0, "use_grouping": False},
        )
        self._quantity.setFixedWidth(116)
        edit = self._quantity.line_edit
        edit.setValidator(QRegularExpressionValidator(QRegularExpression("[1-9][0-9]*"), edit))
        self._confirm = ui.Button("确认", size="sm", variant="solid", color="primary")
        switcher = ui.ThemeSwitcher(size="sm")
        switcher.setAccessibleName("切换亮暗主题")
        switcher.setToolTip("切换亮暗主题")
        layout.addWidget(self._quantity)
        layout.addWidget(self._confirm)
        layout.addWidget(switcher)
        self.set_right(toolbar)

        edit.returnPressed.connect(self._apply_count)
        self._quantity.value_changed.connect(self._sync_confirm)
        self._confirm.clicked.connect(self._apply_count)
        self._load_count(count)

    def _sync_confirm(self) -> None:
        """输入有效且数量已变化时允许确认。"""
        edit = self._quantity.line_edit
        can_apply = edit.hasAcceptableInput() and edit.text() != str(self._count)
        self._confirm.set_is_disabled(not can_apply)

    def _apply_count(self) -> None:
        """提交新数量，继续使用当前场景和主题。"""
        edit = self._quantity.line_edit
        if edit.hasAcceptableInput() and edit.text() != str(self._count):
            self._load_count(int(edit.text()))

    def _load_count(self, count: int) -> None:
        """构建并替换场景，保留标题栏组件和窗口状态。

        Args:
            count: 新场景的条目数。
        """
        mass_case = self._case in MASS_CASES
        unit = "个条目" if mass_case else "个组件实例"
        print(f"开始构建 · {self._case} · {count} {unit}", flush=True)
        if self._case == "Table":
            print(
                f"单张表格的行数预览使用 --case table-virtual --count {count}",
                flush=True,
            )
        start = perf_counter()
        label = {
            "listbox": "Listbox",
            "select": "Select",
            "autocomplete": "Autocomplete",
            "mixed-visible": "混合组件",
            "button-visible": "Button",
            "switch-visible": "Switch",
        }.get(self._case, self._case)
        grid_preview = None
        if self._case.endswith("-visible") or not mass_case:
            grid_preview = _GridPreview(label, self.content_widget())
        if mass_case:
            content = mass_widget(self._case, count)
        else:
            # 建立最终父级后再装配，避免 Qt 对整个网格重新设置父级。
            assert grid_preview is not None
            content = _sample_grid(self._case, count, parent=grid_preview.viewport())
        self.fixture_build_ms = (perf_counter() - start) * 1000
        print(f"夹具构建 · {count} 项 · {self.fixture_build_ms:.0f} ms", flush=True)
        if grid_preview is not None:
            grid_preview.set_grid(content, reflow=self._fullscreen_preview and mass_case)
            content = grid_preview
        self.setWindowTitle(f"{label} · {count} 项")
        self.set_content(content)
        self._count = count
        self._sync_confirm()


def main() -> int:
    """解析预览参数并运行 Qt 窗口。

    Returns:
        QApplication 的退出状态码。
    """
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=(
            "单张 1000 行虚拟表格使用 --case table-virtual --count 1000，"
            "单个 Table 组件夹具使用 --case Table --count 1。"
        ),
    )
    parser.add_argument(
        "--case",
        default="listbox",
        help="场景名或组件名，用 --list-cases 查看完整清单",
    )
    parser.add_argument(
        "--count",
        type=int,
        help="批量场景的条目数默认 1000，组件及内容变体的独立实例数默认 1",
    )
    parser.add_argument("--list-cases", action="store_true", help="列出全部可预览的场景")
    parser.add_argument("--fullscreen", action="store_true", help="占满当前屏幕，按 Esc 关闭")
    args = parser.parse_args()
    if args.count is not None and args.count < 1:
        parser.error("--count 至少为 1")

    components = component_cases()
    if args.list_cases:
        for label, cases in (
            ("批量场景", MASS_CASES),
            ("组件", components),
            ("内容变体", VARIANT_CASES),
        ):
            print(f"{label}（{len(cases)}）")
            print("\n".join(cases))
        return 0

    case = args.case
    if case not in components:
        alias = case.casefold().replace("_", "-")
        if alias in MASS_CASES or alias in VARIANT_CASES:
            case = alias
        else:
            case = next(
                (name for name in components if name.casefold() == alias.replace("-", "")), ""
            )
        if not case:
            parser.error(f"未知场景 {args.case!r}，用 --list-cases 查看可用场景")
    count = args.count if args.count is not None else (1000 if case in MASS_CASES else 1)

    app = QApplication(sys.argv[:1])
    ui.HeroSideUIProvider.setup(app, theme="dark")
    window = _PreviewWindow(case, count, fullscreen=args.fullscreen)
    print(f"Qt 平台 · {app.platformName()}", flush=True)
    if args.fullscreen:
        QShortcut(QKeySequence("Escape"), window, window.close)
        window.showFullScreen()
    elif case.endswith("-visible"):
        window.showMaximized()
    else:
        window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
