"""把已有的交互示例与组件目录组合成启动 Demo 的主界面。"""

import sys
from collections.abc import Callable
from functools import partial
from pathlib import Path

from PySide6.QtCore import QProcess, QSignalBlocker, Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from hero_side_ui import (
    Button,
    Card,
    CardBody,
    FlowLayout,
    Input,
    Listbox,
    Pagination,
    ScrollShadow,
    Switch,
    Tabs,
    Text,
    ThemeSwitcher,
    add_toast,
)

from ._catalog import ComponentEntry

_PAGE_SIZE = 12


class ComponentGallery(QWidget):
    """可以浏览、搜索、现场体验和启动组件示例的展厅。"""

    def __init__(
        self,
        entries: tuple[ComponentEntry, ...],
        *,
        replay: Callable,
        animate: bool,
        set_animation: Callable[[bool], None],
    ) -> None:
        """装配展厅目录、总览和启动场景。

        Args:
            entries: 后台已经检查过的组件目录。
            replay: 重播启动流程的回调。
            animate: 放大转场开关的初始状态。
            set_animation: 更新放大转场开关的回调。
        """
        super().__init__()
        self._replay = replay
        self._entries = entries
        self._matches: tuple[ComponentEntry, ...] = ()
        self._cards: dict[ComponentEntry, Card] = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 16, 24, 20)
        layout.setSpacing(12)
        header = QHBoxLayout()
        header.addWidget(Text("HeroSideUI 组件展厅", size="lg", weight="bold"))
        header.addStretch()
        header.addWidget(ThemeSwitcher(size="md"))
        layout.addLayout(header)

        self.tabs = Tabs(variant="underlined", color="primary", full_width=True)
        self._overview = QWidget()
        overview_layout = QVBoxLayout(self._overview)
        overview_layout.setContentsMargins(0, 4, 0, 0)
        self.tabs.add_tab("组件目录", self._build_catalog(), key="catalog")
        self.tabs.add_tab("交互总览", self._overview, key="overview")
        self.tabs.add_tab("启动演示", self._build_replay(animate, set_animation), key="startup")
        self.tabs.selection_changed.connect(self._load_overview)
        layout.addWidget(self.tabs, 1)

    def _build_catalog(self) -> QWidget:
        """构造分类列表、搜索框和自适应列宽的卡片目录。

        Returns:
            作为目录标签页使用的根控件。
        """
        catalog = QWidget()
        layout = QHBoxLayout(catalog)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(20)

        self.categories = Listbox(
            selection_mode="single",
            selected_keys={"all"},
            disallow_empty_selection=True,
            hide_selected_icon=True,
            color="primary",
            variant="flat",
        )
        self.categories.setAccessibleName("组件分类")
        self.categories.setFixedWidth(146)
        self.categories.add_item("全部组件", key="all")
        for group in dict.fromkeys(entry.category for entry in self._entries):
            self.categories.add_item(group, key=group)
        layout.addWidget(self.categories, 0, Qt.AlignmentFlag.AlignTop)

        results = QVBoxLayout()
        results.setSpacing(10)
        self.search = Input(
            placeholder="搜索组件名称", variant="flat", is_clearable=True, full_width=True
        )
        self.search.setAccessibleName("搜索组件名称")
        results.addWidget(self.search)
        self._summary = Text("", size="sm")
        results.addWidget(self._summary)
        self._scroller = ScrollShadow(is_enabled=False)
        grid_host = QWidget()
        self._grid = FlowLayout(
            grid_host, mode="uniform", min_item_width=170, h_spacing=10, v_spacing=10
        )
        self._scroller.add_widget(grid_host)
        results.addWidget(self._scroller, 1)
        self.pages = Pagination(total=1, size="sm", show_controls=True)
        results.addWidget(self.pages, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addLayout(results, 1)
        self.search.text_changed.connect(self._filter)
        self.categories.selection_changed.connect(self._filter)
        self.pages.page_changed.connect(self._show_page)
        self._filter()
        return catalog

    def _filter(self) -> None:
        """按中英文关键词和所选分类更新卡片。"""
        terms = self.search.text().casefold().split()
        categories = self.categories.selected_keys()
        self._matches = tuple(
            entry
            for entry in self._entries
            if ("all" in categories or entry.category in categories)
            and all(word in f"{entry.name.casefold()} {entry.label}" for word in terms)
        )
        count = len(self._matches)
        page_count = max(1, (count + _PAGE_SIZE - 1) // _PAGE_SIZE)
        with QSignalBlocker(self.pages):
            self.pages.set_total(page_count)
            self.pages.set_page(1)
        self.pages.setVisible(page_count > 1)
        self._summary.setText(f"{count} 个组件" if count else "没有找到匹配的组件")
        self._show_page(1)

    def _show_page(self, page: int) -> None:
        """按需构造当前页，并复用已经浏览过的组件卡片。

        Args:
            page: 从 1 开始的页码。
        """
        while item := self._grid.takeAt(0):
            item.widget().hide()
        start = (page - 1) * _PAGE_SIZE
        for entry in self._matches[start : start + _PAGE_SIZE]:
            card = self._cards.get(entry)
            if card is None:
                card = self._make_card(entry)
                self._cards[entry] = card
            self._grid.addWidget(card)
            card.show()
        self._scroller.verticalScrollBar().setValue(0)

    def _make_card(self, entry: ComponentEntry) -> Card:
        """使用库内卡片与按钮展示一个组件入口。

        Args:
            entry: 待展示的组件。

        Returns:
            含组件名与可操作入口的卡片。
        """
        card = Card(full_width=True, radius="md", shadow="none")
        card.setObjectName(entry.name)
        body = CardBody()
        body.set_padding(12)
        body.layout().setSpacing(4)
        body.layout().addWidget(Text(entry.name, weight="bold"))
        body.layout().addWidget(Text(entry.label, size="sm"))
        button = Button("打开示例", size="sm", variant="flat")
        button.setAccessibleName(f"打开 {entry.name} 示例")
        button.clicked.connect(partial(self._open_demo, entry))
        body.layout().addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)
        card.add_body(body)
        return card

    def _open_demo(self, entry: ComponentEntry) -> None:
        """用当前解释器启动独立示例，启动画面入口则在原窗口重播。

        Args:
            entry: 用户从目录选择的组件。
        """
        if entry.name == "SplashScreen":
            self._replay()
            return
        root = Path(__file__).resolve().parents[2]
        opened, _ = QProcess.startDetached(sys.executable, [str(entry.demo)], str(root))
        if not opened:
            add_toast(title="无法打开示例", description=entry.name, color="danger")

    def _load_overview(self, _: int, key: str) -> None:
        """首次进入交互总览时嵌入已有的总览页。

        Args:
            _: 当前标签的索引。
            key: 当前标签的标识。
        """
        layout = self._overview.layout()
        if key != "overview" or layout.count():
            return
        from overview.demo import OverviewDemo

        preview = OverviewDemo(show_header=False)
        preview.setParent(self._overview, Qt.WindowType.Widget)
        layout.addWidget(preview)
        preview.show()

    def _build_replay(self, animate: bool, set_animation: Callable[[bool], None]) -> QWidget:
        """提供现有的三种启动场景与转场开关。

        Args:
            animate: 初始是否开启放大转场。
            set_animation: 切换时更新启动控制器。

        Returns:
            作为启动演示标签页使用的根控件。
        """
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(14)
        switch = Switch("窗口放大转场", is_selected=animate)
        switch.selected_changed.connect(set_animation)
        layout.addWidget(switch)

        card = Card(full_width=True, radius="md", shadow="none")
        body = CardBody()
        body.set_padding(16)
        body.layout().setSpacing(12)
        for title, detail, options in (
            ("默认启动", "使用内置品牌布局，加载后返回组件展厅。", {}),
            ("自定义启动", "演示自定义 QWidget 如何接收进度和阶段。", {"custom": True}),
            ("模拟启动失败", "展示错误说明和返回展厅的入口。", {"failure": True}),
        ):
            row = QHBoxLayout()
            row.addWidget(Text(detail), 1)
            button = Button(title, variant="flat")
            button.clicked.connect(partial(self._replay, **options))
            row.addWidget(button)
            body.layout().addLayout(row)
        card.add_body(body)
        layout.addWidget(card)
        layout.addStretch()
        return panel
