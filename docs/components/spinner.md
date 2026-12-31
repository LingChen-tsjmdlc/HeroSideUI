# Spinner —— 加载指示器

`Spinner` 是 HeroUI 风格的 loading 指示器，提供 6 种自绘变体、语义色、尺寸档位与可选标签文字，颜色与尺寸跟随主题与全局字体。

## 本页内容

- [Spinner —— 加载指示器](#spinner--加载指示器)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [变体](#变体)
    - [语义色](#语义色)
    - [尺寸](#尺寸)
    - [标签文字](#标签文字)
    - [主题](#主题)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import Spinner
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Spinner

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
layout.addWidget(Spinner(variant="default", color="primary", size="md", label="加载中"))

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 变体

`variant` 默认 `default`，取 6 种绘制变体：`default`（双相位圆环）、`simple`（单相位圆环）、`gradient`（渐变圆环）、`spinner`（旋转条）、`wave`（波动圆点）、`dots`（跳动圆点）。非法值回退 `default`；运行期用 `set_variant()` / `variant()` 读写。

```python
for v in ("default", "simple", "gradient", "spinner", "wave", "dots"):
    layout.addWidget(Spinner(variant=v, label=v))
```

> 注意：`default` 变体使用两条相位驱动器（缓动 + 线性），其余变体只用一条；切换变体时会同步启停对应驱动。

### 语义色

`color` 默认 `primary`，取六档语义色；`default` 走专用的中性色分支，其余按调色板取主色阶，标签文字同色。非法值回退 `primary`；运行期用 `set_color()` / `color()` 读写。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Spinner(color=c, label=c))
for v in ("default", "gradient", "wave"):
    layout.addWidget(Spinner(variant=v, color="success", label=v))
```

### 尺寸

`size` 默认 `md`，取 `sm` / `md` / `lg`，也接受 `small` / `medium` / `large` 长名；档位决定画布尺寸、线宽、条宽与圆点尺寸。非法值回退 `md`；运行期用 `set_size()` / `size()` 读写。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Spinner(size=s, label=s))
for v in ("spinner", "dots"):
    layout.addWidget(Spinner(variant=v, size="lg", label=v))
```

### 标签文字

`label` 默认 `""`（不显示），非空时在指示器下方显示同色文字；运行期用 `set_label()` / `label()` 读写。

```python
layout.addWidget(Spinner(label="加载中"))
layout.addWidget(Spinner(variant="wave", label=""))
spinner = Spinner()
spinner.set_label("请稍候")
print(spinner.label())
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；运行期用 `set_theme()` 切换并刷新样式。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Spinner(theme=t, label=t))
spinner.set_theme("dark")
```

### 运行期更新

变体、语义色、尺寸、标签与主题都能运行期修改，无需重建组件。

```python
spinner = Spinner(variant="default", color="primary", size="md", label="加载中")
spinner.set_variant("wave")
spinner.set_color("danger")
spinner.set_size("lg")
spinner.set_label("同步中")
spinner.set_theme("auto")
print(spinner.variant(), spinner.color(), spinner.size(), spinner.label())
```

## 状态、键盘与焦点

- 组件是展示型 `QWidget`，无交互信号与键盘焦点；画布 `_SpinnerCanvas` 设置 `WA_TransparentForMouseEvents`，不拦截鼠标。
- 动画由 `PhaseDriver` 驱动相位值，`_SpinnerCanvas.paintEvent()` 按变体把绘制分派到 `paint_default()` / `paint_simple()` / `paint_gradient()` / `paint_spinner()` / `paint_wave()` / `paint_dots()`；宽高非正时直接返回。
- `theme="auto"` 时向 `ThemeProvider` 注册接收广播，全局亮暗切换会刷新指示器与标签配色。

## 行为与边界

- `variant` / `color` / `size` 非法值分别回退 `default` / `primary` / `md`；`set_variant()` 对非法或同名变体直接返回。
- `color="default"` 走专用中性色分支，其余按调色板主色阶；标签文字与指示器同色。
- `label=""` 时不显示文字层；`size` 长名 `small` / `medium` / `large` 与短名等价。
- 切入 `default` 变体时启动第二条相位驱动，切出时停止，避免多余动画。

## API

### 构造参数

| 参数      | 类型              | 默认值      | 说明                                                            |
| --------- | ----------------- | ----------- | --------------------------------------------------------------- |
| `variant` | `str`             | `"default"` | `default` / `simple` / `gradient` / `spinner` / `wave` / `dots` |
| `color`   | `str`             | `"primary"` | 六档语义色                                                      |
| `size`    | `str`             | `"md"`      | `sm` / `md` / `lg`（含长名兼容）                                |
| `label`   | `str`             | `""`        | 可选标签文字，空串不显示                                        |
| `theme`   | `str`             | `"auto"`    | `auto` / `light` / `dark`                                       |
| `parent`  | `QWidget \| None` | `None`      | Qt 父对象                                                       |

### 公共方法

| 方法                                   | 所属类           | 说明                       |
| -------------------------------------- | ---------------- | -------------------------- |
| `set_variant(variant)` / `variant()`   | `Spinner`        | 变体读写并同步驱动器与样式 |
| `set_color(color)` / `color()`         | `Spinner`        | 语义色读写并刷新标签配色   |
| `set_size(size)` / `size()`            | `Spinner`        | 尺寸档位读写并刷新样式     |
| `set_label(label)` / `label()`         | `Spinner`        | 标签文字读写并刷新可见性   |
| `set_theme(theme)`                     | `Spinner`        | 主题切换并刷新样式         |
| `paintEvent(event)`                    | `_SpinnerCanvas` | 按变体分派自绘             |
| `resolve_indicator_color(name, theme)` | 模块函数         | 解析指示器主色             |

### 可选值

| 档位表           | 取值                                                                   |
| ---------------- | ---------------------------------------------------------------------- |
| `VALID_VARIANTS` | `default` / `simple` / `gradient` / `spinner` / `wave` / `dots`        |
| `VALID_COLORS`   | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `VALID_SIZES`    | `sm` / `md` / `lg` / `small` / `medium` / `large`                      |
| `theme`          | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/spinner/demo.py`](../../examples/spinner/demo.py)：6 种变体 × 6 色 × 3 尺寸的全排列展示。
