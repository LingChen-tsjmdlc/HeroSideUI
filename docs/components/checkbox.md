# Checkbox —— 复选框

`Checkbox` 继承 `QCheckBox` 并全自绘，支持语义色、尺寸、圆角、选中删除线、未定态与错误态；`CheckboxGroup` 统一下发组级样式、管理 label / description / error message，并聚合已选值列表。

## 本页内容

- [Checkbox —— 复选框](#checkbox--复选框)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [选中状态与文本](#选中状态与文本)
    - [语义色](#语义色)
    - [尺寸](#尺寸)
    - [圆角](#圆角)
    - [选中删除线](#选中删除线)
    - [未定态](#未定态)
    - [禁用与错误态](#禁用与错误态)
    - [主题与动画](#主题与动画)
    - [值标识](#值标识)
    - [多选组](#多选组)
    - [组标签与提示](#组标签与提示)
    - [组方向](#组方向)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [Checkbox 构造参数](#checkbox-构造参数)
    - [CheckboxGroup 构造参数](#checkboxgroup-构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

`CheckboxGroup` 是多选组容器，一并导出。

```python
from hero_side_ui import Checkbox, CheckboxGroup
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Checkbox, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

cb = Checkbox("同意条款", is_selected=True, color="primary")
cb.toggled.connect(lambda checked: print("checked:", checked))
layout.addWidget(cb)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 选中状态与文本

`text` 是 label 文字，`is_selected` 默认 `False`；`is_selected()` / `set_is_selected()` 是 `isChecked()` / `setChecked()` 的别名，Qt 原生 `toggled` / `stateChanged` 信号照常可用。

```python
layout.addWidget(Checkbox("未选中"))
layout.addWidget(Checkbox("已选中", is_selected=True))
cb = Checkbox("可切换")
cb.set_is_selected(True)
print(cb.is_selected(), cb.isChecked())
layout.addWidget(cb)
```

### 语义色

`color` 取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`，默认 `primary`，决定选中填充与图标配色。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Checkbox(c.capitalize(), is_selected=True, color=c))
```

### 尺寸

`size` 取 `sm` / `md` / `lg`，默认 `md`；决定方框、字号与间距，档位值见「API → 可选值」。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Checkbox(f"Size {s}", is_selected=True, size=s))
```

### 圆角

`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `None`（跟随尺寸默认圆角）。

```python
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Checkbox(f"radius={r}", is_selected=True, radius=r))
```

### 选中删除线

`line_through` 默认 `False`，为 `True` 时选中的 label 加删除线并变暗。

```python
for selected in (False, True):
    layout.addWidget(Checkbox("Buy groceries", is_selected=selected,
                              line_through=True, color="success"))
```

### 未定态

`is_indeterminate` 默认 `False`，为 `True` 时显示 minus 图标与恒满填充，常用于「全选」的半选状态；运行期用 `set_is_indeterminate()` 切换。

```python
for c in ("primary", "success", "warning"):
    layout.addWidget(Checkbox("Select all", is_indeterminate=True, color=c))
```

### 禁用与错误态

`is_disabled` 禁用交互，`is_invalid` 把边框与文字转为 danger 色；两者默认 `False`。

```python
layout.addWidget(Checkbox("Disabled (off)", is_disabled=True))
layout.addWidget(Checkbox("Disabled (on)", is_selected=True, is_disabled=True))
layout.addWidget(Checkbox("Invalid required", is_invalid=True))
```

### 主题与动画

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；`disable_animation` 关闭按压缩放与勾选绘制动画。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Checkbox(f"Theme {t}", is_selected=True, theme=t))
layout.addWidget(Checkbox("无动画", is_selected=True, disable_animation=True))
```

### 值标识

`value` 是 `Checkbox` 在 `CheckboxGroup` 中的标识值，默认 `None`；`value()` / `set_value()` 运行期读写。

```python
cb = Checkbox("React", value="react")
print(cb.value())
cb.set_value("vue")
layout.addWidget(cb)
```

### 多选组

`CheckboxGroup` 用 `create_checkbox()` 或 `add_checkbox()` 加入成员，`default_value` 指定初始选中的 value 列表，`value()` / `set_value()` 读写已选值，变化发 `value_changed(list)`。组级外观会下发给成员。

```python
group = CheckboxGroup(
    label="Select your favorite frameworks",
    description="You may choose multiple",
    color="primary",
    default_value=["react", "vue"],
)
group.create_checkbox("React", "react")
group.create_checkbox("Vue", "vue")
group.create_checkbox("Angular", "angular")
group.value_changed.connect(lambda values: print("values:", values))
layout.addWidget(group)
print(group.value())
group.set_value(["angular"])
```

### 组标签与提示

`label` 是组标签，`description` 是辅助说明，`error_message` 在 `is_invalid` 时优先显示；`is_required` 显示必填星号。运行期有 `set_label()` / `set_description()` / `set_error_message()` / `set_is_required()`。

```python
group = CheckboxGroup(
    label="Pick at least one",
    error_message="You must choose at least one option",
    color="danger", is_required=True, is_invalid=True,
)
group.create_checkbox("Email", "email")
group.create_checkbox("SMS", "sms")
layout.addWidget(group)
```

### 组方向

`orientation` 取 `vertical` / `horizontal`，默认 `vertical`；运行期用 `set_orientation()` 切换并重建布局。

```python
for o in ("vertical", "horizontal"):
    g = CheckboxGroup(label=o, orientation=o)
    g.create_checkbox("A", "a")
    g.create_checkbox("B", "b")
    layout.addWidget(g)
```

### 运行期更新

单个复选框与组级配置都能运行期修改。

```python
cb = Checkbox("初始", value="a")
cb.set_color("success")
cb.set_size("lg")
cb.set_radius("full")
cb.set_theme("dark")
cb.set_line_through(True)
cb.set_is_disabled(False)
cb.set_is_invalid(False)
cb.set_is_indeterminate(False)
cb.set_disable_animation(False)
cb.set_is_selected(True)
cb.set_value("b")

group = CheckboxGroup()
group.set_color("warning")
group.set_size("sm")
group.set_radius("lg")
group.set_theme("light")
group.set_line_through(True)
group.set_is_disabled(False)
group.set_is_invalid(True)
group.set_is_required(True)
group.set_orientation("horizontal")
```

## 状态、键盘与焦点

- 继承 `QCheckBox`，`toggled` / `stateChanged` / `clicked` 等 Qt 原生信号与键盘激活照常可用；`hitButton()` 按自绘控件的完整区域判定点击。
- `enterEvent()` / `leaveEvent()` 维护 hover 位并重绘；`mousePressEvent()` / `mouseReleaseEvent()` 驱动按压缩放（未禁用动画时）。
- `paintEvent()` 全自绘：hover 底 → 边框 → 选中填充 → 勾选图标 → 文字 → 删除线 → 禁用蒙层。
- `is_selected()` 是 `isChecked()` 的别名；未定态用 `set_is_indeterminate()` 切换，显示 minus 图标。
- `theme="auto"` 时注册到 `ThemeProvider`，同时注册到 `FontProvider`，全局字体变化会重算推荐尺寸。

## 行为与边界

- `radius` 为 `None` 时跟随尺寸档位的默认圆角；`set_radius()` 运行期可覆盖。
- `is_invalid` 时边框与文字转 danger 色；`CheckboxGroup` 的错误提示在 invalid 时优先于 `description` 显示。
- `CheckboxGroup.add_checkbox()` 会让已有 `Checkbox` 继承组级样式；`create_checkbox()` 是创建并加入组的便利方法。
- `default_value` 是初始选中的 value 列表；`value_changed(list)` 汇报组级已选值，`set_value()` 可程序化设置。
- `disable_animation` 关闭按压缩放与勾选绘制动画，切换时会立即对齐到终态；`set_disable_animation()` 同理。
- `setText()` 被覆写以在文本变化后重算最小尺寸；`sizeHint()` 返回容纳方框、间距与文本的推荐尺寸。

## API

### Checkbox 构造参数

| 参数                | 类型              | 默认值      | 说明                          |
| ------------------- | ----------------- | ----------- | ----------------------------- |
| `text`              | `str`             | `""`        | label 文字                    |
| `is_selected`       | `bool`            | `False`     | 初始选中                      |
| `color`             | `str`             | `"primary"` | 语义色                        |
| `size`              | `str`             | `"md"`      | `sm` / `md` / `lg`            |
| `radius`            | `str \| None`     | `None`      | 圆角档位，缺省跟随尺寸        |
| `line_through`      | `bool`            | `False`     | 选中时 label 加删除线         |
| `is_disabled`       | `bool`            | `False`     | 禁用                          |
| `is_invalid`        | `bool`            | `False`     | 无效态，边框变红              |
| `is_indeterminate`  | `bool`            | `False`     | 未定态，显示 minus 图标       |
| `disable_animation` | `bool`            | `False`     | 关闭全部补间动画              |
| `theme`             | `str`             | `"auto"`    | `auto` / `light` / `dark`     |
| `value`             | `str \| None`     | `None`      | 在 `CheckboxGroup` 中的标识值 |
| `parent`            | `QWidget \| None` | `None`      | Qt 父对象                     |

### CheckboxGroup 构造参数

| 参数            | 类型                | 默认值       | 说明                         |
| --------------- | ------------------- | ------------ | ---------------------------- |
| `label`         | `str`               | `""`         | 组标签文本                   |
| `description`   | `str`               | `""`         | 组描述                       |
| `error_message` | `str`               | `""`         | 错误提示，invalid 时优先显示 |
| `orientation`   | `str`               | `"vertical"` | `vertical` / `horizontal`    |
| `color`         | `str`               | `"primary"`  | 组级语义色，下发给成员       |
| `size`          | `str`               | `"md"`       | 组级尺寸档位                 |
| `radius`        | `str \| None`       | `None`       | 组级圆角，`None` 不下发      |
| `line_through`  | `bool`              | `False`      | 选中时文字删除线             |
| `is_disabled`   | `bool`              | `False`      | 组级禁用                     |
| `is_invalid`    | `bool`              | `False`      | 组级错误态                   |
| `is_required`   | `bool`              | `False`      | 显示必填星号                 |
| `default_value` | `list[str] \| None` | `None`       | 初始选中的 value 列表        |
| `theme`         | `str`               | `"auto"`     | `auto` / `light` / `dark`    |
| `parent`        | `QWidget \| None`   | `None`       | Qt 父对象                    |

### 公共方法

| 方法                                                                                                                | 所属类          | 说明                                  |
| ------------------------------------------------------------------------------------------------------------------- | --------------- | ------------------------------------- |
| `is_selected()` / `set_is_selected(selected)`                                                                       | `Checkbox`      | `isChecked()` / `setChecked()` 的别名 |
| `value()` / `set_value(value)`                                                                                      | `Checkbox`      | 值标识读写                            |
| `set_color(color)` / `set_size(size)` / `set_radius(radius)` / `set_theme(theme)`                                   | `Checkbox`      | 外观档位与主题                        |
| `set_line_through(enabled)`                                                                                         | `Checkbox`      | 切换选中文字删除线                    |
| `set_is_disabled(disabled)` / `set_is_invalid(invalid)` / `set_is_indeterminate(indeterminate)`                     | `Checkbox`      | 状态标记                              |
| `set_disable_animation(disable)`                                                                                    | `Checkbox`      | 切换动画并对齐终态                    |
| `setText(text)` / `sizeHint()`                                                                                      | `Checkbox`      | 文本更新与推荐尺寸                    |
| `hitButton(pos)` / `paintEvent(event)`                                                                              | `Checkbox`      | 点击命中与全自绘                      |
| `enterEvent(event)` / `leaveEvent(event)`                                                                           | `Checkbox`      | hover 状态                            |
| `mousePressEvent(event)` / `mouseReleaseEvent(event)`                                                               | `Checkbox`      | 按压缩放                              |
| `add_checkbox(checkbox)` / `create_checkbox(text, value)`                                                           | `CheckboxGroup` | 加入已有成员 / 创建并加入             |
| `value()` / `set_value(values)`                                                                                     | `CheckboxGroup` | 已选值列表读写                        |
| `set_color(color)` / `set_size(size)` / `set_radius(radius)` / `set_theme(theme)`                                   | `CheckboxGroup` | 组级外观下发                          |
| `set_line_through(enabled)` / `set_is_disabled(disabled)` / `set_is_invalid(invalid)` / `set_is_required(required)` | `CheckboxGroup` | 组级状态开关                          |
| `set_label(label)` / `set_description(desc)` / `set_error_message(msg)`                                             | `CheckboxGroup` | 组文案更新                            |
| `set_orientation(orientation)`                                                                                      | `CheckboxGroup` | 切换排列方向并重建布局                |

### 信号

| 信号                                   | 载荷    | 触发时机                         |
| -------------------------------------- | ------- | -------------------------------- |
| `value_changed`                        | `list`  | `CheckboxGroup` 已选值列表变化时 |
| `toggled` / `stateChanged` / `clicked` | Qt 原生 | 继承 `QCheckBox` 的原生交互信号  |

### 可选值

| 档位表        | 取值                                                                   |
| ------------- | ---------------------------------------------------------------------- |
| `color`       | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `size`        | `sm` / `md` / `lg`                                                     |
| `radius`      | `none` 0px / `sm` 4px / `md` 8px / `lg` 14px / `full` 按高度折算       |
| `orientation` | `vertical` / `horizontal`                                              |
| `theme`       | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/checkbox/demo.py`](../../examples/checkbox/demo.py)：六种颜色、三档尺寸、五档圆角、删除线、未定态、禁用与错误态、纵向/横向多选组。
