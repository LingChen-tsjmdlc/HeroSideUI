"""展示文件导航、级联勾选、受控大纲和本机目录浏览。"""

import os
import stat
import sys
from concurrent.futures import Future
from functools import partial
from pathlib import Path
from threading import Thread
from time import monotonic

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from hero_side_ui import (
    Button,
    Caption,
    Chip,
    ContextMenu,
    HeroSideUIProvider,
    Input,
    Select,
    Spinner,
    Switch,
    Tabs,
    Text,
    ThemeSwitcher,
    Title,
    Tree,
    TreeItem,
    Window,
)
from hero_side_ui.components.listbox import Listbox


def _read_directory(path: Path) -> tuple[TreeItem, ...]:
    """读取当前目录的直接子项，把文件夹排在文件之前。

    Args:
        path: 要读取的绝对目录路径。

    Returns:
        带路径数据的节点，目录保留可展开状态，下一层由浏览页按需读取。

    Raises:
        OSError: 目录不存在、无法读取或不是文件夹。
    """
    nodes = []
    with os.scandir(path) as entries:
        for entry in entries:
            try:
                folder = entry.is_dir(follow_symlinks=False)
                # Windows 的目录联接也可能指回祖先，浏览时和符号链接一样作为叶子显示。
                if folder and os.name == "nt":
                    tag = entry.stat(follow_symlinks=False).st_reparse_tag
                    folder = tag != stat.IO_REPARSE_TAG_MOUNT_POINT
            except OSError:
                folder = False
            entry_path = Path(entry.path)
            nodes.append(TreeItem(entry.name, str(entry_path), data=entry_path, is_branch=folder))
    return tuple(
        sorted(nodes, key=lambda node: (not node.is_branch, node.title.casefold(), node.title))
    )


def _read_entered_directory(value: str, current: Path | None):
    """在线程中解析输入路径并读取直接子项。"""
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = (current or Path.home()) / path
    path = path.resolve(strict=True)
    return path, _read_directory(path)


def _run_read(read, future):
    """把读取结果写入 Future，线程不接触 Qt 控件。"""
    try:
        result = read()
    except Exception as error:
        future.set_exception(error)
    else:
        future.set_result(result)


