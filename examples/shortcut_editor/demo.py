"""演示在设置页录制、校验和应用窗口快捷键。"""

from __future__ import annotations

import json
import sys
from collections import deque
from functools import partial

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QApplication, QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from hero_side_ui import (
    Button,
    ContextMenu,
    ContextMenuItem,
    HeroSideUIProvider,
    ScrollShadow,
    Select,
    ShortcutBinding,
    ShortcutEditor,
    Switch,
    Tabs,
    Text,
    Textarea,
    ThemeSwitcher,
    Title,
    Window,
)

_DEFAULTS = {
    "open": ("打开文件", "Ctrl+O"),
    "save": ("保存", "Ctrl+S"),
    "comment": ("注释行", "Ctrl+K, Ctrl+C"),
    "help": ("帮助", "F1"),
}
_RESERVED = ShortcutBinding("reserved-quit", "应用保留的退出键", "Ctrl+Q")
_PROBE_BINDINGS = (
    ShortcutBinding("probe", "当前命令", "F4"),
    ShortcutBinding("save", "保存", "Ctrl+S"),
    ShortcutBinding("comment", "注释行", "Ctrl+K, Ctrl+C"),
)


def _page() -> ScrollShadow:
    """创建与窗口同色的可滚动页面。"""
    page = ScrollShadow(is_enabled=False)
    page.layout().setContentsMargins(18, 16, 18, 20)
    page.layout().setSpacing(12)
    return page


def _constructor_page() -> ScrollShadow:
    """展示构造参数对外观、初始值和录制限制的影响。"""
    page = _page()
    groups = (
        (
            "尺寸与键帽",
            3,
            (
                dict(label="sm（文字）", size="sm"),
                dict(label="md（图标）", key_display="icon"),
                dict(label="lg（文字）", size="lg"),
            ),
        ),
        (
            "圆角、阴影与主题",
            3,
            (
                dict(label="跟随主题", radius="none", shadow="none", theme="auto"),
                dict(label="固定亮色", radius="sm", shadow="sm", theme="light"),
                dict(label="固定暗色", radius="lg", shadow="md", theme="dark"),
            ),
        ),
        (
            "宽度与滚轮",
            2,
            (
                dict(
                    label="首选 180，范围 145–200",
                    value="Ctrl+Alt+Shift+A, Ctrl+B",
                    width=180,
                    min_width=145,
                    max_width=200,
                    description="鼠标放到键帽上滚动，可以查看被隐藏的后半段。",
                ),
                dict(
                    label="固定 176",
                    value="Ctrl+Shift+P, Ctrl+B",
                    width=None,
                    min_width=176,
                    max_width=176,
                    description="最小和最大宽度相同。",
                ),
            ),
        ),
        (
            "初始值和录制选项",
            2,
            (
                dict(
                    label="未绑定",
                    value=None,
                    default_value="",
                    description="默认值配置为空，可通过 restore_default() 载入。",
                ),
                dict(
                    label="QKeySequence 初始值",
                    value=QKeySequence("F3"),
                    allow_clear=False,
                    description="隐藏清空按钮。录制后直接确认，仍可取消绑定。",
                ),
                dict(
                    label="必须绑定，默认替换",
                    value="F6",
                    allow_empty=False,
                    max_sequence_length=1,
                    default_value="F6",
                    description="留空时不能保存。试录 F7 再录 F8，只保留 F8。",
                ),
                dict(
                    label="追加录制，最多两段",
                    value="Ctrl+K, Ctrl+C",
                    allow_multi_step=True,
                    max_sequence_length=2,
                    description="试录 F7 再录 F8，两段都会保留。",
                ),
                dict(label="只读", value="F1", is_readonly=True),
                dict(label="禁用", value="F2", is_disabled=True),
            ),
        ),
    )
    for name, columns, examples in groups:
        page.add_widget(Title(name, level=3))
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(12)
        for index, options in enumerate(examples):
            params = {"value": "Ctrl+Shift+A", "parent": page.content()} | options
            position = index // columns, index % columns
            if "theme" in params:
                cell = QVBoxLayout()
                cell.setSpacing(6)
                cell.addWidget(Text(params.pop("label"), weight="medium", selectable=False))
                cell.addWidget(ShortcutEditor(**params))
                cell.addStretch()
                grid.addLayout(cell, *position)
            else:
                grid.addWidget(ShortcutEditor(**params), *position, Qt.AlignmentFlag.AlignTop)
        for column in range(columns):
            grid.setColumnStretch(column, 1)
        page.layout().addLayout(grid)
    page.add_stretch()
    return page


