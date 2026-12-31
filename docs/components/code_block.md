# CodeBlock —— 代码块

`CodeBlock` 展示带语法高亮的代码，标题栏提供文件名/语言标签、多 tab 切换、自动换行开关与复制按钮；支持行高亮、行号、自定义代码字体与字号，语法着色由 Pygments 提供。

## 本页内容

- [CodeBlock —— 代码块](#codeblock--代码块)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [代码与语言](#代码与语言)
    - [文件名](#文件名)
    - [行高亮](#行高亮)
    - [行号](#行号)
    - [自定义字体与字号](#自定义字体与字号)
    - [多标签页](#多标签页)
    - [标题栏交互](#标题栏交互)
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

语法高亮依赖 `pygments`，已包含在组件库依赖中。

```python
from hero_side_ui import CodeBlock
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import CodeBlock, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

CODE = 'def greet(name: str) -> str:\n    return f"Hello, {name}"\n'
block = CodeBlock(CODE, language="python", filename="greet.py")
layout.addWidget(block)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与 `CODE`。

## 用法

### 代码与语言

`code` 是唯一位置参数，`language` 是 Pygments lexer 名，默认 `text`（无高亮）。

```python
layout.addWidget(CodeBlock('print("hello")', language="python"))
layout.addWidget(CodeBlock('{"key": 1}', language="json"))
layout.addWidget(CodeBlock(".box { color: red; }", language="css"))
layout.addWidget(CodeBlock("plain text"))
```

### 文件名

`filename` 显示在标题栏左侧；省略时显示语言名。

```python
layout.addWidget(CodeBlock(CODE, language="python", filename="greet.py"))
layout.addWidget(CodeBlock(CODE, language="python"))
```

### 行高亮

`highlight_lines` 是需高亮背景的行号列表（1 基），默认 `None`。

```python
layout.addWidget(CodeBlock(CODE, language="python", filename="highlight.py",
                           highlight_lines=[1, 2]))
```

### 行号

`show_line_numbers` 默认 `True`，为 `False` 时隐藏行号列。

```python
layout.addWidget(CodeBlock(CODE, language="python", show_line_numbers=True))
layout.addWidget(CodeBlock(CODE, language="python", show_line_numbers=False))
```

### 自定义字体与字号

`font` 接受字体文件路径，`font_size` 是整数磅值；缺省时使用全局等宽字体与默认字号。

```python
layout.addWidget(CodeBlock(CODE, language="python", filename="big.py", font_size=18))
layout.addWidget(CodeBlock(CODE, language="python", font="C:/fonts/JetBrainsMono.ttf"))
```

### 多标签页

`tabs` 接受字典列表，每项含 `name`（tab 显示名）、`code`、`language`，可选 `highlight_lines`；传入时标题栏改为 tab 切换。

```python
layout.addWidget(CodeBlock(tabs=[
    {"name": "greet.py", "code": CODE, "language": "python"},
    {"name": "style.css", "code": ".box { color: red; }", "language": "css"},
    {"name": "data.json", "code": '{"key": 1}', "language": "json"},
]))
```

### 标题栏交互

标题栏右侧提供自动换行开关与复制按钮：换行开关切换代码区自动换行，复制按钮把当前 tab 的代码写入剪贴板并短暂显示成功图标；切换 tab 时代码区同步更新。

```python
block = CodeBlock(tabs=[
    {"name": "a.py", "code": CODE, "language": "python"},
    {"name": "b.py", "code": "print(2)", "language": "python",
     "highlight_lines": [1]},
])
layout.addWidget(block)
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；`theme()` 返回当前实际生效的主题名，运行期用 `set_theme()` 切换并同步标题栏。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(CodeBlock(CODE, language="python", theme=t))
print(block.theme())
```

### 运行期更新

代码块主要靠构造参数配置，运行期可切换主题。

```python
block = CodeBlock(CODE, language="python")
block.set_theme("dark")
print(block.theme())
```

## 状态、键盘与焦点

- 代码区是只读富文本展示；标题栏的 tab、换行开关与复制按钮由 `Button` 承载，交互以鼠标为主。
- 复制成功后 `flash_copied()` 把图标临时切成 check 再还原；`set_theme()` 更新标题栏主题时保留 tab 与换行开关状态。
- `theme="auto"` 时跟随 `ThemeProvider`，全局亮暗切换会重算代码高亮配色与外壳底色。

## 行为与边界

- `language` 未命中 Pygments lexer 时退化为无高亮文本；`code` 为空时代码区为空。
- `tabs` 非空时优先使用多 tab 模式，`filename` 对标题栏不再生效。
- `highlight_lines` 是 1 基行号；超出行数会被忽略。
- `show_line_numbers=False` 只隐藏行号列，不影响 `highlight_lines` 的高亮。
- `font` 指向的字体文件由调用方保证可用；`font_size` 为缺省时走全局字号。
- 标题栏交互全部转发宿主处理，标题栏本身不持有代码内容。

## API

### 构造参数

| 参数                | 类型                 | 默认值   | 说明                                                               |
| ------------------- | -------------------- | -------- | ------------------------------------------------------------------ |
| `code`              | `str`                | `""`     | 源码文本，唯一位置参数                                             |
| `language`          | `str`                | `"text"` | Pygments lexer 名                                                  |
| `filename`          | `str`                | `""`     | 标题栏文件名，省略时显示语言名                                     |
| `highlight_lines`   | `list[int] \| None`  | `None`   | 需高亮背景的行号（1 基）                                           |
| `font`              | `str \| None`        | `None`   | 自定义等宽字体文件路径                                             |
| `font_size`         | `int \| None`        | `None`   | 代码字号                                                           |
| `tabs`              | `list[dict] \| None` | `None`   | 多 tab 配置：`name` / `code` / `language` / 可选 `highlight_lines` |
| `show_line_numbers` | `bool`               | `True`   | 是否显示行号列                                                     |
| `theme`             | `str`                | `"auto"` | `auto` / `light` / `dark`                                          |
| `parent`            | `QWidget \| None`    | `None`   | Qt 父对象                                                          |

除 `code` 外均为仅关键字参数。

### 公共方法

| 方法                | 所属类           | 说明                                |
| ------------------- | ---------------- | ----------------------------------- |
| `set_theme(theme)`  | `CodeBlock`      | 切换主题并联动标题栏                |
| `theme()`           | `CodeBlock`      | 返回当前实际生效主题名              |
| `paintEvent(event)` | `CodeBlock`      | 自绘外壳圆角与标题栏/代码区分层底色 |
| `set_theme(theme)`  | `_CodeHeaderBar` | 更新标题栏主题并保留选项状态        |
| `flash_copied()`    | `_CodeHeaderBar` | 复制成功后临时显示成功图标          |
| `sizeHint()`        | `CodeLabel`      | 按源码、字体与设备度量给出推荐尺寸  |

### 可选值

| 档位表          | 取值                                                                             |
| --------------- | -------------------------------------------------------------------------------- |
| `theme`         | `auto` / `light` / `dark`                                                        |
| `language`      | 任意 Pygments lexer 名，如 `python` / `json` / `css` / `typescript`；缺省 `text` |
| `tabs` 字典字段 | `name` / `code` / `language` / `highlight_lines`                                 |

## 运行示例

- [`examples/code_block/demo.py`](../../examples/code_block/demo.py)：基础代码块、行高亮、无文件名语言标签、自定义字号与多 tab 切换。
