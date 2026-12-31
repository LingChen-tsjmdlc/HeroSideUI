# ShortcutEditor —— 快捷键编辑器

`ShortcutEditor` 录制、校验和提交应用内快捷键：用 `Kbd` 键帽展示组合键，检测与 `ShortcutBinding` 的冲突，支持默认值、清空限制、多段序列与可选的系统级热键注册。`ShortcutConflict` 描述冲突结果。

## 本页内容

- [ShortcutEditor —— 快捷键编辑器](#shortcuteditor--快捷键编辑器)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [绑定值与默认值](#绑定值与默认值)
    - [录制与确认](#录制与确认)
    - [冲突检测与绑定集合](#冲突检测与绑定集合)
    - [清空与空值限制](#清空与空值限制)
    - [多段序列](#多段序列)
    - [系统级快捷键](#系统级快捷键)
    - [字段文案与键帽显示](#字段文案与键帽显示)
    - [尺寸、圆角与阴影](#尺寸圆角与阴影)
    - [状态与主题](#状态与主题)
    - [信号连接](#信号连接)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [相关类型与可选值](#相关类型与可选值)
  - [运行示例](#运行示例)

## 安装与导入

`ShortcutBinding` / `ShortcutConflict` 是绑定与冲突数据类型，一并导出。

```python
from hero_side_ui import ShortcutBinding, ShortcutConflict, ShortcutEditor
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, ShortcutBinding, ShortcutEditor

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
editor = ShortcutEditor(
    value="Ctrl+O", label="打开文件",
    bindings=[ShortcutBinding("save", "保存", "Ctrl+S")],
)
editor.shortcut_accepted.connect(lambda v: print("accepted:", v))
layout.addWidget(editor)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 绑定值与默认值

`value` 是初始绑定，接受 PortableText 字符串、`QKeySequence` 或 `None`；`default_value` 是非受控默认候选，`action_id` 标识当前动作（用于冲突检测）。`value()` 返回已提交的 PortableText（未绑定为 `None`），`draft_value()` 返回当前显示的候选值，`set_value()` 回填提交值并结束正在进行的录制，`key_sequence()` 返回已提交绑定的 `QKeySequence` 副本，`display_text()` 返回适合放在菜单中的平台原生文字。

```python
from PySide6.QtGui import QKeySequence

for v in ("Ctrl+O", "Ctrl+K, Ctrl+C", "F1", None):
    layout.addWidget(ShortcutEditor(value=v, label=str(v)))
layout.addWidget(ShortcutEditor(value=QKeySequence("Ctrl+S"), label="Qt 序列"))
editor.set_value("Ctrl+Shift+O")
print(editor.value(), editor.draft_value(), editor.key_sequence(), editor.display_text())
```

### 录制与确认

点击录制区或调用 `start_recording()` 从空候选值开始录制并聚焦字段；`accept()` 确认有效候选值并返回是否成功提交，`cancel()` 结束录制并把显示值恢复到提交值，`restore_default()` 载入默认候选值等待确认；`is_recording()` 读取录制状态。

```python
editor.start_recording()
print(editor.is_recording(), editor.draft_value())
editor.accept()
editor.cancel()
editor.restore_default()
```

> 注意：没有默认值、处于禁用或只读状态时 `start_recording()` / `restore_default()` 返回 `False`。

### 冲突检测与绑定集合

`bindings` 接受 `ShortcutBinding` 序列（每项含动作 id、名称与快捷键），`set_bindings()` 运行期替换并立即复查当前候选值；`conflicts()` 返回当前候选快捷键的冲突结果（`ShortcutConflict` 元组）。

```python
bindings = [
    ShortcutBinding("save", "保存", "Ctrl+S"),
    ShortcutBinding("comment", "注释行", "Ctrl+K, Ctrl+C"),
    ShortcutBinding("reserved-quit", "应用保留的退出键", "Ctrl+Q"),
]
e = ShortcutEditor(value="Ctrl+S", action_id="open",
                   bindings=bindings, label="打开文件")
layout.addWidget(e)
print(e.conflicts())
e.set_bindings(bindings[:1])
```

### 清空与空值限制

`allow_clear` 默认 `True` 允许清空已提交的绑定，`allow_empty` 默认 `True` 允许空值提交；关闭对应开关会限制清空操作与空候选确认。

```python
for kwargs in ({"allow_clear": True, "allow_empty": True},
               {"allow_clear": False},
               {"allow_empty": False}):
    layout.addWidget(ShortcutEditor(value="Ctrl+O", label=str(kwargs), **kwargs))
```

### 多段序列

`allow_multi_step` 默认 `False`，开启后允许 `Ctrl+K, Ctrl+C` 这类多段序列；`max_sequence_length` 默认 `MAX_SEQUENCE_LENGTH` 限制段数。键帽视口可横向滚动显示超长序列。

```python
for flag in (False, True):
    layout.addWidget(ShortcutEditor(value="Ctrl+K, Ctrl+C", label=f"multi={flag}",
                                   allow_multi_step=flag,
                                   max_sequence_length=4))
```

### 系统级快捷键

`register_global` 默认 `False`；开启后把提交值注册为系统热键。`set_register_global()` 运行期切换并立即同步当前提交值，`is_global_registered()` 返回是否已注册，`supports_global_shortcuts()` 判断当前 Qt 平台是否支持，`global_registration_error()` 返回最近一次注册失败原因（成功时为 `None`）。`global_activated()` 在已注册的系统快捷键触发时发出。

```python
e = ShortcutEditor(value="Ctrl+Alt+H", label="全局呼出", register_global=True)
e.global_activated.connect(lambda: print("global activated"))
layout.addWidget(e)
print(e.supports_global_shortcuts(), e.is_global_registered(),
      e.global_registration_error())
e.set_register_global(False)
```

> 注意：系统快捷键注册依赖平台能力；Windows 走原生热键消息，注册冲突由系统检查，退出 Qt 事件循环前需释放已注册热键。

### 字段文案与键帽显示

`label` / `description` 是字段标题与辅助说明；`key_display` 取 `text`（文字键帽）或 `icon`（图标键帽），默认 `text`。`width` 默认 280，`min_width` / `max_width` 默认 `None` 约束宽度。

```python
for kd in ("text", "icon"):
    layout.addWidget(ShortcutEditor(value="Ctrl+O", label=f"key_display={kd}",
                                   key_display=kd, description="按下组合键"))
layout.addWidget(ShortcutEditor(value="Ctrl+O", label="宽度", width=320,
                               min_width=240, max_width=480))
```

### 尺寸、圆角与阴影

`size` 取 `sm` / `md` / `lg`，默认 `md`；`radius` 默认 `md`，`shadow` 默认 `none`。卡片由 `Card` / `CardBody` 承载，键帽尺寸走 `KBD_SIZE_TABLE`。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(ShortcutEditor(value="Ctrl+O", label=f"size={s}", size=s))
for r, sh in (("none", "none"), ("sm", "sm"), ("lg", "md")):
    layout.addWidget(ShortcutEditor(value="Ctrl+O", label=f"{r}/{sh}",
                                   radius=r, shadow=sh))
```

### 状态与主题

`is_readonly` / `is_disabled` 默认 `False`，运行期用 `set_is_readonly()` / `set_is_disabled()`（进入只读时取消录制）；`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`，运行期用 `set_theme()` 同步按键与分隔符主题。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(ShortcutEditor(value="Ctrl+O", label=t, theme=t))
layout.addWidget(ShortcutEditor(value="Ctrl+O", label="只读", is_readonly=True))
layout.addWidget(ShortcutEditor(value="Ctrl+O", label="禁用", is_disabled=True))
editor.set_is_readonly(False)
editor.set_is_disabled(False)
editor.set_theme("dark")
```

### 信号连接

`value_changed(object)` 在实时值改变（含取消时恢复）时发 PortableText 或 `None`；`shortcut_accepted(object)` 每次成功确认都发（重复确认也发）；`recording_changed(bool)` 在开始/结束录制时发当前状态；`global_activated()` 在已注册系统快捷键触发时发出。

```python
editor.value_changed.connect(lambda v: print("value:", v))
editor.shortcut_accepted.connect(lambda v: print("accepted:", v))
editor.recording_changed.connect(lambda on: print("recording:", on))
editor.global_activated.connect(lambda: print("global"))
```

### 运行期更新

提交值、绑定集合、系统注册、状态与主题都能运行期修改。

```python
editor.set_value("Ctrl+Shift+S")
editor.set_bindings(bindings)
editor.set_register_global(False)
editor.set_is_readonly(False)
editor.set_is_disabled(False)
editor.set_theme("auto")
editor.start_recording()
editor.accept()
```

## 状态、键盘与焦点

- `eventFilter()` 处理编辑器内部的录制键与焦点变化；`_CaptureField.focusInEvent()` 只在键盘 Tab 等聚焦时亮 focus ring，`paintEvent()` 绘制该提示。
- 录制时忽略 `IGNORED_KEYS`（纯修饰键等），`parse_sequence()` / `sequence_parts()` 解析段序，`portable_text()` 生成跨平台文本，`keycap_tokens()` 生成键帽文字或图标。
- `changeEvent()` 在禁用或窗口失活时退出录制，`hideEvent()` 隐藏编辑器时结束录制并恢复提交值。
- `_KeycapScroll` 用 `SmoothScroll` 把滚轮转为横向滚动，`_Keycaps.set_sequence()` 按需扩展键帽分组与分隔符，`display_text` 保存完整提示文字。
- `theme="auto"` 时跟随 `ThemeProvider`，全局亮暗切换会同步按键与分隔符配色。

## 行为与边界

- `value` / `default_value` 接受 PortableText、`QKeySequence` 或 `None`；`default_value` 是「载入默认候选、等待确认」，不是直接提交。
- `allow_multi_step=False` 时只接受单段组合；`max_sequence_length` 限制段数。
- `allow_clear` / `allow_empty` 分别限制清空操作与空值提交；`disallow` 状态下清空按钮与确认行为会相应变化。
- 冲突检测基于 `bindings` 与 `action_id`，`conflicts()` 只反映当前候选值；`set_bindings()` 会立即复查。
- 系统级注册需平台支持：Windows 走原生热键，`is_supported()` 判断能否接收消息，`validate()` 检查绑定能否用原生热键表示，注册冲突由系统检查。
- `set_value()` 会结束正在进行的录制；隐藏、只读、禁用或窗口失活都会退出录制并恢复提交值。

## API

### 构造参数

| 参数                      | 类型                        | 默认值                | 说明                                               |
| ------------------------- | --------------------------- | --------------------- | -------------------------------------------------- |
| `value`                   | `ShortcutInput`             | `None`                | 初始绑定（PortableText / `QKeySequence` / `None`） |
| `label` / `description`   | `str`                       | `""`                  | 字段标题与辅助说明                                 |
| `size`                    | `str`                       | `"md"`                | `sm` / `md` / `lg`                                 |
| `key_display`             | `Literal["text", "icon"]`   | `"text"`              | 键帽文字或图标                                     |
| `width`                   | `int \| None`               | `280`                 | 卡片宽度                                           |
| `min_width` / `max_width` | `int \| None`               | `None`                | 宽度上下限                                         |
| `radius`                  | `str`                       | `"md"`                | 卡片圆角档位                                       |
| `shadow`                  | `str`                       | `"none"`              | 卡片阴影档位                                       |
| `theme`                   | `str`                       | `"auto"`              | `auto` / `light` / `dark`                          |
| `action_id`               | `str \| None`               | `None`                | 当前动作标识，用于冲突检测                         |
| `bindings`                | `Iterable[ShortcutBinding]` | `()`                  | 冲突检测用的绑定集合                               |
| `default_value`           | `ShortcutInput`             | `None`                | 默认候选值                                         |
| `allow_clear`             | `bool`                      | `True`                | 允许清空已提交绑定                                 |
| `allow_empty`             | `bool`                      | `True`                | 允许空值提交                                       |
| `allow_multi_step`        | `bool`                      | `False`               | 允许多段序列                                       |
| `max_sequence_length`     | `int`                       | `MAX_SEQUENCE_LENGTH` | 序列段数上限                                       |
| `register_global`         | `bool`                      | `False`               | 注册系统级热键                                     |
| `is_readonly`             | `bool`                      | `False`               | 只读                                               |
| `is_disabled`             | `bool`                      | `False`               | 禁用                                               |
| `parent`                  | `QWidget \| None`           | `None`                | Qt 父对象                                          |

除 `value` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                                                      | 所属类            | 说明                     |
| ------------------------------------------------------------------------------------------------------------------------- | ----------------- | ------------------------ |
| `value()` / `draft_value()` / `key_sequence()` / `display_text()` / `set_value(value)`                                    | `ShortcutEditor`  | 提交值、候选值与显示文本 |
| `is_recording()` / `start_recording()` / `accept()` / `cancel()` / `restore_default()`                                    | `ShortcutEditor`  | 录制与确认               |
| `set_bindings(bindings)` / `conflicts()`                                                                                  | `ShortcutEditor`  | 冲突检测                 |
| `set_register_global(enabled)` / `is_global_registered()` / `supports_global_shortcuts()` / `global_registration_error()` | `ShortcutEditor`  | 系统级注册               |
| `set_is_readonly(readonly)` / `set_is_disabled(disabled)` / `set_theme(theme)`                                            | `ShortcutEditor`  | 状态与主题               |
| `heightForWidth(width)` / `eventFilter(watched, event)` / `changeEvent(event)` / `hideEvent(event)`                       | `ShortcutEditor`  | 几何与生命周期           |
| `set_sequence(sequence)` / `set_theme(theme)`                                                                             | `_Keycaps`        | 键帽与分隔符             |
| `sizeHint()` / `minimumSizeHint()` / `wheelEvent(event)`                                                                  | `_KeycapScroll`   | 键帽视口                 |
| `is_supported()` / `validate(sequence)` / `apply(sequence)` / `is_registered()` / `clear()`                               | `GlobalShortcut`  | 系统热键能力             |
| `native_key(sequence)` / `register(key, activate)` / `unregister(identity)` / `nativeEventFilter(...)` / `close()`        | `_WindowsHotkeys` | Windows 原生热键         |

### 信号

| 信号                | 载荷                               | 触发时机                   |
| ------------------- | ---------------------------------- | -------------------------- |
| `value_changed`     | `object`（PortableText \| `None`） | 实时值改变，含取消时恢复   |
| `shortcut_accepted` | `object`（PortableText \| `None`） | 每次成功确认，重复确认也发 |
| `recording_changed` | `bool`                             | 开始或结束录制             |
| `global_activated`  | —                                  | 已注册系统快捷键触发       |
| `activated`         | —                                  | 录制区内部激活             |

### 相关类型与可选值

| 项                 | 取值 / 说明                            |
| ------------------ | -------------------------------------- |
| `ShortcutBinding`  | 绑定数据：动作 id / 名称 / 快捷键      |
| `ShortcutConflict` | 冲突结果                               |
| `ShortcutInput`    | PortableText / `QKeySequence` / `None` |
| `key_display`      | `text` / `icon`                        |
| `size`             | `sm` / `md` / `lg`                     |
| `theme`            | `auto` / `light` / `dark`              |

## 运行示例

- [`examples/shortcut_editor/demo.py`](../../examples/shortcut_editor/demo.py)：设置页录制、默认值、冲突校验、多段序列、系统快捷键、持久化与菜单联动。