class _ApiPage(ScrollShadow):
    """直接调用公开 API 并同步显示取值和信号。"""

    def __init__(self):
        super().__init__(is_enabled=False)
        self.layout().setContentsMargins(18, 16, 18, 20)
        self.layout().setSpacing(12)
        self._events: deque[str] = deque(maxlen=12)
        self.add_widget(
            Text(
                "试录 Ctrl+S 可查看重复冲突，单录 Ctrl+K 可查看前缀冲突。同一命令的 F4 会被排除。",
                size="sm",
                selectable=False,
                word_wrap=True,
            )
        )
        self.editor = ShortcutEditor(
            "F4",
            label="录制目标",
            action_id="probe",
            bindings=_PROBE_BINDINGS,
            default_value="F4",
            max_width=560,
            parent=self.content(),
        )
        self.add_widget(self.editor)
        self.start = self._button("开始录制", "start_recording", self.editor.start_recording)
        self.accept = self._button("确认", "accept", self.editor.accept)
        self.cancel = self._button("调用 cancel()", "cancel", self.editor.cancel)
        self.restore = self._button("载入默认值", "restore_default", self.editor.restore_default)
        self.editor.recording_changed.connect(self.restore.set_is_disabled)
        self.string_value = self._button("回填字符串", "set_value", self.editor.set_value, "Ctrl+K")
        self.qt_value = self._button(
            "回填 Qt 值", "set_value", self.editor.set_value, QKeySequence("F4")
        )
        self.empty_value = self._button("回填 None", "set_value", self.editor.set_value, None)
        self._row(self.start, self.accept, self.cancel, self.restore)
        self._row(self.string_value, self.qt_value, self.empty_value)

        self.readonly = Switch("只读", size="sm")
        self.disabled = Switch("禁用", size="sm")
        self.conflict_checks = Switch("检查冲突", size="sm", is_selected=True)
        for switch in (self.readonly, self.disabled, self.conflict_checks):
            switch.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.readonly.selected_changed.connect(
            lambda selected: self._call("set_is_readonly", self.editor.set_is_readonly, selected)
        )
        self.disabled.selected_changed.connect(
            lambda selected: self._call("set_is_disabled", self.editor.set_is_disabled, selected)
        )
        self.conflict_checks.selected_changed.connect(
            lambda selected: self._call(
                "set_bindings", self.editor.set_bindings, _PROBE_BINDINGS if selected else ()
            )
        )
        self._row(self.readonly, self.disabled, self.conflict_checks)
        self.theme = Select(
            label="编辑器主题",
            items=[
                {"key": key, "label": name}
                for key, name in (
                    ("auto", "跟随全局"),
                    ("light", "固定亮色"),
                    ("dark", "固定暗色"),
                )
            ],
            default_selected_keys=["auto"],
            disallow_empty_selection=True,
        )
        self.theme.setMaximumWidth(216)
        self.theme.selection_changed.connect(
            lambda selected: self._call("set_theme", self.editor.set_theme, selected)
        )
        self.add_widget(self.theme)

        self.snapshot = Textarea(label="当前 API 取值", is_readonly=True, min_rows=9)
        self.events = Textarea(label="信号与调用记录", is_readonly=True, min_rows=9)
        results = QHBoxLayout()
        results.setSpacing(12)
        results.addWidget(self.snapshot, 1)
        results.addWidget(self.events, 1)
        self.layout().addLayout(results)
        for name in ("value_changed", "shortcut_accepted", "recording_changed"):
            getattr(self.editor, name).connect(partial(self._on_signal, name))
        self._refresh_snapshot()

    def _row(self, *widgets: QWidget) -> None:
        """排列一组相关操作。"""
        row = QHBoxLayout()
        for widget in widgets:
            row.addWidget(widget)
        row.addStretch()
        self.layout().addLayout(row)

    def _button(self, label, name, method, *args) -> Button:
        """创建 API 按钮，鼠标点击时保留当前录制焦点。"""
        button = Button(label, variant="flat", size="sm")
        button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        button.clicked.connect(partial(self._call, name, method, *args))
        return button

    def _call(self, name, method, *args) -> None:
        """执行公开 API 并记录返回值。"""
        result = method(*args)
        self._log(f"调用 {name}()" if result is None else f"调用 {name}() → {result!r}")

    def _on_signal(self, name: str, value: object) -> None:
        """记录信号及其参数。"""
        self._log(f"{name}({value!r})")

    def _log(self, entry: str) -> None:
        """更新最近记录与完整的当前值。"""
        self._events.appendleft(entry)
        self.events.set_value("\n".join(self._events))
        self._refresh_snapshot()

    def _refresh_snapshot(self) -> None:
        """从组件读取实际状态，避免另外维护一份候选值。"""
        editor = self.editor
        qt_sequence = editor.key_sequence()
        values = {
            "value()": editor.value(),
            "draft_value()": editor.draft_value(),
            "key_sequence()": {
                "段数": qt_sequence.count(),
                "PortableText": qt_sequence.toString(QKeySequence.SequenceFormat.PortableText),
            },
            "display_text()": editor.display_text(),
            "is_recording()": editor.is_recording(),
            "conflicts()": [
                {
                    "kind": item.kind,
                    "action_id": item.binding.action_id,
                    "label": item.binding.label,
                }
                for item in editor.conflicts()
            ],
        }
        lines = [
            f'  "{name}": {json.dumps(value, ensure_ascii=False)}' for name, value in values.items()
        ]
        self.snapshot.set_value("{\n" + ",\n".join(lines) + "\n}")


