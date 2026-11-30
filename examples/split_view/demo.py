"""用文件工作台演示左右分割、上下分割和嵌套布局。"""

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QApplication, QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget

from hero_side_ui import (
    Button,
    Card,
    CardBody,
    CardHeader,
    CodeEditor,
    HeroSideUIProvider,
    Markdown,
    ScrollShadow,
    SplitView,
    Switch,
    Text,
    ThemeProvider,
    ThemeSwitcher,
    Title,
    Tree,
    TreeItem,
    Window,
)

_README = """## 快速开始

在文件树中打开 `main.py` 可以查看入口文件。

```bash
uv run python main.py
```

运行后会在终端打印一条欢迎语。
"""

_MAIN = '''def greet(name: str) -> str:
    """生成工作台的欢迎语。"""
    return f"你好，{name}！"


if __name__ == "__main__":
    print(greet("HeroSideUI"))
'''

_WORKSPACE_SIZES = (240, 680)
_DOCUMENT_SIZES = (260, 260)


class _WorkspaceBody(CardBody):
    """让面板里的滚动控件自行测量视口内容。"""

    def resizeEvent(self, event: QResizeEvent) -> None:
        """拖动时保留 Qt 布局，避免逐帧重测滚动视口里的所有文本。"""
        QWidget.resizeEvent(self, event)


class SplitViewDemo(Window):
    """用现有文件树、代码编辑器和 Markdown 渲染器组成工作台。"""

    def __init__(self) -> None:
        """装配工作台，默认显示 README 的源码和预览。"""
        super().__init__(width=960, height=700, min_width=580, min_height=490)
        self.setWindowTitle("SplitView 分割面板")

        self.files = Tree(
            [
                TreeItem(
                    "示例项目",
                    "project",
                    is_selectable=False,
                    children=(
                        TreeItem("README.md", "readme", data=("markdown", _README)),
                        TreeItem("main.py", "main", data=("python", _MAIN)),
                    ),
                )
            ],
            default_expanded_keys={"project"},
            default_selected_keys={"readme"},
            disallow_empty_selection=True,
            color="primary",
        )
        self.editor = CodeEditor(_README, language="markdown", min_lines=4)
        self.editor.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.editor.set_read_only(True)
        self.preview = Markdown(_README)
        self.source_name = Text("README.md", weight="medium", selectable=False)

        self.sidebar = self._panel(Text("文件", weight="medium", selectable=False), self.files)
        self.sidebar.setMinimumWidth(146)
        self.source_panel = self._panel(self.source_name, self.editor)
        preview_scroll = ScrollShadow(is_enabled=False)
        preview_scroll.layout().setAlignment(Qt.AlignmentFlag.AlignTop)
        preview_scroll.layout().addWidget(self.preview)
        self.preview_panel = self._panel(
            Text("预览", weight="medium", selectable=False), preview_scroll
        )
        self._stretch_panels()
        ThemeProvider.instance().theme_changed.connect(self._stretch_panels)
        self.document = SplitView(
            [self.source_panel, self.preview_panel],
            orientation="vertical",
            initial_sizes=_DOCUMENT_SIZES,
        )
        self.workspace = SplitView([self.sidebar, self.document], initial_sizes=_WORKSPACE_SIZES)
        self.files.selection_changed.connect(self._show_file)

        self.live_resize = Switch("实时调整", is_selected=True, size="sm")
        self.live_resize.selected_changed.connect(self.workspace.setOpaqueResize)
        self.live_resize.selected_changed.connect(self.document.setOpaqueResize)
        self.allow_collapse = Switch("允许折叠目录", size="sm")
        self.allow_collapse.selected_changed.connect(self._set_sidebar_collapsible)
        self.reset_sizes = Button("重置布局", variant="bordered", size="sm")
        self.reset_sizes.clicked.connect(self._reset_layout)
        self.theme_switcher = ThemeSwitcher(size="sm")

        toolbar = QHBoxLayout()
        toolbar.setSpacing(14)
        toolbar.addWidget(Title("文件工作台", level=2, selectable=False), 1)
        toolbar.addWidget(self.live_resize)
        toolbar.addWidget(self.allow_collapse)
        toolbar.addWidget(self.reset_sizes)
        toolbar.addWidget(self.theme_switcher)

        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(20, 16, 20, 14)
        column.setSpacing(10)
        column.addLayout(toolbar)
        column.addWidget(self.workspace, 1)
        column.addWidget(
            Text(
                "点击分隔线后用方向键微调。拖动交点可同时调整宽度和高度。",
                size="sm",
                transparency=0.7,
                selectable=False,
            )
        )
        self.set_content(page)

    @staticmethod
    def _panel(label: Text, content: QWidget) -> Card:
        """用库内卡片组成带标题的工作区面板。

        Args:
            label: 显示面板名称的文本。
            content: 填满剩余空间的面板内容。

        Returns:
            可加入 SplitView 的卡片。
        """
        panel = Card(shadow="none", radius="md")
        header = CardHeader()
        header.layout().addWidget(label)
        body = _WorkspaceBody()
        body.layout().addWidget(content, 1)
        panel.add_header(header)
        panel.add_body(body)
        return panel

    def _show_file(self, keys: set[str]) -> None:
        """切换源码，Markdown 文件同时显示渲染预览。

        Args:
            keys: 当前选中的 Tree 节点键。
        """
        if not keys:
            return
        node = self.files.item_by_key(next(iter(keys)))
        if node.data is None:
            return
        language, text = node.data
        self.source_name.setText(node.title)
        self.editor.set_language(language)
        self.editor.set_text(text)
        markdown = language == "markdown"
        if markdown:
            self.preview.set_markdown(text)
        self.preview_panel.setVisible(markdown)

    def _stretch_panels(self) -> None:
        """卡片刷新主题后恢复可拖动面板的拉伸策略。"""
        for panel in (self.sidebar, self.source_panel, self.preview_panel):
            panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def _set_sidebar_collapsible(self, enabled: bool) -> None:
        """设置目录面板的折叠配置，禁用时恢复已折叠的目录。"""
        self.workspace.setCollapsible(0, enabled)
        if not enabled and self.workspace.sizes()[0] == 0:
            self.workspace.setSizes(_WORKSPACE_SIZES)

    def _reset_layout(self) -> None:
        """恢复两个方向的初始尺寸分配。"""
        self.workspace.setSizes(_WORKSPACE_SIZES)
        self.document.setSizes(_DOCUMENT_SIZES)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    HeroSideUIProvider.setup(app)
    demo = SplitViewDemo()
    demo.show()
    sys.exit(app.exec())
