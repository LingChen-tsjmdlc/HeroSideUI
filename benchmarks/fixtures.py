"""为性能测试和桌面预览构造有实际内容的场景。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from contents import asset_options, menu_options
from PySide6.QtCore import QObject, QPoint
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import QGridLayout, QLabel, QWidget

import hero_side_ui as ui

ASSETS = Path(__file__).resolve().parents[1] / "examples" / "video_player" / "assets"
LABEL = "素材预览"
# Select 与 Autocomplete 的字典入口只读 label，没有 title 回落；
# 旧的 title 写法让这两类组件的 12 行文字全部为空。
OPTIONS = asset_options()
CODE = "\n".join(f"def item_{i}(value): return value * {i}" for i in range(30))
MARKDOWN = "\n\n".join(f"### 章节 {i}\n\n一段带 **加粗** 和 `行内代码` 的说明。" for i in range(8))

MASS_CASES = {
    "mixed": (300, 1000, 2000),
    "mixed-visible": (300, 1000),
    "button-visible": (300, 1000),
    "switch-visible": (300, 1000),
    "select": (300, 1000),
    "autocomplete": (300, 1000),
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
_EXCLUDED_CORE = {
    "ContextMenuProvider",
    "HeroSideUIProvider",
    "ScrollStyle",
    "SmoothScroll",
    "StatePalette",
    "ThemeProvider",
}
_SPECIAL = {"ContextMenu", "FlowLayout", "SystemTray", "ToastProvider"}


def component_cases() -> list[str]:
    """从库的公开导出收集组件名称。

    Returns:
        已排序的可视组件、容器及需要宿主的服务组件。
    """
    result = set(_SPECIAL)
    for name in ui.__all__:
        if not name[0].isupper() or name in _EXCLUDED_CORE:
            continue
        cls = getattr(ui, name)
        if isinstance(cls, type) and issubclass(cls, QWidget):
            result.add(name)
    return sorted(result)


@dataclass
class Fixture:
    """承载组件以及该场景中可用的主要交互。"""

    primary: QObject
    open_action: Callable[[], object] | None = None
    close_action: Callable[[], object] | None = None
    action: Callable[[int], object] | None = None
    action_name: str = ""
    in_layout: bool = True


def _labels(count: int) -> list[QLabel]:
    """创建供组合控件使用的固定内容。

    Args:
        count: 标签个数。

    Returns:
        带示例文本的标签列表。
    """
    return [QLabel(f"内容 {i + 1:02d}") for i in range(count)]


def _table(count: int, *, virtual: bool = False) -> QWidget:
    """构造包含六列的表格。

    Args:
        count: 行数。
        virtual: 启用库的现有虚拟表格。

    Returns:
        具有示例行的表格组件。
    """
    widget = ui.Table(is_virtualized=virtual, max_height=380)
    widget.set_columns([{"key": str(i), "label": f"列 {i}"} for i in range(6)])
    widget.set_rows(
        [{"key": str(n), **{str(i): f"素材 {n} · {i}" for i in range(6)}} for n in range(count)]
    )
    return widget


def _tree(count: int, *, expanded: bool = True) -> QWidget:
    """构造每个目录十个文件的树。

    Args:
        count: 文件总数。
        expanded: 初始是否展开所有目录。

    Returns:
        带复选框的目录树。
    """
    roots = [
        ui.TreeItem(
            f"目录 {i // 10:02d}",
            f"dir{i}",
            children=[
                ui.TreeItem(f"素材 {n:04d}", f"file{n}") for n in range(i, min(i + 10, count))
            ],
        )
        for i in range(0, count, 10)
    ]
    return ui.Tree(
        items=roots,
        default_expanded_keys=[item.key for item in roots] if expanded else [],
        show_checkboxes=True,
        max_height=380,
    )


def _card() -> QWidget:
    """构造含头、内容和操作的卡片。

    Returns:
        填有文字和按钮的卡片。
    """
    widget = ui.Card(is_hoverable=True)
    header = ui.CardHeader()
    header.layout().addWidget(ui.Subtitle(LABEL))
    body = ui.CardBody()
    body.layout().addWidget(ui.Text("本地素材"))
    footer = ui.CardFooter()
    footer.layout().addWidget(ui.Button("打开", size="sm"))
    widget.add_header(header)
    widget.add_body(body)
    widget.add_footer(footer)
    return widget


def _scroll(count: int, parent: QWidget | None = None) -> QWidget:
    """在滚动阴影容器中放入指定数量的文本行。

    Args:
        count: 需要滚动的文本行数。
        parent: 滚动容器的最终父控件。

    Returns:
        固定高度的滚动阴影容器。
    """
    widget = ui.ScrollShadow(parent=parent)
    widget.setFixedHeight(380)
    content = widget.content()
    for i in range(count):
        widget.add_widget(ui.Text(f"素材 {i:04d}", parent=content))
    return widget


def _listbox(count: int) -> QWidget:
    """添加指定数量的列表项。

    Args:
        count: 列表项数量。

    Returns:
        填充后的列表。
    """
    widget = ui.Listbox(selection_mode="single")
    for i in range(count):
        widget.add_item(f"素材 {i:04d}", key=str(i))
    return widget


def _embedded(name: str, host: QWidget) -> Fixture:
    """构造需要宿主、子项或容器的组件。

    Args:
        name: 公开组件名。
        host: 当前离屏宿主。

    Returns:
        可交互的组件场景。
    """
    cls = getattr(ui, name)
    layout = host.layout()
    if name == "Accordion":
        widget = cls()
        for i in range(4):
            widget.add_item(
                ui.AccordionItem(title=f"折叠项 {i}", content_text="详细内容", expanded=i == 0)
            )
        return Fixture(
            widget,
            action=lambda i: widget.expand_all() if i % 2 else widget.collapse_all(),
            action_name="折叠与展开",
        )
    if name == "AvatarGroup":
        widget = cls(avatars=[ui.Avatar(name=f"用户 {i}") for i in range(5)])
        return Fixture(widget)
    if name == "Badge":
        return Fixture(cls(widget=ui.Button("消息"), content="12"))
    if name == "Breadcrumbs":
        return Fixture(
            cls(items=[ui.BreadcrumbItem(f"目录 {i}", key=str(i)) for i in range(8)], max_items=5)
        )
    if name == "ButtonGroup":
        return Fixture(cls(buttons=[ui.Button(text) for text in ("左", "中", "右")]))
    if name == "Card":
        return Fixture(_card())
    if name in {"CheckboxGroup", "RadioGroup"}:
        widget = cls(label="状态")
        for i in range(3):
            (widget.add_checkbox if name == "CheckboxGroup" else widget.add_radio)(
                (ui.Checkbox if name == "CheckboxGroup" else ui.Radio)(f"选项 {i}", value=str(i))
            )
        return Fixture(
            widget,
            action=lambda i: widget.set_value(
                [str(i % 3)] if name == "CheckboxGroup" else str(i % 3)
            ),
            action_name="更新组选择",
        )
    if name == "Carousel":
        slides = [
            ui.Image(src=str(ASSETS / "mountain-sunrise.jpg"), width=480, height=260)
            for _ in range(5)
        ]
        widget = cls(slides=slides)
        return Fixture(
            widget,
            action=lambda i: widget.set_current_index((i + 1) % len(slides)),
            action_name="切换图片",
        )
    if name == "SplitView":
        widget = cls(widgets=_labels(2), initial_sizes=[200, 200])
        return Fixture(
            widget,
            action=lambda i: widget.setSizes([140 + (i % 2) * 80, 260 - (i % 2) * 80]),
            action_name="调整分割尺寸",
        )
    if name == "Tabs":
        widget = cls(items=[ui.TabItem(title=f"视图 {i}", key=str(i)) for i in range(5)])
        return Fixture(
            widget, action=lambda i: widget.set_selected((i + 1) % 5), action_name="切换标签页"
        )
    if name == "ScrollShadow":
        return Fixture(_scroll(80, parent=host))
    if name == "Listbox":
        widget = _listbox(16)
        return Fixture(
            widget, action=lambda i: widget.set_selected_keys({str(i % 16)}), action_name="更新选择"
        )
    if name == "Table":
        return Fixture(_table(48))
    if name == "Tree":
        widget = _tree(30, expanded=False)
        return Fixture(
            widget,
            action=lambda i: widget.set_item_expanded("dir0", i % 2 == 0),
            action_name="展开与收起目录",
        )
    if name == "FlowLayout":
        panel = QWidget()
        flow = cls(panel, mode="uniform")
        for i in range(24):
            flow.addWidget(ui.Button(f"项目 {i}", size="sm"))
        return Fixture(
            panel,
            action=lambda i: panel.resize(430 + (i % 2) * 90, panel.height()),
            action_name="改变宽度重排",
        )
    if name in {"CardHeader", "CardBody", "CardFooter", "PopoverContent"}:
        widget = cls()
        widget.layout().addWidget(ui.Text(LABEL))
        return Fixture(widget)
    if name in {
        "ContextMenuSection",
        "DropdownSection",
        "ListboxSection",
        "SelectSection",
        "AutocompleteSection",
    }:
        widget = cls(title="编辑")
        widget.add_item("复制", key="copy")
        return Fixture(widget)
    if name == "Skeleton":
        widget = cls(child=ui.Text(LABEL))
        widget.setFixedSize(200, 40)
        return Fixture(
            widget, action=lambda i: widget.set_loaded(i % 2 == 0), action_name="切换加载态"
        )
    if name in {"Window", "SplashScreen", "Dialog"}:
        settings = {} if name == "Window" else {"title": LABEL}
        if name == "Dialog":
            settings["message"] = "确认更新当前素材。"
        widget = cls(**settings)
        if name == "Window":
            widget.setWindowTitle(LABEL)
        return Fixture(widget, widget.show, widget.hide, in_layout=False)
    if name == "Drawer":
        widget = cls(host=host)
        widget.set_content(ui.Text(LABEL))
        return Fixture(widget, widget.open_drawer, widget.close_drawer, in_layout=False)
    if name == "SystemTray":
        widget = cls(tooltip=LABEL, items=[("open", "打开"), ("exit", "退出")], parent=host)
        return Fixture(widget, in_layout=False)
    if name in {"ContextMenu", "Dropdown", "Tooltip", "Popover"}:
        anchor = ui.Button("打开", parent=host)
        layout.addWidget(anchor)
        if name == "ContextMenu":
            widget = cls(target=anchor, items=menu_options(), parent=host)
            return Fixture(
                widget,
                lambda: widget.popup(anchor.mapToGlobal(QPoint(5, 5))),
                widget.close,
                in_layout=False,
            )
        if name == "Dropdown":
            widget = cls(trigger=anchor, items=OPTIONS, parent=host)
        elif name == "Tooltip":
            widget = cls(content="选取素材", parent=host)
            widget.attach(anchor)
        else:
            widget = cls(parent=host)
            widget.set_content(ui.Text(LABEL))
            widget.attach(anchor, event="manual")
        return Fixture(widget, widget.open, widget.close, in_layout=False)
    if name == "MenuBar":
        options = menu_options()
        widget = cls(
            groups=[
                ui.MenuBarGroup("file", "&文件", options),
                ui.MenuBarGroup("edit", "&编辑", options),
            ]
        )
        return Fixture(widget, lambda: widget.open_menu("file"), widget.close_menu)
    if name == "ToastRegion":
        widget = cls(parent=host)
        widget.add(ui.Toast("素材已保存", timeout=0))
        return Fixture(widget, in_layout=False)
    if name == "ToastProvider":
        widget = cls(window=host)
        return Fixture(widget, lambda: widget.add(title="素材已保存", timeout=0), in_layout=False)
    raise KeyError(name)


_SIMPLE = {
    "AccordionItem": {"title": "详细信息", "content_text": "当前素材的说明", "expanded": True},
    "Alert": {"title": LABEL, "description": "操作完成", "is_closable": True},
    "AudioPlayer": {"title": LABEL},
    "Autocomplete": {"label": "搜索", "items": OPTIONS},
    "Avatar": {"name": "用户"},
    "Button": {"text": LABEL},
    "Calendar": {},
    "Checkbox": {"text": LABEL},
    "Chip": {"text": LABEL, "is_closable": True},
    "CircularProgress": {"value": 38, "show_value_label": True},
    "CodeBlock": {"code": CODE, "language": "python", "show_line_numbers": True},
    "CodeEditor": {"value": CODE, "language": "python"},
    "ColorPalette": {"value": "#FF3388CC"},
    "ColorPicker": {"value": "#FF3388CC", "show_alpha": True, "professional": True},
    "DateInput": {"label": "日期"},
    "DatePicker": {"label": "日期"},
    "DateRangePicker": {"label": "日期范围"},
    "Divider": {"text": "详情"},
    "Icon": {"icon": "heroicons--check-solid"},
    "Image": {"src": str(ASSETS / "mountain-sunrise.jpg"), "width": 240, "height": 135},
    "Input": {"label": "名称", "value": LABEL},
    "InputOtp": {"length": 6},
    "Kbd": {"keys": ["ctrl", "shift"], "children": "S"},
    "Link": {"children": "查看详情", "href": "#details"},
    "Markdown": {"text": MARKDOWN},
    "NumberInput": {"label": "数量", "value": 3},
    "Pagination": {"total": 100, "show_controls": True},
    "Progress": {"value": 38, "show_value_label": True},
    "Radio": {"text": LABEL, "value": "1"},
    "RadioBase": {"text": LABEL, "value": "1"},
    "ScreenColorPicker": {"value": "#FF3388CC"},
    "Select": {"label": "分类", "items": OPTIONS, "default_selected_keys": ["0"]},
    "ShortcutEditor": {"value": "Ctrl+S", "label": "保存"},
    "Slider": {"value": 38},
    "Spacer": {"x": 16, "y": 16},
    "Spinner": {"label": "加载中"},
    "Switch": {"text": "实时预览"},
    "Textarea": {"label": "描述", "value": "第一行\n第二行"},
    "TimeInput": {"label": "时间"},
    "Toast": {"title": LABEL, "description": "素材已保存", "timeout": 0},
    "VideoPlayer": {"poster": str(ASSETS / "mountain-sunrise.jpg")},
}

_ACTIONS = {
    "Calendar": ("设置日期", "set_value", lambda i: ui.CalendarDate(2026, 12, 10 + i % 5)),
    "Checkbox": ("切换勾选", "set_is_selected", lambda i: i % 2 == 0),
    "CircularProgress": ("更新进度", "set_value", lambda i: 10 + i * 3),
    "CodeEditor": ("替换整段文本", "set_value", lambda i: CODE + f"\n# {i}"),
    "ColorPicker": ("更新颜色", "set_value", lambda i: "#FFB43E70" if i % 2 else "#FF2266AA"),
    "ColorPalette": ("更新颜色", "set_value", lambda i: "#FFB43E70" if i % 2 else "#FF2266AA"),
    "Image": ("切换裁切策略", "set_object_fit", lambda i: "contain" if i % 2 else "cover"),
    "Input": ("替换值", "set_value", lambda i: f"名称{i}"),
    "InputOtp": ("写入验证码", "set_value", lambda i: str(100000 + i)),
    "Markdown": ("更新文档", "set_markdown", lambda i: MARKDOWN + f"\n\n尾注 {i}"),
    "NumberInput": ("更新值", "set_value", lambda i: i + 10),
    "Pagination": ("翻页", "set_page", lambda i: i + 2),
    "Progress": ("更新进度", "set_value", lambda i: 10 + i * 3),
    "RadioBase": ("切换选择", "set_is_selected", lambda i: i % 2 == 0),
    "Radio": ("切换选择", "set_is_selected", lambda i: i % 2 == 0),
    "RangeCalendar": (
        "设置范围",
        "set_value",
        lambda i: (ui.CalendarDate(2026, 12, 10), ui.CalendarDate(2026, 12, 12 + i % 5)),
    ),
    "ScreenColorPicker": (
        "更新触发器颜色",
        "set_value",
        lambda i: "#FFB43E70" if i % 2 else "#FF2266AA",
    ),
    "Select": ("设置选项键", "set_selected_keys", lambda i: {str((i + 1) % 12)}),
    "ShortcutEditor": ("更新快捷键", "set_value", lambda i: "Ctrl+Shift+S" if i % 2 else "Ctrl+P"),
    "Slider": ("调整值", "set_value", lambda i: 10 + i * 3),
    "Switch": ("切换", "set_is_selected", lambda i: i % 2 == 0),
    "Textarea": ("增补文本", "set_value", lambda i: "\n".join([LABEL] * (i + 2))),
}

_EMBEDDED = {
    "Accordion",
    "AvatarGroup",
    "Badge",
    "Breadcrumbs",
    "ButtonGroup",
    "Card",
    "Carousel",
    "CheckboxGroup",
    "ContextMenu",
    "Dialog",
    "Drawer",
    "Dropdown",
    "FlowLayout",
    "Listbox",
    "MenuBar",
    "Popover",
    "RadioGroup",
    "ScrollShadow",
    "Skeleton",
    "SplashScreen",
    "SplitView",
    "SystemTray",
    "Table",
    "Tabs",
    "ToastProvider",
    "ToastRegion",
    "Tooltip",
    "Tree",
    "Window",
    "CardHeader",
    "CardBody",
    "CardFooter",
    "PopoverContent",
    "ContextMenuSection",
    "DropdownSection",
    "ListboxSection",
    "SelectSection",
    "AutocompleteSection",
}

_OPEN = {"Autocomplete", "ColorPalette", "ColorPicker", "Select", "ShortcutEditor"}


def make_fixture(name: str, host: QWidget, *, attach_on_create: bool = False) -> Fixture:
    """从公开入口构造一个带内容的基准样品。

    Args:
        name: 待测组件名。
        host: 离屏测试的窗口。
        attach_on_create: 预览用，在日期组件构建时指定最终父控件。

    Returns:
        组件、挂载方式及可执行交互。
    """
    if name in _EMBEDDED:
        return _embedded(name, host)
    cls = getattr(ui, name)
    props = _SIMPLE.get(name, {})
    if name.endswith("Item"):
        props = {**props, "title": LABEL}
    elif name in {"Body", "Caption", "Subtitle", "Text", "Title"}:
        props = {"text": LABEL}
    if name == "Calendar":
        props = {"value": ui.CalendarDate(2026, 12, 10)}
    if attach_on_create and name in {"Calendar", "RangeCalendar", "DateRangePicker"}:
        props = {**props, "parent": host}
    widget = cls(**props)
    if name == "RadioBase":
        return Fixture(widget, in_layout=False)
    fixture = Fixture(widget)
    if name in _OPEN:
        if name == "ShortcutEditor":
            fixture.open_action = widget.start_recording
            fixture.close_action = widget.cancel
        else:
            fixture.open_action = widget.open
            fixture.close_action = widget.close
    if name in {"DatePicker", "DateRangePicker"}:
        fixture.open_action = widget.open_calendar
        fixture.close_action = widget.close_calendar
    if name in _ACTIONS:
        description, method_name, value = _ACTIONS[name]
        method = getattr(widget, method_name, None)
        if callable(method):
            fixture.action = lambda i: method(value(i))
            fixture.action_name = description
    return fixture


def mass_widget(name: str, count: int) -> QWidget:
    """构造固定数据量的混合或单类压力场景。

    Args:
        name: 场景类型。
        count: 控件、行或逻辑条目数量。

    Returns:
        容纳压力工作负载的 Qt 控件。
    """
    if name == "tree" or name == "tree-collapsed":
        return _tree(count, expanded=name == "tree")
    if name in {"table-default", "table-virtual"}:
        return _table(count, virtual=name == "table-virtual")
    if name == "listbox":
        pane = ui.ScrollShadow()
        pane.add_widget(_listbox(count))
        return pane
    if name == "text":
        return _scroll(count)
    if name == "accordion":
        pane = ui.ScrollShadow()
        accordion = ui.Accordion()
        for i in range(count):
            accordion.add_item(ui.AccordionItem(title=f"段落 {i}", content_text="内容"))
        pane.add_widget(accordion)
        return pane
    if name == "flow":
        pane = ui.ScrollShadow()
        carrier = QWidget()
        layout = ui.FlowLayout(carrier, mode="uniform", min_item_width=76)
        for i in range(count):
            layout.addWidget(ui.Chip(f"素材 {i}"))
        pane.add_widget(carrier)
        return pane
    viewport = QWidget()
    viewport.setMinimumWidth(950)
    grid = QGridLayout(viewport)
    grid.setSpacing(4)
    pixmap = QPixmap(128, 72)
    pixmap.fill(QColor("#46758f"))
    factories = [
        lambda: ui.Text("素材名称"),
        lambda: ui.Button("打开", size="sm"),
        lambda: ui.Checkbox("使用默认设置", size="sm"),
        lambda: ui.Switch("自动保存", size="sm"),
        lambda: ui.Input(label="备注", value="素材", size="sm"),
        lambda: ui.NumberInput(label="步数", value=12, size="sm"),
        lambda: ui.Select(items=OPTIONS, default_selected_keys=["0"], size="sm"),
        lambda: ui.Chip("处理中", size="sm"),
        lambda: ui.Slider(value=40, size="sm"),
        lambda: ui.Image(src=pixmap, width=96, height=44),
    ]
    if name in {"mixed-visible", "button-visible", "switch-visible"}:
        # 30 列把 1000 项装入大分辨率画布，按真实布局与可见区域计数。
        cols = 30
        if name == "button-visible":
            factories = [lambda: ui.Button("打开", size="sm")]
        elif name == "switch-visible":
            factories = [lambda: ui.Switch("实时", size="sm")]
    elif name == "mixed":
        cols = 10
    elif name == "select":
        cols = 10
        factories = [factories[6]]
    elif name == "autocomplete":
        cols = 10
        factories = [lambda: ui.Autocomplete(label="搜索素材", items=OPTIONS, size="sm")]
    elif name == "form":
        cols = 10
        factories = [factories[4], factories[5], factories[6]]
    else:
        raise ValueError(f"未知工作负载 {name}")
    for i in range(count):
        widget = factories[i % len(factories)]()
        widget.setProperty("benchmark_root", True)
        grid.addWidget(widget, i // cols, i % cols)
    if name.endswith("-visible"):
        return viewport
    pane = ui.ScrollShadow()
    pane.setWidget(viewport)
    pane.setWidgetResizable(True)
    return pane
