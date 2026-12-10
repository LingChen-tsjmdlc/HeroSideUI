"""演示窗口标题栏、独立布局和 macOS 系统菜单。"""

import argparse
import sys
from pathlib import Path

from PySide6.QtGui import QColor, QKeySequence, QPalette, QShortcut
from PySide6.QtWidgets import QApplication, QFileDialog, QPlainTextEdit, QVBoxLayout, QWidget

from hero_side_ui import (
    Caption,
    HeroSideUIProvider,
    MenuBar,
    MenuBarGroup,
    ThemeProvider,
    Window,
)
from hero_side_ui.themes.theme_values import get_content_background, get_foreground


class MenuBarDemo(Window):
    """将菜单连接到一个可打开和保存文件的编辑器。"""

    def __init__(self, *, system="auto", theme="auto", in_content=False):
        """组装菜单栏和编辑区。

        Args:
            system: Window 标题栏风格。
            theme: 演示配色模式。
            in_content: 是否把 MenuBar 放进内容布局。
        """
        super().__init__(system=system, theme=theme, width=760, height=460)
        self._path = None
        self.setWindowTitle("MenuBar 文本编辑器")
        self._editor = QPlainTextEdit()
        self._editor.setPlainText(
            "选中这段文字，再用「编辑」菜单复制。\n「视图」可以切换自动换行。"
        )
        if theme == "auto":
            provider = ThemeProvider.instance()
            provider.theme_changed.connect(self._apply_editor_theme)
            self._apply_editor_theme(provider.current_theme)
        else:
            self._apply_editor_theme(theme)
        self._status = Caption("", theme=theme)
        self.bar = MenuBar(
            [
                MenuBarGroup(
                    "file",
                    "文件",
                    [
                        ("new", "新建"),
                        {"key": "open", "content": "打开…", "shortcut": "Ctrl+O"},
                        {"key": "save", "content": "保存", "shortcut": "Ctrl+S"},
                    ],
                    access_key="F",
                ),
                MenuBarGroup(
                    "edit",
                    "编辑",
                    [
                        {
                            "key": "undo",
                            "content": "撤销",
                            "shortcut": "Ctrl+Z",
                            "show_divider": True,
                        },
                        {"key": "copy", "content": "复制", "shortcut": "Ctrl+C"},
                        {"key": "select", "content": "选择", "children": [("all", "全选")]},
                    ],
                    access_key="E",
                ),
                MenuBarGroup(
                    "view",
                    "视图",
                    [("wrap", "自动换行"), ("window_title", "显示窗口标题")],
                    access_key="V",
                ),
                MenuBarGroup("help", "帮助", [("about", "关于本示例")], access_key="H"),
            ],
            theme=theme,
        )
        self.bar.action.connect(self._dispatch)
        edit = self.bar.menu("edit")
        edit.about_to_show.connect(self._update_edit_actions)
        self._editor.undoAvailable.connect(self._update_edit_actions)
        self._editor.copyAvailable.connect(self._update_edit_actions)
        view = self.bar.menu("view")
        view.set_selection_mode("multiple")
        view.set_selected_keys({"wrap", "window_title"})
        view.selection_changed.connect(self._apply_view_options)
        QShortcut(QKeySequence.StandardKey.Open, self, activated=self._open_file)
        QShortcut(QKeySequence.StandardKey.Save, self, activated=self._save_file)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(16, 12, 16, 12)
        if in_content:
            layout.addWidget(self.bar)
        else:
            self.set_menu_bar(self.bar)
        layout.addWidget(self._editor, 1)
        layout.addWidget(self._status)
        self.set_content(content)
        self._editor.setFocus()

    def _apply_editor_theme(self, theme):
        """同步 Qt 编辑区和当前主题的内容面配色。

        Args:
            theme: 当前实际生效的 light 或 dark 主题。
        """
        palette = self._editor.palette()
        palette.setColor(QPalette.ColorRole.Base, QColor(get_content_background(theme)))
        palette.setColor(QPalette.ColorRole.Text, QColor(get_foreground(theme)))
        self._editor.setPalette(palette)

    def _dispatch(self, group, key):
        """执行菜单命令并更新状态。

        Args:
            group: 命令所属分类。
            key: 已触发的命令键。
        """
        handlers = {
            ("file", "new"): self._new_document,
            ("file", "open"): self._open_file,
            ("file", "save"): self._save_file,
            ("edit", "undo"): self._editor.undo,
            ("edit", "copy"): self._editor.copy,
            ("edit", "all"): self._editor.selectAll,
        }
        if (group, key) in handlers:
            handlers[group, key]()
        elif key == "about":
            self._status.setText("MenuBar 文本编辑器示例")

    def _update_edit_actions(self):
        """按编辑器的实时状态设置撤销和复制操作。"""
        disabled = set()
        if not self._editor.document().isUndoAvailable():
            disabled.add("undo")
        if not self._editor.textCursor().hasSelection():
            disabled.add("copy")
        self.bar.menu("edit").set_disabled_keys(disabled)

    def _apply_view_options(self, keys):
        """同步自动换行和窗口标题的显示状态。

        Args:
            keys: 视图菜单中当前已勾选的命令键。
        """
        mode = QPlainTextEdit.LineWrapMode
        self._editor.setLineWrapMode(mode.WidgetWidth if "wrap" in keys else mode.NoWrap)
        self.set_title_text_visible("window_title" in keys)

    def _new_document(self):
        """清空编辑器并开始一份未保存的文档。"""
        self._path = None
        self._editor.clear()
        self._status.setText("新建文档")

    def _open_file(self):
        """选择并读取一个 UTF-8 文本文件。"""
        name, _ = QFileDialog.getOpenFileName(
            self, "打开文本文件", filter="文本 (*.txt *.md);;所有文件 (*)"
        )
        if name:
            try:
                path = Path(name)
                self._editor.setPlainText(path.read_text(encoding="utf-8"))
                self._path = path
                self._status.setText(f"已打开 {path.name}")
            except (OSError, UnicodeError) as error:
                self._status.setText(str(error))

    def _save_file(self):
        """将编辑区内容写入当前路径或新选定的文件。"""
        path = self._path
        if path is None:
            name, _ = QFileDialog.getSaveFileName(self, "保存文本文件", filter="文本 (*.txt)")
            if not name:
                return
            path = Path(name)
        try:
            path.write_text(self._editor.toPlainText(), encoding="utf-8")
            self._path = path
            self._status.setText(f"已保存 {path.name}")
        except OSError as error:
            self._status.setText(str(error))


def main():
    """启动示例。

    Returns:
        Qt 事件循环退出码。
    """
    parser = argparse.ArgumentParser(description="演示 HeroSideUI 菜单栏")
    parser.add_argument("--system", choices=("auto", "windows", "linux", "mac"), default="auto")
    parser.add_argument("--theme", choices=("auto", "light", "dark"), default="auto")
    parser.add_argument("--content", action="store_true")
    options = parser.parse_args()
    app = QApplication([])
    HeroSideUIProvider.setup(app)
    window = MenuBarDemo(system=options.system, theme=options.theme, in_content=options.content)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
