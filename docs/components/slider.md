# Slider —— 滑块

`Slider` 是 HeroUI 风格滑块：label 行加自绘轨道，支持单值/双端区间、步长与刻度、垂直方向、四处内容插槽、数值格式化与拖拽提示。

## 本页内容

- [Slider —— 滑块](#slider--滑块)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [值与范围](#值与范围)
    - [双端区间](#双端区间)
    - [步长与刻度](#步长与刻度)
    - [语义色与尺寸](#语义色与尺寸)
    - [圆角与方向](#圆角与方向)
    - [数值显示与格式化](#数值显示与格式化)
    - [thumb 与动画](#thumb-与动画)
    - [刻度标记与填充偏移](#刻度标记与填充偏移)
    - [内容插槽](#内容插槽)
    - [提示与滚轮](#提示与滚轮)
    - [状态与主题](#状态与主题)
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
from hero_side_ui import Slider
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Slider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
slider = Slider(value=40, color="primary", label="Volume")
slider.value_changed.connect(lambda v: print("value:", v))
layout.addWidget(slider)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 值与范围

`value` 默认 `None`（取 `min_value`），`min_value` 默认 0.0、`max_value` 默认 100.0；`value()` 读取当前值，`set_value()` 按范围与步长归一化后刷新并派发 `value_changed`，`set_range()` 重设范围并重新归一化当前值。

```python
for v in (0, 40, 100):
    layout.addWidget(Slider(value=v, label=f"value={v}"))
layout.addWidget(Slider(value=12.5, min_value=1, max_value=100))
slider.set_range(0, 200)
slider.set_value(150)
print(slider.value())
```

### 双端区间

`value` 传 `(lo, hi)` 序列时启用双 thumb 区间模式；`value_changed` 载荷随之变为 `(float, float)`。

```python
s = Slider(value=(20, 80), label="Range", color="primary")
s.value_changed.connect(lambda pair: print("range:", pair))
layout.addWidget(s)
s.set_value((30, 60))
```

### 步长与刻度

`step` 默认 1.0，可设小数；`show_steps` 默认 `False`，为 `True` 时按步长显示轨道上的点；运行期用 `set_step()` / `set_show_steps()`。

```python
layout.addWidget(Slider(value=12.5, min_value=1, max_value=100, step=0.1,
                        label="Fine-grained"))
for flag in (False, True):
    layout.addWidget(Slider(value=50, step=10, show_steps=flag,
                            label=f"show_steps={flag}"))
slider.set_step(5)
slider.set_show_steps(True)
```

### 语义色与尺寸

`color` 默认 `primary`，可取 `foreground` 与六档语义色；`size` 取 `sm` / `md` / `lg`，默认 `md`。运行期用 `set_color()` / `set_size()`，`set_track_colors()` 还可设置从最小值到最大值的轨道渐变。

```python
for c in ("foreground", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Slider(value=40, color=c, label=c.capitalize()))
for s in ("sm", "md", "lg"):
    layout.addWidget(Slider(value=50, size=s, label=f"Size {s}"))
```

### 圆角与方向

`radius` 默认 `full`，取圆角档位（thumb 圆角随 radius 变化）；`orientation` 默认 `horizontal`，可取 `vertical`。运行期用 `set_radius()` / `set_orientation()`（切换方向会重建 UI）。

```python
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Slider(value=60, size="lg", radius=r, label=f"radius={r}"))
for o in ("horizontal", "vertical"):
    layout.addWidget(Slider(value=60, orientation=o, label=o))
```

> 注意：`MarkT` 类型支持数值、`(数值, 文本)` 或字典形式的刻度；`format_value()` 与 `parse_marks()` 负责解析与显示。

### 数值显示与格式化

`hide_value` 默认 `False`，为 `True` 时隐藏右上数值文字；`value_formatter` 是自定义数值格式化回调。运行期用 `set_hide_value()` / `set_value_formatter()`。

```python
layout.addWidget(Slider(value=12.5, step=0.1, label="自定义格式",
                        value_formatter=lambda v: f"{v:.1f}"))
layout.addWidget(Slider(value=60, hide_value=True, label="隐藏数值"))
slider.set_hide_value(False)
slider.set_value_formatter(lambda v: f"{v:.0f}%")
```

### thumb 与动画

`hide_thumb` 默认 `False` 隐藏滑块，`show_outline` 默认 `False` 显示 thumb 外圈，`disable_thumb_scale` 默认 `False` 关闭拖拽时缩放动画，`disable_animation` 关闭全部动画。运行期用 `set_hide_thumb()` / `set_show_outline()` / `set_disable_thumb_scale()` / `set_disable_animation()`。

```python
for kwargs in ({"hide_thumb": True}, {"show_outline": True},
               {"disable_thumb_scale": True}, {"disable_animation": True}):
    layout.addWidget(Slider(value=50, label=str(kwargs), **kwargs))
```

### 刻度标记与填充偏移

`marks` 接受刻度序列，元素为数值、`(数值, 文本)` 或字典；`fill_offset` 默认 `None`，调整 filler 起点偏移。运行期用 `set_marks()` / `set_fill_offset()`。

```python
for marks in (None, [0, 25, 50, 75, 100],
              [(0, "低"), (50, "中"), (100, "高")]):
    layout.addWidget(Slider(value=50, marks=marks, label=f"marks={marks}"))
layout.addWidget(Slider(value=40, fill_offset=10, label="fill_offset"))
slider.set_marks([0, 50, 100])
slider.set_fill_offset(0)
```

### 内容插槽

`start_content` / `end_content` 是轨道起始侧与结束侧插槽（水平=左/右，垂直=下/上），可为图标名或 `QWidget`；`top_end_content` 是 label 行末尾插槽（如放 `Input` 直输数值），`bottom_start_content` 是轨道下方左侧插槽。运行期用 `set_start_content()` / `set_end_content()` / `set_top_end_content()` / `set_bottom_start_content()`。

```python
from PySide6.QtWidgets import QLabel

for start, end in (("heroicons--minus-solid", "heroicons--plus-solid"),
                   (None, None)):
    layout.addWidget(Slider(value=50, start_content=start, end_content=end,
                            top_end_content=QLabel("上限"),
                            bottom_start_content=QLabel("提示文字")))
slider.set_start_content(None)
slider.set_end_content(None)
```

### 提示与滚轮

`show_tooltip` 默认 `False`，开启后，拖拽提示可以跨出窗口，优先显示在滑块上方，屏幕上方空间不足时翻到下方。`tooltip_props` 是提示配置字典；`enable_wheel` 默认 `False`，开启后滚轮单步调值并发 `change_end`。运行期用 `set_show_tooltip()` / `set_enable_wheel()`。

```python
for kwargs in ({"show_tooltip": True}, {"enable_wheel": True},
               {"show_tooltip": True, "enable_wheel": True}):
    layout.addWidget(Slider(value=50, label=str(kwargs), **kwargs))
slider.set_show_tooltip(True)
slider.set_enable_wheel(True)
```

### 状态与主题

`is_disabled` 默认 `False`；`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`。运行期用 `set_is_disabled()` / `set_theme()`。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Slider(value=50, theme=t))
layout.addWidget(Slider(value=50, is_disabled=True))
slider.set_is_disabled(False)
slider.set_theme("dark")
```

### 运行期更新

值、范围、步长、外观、刻度、插槽、提示与主题都能运行期修改。

```python
slider.set_value(75)
slider.set_range(0, 100)
slider.set_step(1)
slider.set_label("新标签")
slider.set_color("success")
slider.set_size("lg")
slider.set_radius("full")
slider.set_orientation("horizontal")
slider.set_is_disabled(False)
slider.set_hide_value(False)
slider.set_hide_thumb(False)
slider.set_show_outline(False)
slider.set_disable_thumb_scale(False)
slider.set_disable_animation(False)
slider.set_show_steps(False)
slider.set_marks([0, 50, 100])
slider.set_value_formatter(None)
slider.set_fill_offset(None)
slider.set_show_tooltip(False)
slider.set_enable_wheel(False)
slider.set_theme("auto")
```

## 状态、键盘与焦点

- `value_changed(object)` 在值变化时发 `float` 或 `(float, float)`；`valueChanged` 是兼容别名。`change_end(object)` 在鼠标抬起 / 键盘抬起 / 滚轮单步结束时发出。
- `keyPressEvent()` 处理方向键单步、PageUp / PageDown 翻页、Home / End 到极值；`wheelEvent()` 在 `enable_wheel=True` 时单步调值。
- `_SliderCanvas` 把鼠标按下/移动/释放转发给 owner，未被接受时交回父类；`leaveEvent()` 通知清除 hover 态，`paintEvent()` 自绘轨道、填充、step 点、刻度文字与 thumb。
- `enterEvent()` 标记 hover 态并触发画布重绘；`sizeHint()` 保证沿滑动方向的长度不小于建议长度，避免横排布局里被压成一条线。
- `theme="auto"` 时跟随 `ThemeProvider`，同时注册到 `FontProvider`；全局主题或字体变化会刷新文字样式与图标。

## 行为与边界

- `set_value()` / `set_range()` / `set_step()` 都会按范围与步长重新归一化当前值（`clamp_value()` / `snap_value()`）。
- `value` 传 `(lo, hi)` 时是区间模式，`value_changed` 载荷为元组；单值模式为 `float`。
- `show_steps` 显示按步长分布的轨道点；`marks` 由 `parse_marks()` 解析并影响画布最小尺寸。
- `fill_offset` 调整 filler 起点偏移；`orientation` 切换会重建 UI。
- `start_content` / `end_content` 接受图标名或控件；字符串图标走 `_SliderIconLabel.set_icon()`，主题广播时 `apply_theme()` 重新渲染。
- `disable_animation` 关闭全部动画；`disable_thumb_scale` 只关闭拖拽缩放。

## API

### 构造参数

| 参数                      | 类型                              | 默认值          | 说明                                             |
| ------------------------- | --------------------------------- | --------------- | ------------------------------------------------ |
| `value`                   | `ValueT \| None`                  | `None`          | 初始值，单值或 `(lo, hi)`；`None` 取 `min_value` |
| `min_value` / `max_value` | `float`                           | `0.0` / `100.0` | 取值范围                                         |
| `step`                    | `float`                           | `1.0`           | 步长                                             |
| `label`                   | `str`                             | `""`            | label 文案                                       |
| `color`                   | `str`                             | `"primary"`     | 语义色名                                         |
| `size`                    | `str`                             | `"md"`          | `sm` / `md` / `lg`                               |
| `radius`                  | `str`                             | `"full"`        | 圆角档位                                         |
| `orientation`             | `str`                             | `"horizontal"`  | `horizontal` / `vertical`                        |
| `is_disabled`             | `bool`                            | `False`         | 禁用                                             |
| `hide_value`              | `bool`                            | `False`         | 隐藏数值文字                                     |
| `hide_thumb`              | `bool`                            | `False`         | 隐藏 thumb                                       |
| `show_outline`            | `bool`                            | `False`         | 显示 thumb 外圈                                  |
| `disable_thumb_scale`     | `bool`                            | `False`         | 关闭拖拽缩放动画                                 |
| `disable_animation`       | `bool`                            | `False`         | 关闭全部动画                                     |
| `show_steps`              | `bool`                            | `False`         | 显示 step 标记                                   |
| `marks`                   | `Sequence[MarkT] \| None`         | `None`          | 刻度序列                                         |
| `start_content`           | `QWidget \| str \| None`          | `None`          | 轨道起始侧插槽                                   |
| `end_content`             | `QWidget \| str \| None`          | `None`          | 轨道结束侧插槽                                   |
| `top_end_content`         | `QWidget \| None`                 | `None`          | label 行末尾插槽                                 |
| `bottom_start_content`    | `QWidget \| None`                 | `None`          | 轨道下方左侧插槽                                 |
| `value_formatter`         | `Callable[[ValueT], str] \| None` | `None`          | 数值格式化回调                                   |
| `fill_offset`             | `float \| None`                   | `None`          | filler 起点偏移                                  |
| `show_tooltip`            | `bool`                            | `False`         | thumb 拖拽提示                                   |
| `tooltip_props`           | `dict \| None`                    | `None`          | 提示配置                                         |
| `enable_wheel`            | `bool`                            | `False`         | 滚轮调值                                         |
| `theme`                   | `str`                             | `"auto"`        | `auto` / `light` / `dark`                        |
| `parent`                  | `QWidget \| None`                 | `None`          | Qt 父对象                                        |

### 公共方法

| 方法                                                                                                                        | 所属类             | 说明             |
| --------------------------------------------------------------------------------------------------------------------------- | ------------------ | ---------------- |
| `value()` / `set_value(value)` / `set_range(min_value, max_value)` / `set_step(step)`                                       | `_SliderAPIMixin`  | 值与范围         |
| `set_label(label)` / `set_color(color)` / `set_size(size)` / `set_radius(radius)` / `set_orientation(orientation)`          | `_SliderAPIMixin`  | 外观档位         |
| `set_is_disabled(disabled)` / `set_theme(theme)`                                                                            | `_SliderAPIMixin`  | 状态与主题       |
| `set_hide_value(hide)` / `set_hide_thumb(hide)` / `set_show_outline(show)`                                                  | `_SliderAPIMixin`  | 数值与 thumb     |
| `set_disable_thumb_scale(disable)` / `set_disable_animation(disable)` / `set_show_steps(show)`                              | `_SliderAPIMixin`  | 动画与标记       |
| `set_marks(marks)` / `set_value_formatter(fn)` / `set_fill_offset(offset)`                                                  | `_SliderAPIMixin`  | 刻度、格式与填充 |
| `set_show_tooltip(enabled)` / `set_enable_wheel(enabled)`                                                                   | `_SliderAPIMixin`  | 提示与滚轮       |
| `set_start_content(w)` / `set_end_content(w)` / `set_top_end_content(w)` / `set_bottom_start_content(w)`                    | `_SliderAPIMixin`  | 内容插槽         |
| `set_track_colors(colors, checkerboard, thickness)`                                                                         | `_SliderAPIMixin`  | 轨道渐变         |
| `icon_name()` / `set_icon(icon_name)` / `apply_theme()`                                                                     | `_SliderIconLabel` | 插槽图标         |
| `sizeHint()` / `keyPressEvent(event)` / `wheelEvent(event)` / `enterEvent(event)`                                           | `Slider`           | 几何与输入       |
| `mousePressEvent(event)` / `mouseMoveEvent(event)` / `mouseReleaseEvent(event)` / `leaveEvent(event)` / `paintEvent(event)` | `_SliderCanvas`    | 交互转发与自绘   |

### 信号

| 信号            | 载荷                                    | 触发时机                           |
| --------------- | --------------------------------------- | ---------------------------------- |
| `value_changed` | `object`（`float` 或 `(float, float)`） | 值变化                             |
| `change_end`    | `object`                                | 鼠标抬起 / 键盘抬起 / 滚轮单步结束 |
| `valueChanged`  | 同 `value_changed`                      | 兼容别名                           |

### 可选值

| 档位表        | 取值                                                                      |
| ------------- | ------------------------------------------------------------------------- |
| `color`       | `foreground` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `size`        | `sm` / `md` / `lg`                                                        |
| `radius`      | `none` / `sm` / `md` / `lg` / `full`                                      |
| `orientation` | `horizontal` / `vertical`                                                 |
| `theme`       | `auto` / `light` / `dark`                                                 |
| `MarkT`       | `float` / `(float, str)` / `dict`                                         |

## 运行示例

- [`examples/slider/demo.py`](../../examples/slider/demo.py)：语义色、尺寸、圆角、细粒度步长、双端区间、垂直方向、刻度、自定义格式化与顶部/底部插槽。
