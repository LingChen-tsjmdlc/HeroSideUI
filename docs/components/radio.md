# Radio —— 单选框

`Radio` 是 HeroUI 风格单选框，`RadioBase` 是承载状态机与数据 API 的基类，`RadioGroup` 统一管理子项互斥与组级样式，并汇报当前选中值。

## 本页内容

- [Radio —— 单选框](#radio--单选框)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [选项与选中值](#选项与选中值)
    - [默认值与受控](#默认值与受控)
    - [组文案与辅助说明](#组文案与辅助说明)
    - [排列方向](#排列方向)
    - [语义色与尺寸](#语义色与尺寸)
    - [变体](#变体)
    - [状态标记](#状态标记)
    - [动画与主题](#动画与主题)
    - [独立使用与自定义实现](#独立使用与自定义实现)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [Radio 与 RadioBase 构造参数](#radio-与-radiobase-构造参数)
    - [RadioGroup 构造参数](#radiogroup-构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

`RadioBase` 是基类，需要自定义绘制时可继承它；三者一并导出。

```python
from hero_side_ui import Radio, RadioBase, RadioGroup
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, RadioGroup

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
group = RadioGroup(label="Select your favorite city")
for text, value in (("Buenos Aires", "buenos-aires"), ("Sydney", "sydney"),
                    ("London", "london"), ("Tokyo", "tokyo")):
    group.create_radio(text, value=value)
group.value_changed.connect(lambda value: print("value:", value))
layout.addWidget(group)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 选项与选中值

`Radio` 的 `text` 是显示文本，`value` 是选中时汇报的值，`description` 是副说明，`is_selected` 默认 `False`；`RadioGroup` 用 `create_radio()` 创建并配置、`add_radio()` 加入已有 `Radio`；`RadioGroup.value()` / `set_value()` 读写当前值，变化发 `value_changed(object)`。

```python
group = RadioGroup(label="Plans")
group.create_radio("Free", value="free", description="Up to 20 items")
group.create_radio("Pro", value="pro", description="Unlimited items")
group.add_radio(Radio("Enterprise", value="enterprise"))
group.value_changed.connect(lambda v: print("value:", v))
layout.addWidget(group)
print(group.value())
group.set_value("pro")
```

### 默认值与受控

`RadioGroup.default_value` 默认 `None`，指定初始选中值；`set_value()` 是程序化受控设置。单选组的互斥由 `_toggle_guard` 注入 `RadioBase` 实现，阻止反向取消。

```python
for default in (None, "london", "tokyo"):
    g = RadioGroup(label="Favorite city", default_value=default)
    for text, value in (("London", "london"), ("Tokyo", "tokyo")):
        g.create_radio(text, value=value)
    layout.addWidget(g)
```

### 组文案与辅助说明

`label` 是组标题，`description` 是辅助说明，`error_message` 是非法状态下显示的错误文本；运行期用 `set_label()` / `set_description()` / `set_error_message()`。

```python
g = RadioGroup(label="Plans", description="Choose a billing plan",
               error_message="Please select a plan", is_invalid=True)
g.create_radio("Free", value="free")
g.create_radio("Pro", value="pro")
layout.addWidget(g)
g.set_label("New plans")
g.set_description("Updated description")
g.set_error_message("")
```

### 排列方向

`RadioGroup.orientation` 取 `vertical` / `horizontal`，默认 `vertical`；运行期用 `set_orientation()` 切换并重建子项容器布局。

```python
for o in ("vertical", "horizontal"):
    g = RadioGroup(label=o, orientation=o)
    for text, value in (("A", "a"), ("B", "b"), ("C", "c")):
        g.create_radio(text, value=value)
    layout.addWidget(g)
g.set_orientation("vertical")
```

### 语义色与尺寸

`color` 默认 `primary`，取语义色名；`size` 取 `sm` / `md` / `lg`，默认 `md`。`Radio` 与 `RadioGroup` 同名同义，组级样式会统一下发到子项；运行期用 `set_color()` / `set_size()`。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    g = RadioGroup(label=c, color=c)
    g.create_radio("Option", value="opt")
    layout.addWidget(g)
for s in ("sm", "md", "lg"):
    g = RadioGroup(label=s, size=s)
    g.create_radio("Option", value="opt")
    layout.addWidget(g)
```

### 变体

`variant` 取 `default`（经典圆点）与 `card`（卡片选择器），默认 `default`；非法值抛 `ValueError`。`variant()` 读取当前变体，运行期用 `set_variant()` 切换并刷新几何。

```python
for v in ("default", "card"):
    g = RadioGroup(label=v, variant=v)
    g.create_radio("Free", value="free", description="Up to 20 items")
    g.create_radio("Pro", value="pro", description="Unlimited items")
    layout.addWidget(g)
print(g.variant())
g.set_variant("card")
```

### 状态标记

`is_disabled` / `is_invalid` 默认 `False`，`RadioGroup` 另有 `is_required` 控制必填星号；运行期用 `set_is_disabled()` / `set_is_invalid()` / `set_is_required()`，组级状态统一下发到子项。

```python
for name, kwargs in (("disabled", {"is_disabled": True}),
                     ("invalid", {"is_invalid": True, "error_message": "请选择一项"}),
                     ("required", {"is_required": True})):
    g = RadioGroup(label=name, **kwargs)
    g.create_radio("A", value="a")
    layout.addWidget(g)
g.set_is_disabled(False)
g.set_is_invalid(False)
g.set_is_required(False)
```

### 动画与主题

`disable_animation` 关闭过渡动画；`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`。运行期用 `set_disable_animation()` / `set_theme()`。

```python
for t in ("auto", "light", "dark"):
    g = RadioGroup(label=t, theme=t, disable_animation=False)
    g.create_radio("Option", value="opt")
    layout.addWidget(g)
g.set_disable_animation(True)
g.set_theme("dark")
```

### 独立使用与自定义实现

`Radio` 独立使用时可 toggle；`RadioBase` 承载状态机、动画属性与数据 API，子类需实现 `paintEvent`，`selected(str)` 信号在勾选时携带 value。自定义实现可继承 `RadioBase` 并自绘。

```python
radio = Radio("独立选项", value="solo", is_selected=True)
radio.selected.connect(lambda v: print("selected:", v))
layout.addWidget(radio)
print(radio.is_selected(), radio.value(), radio.description())
radio.set_is_selected(False)
radio.set_value("new")
```

### 运行期更新

组与子项的值、文案、外观、状态、方向、动画与主题都能运行期修改。

```python
group.set_value("london")
group.set_color("success")
group.set_size("lg")
group.set_variant("default")
group.set_label("新标题")
group.set_description("新说明")
group.set_error_message("")
group.set_orientation("horizontal")
group.set_is_disabled(False)
group.set_is_invalid(False)
group.set_is_required(True)
group.set_disable_animation(False)
group.set_theme("dark")
```

## 状态、键盘与焦点

- `value_changed(object)` 汇报当前选中值（`str | None`）；`selected(str)` 在 `RadioBase` 勾选时携带 value。
- `RadioBase` 继承 `QAbstractButton`，支持键盘与鼠标交互；`nextCheckState()` 切换勾选态前先经过互斥守卫，`_toggle_guard` 由 `RadioGroup` 注入。
- `enterEvent()` / `leaveEvent()` 维护 hover 态，`mousePressEvent()` / `mouseReleaseEvent()` 播放按压缩放反馈；`Radio.paintEvent()` 按变体分派到对应自绘流程。
- `theme="auto"` 时跟随 `ThemeProvider`，全局亮暗切换会重算圆点、卡片与文字配色。

## 行为与边界

- `variant` 只取 `default` / `card`；`card` 变体改用卡片绘制与尺寸计算，其余走默认圆点布局。
- `RadioGroup` 统一下发 `color` / `size` / `variant` / 状态到子项，并接入互斥逻辑；组级 `set_*()` 会同步各子项。
- `is_invalid=True` 时显示 `error_message`；`is_required` 只控制必填星号。
- `RadioBase` 的子类必须实现 `paintEvent`；`selected` 信号携带 `value`。
- `setText()` 设置显示文字并刷新几何，`sizeHint()` / `minimumSizeHint()` 给出建议尺寸；`set_description()` 会刷新副说明与几何。

## API

### Radio 与 RadioBase 构造参数

| 参数                | 类型              | 默认值      | 说明                      |
| ------------------- | ----------------- | ----------- | ------------------------- |
| `text`              | `str`             | `""`        | 显示文本                  |
| `value`             | `str \| None`     | `None`      | 选中时汇报的值            |
| `description`       | `str`             | `""`        | 副说明文字                |
| `is_selected`       | `bool`            | `False`     | 初始选中                  |
| `color`             | `str`             | `"primary"` | 语义色                    |
| `size`              | `str`             | `"md"`      | `sm` / `md` / `lg`        |
| `variant`           | `str`             | `"default"` | `default` / `card`        |
| `is_disabled`       | `bool`            | `False`     | 禁用                      |
| `is_invalid`        | `bool`            | `False`     | 校验失败态                |
| `disable_animation` | `bool`            | `False`     | 关闭过渡动画              |
| `theme`             | `str`             | `"auto"`    | `auto` / `light` / `dark` |
| `parent`            | `QWidget \| None` | `None`      | Qt 父对象                 |

### RadioGroup 构造参数

| 参数                | 类型              | 默认值       | 说明                      |
| ------------------- | ----------------- | ------------ | ------------------------- |
| `label`             | `str`             | `""`         | 组标题                    |
| `description`       | `str`             | `""`         | 辅助说明                  |
| `error_message`     | `str`             | `""`         | 非法状态下显示的错误文本  |
| `orientation`       | `str`             | `"vertical"` | `vertical` / `horizontal` |
| `color`             | `str`             | `"primary"`  | 语义色，下发到子项        |
| `size`              | `str`             | `"md"`       | `sm` / `md` / `lg`        |
| `variant`           | `str`             | `"default"`  | `default` / `card`        |
| `is_disabled`       | `bool`            | `False`      | 禁用整组                  |
| `is_invalid`        | `bool`            | `False`      | 校验失败态                |
| `is_required`       | `bool`            | `False`      | 必填星号                  |
| `default_value`     | `str \| None`     | `None`       | 初始选中值                |
| `disable_animation` | `bool`            | `False`      | 关闭过渡动画              |
| `theme`             | `str`             | `"auto"`     | `auto` / `light` / `dark` |
| `parent`            | `QWidget \| None` | `None`       | Qt 父对象                 |

### 公共方法

| 方法                                                                                              | 所属类                     | 说明                      |
| ------------------------------------------------------------------------------------------------- | -------------------------- | ------------------------- |
| `add_radio(radio)` / `create_radio(text, value, description)`                                     | `RadioGroup`               | 加入已有 / 创建并配置子项 |
| `value()` / `set_value(value)`                                                                    | `RadioGroup`               | 当前选中值读写            |
| `set_color(color)` / `set_size(size)` / `set_variant(variant)` / `variant()`                      | `RadioGroup` / `RadioBase` | 外观档位                  |
| `set_label(label)` / `set_description(desc)` / `set_error_message(msg)`                           | `RadioGroup`               | 组文案                    |
| `set_orientation(orientation)`                                                                    | `RadioGroup`               | 排列方向                  |
| `set_is_disabled(disabled)` / `set_is_invalid(invalid)` / `set_is_required(required)`             | `RadioGroup` / `RadioBase` | 状态标记                  |
| `set_disable_animation(disable)` / `set_theme(theme)`                                             | `RadioGroup` / `RadioBase` | 动画与主题                |
| `is_selected()` / `set_is_selected(selected)` / `value()` / `set_value(value)`                    | `RadioBase`                | 选中与值                  |
| `setText(text)` / `sizeHint()` / `minimumSizeHint()` / `nextCheckState()`                         | `RadioBase`                | Qt 按钮接口               |
| `paintEvent(event)`                                                                               | `Radio`                    | 按变体自绘                |
| `enterEvent(event)` / `leaveEvent(event)` / `mousePressEvent(event)` / `mouseReleaseEvent(event)` | `RadioBase`                | hover 与按压反馈          |

### 信号

| 信号            | 载荷                      | 触发时机                     |
| --------------- | ------------------------- | ---------------------------- |
| `value_changed` | `object`（`str \| None`） | `RadioGroup` 当前值变化      |
| `selected`      | `str`                     | `RadioBase` 勾选，携带 value |

### 可选值

| 档位表           | 取值                                                                   |
| ---------------- | ---------------------------------------------------------------------- |
| `VALID_VARIANTS` | `default` / `card`                                                     |
| `VALID_SIZES`    | `sm` / `md` / `lg`                                                     |
| `color`          | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `orientation`    | `vertical` / `horizontal`                                              |
| `theme`          | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/radio/demo.py`](../../examples/radio/demo.py)：基础用法、禁用、默认值、描述、横向排列、受控、非法态、自定义样式与自定义实现。
