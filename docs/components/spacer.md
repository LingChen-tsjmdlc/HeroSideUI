# Spacer —— 间距

`Spacer` 是零尺寸占位件，按官方 x/y spacing 档位用固定尺寸撑出空白，插进 Qt 布局即可控制相邻控件间距。

## 本页内容

- [Spacer —— 间距](#spacer--间距)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [横向间距](#横向间距)
    - [纵向间距](#纵向间距)
    - [双轴间距](#双轴间距)
    - [档位与任意值](#档位与任意值)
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
from hero_side_ui import Spacer
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QHBoxLayout, QWidget
from hero_side_ui import Button, HeroSideUIProvider, Spacer

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QHBoxLayout(window)
layout.setSpacing(0)
layout.addWidget(Button("左边"))
layout.addWidget(Spacer(x=4))
layout.addWidget(Button("右边"))

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 横向间距

`x` 默认 1（4px），控制横向档位；插进 `QHBoxLayout` 时在两个控件之间撑出空白。运行期用 `set_x()` / `x_space()` 读写。

```python
for x in (1, 2, 4, 8):
    row = QWidget()
    h = QHBoxLayout(row)
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(0)
    h.addWidget(Button(f"x={x}"))
    h.addWidget(Spacer(x=x))
    h.addWidget(Button("按钮"))
    layout.addWidget(row)
```

### 纵向间距

`y` 默认 1（4px），控制纵向档位；插进 `QVBoxLayout` 时撑出上下空白。运行期用 `set_y()` / `y_space()` 读写。

```python
from PySide6.QtWidgets import QVBoxLayout

col = QWidget()
v = QVBoxLayout(col)
v.setContentsMargins(0, 0, 0, 0)
v.setSpacing(0)
v.addWidget(Button("上方"))
v.addWidget(Spacer(y=4))
v.addWidget(Button("下方"))
layout.addWidget(col)
```

### 双轴间距

`x` 与 `y` 可同时传入，一个 `Spacer` 同时撑出横向与纵向尺寸。

```python
for kwargs in ({"x": 4}, {"x": 4, "y": 4}):
    box = QWidget()
    h = QHBoxLayout(box)
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(0)
    h.addWidget(Button("A"))
    h.addWidget(Spacer(**kwargs))
    h.addWidget(Button("B"))
    layout.addWidget(box)
```

### 档位与任意值

档位来自 `SPACING_SCALE`，键可为整数、小数或字符串；`"px"` 是 1px 的特例，数字键按档位表换算像素。表外的数字档位原样按像素处理，字符串按表键或去掉 `px` 后缀解析。

```python
for x in ("px", 0, 0.5, 1, 2, 4, 8, 16, 96):
    row = QWidget()
    h = QHBoxLayout(row)
    h.setSpacing(0)
    h.addWidget(Button("A"))
    h.addWidget(Spacer(x=x))
    h.addWidget(Button("B"))
    layout.addWidget(row)
```

| 档位   | 像素 | 档位 | 像素 | 档位 | 像素 |
| ------ | ---- | ---- | ---- | ---- | ---- |
| `"px"` | 1    | 3    | 12   | 8    | 32   |
| 0      | 0    | 3.5  | 14   | 10   | 40   |
| 0.5    | 2    | 4    | 16   | 12   | 48   |
| 1      | 4    | 5    | 20   | 16   | 64   |
| 1.5    | 6    | 6    | 24   | 20   | 80   |
| 2      | 8    | 7    | 28   | 24   | 96   |

> 注意：完整档位表见源码常量 `SPACING_SCALE`，最大档位 96 对应 384px。

### 运行期更新

横纵档位都能运行期修改，修改后立即重算固定尺寸。

```python
spacer = Spacer(x=1, y=1)
spacer.set_x(4)
spacer.set_y(2)
print(spacer.x_space(), spacer.y_space())
```

## 状态、键盘与焦点

- 组件是透明的 `QWidget`，设置 `WA_TransparentForMouseEvents`，不拦截鼠标事件、无键盘焦点与交互信号。
- 尺寸策略为 `Fixed`，`_apply()` 用 `setFixedSize()` 把空白撑出来；`get_margin()` 负责档位换算。
- 空白由本体尺寸撑出，Qt 布局的 `contentsMargins` 不参与父布局几何。

## 行为与边界

- `x` / `y` 默认 1，即横纵各 4px；`get_margin()` 对字符串先查档位表，再尝试去掉 `px` 后缀按整数像素解析。
- 表外数字档位原样按像素返回；非数值字符串会交给 `int()` 解析，调用方需保证输入合法。
- 数字档位与字符串 `"px"` 走不同分支；`"px"` 是 1px 的特例。
- 修改档位后只在尺寸确实变化时调用 `setFixedSize()`，避免无谓重排。

## API

### 构造参数

| 参数     | 类型                             | 默认值 | 说明         |
| -------- | -------------------------------- | ------ | ------------ |
| `x`      | `Space`（`int \| float \| str`） | `1`    | 横向间距档位 |
| `y`      | `Space`（`int \| float \| str`） | `1`    | 纵向间距档位 |
| `parent` | `QWidget \| None`                | `None` | Qt 父对象    |

### 公共方法

| 方法                | 所属类   | 说明                       |
| ------------------- | -------- | -------------------------- |
| `set_x(x)`          | `Spacer` | 设置横向间距档位并刷新尺寸 |
| `set_y(y)`          | `Spacer` | 设置纵向间距档位并刷新尺寸 |
| `x_space()`         | `Spacer` | 返回横向间距档位           |
| `y_space()`         | `Spacer` | 返回纵向间距档位           |
| `get_margin(value)` | 模块函数 | 把档位换算成像素整数       |

### 可选值

| 档位表          | 取值                                                                      |
| --------------- | ------------------------------------------------------------------------- |
| `SPACING_SCALE` | `"px"` / 0 / 0.5 / 1 / 1.5 / 2 / 2.5 / 3 / 3.5 / 4 / … / 96（最大 384px） |
| 字符串像素      | 如 `"12px"` 按 12px 解析                                                  |
| 表外数字        | 原样按像素返回                                                            |

## 运行示例

- [`examples/spacer/demo.py`](../../examples/spacer/demo.py)：横向档位、纵向间距、双轴组合与任意值对照。