class _DirectoryBrowser(QWidget):
    """使用真实目录数据演示 Tree 的受控展开和动态节点。"""

    def __init__(self):
        """装配路径输入、目录树及选中路径反馈。"""
        super().__init__()
        self.directory = None
        self._pending_reads = {}
        self._loaded_folders = set()
        self._requested_folders = set()
        self._read_timer = QTimer(self)
        self._read_timer.setInterval(25)
        self._read_timer.timeout.connect(self._collect_reads)
        self.path_input = Input(label="目录路径", value="~")
        self.path_input.returned.connect(self._open_entered_path)
        open_path = Button("打开目录", color="primary")
        open_path.clicked.connect(self._open_entered_path)
        self.open_selected = Button("浏览所选文件夹", variant="bordered")
        self.open_selected.setDisabled(True)
        self.open_selected.clicked.connect(self._open_selected_folder)
        self.loading = Spinner(size="sm", color="primary")
        self.loading.setAccessibleName("正在读取目录")
        policy = self.loading.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.loading.setSizePolicy(policy)
        self.loading.hide()

        controls = QHBoxLayout()
        controls.addWidget(self.path_input, 1)
        controls.addWidget(open_path)
        controls.addWidget(self.open_selected)
        controls.addWidget(self.loading)
        self.tree = Tree(
            color="primary", expanded_keys=set(), empty_content="这个目录没有文件或文件夹"
        )
        self.tree.expanded_changed.connect(self._update_expanded)
        self.tree.selection_changed.connect(self._show_selected_path)
        self.status = Text("", size="sm", selectable=True, word_wrap=True)

        column = QVBoxLayout(self)
        column.setContentsMargins(0, 12, 0, 0)
        column.setSpacing(14)
        column.addLayout(controls)
        column.addWidget(self.tree, 1)
        column.addWidget(self.status)

    def showEvent(self, event):
        """首次显示目录页时才读取默认的用户目录。

        Args:
            event: Qt 显示事件。
        """
        super().showEvent(event)
        if self.directory is None and None not in self._pending_reads:
            self._open_entered_path()

    def _open_entered_path(self):
        """提交路径读取，新的根目录请求取代此前的读取结果。"""
        self._pending_reads.clear()
        self.loading.hide()
        value = self.path_input.text().strip()
        if not value:
            self._show_path_error("请输入目录路径")
            return
        self._start_read(
            None,
            partial(_read_entered_directory, value, self.directory),
            partial(self._apply_entered_directory, value),
        )

    def _start_read(self, key, read, apply):
        """将目录读取加入队列，定时在界面线程上应用结果。"""
        future = Future()
        self._pending_reads[key] = future, apply, monotonic(), read
        if not self._read_timer.isActive():
            self._read_timer.start()

    def _start_queued_reads(self):
        """限制批量展开的并行读取数量，避免同时创建过多线程。"""
        active = sum(future.running() for future, _, _, _ in self._pending_reads.values())
        for future, _, _, read in self._pending_reads.values():
            if active >= 4:
                break
            if not future.done() and not future.running() and future.set_running_or_notify_cancel():
                # 磁盘或网络读取可能阻塞，关闭窗口时不等待后台线程。
                Thread(target=_run_read, args=(read, future), daemon=True).start()
                active += 1

    def _collect_reads(self):
        """应用已完成的读取，延迟显示 Spinner，避免快速读取时闪烁。"""
        for key, request in tuple(self._pending_reads.items()):
            future, apply, _, _ = request
            if self._pending_reads.get(key) is request and future.done():
                del self._pending_reads[key]
                apply(future)
        if not self._pending_reads:
            self._read_timer.stop()
        else:
            self._start_queued_reads()
        now = monotonic()
        self.loading.setVisible(
            any(now - started >= 0.15 for _, _, started, _ in self._pending_reads.values())
        )

    def _apply_entered_directory(self, value, future):
        """读取成功后替换根节点，读取失败时保留当前目录。"""
        try:
            path, items = future.result()
        except FileNotFoundError:
            self._show_path_error("目录不存在")
            return
        except NotADirectoryError:
            self._show_path_error("请输入文件夹路径")
            return
        except PermissionError:
            self._show_path_error("没有权限读取这个目录")
            return
        except (OSError, ValueError, RuntimeError):
            self._show_path_error("无法读取这个目录")
            return

        self._pending_reads.clear()
        self._loaded_folders.clear()
        self._requested_folders.clear()
        self.directory = path
        self.path_input.set_is_invalid(False)
        self.path_input.set_value("~" if value == "~" else str(path))
        self.tree.set_expanded_keys(())
        self.tree.set_selected_keys(())
        self.tree.set_items(items)
        self._show_selected_path(set())

    def _show_path_error(self, message: str):
        """给出输入错误反馈，保留当前浏览的目录。

        Args:
            message: 根据路径读取失败原因给出的提示。
        """
        self.path_input.set_is_invalid(True)
        self.status.setText(message)

    def _update_expanded(self, keys: set[str]):
        """打开已有内容，尚未读取的分支在后台加载后展开。

        Args:
            keys: Tree 请求的新展开键集合。
        """
        if not keys:
            self._requested_folders.clear()
            for key, (future, _, _, _) in tuple(self._pending_reads.items()):
                if key is not None and not future.running():
                    del self._pending_reads[key]
        ready = set(keys)
        for key in keys - self.tree.expanded_keys():
            node = self.tree.item_by_key(key)
            if key in self._loaded_folders:
                continue
            ready.discard(key)
            self._requested_folders.add(key)
            if key not in self._pending_reads:
                self._start_read(
                    key, partial(_read_directory, node.data), partial(self._apply_children, key)
                )
        self.tree.set_expanded_keys(ready, animate=True)

    def _apply_children(self, key, future):
        """更新分支数据，仅在父级仍然展开时显示新子项。"""
        try:
            children = future.result()
        except OSError:
            children = (TreeItem("无法读取这个文件夹", f"status:{key}", is_disabled=True),)
        if children:
            self.tree.update_item(key, children=children)
        self._loaded_folders.add(key)
        if key in self._requested_folders and key in self.tree.visible_keys():
            self.tree.set_item_expanded(key, True)
        self._requested_folders.discard(key)

    def _show_selected_path(self, keys: set[str]):
        """显示单选节点的路径，并按所选类型启用文件夹浏览操作。

        Args:
            keys: Tree 当前选中的键。
        """
        node = self.tree.item_by_key(next(iter(keys), None))
        self.open_selected.setEnabled(bool(node and node.is_branch))
        self.status.setText(str(node.data if node else self.directory))

    def _open_selected_folder(self):
        """将当前选中的文件夹填写到输入框并浏览该目录。"""
        node = self.tree.item_by_key(next(iter(self.tree.selected_keys()), None))
        if node and node.is_branch:
            self.path_input.set_value(str(node.data))
            self._open_entered_path()


