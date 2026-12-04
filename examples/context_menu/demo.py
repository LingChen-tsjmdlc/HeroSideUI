"""演示右键菜单的触发、外观、选择与滚动交互。

在仓库根目录运行：uv run python examples/context_menu/demo.py。
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from _base import DemoBase
from context_menu._formatting import add_formatting_example, add_region_comparison
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QVBoxLayout, QWidget

from hero_side_ui import (
    Button,
    Caption,
    ContextMenu,
    ContextMenuItem,
    Input,
    Kbd,
    NumberInput,
    ScrollShadow,
    Select,
    Slider,
    Switch,
    Text,
    Textarea,
)


class ContextMenuDemo(DemoBase):
    """集中展示右键菜单各项功能与事件记录。"""

    component_name = "ContextMenu"

    def __init__(self):
        """组装示例滚动区和固定状态提示。"""
        super().__init__()
        old_scroll = self.takeCentralWidget()
        content = old_scroll.takeWidget()
        self.page_scroll = ScrollShadow(hide_scrollbar=True)
        self.page_scroll.setWidget(content)
        old_scroll.deleteLater()
        shell = QWidget()
        column = QVBoxLayout(shell)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(self.page_scroll, 1)
        column.addWidget(self.feedback)
        self.setCentralWidget(shell)

    def build_content(self, layout, labels_bag):
        """构建右键菜单的功能对照示例。

        Args:
            layout: 示例内容的纵向布局。
            labels_bag: 基类保留的兼容参数。
        """
        self.menus = []
        self.status = Caption("在下面的按钮上右键；聚焦按钮后也可以按菜单键或 Shift+F10。")
        layout.addWidget(self.status)
        self._event_lines = []
        self.events = Textarea(is_readonly=True, min_rows=4, max_rows=4, disable_autosize=True)
        self.feedback = Caption("右键打开菜单；底部显示最近一次事件。")
        add_formatting_example(self, layout)
        add_region_comparison(self, layout)
        self.build_horizontal(layout)

        def target(title):
            """创建基础示例的触发按钮。

            Args:
                title: 按钮文案。

            Returns:
                新创建的按钮。
            """
            button = Button(title, variant="bordered")
            button.setMinimumWidth(180)
            return button

        def bind(widget, **options):
            """创建并登记基础示例菜单。

            Args:
                widget: 触发控件。
                **options: 右键菜单的构造参数。

            Returns:
                新创建的菜单控制器。
            """
            return self.bind_menu(widget, **options)

        basic = target("文件操作 · 右键打开")
        bind(
            basic,
            items=[
                dict(
                    key="new",
                    content="新建文件",
                    icon="mdi:home",
                    shortcut=["command", "shift", "N"],
                ),
                dict(key="copy", content="复制", icon="mdi:content-copy", shortcut="Ctrl+C"),
                dict(
                    key="paste",
                    content="粘贴",
                    icon="mdi:content-paste",
                    shortcut="Ctrl+V",
                    show_divider=True,
                ),
                dict(
                    key="delete",
                    content="删除",
                    description="description：移到回收站",
                    icon="mdi:delete-outline",
                    color="danger",
                ),
            ],
        )
        self.add_section(layout, "基础：图标、描述、两种快捷键和单项配色", [basic], labels_bag)

        deep = [dict(key="deep-leaf", content="到达最深一层")]
        for depth in reversed(range(1, 9)):
            deep = [
                dict(key=f"depth-{depth}", content=f"第 {depth} 层", children=deep),
                dict(key=f"leaf-{depth}", content=f"第 {depth} 层的动作"),
            ]
        right, left = target("嵌套菜单 · 首选向右"), target("嵌套菜单 · 首选向左")
        bind(right, items=deep)
        bind(left, items=deep, submenu_side="left")
        self.add_section(
            layout,
            "八层子菜单：悬停展开、边缘连续折返、方向键进入与返回",
            [right, left],
            labels_bag,
        )

        rich = target("五个区域同时显示")
        menu = bind(
            rich,
            min_width=460,
            items=[
                dict(
                    key="share",
                    icon="mdi:share-variant",
                    start_widget=Text("团队", size="sm"),
                    content="分享给同事",
                    end_widget=Text("仅内部", size="sm"),
                    shortcut=["command", "S"],
                ),
                dict(
                    key="custom-kbd",
                    content="自定义快捷键外观",
                    end_widget=Kbd(children="Ctrl+S"),
                    shortcut="另存为",
                ),
            ],
        )
        rich_menu = menu
        replace = Button("替换后置区域", variant="flat")
        replace.clicked.connect(
            lambda: rich_menu.item_by_key("share").set_end_widget(Text("已更新", size="sm"))
        )
        self.add_section(
            layout, "区域互不覆盖，替换后可以再次打开检查", [rich, replace], labels_bag
        )

        multiple, controlled = target("连续勾选 · 不关闭"), target("受控勾选 · 显式确认")
        menu = bind(
            multiple,
            items=[("grid", "网格"), ("rulers", "标尺"), ("guides", "辅助线")],
            selection_mode="multiple",
            default_selected_keys={"grid"},
            close_on_select=False,
        )
        menu.selection_changed.connect(
            lambda keys: self.status.setText(f"当前显示：{', '.join(sorted(keys)) or '无'}")
        )
        menu = bind(
            controlled,
            items=[("small", "小图标"), ("medium", "中图标"), ("large", "大图标")],
            selection_mode="single",
            selected_keys={"medium"},
            close_on_select=False,
        )

        def confirm(key, current=menu):
            """回写受控单选的确认值。

            Args:
                key: 用户请求选中的键。
                current: 需要回写的受控菜单。
            """
            current.set_selected_key(key)
            self.status.setText(f"业务已确认：{key}")

        menu.selection_changed.connect(confirm)
        self.add_section(layout, "非受控多选与受控单选", [multiple, controlled], labels_bag)

        grouped = target("分组菜单")
        menu = bind(grouped)
        section = menu.add_section("排列", show_divider=True)
        section.add_item("置于顶层", key="front")
        section.add_item("置于底层", key="back")
        menu.add_item("删除", key="remove", color="danger")
        self.add_section(layout, "使用 add_section / add_item 增量构建", [grouped], labels_bag)

        editor, preview = target("来源：编辑区"), target("来源：只读预览")
        menu = bind(
            editor,
            items=[
                ("shared-copy", "复制"),
                dict(key="shared-delete", content="删除", color="danger"),
            ],
        )
        menu.attach(preview)

        def before_show(pos, current=menu):
            """按本次来源调整禁用项并显示局部坐标。

            Args:
                pos: 本次弹出点的全局坐标。
                current: 即将弹出的菜单。
            """
            source = current.source_widget()
            current.set_disabled_keys({"shared-delete"} if source is preview else set())
            local = source.mapFromGlobal(pos)
            self.status.setText(
                f"来源：{'只读预览' if source is preview else '编辑区'}，局部坐标 ({local.x()}, {local.y()})"
            )

        menu.about_to_show.connect(before_show)
        self.add_section(
            layout, "一个菜单挂接两个控件，弹出前按来源更新禁用项", [editor, preview], labels_bag
        )

        controls = target("输入框、按钮和滑块")
        edit, apply = Input(placeholder="输入内容后点击应用"), Button("应用")
        slider = Slider(value=60, hide_value=True)
        slider.setFixedWidth(180)
        menu = bind(
            controls,
            close_on_select=False,
            min_width=360,
            items=[
                dict(key="edit", content=edit, end_widget=apply),
                dict(key="opacity", content="不透明度", end_widget=slider),
                dict(key="finish", content="完成并关闭", close_on_select=True),
            ],
        )
        apply.clicked.connect(lambda: self.status.setText(f"区域按钮提交：{edit.text()}"))
        slider.value_changed.connect(lambda value: self.log(f"不透明度：{value:g}%"))
        self.add_section(layout, "区域控件独立交互：Tab 切换，Esc 关闭菜单", [controls], labels_bag)

        long = target("长列表 · 每层独立滚动")
        bind(
            long,
            max_height=220,
            items=[
                dict(
                    key=f"row-{i}",
                    content=f"菜单项 {i + 1:02d}",
                    children=[
                        dict(key=f"row-{i}-child-{j}", content=f"子菜单项 {j + 1:02d}")
                        for j in range(24)
                    ],
                )
                for i in range(36)
            ],
        )
        manual = Button("点击后手动 popup", variant="flat")
        menu = ContextMenu(items=[("manual-action", "手动弹出的菜单")], parent=self)
        self.track_menu(menu, "手动 popup")
        manual.clicked.connect(
            lambda: menu.popup(manual.mapToGlobal(QPoint(0, manual.height())), source=manual)
        )
        self.add_section(layout, "高度截断、独立滚动与手动弹出", [long, manual], labels_bag)
        self.note(
            layout, "长列表中保持鼠标不动并滚动：停止约 200ms 后，鼠标下带子菜单的选项会自动展开。"
        )

        self.build_appearance(layout)
        self.build_selection(layout)
        self.build_regions(layout)
        self.build_scrolling_and_width(layout)
        self.build_dynamic_and_targets(layout)
        self.add_full_width(
            layout,
            "事件记录：about_to_show / opened / selection_changed / action / closed",
            self.events,
        )

    def build_horizontal(self, layout):
        """展示保留选区的横排工具条和两种独立触发方式。

        Args:
            layout: 示例页面的纵向布局。
        """
        editor = Textarea(
            label="选择一段文字",
            value="拖选后松手，或用 Shift 和方向键选中文字。Select this text to try the toolbar.",
            min_rows=2,
        )
        editor.setObjectName("横排工具条")
        menu = self.bind_menu(
            editor,
            orientation="horizontal",
            trigger_on_selection=True,
            items=[
                dict(
                    key="copy",
                    content="复制",
                    icon="lucide--copy",
                    icon_only=True,
                    show_divider=True,
                ),
                dict(
                    key="case",
                    content="大小写",
                    children=[("upper", "转为大写"), ("lower", "转为小写")],
                ),
                dict(
                    key="more",
                    content="更多选区操作",
                    icon="heroicons--ellipsis-horizontal",
                    icon_only=True,
                    children=[("clear", "清除选区")],
                ),
            ],
        )

        def update_actions(_pos):
            """根据编辑器当前选区同步可用动作。

            Args:
                _pos: 本次菜单的全局锚点。
            """
            keys = () if editor.text_edit.textCursor().hasSelection() else ("copy", "case", "more")
            menu.set_disabled_keys(keys)

        def apply_action(key):
            """直接对仍在编辑器中的选区执行动作。

            Args:
                key: 当前激活的动作键。
            """
            edit = editor.text_edit
            cursor = edit.textCursor()
            if key == "copy":
                edit.copy()
            elif key == "clear":
                cursor.clearSelection()
                edit.setTextCursor(cursor)
            elif cursor.hasSelection():
                text = cursor.selectedText()
                cursor.insertText(text.upper() if key == "upper" else text.lower())

        menu.about_to_show.connect(update_actions)
        menu.action.connect(apply_action)
        auto = Switch("划选自动弹出", is_selected=True)
        right = Switch("右键弹出", is_selected=True)
        auto.selected_changed.connect(menu.set_trigger_on_selection)
        right.selected_changed.connect(menu.set_trigger_on_context_menu)
        self.add_section(layout, "横排选区工具条", [auto, right])
        layout.addWidget(editor)

    def log(self, message):
        """同步状态提示并保留最近一百条事件记录。

        Args:
            message: 需要显示和记录的消息。
        """
        self.status.setText(message)
        self.feedback.setText(message)
        self._event_lines = [*self._event_lines[-99:], message]
        self.events.set_text("\n".join(self._event_lines))

    def track_menu(self, menu, name):
        """登记菜单并连接公共信号的事件记录。

        Args:
            menu: 需要登记的菜单控制器。
            name: 事件记录中使用的示例名称。

        Returns:
            传入的菜单控制器。
        """
        self.menus.append(menu)
        menu.about_to_show.connect(
            lambda pos: self.log(f"[{name}] about_to_show · 全局坐标 {pos.x()}, {pos.y()}")
        )
        menu.opened.connect(lambda: self.log(f"[{name}] opened"))
        menu.closed.connect(lambda: self.log(f"[{name}] closed"))
        menu.action.connect(lambda key: self.log(f"[{name}] action · {key}"))
        menu.selection_changed.connect(
            lambda keys: self.log(f"[{name}] selection_changed · {keys}")
        )
        return menu

    def bind_menu(self, widget, **options):
        """为触发控件创建并登记示例菜单。

        Args:
            widget: 需要挂接菜单的控件。
            **options: 右键菜单构造参数。

        Returns:
            新创建的菜单控制器。
        """
        name = widget.text() if isinstance(widget, Button) else widget.objectName()
        return self.track_menu(ContextMenu(target=widget, parent=self, **options), name or "编辑区")

    def target(self, title, **options):
        """创建带右键菜单的示例按钮。

        Args:
            title: 按钮文案。
            **options: 右键菜单构造参数。

        Returns:
            已挂接菜单的按钮。
        """
        button = Button(title, variant="bordered")
        self.bind_menu(button, **options)
        return button

    @staticmethod
    def choices(values):
        """创建固定宽度的单选控件。

        Args:
            values: 非空的选项名称序列。

        Returns:
            默认选中首项的 Select 控件。
        """
        select = Select(
            items=[(value, value) for value in values],
            default_selected_keys={values[0]},
            disallow_empty_selection=True,
            full_width=False,
            size="sm",
        )
        select.setFixedWidth(180)
        return select

    def note(self, layout, text):
        """向示例布局追加可换行提示。

        Args:
            layout: 目标布局。
            text: 提示文案。
        """
        caption = Caption(text)
        caption.setWordWrap(True)
        layout.addWidget(caption)

    def build_appearance(self, layout):
        """构建变体、配色、尺寸与主题对照。

        Args:
            layout: 示例内容的纵向布局。
        """
        self.note(
            layout,
            "外观对照：每个按钮右键打开；移动到菜单项上观察 hover。右上角开关可切换全局主题。",
        )
        groups = [
            ("Hover 变体 variant", "variant", ContextMenu.VALID_VARIANTS),
            ("语义色 color（含单项 danger 覆盖）", "color", ContextMenu.VALID_COLORS),
            ("尺寸 size", "size", ContextMenu.VALID_SIZES),
            ("圆角 radius（full 的外框使用 lg）", "radius", ContextMenu.VALID_RADII),
            ("菜单外框阴影 shadow", "shadow", ("none", "sm", "md", "lg")),
            ("主题 theme：auto 跟随全局，light / dark 固定", "theme", ("auto", "light", "dark")),
        ]
        for title, prop, values in groups:
            buttons = [
                self.target(
                    f"{prop} = {value}",
                    **{prop: value},
                    close_on_select=False,
                    selection_mode="multiple",
                    default_selected_keys={"selected"},
                    items=[
                        dict(key="normal", content="悬停查看效果", description="主标题与说明文字"),
                        dict(key="selected", content="已选项目"),
                        dict(key="disabled", content="禁用项目", is_disabled=True),
                        dict(key="danger", content="单项危险色", color="danger"),
                    ],
                )
                for value in values
            ]
            self.add_section_grid(layout, title, buttons, cols=3)

    def build_selection(self, layout):
        """构建选择模式、受控回写与关闭策略示例。

        Args:
            layout: 示例内容的纵向布局。
        """
        single = self.target(
            "非受控单选 · 点击切换",
            items=[("small", "小图标"), ("medium", "中图标"), ("large", "大图标")],
            selection_mode="single",
            default_selected_keys={"medium"},
            close_on_select=False,
        )
        required = self.target(
            "至少保留一项",
            items=["网格", "辅助线", "标尺"],
            selection_mode="multiple",
            default_selected_keys={"网格"},
            disallow_empty_selection=True,
            close_on_select=False,
        )
        required_menu = self.menus[-1]
        hidden = self.target(
            "隐藏对勾 · 观察选中背景",
            items=["选项 A", "选项 B"],
            selection_mode="multiple",
            default_selected_keys={"选项 A"},
            hide_selected_icon=True,
            close_on_select=False,
        )
        immediate = self.target(
            "关闭全部动画",
            items=["选项 A", "选项 B"],
            selection_mode="multiple",
            disable_animation=True,
            close_on_select=False,
        )
        nested = self.target(
            "根层与子菜单共用勾选",
            selection_mode="multiple",
            close_on_select=False,
            default_selected_keys={"child-a"},
            items=[
                dict(key="root-a", content="根层选项"),
                dict(
                    key="branch",
                    content="更多选项",
                    shortcut=["shift", "M"],
                    end_widget=Text("共享选择"),
                    children=[("child-a", "子项 A"), ("child-b", "子项 B")],
                ),
            ],
        )
        locked = self.target(
            "已选项可被禁用",
            selection_mode="multiple",
            default_selected_keys={"locked"},
            disabled_keys={"locked"},
            close_on_select=False,
            items=[("locked", "已选且禁用"), ("free", "可修改")],
        )
        self.add_section_grid(
            layout,
            "选择行为：单选、多选、最少一项、标记与动画",
            [single, required, hidden, immediate, nested, locked],
            cols=3,
        )

        controlled = Button("受控多选 · 确认或拒绝", variant="bordered")
        confirm, reject = Button("确认候选值"), Button("拒绝候选值")
        candidate = Text("尚无候选值", size="sm")
        pending = {"keys": {"red"}}
        menu = self.bind_menu(
            controlled,
            selection_mode="multiple",
            selected_keys={"red"},
            close_on_select=False,
            items=[
                ("red", "红色"),
                ("blue", "蓝色"),
                ("green", "绿色"),
                dict(key="candidate", content=candidate),
                dict(key="confirm", content=confirm, end_widget=reject),
            ],
        )

        def request(keys):
            """记录受控多选的候选集合。

            Args:
                keys: 用户请求的勾选键集合。
            """
            pending["keys"] = set(keys)
            candidate.setText(f"候选：{', '.join(sorted(keys)) or '空'}；等待确认")

        def accept():
            """将受控多选候选值回写为已确认值。"""
            menu.set_selected_keys(pending["keys"])
            candidate.setText(f"已确认：{', '.join(sorted(menu.selected_keys())) or '空'}")

        menu.selection_changed.connect(request)
        confirm.clicked.connect(accept)
        reject.clicked.connect(lambda: candidate.setText("已拒绝，已确认的勾选保持原值"))
        reset = Button("程序清空“至少一项”", variant="flat")
        reset.clicked.connect(lambda: required_menu.set_selected_keys(set()))
        self.add_section(
            layout, "受控请求不立即改变勾选；程序 setter 可显式清空选择", [controlled, reset]
        )

        stay = self.target(
            "全局关闭 · 单项保留",
            items=[
                dict(key="stay", content="这项保持菜单打开", close_on_select=False),
                dict(key="close", content="这项使用默认关闭"),
            ],
        )
        finish = self.target(
            "全局保留 · 单项关闭",
            close_on_select=False,
            items=[
                dict(key="stay", content="这项沿用保持打开"),
                dict(key="close", content="这项立即关闭", close_on_select=True),
            ],
        )
        self.add_section(layout, "单项 close_on_select 覆盖全局行为", [stay, finish])

        modes = self.choices(ContextMenu.VALID_SELECTION_MODES)
        mode_target = self.target(
            "运行中切换 selection_mode", items=["选项 A", "选项 B", "选项 C"], close_on_select=False
        )
        modes.selection_changed.connect(self.menus[-1].set_selection_mode)
        self.add_section(
            layout, "none / single / multiple：切换后重新右键打开", [mode_target, modes]
        )

    def build_regions(self, layout):
        """构建五个区域的独立更新与清空示例。

        Args:
            layout: 示例内容的纵向布局。
        """
        trigger = Button("独立更新 / 清空五个区域", variant="bordered")
        menu = self.bind_menu(
            trigger,
            min_width=460,
            items=[
                dict(
                    key="regions",
                    icon="mdi:home",
                    start_widget=Text("前置"),
                    content="主内容",
                    end_widget=Text("后置"),
                    shortcut=["command", "S"],
                    description="五个区域互不覆盖",
                )
            ],
        )
        choice = self.choices(["icon", "start_widget", "content", "end_widget", "shortcut"])
        update, clear, restore = (
            Button("更新选定区域", variant="flat"),
            Button("清空选定区域", variant="flat"),
            Button("恢复五区域", variant="flat"),
        )

        def replace(clear_region=False):
            """更新或清空当前选中的内容区域。

            Args:
                clear_region: 是否清空区域而不创建替换内容。
            """
            name = choice.selected_key()
            factories = {
                "icon": lambda: "mdi:content-copy",
                "start_widget": lambda: Text("新前置"),
                "content": lambda: "更新后的主内容",
                "end_widget": lambda: Text("新后置"),
                "shortcut": lambda: ["command", "shift", "N"],
            }
            getattr(menu.item_by_key("regions"), f"set_{name}")(
                None if clear_region else factories[name]()
            )
            self.log(f"五区域：已{'清空' if clear_region else '更新'} {name}，再次右键查看")

        def reset():
            """恢复五个独立区域的示例内容。"""
            item = menu.item_by_key("regions")
            item.set_icon("mdi:home")
            item.set_start_widget(Text("前置"))
            item.set_content("主内容")
            item.set_end_widget(Text("后置"))
            item.set_shortcut("Ctrl+S")

        update.clicked.connect(lambda: replace())
        clear.clicked.connect(lambda: replace(True))
        restore.clicked.connect(reset)
        self.add_section(layout, "五个 setter：替换 / 传 None 清空 / 恢复", [trigger, choice])
        self.add_section(layout, "修改后重新打开菜单查看", [update, clear, restore])

    def build_scrolling_and_width(self, layout):
        """构建宽度溢出、滚动与键盘定位示例。

        Args:
            layout: 示例内容的纵向布局。
        """
        self.note(
            layout,
            "鼠标放在超宽选项上，直接用滚轮左右查看；每项独立滚动，不显示横向滚动条。truncate 对标题和 description 显示省略号，自定义控件超出部分裁剪。",
        )
        buttons = []
        for overflow in ContextMenu.VALID_OVERFLOWS:
            edit = Input(value="宽 560px 的 Input，可用 Tab 聚焦")
            edit.setFixedWidth(560)
            buttons.append(
                self.target(
                    f"max_width=300 · {overflow}",
                    max_width=300,
                    max_height=220,
                    overflow=overflow,
                    close_on_select=False,
                    items=[
                        dict(
                            key="long",
                            content="这是一段很长的菜单主标题，用于观察宽度限制和溢出处理效果。"
                            * 3,
                            description="说明文字也会随溢出策略滚动或省略。" * 4,
                            icon="mdi:home",
                            shortcut="Ctrl+Shift+S",
                        ),
                        dict(key="custom", content=edit),
                        dict(
                            key="more",
                            content="子菜单同样遵循最大宽度",
                            children=[
                                dict(
                                    key="child",
                                    content="子菜单里的长文案，也可以横向滚动或截断。" * 5,
                                )
                            ],
                        ),
                    ],
                )
            )
        self.add_section(layout, "宽度溢出：scroll / truncate 对照", buttons)

        dynamic = Button("运行中调整宽度与溢出", variant="bordered")
        width = NumberInput(
            value=320, min_value=180, max_value=600, step=20, full_width=False, size="sm"
        )
        width.setFixedWidth(140)
        overflow = self.choices(ContextMenu.VALID_OVERFLOWS)
        menu = self.bind_menu(
            dynamic,
            max_width=320,
            close_on_select=False,
            items=[
                dict(key="width", content="最大宽度", end_widget=width),
                dict(key="overflow", content="溢出策略", end_widget=overflow),
                dict(key="text", content="修改上面的控件，观察当前打开的菜单立即重新布局。" * 4),
            ],
        )
        width.value_changed.connect(
            lambda value: menu.set_max_width(int(value)) if value is not None else None
        )
        overflow.selection_changed.connect(menu.set_overflow)
        minimum = self.target("min_width=420", min_width=420, items=["短文案也保持最小宽度"])
        conflict = self.target(
            "min=500 / max=260", min_width=500, max_width=260, items=["上限优先，菜单宽度为 260px"]
        )
        self.add_section(
            layout, "实时 setter、最小宽度与最大宽度冲突", [dynamic, minimum, conflict]
        )

        area = ScrollShadow(hide_scrollbar=True)
        area.setFixedHeight(170)
        content = QWidget()
        content.setMinimumHeight(420)
        column = QVBoxLayout(content)
        for policy in (True, False):
            button = self.target(
                f"close_on_scroll = {policy}",
                close_on_scroll=policy,
                items=["页面滚动策略", "菜单项仍可操作"],
            )
            column.addWidget(button)
        hint = Text(
            "先在上面的按钮右键，再将指针移到这片空白上滚动。\nTrue：关闭整串菜单；False：菜单保持在原来的弹出点。"
        )
        column.addWidget(hint)
        column.addStretch()
        area.setWidget(content)
        self.add_full_width(layout, "宿主滚动策略（菜单内部滚动始终可用）", area)

        keyboard = Input(value="点击这里，将光标放在文字中，再按菜单键或 Shift+F10")
        keyboard.setObjectName("文本光标定位")
        self.bind_menu(keyboard, items=["菜单贴近文本光标", "Esc 关闭后焦点回到输入框"])
        self.add_full_width(
            layout,
            "键盘定位与焦点恢复：↑↓ / Home / End 导航，Enter / Space 激活，Esc 逐层返回",
            keyboard,
        )

    def build_dynamic_and_targets(self, layout):
        """构建动态菜单、禁用与挂接管理示例。

        Args:
            layout: 示例内容的纵向布局。
        """
        disabled = self.target("整串菜单已禁用", is_disabled=True, items=["启用后可以打开"])
        disabled_menu = self.menus[-1]
        toggle = Button("切换整串禁用", variant="flat")

        def toggle_disabled():
            """切换整串菜单的禁用状态与按钮文案。"""
            disabled_menu.set_is_disabled(not disabled_menu.is_disabled())
            disabled.setText("整串菜单已禁用" if disabled_menu.is_disabled() else "整串菜单已启用")

        toggle.clicked.connect(toggle_disabled)
        items = self.target(
            "单项禁用与 disabled_keys",
            disabled_keys={"keys"},
            items=[
                dict(key="normal", content="可用项目"),
                dict(key="field", content="is_disabled 禁用", is_disabled=True),
                dict(key="keys", content="disabled_keys 禁用"),
            ],
        )
        self.add_section(
            layout, "禁用：整串开关、构造字段与禁用 key 集合", [disabled, toggle, items]
        )

        attached = Input(value="已接管 Input 的右键菜单；可 detach 后对照")
        attached.setObjectName("可挂接编辑区")
        shared = self.bind_menu(attached, items=["由 ContextMenu 接管", "来源控件保留所有权"])
        attach, detach = (
            Button("attach 编辑区", variant="flat"),
            Button("detach 恢复原生菜单", variant="flat"),
        )
        attach.clicked.connect(lambda: shared.attach(attached))
        detach.clicked.connect(lambda: shared.detach(attached))
        self.add_full_width(layout, "attach / detach：恢复输入框自带的右键菜单", attached)
        self.add_section(layout, "挂接操作可重复执行", [attach, detach])

        position = Button("按点击位置动态 set_items", variant="bordered")
        menu = self.bind_menu(position)

        def rebuild(pos):
            """按本次点击位置重建菜单内容。

            Args:
                pos: 点击位置的全局坐标。
            """
            source = menu.source_widget()
            local = source.mapFromGlobal(pos)
            side = "左半边" if local.x() < source.width() // 2 else "右半边"
            menu.set_items(
                [
                    dict(key="position", content=f"来源：{side} ({local.x()}, {local.y()})"),
                    dict(key="more", content="动态子菜单", children=[f"{side}专属操作"]),
                ]
            )

        menu.about_to_show.connect(rebuild)
        self.add_section(
            layout, "about_to_show：本次全局坐标转为来源控件坐标后重建内容", [position]
        )

        live = Button("打开后原地重建菜单", variant="bordered")
        rebuild_button = Button("点击重建当前菜单")
        live_menu = self.bind_menu(
            live,
            close_on_select=False,
            items=[
                dict(key="keep", content="这个 key 在更新后仍保留"),
                dict(key="rebuild", content=rebuild_button),
                dict(key="old", content="即将被替换的子菜单", children=["旧子项"]),
            ],
        )
        rebuild_button.clicked.connect(
            lambda: live_menu.set_items(
                [
                    dict(key="keep", content="内容已更新，保留相同 key"),
                    dict(key="new", content="新的子菜单", children=["新子项"]),
                ]
            )
        )
        append = Button("增量追加菜单项", variant="flat")
        append.clicked.connect(
            lambda: live_menu.add_item(
                f"新增项目 {len(live_menu.items()) + 1}",
                color="success",
            )
        )
        self.add_section(layout, "set_items 在线更新与 add_item 增量追加", [live, append])

        formats = self.target(
            "四种菜单项写法",
            items=[
                "字符串简写",
                ("tuple", "二元组 key / 文案"),
                dict(key="dict", content="字典字段"),
                ContextMenuItem(
                    "直接传入 ContextMenuItem",
                    key="instance",
                    description="实例交给菜单管理",
                    icon="heroicons--check-solid",
                ),
            ],
        )
        cursor = Button("点击调用 popup()", variant="bordered")
        manual = self.track_menu(
            ContextMenu(items=["默认使用鼠标位置", "本次 source 为 None"], parent=self),
            "无来源手动菜单",
        )
        cursor.clicked.connect(lambda: manual.popup())
        self.add_section(layout, "菜单项输入格式与省略坐标 / 来源的手动 popup", [formats, cursor])

        corners = []
        for title, corner in (
            ("左上角", "topLeft"),
            ("右上角", "topRight"),
            ("左下角", "bottomLeft"),
            ("右下角", "bottomRight"),
        ):
            button = Button(f"靠近窗口{title}弹出", variant="bordered")
            edge_menu = self.track_menu(
                ContextMenu(items=["根据空间选择展开角", "菜单保持在可用区域内"], parent=self),
                title,
            )

            def at_corner(checked=False, current=edge_menu, source=button, point=corner):
                """在所选窗口角落手动弹出菜单。

                Args:
                    checked: 按钮点击信号附带的选中状态。
                    current: 需要弹出的菜单。
                    source: 本次触发按钮。
                    point: 读取目标角落坐标的矩形方法名。
                """
                rect = self.rect().adjusted(8, 8, -8, -8)
                current.popup(self.mapToGlobal(getattr(rect, point)()), source=source)

            button.clicked.connect(at_corner)
            corners.append(button)
        self.add_section_grid(layout, "根菜单边缘定位：点击按钮观察四角自动避让", corners, cols=2)


if __name__ == "__main__":
    ContextMenuDemo.run()
