# Calendar —— 日历

`Calendar` 是单选日历，由日期状态机、头部翻页按钮、星期名条和日期网格组成；`RangeCalendar` 复用同一骨架做范围选择，`CalendarDate` 是日期值类型。支持值域限制、不可用日期、月/年选择器、多月并排与自定义内容。

## 本页内容

- [Calendar —— 日历](#calendar--日历)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [日期值与受控](#日期值与受控)
    - [语义色](#语义色)
    - [可选值域](#可选值域)
    - [不可用日期](#不可用日期)
    - [错误态与提示](#错误态与提示)
    - [禁用与只读](#禁用与只读)
    - [可见月数](#可见月数)
    - [翻页行为](#翻页行为)
    - [周起点与星期名样式](#周起点与星期名样式)
    - [月年选择器](#月年选择器)
    - [受控焦点](#受控焦点)
    - [自定义内容](#自定义内容)
    - [底色场景](#底色场景)
    - [历法与主题](#历法与主题)
    - [范围日历](#范围日历)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [Calendar 构造参数](#calendar-构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [相关类型与可选值](#相关类型与可选值)
  - [运行示例](#运行示例)

## 安装与导入

`RangeCalendar` 与 `CalendarDate` 一并导出：`RangeCalendar` 是范围选择变体，`CalendarDate` 是传给 `value` / `min_value` / `max_value` 的日期值类型。

```python
from hero_side_ui import Calendar, CalendarDate, RangeCalendar
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Calendar, CalendarDate, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

cal = Calendar(value=CalendarDate.today())
cal.change.connect(lambda d: print("selected:", d))
layout.addWidget(cal)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名，`today = CalendarDate.today()`。

## 用法

### 日期值与受控

`value` 是初始选中日期，`CalendarDate` 提供 `today()`、`with_fields()`、`add()`、`first_of_month()` 等构造与运算方法。运行期用 `value()` / `set_value()` 读写，选中变化发 `change(object)`。

```python
today = CalendarDate.today()
cal = Calendar(value=today)
cal.change.connect(lambda d: print("selected:", d))
layout.addWidget(cal)

cal.set_value(today.with_fields(day=1))
print(cal.value())
```

### 语义色

`color` 取 `foreground` / `primary` / `secondary` / `success` / `warning` / `danger`，默认 `primary`，非法值回退 `primary`；决定选中日、今天标记与头部按钮配色。

```python
for c in ("foreground", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Calendar(value=today, color=c))
```

### 可选值域

`min_value` / `max_value` 限定可选日期区间，越界日期不可选，翻页按钮也随之禁用。

```python
layout.addWidget(Calendar(value=today, min_value=today))
layout.addWidget(Calendar(value=today, max_value=today))
layout.addWidget(Calendar(value=today,
                         min_value=today.with_fields(day=1),
                         max_value=today.add(months=1)))
```

### 不可用日期

`is_date_unavailable` 接受 `fn(CalendarDate) -> bool`，返回 `True` 的日期不可选并显示删除线；`CalendarDate.weekday` 可用于按星期判定。

```python
layout.addWidget(Calendar(
    value=today,
    is_date_unavailable=lambda d: d.weekday in (1, 7),
))
```

### 错误态与提示

`is_invalid` 标记错误态（红框），`error_message` 是底部提示文本；运行期用 `set_invalid()` 同时切换两者，`is_invalid()` 读取状态。

```python
cal = Calendar(value=today)

def check(d):
    cal.set_invalid(bool(d and d.weekday in (1, 7)), "不可选择休息日")

cal.change.connect(check)
layout.addWidget(cal)
```

### 禁用与只读

`is_disabled` 整体禁用，`is_readonly` 允许浏览与焦点移动但不允许选中；两者默认 `False`。

```python
layout.addWidget(Calendar(value=today, is_disabled=True))
layout.addWidget(Calendar(value=today.with_fields(day=1), is_readonly=True))
```

### 可见月数

`visible_months` 取 1~3，默认 1，并排显示多个月份网格。

```python
for n in (1, 2, 3):
    layout.addWidget(Calendar(value=today, visible_months=n))
```

### 翻页行为

`page_behavior` 决定翻页步长，默认 `visible`（一次翻过全部可见月），`single` 每次只翻一个月。

```python
layout.addWidget(Calendar(value=today, visible_months=2, page_behavior="visible"))
layout.addWidget(Calendar(value=today, visible_months=2, page_behavior="single"))
```

### 周起点与星期名样式

`first_day_of_week` 指定周起点（`sun` / `mon` / `sat` 等），`None` 跟随 ICU locale；`weekday_style` 取 `narrow` / `short` / `long`，默认 `narrow`，决定星期名宽度。

```python
for start in (None, "mon", "sat"):
    layout.addWidget(Calendar(value=today, first_day_of_week=start))
for style in ("narrow", "short", "long"):
    layout.addWidget(Calendar(value=today, weekday_style=style))
```

### 月年选择器

`show_month_and_year_pickers` 默认 `False`，开启后头部有月/年选择器（仅单月模式）；`is_header_default_expanded` 决定初始是否展开。运行期用 `set_header_expanded()` / `is_header_expanded()` 控制，展开状态发 `header_expanded_change(bool)`。

```python
layout.addWidget(Calendar(value=today, show_month_and_year_pickers=True))
layout.addWidget(Calendar(value=today, show_month_and_year_pickers=True,
                         is_header_default_expanded=True))
```

### 受控焦点

`focus_change(object)` 在焦点日期移动时发出，载荷为 `CalendarDate`；可用它把焦点回显到外部控件。

```python
cal = Calendar(value=today)
cal.focus_change.connect(lambda d: print("focused:", d))
layout.addWidget(cal)
```

### 自定义内容

`top_content` 放在头部上方，`bottom_content` 放在日期网格下方，接受任意 `QWidget`；常用来放预设快捷按钮与精度选择。

```python
from PySide6.QtWidgets import QHBoxLayout
from hero_side_ui import Button

bar = QWidget()
row = QHBoxLayout(bar)
btn = Button("今天", variant="bordered", size="sm")
row.addWidget(btn)
cal = Calendar(value=today, top_content=bar)
btn.clicked.connect(lambda: cal.set_value(CalendarDate.today()))
layout.addWidget(cal)
```

### 底色场景

`surface` 取 `default` / `popover`，默认 `default`；`popover` 让日期区底色与 `Popover` 实心底一致，适合嵌入浮层。运行期用 `set_surface()` 切换。

```python
for s in ("default", "popover"):
    layout.addWidget(Calendar(value=today, surface=s))
```

### 历法与主题

`identifier` 是 ICU 历法标识，默认 `gregorian`；`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；`disable_animation` 关闭翻页滑动动画。

```python
layout.addWidget(Calendar(value=today, identifier="gregorian"))
layout.addWidget(Calendar(value=today, theme="dark"))
layout.addWidget(Calendar(value=today, disable_animation=True))
```

### 范围日历

`RangeCalendar` 复用 `Calendar` 的全部构造参数，值改为 `(start, end)` 元组：第一次点击设锚点，第二次点击确认范围，`change` 载荷为范围元组或 `None`。

```python
rc = RangeCalendar(value=(today.with_fields(day=8), today.with_fields(day=20)))
rc.change.connect(lambda v: print("range:", v))
layout.addWidget(rc)
layout.addWidget(RangeCalendar(color="success", visible_months=2))
print(rc.value())
```

### 运行期更新

选中值、语义色、错误态、底色与选择器状态都能运行期修改。

```python
cal = Calendar(value=today)
cal.set_value(today.add(days=7))
cal.set_color("success")
cal.set_invalid(False)
cal.set_surface("popover")
cal.set_header_expanded(True)
cal.set_theme("dark")
```

## 状态、键盘与焦点

- 日期格有常态、hover 淡入、按压与选中态；`CalendarState` 维护焦点日期、可见窗口与翻页边界，`focus_change(object)` 在焦点移动时发出。
- `keyPressEvent()` 处理键盘导航；月/年选择器展开时 `Esc` 收起。
- `is_readonly` 允许焦点移动但不允许提交选中；`is_disabled` 拦截所有交互。
- `header_expanded_change(bool)` 在选择器展开/收起时发出；`change(object)` 是选中值提交信号。
- `_SlideTransition` 驱动翻页滑动，`disable_animation` 可关闭。

## 行为与边界

- `surface` 非法值抛 `ValueError`；`color` 非法值静默回退 `primary`。
- `visible_months` 取 1~3；月/年选择器仅在单月模式启用。
- `min_value` / `max_value` 之外的日期不可选，翻页按钮在到达边界时禁用。
- `is_date_unavailable` 返回的日期显示删除线且不可选；范围日历会检查已确认范围是否含不可用日期。
- `RangeCalendar` 继承 `Calendar`，`value()` 返回 `tuple[CalendarDate, CalendarDate] | None`，`set_value()` 接受同类型。
- `theme="auto"` 时注册到 `ThemeProvider`，同时注册到 `FontProvider`，全局字体变化会重建日期格字体。
- `identifier` 决定段序与月/周名，由 ICU 解析；`first_day_of_week` 为 `None` 时跟随 locale。
- 容器尺寸策略为 `Fixed`，日历大小由 `CALENDAR_SIZES` 与可见月数决定。

## API

### Calendar 构造参数

| 参数                          | 类型                                     | 默认值        | 说明                                         |
| ----------------------------- | ---------------------------------------- | ------------- | -------------------------------------------- |
| `value`                       | `CalendarDate \| None`                   | `None`        | 初始选中日期                                 |
| `min_value`                   | `CalendarDate \| None`                   | `None`        | 可选下界                                     |
| `max_value`                   | `CalendarDate \| None`                   | `None`        | 可选上界                                     |
| `color`                       | `str`                                    | `"primary"`   | 语义色或 `foreground`                        |
| `visible_months`              | `int`                                    | `1`           | 并排可见月数 1~3                             |
| `first_day_of_week`           | `str \| None`                            | `None`        | 周起点，`None` 跟随 locale                   |
| `weekday_style`               | `str`                                    | `"narrow"`    | `narrow` / `short` / `long`                  |
| `page_behavior`               | `str`                                    | `"visible"`   | `visible` / `single` 翻页步长                |
| `show_month_and_year_pickers` | `bool`                                   | `False`       | 启用月/年选择器（仅单月）                    |
| `is_header_default_expanded`  | `bool`                                   | `False`       | 初始展开选择器                               |
| `is_disabled`                 | `bool`                                   | `False`       | 整体禁用                                     |
| `is_readonly`                 | `bool`                                   | `False`       | 只读，可导航不可选中                         |
| `is_invalid`                  | `bool`                                   | `False`       | 错误态红框                                   |
| `error_message`               | `str \| None`                            | `None`        | 错误提示文本                                 |
| `is_date_unavailable`         | `Callable[[CalendarDate], bool] \| None` | `None`        | 自定义不可用日期判定                         |
| `disable_animation`           | `bool`                                   | `False`       | 关闭翻页滑动                                 |
| `top_content`                 | `QWidget \| None`                        | `None`        | 头部上方自定义内容                           |
| `bottom_content`              | `QWidget \| None`                        | `None`        | 网格下方自定义内容                           |
| `identifier`                  | `str`                                    | `"gregorian"` | ICU 历法标识                                 |
| `surface`                     | `str`                                    | `"default"`   | `default` / `popover`，非法值抛 `ValueError` |
| `theme`                       | `str`                                    | `"auto"`      | `auto` / `light` / `dark`                    |
| `parent`                      | —                                        | `None`        | Qt 父对象                                    |

全部为仅关键字参数。

### 公共方法

| 方法                                                                                       | 所属类               | 说明                           |
| ------------------------------------------------------------------------------------------ | -------------------- | ------------------------------ |
| `value()`                                                                                  | `Calendar`           | 返回当前选中日期               |
| `set_value(date)`                                                                          | `Calendar`           | 程序化设置选中日期             |
| `set_color(color)`                                                                         | `Calendar`           | 切换语义色                     |
| `is_invalid()`                                                                             | `Calendar`           | 返回当前错误态                 |
| `set_invalid(is_invalid, error_message)`                                                   | `Calendar`           | 切换错误态与提示文本           |
| `set_surface(surface)`                                                                     | `Calendar`           | 切换日期区底色                 |
| `is_header_expanded()`                                                                     | `Calendar`           | 选择器是否展开                 |
| `set_header_expanded(expanded)`                                                            | `Calendar`           | 切换选择器展开态并发出信号     |
| `set_theme(theme)`                                                                         | `Calendar`           | 切换主题并维护注册状态         |
| `keyPressEvent(ev)`                                                                        | `Calendar`           | 键盘导航与 `Esc` 收起          |
| `value()`                                                                                  | `RangeCalendar`      | 返回 `(start, end)` 或 `None`  |
| `set_value(value)`                                                                         | `RangeCalendar`      | 设置范围值                     |
| `value()` / `focused_date()` / `visible_range_start()`                                     | `CalendarState`      | 状态机读取选中、焦点与可见窗口 |
| `min_value()` / `max_value()` / `identifier()`                                             | `CalendarState`      | 读取值域与历法                 |
| `visible_month_starts()` / `weeks_in_visible_month(month_start)`                           | `CalendarState`      | 读取可见月与周行数             |
| `is_range()` / `selected_range()` / `is_selected(date)`                                    | `CalendarState`      | 选中状态查询                   |
| `is_unavailable(date)` / `is_disabled_date(date)` / `is_readonly()` / `is_value_invalid()` | `CalendarState`      | 可用性与状态查询               |
| `select_date(date)` / `set_focused_date(date)`                                             | `CalendarState`      | 提交选中、移动焦点             |
| `focus_next_page()` / `focus_previous_page()`                                              | `CalendarState`      | 翻页并同步焦点                 |
| `can_page_next()` / `can_page_previous()`                                                  | `CalendarState`      | 翻页边界查询                   |
| `range_value()` / `anchor_date()` / `highlighted_range()`                                  | `RangeCalendarState` | 范围、锚点与预览范围           |
| `set_hover_date(date)`                                                                     | `RangeCalendarState` | 更新范围预览端点               |
| `set_expanded(expanded)` / `set_theme(theme)` / `set_titles(titles)`                       | `_CalendarHeader`    | 头部展开、主题与标题           |
| `set_page_enabled(prev_enabled, next_enabled)` / `set_page_visible(visible)`               | `_CalendarHeader`    | 翻页按钮状态                   |
| `set_current(month, year)` / `set_distance(dist)`                                          | `_CalendarPicker`    | 选择器滚动与文字深浅           |
| `render_month(month_start)` / `set_color(color)` / `full_size()`                           | `_MonthGrid`         | 月份渲染与网格尺寸             |
| `paintEvent(ev)` / `apply_state(cs, color, theme)`                                         | `_CalendarCell`      | 日期格自绘与状态注入           |
| `run(direction, on_render_new)` / `stop()` / `is_active()`                                 | `_SlideTransition`   | 翻页滑动控制                   |

### 信号

| 信号                                                          | 载荷                                  | 触发时机                |
| ------------------------------------------------------------- | ------------------------------------- | ----------------------- |
| `change`                                                      | `object`（`CalendarDate` 或范围元组） | 选中值提交时            |
| `focus_change`                                                | `object`（`CalendarDate`）            | 焦点日期移动时          |
| `header_expanded_change`                                      | `bool`                                | 月/年选择器展开或收起时 |
| `clicked` / `prev_clicked` / `next_clicked` / `title_clicked` | —                                     | 头部与标题按钮点击      |
| `date_clicked` / `date_hovered`                               | `object`                              | 日期格点击与悬停        |
| `value_committed`                                             | `object`                              | 选择器提交值            |
| `month_changed` / `year_changed`                              | `int`                                 | 月/年切换               |

### 相关类型与可选值

| 档位表           | 取值                                                                                            |
| ---------------- | ----------------------------------------------------------------------------------------------- |
| `VALID_COLORS`   | `foreground` / `primary` / `secondary` / `success` / `warning` / `danger`                       |
| `VALID_SURFACES` | `default` / `popover`                                                                           |
| `visible_months` | 1 / 2 / 3                                                                                       |
| `weekday_style`  | `narrow` / `short` / `long`                                                                     |
| `page_behavior`  | `visible` / `single`                                                                            |
| `CalendarDate`   | 日期值类型，提供 `today()` / `with_fields()` / `add()` / `first_of_month()` 与 `weekday` 等属性 |
| `RangeCalendar`  | 范围选择变体，`value` 为 `(start, end)` 元组                                                    |

## 运行示例

- [`examples/calendar/demo.py`](../../examples/calendar/demo.py)：受控值、值域、不可用日期、错误态、月年选择器、周起点、多月并排、翻页行为、预设内容与范围日历。
