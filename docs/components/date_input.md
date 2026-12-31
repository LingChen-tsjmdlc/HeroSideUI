# DateInput —— 日期输入

`DateInput` 是分段日期输入：内部按 ICU 段序排列可聚焦的日期/时间/时区段，外框复用 `Input` 的样式决策；`TimeInput` 是它的特化子类。值类型是 `DateTimeValue`，配套的日期构造函数一并导出。

## 本页内容

- [DateInput —— 日期输入](#dateinput--日期输入)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [值与占位](#值与占位)
    - [变体](#变体)
    - [语义色](#语义色)
    - [尺寸与圆角](#尺寸与圆角)
    - [标签位置](#标签位置)
    - [时间粒度](#时间粒度)
    - [小时制与时区](#小时制与时区)
    - [前导零](#前导零)
    - [值域限制](#值域限制)
    - [区域与历法](#区域与历法)
    - [输入状态标记](#输入状态标记)
    - [描述与错误提示](#描述与错误提示)
    - [前后内容](#前后内容)
    - [全宽与主题](#全宽与主题)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [相关函数与可选值](#相关函数与可选值)
  - [运行示例](#运行示例)

## 安装与导入

`DateTimeValue` 是值类型；`now` / `today` / `parse_date` / `parse_datetime` / `parse_zoned_datetime` / `parse_absolute_to_local` 是配套构造函数。

```python
from hero_side_ui import DateInput, DateTimeValue, now, parse_date, today
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import DateInput, HeroSideUIProvider, parse_date

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

field = DateInput(label="Birth date", placeholder_value=parse_date("1995-11-06"))
field.value_changed.connect(lambda v: print("value:", v))
layout.addWidget(field)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 值与占位

`value` 是初始值，`None` 为全占位；`placeholder_value` 是占位时各段增减的起点值。`value()` 返回 `DateTimeValue | None`（有段未填时返回 `None`），`set_value()` 受控赋值并发 `value_changed(object)`，`clear()` 清空所有段并发出 `None`。

```python
from hero_side_ui import parse_date, parse_datetime

layout.addWidget(DateInput(label="占位", placeholder_value=parse_date("1995-11-06")))
layout.addWidget(DateInput(label="有值", value=parse_date("2024-04-04")))
f = DateInput(label="受控")
f.value_changed.connect(lambda v: print("changed:", v))
layout.addWidget(f)
f.set_value(parse_datetime("2024-04-04T10:30:00"))
print(f.value())
f.clear()
```

### 变体

`variant` 取 `flat` / `bordered` / `faded` / `underlined`，默认 `flat`，外框形态复用 `Input` 的样式决策。

```python
for v in ("flat", "bordered", "faded", "underlined"):
    layout.addWidget(DateInput(label=v, variant=v))
```

### 语义色

`color` 取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`，默认 `default`。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(DateInput(label=c, color=c))
```

### 尺寸与圆角

`size` 取 `sm` / `md` / `lg`，默认 `md`；`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `None`（跟随尺寸默认圆角）。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(DateInput(label=s, size=s))
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(DateInput(label=r, radius=r))
```

### 标签位置

`label_placement` 取 `inside` / `outside` / `outside-left` / `outside-top`，默认 `inside`。

```python
for p in ("inside", "outside", "outside-left", "outside-top"):
    layout.addWidget(DateInput(label="Birth date", label_placement=p))
```

### 时间粒度

`granularity` 取 `day` / `hour` / `minute` / `second`，默认 `day`（类属性 `_default_granularity`），决定显示到哪个时间单位；非法值抛 `ValueError`，运行期用 `set_granularity()` 切换并重建段序。

```python
for g in ("day", "hour", "minute", "second"):
    layout.addWidget(DateInput(label=g, granularity=g))
```

### 小时制与时区

`hour_cycle` 取 12 / 24，`None` 跟随 locale；`hide_time_zone` 默认 `False`，为 `True` 时隐藏时区段。运行期用 `set_hour_cycle()` / `set_hide_time_zone()` 切换并重建段序。

```python
for hc in (12, 24, None):
    layout.addWidget(DateInput(label=f"hour_cycle={hc}", granularity="minute", hour_cycle=hc))
for hide in (False, True):
    layout.addWidget(DateInput(label=f"hide_time_zone={hide}", granularity="second",
                               hide_time_zone=hide))
```

### 前导零

`should_force_leading_zeros` 默认 `True`，数字段补前导零。

```python
for flag in (True, False):
    layout.addWidget(DateInput(label=f"leading_zeros={flag}",
                               should_force_leading_zeros=flag))
```

### 值域限制

`min_value` / `max_value` 是值域边界；越界值会标红但**不改写**，越界的初始值本身也会置 invalid。运行期用 `set_min_value()` / `set_max_value()` 更新并刷新视觉。

```python
from hero_side_ui import parse_date

lo, hi = parse_date("2024-01-01"), parse_date("2024-12-31")
layout.addWidget(DateInput(label="限制范围", min_value=lo, max_value=hi,
                           value=parse_date("2025-01-01")))
```

### 区域与历法

`locale` 是 ICU locale 字符串，默认 `en_US`；`calendar` 是 ICU 历法标识，默认 `gregorian`。切换任一项都会重建段序（例如 `en_US` → `de_DE` 改变段顺序）。

```python
for loc in ("en_US", "de_DE", "ja_JP", "zh_CN"):
    layout.addWidget(DateInput(label=loc, locale=loc))
for cal in ("gregorian", "japanese", "buddhist"):
    layout.addWidget(DateInput(label=cal, calendar=cal))
```

### 输入状态标记

`is_disabled` / `is_invalid` / `is_required` / `is_readonly` 均默认 `False`；`is_invalid` 是外部强制错误态，优先于按值域自动判定。运行期有对应的 `set_is_*()` 与 `is_disabled()`。

```python
for name, kwargs in (("disabled", {"is_disabled": True}),
                     ("readonly", {"is_readonly": True}),
                     ("required", {"is_required": True}),
                     ("invalid", {"is_invalid": True})):
    layout.addWidget(DateInput(label=name, **kwargs))
```

### 描述与错误提示

`description` 是辅助说明，`error_message` 是错误提示文本；运行期用 `set_description()` / `set_error_message()` 更新。

```python
layout.addWidget(DateInput(label="Birth date", description="用于生成生日提醒"))
layout.addWidget(DateInput(label="Birth date", is_invalid=True,
                           error_message="请输入合法日期"))
```

### 前后内容

`start_content` / `end_content` 接受图标名或 `QWidget`，`on_start_content_click` / `on_end_content_click` 是字符串图标的点击回调；运行期用 `set_start_content()` / `set_end_content()` 更新。

```python
from PySide6.QtWidgets import QLabel

layout.addWidget(DateInput(label="日期", start_content="heroicons--calendar-solid"))
layout.addWidget(DateInput(label="日期", end_content=QLabel("*"),
                           on_end_content_click=lambda: print("clicked")))
```

### 全宽与主题

`full_width` 默认 `True` 撑满父布局；`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；`set_width()` 是 `setFixedWidth` 的便捷接口。

```python
layout.addWidget(DateInput(label="全宽", full_width=True))
layout.addWidget(DateInput(label="贴合内容", full_width=False))
for t in ("auto", "light", "dark"):
    layout.addWidget(DateInput(label=t, theme=t))
```

### 运行期更新

值、段序、区域、外观与状态都能运行期修改，段序相关 setter 会重建段列表。

```python
f = DateInput(label="初始")
f.set_value(parse_date("2024-04-04"))
f.set_granularity("minute")
f.set_hour_cycle(24)
f.set_hide_time_zone(True)
f.set_locale("zh_CN")
f.set_calendar("gregorian")
f.set_min_value(parse_date("2024-01-01"))
f.set_max_value(parse_date("2024-12-31"))
f.set_color("primary")
f.set_variant("bordered")
f.set_size("lg")
f.set_radius("lg")
f.set_label_placement("outside")
f.set_is_invalid(False)
f.set_description("辅助说明")
f.set_error_message("")
f.set_width(320)
f.set_theme("dark")
```

## 状态、键盘与焦点

- 每个可编辑段是独立的焦点目标：上下键增减段值、删除键清空、左右键跳段、数字逐位输入、`a` / `p` 切 AM/PM；滚轮仅在段持有焦点时按方向增减。
- `set_readonly()` 让段仍可聚焦但拦截键盘编辑；`set_is_disabled()` 联动各段可聚焦性。
- `eventFilter()` 处理外框 hover 与 label 点击聚焦；段获得/失去焦点时上报宿主刷新视觉。
- `value_changed(object)` 在值变化时发出 `DateTimeValue | None`；`clear()` 会发出 `None`。
- `theme="auto"` 时注册到 `ThemeProvider`，同时注册到 `FontProvider`；全局字体变化会刷新段字号。

## 行为与边界

- `granularity` 非法值抛 `ValueError`；`TimeInput` 通过覆写 `_valid_granularities` 等类属性特化，`granularity="day"` 对它非法。
- 段序由 ICU 按 `locale`、`calendar`、`granularity`、`hour_cycle`、`hide_time_zone` 推导，切换任一项都会重建段序。
- 越界的初始值或输入会置 invalid 并标红，但不会自动改写成边界值；`is_invalid` 是外部强制错误态，优先于自动判定。
- `value()` 在有段未填时返回 `None`；`set_value()` 是受控赋值，`clear()` 回到占位态。
- 外框、清除按钮与样式决策复用 `_shared.fields`，`SuggestedWidthMixin` 提供建议宽度，`full_width=False` 时回退建议宽度。
- `locale` 与 `calendar` 由 ICU 解析，非法标识的行为由 ICU 决定；`parse_*` 系列函数接受可选的 `identifier` 历法参数。

## API

### 构造参数

| 参数                         | 类型                     | 默认值        | 说明                                                      |
| ---------------------------- | ------------------------ | ------------- | --------------------------------------------------------- |
| `label`                      | `str`                    | `""`          | 标签文本                                                  |
| `value`                      | `DateTimeValue \| None`  | `None`        | 初始值，`None` 为全占位                                   |
| `placeholder_value`          | `DateTimeValue \| None`  | `None`        | 占位时各段增减的起点值                                    |
| `variant`                    | `str`                    | `"flat"`      | `flat` / `bordered` / `faded` / `underlined`              |
| `color`                      | `str`                    | `"default"`   | 语义色                                                    |
| `size`                       | `str`                    | `"md"`        | `sm` / `md` / `lg`                                        |
| `radius`                     | `str \| None`            | `None`        | 圆角档位，缺省跟随尺寸                                    |
| `label_placement`            | `str`                    | `"inside"`    | `inside` / `outside` / `outside-left` / `outside-top`     |
| `granularity`                | `str \| None`            | `None`        | `day` / `hour` / `minute` / `second`，非法抛 `ValueError` |
| `hour_cycle`                 | `int \| None`            | `None`        | 12 / 24，`None` 跟随 locale                               |
| `hide_time_zone`             | `bool`                   | `False`       | 隐藏时区段                                                |
| `should_force_leading_zeros` | `bool`                   | `True`        | 数字段补前导零                                            |
| `min_value`                  | `DateTimeValue \| None`  | `None`        | 值域下界                                                  |
| `max_value`                  | `DateTimeValue \| None`  | `None`        | 值域上界                                                  |
| `locale`                     | `str`                    | `"en_US"`     | ICU locale 字符串                                         |
| `calendar`                   | `str`                    | `"gregorian"` | ICU 历法标识                                              |
| `is_disabled`                | `bool`                   | `False`       | 禁用                                                      |
| `is_invalid`                 | `bool`                   | `False`       | 外部强制错误态                                            |
| `is_required`                | `bool`                   | `False`       | 必填星号                                                  |
| `is_readonly`                | `bool`                   | `False`       | 只读                                                      |
| `full_width`                 | `bool`                   | `True`        | 横向撑满父布局                                            |
| `description`                | `str`                    | `""`          | 描述文本                                                  |
| `error_message`              | `str`                    | `""`          | 错误提示文本                                              |
| `start_content`              | `str \| QWidget \| None` | `None`        | 前置自定义内容                                            |
| `end_content`                | `str \| QWidget \| None` | `None`        | 后置自定义内容                                            |
| `on_start_content_click`     | `Callable \| None`       | `None`        | 前置图标点击回调                                          |
| `on_end_content_click`       | `Callable \| None`       | `None`        | 后置图标点击回调                                          |
| `theme`                      | `str`                    | `"auto"`      | `auto` / `light` / `dark`                                 |
| `parent`                     | `QWidget \| None`        | `None`        | Qt 父对象                                                 |

### 公共方法

| 方法                                                                                                                                  | 所属类         | 说明                         |
| ------------------------------------------------------------------------------------------------------------------------------------- | -------------- | ---------------------------- |
| `value()` / `set_value(value)` / `clear()`                                                                                            | `DateInput`    | 值读写与清空                 |
| `set_granularity(granularity)` / `set_hour_cycle(hour_cycle)` / `set_hide_time_zone(hide)`                                            | `DateInput`    | 段序相关配置                 |
| `set_locale(locale)` / `set_calendar(calendar)`                                                                                       | `DateInput`    | 区域与历法切换               |
| `set_min_value(value)` / `set_max_value(value)`                                                                                       | `DateInput`    | 值域边界                     |
| `set_label(label)` / `set_description(description)` / `set_error_message(message)`                                                    | `DateInput`    | 文案更新                     |
| `set_color(color)` / `set_variant(variant)` / `set_size(size)` / `set_radius(radius)` / `set_label_placement(placement)`              | `DateInput`    | 外观档位                     |
| `is_disabled()` / `set_is_disabled(disabled)` / `set_is_invalid(invalid)` / `set_is_required(required)` / `set_is_readonly(readonly)` | `DateInput`    | 状态标记                     |
| `set_start_content(content, on_click)` / `set_end_content(content, on_click)`                                                         | `DateInput`    | 前后内容                     |
| `set_width(w)` / `set_theme(theme)`                                                                                                   | `DateInput`    | 宽度与主题                   |
| `eventFilter(obj, event)`                                                                                                             | `DateInput`    | 外框 hover 与 label 点击聚焦 |
| `seg_type()` / `min_digits()` / `set_editable(editable)` / `set_readonly(readonly)` / `apply_visual(...)`                             | `_DateSegment` | 段类型、位数与视觉           |
| `keyPressEvent(event)` / `wheelEvent(event)` / `focusInEvent(event)` / `focusOutEvent(event)`                                         | `_DateSegment` | 键盘、滚轮与焦点事件         |

### 信号

| 信号            | 载荷                                | 触发时机       |
| --------------- | ----------------------------------- | -------------- |
| `value_changed` | `object`（`DateTimeValue \| None`） | 值变化或清空时 |

### 相关函数与可选值

| 项                                                                                     | 取值 / 说明                                         |
| -------------------------------------------------------------------------------------- | --------------------------------------------------- |
| `VALID_GRANULARITIES`                                                                  | `day` / `hour` / `minute` / `second`                |
| `now(timezone, identifier)` / `today(identifier)`                                      | 当前时刻 / 今天                                     |
| `parse_date(text, identifier)` / `parse_datetime(text, identifier)`                    | 解析日期 / 日期时间文本                             |
| `parse_zoned_datetime(text, identifier)` / `parse_absolute_to_local(text, identifier)` | 解析带时区 / 绝对时间文本                           |
| `DateTimeValue`                                                                        | 值类型，供 `value` / `min_value` / `max_value` 使用 |
| `variant` / `size` / `radius` / `label_placement` / `color`                            | 见「可选值」相应小节                                |

## 运行示例

- [`examples/date_input/demo.py`](../../examples/date_input/demo.py)：禁用、只读、必填、变体、标签位置、前后内容、描述与错误提示、受控值、时区、粒度、值域、国际化历法与小时制。
