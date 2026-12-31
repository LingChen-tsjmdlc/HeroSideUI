# TimeInput —— 时间输入

`TimeInput` 是分段时间输入，只含时、分、秒、AM/PM 与时区段；它继承 `DateInput` 并共享全部公共 API，通过覆写类属性把粒度限定在时间档、默认显示到分钟。

## 本页内容

- [TimeInput —— 时间输入](#timeinput--时间输入)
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
    - [时刻范围](#时刻范围)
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
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import TimeInput, now, parse_datetime, parse_zoned_datetime
```

值类型是 `DateTimeValue`；`now()` / `parse_datetime()` / `parse_zoned_datetime()` 等配套构造函数用于生成值、占位值与边界值。

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, TimeInput, parse_datetime

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

field = TimeInput(label="Event time", value=parse_datetime("2024-04-04T09:30:00"))
field.value_changed.connect(lambda v: print("value:", v))
layout.addWidget(field)

window.show()
sys.exit(app.exec())
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与 `field`。

## 用法

### 值与占位

`value` 是初始值，`None` 为全占位；`placeholder_value` 是占位时各段增减的起点值，未传时取当前时刻并剥掉时区，避免默认渲染出时区段。`value()` 返回 `DateTimeValue | None`（有段未填时返回 `None`），`set_value()` 受控赋值，`clear()` 清空所有段并发出 `None`。

```python
from hero_side_ui import now, parse_zoned_datetime

layout.addWidget(TimeInput(label="占位"))
layout.addWidget(TimeInput(label="指定占位", placeholder_value=now("America/New_York")))
layout.addWidget(TimeInput(label="带时区值",
                           value=parse_zoned_datetime("2022-11-07T00:45[America/Los_Angeles]")))
field.value_changed.connect(lambda v: print("changed:", v))
field.set_value(parse_datetime("2024-04-04T18:45:00"))
print(field.value())
field.clear()
```

### 变体

`variant` 默认 `"flat"`，取 `flat` / `bordered` / `faded` / `underlined`，外框形态复用 `Input` 的样式决策。

```python
for v in ("flat", "bordered", "faded", "underlined"):
    layout.addWidget(TimeInput(label=v, variant=v))
```

### 语义色

`color` 默认 `"default"`，取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(TimeInput(label=c, color=c))
```

### 尺寸与圆角

`size` 默认 `"md"`，取 `sm` / `md` / `lg`；`radius` 默认 `None`（跟随尺寸默认圆角），可取 `none` / `sm` / `md` / `lg` / `full`。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(TimeInput(label=s, size=s))
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(TimeInput(label=r, radius=r))
```

### 标签位置

`label_placement` 默认 `"inside"`，取 `inside` / `outside` / `outside-left` / `outside-top`。

```python
for p in ("inside", "outside", "outside-left", "outside-top"):
    layout.addWidget(TimeInput(label="Event time", label_placement=p))
```

### 时间粒度

`granularity` 默认 `"minute"`，只取 `hour` / `minute` / `second`，决定显示到哪个时间单位；`day` 等日期粒度会抛 `ValueError`。运行期用 `set_granularity()` 切换并重建段序。

```python
for g in ("hour", "minute", "second"):
    layout.addWidget(TimeInput(label=g, granularity=g,
                               value=parse_datetime("2024-04-04T18:45:00")))
layout.addWidget(TimeInput(label="Second (empty)", granularity="second"))
```

### 小时制与时区

`hour_cycle` 取 `12` / `24`，`None` 跟随 locale；`hide_time_zone` 默认 `False`，为 `True` 时隐藏时区段。运行期用 `set_hour_cycle()` / `set_hide_time_zone()` 切换并重建段序。

```python
for hc in (12, 24, None):
    layout.addWidget(TimeInput(label=f"hour_cycle={hc}", hour_cycle=hc))
for hide in (False, True):
    layout.addWidget(TimeInput(label=f"hide_time_zone={hide}", hide_time_zone=hide,
                               granularity="second"))
```

### 前导零

`should_force_leading_zeros` 默认 `True`，数字段补前导零。

```python
for flag in (True, False):
    layout.addWidget(TimeInput(label=f"leading_zeros={flag}",
                               should_force_leading_zeros=flag))
```

### 时刻范围

`min_value` / `max_value` 是值域边界，只比较时刻部分（时、分、秒），与日期无关；越界值会标红但不改写，越界的初始值本身也会置 invalid。运行期用 `set_min_value()` / `set_max_value()` 更新并刷新视觉。

```python
layout.addWidget(TimeInput(label="不早于 09:00",
                           value=parse_datetime("2024-04-04T08:00:00"),
                           min_value=parse_datetime("2000-01-01T09:00:00")))
layout.addWidget(TimeInput(label="不晚于 18:00",
                           value=parse_datetime("2024-04-04T20:00:00"),
                           max_value=parse_datetime("2000-01-01T18:00:00")))
```

### 区域与历法

`locale` 是 ICU locale 字符串，默认 `en_US`；`calendar` 是 ICU 历法标识，默认 `gregorian`。切换任一项都会重建段序，例如不同 locale 下的时分秒排列与 AM/PM 位置不同。

```python
for loc in ("en_US", "de_DE", "ja_JP", "zh_CN"):
    layout.addWidget(TimeInput(label=loc, locale=loc))
for cal in ("gregorian", "japanese", "buddhist"):
    layout.addWidget(TimeInput(label=cal, calendar=cal))
```

### 输入状态标记

`is_disabled` / `is_invalid` / `is_required` / `is_readonly` 均默认 `False`；`is_invalid` 是外部强制错误态，优先于按值域自动判定。运行期有对应的 `set_is_*()` 与 `is_disabled()`。

```python
for name, kwargs in (("disabled", {"is_disabled": True}),
                     ("readonly", {"is_readonly": True}),
                     ("required", {"is_required": True}),
                     ("invalid", {"is_invalid": True})):
    layout.addWidget(TimeInput(label=name, value=parse_datetime("2024-04-04T09:30:00"), **kwargs))
```

### 描述与错误提示

`description` 是辅助说明，`error_message` 是错误提示文本；运行期用 `set_description()` / `set_error_message()` 更新。

```python
layout.addWidget(TimeInput(label="Event time", description="请填写活动开始时间"))
layout.addWidget(TimeInput(label="Event time", is_invalid=True,
                           error_message="请输入合法时间"))
```

### 前后内容

`start_content` / `end_content` 接受图标名或 `QWidget`，`on_start_content_click` / `on_end_content_click` 是字符串图标的点击回调；运行期用 `set_start_content()` / `set_end_content()` 更新。

```python
from PySide6.QtWidgets import QLabel

layout.addWidget(TimeInput(label="起始图标", start_content="heroicons--clock"))
layout.addWidget(TimeInput(label="结束内容", end_content=QLabel("*"),
                           on_end_content_click=lambda: print("clicked")))
```

### 全宽与主题

`full_width` 默认 `True` 撑满父布局；`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；`set_width()` 是 `setFixedWidth` 的便捷接口。

```python
layout.addWidget(TimeInput(label="全宽", full_width=True))
layout.addWidget(TimeInput(label="贴合内容", full_width=False))
for t in ("auto", "light", "dark"):
    layout.addWidget(TimeInput(label=t, theme=t))
```

### 运行期更新

值、段序、区域、外观与状态都能运行期修改，段序相关 setter 会重建段列表。

```python
field.set_value(parse_datetime("2024-04-04T09:30:00"))
field.set_granularity("second")
field.set_hour_cycle(24)
field.set_hide_time_zone(True)
field.set_locale("zh_CN")
field.set_calendar("gregorian")
field.set_min_value(parse_datetime("2000-01-01T09:00:00"))
field.set_max_value(parse_datetime("2000-01-01T18:00:00"))
field.set_color("primary")
field.set_variant("bordered")
field.set_size("lg")
field.set_radius("lg")
field.set_label_placement("outside")
field.set_is_invalid(False)
field.set_description("辅助说明")
field.set_error_message("")
field.set_width(320)
field.set_theme("dark")
```

## 状态、键盘与焦点

- 每个可编辑段是独立的焦点目标：上下键增减段值、删除键清空、左右键跳段、数字逐位输入、`a` / `p` 切 AM/PM；滚轮仅在段持有焦点时按方向增减。
- `set_readonly()` 让段仍可聚焦但拦截键盘编辑；`set_is_disabled()` 联动各段可聚焦性。
- `eventFilter()` 处理外框 hover 与 label 点击聚焦；段获得、失去焦点时上报宿主刷新视觉。
- `value_changed(object)` 在值变化时发出 `DateTimeValue | None`；`clear()` 会发出 `None`。
- `theme="auto"` 时注册到 `ThemeProvider`，同时注册到 `FontProvider`，全局字体变化会刷新段字号。

## 行为与边界

- `TimeInput` 通过覆写 `_object_name`、`_valid_granularities`、`_default_granularity` 与 `_include_date` 特化 `DateInput`，因此没有日期段，`granularity="day"` 抛 `ValueError`。
- `placeholder_value` 为空时取 `now()` 并剥掉时区，默认外观不含时区文本；显式传入带时区的占位值才会出现时区段。
- 段序由 ICU 按 `locale`、`calendar`、`granularity`、`hour_cycle`、`hide_time_zone` 推导，切换任一项都会重建段序。
- `min_value` / `max_value` 只约束时刻部分：`DateFieldState` 在时间专用模式下只比较时、分、秒三元组，边界值自带的日期不影响判定。
- 越界的初始值或输入会置 invalid 并标红，但不会自动改写成边界值；`is_invalid` 是外部强制错误态，优先于自动判定。
- `value()` 在有段未填时返回 `None`；`set_value()` 是受控赋值，`clear()` 回到占位态。
- 外框、清除按钮与样式决策复用共享字段实现，`SuggestedWidthMixin` 提供建议宽度，`full_width=False` 时回退建议宽度。
- 其余公共方法、信号与构造参数均与 `DateInput` 一致，`locale` 与 `calendar` 的非法标识行为由 ICU 决定。

## API

### 构造参数

| 参数                         | 类型                     | 默认值        | 说明                                                             |
| ---------------------------- | ------------------------ | ------------- | ---------------------------------------------------------------- |
| `label`                      | `str`                    | `""`          | 标签文本                                                         |
| `value`                      | `DateTimeValue \| None`  | `None`        | 初始值，`None` 为全占位                                          |
| `placeholder_value`          | `DateTimeValue \| None`  | `None`        | 占位时各段增减的起点值，未传时取当前时刻并剥掉时区               |
| `variant`                    | `str`                    | `"flat"`      | `flat` / `bordered` / `faded` / `underlined`                     |
| `color`                      | `str`                    | `"default"`   | 语义色                                                           |
| `size`                       | `str`                    | `"md"`        | `sm` / `md` / `lg`                                               |
| `radius`                     | `str \| None`            | `None`        | 圆角档位，缺省跟随尺寸                                           |
| `label_placement`            | `str`                    | `"inside"`    | `inside` / `outside` / `outside-left` / `outside-top`            |
| `granularity`                | `str \| None`            | `None`        | `hour` / `minute` / `second`，默认 `minute`，非法抛 `ValueError` |
| `hour_cycle`                 | `int \| None`            | `None`        | `12` / `24`，`None` 跟随 locale                                  |
| `hide_time_zone`             | `bool`                   | `False`       | 隐藏时区段                                                       |
| `should_force_leading_zeros` | `bool`                   | `True`        | 数字段补前导零                                                   |
| `min_value`                  | `DateTimeValue \| None`  | `None`        | 时刻下界                                                         |
| `max_value`                  | `DateTimeValue \| None`  | `None`        | 时刻上界                                                         |
| `locale`                     | `str`                    | `"en_US"`     | ICU locale 字符串                                                |
| `calendar`                   | `str`                    | `"gregorian"` | ICU 历法标识                                                     |
| `is_disabled`                | `bool`                   | `False`       | 禁用                                                             |
| `is_invalid`                 | `bool`                   | `False`       | 外部强制错误态                                                   |
| `is_required`                | `bool`                   | `False`       | 必填星号                                                         |
| `is_readonly`                | `bool`                   | `False`       | 只读                                                             |
| `full_width`                 | `bool`                   | `True`        | 横向撑满父布局                                                   |
| `description`                | `str`                    | `""`          | 描述文本                                                         |
| `error_message`              | `str`                    | `""`          | 错误提示文本                                                     |
| `start_content`              | `str \| QWidget \| None` | `None`        | 前置自定义内容                                                   |
| `end_content`                | `str \| QWidget \| None` | `None`        | 后置自定义内容                                                   |
| `on_start_content_click`     | `Callable \| None`       | `None`        | 前置图标点击回调                                                 |
| `on_end_content_click`       | `Callable \| None`       | `None`        | 后置图标点击回调                                                 |
| `theme`                      | `str`                    | `"auto"`      | `auto` / `light` / `dark`                                        |
| `parent`                     | `QWidget \| None`        | `None`        | Qt 父对象                                                        |

### 公共方法

| 方法                                                                                                                                  | 所属类         | 说明                         |
| ------------------------------------------------------------------------------------------------------------------------------------- | -------------- | ---------------------------- |
| `value()` / `set_value(value)` / `clear()`                                                                                            | `TimeInput`    | 值读写与清空                 |
| `set_granularity(granularity)` / `set_hour_cycle(hour_cycle)` / `set_hide_time_zone(hide)`                                            | `TimeInput`    | 段序相关配置                 |
| `set_locale(locale)` / `set_calendar(calendar)`                                                                                       | `TimeInput`    | 区域与历法切换               |
| `set_min_value(value)` / `set_max_value(value)`                                                                                       | `TimeInput`    | 时刻边界                     |
| `set_label(label)` / `set_description(description)` / `set_error_message(message)`                                                    | `TimeInput`    | 文案更新                     |
| `set_color(color)` / `set_variant(variant)` / `set_size(size)` / `set_radius(radius)` / `set_label_placement(placement)`              | `TimeInput`    | 外观档位                     |
| `is_disabled()` / `set_is_disabled(disabled)` / `set_is_invalid(invalid)` / `set_is_required(required)` / `set_is_readonly(readonly)` | `TimeInput`    | 状态标记                     |
| `set_start_content(content, on_click)` / `set_end_content(content, on_click)`                                                         | `TimeInput`    | 前后内容                     |
| `set_width(w)` / `set_theme(theme)`                                                                                                   | `TimeInput`    | 宽度与主题                   |
| `eventFilter(obj, event)`                                                                                                             | `TimeInput`    | 外框 hover 与 label 点击聚焦 |
| `seg_type()` / `min_digits()` / `set_editable(editable)` / `set_readonly(readonly)` / `apply_visual(...)`                             | `_DateSegment` | 段类型、位数与视觉           |
| `keyPressEvent(event)` / `wheelEvent(event)` / `focusInEvent(event)` / `focusOutEvent(event)`                                         | `_DateSegment` | 键盘、滚轮与焦点事件         |

### 信号

| 信号            | 载荷                                | 触发时机       |
| --------------- | ----------------------------------- | -------------- |
| `value_changed` | `object`（`DateTimeValue \| None`） | 值变化或清空时 |

### 可选值

| 档位表            | 取值                                                                   |
| ----------------- | ---------------------------------------------------------------------- |
| `granularity`     | `hour` / `minute` / `second`                                           |
| `variant`         | `flat` / `bordered` / `faded` / `underlined`                           |
| `color`           | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `size`            | `sm` / `md` / `lg`                                                     |
| `radius`          | `none` / `sm` / `md` / `lg` / `full` / `None`                          |
| `label_placement` | `inside` / `outside` / `outside-left` / `outside-top`                  |
| `hour_cycle`      | `12` / `24` / `None`                                                   |
| `theme`           | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/time_input/demo.py`](../../examples/time_input/demo.py)：禁用、只读、必填、变体、颜色、尺寸、标签位置、受控值、时区、粒度、时刻范围、隐藏时区与小时制。
