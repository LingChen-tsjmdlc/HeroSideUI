# ShortcutEditor 快捷键编辑器

`ShortcutEditor` 用于应用内的快捷键设置。它用单行 `Card` 承载当前绑定，每个按键各用一个 `Kbd`。同一组按键用 `+` 连接，多段组合用逗号分隔，例如 `Ctrl+K, Ctrl+C`。点击描边铅笔按钮后，右侧显示清空与结束录制两个描边按钮，卡片保持同一行高。候选值可保存时，结束录制按钮使用 `success` 色。按键提示和冲突反馈显示在卡片下方。放不下的键帽可以用鼠标滚轮或触控板横向浏览，右侧操作保持原位。

## 快速上手

```python
from hero_side_ui import ShortcutBinding, ShortcutEditor

editor = ShortcutEditor(
    "Ctrl+O",
    label="打开文件",
    action_id="open",
    bindings=[
        ShortcutBinding("save", "保存", "Ctrl+S"),
        ShortcutBinding("comment", "注释行", "Ctrl+K, Ctrl+C"),
        ShortcutBinding("reserved-quit", "应用保留的退出键", "Ctrl+Q"),
    ],
    default_value="Ctrl+O",
)
editor.value_changed.connect(lambda value: print("预览", value))
editor.shortcut_accepted.connect(lambda value: print("已确认", value))
```

## 录制与确认

| 操作                                             | 行为                                                                                                 |
| ------------------------------------------------ | ---------------------------------------------------------------------------------------------------- |
| 左键点击按键区、点击铅笔，或聚焦按键区后按 Space | 从空候选值开始录制，按键区显示「按键…」。已提交的绑定保留到确认。                                    |
| 连续录入单键或组合键                             | 默认每次都替换候选值。启用 `allow_multi_step` 后，组合键依次追加。单独的修饰键和长按重复事件会忽略。 |
| Backspace                                        | 删除候选值的最后一段。                                                                               |
| 清空按钮                                         | 清空候选值并继续录制。                                                                               |
| Enter 或 `✓`                                     | 结束录制并提交候选值。允许为空时，直接确认空候选值会保存为未绑定。                                   |
| Esc 或点击卡片外部                               | 放弃候选值，恢复已提交绑定。                                                                         |
| Tab 或 Shift+Tab                                 | 在控件间移动焦点。焦点离开整个编辑器、窗口失活或控件隐藏时取消录制。                                 |

裸按的 Enter、Esc、Tab、Shift+Tab 和 Backspace 用于编辑操作，带其他修饰键的组合可录入，例如 `Ctrl+Tab`。已有绑定中使用这些单键时，可以用 `set_value()` 回填。录制时接收编辑器焦点范围内的 Qt 按键事件，应用现有的快捷键在该范围内会让位给录制。操作系统拦截的组合由系统优先处理。

## 构造参数

| 参数                         | 默认值           | 说明                                                                                             |
| ---------------------------- | ---------------- | ------------------------------------------------------------------------------------------------ |
| `value`                      | `None`           | 初始绑定，接受 PortableText、`QKeySequence` 或 `None`。空字符串也表示未绑定。                    |
| `label`、`description`       | `""`             | 卡片上下方的可选标题和说明。                                                                     |
| `size`                       | `"md"`           | 按键块和编辑按钮的尺寸，可选 `"sm"`、`"md"`、`"lg"`。                                            |
| `key_display`                | `"text"`         | `"text"` 显示键名，例如 `Ctrl`、`Shift`、`A`。`"icon"` 为支持的键使用 `Kbd` 图标，其余显示键名。 |
| `width`                      | `280`            | 布局建议宽度。传 `None` 按内容计算。                                                             |
| `min_width`                  | `None`           | 最小宽度。省略时采用 Qt 布局的最小尺寸规则。                                                     |
| `max_width`                  | `None`           | 最大宽度。省略时由父布局决定可用上限。                                                           |
| `radius`、`shadow`           | `"md"`、`"none"` | 使用 `Card` 的圆角和阴影档位。                                                                   |
| `theme`                      | `"auto"`         | 跟随全局主题，也可固定为 `"light"` 或 `"dark"`。                                                 |
| `action_id`                  | `None`           | 当前命令 ID，冲突检测据此排除同一命令。                                                          |
| `bindings`                   | `()`             | 应用提供的 `ShortcutBinding` 集合。                                                              |
| `default_value`              | `None`           | `restore_default()` 使用的值。`None` 表示未配置，空字符串表示恢复到未绑定。                      |
| `allow_clear`                | `True`           | 是否显示录制时的清空按钮。                                                                       |
| `allow_empty`                | `True`           | 是否允许确认空候选值。设为 `False` 时，录入有效快捷键后才能保存。                                |
| `allow_multi_step`           | `False`          | 是否允许在一次录制中追加多段。默认新按键替换上一段。                                             |
| `max_sequence_length`        | `4`              | 绑定允许的最大段数，范围 1 到 4。也用于校验初始值、恢复默认值和 `set_value()`。                  |
| `register_global`            | `False`          | 是否将已提交的绑定注册为 Windows 系统快捷键。                                                    |
| `is_readonly`、`is_disabled` | `False`、`False` | 只读隐藏编辑入口，禁用使卡片和操作不可用。两种状态都能由应用回填值。                             |
| `parent`                     | `None`           | Qt 父控件。                                                                                      |

