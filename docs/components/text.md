# Text —— 文字

`Text` 是主题感知的统一文字组件，把字号、字重、颜色、透明度、选区配色与全局字体切换收在一处；另提供标题、副标题、辅助提示、正文与单行省略等语义化变体。

## 本页内容

- [Text —— 文字](#text--文字)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [文本内容与格式](#文本内容与格式)
    - [字号](#字号)
    - [字重](#字重)
    - [颜色](#颜色)
    - [透明度](#透明度)
    - [选区行为](#选区行为)
    - [主题](#主题)
    - [语义化变体](#语义化变体)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [Text 构造参数](#text-构造参数)
    - [语义化变体构造参数](#语义化变体构造参数)
    - [公共方法](#公共方法)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import Body, Caption, Subtitle, Text, Title
from hero_side_ui.components.text import SIZE_MAP, WEIGHT_MAP, ElidedText
```

`Text` 是文字本体；`Title` / `Subtitle` / `Caption` / `Body` 是预设字号与颜色的语义化变体，`ElidedText` 按可见宽度绘制单行省略文本；`SIZE_MAP` 与 `WEIGHT_MAP` 是字号、字重档位表的只读视图。

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication
from hero_side_ui import HeroSideUIProvider, Text

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

label = Text("Hello HeroSideUI", size="lg", weight="medium", color="primary")
label.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app` 与 `label`。

## 用法

### 文本内容与格式

`text` 默认 `""`，是唯一位置参数，运行期用 `setText()` 修改；`rich_text` 默认 `False`，为 `True` 时按富文本渲染并不锁定字体样式名；`word_wrap` 默认 `False`，为 `True` 时超出宽度自动换行。`setTextFormat()` 可切换 Qt 文本格式，改动后配色与透明背景会同步刷新。

```python
from PySide6.QtCore import Qt

for rich in (False, True):
    for wrap in (False, True):
        t = Text("一段可以很长的说明文字", rich_text=rich, word_wrap=wrap)
        t.show()

label.setText("更新后的文字")
label.setTextFormat(Qt.TextFormat.PlainText)
label.setTextFormat(Qt.TextFormat.AutoText)
```

### 字号

`size` 默认 `"md"`，取 `xs` / `sm` / `md` / `lg` / `xl` 与 `2xl` ~ `9xl`，也可直接给像素数值；`SIZE_MAP` 可读出各档位的实际像素值。运行期用 `set_size()` 修改。

```python
for s in ("xs", "sm", "md", "lg", "xl", "2xl", "3xl", "4xl", "5xl", "6xl", "7xl", "8xl", "9xl", 20):
    t = Text(f"size={s}", size=s)
    t.show()

print(SIZE_MAP["md"])
label.set_size("2xl")
```

### 字重

`weight` 默认 `"normal"`，取 `extralight` / `light` / `normal` / `medium` / `bold` / `black`，另有等价别名 `regular` / `heavy`，也可给整数或 `QFont.Weight`；`WEIGHT_MAP` 可读出各档位对应的 Qt 字重。运行期用 `set_weight()` 修改。

```python
from PySide6.QtGui import QFont

for w in ("extralight", "light", "normal", "regular", "medium", "bold", "black", "heavy", 350, QFont.Weight.Medium):
    t = Text(f"weight={w}", weight=w)
    t.show()

print(WEIGHT_MAP["bold"])
label.set_weight("black")
```

### 颜色

`color` 默认 `None`，使用主题默认正文色；可传语义色 token（`primary`、`danger-500` 等）、十六进制或 `rgb()` / `rgba()` 字符串、Qt 命名色、`QColor`，以及三元组或四元组。运行期用 `set_color()` 修改，传 `None` 恢复默认；`text_color` 属性读取叠加透明度后的实际渲染色。

```python
from PySide6.QtGui import QColor

values = (
    None, "primary", "danger-500", "#FF8800", "rgba(220, 38, 38, 0.6)",
    "indianred", QColor("teal"), (255, 0, 0), (255, 0, 0, 128),
)
for c in values:
    t = Text(f"color={c}", color=c)
    t.show()
    print(t.text_color.name())

label.set_color("success")
label.set_color(None)
```

### 透明度

`transparency` 默认 `1.0`，叠加在颜色自身的 alpha 上，取值夹到 `0` ~ `1`；运行期用 `set_transparency()` 修改。

```python
for a in (0.0, 0.25, 0.4, 0.75, 1.0, 1.5, -0.3):
    t = Text(f"transparency={a}", size="lg", color="primary", transparency=a)
    t.show()

label.set_transparency(0.4)
label.set_transparency(1.0)
```

### 选区行为

`selectable` 默认 `True`，允许框选与复制；`force_selection_text_color` 默认 `True`，框选后强制使用主题选区文字色；`selection_adapts_color` 默认 `False`，为 `True` 时选区底色跟随文字颜色适配。运行期对应 `set_selectable()` / `set_force_selection_text_color()` / `set_selection_adapts_color()`。

```python
for flag in (False, True):
    t = Text(f"selectable={flag}", selectable=flag)
    u = Text(f"force={flag}", color="primary", force_selection_text_color=flag)
    v = Text(f"adapts={flag}", color="danger", selection_adapts_color=flag)
    w = Text("组合", color="warning", force_selection_text_color=flag, selection_adapts_color=flag)

label.set_selectable(False)
label.set_selectable(True)
label.set_force_selection_text_color(False)
label.set_selection_adapts_color(True)
```

### 主题

`theme` 默认 `"auto"`，取 `auto` / `light` / `dark`；`auto` 跟随全局 `ThemeProvider`，固定主题只作用于本组件，`theme` 属性读取当前生效的明暗主题。运行期用 `set_theme()` 切换。

```python
for theme in ("auto", "light", "dark"):
    t = Text(f"theme={theme}", size="lg", theme=theme)
    t.show()
    print(t.theme)

label.set_theme("dark")
label.set_theme("auto")
```

### 语义化变体

`Title` 用 `level` 取 `1` / `2` / `3` 映射大字号与粗字重；`Subtitle` 与 `Caption` 未指定颜色时按主题取不同层级的灰色；`Body` 等价默认正文并默认开启自动换行；`ElidedText` 保留完整文案但按可见宽度绘制右侧省略。

```python
for level in (1, 2, 3):
    t = Title(f"标题 level={level}", level=level)

for cls in (Subtitle, Caption, Body, ElidedText):
    t = cls("语义化文字示例", color="primary")

body = Body("一段很长的正文", word_wrap=False)
narrow = ElidedText("这段文字在空间不足时会省略")
print(narrow.minimumSizeHint())
```

### 运行期更新

字号、字重、颜色、透明度、选区行为、可选中性与主题都有对应 setter，改动后字体、调色板与样式会一起刷新。

```python
label.setText("动态文字")
label.set_size("lg")
label.set_weight("medium")
label.set_color("primary")
label.set_transparency(1.0)
label.set_force_selection_text_color(True)
label.set_selection_adapts_color(False)
label.set_selectable(True)
label.set_theme("auto")
print(label.text_color.name(), label.theme)
```

## 状态、键盘与焦点

- `selectable=True` 时使用 `TextBrowserInteraction` 并设 `ClickFocus`，`False` 时改用 `NoTextInteraction` 与 `NoFocus`，运行期由 `set_selectable()` 同步。
- 非 `Shift` 修饰的左键点击会先清空当前选区；按住 `Shift` 点击保留选区以支持连续选择。
- 失去焦点时清空选区，但右键菜单借用焦点或当前组件是菜单来源时保留选区。
- 样式抛光事件后恢复明确设置过的字体与正文、选区调色板；父样式或调色板变化时也会恢复组件自己设置的文字色。
- `ElidedText` 在字体、样式或方向改变时清除省略缓存，绘制时按内容区域宽度重新计算省略文本。

## 行为与边界

- 未知字号 token 回落到 `md`；给定数值时至少取 `1`。未知字重字符串抛 `ValueError`，其它类型抛 `TypeError`。
- `transparency` 非数值时回退 `1.0`，小于 `0` 夹到 `0`，大于 `1` 夹到 `1`。
- `color` 解析失败或传入长度不合法的颜色元组时回落到主题默认正文色；`Subtitle` / `Caption` 在未指定颜色时按主题取灰色，不随默认正文色。
- `rich_text=True` 时富文本模式不锁定字体样式名，并使用透明背景样式；`setText()` 与 `setTextFormat()` 都会重新同步配色。
- `theme` 从 `auto` 切到固定主题时注销全局注册；`auto` 模式响应 `ThemeProvider` 广播并只刷新文字色。
- 无论主题模式如何都会注册到 `FontProvider`，全局字体切换后复用相同配置的字体；组件同时向 `ContextMenuProvider` 注册。
- `Title` 的 `level` 未命中档位时回退最大字号；语义化变体把额外关键字参数转发给 `Text`。
- `ElidedText` 的 `minimumSizeHint()` 宽度为 `0`，允许水平压缩但保留文字高度。

## API

### Text 构造参数

| 参数                         | 类型              | 默认值     | 说明                                  |
| ---------------------------- | ----------------- | ---------- | ------------------------------------- |
| `text`                       | `str`             | `""`       | 初始文本，唯一位置参数                |
| `size`                       | `SizeInput`       | `"md"`     | 字号 token 或像素数值                 |
| `weight`                     | `WeightInput`     | `"normal"` | 字重 token、整数或 `QFont.Weight`     |
| `color`                      | `ColorInput`      | `None`     | 文字颜色输入，`None` 用主题默认正文色 |
| `transparency`               | `float`           | `1.0`      | 文字透明度                            |
| `selectable`                 | `bool`            | `True`     | 是否允许文本选区                      |
| `force_selection_text_color` | `bool`            | `True`     | 是否强制选区文字色                    |
| `selection_adapts_color`     | `bool`            | `False`    | 选区底色是否随文字色适配              |
| `rich_text`                  | `bool`            | `False`    | 是否按富文本渲染                      |
| `word_wrap`                  | `bool`            | `False`    | 超出宽度时是否自动换行                |
| `theme`                      | `str`             | `"auto"`   | `auto` / `light` / `dark`             |
| `parent`                     | `QWidget \| None` | `None`     | Qt 父控件                             |

除 `text` 外均为仅关键字参数。

### 语义化变体构造参数

| 类           | 特有参数                                                | 默认值                                          | 说明                                            |
| ------------ | ------------------------------------------------------- | ----------------------------------------------- | ----------------------------------------------- |
| `Title`      | `level`                                                 | `1`                                             | `1` / `2` / `3` 映射不同字号，字重固定为 `bold` |
| `Subtitle`   | `color`、`theme`、`selectable`、`**kwargs`              | `color=None`、`theme="auto"`、`selectable=True` | 小字号副标题，未指定颜色时按主题取灰            |
| `Caption`    | `color`、`theme`、`selectable`、`**kwargs`              | `color=None`、`theme="auto"`、`selectable=True` | 最小字号辅助提示，未指定颜色时按主题取灰        |
| `Body`       | `word_wrap`、`color`、`theme`、`selectable`、`**kwargs` | `word_wrap=True`                                | 默认正文，默认开启自动换行                      |
| `ElidedText` | 继承 `Text` 全部参数                                    | 同 `Text`                                       | 单行省略文本                                    |

### 公共方法

| 方法                                                                            | 所属类       | 说明                            |
| ------------------------------------------------------------------------------- | ------------ | ------------------------------- |
| `setText(text)` / `setTextFormat(format_)`                                      | `Text`       | 更新文本或文本格式并同步配色    |
| `set_size(size)` / `set_weight(weight)`                                         | `Text`       | 字号与字重切换                  |
| `set_color(color)` / `set_transparency(transparency)`                           | `Text`       | 文字色与透明度切换              |
| `set_theme(theme)`                                                              | `Text`       | 主题切换，`auto` 时跟随全局广播 |
| `set_selectable(selectable)`                                                    | `Text`       | 选区交互标志与焦点策略切换      |
| `set_force_selection_text_color(force)` / `set_selection_adapts_color(enabled)` | `Text`       | 选区文字色与底色适配开关        |
| `text_color` / `theme`                                                          | `Text`       | 实际渲染色与生效主题的只读属性  |
| `event(event)` / `changeEvent(event)`                                           | `Text`       | 样式抛光与调色板恢复            |
| `mousePressEvent(event)` / `focusOutEvent(event)`                               | `Text`       | 点击与失焦时的选区清理          |
| `minimumSizeHint()` / `changeEvent(event)` / `paintEvent(event)`                | `ElidedText` | 可压缩宽度、缓存清理与省略绘制  |

### 可选值

| 档位表        | 取值                                                                                                           |
| ------------- | -------------------------------------------------------------------------------------------------------------- |
| `size`        | `xs` / `sm` / `md` / `lg` / `xl` / `2xl` / `3xl` / `4xl` / `5xl` / `6xl` / `7xl` / `8xl` / `9xl`，或像素数值   |
| `weight`      | `extralight` / `light` / `normal` / `regular` / `medium` / `bold` / `black` / `heavy`，或整数与 `QFont.Weight` |
| `color`       | 语义色 token、色阶 token、十六进制、`rgb()` / `rgba()`、Qt 命名色、`QColor`、三/四元组                         |
| `theme`       | `auto` / `light` / `dark`                                                                                      |
| `Title.level` | `1` / `2` / `3`                                                                                                |

## 运行示例

- [`examples/text/demo.py`](../../examples/text/demo.py)：字号、字重、颜色输入、透明度、选区配色与动态 setter。
- [`examples/text/diag.py`](../../examples/text/diag.py)：字体提供者状态诊断。