class ShortcutEditorDemo(Window):
    """用同一组绑定驱动编辑器、命令菜单和 QAction。"""

    def __init__(self):
        super().__init__(width=800, height=705, min_width=460, min_height=410)
        self.setWindowTitle("快捷键设置")
        panel = QWidget()
        root = QVBoxLayout(panel)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(10)

        heading = QHBoxLayout()
        heading.addWidget(Title("快捷键设置"))
        heading.addStretch()
        self.commands = Button("命令菜单", variant="flat", color="default", size="sm")
        heading.addWidget(self.commands)
        heading.addWidget(ThemeSwitcher(size="sm"))
        root.addLayout(heading)

        self.binding_page = self._binding_page()
        self.constructor_page = _constructor_page()
        self.api = _ApiPage()
        self.tabs = Tabs(variant="underlined", color="primary", full_width=True)
        self.tabs.add_tab("应用绑定", self.binding_page, key="bindings")
        self.tabs.add_tab("构造参数", self.constructor_page, key="parameters")
        self.tabs.add_tab("值与信号", self.api, key="api")
        self.tabs.add_tab("系统快捷键", self._global_page(), key="global")
        root.addWidget(self.tabs, 1)
        self.set_content(panel)

    def _global_page(self) -> ScrollShadow:
        """展示注册、最小化和从后台唤起窗口。"""
        page = _page()
        page.add_widget(
            Text(
                "开启注册并最小化窗口，然后按下绑定的快捷键。此示例使用 Windows 系统热键。",
                selectable=False,
                word_wrap=True,
            )
        )
        self.global_editor = ShortcutEditor("Ctrl+Alt+Shift+F9", label="唤起此窗口", max_width=460)
        self.global_switch = Switch("注册到系统", size="sm")
        self.global_minimize = Button("最小化窗口", variant="bordered", size="sm")
        self.global_status = Text("系统注册已关闭", selectable=False, word_wrap=True)
        self.global_minimize.set_is_disabled(True)
        self.global_switch.selected_changed.connect(self._switch_global)
        self.global_minimize.clicked.connect(self.showMinimized)
        self.global_editor.global_activated.connect(self._wake_window)
        self.global_editor.shortcut_accepted.connect(self._refresh_global_status)
        controls = QHBoxLayout()
        controls.addWidget(self.global_switch)
        controls.addWidget(self.global_minimize)
        controls.addStretch()
        page.add_widget(self.global_editor)
        page.layout().addLayout(controls)
        page.add_widget(self.global_status)
        page.add_stretch()
        return page

    def _switch_global(self, enabled: bool) -> None:
        """同步系统注册并更新操作提示。"""
        self.global_editor.set_register_global(enabled)
        self._refresh_global_status()

    def _refresh_global_status(self, *_args) -> None:
        """显示热键的实际注册结果。"""
        editor = self.global_editor
        active = editor.is_global_registered()
        self.global_minimize.set_is_disabled(not active)
        if active:
            status = f"已注册 {editor.display_text()}"
        elif self.global_switch.isChecked():
            status = editor.global_registration_error() or "等待绑定快捷键"
        else:
            status = "系统注册已关闭"
        self.global_status.setText(status)

    def _wake_window(self) -> None:
        """退出最小化状态并请求系统激活窗口。"""
        if self.isMinimized():
            self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()
        self.global_status.setText(f"已由 {self.global_editor.display_text()} 唤起窗口")

    def _binding_page(self) -> ScrollShadow:
        """构建可同步窗口命令、菜单和已保存配置的页面。"""
        scroll = _page()
        layout = scroll.layout()
        layout.addWidget(
            Text(
                "点铅笔从空值开始录制。✓ 保存当前候选值，点击卡片外放弃。试录 Ctrl+S 可查看冲突。",
                size="sm",
                selectable=False,
                word_wrap=True,
            )
        )

        self.editors: dict[str, ShortcutEditor] = {}
        self.actions: dict[str, QAction] = {}
        self.items = {key: ContextMenuItem(label, key=key) for key, (label, _) in _DEFAULTS.items()}
        self.menu = ContextMenu(items=list(self.items.values()), parent=self)
        self.menu.action.connect(self._activate)
        self.commands.clicked.connect(self._open_menu)

        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(14)
        descriptions = {"comment": "支持追加录制两段快捷键。", "help": "只读绑定"}
        for index, (key, (label, default)) in enumerate(_DEFAULTS.items()):
            editor = ShortcutEditor(
                default,
                label=label,
                description=descriptions.get(key, ""),
                key_display="icon" if key == "comment" else "text",
                action_id=key,
                default_value=default,
                allow_multi_step=key == "comment",
                is_readonly=key == "help",
            )
            editor.shortcut_accepted.connect(partial(self._save, key))
            self.editors[key] = editor
            grid.addWidget(editor, index // 2, index % 2, Qt.AlignmentFlag.AlignTop)

            action = QAction(label, self)
            action.triggered.connect(partial(self._activate, key))
            self.addAction(action)
            self.actions[key] = action
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)

        self.status = Text("可以使用快捷键或从命令菜单执行操作。", selectable=False)
        layout.addWidget(self.status)
        self.config = Textarea(label="已保存的绑定", is_readonly=True, min_rows=6)
        layout.addWidget(self.config)
        layout.addStretch()
        self._sync_bindings()
        return scroll

    def _sync_bindings(self) -> None:
        """更新命令、菜单显示、冲突列表与配置文本。"""
        values = {key: editor.value() for key, editor in self.editors.items()}
        bindings = [ShortcutBinding(key, _DEFAULTS[key][0], value) for key, value in values.items()]
        bindings.append(_RESERVED)
        for key, editor in self.editors.items():
            editor.set_bindings(bindings)
            self.actions[key].setShortcut(editor.key_sequence())
            self.items[key].set_shortcut(editor.display_text() or None)
        self.config.set_value(json.dumps(values, ensure_ascii=False, indent=2))

    def _save(self, action_id: str, value: str | None) -> None:
        """确认后同步实际绑定及其菜单提示。"""
        self._sync_bindings()
        label = _DEFAULTS[action_id][0]
        display = self.editors[action_id].display_text()
        self.status.setText(
            f"已保存「{label}」的绑定 {display}" if value else f"已清空「{label}」的绑定"
        )

    def _open_menu(self) -> None:
        """在命令按钮旁打开包含当前快捷键提示的菜单。"""
        point = self.commands.mapToGlobal(QPoint(0, self.commands.height()))
        self.menu.popup(point, source=self.commands)

    def _activate(self, action_id: str, *_args) -> None:
        """展示用快捷键或菜单触发的命令。"""
        self.status.setText(f"已执行「{_DEFAULTS[action_id][0]}」")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    HeroSideUIProvider.setup(app)
    window = ShortcutEditorDemo()
    window.show()
    sys.exit(app.exec())
