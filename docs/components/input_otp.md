# InputOtp —— 验证码输入

`InputOtp` 是分段验证码输入框：`length` 个等宽段加一行 helper 文本，支持合法字符正则、四种变体、密码圆点、粘贴批量填入与填满回调。

## 本页内容

- [InputOtp —— 验证码输入](#inputotp--验证码输入)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [段数与合法字符](#段数与合法字符)
    - [值与填充回调](#值与填充回调)
    - [变体](#变体)
    - [语义色](#语义色)
    - [尺寸与圆角](#尺寸与圆角)
    - [描述与错误提示](#描述与错误提示)
    - [状态标记](#状态标记)
    - [密码模式与文字对齐](#密码模式与文字对齐)
    - [自动聚焦与全宽](#自动聚焦与全宽)
    - [动画与主题](#动画与主题)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import InputOtp
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, InputOtp

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

otp = InputOtp(length=4, color="primary", description="输入验证码")
otp.completed.connect(lambda value: print("completed:", value))
layout.addWidget(otp)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 段数与合法字符

`length` 默认 4（至少 1），决定段数；`allowed_keys` 默认 `^[0-9]*$`，是合法字符正则，逐字符用 `fullmatch` 过滤。运行期用 `set_length()` / `set_allowed_keys()` 修改，`set_length()` 会把值与光标截断到新长度。

```python
for n in (1, 4, 6):
    layout.addWidget(InputOtp(length=n))
layout.addWidget(InputOtp(length=4, allowed_keys=r"^[A-Za-z0-9]*$"))
layout.addWidget(InputOtp(length=6, allowed_keys=r"^[0-9]*$"))
```

### 值与填充回调

`value` 是初始值；`value()` / `set_value()` 读写，外部设值只保留合法字符、截断到 `length` 并把光标移到末尾。值变化发 `value_changed(str)` / `text_changed(str)`，填满 `length` 位时发 `completed(str)`，另有 `value_edited(str)` 与 `caret_moved()`。

```python
otp = InputOtp(length=6)
otp.value_changed.connect(lambda v: print("value:", v))
otp.completed.connect(lambda v: print("completed:", v))
layout.addWidget(otp)
otp.set_value("123456")
print(otp.value())
```

### 变体

`variant` 取 `flat` / `bordered` / `faded` / `underlined`，默认 `flat`，非法值回退 `flat`。运行期用 `set_variant()`。

```python
for v in ("flat", "bordered", "faded", "underlined"):
    layout.addWidget(InputOtp(length=4, variant=v, color="primary"))
```

### 语义色

`color` 取六档语义色，默认 `default`，决定段底色、描边与聚焦色。运行期用 `set_color()`。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(InputOtp(length=4, color=c))
```

### 尺寸与圆角

`size` 取 `sm` / `md` / `lg`，默认 `md`（段边长 24 / 32 / 40），也接受长名；`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `md`。非法值分别回退 `md`。运行期用 `set_size()` / `set_radius()`。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(InputOtp(length=4, size=s))
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(InputOtp(length=4, radius=r))
```

### 描述与错误提示

`description` 是辅助说明，`error_message` 是错误提示文本；运行期用 `set_description()` / `set_error_message()`。

```python
layout.addWidget(InputOtp(length=4, description="输入收到的 4 位验证码"))
layout.addWidget(InputOtp(length=4, is_invalid=True,
                          error_message="验证码错误，请重试"))
```

### 状态标记

`is_required` / `is_read_only` / `is_disabled` / `is_invalid` 均默认 `False`；`is_invalid` 在不同变体下有不同表现：`flat` 底色转 danger，`faded` 只覆盖文字，`bordered` / `underlined` 转 danger 边。运行期用 `set_read_only()` / `set_disabled()` / `set_invalid()`。

```python
for name, kwargs in (("required", {"is_required": True}),
                     ("read_only", {"is_read_only": True}),
                     ("disabled", {"is_disabled": True}),
                     ("invalid", {"is_invalid": True})):
    layout.addWidget(InputOtp(length=4, **kwargs))
```

### 密码模式与文字对齐

`type` 取 `text` / `password`，默认 `text`（password 时显示圆点）；`text_align` 取 `left` / `center` / `right`，默认 `center`，非法值回退 `center`。运行期用 `set_type()` / `set_text_align()`。

```python
for t in ("text", "password"):
    layout.addWidget(InputOtp(length=4, type=t))
for a in ("left", "center", "right"):
    layout.addWidget(InputOtp(length=4, text_align=a))
```

### 自动聚焦与全宽

`auto_focus` 默认 `False`，开启后首次显示自动聚焦；`focus_input()` 可程序化聚焦。`full_width` 默认 `False`，为 `True` 时横向撑满父布局。

```python
layout.addWidget(InputOtp(length=4, auto_focus=True))
layout.addWidget(InputOtp(length=4, full_width=True))
otp.focus_input()
```

### 动画与主题

`disable_animation` 关闭光标闪烁与下划线展开等动画；`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`。运行期用 `set_disable_animation()` / `set_theme()`。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(InputOtp(length=4, theme=t))
layout.addWidget(InputOtp(length=4, disable_animation=True))
```

### 运行期更新

段数、过滤规则、值、外观、文案与状态都能运行期修改。

```python
otp = InputOtp(length=4)
otp.set_length(6)
otp.set_allowed_keys(r"^[0-9]*$")
otp.set_value("123")
otp.set_variant("bordered")
otp.set_color("success")
otp.set_size("lg")
otp.set_radius("full")
otp.set_description("输入验证码")
otp.set_error_message("")
otp.set_text_align("center")
otp.set_type("password")
otp.set_read_only(False)
otp.set_disabled(False)
otp.set_invalid(False)
otp.set_disable_animation(False)
otp.set_theme("dark")
```

## 状态、键盘与焦点

- 值模型是「值字符串 + 字符串光标」：方向键、Home / End 移动光标，退格 / 删除清空当前段，输入字符按 `allowed_keys` 逐字符过滤；点击聚焦时把光标钉到第一个空段 `min(len(value), length)`，精确移动靠键盘。
- 粘贴经 `insertFromMimeData()` 过滤出合法字符后从光标处批量插入并截断到剩余段数。
- `_SegmentRow.set_focused()` 开关光标闪烁并触发下划线动画；`focusInEvent()` / `focusOutEvent()` 负责进入与退出聚焦。
- `paintEvent()` 自绘全部段、边框/下划线、光标与文字；`password` 模式绘制圆点。
- `auto_focus=True` 时在 `showEvent()` 首次显示后聚焦；`theme="auto"` 时注册到 `ThemeProvider`，同时注册到 `FontProvider`。

## 行为与边界

- `length` 至少 1；`variant` / `size` / `radius` / `text_align` 非法值静默回退各自默认值。
- `allowed_keys` 用 `fullmatch` 逐字符过滤；不合法的粘贴内容会被丢弃，不会写入值。
- `set_value()` 只保留合法字符、截断到 `length` 并把光标移到末尾；`set_length()` 截断值与光标到新长度。
- `completed(str)` 在值填满 `length` 位时发出，且同一次填满只发一次；`value_edited(str)` 与 `caret_moved()` 是内部编辑与光标信号。
- `is_invalid` 的视觉表现随变体不同：`flat` 转 danger 底、`faded` 只覆盖文字、`bordered` / `underlined` 转 danger 边。
- 点击对齐官方行为：光标钉到第一个空段，不支持点选任意段。

## API

### 构造参数

| 参数                | 类型              | 默认值       | 说明                                         |
| ------------------- | ----------------- | ------------ | -------------------------------------------- |
| `length`            | `int`             | `4`          | 段数，至少 1                                 |
| `allowed_keys`      | `str`             | `"^[0-9]*$"` | 合法字符正则                                 |
| `variant`           | `str`             | `"flat"`     | `flat` / `bordered` / `faded` / `underlined` |
| `color`             | `str`             | `"default"`  | 语义色                                       |
| `size`              | `str`             | `"md"`       | `sm` / `md` / `lg`                           |
| `radius`            | `str`             | `"md"`       | `none` / `sm` / `md` / `lg` / `full`         |
| `value`             | `str`             | `""`         | 初始值                                       |
| `description`       | `str`             | `""`         | 描述文本                                     |
| `error_message`     | `str`             | `""`         | 错误提示文本                                 |
| `full_width`        | `bool`            | `False`      | 横向撑满父布局                               |
| `is_required`       | `bool`            | `False`      | 必填                                         |
| `is_read_only`      | `bool`            | `False`      | 只读                                         |
| `is_disabled`       | `bool`            | `False`      | 禁用                                         |
| `is_invalid`        | `bool`            | `False`      | 错误态                                       |
| `disable_animation` | `bool`            | `False`      | 关闭光标与下划线动画                         |
| `auto_focus`        | `bool`            | `False`      | 首次显示自动聚焦                             |
| `text_align`        | `str`             | `"center"`   | `left` / `center` / `right`                  |
| `type`              | `str`             | `"text"`     | `text` / `password`                          |
| `theme`             | `str`             | `"auto"`     | `auto` / `light` / `dark`                    |
| `parent`            | `QWidget \| None` | `None`       | Qt 父对象                                    |

除 `length` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                  | 所属类        | 说明               |
| ------------------------------------------------------------------------------------- | ------------- | ------------------ |
| `value()` / `set_value(value)`                                                        | `InputOtp`    | 值读写，过滤并截断 |
| `set_length(length)` / `set_allowed_keys(pattern)`                                    | `InputOtp`    | 段数与过滤规则     |
| `set_variant(variant)` / `set_color(color)` / `set_size(size)` / `set_radius(radius)` | `InputOtp`    | 外观档位           |
| `set_description(description)` / `set_error_message(error_message)`                   | `InputOtp`    | 文案更新           |
| `set_text_align(align)` / `set_type(type)`                                            | `InputOtp`    | 对齐与输入类型     |
| `set_read_only(read_only)` / `set_disabled(disabled)` / `set_invalid(invalid)`        | `InputOtp`    | 状态标记           |
| `set_disable_animation(disable)` / `set_theme(theme)`                                 | `InputOtp`    | 动画与主题         |
| `focus_input()` / `showEvent(event)`                                                  | `InputOtp`    | 聚焦与自动聚焦     |
| `set_focused(focused)` / `focusInEvent(event)` / `focusOutEvent(event)`               | `_SegmentRow` | 聚焦状态与光标     |
| `keyPressEvent(event)` / `insertFromMimeData(source)` / `mousePressEvent(event)`      | `_SegmentRow` | 键盘、粘贴与点击   |
| `seg_rect(idx)` / `row_size_hint()` / `paintEvent(event)`                             | `_SegmentRow` | 段几何与自绘       |

### 信号

| 信号            | 载荷  | 触发时机                                 |
| --------------- | ----- | ---------------------------------------- |
| `value_changed` | `str` | 值变化                                   |
| `text_changed`  | `str` | 值变化（对齐官方 `onChange` 的可用子集） |
| `completed`     | `str` | 值填满 `length` 位                       |
| `value_edited`  | `str` | 段行内部编辑                             |
| `caret_moved`   | —     | 光标位置变化                             |

### 可选值

| 档位表                        | 取值                                                |
| ----------------------------- | --------------------------------------------------- |
| `VALID_INPUT_OTP_VARIANTS`    | `flat` / `bordered` / `faded` / `underlined`        |
| `VALID_INPUT_OTP_SIZES`       | `sm` / `md` / `lg`（段边长 24 / 32 / 40，长名兼容） |
| `VALID_INPUT_OTP_RADII`       | `none` / `sm` / `md` / `lg` / `full`                |
| `VALID_INPUT_OTP_TEXT_ALIGNS` | `left` / `center` / `right`                         |
| `type`                        | `text` / `password`                                 |
| `theme`                       | `auto` / `light` / `dark`                           |

## 运行示例

- [`examples/input_otp/demo.py`](../../examples/input_otp/demo.py)：变体、语义色、尺寸、圆角、段数、描述、错误提示、只读、禁用、密码、文字对齐与错误态。
