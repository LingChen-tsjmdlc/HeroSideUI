# Progress —— 进度条

`Progress` 是线性进度条（label 行 + 自绘轨道/指示器），`CircularProgress` 是圆形进度条；两者都支持语义色、尺寸、未定态、禁用与主题跟随，线性版另有圆角与斜纹。

## 本页内容

- [Progress —— 进度条](#progress--进度条)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [进度值与范围](#进度值与范围)
    - [标签与数值显示](#标签与数值显示)
    - [语义色](#语义色)
    - [尺寸](#尺寸)
    - [圆角与描边宽度](#圆角与描边宽度)
    - [斜纹与未定态](#斜纹与未定态)
    - [禁用与动画](#禁用与动画)
    - [主题](#主题)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [Progress 构造参数](#progress-构造参数)
    - [CircularProgress 差异参数](#circularprogress-差异参数)
    - [公共方法](#公共方法)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import CircularProgress, Progress
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Progress

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
progress = Progress(value=60, color="primary", label="下载进度",
                    show_value_label=True)
layout.addWidget(progress)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 进度值与范围

`value` 默认 0.0，`min_value` 默认 0.0、`max_value` 默认 100.0，初始值会夹紧到值域；`value()` 读取当前值，`set_value()` 设置并播放过渡动画，`set_range()` 更新范围并重新夹紧当前值。

```python
for v in (0, 25, 60, 100):
    layout.addWidget(Progress(value=v, show_value_label=True))
layout.addWidget(Progress(value=75, min_value=50, max_value=150))
progress.set_range(0, 200)
progress.set_value(120)
print(progress.value())
```

### 标签与数值显示

`label` 是左上（圆形为下方）说明文字，`show_value_label` 默认 `False` 决定是否显示进度值，`value_label_formatter` 是自定义格式化回调 `(value, min, max)`。运行期用 `set_label()` / `set_show_value_label()`。

```python
layout.addWidget(Progress(value=60, label="下载进度"))
layout.addWidget(Progress(value=60, label="自定义", show_value_label=True,
                          value_label_formatter=lambda v, lo, hi: f"{v:.0f}/{hi:.0f}"))
layout.addWidget(CircularProgress(value=60, label="存储", show_value_label=True))
progress.set_label("新标签")
progress.set_show_value_label(True)
```

### 语义色

`color` 默认 `primary`，取六档语义色；未知色名回退到 `primary`。运行期用 `set_color()` 并立即重绘。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Progress(value=60, color=c, label=c.capitalize(),
                              show_value_label=True))
for c in ("default", "primary", "success", "danger"):
    layout.addWidget(CircularProgress(value=60, color=c))
```

### 尺寸

`size` 取 `sm` / `md` / `lg`，默认 `md`，决定轨道高度（线性）或直径（圆形）与字号；运行期用 `set_size()`。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Progress(value=65, size=s, label=f"Size {s}",
                              show_value_label=True))
for s in ("sm", "md", "lg"):
    layout.addWidget(CircularProgress(value=65, size=s))
```

### 圆角与描边宽度

线性 `Progress` 的 `radius` 默认 `full`，取圆角档位；圆形 `CircularProgress` 用 `stroke_width`（默认 `None` 按尺寸档位）覆盖环的描边宽度。运行期用 `set_radius()`。

```python
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Progress(value=55, radius=r, label=f"radius={r}",
                              show_value_label=True))
for w in (None, 4.0, 8.0):
    layout.addWidget(CircularProgress(value=55, stroke_width=w))
```

### 斜纹与未定态

`is_striped`（仅线性）默认 `False`，为 `True` 时指示器显示流动斜纹；`is_indeterminate` 默认 `False`，开启后线性版显示循环滑块、圆形版显示持续旋转的弧。运行期用 `set_is_striped()` / `set_is_indeterminate()`。

```python
for c in ("primary", "success", "warning", "danger"):
    layout.addWidget(Progress(value=70, color=c, is_striped=True,
                              label=f"{c} striped", show_value_label=True))
layout.addWidget(Progress(is_indeterminate=True, label="加载中"))
layout.addWidget(CircularProgress(is_indeterminate=True))
progress.set_is_striped(True)
progress.set_is_indeterminate(False)
```

> 注意：`CircularProgress` 没有 `radius` 与 `is_striped` 参数。

### 禁用与动画

`is_disabled` 默认 `False`（半透明并禁用手势），`disable_animation` 关闭确定态过渡、斜纹流动与旋转动画。运行期用 `set_is_disabled()`。

```python
layout.addWidget(Progress(value=60, is_disabled=True))
layout.addWidget(Progress(value=60, disable_animation=True))
layout.addWidget(CircularProgress(value=60, is_disabled=True))
progress.set_is_disabled(False)
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；运行期用 `set_theme()` 切换，会重算轨道、指示器与文字配色。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Progress(value=60, theme=t))
progress.set_theme("dark")
```

### 运行期更新

值、范围、外观、变体、禁用态与主题都能运行期修改。

```python
progress.set_value(80)
progress.set_range(0, 100)
progress.set_color("success")
progress.set_size("lg")
progress.set_radius("md")
progress.set_is_striped(False)
progress.set_is_indeterminate(False)
progress.set_is_disabled(False)
progress.set_label("完成度")
progress.set_show_value_label(True)
progress.set_theme("auto")
circle = CircularProgress(value=30)
circle.set_value(70)
circle.set_color("warning")
circle.set_size("lg")
circle.set_is_indeterminate(False)
circle.set_label("同步中")
```

## 状态、键盘与焦点

- 组件是展示型 `QWidget`，无交互信号与键盘焦点；`is_disabled` 时半透明并禁用手势。
- 线性轨道由 `_LinearTrack` 自绘：确定态过渡走 `anim_ratio` 属性补间，未定态滑块与斜纹流动各有独立动画实例（`start_indeterminate()` / `stop_indeterminate()` / `start_stripe_flow()` / `stop_stripe_flow()` / `animate_to()` 驱动）。
- 圆形由 `_CircularSvg.paintEvent()` 自绘轨道圈与指示弧，未定态用 `SpinAnimation` 驱动旋转弧。
- `theme="auto"` 时注册到 `ThemeProvider`，全局亮暗切换会重算轨道、指示器与文字配色。

## 行为与边界

- `value` 构造、`set_value()` 与 `set_range()` 都会把值夹紧到 `[min_value, max_value]`。
- `CircularProgress` 参数与 `Progress` 大致相同，但没有 `radius` / `is_striped`，多了 `stroke_width`；`show_value_label` 在圆形版控制环心数值显示。
- 未知 `color` 回退 `primary`；`size` 取 `sm` / `md` / `lg`。
- `is_indeterminate=True` 时不显示确定态进度，线性版走循环滑块、圆形版走旋转弧；`disable_animation` 关闭对应动画。
- `value_label_formatter` 未传时显示百分比；传入回调时用其返回值作为右上（或环心）文案。
- 线性版尺寸策略为水平 `Expanding`，宽度取全库统一建议宽度；`sizeHint()` / `minimumSizeHint()` 由自绘轨道给出。

## API

### Progress 构造参数

| 参数                    | 类型               | 默认值      | 说明                               |
| ----------------------- | ------------------ | ----------- | ---------------------------------- |
| `value`                 | `float`            | `0.0`       | 初始进度值，夹紧到值域             |
| `min_value`             | `float`            | `0.0`       | 范围下界                           |
| `max_value`             | `float`            | `100.0`     | 范围上界                           |
| `label`                 | `str`              | `""`        | 左上说明文字                       |
| `show_value_label`      | `bool`             | `False`     | 右上显示进度值                     |
| `value_label_formatter` | `Callable \| None` | `None`      | 自定义值格式化 `(value, min, max)` |
| `color`                 | `str`              | `"primary"` | 语义色                             |
| `size`                  | `str`              | `"md"`      | `sm` / `md` / `lg`                 |
| `radius`                | `str`              | `"full"`    | 轨道圆角档位                       |
| `is_striped`            | `bool`             | `False`     | 斜纹填充                           |
| `is_indeterminate`      | `bool`             | `False`     | 未定态循环滑块                     |
| `is_disabled`           | `bool`             | `False`     | 禁用                               |
| `disable_animation`     | `bool`             | `False`     | 关闭过渡与流动动画                 |
| `theme`                 | `str`              | `"auto"`    | `auto` / `light` / `dark`          |
| `parent`                | `QWidget \| None`  | `None`      | Qt 父对象                          |

### CircularProgress 差异参数

| 参数           | 类型            | 默认值 | 说明                           |
| -------------- | --------------- | ------ | ------------------------------ |
| `stroke_width` | `float \| None` | `None` | 覆盖环描边宽度，缺省按尺寸档位 |

其余 `value` / `min_value` / `max_value` / `label` / `show_value_label` / `value_label_formatter` / `color` / `size` / `is_indeterminate` / `is_disabled` / `disable_animation` / `theme` / `parent` 与 `Progress` 同名同义；没有 `radius` 与 `is_striped`。

### 公共方法

| 方法                                                                                                                                     | 所属类                          | 说明                 |
| ---------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- | -------------------- |
| `value()` / `set_value(v)` / `set_range(min_value, max_value)`                                                                           | `Progress` / `CircularProgress` | 进度值与范围         |
| `set_color(color)` / `set_size(size)` / `set_theme(theme)`                                                                               | `Progress` / `CircularProgress` | 外观与主题           |
| `set_label(label)` / `set_show_value_label(show)`                                                                                        | `Progress` / `CircularProgress` | 标签与数值显示       |
| `set_is_indeterminate(indet)` / `set_is_disabled(disabled)`                                                                              | `Progress` / `CircularProgress` | 未定态与禁用         |
| `set_radius(radius)` / `set_is_striped(striped)`                                                                                         | `Progress`                      | 圆角与斜纹           |
| `sizeHint()` / `minimumSizeHint()`                                                                                                       | `_LinearTrack`                  | 线性轨道建议尺寸     |
| `start_indeterminate()` / `stop_indeterminate()` / `start_stripe_flow()` / `stop_stripe_flow()` / `animate_to(ratio, disable_animation)` | `_LinearTrack`                  | 动画通道             |
| `paintEvent(event)`                                                                                                                      | `_CircularSvg`                  | 圆形轨道与指示弧自绘 |

### 可选值

| 档位表                    | 取值                                                                   |
| ------------------------- | ---------------------------------------------------------------------- |
| `color`                   | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `size`                    | `sm` / `md` / `lg`                                                     |
| `radius`（仅 `Progress`） | `none` / `sm` / `md` / `lg` / `full`                                   |
| `theme`                   | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/progress/demo.py`](../../examples/progress/demo.py)：线性与圆形进度条的语义色、尺寸、圆角、斜纹、未定态与运行时数值更新。
