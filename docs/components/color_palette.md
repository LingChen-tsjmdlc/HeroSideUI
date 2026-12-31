# ColorPalette —— 调色板

`ColorPalette` 是固定使用 `Popover` 的快速色板：内置触发按钮打开色块面板，提供主题色、标准色、自动色与自定义颜色入口，选择时发出预览值与确认值。

## 本页内容

- [ColorPalette —— 调色板](#colorpalette--调色板)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [值与自动色](#值与自动色)
    - [触发按钮与文字](#触发按钮与文字)
    - [尺寸](#尺寸)
    - [主题色与标准色](#主题色与标准色)
    - [区域显隐](#区域显隐)
    - [色阶行数](#色阶行数)
    - [滚动与同步](#滚动与同步)
    - [自动色入口与覆盖值](#自动色入口与覆盖值)
    - [自定义颜色入口](#自定义颜色入口)
    - [十六进制格式与透明度](#十六进制格式与透明度)
    - [弹出位置](#弹出位置)
    - [禁用与动画](#禁用与动画)
    - [主题](#主题)
    - [手动开关与运行期更新](#手动开关与运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

`ColorValue` 是信号载荷类型，由 `color_picker` 组件一并导出。

```python
from hero_side_ui import ColorPalette, ColorValue
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import ColorPalette, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

palette = ColorPalette("#006FEE")
palette.value_changed.connect(lambda v: print("preview:", v))
palette.color_selected.connect(lambda v: print("selected:", v))
layout.addWidget(palette)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 值与自动色

`value` 是初始色，接受 `QColor`、HEX 字符串或 `None`（自动色），默认 `#006FEE`；`value()` 返回解析后的 `QColor`，`set_value()` 设置颜色（传 `None` 启用自动色），`is_automatic()` 读取自动色状态。

```python
from PySide6.QtGui import QColor

layout.addWidget(ColorPalette("#006FEE"))
layout.addWidget(ColorPalette(QColor(120, 40, 200)))
layout.addWidget(ColorPalette(None))
p = ColorPalette()
p.set_value(None)
print(p.is_automatic(), p.value())
```

### 触发按钮与文字

`show_trigger` 默认 `True` 创建内置触发按钮；`text` 是按钮上的可选文字。`trigger_widget()` 返回内置按钮，关闭时返回 `None`；不显示内置按钮时可用 `open(near)` 在指定控件旁打开。

```python
from hero_side_ui import Button

layout.addWidget(ColorPalette(text="选择颜色"))
p = ColorPalette(show_trigger=False)
btn = Button("打开色板")
btn.clicked.connect(lambda: p.open(btn))
layout.addWidget(btn)
print(p.trigger_widget())
```

### 尺寸

`size` 取 `sm` / `md` / `lg`，默认 `md`，决定触发按钮与色块尺寸。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(ColorPalette(text=s, size=s))
```

### 主题色与标准色

`theme_colors` 提供主题色列，最多 128 组、每组 1~13 色，`None` 时用内置色阶；`standard_colors` 提供标准色列，合计最多 256 色，`None` 时用内置色系的 500 色号。

```python
columns = tuple((f"#{rgb}", f"#80{rgb}", f"#40{rgb}")
                for rgb in ("006FEE", "7828C8", "18A860"))
layout.addWidget(ColorPalette(theme_colors=columns,
                              standard_colors=("#006FEE", "#7828C8")))
layout.addWidget(ColorPalette())
```

### 区域显隐

`show_theme_colors` 与 `show_standard_colors` 默认 `True`，分别控制主题色区与标准色区。

```python
for tc, sc in ((True, True), (True, False), (False, True)):
    layout.addWidget(ColorPalette(show_theme_colors=tc, show_standard_colors=sc))
```

### 色阶行数

`shade_count` 默认 5，范围 0~5，控制扁平主题基准色自动生成的色阶行数。

```python
for n in (0, 2, 5):
    layout.addWidget(ColorPalette(shade_count=n))
```

### 滚动与同步

`scroll_columns` 默认 2，范围 1~10，控制点击滚动箭头或滚轮一格移动的列数；`sync_scroll` 默认 `False`，为 `True` 时同步主题色与标准色区域的横向滚动。

```python
for c, sync in ((1, False), (2, False), (4, True)):
    layout.addWidget(ColorPalette(scroll_columns=c, sync_scroll=sync))
```

### 自动色入口与覆盖值

`show_automatic` 默认 `True` 显示自动色入口；`automatic_color` 可覆盖自动色的取值，`None` 时跟随主题前景色。自动色开关变化发 `automatic_changed(bool)`。

```python
layout.addWidget(ColorPalette(show_automatic=True))
layout.addWidget(ColorPalette(show_automatic=False))
layout.addWidget(ColorPalette(None, automatic_color="#71717A"))
ColorPalette().automatic_changed.connect(lambda on: print("auto:", on))
```

### 自定义颜色入口

`allow_custom` 默认 `True`，在未传 `show_more_colors` 时决定是否显示「更多颜色」；`show_more_colors` 显式覆盖该开关；`custom_presentation` 指定更多颜色使用的选择器容器，默认 `window`。

```python
layout.addWidget(ColorPalette(allow_custom=True))
layout.addWidget(ColorPalette(allow_custom=False))
layout.addWidget(ColorPalette(show_more_colors=True, custom_presentation="window"))
```

### 十六进制格式与透明度

`hex_format` 默认 `argb`（AARRGGBB），决定 HEX 通道顺序；`show_alpha` 默认 `True`，控制自定义选择器是否总是显示 Alpha 控件。

```python
for fmt in ("argb", "rgb"):
    layout.addWidget(ColorPalette(hex_format=fmt))
layout.addWidget(ColorPalette(show_alpha=True))
layout.addWidget(ColorPalette(show_alpha=False))
```

### 弹出位置

`placement` 默认 `bottom-start`，决定 `Popover` 的首选位置。

```python
for p in ("bottom-start", "top-start", "bottom-end"):
    layout.addWidget(ColorPalette(placement=p))
```

### 禁用与动画

`is_disabled` 默认 `False`；`disable_animation` 关闭弹层与色块滚动动画。

```python
layout.addWidget(ColorPalette(is_disabled=True))
layout.addWidget(ColorPalette(disable_animation=True))
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；`set_theme()` 切换时同步自动颜色。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(ColorPalette(theme=t))
```

### 手动开关与运行期更新

`is_open()` 读取色板是否打开，`open(near)` 在指定控件旁打开，`close()` 收起并把焦点交回当前锚点。

```python
p = ColorPalette()
p.set_value("#7828C8")
p.set_theme("dark")
print(p.is_open(), p.value())
p.open(p.trigger_widget())
p.close()
```

## 状态、键盘与焦点

- 色板弹层打开时发 `opened()`，关闭时发 `closed()`；`eventFilter()` 跟随当前锚点的几何变化，锚点隐藏时关闭色板。
- 色块支持方向键导航，`focusInEvent()` 会把视口外的色块滚入视口，`focusOutEvent()` 移除键盘焦点提示；`navigate(int, int)` 是内部滚动导航信号。
- `value_changed(object)` 在预设值或自定义颜色的实时预览变化时发出 `ColorValue`，`color_selected(object)` 在每次确认色块、自动色或自定义颜色时发出。
- `automatic_changed(bool)` 在自动色模式开启或关闭时发出；`close()` 会把焦点交回当前锚点。
- `theme="auto"` 时跟随 `ThemeProvider`，全局亮暗切换会同步自动颜色与色板配色。

## 行为与边界

- `value=None` 或 `set_value(None)` 启用自动色；自动色取值由 `automatic_color` 覆盖，缺省跟随主题前景色。
- `theme_colors` 最多 128 组、每组 1~13 色；`standard_colors` 合计最多 256 色。
- `shade_count` 范围 0~5；`scroll_columns` 范围 1~10。
- `show_more_colors` 为 `None` 时沿用 `allow_custom`；显式布尔值优先。
- `custom_presentation` 决定「更多颜色」使用的选择器容器；`show_alpha` 控制其 Alpha 控件显隐。
- 色板是 `Popover`，首次访问色块或打开时才物化面板（`_ensure_panel()`），构造期不建全部子控件。
- `show_trigger=False` 时 `trigger_widget()` 返回 `None`，需用 `open(near)` 指定锚点。

## API

### 构造参数

| 参数                   | 类型                            | 默认值           | 说明                                       |
| ---------------------- | ------------------------------- | ---------------- | ------------------------------------------ |
| `value`                | `QColor \| str \| None`         | `"#006FEE"`      | 初始色，`None` 代表自动色                  |
| `text`                 | `str`                           | `""`             | 触发按钮的可选文字                         |
| `show_trigger`         | `bool`                          | `True`           | 是否创建内置触发按钮                       |
| `size`                 | `str`                           | `"md"`           | `sm` / `md` / `lg`                         |
| `theme_colors`         | `Iterable[_ColorGroup] \| None` | `None`           | 主题色列，最多 128 组、每组 1~13 色        |
| `standard_colors`      | `Iterable[_ColorGroup] \| None` | `None`           | 标准色列，合计最多 256 色                  |
| `show_theme_colors`    | `bool`                          | `True`           | 显示主题色区域                             |
| `show_standard_colors` | `bool`                          | `True`           | 显示标准色区域                             |
| `hex_format`           | `str`                           | `"argb"`         | HEX 通道顺序（AARRGGBB）                   |
| `shade_count`          | `int`                           | `5`              | 自动生成的色阶行数，0~5                    |
| `scroll_columns`       | `int`                           | `2`              | 一次滚动移动的列数，1~10                   |
| `sync_scroll`          | `bool`                          | `False`          | 同步主题色与标准色横向滚动                 |
| `show_automatic`       | `bool`                          | `True`           | 显示自动色入口                             |
| `automatic_color`      | `QColor \| str \| None`         | `None`           | 自动色覆盖值，缺省跟随主题前景             |
| `allow_custom`         | `bool`                          | `True`           | 未传 `show_more_colors` 时是否显示更多颜色 |
| `show_more_colors`     | `bool \| None`                  | `None`           | 显式控制更多颜色入口                       |
| `custom_presentation`  | `str`                           | `"window"`       | 更多颜色使用的选择器容器                   |
| `show_alpha`           | `bool`                          | `True`           | 自定义选择器是否总显示 Alpha 控件          |
| `placement`            | `str`                           | `"bottom-start"` | `Popover` 首选位置                         |
| `is_disabled`          | `bool`                          | `False`          | 初始禁用                                   |
| `disable_animation`    | `bool`                          | `False`          | 关闭弹层与滚动动画                         |
| `theme`                | `str`                           | `"auto"`         | `auto` / `light` / `dark`                  |
| `parent`               | `QWidget \| None`               | `None`           | Qt 父对象                                  |

除 `value` 外均为仅关键字参数。

### 公共方法

| 方法                                                                    | 所属类           | 说明                        |
| ----------------------------------------------------------------------- | ---------------- | --------------------------- |
| `value()`                                                               | `ColorPalette`   | 返回当前解析后的 `QColor`   |
| `set_value(value)`                                                      | `ColorPalette`   | 设置颜色，`None` 启用自动色 |
| `is_automatic()`                                                        | `ColorPalette`   | 返回自动色是否开启          |
| `set_theme(theme)`                                                      | `ColorPalette`   | 切换主题并同步自动颜色      |
| `trigger_widget()`                                                      | `ColorPalette`   | 返回内置触发按钮或 `None`   |
| `is_open()` / `open(near)` / `close()`                                  | `ColorPalette`   | 读取/打开/收起色板          |
| `eventFilter(watched, event)` / `hideEvent(event)`                      | `ColorPalette`   | 跟随锚点几何与隐藏状态      |
| `color()` / `theme()`                                                   | `_PaletteSwatch` | 色块颜色与透明底纹主题      |
| `focusInEvent(event)` / `focusOutEvent(event)` / `keyPressEvent(event)` | `_PaletteSwatch` | 键盘导航与焦点提示          |
| `sizeHint()` / `minimumSizeHint()` / `wheelEvent(event)`                | `_SwatchGrid`    | 视口尺寸与滚轮转发          |
| `paintEvent(event)`                                                     | `_SwatchContent` | 共享色块底图绘制            |

### 信号

| 信号                | 载荷                     | 触发时机                         |
| ------------------- | ------------------------ | -------------------------------- |
| `value_changed`     | `object`（`ColorValue`） | 预设值或自定义颜色的实时预览变化 |
| `color_selected`    | `object`（`ColorValue`） | 确认色块、自动色或自定义颜色     |
| `automatic_changed` | `bool`                   | 自动色模式开启或关闭             |
| `opened`            | —                        | 色板弹层打开                     |
| `closed`            | —                        | 色板弹层关闭                     |
| `navigate`          | `int`, `int`             | 色板横向滚动导航                 |

### 可选值

| 档位表                | 取值                                                                 |
| --------------------- | -------------------------------------------------------------------- |
| `size`                | `sm` / `md` / `lg`                                                   |
| `hex_format`          | `argb`（默认，AARRGGBB）/ `rgb`                                      |
| `placement`           | `bottom-start`（默认）/ `top-start` / `bottom-end` 等 `Popover` 位置 |
| `custom_presentation` | `window`（默认）                                                     |
| `shade_count`         | 0~5                                                                  |
| `scroll_columns`      | 1~10                                                                 |
| `theme`               | `auto` / `light` / `dark`                                            |
| `ColorValue`          | 信号载荷类型，由 `color_picker` 组件一并导出                         |

## 运行示例

- [`examples/color_picker/demo.py`](../../examples/color_picker/demo.py)：颜色选择器、色板与屏幕取色，含自定义色板列与自动色。