class TreeDemo(Window):
    """在文件树样例旁提供真实目录浏览页。"""

    def __init__(self):
        """构建可操作示例和状态反馈区。"""
        super().__init__(width=960, height=780)
        self.setWindowTitle("Tree 树形控件")
        self._next_file = 1
        self._menu_key = None
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(24, 16, 24, 20)
        layout.setSpacing(14)
        header = QHBoxLayout()
        header.addWidget(Title("Tree 树形控件", level=1))
        header.addStretch()
        header.addWidget(ThemeSwitcher())
        layout.addLayout(header)
        samples = QWidget()
        column = QVBoxLayout(samples)
        column.setContentsMargins(0, 12, 0, 0)
        column.setSpacing(14)
        column.addWidget(Title("文件树", level=3))
        column.addWidget(
            Caption(
                "方向键导航，Shift 连选，Ctrl/Cmd+A 全选，空格切换勾选。右键或 Shift+F10 打开菜单。"
            )
        )
        self.files = Tree(
            self._file_items(),
            selection_mode="multiple",
            selection_behavior="replace",
            default_expanded_keys={"project", "src"},
            default_selected_keys={"main.py"},
            show_checkboxes=True,
            check_behavior="cascade",
            default_checked_keys={"settings.py"},
            color="primary",
        )
        column.addLayout(self._appearance_controls())
        column.addWidget(self.files, 1)
        self.feedback = Text("选中：main.py", size="sm", selectable=True, word_wrap=True)
        column.addLayout(self._file_operations())
        column.addWidget(self.feedback)
        self.files.selection_changed.connect(self._report_selected)
        self.files.checked_changed.connect(self._report_checked)
        self.files.action.connect(self._open_file)
        self.menu = ContextMenu(
            items=[("copy", "复制路径"), ("branch", "展开或收起分支"), ("remove", "移除节点")],
            parent=self.files,
        )
        self.files.context_menu_requested.connect(self._show_file_menu)
        self.menu.action.connect(self._file_action)
        self.outline = Tree(
            [
                {
                    "key": "chapter",
                    "title": "第一章",
                    "children": [
                        {"key": "scope", "title": "范围"},
                        {"key": "examples", "title": "示例"},
                    ],
                },
                TreeItem("附录", "appendix", is_selectable=False),
            ],
            expanded_keys={"chapter"},
            selected_keys={"scope"},
            checked_keys={"chapter"},
            show_checkboxes=True,
            color="secondary",
            variant="bordered",
        )
        self.outline.expanded_changed.connect(
            lambda keys: self.outline.set_expanded_keys(keys, animate=True)
        )
        self.outline.selection_changed.connect(self.outline.set_selected_keys)
        self.outline.checked_changed.connect(self.outline.set_checked_keys)
        examples = QGridLayout()
        examples.setHorizontalSpacing(24)
        examples.addWidget(Title("受控大纲与独立勾选", level=3), 0, 0)
        examples.addWidget(Title("空态", level=3), 0, 1)
        examples.addWidget(self.outline, 1, 0)
        examples.addWidget(Tree([], empty_content="这个目录还没有文件"), 1, 1)
        examples.setColumnStretch(0, 2)
        examples.setColumnStretch(1, 1)
        column.addLayout(examples)
        self.tabs = Tabs(variant="underlined", color="primary", full_width=True)
        self.tabs.add_tab("组件示例", samples, key="examples")
        self.directory_browser = _DirectoryBrowser()
        self.tabs.add_tab("本机目录", self.directory_browser, key="directory")
        layout.addWidget(self.tabs, 1)
        self.set_content(panel)

    @staticmethod
    def _file_items():
        """生成带多层文件、说明、图标和自定义槽的样例。"""
        return [
            TreeItem(
                "project",
                "project",
                description="项目根目录",
                icon="fluent--square-multiple-24-regular",
                data="project",
                children=(
                    TreeItem(
                        "src",
                        "src",
                        data="project/src",
                        children=(
                            TreeItem(
                                "main.py",
                                "main.py",
                                description="应用入口",
                                data="project/src/main.py",
                                icon="heroicons--information-circle-solid",
                                end_content=lambda: Chip(
                                    "入口", size="sm", color="primary", variant="flat"
                                ),
                            ),
                            TreeItem("settings.py", "settings.py", data="project/src/settings.py"),
                            TreeItem(
                                "widgets",
                                "widgets",
                                children=tuple(
                                    TreeItem(
                                        f"widget_{n:02}.py",
                                        f"widget-{n}",
                                        data=f"project/src/widgets/widget_{n:02}.py",
                                    )
                                    for n in range(20)
                                ),
                            ),
                        ),
                    ),
                    TreeItem(
                        "README.md",
                        "readme",
                        data="project/README.md",
                        start_content=lambda: Chip("MD", size="sm", variant="flat"),
                    ),
                    TreeItem(".git", "git", description="禁用节点", is_disabled=True),
                ),
            )
        ]

    def _appearance_controls(self):
        """创建外观选择器、滚动阴影与动画开关。"""
        controls = QHBoxLayout()
        for name, label, values, initial in (
            ("variant", "变体", Listbox.VALID_VARIANTS, "faded"),
            ("color", "语义色", Listbox.VALID_COLORS, "primary"),
            ("size", "尺寸", Listbox.VALID_SIZES, "md"),
            ("radius", "圆角", ("auto", "none", "sm", "md", "lg", "full"), "auto"),
        ):
            select = Select(
                [(value, value) for value in values],
                label=label,
                default_selected_keys={initial},
            )
            select.selection_changed.connect(
                lambda key, field=name: self._set_appearance(field, key)
            )
            controls.addWidget(select)
        shadow = Switch("滚动阴影", size="sm")
        shadow.selected_changed.connect(self.files.set_show_scroll_shadow)
        controls.addWidget(shadow)
        animation = Switch("动画", is_selected=True, size="sm")
        animation.selected_changed.connect(
            lambda enabled: self.files.set_appearance(disable_animation=not enabled)
        )
        controls.addWidget(animation)
        return controls

    def _set_appearance(self, name, key):
        """应用选择器返回的完整选项键。"""
        if key is not None:
            self.files.set_appearance(**{name: None if name == "radius" and key == "auto" else key})

    def _file_operations(self):
        """组合展开、收起、添加和按键定位操作。"""
        controls = QHBoxLayout()
        for label, action in (
            ("全部展开", self.files.expand_all),
            ("全部收起", self.files.collapse_all),
            ("添加文件", self._add_file),
        ):
            button = Button(label, variant="bordered")
            button.clicked.connect(action)
            controls.addWidget(button)
        self.lookup = Input(value="widget-19", label="节点键")
        target = Button("定位节点", color="primary")
        target.clicked.connect(self._locate)
        self.custom_menu_switch = Switch("自定义菜单", size="sm")
        self.custom_menu_switch.selected_changed.connect(self._set_custom_menu)
        controls.addWidget(self.custom_menu_switch)
        controls.addWidget(self.lookup, 1)
        controls.addWidget(target)
        return controls

    def _add_file(self):
        """创建新文件并滚动到对应行。"""
        key = f"draft-{self._next_file}.txt"
        self._next_file += 1
        self.files.add_item(TreeItem(key, key, data=f"project/src/{key}"), parent_key="src")
        self.files.focus_item(key)
        self.feedback.setText(f"已添加 {key}")

    def _locate(self):
        """展开整棵树，滚动完成后聚焦目标。"""
        key = self.lookup.text().strip()
        found = self.files.locate_item(key)
        self.feedback.setText(f"目标：{key}" if found else f"无法定位 {key}")

    def _report_selected(self, keys):
        """显示当前选中键。"""
        self.feedback.setText("选中：" + ("、".join(sorted(keys)) or "无"))

    def _report_checked(self, keys):
        """显示完整勾选和半选的节点。"""
        mixed = self.files.indeterminate_keys()
        self.feedback.setText(f"勾选 {len(keys)} 项，半选 {len(mixed)} 项")

    def _open_file(self, key):
        """显示双击或回车激活的文件。"""
        self.feedback.setText(f"打开 {key}")

    def _set_custom_menu(self, enabled: bool):
        """在内置节点菜单与示例业务菜单之间切换。

        Args:
            enabled: 是否改用复制路径与移除节点的自定义菜单。
        """
        self.files.set_context_menu_enabled(not enabled)
        if not enabled:
            self.menu.close()

    def _show_file_menu(self, key, position):
        """由现有 ContextMenu 展示当前节点的业务操作。"""
        if not self.custom_menu_switch.isChecked():
            return
        self._menu_key = key
        node = self.files.item_by_key(key)
        disabled = set()
        if not (node.children or node.is_branch or node.empty_item is not None):
            disabled.add("branch")
        if key in {"project", "src"}:
            disabled.add("remove")
        self.menu.set_disabled_keys(disabled)
        self.menu.popup(position, source=self.files)

    def _file_action(self, action):
        """执行复制路径、展开或移除。"""
        key = self._menu_key
        node = self.files.item_by_key(key)
        if node is None:
            return
        if action == "copy":
            path = node.data or node.key
            QApplication.clipboard().setText(path)
            self.feedback.setText(f"已复制 {path}")
        elif action == "branch":
            self.files.set_item_expanded(key, key not in self.files.expanded_keys())
        elif action == "remove":
            self.files.remove_item(key)
            self.feedback.setText(f"已移除 {key}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    HeroSideUIProvider.setup(app)
    demo = TreeDemo()
    demo.show()
    sys.exit(app.exec())
