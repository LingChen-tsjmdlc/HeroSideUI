# DatePicker —— 日期选择器

`DatePicker` 在 `DateInput` 的分段输入上注入日历按钮，点击弹出 `Calendar` 选择日期并写回输入框；`DateRangePicker` 用双段输入与 `RangeCalendar` 做范围选择，两次点击选起止、期间 hover 实时预览。

## 本页内容

- [DatePicker —— 日期选择器](#datepicker--日期选择器)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [值与占位](#值与占位)
    - [变体与语义色](#变体与语义色)
    - [尺寸与圆角](#尺寸与圆角)
    - [标签位置](#标签位置)
    - [时间粒度与小时制](#时间粒度与小时制)
    - [值域与不可用日期](#值域与不可用日期)
    - [区域与历法](#区域与历法)
    - [输入状态标记](#输入状态标记)
    - [日历按钮位置](#日历按钮位置)
    - [可见月数与翻页](#可见月数与翻页)
    - [月年选择器与周起点](#月年选择器与周起点)
    - [日历自定义内容](#日历自定义内容)
    - [弹层位置与动画](#弹层位置与动画)
    - [范围选择器](#范围选择器)
    - [手动开关与运行期更新](#手动开关与运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [DatePicker 构造参数](#datepicker-构造参数)
    - [DateRangePicker 差异参数](#daterangepicker-差异参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

`DateRangePicker` 是范围选择变体，一并导出；值类型与构造函数来自日期模块。

```python
from hero_side_ui import DatePicker, DateRangePicker, parse_date, today
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import DatePicker, HeroSideUIProvider, parse_date

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

picker = DatePicker(label="Birth date", value=parse_date("2000-01-01"))
picker.value_changed.connect(lambda v: print("value:", v))
layout.addWidget(picker)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 值与占位

`value` 是初始值，`placeholder_value` 是占位段增减的起点值；`value()` 返回 `DateTimeValue | None`，`set_value()` 同步输入框与日历并发出 `value_changed(object)`。

```python
layout.addWidget(DatePicker(label="有值", value=parse_date("2000-01-01")))
layout.addWidget(DatePicker(label="占位", placeholder_value=parse_date("1995-11-06")))
p = DatePicker(label="受控")
p.value_changed.connect(lambda v: print("changed:", v))
layout.addWidget(p)
p.set_value(today())
print(p.value())
```

### 变体与语义色

`variant` 取 `flat` / `bordered` / `faded` / `underlined`，默认 `flat`；`color` 取六档语义色，默认 `default`。

```python
for v in ("flat", "bordered", "faded", "underlined"):
    layout.addWidget(DatePicker(label=v, variant=v))
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(DatePicker(label=c, color=c))
```

### 尺寸与圆角

`size` 取 `sm` / `md` / `lg`，默认 `md`；`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `None`。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(DatePicker(label=s, size=s))
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(DatePicker(label=r, radius=r))
```

### 标签位置

`label_placement` 取 `inside` / `outside` / `outside-left` / `outside-top`，默认 `inside`。

```python
for p in ("inside", "outside", "outside-left", "outside-top"):
    layout.addWidget(DatePicker(label="Birth date", label_placement=p))
```

### 时间粒度与小时制

`granularity` 取 `day` / `hour` / `minute` / `second`，默认 `day`；`hour_cycle` 取 12 / 24、`None` 跟随 locale；`hide_time_zone` 默认 `False`，`should_force_leading_zeros` 默认 `True`。这些参数透传给内部 `DateInput`。

```python
for g in ("day", "hour", "minute", "second"):
    layout.addWidget(DatePicker(label=g, granularity=g))
for hc in (12, 24):
    layout.addWidget(DatePicker(label=f"hour_cycle={hc}", granularity="minute", hour_cycle=hc))
```

### 值域与不可用日期

`min_value` / `max_value` 限定可选范围；`is_date_unavailable` 接受 `fn(CalendarDate) -> bool`，返回 `True` 的日期在弹层日历中不可选（显示删除线）。

```python
from hero_side_ui import CalendarDate

layout.addWidget(DatePicker(label="值域", min_value=parse_date("2024-01-01"),
                            max_value=parse_date("2024-12-31")))
layout.addWidget(DatePicker(label="排除周末",
                            is_date_unavailable=lambda d: d.weekday in (1, 7)))
```

### 区域与历法

`locale` 默认 `en_US`，`calendar` 默认 `gregorian`，透传给内部 `DateInput` 决定段序与日历历法。

```python
for loc in ("en_US", "de_DE", "zh_CN"):
    layout.addWidget(DatePicker(label=loc, locale=loc))
for cal in ("gregorian", "japanese", "buddhist"):
    layout.addWidget(DatePicker(label=cal, calendar=cal))
```

### 输入状态标记

`is_disabled` / `is_invalid` / `is_required` / `is_readonly` 均默认 `False`；`description` 与 `error_message` 是辅助与错误文案；`full_width` 默认 `True`。运行期用 `set_is_disabled()` / `is_disabled()` 切换与读取禁用态。

```python
for name, kwargs in (("disabled", {"is_disabled": True}),
                     ("readonly", {"is_readonly": True}),
                     ("required", {"is_required": True}),
                     ("invalid", {"is_invalid": True, "error_message": "请输入合法日期"})):
    layout.addWidget(DatePicker(label=name, **kwargs))
layout.addWidget(DatePicker(label="带说明", description="用于生成生日提醒"))
```

### 日历按钮位置

`selector_button_placement` 取 `start` / `end`，默认 `end`，决定日历图标按钮插在输入框前导还是后导槽位。

```python
for p in ("start", "end"):
    layout.addWidget(DatePicker(label=p, selector_button_placement=p))
```

### 可见月数与翻页

`visible_months` 默认 1（范围选择器默认 2），`first_day_of_week` 默认 `None` 跟随 locale，`weekday_style` 默认 `narrow`，`page_behavior` 默认 `visible`；这些参数透传给弹层 `Calendar`。

```python
for n in (1, 2, 3):
    layout.addWidget(DatePicker(label=f"months={n}", visible_months=n))
for pb in ("visible", "single"):
    layout.addWidget(DatePicker(label=pb, visible_months=2, page_behavior=pb))
for ws in ("narrow", "short", "long"):
    layout.addWidget(DatePicker(label=ws, weekday_style=ws))
```

### 月年选择器与周起点

`show_month_and_year_pickers` 默认 `False`（范围选择器默认 `True`），`calendar_header_default_expanded` 默认 `False` 控制初始展开；`first_day_of_week` 可指定 `sun` / `mon` 等。

```python
for show in (False, True):
    layout.addWidget(DatePicker(label=f"pickers={show}",
                                show_month_and_year_pickers=show,
                                calendar_header_default_expanded=show))
for start in (None, "mon", "sat"):
    layout.addWidget(DatePicker(label=f"week_start={start}", first_day_of_week=start))
```

### 日历自定义内容

`calendar_top_content` / `calendar_bottom_content` 接受任意 `QWidget`，放在弹层日历的头部上方或网格下方。

```python
from PySide6.QtWidgets import QLabel

layout.addWidget(DatePicker(label="自定义日历",
                            calendar_top_content=QLabel("选择日期"),
                            calendar_bottom_content=QLabel("共 12 个月可选")))
```

### 弹层位置与动画

`popover_placement` 默认 `bottom-start` 决定弹层方位；`disable_animation` 关闭弹层过渡；`theme` 取 `auto` / `light` / `dark`，默认 `auto`。

```python
for p in ("bottom-start", "top-start", "bottom-end"):
    layout.addWidget(DatePicker(label=p, popover_placement=p))
layout.addWidget(DatePicker(label="无动画", disable_animation=True))
for t in ("auto", "light", "dark"):
    layout.addWidget(DatePicker(label=t, theme=t))
```

### 范围选择器

`DateRangePicker` 用 `start_value` / `end_value` 设初始范围，`separator` 默认 `–` 是双段之间的分隔符；内部 `RangeCalendar` 第一次点击选起点、第二次选终点，期间 hover 实时预览高亮范围。`value()` / `set_range_value()` / `set_value()` 读写范围。

```python
rp = DateRangePicker(
    label="带初始范围",
    start_value=parse_date("2024-04-01"),
    end_value=parse_date("2024-04-10"),
    full_width=False,
)
rp.value_changed.connect(lambda v: print("range:", v))
layout.addWidget(rp)
print(rp.value())
rp.set_range_value((parse_date("2024-05-01"), parse_date("2024-05-10")))
```

### 手动开关与运行期更新

`open_calendar()` / `close_calendar()` / `is_calendar_open()` 控制与读取弹层；`date_input()` / `calendar_widget()` 暴露内部组件，`DateRangePicker.date_field()` 暴露双段输入框。

```python
p = DatePicker(label="初始")
p.set_value(parse_date("2024-04-04"))
p.set_is_disabled(False)
p.open_calendar()
print(p.is_calendar_open(), p.date_input(), p.calendar_widget())
p.close_calendar()
```

## 状态、键盘与焦点

- 分段输入部分继承 `DateInput` 的键盘交互：上下键增减段值、左右键跳段、数字逐位输入、滚轮在段持有焦点时增减。
- 日历弹层由 `Popover` 承载，首次显示后安排一次空闲预热（`LazyCalendarPanelMixin`），弹层内 `Calendar` 支持方向键导航与 `Esc` 收起。
- `value_changed(object)` 在值提交时发出；`DateRangePicker` 另有 `range_changed(object)` 汇报范围变化。
- `open_calendar()` 在禁用态下被忽略；`set_is_disabled()` 会联动日历按钮与弹层。
- `theme="auto"` 时跟随 `ThemeProvider`，全局亮暗切换会同步输入框与弹层日历。

## 行为与边界

- `DatePicker` 是 `DateInput` + 日历按钮 + `Popover(Calendar)` 组合体；输入参数透传给 `DateInput`，日历参数透传给 `Calendar`，弹层参数透传给 `Popover`。
- `show_month_and_year_pickers` 仅在单月模式生效；`visible_months` 取 1~3（范围选择器默认 2）。
- 越界值标红但不改写；`is_date_unavailable` 只影响弹层日历的可选日期。
- `DateRangePicker` 的 `visible_months` 默认 2、`show_month_and_year_pickers` 默认 `True`，与单选版默认值不同。
- `date_input()` / `calendar_widget()` / `date_field()` 暴露内部组件，修改它们的状态属于绕过高层 API，需自行保证同步。
- 弹层日历按需创建，可超出窗口或对话框。默认向下展开，接近屏幕边缘时自动避让。`open_calendar()` 在组件禁用时不生效。

## API

### DatePicker 构造参数

| 参数                                                         | 类型                                     | 默认值           | 说明                                         |
| ------------------------------------------------------------ | ---------------------------------------- | ---------------- | -------------------------------------------- |
| `label`                                                      | `str`                                    | `""`             | 标签文本                                     |
| `value`                                                      | `DateTimeValue \| None`                  | `None`           | 初始值                                       |
| `placeholder_value`                                          | `DateTimeValue \| None`                  | `None`           | 占位段增减起点                               |
| `variant`                                                    | `str`                                    | `"flat"`         | `flat` / `bordered` / `faded` / `underlined` |
| `color`                                                      | `str`                                    | `"default"`      | 语义色                                       |
| `size`                                                       | `str`                                    | `"md"`           | `sm` / `md` / `lg`                           |
| `radius`                                                     | `str \| None`                            | `None`           | 圆角档位                                     |
| `label_placement`                                            | `str`                                    | `"inside"`       | 四种标签位置                                 |
| `granularity`                                                | `str`                                    | `"day"`          | `day` / `hour` / `minute` / `second`         |
| `hour_cycle`                                                 | `int \| None`                            | `None`           | 12 / 24                                      |
| `hide_time_zone`                                             | `bool`                                   | `False`          | 隐藏时区段                                   |
| `should_force_leading_zeros`                                 | `bool`                                   | `True`           | 数字段补前导零                               |
| `min_value` / `max_value`                                    | `DateTimeValue \| None`                  | `None`           | 值域边界                                     |
| `locale`                                                     | `str`                                    | `"en_US"`        | ICU locale                                   |
| `calendar`                                                   | `str`                                    | `"gregorian"`    | ICU 历法标识                                 |
| `is_disabled` / `is_invalid` / `is_required` / `is_readonly` | `bool`                                   | `False`          | 状态标记                                     |
| `full_width`                                                 | `bool`                                   | `True`           | 横向撑满父布局                               |
| `description` / `error_message`                              | `str`                                    | `""`             | 辅助说明 / 错误提示                          |
| `selector_button_placement`                                  | `str`                                    | `"end"`          | `start` / `end`                              |
| `visible_months`                                             | `int`                                    | `1`              | 并排可见月数                                 |
| `first_day_of_week`                                          | `str \| None`                            | `None`           | 周起点                                       |
| `weekday_style`                                              | `str`                                    | `"narrow"`       | `narrow` / `short` / `long`                  |
| `page_behavior`                                              | `str`                                    | `"visible"`      | `visible` / `single`                         |
| `show_month_and_year_pickers`                                | `bool`                                   | `False`          | 月/年选择器（仅单月）                        |
| `is_date_unavailable`                                        | `Callable[[CalendarDate], bool] \| None` | `None`           | 不可用日期判定                               |
| `calendar_top_content` / `calendar_bottom_content`           | `QWidget \| None`                        | `None`           | 日历自定义内容                               |
| `calendar_header_default_expanded`                           | `bool`                                   | `False`          | 初始展开选择器                               |
| `popover_placement`                                          | `str`                                    | `"bottom-start"` | 弹层方位                                     |
| `disable_animation`                                          | `bool`                                   | `False`          | 关闭弹层动画                                 |
| `theme`                                                      | `str`                                    | `"auto"`         | `auto` / `light` / `dark`                    |
| `parent`                                                     | `QWidget \| None`                        | `None`           | Qt 父对象                                    |

### DateRangePicker 差异参数

| 参数                          | 类型                    | 默认值 | 说明                           |
| ----------------------------- | ----------------------- | ------ | ------------------------------ |
| `start_value` / `end_value`   | `DateTimeValue \| None` | `None` | 范围起止值，替代单选的 `value` |
| `separator`                   | `str`                   | `"–"`  | 双段输入之间的分隔符           |
| `visible_months`              | `int`                   | `2`    | 范围选择器默认并排两月         |
| `show_month_and_year_pickers` | `bool`                  | `True` | 范围选择器默认开启             |

其余参数与 `DatePicker` 同名同义。

### 公共方法

| 方法                                                          | 所属类                   | 说明                               |
| ------------------------------------------------------------- | ------------------------ | ---------------------------------- |
| `value()` / `set_value(value)`                                | `DatePicker`             | 值读写，同步输入框与日历           |
| `set_is_disabled(disabled)` / `is_disabled()`                 | `DatePicker`             | 禁用态读写，联动按钮与弹层         |
| `open_calendar()` / `close_calendar()` / `is_calendar_open()` | `DatePicker`             | 弹层开关与状态                     |
| `date_input()` / `calendar_widget()`                          | `DatePicker`             | 暴露内部 `DateInput` 与 `Calendar` |
| `value()` / `set_value(value)` / `set_range_value(value)`     | `DateRangePicker`        | 范围值读写                         |
| `set_is_disabled(disabled)` / `is_disabled()`                 | `DateRangePicker`        | 禁用态读写                         |
| `open_calendar()` / `close_calendar()` / `is_calendar_open()` | `DateRangePicker`        | 弹层开关与状态                     |
| `date_field()`                                                | `DateRangePicker`        | 暴露内部双段输入框                 |
| `range_value()` / `set_range_value(value)` / `clear()`        | `_RangeDateField`        | 范围值读写与清空                   |
| `showEvent(event)`                                            | `LazyCalendarPanelMixin` | 首次显示后安排空闲预热             |

### 信号

| 信号            | 载荷                                         | 触发时机           |
| --------------- | -------------------------------------------- | ------------------ |
| `value_changed` | `object`（`DateTimeValue \| None` 或范围值） | 值提交时           |
| `range_changed` | `object`                                     | 双段输入范围变化时 |

### 可选值

| 档位表                            | 取值                                                                   |
| --------------------------------- | ---------------------------------------------------------------------- |
| `variant`                         | `flat` / `bordered` / `faded` / `underlined`                           |
| `color`                           | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `size` / `radius`                 | `sm` / `md` / `lg`；`none` / `sm` / `md` / `lg` / `full`               |
| `label_placement`                 | `inside` / `outside` / `outside-left` / `outside-top`                  |
| `granularity`                     | `day` / `hour` / `minute` / `second`                                   |
| `selector_button_placement`       | `start` / `end`                                                        |
| `weekday_style` / `page_behavior` | `narrow` / `short` / `long`；`visible` / `single`                      |
| `theme`                           | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/date_picker/demo.py`](../../examples/date_picker/demo.py)：单选与范围选择、状态标记、变体、语义色、尺寸、圆角、标签位置、按钮位置、日历配置、值域与受控值。
