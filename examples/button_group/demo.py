"""演示按钮组的外观继承、连续拼接与动态操作。

在仓库根目录运行：uv run python examples/button_group/demo.py。
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QHBoxLayout, QVBoxLayout, QWidget

from hero_side_ui import (
    Button,
    ButtonGroup,
    Caption,
    Dropdown,
    HeroSideUIProvider,
    ScrollShadow,
    Select,
    Switch,
    Text,
    ThemeSwitcher,
    Title,
    Window,
)


class ButtonGroupDemo(Window):
    """使用库内控件展示按钮组的全部公开能力。"""

    def __init__(self):
        """构建可操作预览和各功能对照。"""
        super().__init__(width=1100, height=860)
        self.setWindowTitle("ButtonGroup 按钮组示例")
        self.set_center(Title("ButtonGroup", level=4))
        self.set_right(ThemeSwitcher())
        self.groups = []
        self._detached = []
        self._counter = 3
        shell = QWidget()
        column = QVBoxLayout(shell)
        column.setContentsMargins(0, 0, 0, 0)
        self.scroll = ScrollShadow(hide_scrollbar=True)
        self.page = QWidget()
        self.content = QVBoxLayout(self.page)
        self.content.setContentsMargins(32, 24, 32, 32)
        self.content.setSpacing(14)
        self.feedback = Caption("点击任意按钮查看反馈；Tab 切换焦点，空格或回车激活。")
        self.feedback.setContentsMargins(24, 10, 24, 10)
        self._build_playground()
        self._build_variants()
        self._build_colors_sizes_radii()
        self._build_states_icons()
        self._build_dynamic()
        self._build_composition()
        self.content.addStretch()
        self.scroll.setWidget(self.page)
        column.addWidget(self.scroll, 1)
        column.addWidget(self.feedback)
        self.set_content(shell)

    def _section(self, title, description=None):
        """添加章节标题和可选说明。

        Args:
            title: 章节名称。
            description: 可选的功能说明。
        """
        self.content.addSpacing(12)
        self.content.addWidget(Title(title, level=3))
        if description:
            self.content.addWidget(Text(description, size="sm", word_wrap=True))

    def _row(self, widgets, *, stretch=False):
        """创建使用 Qt 布局的纯容器行。

        Args:
            widgets: 要排列的库内控件。
            stretch: 是否让控件使用整行可用空间。

        Returns:
            QWidget: 已加入页面的行容器。
        """
        host = QWidget()
        row = QHBoxLayout(host)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(20)
        for widget in widgets:
            row.addWidget(widget, 1 if stretch else 0)
        if not stretch:
            row.addStretch()
        self.content.addWidget(host)
        return host

    def _group(self, texts=None, **options):
        """创建带点击反馈的按钮组。

        Args:
            texts: 文字列表；None 时使用三项默认文字。
            **options: ButtonGroup 构造参数。

        Returns:
            ButtonGroup: 已登记的按钮组。
        """
        buttons = [
            Button(text) for text in (["第一项", "第二项", "第三项"] if texts is None else texts)
        ]
        group = ButtonGroup(buttons, **options)
        self.groups.append(group)
        for button in buttons:
            self._watch(button)
        return group

    def _watch(self, button):
        """将按钮点击连接到固定反馈栏。

        Args:
            button: 要观察的按钮。
        """
        button.clicked.connect(
            lambda: self.feedback.setText(
                f"已点击：{button.text() or button.accessibleName() or '图标按钮'}"
            )
        )

    def _choice(self, name, values, initial, setter):
        """创建复用 Select 的配置选择器。

        Args:
            name: 参数名称。
            values: 可选字符串。
            initial: 初始选中值。
            setter: 接收选中字符串的更新函数。

        Returns:
            Select: 宽度固定的配置选择器。
        """
        select = Select(
            items=[{"key": value, "label": value} for value in values],
            label=name,
            default_selected_keys=[initial],
            disallow_empty_selection=True,
        )
        select.setFixedWidth(190)
        select.selection_changed.connect(lambda key: setter(key) if key is not None else None)
        return select

    def _build_playground(self):
        """构建继承与单项覆盖的实时配置区。"""
        self._section(
            "实时预览：组级默认值与单项覆盖",
            "前两项继承组级配置；“删除”显式指定 danger，改变组级颜色时仍保留自身颜色。",
        )
        self.preview = ButtonGroup(
            [Button("保存"), Button("复制"), Button("删除", color="danger")],
            color="primary",
            variant="bordered",
        )
        self.groups.append(self.preview)
        for button in self.preview.buttons():
            self._watch(button)
        self.content.addWidget(self.preview)
        self._row(
            [
                self._choice(
                    "color",
                    ["default", "primary", "secondary", "success", "warning", "danger"],
                    "primary",
                    self.preview.set_color,
                ),
                self._choice(
                    "variant", list(Button.VALID_VARIANTS), "bordered", self.preview.set_variant
                ),
                self._choice("size", ["sm", "md", "lg", "xl"], "md", self.preview.set_size),
                self._choice(
                    "radius",
                    ["auto", "none", "sm", "md", "lg", "full"],
                    "auto",
                    lambda value: self.preview.set_radius(None if value == "auto" else value),
                ),
            ]
        )
        switches = []
        for title, setter in [
            ("full_width", self.preview.set_full_width),
            ("is_disabled", self.preview.set_is_disabled),
            ("disable_ripple", self.preview.set_disable_ripple),
            ("disable_animation", self.preview.set_disable_animation),
        ]:
            switch = Switch(title, size="sm")
            switch.selected_changed.connect(setter)
            switches.append(switch)
        self._row(switches)
        reset = Button("让“删除”重新继承组级颜色", variant="flat", size="sm")
        reset.clicked.connect(lambda: self.preview.buttons()[-1].reset_group_override("color"))
        self._row([reset])

    def _build_variants(self):
        """展示全部七种变体与接缝状态。"""
        self._section("七种变体", "悬停、按压或用 Tab 聚焦，观察首尾轮廓、相邻描边和语义色阴影。")
        for variant in Button.VALID_VARIANTS:
            label = Caption(variant)
            label.setFixedWidth(90)
            self._row([label, self._group(variant=variant, color="primary")])

    def _build_colors_sizes_radii(self):
        """展示语义色、桌面尺寸与全部圆角档位。"""
        self._section("六种语义色")
        colors = ["default", "primary", "secondary", "success", "warning", "danger"]
        for start in range(0, len(colors), 3):
            self._row(
                [self._group([color, "操作"], color=color) for color in colors[start : start + 3]]
            )
        self._section("四档桌面尺寸")
        for size in ("sm", "md", "lg", "xl"):
            self._row(
                [
                    Caption(size),
                    self._group(["上一项", "当前项", "下一项"], size=size, color="secondary"),
                ]
            )
        mixed = ButtonGroup(
            [Button("单项 sm", size="sm"), Button("继承 md"), Button("单项 xl", size="xl")],
            variant="bordered",
            color="primary",
        )
        self.groups.append(mixed)
        self._row([Caption("单项尺寸覆盖"), mixed])
        self._section("圆角：自动、none、sm、md、lg、full")
        for radius in (None, "none", "sm", "md", "lg", "full"):
            self._row(
                [
                    Caption("auto" if radius is None else radius),
                    self._group(
                        ["起点", "中间", "终点"], radius=radius, color="success", variant="bordered"
                    ),
                ]
            )
        self._section(
            "占满可用宽度", "普通按钮分配剩余空间，末尾图标按钮保留正方形；拉伸窗口可观察变化。"
        )
        icon = Button(icon="heroicons--chevron-down", icon_only=True)
        icon.setAccessibleName("更多操作")
        self._watch(icon)
        group = ButtonGroup(
            [Button("短操作"), Button("一段更长的操作名称"), icon], full_width=True, color="primary"
        )
        self.groups.append(group)
        self.content.addWidget(group)

    def _build_states_icons(self):
        """展示禁用覆盖、图标及动画配置。"""
        self._section(
            "禁用状态",
            "组级 is_disabled 允许单项显式 False 覆盖；原生容器 setEnabled(False) 会整体禁用。",
        )
        disabled = ButtonGroup(
            [Button("继承禁用"), Button("显式启用", is_disabled=False), Button("继承禁用")],
            is_disabled=True,
            color="primary",
        )
        self._watch(disabled.buttons()[1])
        self.groups.append(disabled)
        self._row([disabled])
        self._row(
            [
                self._group(["可操作", "可操作"]),
                ButtonGroup(
                    [Button("可操作"), Button("单项禁用", is_disabled=True)], variant="bordered"
                ),
            ]
        )
        native = self._group(["整体禁用一", "整体禁用二"], color="warning")
        switch = Switch("容器整体禁用")
        switch.selected_changed.connect(lambda disabled: native.setEnabled(not disabled))
        self._row([native, switch])
        self._section("文字图标与纯图标", "图标使用项目内置资源，颜色、尺寸和悬停反馈沿用 Button。")
        icons = [
            ("确认", "heroicons--check-solid"),
            ("复制", "lucide--copy"),
            ("删除", "material-symbols--delete-outline"),
        ]
        for only in (False, True):
            buttons = []
            for title, icon in icons:
                button = Button("" if only else title, icon=icon)
                button.setAccessibleName(title)
                self._watch(button)
                buttons.append(button)
            group = ButtonGroup(buttons, icon_only=only, color="secondary", variant="flat")
            self.groups.append(group)
            self._row([Caption("icon_only=True" if only else "文字 + 图标"), group])
        self._section("动画开关", "三组分别使用默认动画、仅关闭水波纹、关闭全部动画。")
        self._row(
            [
                self._group(["默认动画", "点击查看"], color="primary"),
                self._group(["关闭波纹", "保留缩放"], color="primary", disable_ripple=True),
                self._group(["关闭动画", "立即反馈"], color="primary", disable_animation=True),
            ]
        )

    def _build_dynamic(self):
        """构建插入、移除、重排与跨组移动示例。"""
        self._section(
            "动态成员与独立恢复",
            "移出的按钮显示在“独立按钮”行，恢复自身默认样式；再放回时重新继承。隐藏后可观察可见项的首尾圆角。",
        )
        self.dynamic = self._group(
            ["按钮 1", "按钮 2", "按钮 3"], color="success", variant="bordered", radius="full"
        )
        self.other = self._group([], color="secondary", variant="flat")
        self.content.addWidget(self.dynamic)
        self._row([Caption("另一个组："), self.other])
        detached = QWidget()
        self.detached_layout = QHBoxLayout(detached)
        self.detached_layout.setContentsMargins(0, 0, 0, 0)
        self.detached_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self._row([Caption("独立按钮："), detached])
        operations = [
            ("末尾添加", self._append),
            ("插入到开头", self._prepend),
            ("移出末项", self._take_last),
            ("放回独立按钮", self._put_back),
        ]
        self._operation_row(operations)
        self._operation_row(
            [
                ("反转顺序", self._reverse),
                ("显隐首项", self._toggle_first),
                ("显隐末项", self._toggle_last),
                ("清空并归还", self._clear),
                ("移动到另一组", self._transfer),
            ]
        )

    def _operation_row(self, operations):
        """为动态操作创建库内按钮。

        Args:
            operations: 按钮标题与无参回调的序列。
        """
        buttons = []
        for title, callback in operations:
            button = Button(title, variant="flat", size="sm")
            button.clicked.connect(callback)
            buttons.append(button)
        self._row(buttons)

    def _new_button(self):
        """创建下一项动态演示按钮。

        Returns:
            Button: 带点击反馈的新按钮。
        """
        self._counter += 1
        button = Button(f"按钮 {self._counter}")
        self._watch(button)
        return button

    def _append(self):
        """在演示组末尾添加一项。"""
        if len(self.dynamic.buttons()) < 8:
            self.dynamic.add_button(self._new_button())

    def _prepend(self):
        """在演示组开头插入一项。"""
        if len(self.dynamic.buttons()) < 8:
            self.dynamic.insert_button(0, self._new_button())

    def _park(self, button):
        """将归还的按钮放入独立展示行。

        Args:
            button: 已移出分组的按钮。
        """
        self._detached.append(button)
        self.detached_layout.addWidget(button)
        button.show()
        self.feedback.setText("按钮已移出：恢复独立颜色、完整圆角与尺寸策略。")

    def _take_last(self):
        """移出末项并展示其独立状态。"""
        if self.dynamic.buttons():
            self._park(self.dynamic.remove_button(self.dynamic.buttons()[-1]))

    def _put_back(self):
        """将最近移出的独立按钮重新加入分组。"""
        if self._detached:
            button = self._detached.pop()
            self.detached_layout.removeWidget(button)
            self.dynamic.add_button(button)

    def _reverse(self):
        """使用整体替换接口反转现有按钮。"""
        self.dynamic.set_buttons(reversed(self.dynamic.buttons()))

    def _toggle_first(self):
        """切换首项可见性。"""
        if self.dynamic.buttons():
            button = self.dynamic.buttons()[0]
            button.setVisible(button.isHidden())

    def _toggle_last(self):
        """切换末项可见性。"""
        if self.dynamic.buttons():
            button = self.dynamic.buttons()[-1]
            button.setVisible(button.isHidden())

    def _clear(self):
        """清空演示组并归还全部按钮。"""
        for button in self.dynamic.clear():
            self._park(button)

    def _transfer(self):
        """在两个按钮组之间来回移动末项。"""
        source, target = (
            (self.dynamic, self.other) if self.dynamic.buttons() else (self.other, self.dynamic)
        )
        if source.buttons():
            target.add_button(source.buttons()[-1])

    def _build_composition(self):
        """展示单项、主题、方向和下拉组合。"""
        self._section("单项与空组", "单项四角完整；空组可以通过动态 API 加入按钮。")
        self._row([self._group(["唯一按钮"], radius="full"), self._group([])])
        self._section("布局方向与固定主题")
        rtl = self._group(["第一项", "第二项", "第三项"], color="primary", variant="bordered")
        rtl.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self._row([Caption("RTL"), rtl])
        self._row(
            [
                Caption("light"),
                self._group(["亮色", "固定"], theme="light", variant="faded"),
                Caption("dark"),
                self._group(["暗色", "固定"], theme="dark", variant="faded"),
            ]
        )
        self._section(
            "分裂按钮：复用 Dropdown",
            "主按钮执行操作，箭头打开下拉菜单；按钮组作为 Dropdown 的完整触发区域。",
        )
        primary = Button("发布")
        arrow = Button(icon="heroicons--chevron-down", icon_only=True)
        arrow.setAccessibleName("选择发布方式")
        split = ButtonGroup([primary, arrow], color="primary")
        self.groups.append(split)
        self.publish_menu = Dropdown(
            trigger=split,
            items=[
                {"key": "now", "label": "立即发布"},
                {"key": "draft", "label": "保存草稿"},
                {"key": "review", "label": "提交审核"},
            ],
            placement="bottom-end",
        )
        primary.clicked.connect(lambda: self.feedback.setText("执行主操作：发布"))
        arrow.clicked.connect(self.publish_menu.toggle)
        self.publish_menu.action.connect(
            lambda key: self.feedback.setText(f"已选择发布方式：{key}")
        )
        self._row([self.publish_menu])


def main():
    """初始化库内设施并运行按钮组示例。"""
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    HeroSideUIProvider.setup(app, theme="light")
    window = ButtonGroupDemo()
    window.show()
    raise SystemExit(app.exec())


if __name__ == "__main__":
    main()
