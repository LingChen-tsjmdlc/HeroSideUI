# NumberInput —— 数字输入

`NumberInput` 继承 `Input` 的全部外框与外观 API，在其上增加数值层：右侧步进按钮、值域夹取、键盘与滚轮步进、格式化显示与 `value_changed` 信号。

## 本页内容

- [NumberInput —— 数字输入](#numberinput--数字输入)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [数值与受控](#数值与受控)
    - [值域限制](#值域限制)
    - [步进长度](#步进长度)
    - [步进按钮与滚轮](#步进按钮与滚轮)
    - [格式化选项](#格式化选项)
    - [变体与语义色](#变体与语义色)
    - [尺寸与圆角](#尺寸与圆角)
    - [标签位置与占位](#标签位置与占位)
    - [状态标记与文案](#状态标记与文案)
    - [前后内容与全宽](#前后内容与全宽)
    - [主题](#主题)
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
from hero_side_ui import NumberInput
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, NumberInput

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
amount = NumberInput(label="Amount", value=1024, min_value=0)
amount.value_changed.connect(lambda v: print("value:", v))
layout.addWidget(amount)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 数值与受控

`value` 是初始数值，`None` 为空；`value()` 返回 `float | None`（文本为空或不可解析时为 `None`），`set_value()` 设置数值（会夹取并格式化），`None` 等价清空。值变化发 `value_changed(object)`，可解析时发 `float`，空或非法时发 `None`。

```python
layout.addWidget(NumberInput(label="空值"))
layout.addWidget(NumberInput(label="有值", value=1024))
n = NumberInput(label="受控")
n.value_changed.connect(lambda v: print("changed:", v))
layout.addWidget(n)
n.set_value(3.14)
print(n.value())
n.set_value(None)
```

> 注意：非法文本会标红但不改写，空值步进从 0 或最近边界起步。

### 值域限制

`min_value` / `max_value` 默认 `None`，限定值域并夹取已有值；运行期用 `set_min_value()` / `set_max_value()` 更新并重新夹取。

```python
for lo, hi in ((None, None), (0, 100), (1000, 10000)):
    layout.addWidget(NumberInput(label=f"{lo}~{hi}", value=50,
                                 min_value=lo, max_value=hi))
n.set_min_value(0)
n.set_max_value(1000)
```

### 步进长度

`step` 默认 1.0，不能为 0（构造时抛 `ValueError`）；运行期用 `set_step()` 修改，同样不可为 0。

```python
for s in (0.5, 1, 10):
    layout.addWidget(NumberInput(label=f"step={s}", step=s))
n.set_step(0.25)
```

### 步进按钮与滚轮

`hide_stepper` 默认 `False`，为 `True` 时隐藏右侧步进按钮组（上下键与滚轮仍可步进）；`is_wheel_disabled` 默认 `False`，为 `True` 时关闭滚轮步进。运行期用 `set_hide_stepper()` 切换按钮显隐。

```python
layout.addWidget(NumberInput(label="默认", value=1))
layout.addWidget(NumberInput(label="隐藏按钮", hide_stepper=True,
                            description="仍可用上下键与滚轮步进"))
layout.addWidget(NumberInput(label="禁用滚轮", is_wheel_disabled=True))
n.set_hide_stepper(True)
```

### 格式化选项

`format_options` 接受格式化子集：`style`（`percent` / `currency`）、`currency`（货币代码）、`use_grouping`（千分位分组）、`minimum_fraction_digits`（最少小数位）等；`percent` 语义是值即显示数字。

```python
for opts in ({"style": "percent"},
             {"style": "currency", "currency": "CNY"},
             {"style": "currency", "currency": "USD"},
             {"use_grouping": False},
             {"minimum_fraction_digits": 2}):
    layout.addWidget(NumberInput(label=str(opts), value=1234.5,
                                 format_options=opts))
```

> 注意：未收录的货币代码回退为「代码 + 空格」前缀；货币符号覆盖全球主要支付货币。

### 变体与语义色

`variant` 取 `flat` / `faded` / `bordered` / `underlined`，默认 `flat`；`color` 取六档语义色，默认 `default`。这两项与 `Input` 同名同义。

```python
for v in ("flat", "faded", "bordered", "underlined"):
    layout.addWidget(NumberInput(label=v, variant=v))
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(NumberInput(label=c, color=c))
```

### 尺寸与圆角

`size` 取 `sm` / `md` / `lg`，默认 `md`；`radius` 默认 `None`（跟随尺寸默认圆角），可取圆角档位。步进按钮尺寸走专属档位表。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(NumberInput(label=s, size=s))
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(NumberInput(label=r, radius=r))
```

### 标签位置与占位

`label_placement` 取 `inside` / `outside` / `outside-left` / `outside-top`，默认 `inside`；`placeholder` 是占位文本。这两项与 `Input` 同名同义。

```python
for p in ("inside", "outside", "outside-left", "outside-top"):
    layout.addWidget(NumberInput(label="Amount", label_placement=p,
                                 placeholder="输入数值"))
```

### 状态标记与文案

`is_disabled` / `is_invalid` / `is_required` / `is_readonly` / `is_clearable` 默认 `False`，`description` 与 `error_message` 是辅助与错误文案；运行期用 `set_is_disabled()` / `set_is_readonly()` / `set_is_invalid()` 切换（显式标红覆盖自动标红），并联动步进按钮可用性。

```python
for name, kwargs in (("disabled", {"is_disabled": True}),
                     ("readonly", {"is_readonly": True}),
                     ("required", {"is_required": True}),
                     ("invalid", {"is_invalid": True,
                                   "error_message": "请输入合法数值"}),
                     ("clearable", {"is_clearable": True})):
    layout.addWidget(NumberInput(label=name, value=10, **kwargs))
```

### 前后内容与全宽

`start_content` / `end_content` 接受图标名或 `QWidget`，`on_start_content_click` / `on_end_content_click` 是字符串图标回调；`full_width` 默认 `True` 撑满父布局。

```python
from PySide6.QtWidgets import QLabel

for fw in (True, False):
    layout.addWidget(NumberInput(label="金额", full_width=fw,
                                 start_content="heroicons--currency-dollar-solid"))
layout.addWidget(NumberInput(label="带后导", end_content=QLabel("元")))
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；主题变化时步进按钮图标会重新着色。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(NumberInput(label=t, value=1, theme=t))
```

### 运行期更新

数值、值域、步进、按钮显隐、状态与外观都能运行期修改；外观 setter 继承 `Input`。

```python
n = NumberInput(label="初始")
n.set_value(100)
n.set_min_value(0)
n.set_max_value(1000)
n.set_step(5)
n.set_hide_stepper(False)
n.set_is_disabled(False)
n.set_is_readonly(False)
n.set_is_invalid(False)
n.set_color("primary")
n.set_variant("bordered")
n.set_size("lg")
n.set_radius("full")
n.set_theme("dark")
print(n.value())
```

## 状态、键盘与焦点

- `eventFilter()` 拦截输入框的上下键、Esc 与滚轮：上下键按 `step` 步进，Esc 清空，**滚轮仅在聚焦时步进**（`is_wheel_disabled=True` 关闭）。
- `value_changed(object)` 在值变化时发 `float`，空或非法文本时发 `None`；非法文本标红但不改写，由 `_user_invalid` 保护用户显式标红。
- 步进按钮在 `disabled` / `readonly` 时禁用；`_StepperButton` 的 hover 与按压用透明度反馈，主题变化会重新渲染 SVG 图标。
- `stepped(int)` 是步进器的内部方向信号；`set_is_invalid()` 记录用户显式标红，覆盖自动标红。
- `theme="auto"` 时跟随 `ThemeProvider`，全局亮暗切换会同步外框与步进按钮配色。

## 行为与边界

- 继承 `Input` 全部 API；`_object_name` 覆写为 `heroNumberInput`，步进器插在 wrapper 布局末尾。
- `step` 不可为 0（构造与 `set_step()` 都会抛 `ValueError`）；步进累积的浮点误差会收敛到固定小数位。
- 空值步进从 0 或最近边界起步；`set_value()` 会夹取到值域并格式化，`None` 清空。
- `set_min_value()` / `set_max_value()` 会重新夹取已有值；非法文本标红不改写。
- `percent` 语义为值即显示数字；货币符号未收录时回退「代码 + 空格」前缀。
- `min_width` 走专属档位表，避免嵌套布局缓存构造期旧值；`hide_stepper` 只隐藏按钮组，不影响上下键与滚轮步进。
- `set_button_size()` 在 `outside` 系标签位置下缩小按钮，`set_buttons_enabled()` 联动禁用/只读态。

## API

### 构造参数

| 参数                     | 类型                     | 默认值      | 说明                                         |
| ------------------------ | ------------------------ | ----------- | -------------------------------------------- |
| `label`                  | `str`                    | `""`        | 标签文本                                     |
| `value`                  | `float \| None`          | `None`      | 初始数值，`None` 为空                        |
| `placeholder`            | `str`                    | `""`        | 占位文本                                     |
| `variant`                | `str`                    | `"flat"`    | `flat` / `faded` / `bordered` / `underlined` |
| `color`                  | `str`                    | `"default"` | 语义色                                       |
| `size`                   | `str`                    | `"md"`      | `sm` / `md` / `lg`                           |
| `radius`                 | `str \| None`            | `None`      | 圆角档位                                     |
| `label_placement`        | `str`                    | `"inside"`  | 四种标签位置                                 |
| `min_value`              | `float \| None`          | `None`      | 值域下界                                     |
| `max_value`              | `float \| None`          | `None`      | 值域上界                                     |
| `step`                   | `float`                  | `1.0`       | 步进长度，不可为 0                           |
| `hide_stepper`           | `bool`                   | `False`     | 隐藏右侧步进按钮组                           |
| `is_wheel_disabled`      | `bool`                   | `False`     | 关闭滚轮步进                                 |
| `format_options`         | `dict \| None`           | `None`      | 格式化子集                                   |
| `is_disabled`            | `bool`                   | `False`     | 禁用                                         |
| `is_invalid`             | `bool`                   | `False`     | 错误态                                       |
| `is_required`            | `bool`                   | `False`     | 必填标记                                     |
| `is_readonly`            | `bool`                   | `False`     | 只读                                         |
| `is_clearable`           | `bool`                   | `False`     | 显示清除按钮                                 |
| `full_width`             | `bool`                   | `True`      | 横向撑满父布局                               |
| `description`            | `str`                    | `""`        | 辅助说明                                     |
| `error_message`          | `str`                    | `""`        | 错误提示                                     |
| `start_content`          | `str \| QWidget \| None` | `None`      | 前导内容                                     |
| `end_content`            | `str \| QWidget \| None` | `None`      | 后导内容                                     |
| `on_start_content_click` | `Callable \| None`       | `None`      | 前导图标回调                                 |
| `on_end_content_click`   | `Callable \| None`       | `None`      | 后导图标回调                                 |
| `theme`                  | `str`                    | `"auto"`    | `auto` / `light` / `dark`                    |
| `parent`                 | `QWidget \| None`        | `None`      | Qt 父对象                                    |

### 公共方法

| 方法                                                                                                                        | 所属类           | 说明                    |
| --------------------------------------------------------------------------------------------------------------------------- | ---------------- | ----------------------- |
| `value()` / `set_value(value)`                                                                                              | `NumberInput`    | 数值读写，夹取并格式化  |
| `set_step(step)` / `set_min_value(min_value)` / `set_max_value(max_value)`                                                  | `NumberInput`    | 步进与值域              |
| `set_hide_stepper(hide)`                                                                                                    | `NumberInput`    | 步进按钮显隐            |
| `set_is_disabled(disabled)` / `set_is_readonly(readonly)` / `set_is_invalid(invalid)`                                       | `NumberInput`    | 状态标记                |
| `eventFilter(obj, event)`                                                                                                   | `NumberInput`    | 上下键 / Esc / 滚轮步进 |
| `set_icon_color(color)` / `enterEvent(event)` / `leaveEvent(event)` / `mousePressEvent(event)` / `mouseReleaseEvent(event)` | `_StepperButton` | 图标着色与交互反馈      |
| `set_buttons_enabled(enabled)` / `set_button_size(button_size)`                                                             | `_NumberStepper` | 按钮可用性与尺寸        |
| `set_color` / `set_variant` / `set_size` / `set_radius` / `set_theme` 等                                                    | `Input`          | 继承的外框 API          |

### 信号

| 信号                                                         | 载荷                        | 触发时机                    |
| ------------------------------------------------------------ | --------------------------- | --------------------------- |
| `value_changed`                                              | `object`（`float \| None`） | 值变化，空或非法时为 `None` |
| `stepped`                                                    | `int`                       | 步进器方向（内部）          |
| `text_changed` / `editing_finished` / `returned` / `cleared` | 见 `Input`                  | 继承的输入框信号            |

### 可选值

| 档位表            | 取值                                                                                       |
| ----------------- | ------------------------------------------------------------------------------------------ |
| `variant`         | `flat` / `faded` / `bordered` / `underlined`                                               |
| `color`           | `default` / `primary` / `secondary` / `success` / `warning` / `danger`                     |
| `size` / `radius` | `sm` / `md` / `lg`；`none` / `sm` / `md` / `lg` / `full`                                   |
| `label_placement` | `inside` / `outside` / `outside-left` / `outside-top`                                      |
| `format_options`  | `style`（`percent` / `currency`）/ `currency` / `use_grouping` / `minimum_fraction_digits` |
| `theme`           | `auto` / `light` / `dark`                                                                  |

## 运行示例

- [`examples/number_input/demo.py`](../../examples/number_input/demo.py)：禁用、只读、必填、变体、标签位置、前后内容、描述与错误提示、受控、值域、步进、隐藏步进器与格式化选项。