宽度单位为逻辑像素。`width` 是首选尺寸，实际宽度仍由父布局在 `min_width` 和 `max_width` 之间分配。传入相同的 `min_width` 和 `max_width` 可固定宽度。

例如，在一次录制中先按 `Ctrl+A` 再按 `Ctrl+D`，默认候选值为 `Ctrl+D`。传 `allow_multi_step=True` 后，同样的操作得到 `Ctrl+A, Ctrl+D`。已保存的多段绑定仍可作为初始值或通过 `set_value()` 回填。

`allow_empty` 约束录制确认。允许为空时，点铅笔后直接确认会解除现有绑定，`value()` 返回 `None`。应用可以通过初始值或 `set_value(None)` 回填未绑定数据。

## 值与信号

| API                                                                    | 说明                                                                   |
| ---------------------------------------------------------------------- | ---------------------------------------------------------------------- |
| `value()`                                                              | 已提交的 PortableText 或 `None`，例如 `"Ctrl+K, Ctrl+C"`。             |
| `draft_value()`                                                        | 正在显示的候选值，录制结束后跟随提交值。                               |
| `set_value(value)`                                                     | 回填提交值，并退出正在进行的录制。                                     |
| `key_sequence()`                                                       | 已提交的 `QKeySequence` 副本，未绑定时是空序列。                       |
| `display_text()`                                                       | 已提交绑定的平台显示文字，未绑定时为空字符串。                         |
| `start_recording()`、`is_recording()`                                  | 开始录制或查询录制状态。                                               |
| `accept()`、`cancel()`                                                 | 确认或取消当前候选值。`accept()` 返回本次确认是否成功。                |
| `restore_default()`                                                    | 将默认值载入候选区，等待确认。未配置默认值、只读或禁用时返回 `False`。 |
| `set_bindings(bindings)`、`conflicts()`                                | 更新用于冲突检测的绑定，或读取当前候选值的冲突。                       |
| `set_is_readonly(value)`、`set_is_disabled(value)`、`set_theme(theme)` | 更新只读、禁用和主题。                                                 |
| `value_changed(value)`                                                 | 候选值改变时发出，包括录制开始时清空和取消后恢复。                     |
| `shortcut_accepted(value)`                                             | 每次成功确认后发出，包括重复确认相同值和确认未绑定的 `None`。          |
| `recording_changed(recording)`                                         | 开始或结束录制时发出 `bool`。                                          |
| `set_register_global(enabled)`                                         | 启用或关闭系统注册，并返回同步是否成功。                               |
| `supports_global_shortcuts()`                                          | 查询当前 Qt 运行环境是否支持系统级注册。                               |
| `is_global_registered()`、`global_registration_error()`                | 查询实际注册状态和最近一次失败原因。                                   |
| `global_activated()`                                                   | 系统快捷键触发时发出，窗口处于后台或最小化时也可收到。                 |

## 系统快捷键

