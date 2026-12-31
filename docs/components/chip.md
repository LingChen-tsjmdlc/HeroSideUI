# Chip —— 标签

`Chip` 是紧凑的标签控件，支持七种变体、六色、三档尺寸、圆角档位、前置头像与前后内容槽位，以及可关闭按钮与关闭回调；单字符且无附加内容时自动渲染成方形。

## 本页内容

- [Chip —— 标签](#chip--标签)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [文本](#文本)
    - [语义色](#语义色)
    - [变体](#变体)
    - [尺寸](#尺寸)
    - [圆角](#圆角)
    - [前置头像](#前置头像)
    - [前后内容](#前后内容)
    - [可关闭与关闭回调](#可关闭与关闭回调)
    - [禁用状态](#禁用状态)
    - [文本可选中](#文本可选中)
    - [主题](#主题)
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
from hero_side_ui import Chip
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QHBoxLayout, QWidget
from hero_side_ui import Chip, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QHBoxLayout(window)

chip = Chip("设计", color="primary", variant="flat", is_closable=True)
chip.closed.connect(lambda: chip.hide())
layout.addWidget(chip)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 文本

`text` 是标签文案，运行期用 `set_text()` / `text()` 读写；单字符且没有头像、前后内容、关闭按钮且变体不是 `dot` 时渲染成方形。

```python
layout.addWidget(Chip("Chip"))
layout.addWidget(Chip("A", color="primary"))
chip = Chip("旧文案")
chip.set_text("新文案")
print(chip.text())
layout.addWidget(chip)
```

### 语义色

`color` 取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`，默认 `default`，决定底色、文字、圆点与关闭按钮配色。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Chip(c.capitalize(), color=c))
```

### 变体

`variant` 取 `solid` / `bordered` / `light` / `flat` / `faded` / `shadow` / `dot`，默认 `solid`；`dot` 会在文本前显示语义色小圆点。

```python
for v in ("solid", "bordered", "light", "flat", "faded", "shadow", "dot"):
    layout.addWidget(Chip(v.capitalize(), color="primary", variant=v))
```

| 变体       | 视觉效果               |
| ---------- | ---------------------- |
| `solid`    | 语义色实底加对比色文字 |
| `bordered` | 透明底加语义色描边     |
| `light`    | 浅色底加语义色文字     |
| `flat`     | 更淡的底色             |
| `faded`    | 淡底加描边             |
| `shadow`   | 实底加投影             |
| `dot`      | 前置语义色小圆点       |

### 尺寸

`size` 取 `sm` / `md` / `lg`，默认 `md`，也接受 `small` / `medium` / `large` 长名称；未命中时回退 `md`，决定高度、字号、头像与关闭图标尺寸。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Chip(s.upper(), color="secondary", variant="flat", size=s))
```

| 档位 | 高度 | 字号 | 头像尺寸 | 关闭图标 | 单字符方形边长 |
| ---- | ---- | ---- | -------- | -------- | -------------- |
| `sm` | 24px | `xs` | 16px     | 16px     | 20px           |
| `md` | 28px | `sm` | 20px     | 18px     | 24px           |
| `lg` | 32px | `md` | 24px     | 20px     | 28px           |

### 圆角

`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `full`（按盒子短边一半折算）；档位对应像素见「API → 可选值」。

```python
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Chip(r, color="success", variant="flat", radius=r))
```

### 前置头像

`avatar` 接受任意 `QWidget`，放在最前面；通常传 `Avatar` 组件。

```python
from hero_side_ui import Avatar

layout.addWidget(Chip("Jane", avatar=Avatar(name="JW", size="sm"), color="primary"))
```

### 前后内容

`start_content` 插在头像之后、文本之前，`end_content` 插在文本之后；两者接受任意 `QWidget`。

```python
from PySide6.QtWidgets import QLabel

layout.addWidget(Chip("带前导", start_content=QLabel("#"), color="secondary"))
layout.addWidget(Chip("带后导", end_content=QLabel("*"), color="warning"))
```

### 可关闭与关闭回调

`is_closable` 默认 `False`，为 `True` 时显示关闭按钮；`on_close` 是关闭时先于 `closed()` 信号调用的回调。关闭只是发射信号与隐藏，不销毁对象，可再次 `show()` 复用。

```python
from hero_side_ui import Button

chips = [Chip(name, color=c, variant="flat", is_closable=True)
         for name, c in (("设计", "primary"), ("前端", "success"),
                         ("后端", "secondary"), ("测试", "warning"),
                         ("运维", "danger"))]
for ch in chips:
    ch.closed.connect(ch.hide)
    layout.addWidget(ch)
restore = Button("恢复全部", variant="flat", size="sm")
restore.clicked.connect(lambda: [ch.show() for ch in chips])
layout.addWidget(restore)
```

```python
layout.addWidget(Chip("带回调", is_closable=True,
                      on_close=lambda: print("closing")))
```

### 禁用状态

`is_disabled` 默认 `False`，禁用时半透明并拦截关闭按钮等交互；运行期用 `set_disabled()` 切换。

```python
for c, v in (("primary", "solid"), ("danger", "flat")):
    layout.addWidget(Chip("Disabled", color=c, variant=v, is_disabled=True))
```

### 文本可选中

`is_text_selectable` 默认 `False`，为 `True` 时标签文字可选中复制。

```python
layout.addWidget(Chip("可选中", is_text_selectable=True))
layout.addWidget(Chip("不可选中"))
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；从 `auto` 切到固定主题会取消注册，避免全局广播覆盖显式设定。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Chip(f"Theme {t}", theme=t))
```

### 运行期更新

文本、外观与状态都能运行期修改，无需重建标签。

```python
chip = Chip("初始")
chip.set_text("更新")
chip.set_color("success")
chip.set_variant("dot")
chip.set_size("lg")
chip.set_radius("md")
chip.set_disabled(False)
chip.set_closable(True)
chip.set_theme("dark")
```

## 状态、键盘与焦点

- 组件是展示型 `QWidget`，无键盘焦点；关闭按钮是内嵌的仅图标 `Button`，交互由鼠标驱动。
- `closed()` 在点击关闭按钮时发出，`on_close` 回调先于信号执行；关闭后组件隐藏但对象仍在。
- 禁用态半透明并拦截交互；`is_text_selectable` 决定文本层是否接受选中操作。
- `theme="auto"` 时注册到 `ThemeProvider`，全局亮暗切换会重算配色与 dot 颜色。

## 行为与边界

- 单字符且没有 `avatar` / `start_content` / `end_content` / 关闭按钮、变体不是 `dot` 时渲染成方形。
- `size` 非法值静默回退 `md`；`radius="full"` 按盒子短边一半折算。
- `variant="dot"` 会显示前置小圆点；`set_variant()` 切换时同步圆点可见性。
- `CHIP_SIZES` 提供 `small` / `medium` / `large` 长名兼容；`CHIP_DOT_SIZE` 固定圆点直径。
- `on_close` 回调与 `closed` 信号按「回调 → 信号 → 隐藏」顺序执行，不销毁对象。
- 文本层用 `Text` 组件承载，字号与配色由 `CHIP_SIZES` 和主题共同决定。

## API

### 构造参数

| 参数                 | 类型                         | 默认值      | 说明                                                                 |
| -------------------- | ---------------------------- | ----------- | -------------------------------------------------------------------- |
| `text`               | `str`                        | `""`        | 标签文本                                                             |
| `color`              | `str`                        | `"default"` | 语义色                                                               |
| `variant`            | `str`                        | `"solid"`   | `solid` / `bordered` / `light` / `flat` / `faded` / `shadow` / `dot` |
| `size`               | `str`                        | `"md"`      | `sm` / `md` / `lg`，非法值回退 `md`                                  |
| `radius`             | `str`                        | `"full"`    | 圆角档位，`full` 按盒子短边一半折算                                  |
| `avatar`             | `QWidget \| None`            | `None`      | 前置头像控件                                                         |
| `start_content`      | `QWidget \| None`            | `None`      | 头像之后、文本之前的自定义控件                                       |
| `end_content`        | `QWidget \| None`            | `None`      | 文本之后的自定义控件                                                 |
| `is_disabled`        | `bool`                       | `False`     | 禁用态                                                               |
| `is_closable`        | `bool`                       | `False`     | 是否显示关闭按钮                                                     |
| `on_close`           | `Callable[[], None] \| None` | `None`      | 关闭时先于 `closed` 信号调用                                         |
| `is_text_selectable` | `bool`                       | `False`     | 文本是否可选中                                                       |
| `theme`              | `str`                        | `"auto"`    | `auto` / `light` / `dark`                                            |
| `parent`             | `QWidget \| None`            | `None`      | Qt 父对象                                                            |

### 公共方法

| 方法                        | 所属类 | 说明                                |
| --------------------------- | ------ | ----------------------------------- |
| `set_text(text)` / `text()` | `Chip` | 更新或读取标签文本                  |
| `set_color(color)`          | `Chip` | 切换语义色并重算配色                |
| `set_variant(variant)`      | `Chip` | 切换变体并同步 dot 可见性           |
| `set_size(size)`            | `Chip` | 切换尺寸并同步字号、图标与间距      |
| `set_radius(radius)`        | `Chip` | 切换圆角档位并重算 QSS              |
| `set_disabled(disabled)`    | `Chip` | 切换禁用状态                        |
| `set_closable(closable)`    | `Chip` | 切换关闭按钮显隐                    |
| `set_theme(theme)`          | `Chip` | 切换主题并维护 `ThemeProvider` 注册 |
| `resizeEvent(event)`        | `Chip` | 同步背景面尺寸                      |

### 信号

| 信号     | 载荷 | 触发时机                                |
| -------- | ---- | --------------------------------------- |
| `closed` | —    | 点击关闭按钮时，`on_close` 回调之后发出 |

### 可选值

| 档位表                | 取值                                                                   |
| --------------------- | ---------------------------------------------------------------------- |
| `VALID_CHIP_VARIANTS` | `solid` / `bordered` / `light` / `flat` / `faded` / `shadow` / `dot`   |
| `VALID_CHIP_SIZES`    | `sm` / `md` / `lg`（高 24px / 28px / 32px，长名兼容）                  |
| `VALID_CHIP_RADII`    | `none` 0px / `sm` 4px / `md` 8px / `lg` 14px / `full` 按短边折算       |
| `color`               | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `CHIP_DOT_SIZE`       | 8px 圆点直径                                                           |

## 运行示例

- [`examples/chip/demo.py`](../../examples/chip/demo.py)：语义色、七种变体、三档尺寸、五档圆角、禁用、可关闭、dot 变体与单字符标签。
