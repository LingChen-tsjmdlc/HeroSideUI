# Divider —— 分隔线

`Divider` 继承 `QFrame`，绘制水平或垂直分割线；水平方向可在中间放文字，线色可自定义或跟随主题。

## 本页内容

- [Divider —— 分隔线](#divider--分隔线)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [方向](#方向)
    - [线色](#线色)
    - [中间文字](#中间文字)
    - [文字字号](#文字字号)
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
from hero_side_ui import Divider
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Body, Divider, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
layout.addWidget(Body("上方内容"))
layout.addWidget(Divider())
layout.addWidget(Body("下方内容"))

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 方向

`orientation` 取 `horizontal` / `vertical`，默认 `horizontal`；垂直线固定宽度并沿垂直方向伸展，水平线沿水平方向伸展。运行期用 `set_orientation()` 切换并重算样式。

```python
from PySide6.QtWidgets import QHBoxLayout

layout.addWidget(Divider(orientation="horizontal"))
row = QWidget()
row_layout = QHBoxLayout(row)
row_layout.addWidget(Body("左侧"))
row_layout.addWidget(Divider(orientation="vertical"))
row_layout.addWidget(Body("右侧"))
layout.addWidget(row)
```

> 注意：垂直分割线永远不带中间文字。

### 线色

`color` 默认 `None`（跟随主题：亮色取 `default-200`、暗色取 `default-700`），传入十六进制色值可自定义线色；运行期用 `set_color()` 更新。

```python
layout.addWidget(Divider())
for c in ("#006FEE", "#7828C8", "#17C964", "#F5A524", "#F31260"):
    layout.addWidget(Divider(color=c))
```

### 中间文字

`text` 是水平分割线中间的文字，默认 `None`；非空时改为自绘「两侧线段 + 居中文字」。运行期用 `set_text()` / `text()` 读写。

```python
for t in ("OR", "Continue with email", "或"):
    layout.addWidget(Divider(text=t))
```

### 文字字号

`text_size` 默认 12，决定中间文字字号并影响带文字模式的高度；运行期用 `set_text_size()` / `text_size()` 读写。

```python
for s in (12, 13, 16):
    layout.addWidget(Divider(text="Section Title", text_size=s))
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；`auto` 时注册到 `ThemeProvider` 与 `FontProvider`，全局主题或字体变化会重算线色与文字。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Divider(text=t, theme=t))
```

### 运行期更新

方向、线色、文字与主题都能运行期修改，无需重建分割线。

```python
d = Divider()
d.set_orientation("horizontal")
d.set_color("#006FEE")
d.set_text("OR")
d.set_text_size(14)
d.set_theme("dark")
print(d.text(), d.text_size())
```

## 状态、键盘与焦点

- 组件是纯展示的 `QFrame`，无交互信号、无键盘焦点。
- 水平带文字时由 `paintEvent()` 自绘两侧线段与居中文字；水平纯线与垂直线走 QSS 背景色。
- `theme="auto"` 时注册到 `ThemeProvider`，同时注册到 `FontProvider`；全局字体变化会重算带文字模式的高度。

## 行为与边界

- `orientation="vertical"` 时不显示 `text`；`set_orientation()` 切换会重算样式与尺寸策略。
- `color=None` 时线色跟随主题，`text` 的文字色也只跟随主题，不受 `color` 影响。
- 水平带文字模式会清空 QSS 并改用自绘，高度由字体行高与留白决定；`sizeHint()` 沿长边的首选长度取全库统一的建议宽度。
- 垂直线固定宽度、垂直方向 `Expanding`；水平纯线固定高度、水平方向 `Expanding`。

## API

### 构造参数

| 参数          | 类型              | 默认值         | 说明                        |
| ------------- | ----------------- | -------------- | --------------------------- |
| `orientation` | `str`             | `"horizontal"` | `horizontal` / `vertical`   |
| `theme`       | `str`             | `"auto"`       | `auto` / `light` / `dark`   |
| `color`       | `str \| None`     | `None`         | 自定义线色，`None` 跟随主题 |
| `text`        | `str \| None`     | `None`         | 中间文字，仅水平生效        |
| `text_size`   | `int`             | `12`           | 中间文字字号                |
| `parent`      | `QWidget \| None` | `None`         | Qt 父对象                   |

### 公共方法

| 方法                                  | 所属类    | 说明                                |
| ------------------------------------- | --------- | ----------------------------------- |
| `set_orientation(orientation)`        | `Divider` | 切换方向并重算样式                  |
| `set_theme(theme)`                    | `Divider` | 切换主题并维护 `ThemeProvider` 注册 |
| `set_color(color)`                    | `Divider` | 设置自定义线色                      |
| `set_text(text)` / `text()`           | `Divider` | 中间文字读写                        |
| `set_text_size(size)` / `text_size()` | `Divider` | 文字字号读写                        |
| `paintEvent(event)`                   | `Divider` | 自绘带文字的水平分割线              |
| `sizeHint()`                          | `Divider` | 沿长边的首选长度                    |

### 可选值

| 档位表        | 取值                                                              |
| ------------- | ----------------------------------------------------------------- |
| `orientation` | `horizontal` / `vertical`                                         |
| `theme`       | `auto` / `light` / `dark`                                         |
| `color`       | 任意十六进制色值；`None` 时亮色 `default-200`、暗色 `default-700` |

## 运行示例

- [`examples/divider/demo.py`](../../examples/divider/demo.py)：水平/垂直分割线、自定义颜色、带文字与文字字号。