**系统级快捷键目前仅支持 Windows，macOS 和 Linux 将在后续版本适配。** macOS 和 Linux 仍支持应用内快捷键。尝试启用系统级注册时，可通过 `global_registration_error()` 查看不可用提示。

在 Windows 上，`register_global=True` 使用 `RegisterHotKey`。程序的 Qt 事件循环运行期间，即使编辑器隐藏或窗口最小化，应用也能收到 `global_activated`。系统模式支持单段快捷键。Windows 会拒绝已占用及部分保留组合。 [Windows RegisterHotKey](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-registerhotkey)

应用可将触发信号连接到任意操作，例如恢复窗口。Windows 决定是否允许窗口取得前台焦点。 [Windows 前台激活规则](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setforegroundwindow)

```python
from PySide6.QtCore import Qt
from hero_side_ui import ShortcutEditor

editor = ShortcutEditor("Ctrl+Alt+Shift+F9", register_global=True, parent=window)

def wake_window():
    """显示并请求激活应用窗口。"""
    window.setWindowState(window.windowState() & ~Qt.WindowState.WindowMinimized)
    window.show()
    window.raise_()
    window.activateWindow()

editor.global_activated.connect(wake_window)
```

只有确认保存或调用 `set_value()` 才会替换注册。注册新值失败时，旧值和旧注册会保留。录制界面显示原因并留在录制状态，`set_value()` 则抛出 `ValueError`。保存空值、关闭系统注册、删除编辑器和退出程序都会释放对应的系统热键。

## 冲突、持久化与菜单

`ShortcutBinding(action_id, label, shortcut)` 保存应用的命令 ID、名称和绑定。传入同时可能触发的命令，以及应用自己的保留键。编辑器排除 `action_id` 对应的命令，并阻止完全重复和双向前缀重叠，例如 `Ctrl+K` 与 `Ctrl+K, Ctrl+C`。`conflicts()` 返回 `ShortcutConflict` 元组。每一项的 `binding` 是被占用的命令，`kind` 为 `"exact"` 或 `"prefix"`。

应用可将 `value()` 保存为 JSON 字符串或 `null`。显示按平台适配，保存值使用 Qt 的 PortableText。macOS 默认将 `Ctrl` 显示为 Command，并遵循 Qt 的 Ctrl/Meta 设置。 [Qt QKeySequence 文档](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QKeySequence.html)

```python
from PySide6.QtGui import QAction
from hero_side_ui import ContextMenuItem

action = QAction("打开文件", window)
window.addAction(action)
action.triggered.connect(open_file)
item = ContextMenuItem("打开文件", key="open")

def apply_binding(value: str | None) -> None:
    """保存配置并更新窗口命令和菜单提示。"""
    settings["open"] = value
    action.setShortcut(editor.key_sequence())
    item.set_shortcut(editor.display_text() or None)

editor.set_value(settings.get("open", "Ctrl+O"))
apply_binding(editor.value())
editor.shortcut_accepted.connect(apply_binding)
```

如果应用同时编辑多项绑定，每次保存后把最新的绑定集合传给各编辑器的 `set_bindings()`，其他编辑器会立即用新数据校验。

## 运行示例

```powershell
uv run .\examples\shortcut_editor\demo.py
```

- 「应用绑定」展示确认后如何更新窗口命令、菜单提示和 JSON 配置。可尝试把「打开文件」录成 `Ctrl+S` 查看冲突，或在「注释行」录制两段组合键。
- 「构造参数」对照三种尺寸、两种键帽、圆角、阴影、三种主题、宽度上下限、三种初始值、默认替换与多段追加、只读和禁用。未绑定示例的 `default_value=""` 会在恢复默认时清空。示例编辑器显式以所属页面的内容容器作为 `parent`。
- 「值与信号」直接调用录制、确认、取消、回填、载入默认值、切换主题和更新冲突列表等 API。试录 `Ctrl+S` 查看完全重复，单录 `Ctrl+K` 查看前缀重叠。录制、取消或确认时，可对照当前取值和三种信号的触发顺序。
- 「系统快捷键」可开启系统注册、最小化窗口，再用绑定的热键恢复窗口。
