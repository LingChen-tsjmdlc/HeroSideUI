"""演示自动文本菜单、复合组件与局部菜单策略。

运行方式：uv run python examples/context_menu/demo_text.py。
"""

import sys

from PySide6.QtWidgets import QApplication, QHBoxLayout, QVBoxLayout, QWidget

from hero_side_ui import (
    Autocomplete,
    Button,
    Caption,
    CodeBlock,
    CodeEditor,
    ContextMenu,
    ContextMenuProvider,
    HeroSideUIProvider,
    Input,
    Markdown,
    NumberInput,
    ScrollShadow,
    Select,
    Text,
    Textarea,
    ThemeSwitcher,
    Title,
    Window,
)


class TextMenuDemo(Window):
    """使用库内控件展示统一文本右键菜单。"""

    def __init__(self):
        """组装默认接入、编辑状态与策略切换示例。"""
        super().__init__(width=1000, height=840)
        self.setWindowTitle("统一文本右键菜单")
        content = QWidget()
        self.column = QVBoxLayout(content)
        self.column.setContentsMargins(28, 20, 28, 28)
        self.column.setSpacing(12)
        heading = QHBoxLayout()
        heading.addWidget(Title("统一文本右键菜单", level=1))
        heading.addStretch()
        heading.addWidget(ThemeSwitcher())
        self.column.addLayout(heading)
        self.column.addWidget(Caption("在文字或编辑区右键，也可以聚焦后按菜单键或 Shift+F10。"))
        self.column.addWidget(
            Caption("菜单外观可以通过 setup(context_menu_options=...) 统一设置。")
        )
        self._section("Text：选区、富文本与全选")
        self.column.addWidget(Text("先选中这段文字，再右键复制。支持中文、English 和 😀。"))
        self.column.addWidget(
            Text("<b>富文本</b> &amp; <i>强调文字</i>：复制得到纯文本。", rich_text=True)
        )
        self.column.addWidget(Text("selectable=False：此处不显示文本菜单。", selectable=False))

        self._section("Input：编辑、只读、密码与禁用")
        self.column.addWidget(
            Input(label="普通输入", value="尝试选中、复制、粘贴、剪切、删除，再撤销和重做")
        )
        self.column.addWidget(Input(label="只读输入", value="可以复制和全选", is_readonly=True))
        password = Input(label="密码输入", value="password")
        password.line_edit.setEchoMode(password.line_edit.EchoMode.Password)
        self.column.addWidget(password)
        self.column.addWidget(Input(label="禁用输入", value="不会打开编辑菜单", is_disabled=True))

        self._section("Textarea 与 CodeEditor：复用 Qt 编辑动作")
        self.column.addWidget(
            Textarea(
                label="多行文本",
                value="第一行\n第二行：选中后试试剪切和撤销",
                min_rows=3,
                max_rows=4,
            )
        )
        self.column.addWidget(
            CodeEditor("def greet(name):\n    return f'你好，{name} 😀'", min_lines=4)
        )

        self._section("复合组件：无需重复接入")
        self.column.addWidget(NumberInput(label="NumberInput", value=42))
        self.column.addWidget(
            Autocomplete(
                items=[("apple", "苹果"), ("orange", "橙子")],
                label="Autocomplete",
                default_input_value="可以编辑，也可以右键",
            )
        )
        self.column.addWidget(CodeBlock("print('CodeBlock 同样支持右键复制')", language="python"))
        self.column.addWidget(Markdown("**Markdown** 的可选择段落自动使用统一菜单。"))

        self._section("局部策略：自动、禁用与恢复原生")
        self.policy_field = Input(label="通过复合组件设置策略", value="策略只影响这一组输入")
        self.column.addWidget(self.policy_field)
        mode = Select(
            items=[("auto", "自动统一菜单"), ("disabled", "禁用菜单"), ("native", "恢复原生菜单")],
            default_selected_keys={"auto"},
            label="右键菜单策略",
        )
        mode.selection_changed.connect(self._set_policy)
        self.column.addWidget(mode)
        self.column.addWidget(
            Caption("选择“恢复原生菜单”可对照 Qt 原有菜单；其他示例仍使用统一菜单。")
        )

        self._section("显式 ContextMenu.attach() 优先")
        self.custom_field = Input(label="自定义菜单", value="右键显示自定义动作")
        self.column.addWidget(self.custom_field)
        self.custom_menu = ContextMenu(
            target=self.custom_field, items=[("custom", "自定义业务操作")], parent=self
        )
        self.custom_menu.action.connect(self._custom_action)
        self.feedback = Caption("可以解除自定义挂接，观察默认编辑菜单恢复。")
        self.column.addWidget(self.feedback)
        toggle = Button("挂接 / 解除自定义菜单", variant="bordered")
        toggle.clicked.connect(self._toggle_custom)
        self.column.addWidget(toggle)
        self._custom_attached = True

        self._section("动态创建：新控件自动接入")
        add = Button("新增一个 Input", color="primary")
        add.clicked.connect(self._add_input)
        self.column.addWidget(add)
        self.column.addStretch()
        scroll = ScrollShadow(hide_scrollbar=True)
        scroll.setWidget(content)
        self.set_content(scroll)

    def _section(self, title):
        """添加示例分区标题。

        Args:
            title: 分区名称。
        """
        self.column.addWidget(Title(title, level=3))

    def _set_policy(self, policy):
        """更新复合组件及其内部编辑器的策略。

        Args:
            policy: Select 发送的完整选中键。
        """
        if policy is not None:
            ContextMenuProvider.set_policy(self.policy_field, policy)

    def _toggle_custom(self, checked=False):
        """切换显式挂接与自动菜单。

        Args:
            checked: 按钮点击信号附带的状态。
        """
        if self._custom_attached:
            self.custom_menu.detach(self.custom_field)
            self.feedback.setText("已解除挂接，右键恢复默认编辑菜单。")
        else:
            self.custom_menu.attach(self.custom_field)
            self.feedback.setText("已挂接，右键显示自定义业务操作。")
        self._custom_attached = not self._custom_attached

    def _custom_action(self, key):
        """显示业务动作执行结果。

        Args:
            key: 被激活菜单项的键。
        """
        self.feedback.setText(f"已触发：{key}")

    def _add_input(self, checked=False):
        """动态添加无需手动挂接的输入组件。

        Args:
            checked: 按钮点击信号附带的状态。
        """
        self.column.insertWidget(self.column.count() - 1, Input(value="动态创建后即可使用右键菜单"))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    HeroSideUIProvider.setup(
        app,
        context_menu=True,
        context_menu_options={"size": "sm", "radius": "lg", "shadow": "lg", "max_width": 320},
    )
    demo = TextMenuDemo()
    demo.show()
    sys.exit(app.exec())
