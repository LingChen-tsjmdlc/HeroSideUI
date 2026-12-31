# Kbd —— 按键

`Kbd` 是 HeroUI 风格的键盘按键展示组件，把按键名渲染成 SVG 图标、Unicode 字形或可读文字；支持按键序列组合、三档尺寸、五档圆角与平台敏感图标。

## 本页内容

- [Kbd —— 按键](#kbd--按键)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [按键名与序列](#按键名与序列)
    - [直接文本内容](#直接文本内容)
    - [渲染方式](#渲染方式)
    - [尺寸](#尺寸)
    - [圆角](#圆角)
    - [图标平台](#图标平台)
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
from hero_side_ui import Kbd
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QHBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Kbd

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QHBoxLayout(window)
layout.addWidget(Kbd(keys="command"))
layout.addWidget(Kbd(keys="shift"))
layout.addWidget(Kbd(keys="enter"))

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 按键名与序列

`keys` 接受单个按键名字符串、按键名序列或 `None`；`Kbd.valid_keys()` 返回全部合法名称，`keys()` 返回当前列表副本，`set_keys()` 更换并重建显示。

```python
for k in ("command", "shift", "enter", "escape"):
    layout.addWidget(Kbd(keys=k))
layout.addWidget(Kbd(keys=["command", "shift", "K"]))
print(Kbd.valid_keys())
kbd = Kbd(keys="command")
kbd.set_keys(["ctrl", "alt", "delete"])
print(kbd.keys())
```

| 按键类别   | 示例名称                                                      |
| ---------- | ------------------------------------------------------------- |
| 修饰键     | `command` / `shift` / `ctrl` / `alt` / `option` / `fn`        |
| 导航与编辑 | `enter` / `escape` / `tab` / `space` / `backspace` / `delete` |
| 方向键     | `up` / `down` / `left` / `right`                              |

### 直接文本内容

`children` 是直接文本子内容，`None` 或空串时不显示；`children_text()` 读取，`set_children()` 更新并重建显示。

```python
layout.addWidget(Kbd("K"))
layout.addWidget(Kbd("Ctrl + S"))
kbd = Kbd("A")
kbd.set_children("B")
print(kbd.children_text())
```

### 渲染方式

`use_unicode` 默认 `False`，为 `True` 时用 Unicode 字形替代 SVG 图标；`use_label` 默认 `False`，为 `True` 时用可读文字名（如 `Control`）替代符号与图标。运行期用 `set_use_unicode()` / `set_use_label()`，`use_label()` 读取开关。

```python
for kwargs in ({}, {"use_unicode": True}, {"use_label": True}):
    layout.addWidget(Kbd(keys="command", **kwargs))
layout.addWidget(Kbd(keys=["ctrl", "shift", "esc"], use_label=True))
```

### 尺寸

`size` 取 `sm` / `md` / `lg`，默认 `md`，决定内边距、字号、图标尺寸与最小高度；`Kbd.valid_sizes()` 返回合法档位，运行期用 `set_size()`。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Kbd(keys=["command", "K"], size=s))
print(Kbd.valid_sizes())
```

| 档位        | 字号                | 图标尺寸            | 最小高度            |
| ----------- | ------------------- | ------------------- | ------------------- |
| `sm`        | 13px                | 12px                | 20px                |
| `md` / `lg` | 见 `KBD_SIZE_TABLE` | 见 `KBD_SIZE_TABLE` | 见 `KBD_SIZE_TABLE` |

### 圆角

`radius` 默认 `None`（跟随 `size` 推断，三档统一取 `md`）；合法档位由 `Kbd.valid_radii()` 返回，含 `full`。运行期用 `set_radius()`，传 `None` 切回跟随尺寸推断。

```python
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Kbd(keys="command", radius=r))
print(Kbd.valid_radii())
kbd = Kbd(keys="command", radius="lg")
kbd.set_radius(None)
```

### 图标平台

`platform` 取 `auto` / `mac` / `win` / `linux`，默认 `auto`；影响 `fn` / `alt` 等平台敏感图标。`Kbd.valid_platforms()` 返回合法值，运行期用 `set_platform()`。

```python
for p in ("auto", "mac", "win", "linux"):
    layout.addWidget(Kbd(keys=["fn", "alt"], platform=p))
print(Kbd.valid_platforms())
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；运行期用 `set_theme()` 切换，图标与文字会按主题重新着色。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Kbd(keys="command", theme=t))
```

### 运行期更新

按键序列、文本、渲染方式、尺寸、圆角、平台与主题都能运行期修改，无需重建组件。

```python
kbd = Kbd(keys="command")
kbd.set_keys(["ctrl", "shift", "K"])
kbd.set_children("")
kbd.set_use_unicode(False)
kbd.set_use_label(True)
kbd.set_size("lg")
kbd.set_radius("full")
kbd.set_platform("mac")
kbd.set_theme("dark")
print(kbd.keys(), kbd.children_text(), kbd.use_label())
```

## 状态、键盘与焦点

- 组件是展示型 `QFrame`，无键盘焦点与交互信号；按键图标是私有 QLabel 承载的 SVG pixmap，带 tooltip 显示按键名。
- 阴影由公共阴影层绘制（兄弟控件，不占布局）；尺寸策略为 `Maximum` × `Fixed`，宽度贴合内容。
- `theme="auto"` 时注册到 `ThemeProvider`，全局亮暗切换会重算底色、文字与图标着色。

## 行为与边界

- `keys` 优先于 `children` 渲染按键名；两者都不传时显示空框。
- `use_label=True` 时用可读文字名替代符号与图标；`use_unicode=True` 时用 Unicode 字形替代 SVG。
- `radius=None` 是「跟随 size 推断」哨兵，三档尺寸统一取 `md` 圆角；显式传值后 `set_radius(None)` 可切回推断。
- `platform` 只影响平台敏感图标（如 `fn` / `alt`），`auto` 走当前系统默认。
- 合法名称、尺寸、圆角与平台可通过 `valid_keys()` / `valid_sizes()` / `valid_radii()` / `valid_platforms()` 查询。

## API

### 构造参数

| 参数          | 类型              | 默认值   | 说明                             |
| ------------- | ----------------- | -------- | -------------------------------- |
| `children`    | `str`             | `""`     | 直接文本子内容，唯一位置参数     |
| `keys`        | `KbdKeysInput`    | `None`   | 按键名字符串 / 序列 / `None`     |
| `size`        | `str`             | `"md"`   | `sm` / `md` / `lg`               |
| `radius`      | `str \| None`     | `None`   | 圆角档位，`None` 跟随尺寸推断    |
| `platform`    | `str`             | `"auto"` | `auto` / `mac` / `win` / `linux` |
| `theme`       | `str`             | `"auto"` | `auto` / `light` / `dark`        |
| `use_unicode` | `bool`            | `False`  | 用 Unicode 字形替代 SVG          |
| `use_label`   | `bool`            | `False`  | 用可读文字名替代符号与图标       |
| `parent`      | `QWidget \| None` | `None`   | Qt 父对象                        |

除 `children` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                    | 所属类          | 说明                         |
| --------------------------------------------------------------------------------------- | --------------- | ---------------------------- |
| `set_keys(keys)` / `keys()`                                                             | `Kbd`           | 按键序列读写                 |
| `set_children(text)` / `children_text()`                                                | `Kbd`           | 直接文本内容读写             |
| `set_use_unicode(use_unicode)` / `set_use_label(use_label)` / `use_label()`             | `Kbd`           | 渲染方式                     |
| `set_size(size)` / `set_radius(radius)` / `set_platform(platform)` / `set_theme(theme)` | `Kbd`           | 外观、平台与主题             |
| `valid_keys()` / `valid_sizes()` / `valid_radii()` / `valid_platforms()`                | `Kbd`           | 合法档位查询                 |
| `set_color(color)`                                                                      | `_KbdIconLabel` | 按主题色重渲染图标并固定尺寸 |

### 可选值

| 档位表            | 取值                                        |
| ----------------- | ------------------------------------------- |
| `VALID_PLATFORMS` | `auto` / `mac` / `win` / `linux`            |
| `VALID_KBD_SIZES` | `sm` / `md` / `lg`（来自 `KBD_SIZE_TABLE`） |
| `VALID_KBD_RADII` | `none` / `sm` / `md` / `lg` / `full`        |
| `KBD_KEY_NAMES`   | 全部合法按键名，见 `Kbd.valid_keys()`       |
| `theme`           | `auto` / `light` / `dark`                   |

## 运行示例

- [`examples/kbd/demo.py`](../../examples/kbd/demo.py)：默认按键、全部按键名、Unicode 字形、复合键、文本内容、三档尺寸、五档圆角、平台敏感图标与新增 SVG 总览。
