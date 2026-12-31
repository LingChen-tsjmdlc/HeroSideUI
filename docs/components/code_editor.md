# CodeEditor —— 代码编辑器

`CodeEditor` 是可编辑的代码输入区，基于 `QPlainTextEdit` 加 Pygments 实时高亮、行号栏、Tab 转空格与回车智能缩进；值 API 与 `Input` / `Textarea` 同构，支持多语言、字号、行数上限与只读态。

## 本页内容

- [CodeEditor —— 代码编辑器](#codeeditor--代码编辑器)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [值与受控](#值与受控)
    - [语法高亮语言](#语法高亮语言)
    - [字体与字号](#字体与字号)
    - [缩进宽度](#缩进宽度)
    - [最小与最大行数](#最小与最大行数)
    - [只读态](#只读态)
    - [主题](#主题)
    - [键盘与缩进行为](#键盘与缩进行为)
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

语法高亮依赖 `pygments`，已包含在组件库依赖中；内置 Maple Mono 等宽字体。

```python
from hero_side_ui import CodeEditor
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import CodeEditor, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

editor = CodeEditor('def greet(name):\n    return f"hello {name}"\n', language="python")
editor.text_changed.connect(lambda text: print("changed:", text))
layout.addWidget(editor)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 值与受控

`value` 是预填内容，唯一位置参数；`value()` / `text()` 读取全文，`set_value()` / `set_text()` 整体替换并把光标移到文首，`clear()` 清空，`insert_at_cursor()` 在光标处插入；文本变化发 `text_changed(str)`。

```python
editor = CodeEditor("初始内容")
editor.text_changed.connect(lambda t: print("len:", len(t)))
layout.addWidget(editor)
print(editor.value(), editor.text())
editor.set_value("print(1)\n")
editor.set_text("print(2)\n")
editor.insert_at_cursor("# note\n")
editor.clear()
```

### 语法高亮语言

`language` 是 Pygments lexer 短名，默认 `python`；识别失败降级为纯文本。运行期用 `set_language()` 切换并重建高亮缓存。

```python
for lang, code in (("python", "def f():\n    pass\n"),
                   ("json", '{"key": 1}\n'),
                   ("sql", "SELECT id FROM users;\n"),
                   ("javascript", "const a = 1;\n"),
                   ("bash", "echo done\n")):
    layout.addWidget(CodeEditor(code, language=lang, min_lines=3))
```

### 字体与字号

`font` 接受代码字体 ttf 路径，`None` 用内置 Maple Mono；`font_size` 是字号（px），`None` 用默认值。运行期用 `set_font_size()` 切换并刷新字体、行高缓存与最小高度。

```python
layout.addWidget(CodeEditor("print(1)\n", font_size=18))
layout.addWidget(CodeEditor("print(1)\n", font="C:/fonts/JetBrainsMono.ttf"))
editor.set_font_size(14)
```

### 缩进宽度

`tab_width` 默认 4，控制 Tab 转空格宽度与冒号行自动缩进量。

```python
for w in (2, 4, 8):
    layout.addWidget(CodeEditor("if ok:\n    pass\n", tab_width=w, min_lines=3))
```

### 最小与最大行数

`min_lines` 默认 8 决定最小可见行数；`max_lines` 默认 `None`（不限制），设定后超出部分会被截断并发出 `max_lines_exceeded(int)`，载荷为被截断的行数。运行期用 `set_max_lines()` 修改，当前内容超出时立即截断。

```python
layout.addWidget(CodeEditor("a\nb\n", min_lines=3))
editor = CodeEditor("a\nb\nc\nd\n", min_lines=2, max_lines=3)
editor.max_lines_exceeded.connect(lambda n: print("truncated:", n))
layout.addWidget(editor)
print(editor.max_lines())
editor.set_max_lines(5)
```

### 只读态

`set_read_only()` / `is_read_only()` 运行期切换与读取只读态；只读时仍可选中和复制，但不能编辑。

```python
editor = CodeEditor("read only\n", min_lines=3)
editor.set_read_only(True)
print(editor.is_read_only())
layout.addWidget(editor)
editor.set_read_only(False)
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；`theme()` 返回当前实际生效主题名，运行期用 `set_theme()` 切换时只换配色不重建编辑区。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(CodeEditor("print(1)\n", theme=t, min_lines=3))
print(editor.theme())
editor.set_theme("dark")
```

### 键盘与缩进行为

`_EditArea` 接管 Tab / Shift+Tab / 回车：Tab 插入 `tab_width` 个空格，选中多行时整体增/删一级缩进，回车继承当前行缩进且冒号结尾的行额外多缩进一级；所有行的修改包在同一个 edit block 里，一次撤销可回退。

```python
editor = CodeEditor(
    "def greet(name):\n"
    "    if name:\n"
    '        return f"hello {name}"\n',
    min_lines=6,
)
layout.addWidget(editor)
```

> 注意：冒号行的自动缩进是简化实现，不判断光标是否位于字符串内部。

### 运行期更新

语言、字号、行数上限、只读态与主题都能运行期修改。

```python
editor = CodeEditor("初始")
editor.set_language("json")
editor.set_font_size(16)
editor.set_max_lines(100)
editor.set_read_only(False)
editor.set_theme("light")
```

## 状态、键盘与焦点

- 编辑区是 `QPlainTextEdit`，`NoWrap` 模式，注册到 `ContextMenuProvider` 使用统一文本右键菜单。
- 行号栏 `_Gutter` 自绘可见区行号，当前行用高亮色；`resizeEvent()` 与光标移动、滚动、字号变化时同步可见范围。
- `text_changed(str)` 在每次文本变化时发出全文，`max_lines_exceeded(int)` 在超出上限截断时发出被截断行数。
- `PygmentsHighlighter` 用词法缓存只给格式变化的块重新着色；Python 文档词法器会从变化前的完整语句边界扫描，保留跨行字符串状态。
- `theme="auto"` 时注册到 `ThemeProvider`，主题切换只换配色不重建编辑区。

## 行为与边界

- `language` 识别失败降级纯文本；`set_language()` 会重建高亮缓存。
- `set_value()` / `set_text()` 整体替换全文并把光标移到文首；`text()` 是 `value()` 的别名。
- `max_lines` 为 `None` 时不限制；设定后超出部分截断，`set_max_lines()` 改小时立即作用于当前内容。
- `font` 指向的字体文件由调用方保证可用；`font_size` 缺省时走内置字号。
- 宽度取全库统一的建议宽度；`min_lines` 只影响最小高度。
- 冒号行自动缩进不判断字符串内部；多行缩进修改打包为单个 edit block，保证一次撤销回退。

## API

### 构造参数

| 参数        | 类型              | 默认值     | 说明                                     |
| ----------- | ----------------- | ---------- | ---------------------------------------- |
| `value`     | `str`             | `""`       | 预填内容，唯一位置参数                   |
| `language`  | `str`             | `"python"` | Pygments lexer 短名，识别失败降级纯文本  |
| `font`      | `str \| None`     | `None`     | 代码字体 ttf 路径，缺省用内置 Maple Mono |
| `font_size` | `int \| None`     | `None`     | 代码字号（px）                           |
| `tab_width` | `int \| None`     | `None`     | Tab 转空格宽度，默认 4                   |
| `min_lines` | `int`             | `8`        | 最小可见行数                             |
| `max_lines` | `int \| None`     | `None`     | 行数上限，超出截断                       |
| `theme`     | `str`             | `"auto"`   | `auto` / `light` / `dark`                |
| `parent`    | `QWidget \| None` | `None`     | Qt 父对象                                |

除 `value` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                                    | 所属类                | 说明                                   |
| ------------------------------------------------------------------------------------------------------- | --------------------- | -------------------------------------- |
| `value()` / `text()`                                                                                    | `CodeEditor`          | 返回全文，`text()` 是别名              |
| `set_value(value)` / `set_text(text)`                                                                   | `CodeEditor`          | 整体替换全文并把光标移到文首           |
| `clear()` / `insert_at_cursor(text)`                                                                    | `CodeEditor`          | 清空 / 光标处插入                      |
| `set_read_only(ro)` / `is_read_only()`                                                                  | `CodeEditor`          | 只读态读写                             |
| `set_max_lines(max_lines)` / `max_lines()`                                                              | `CodeEditor`          | 行数上限读写                           |
| `set_font_size(size_px)`                                                                                | `CodeEditor`          | 切换字号并刷新行高与最小高度           |
| `set_language(language)`                                                                                | `CodeEditor`          | 切换语言并重建高亮缓存                 |
| `theme()` / `set_theme(theme)`                                                                          | `CodeEditor`          | 主题读写                               |
| `resizeEvent(event)`                                                                                    | `CodeEditor`          | 同步行号栏可见范围                     |
| `keyPressEvent(e)`                                                                                      | `_EditArea`           | 接管 Tab / Shift+Tab / 回车缩进        |
| `sync(font, line_height, current_line, first_block_top, visible_from, visible_to)` / `set_theme(theme)` | `_Gutter`             | 行号栏状态同步与主题                   |
| `set_language(language)` / `rescan()` / `highlightBlock(text)`                                          | `PygmentsHighlighter` | 语言切换、缓存更新与上色               |
| `scan(source)`                                                                                          | `PythonDocumentLexer` | 从完整语句边界扫描，保留跨行字符串状态 |

### 信号

| 信号                 | 载荷  | 触发时机                                    |
| -------------------- | ----- | ------------------------------------------- |
| `text_changed`       | `str` | 每次文本变化时发出全文                      |
| `max_lines_exceeded` | `int` | 超出 `max_lines` 被截断时，载荷为被截断行数 |

### 可选值

| 档位表      | 取值                                                                           |
| ----------- | ------------------------------------------------------------------------------ |
| `theme`     | `auto` / `light` / `dark`                                                      |
| `language`  | 任意 Pygments lexer 短名，如 `python` / `json` / `sql` / `javascript` / `bash` |
| `tab_width` | 默认 4                                                                         |
| `min_lines` | 默认 8                                                                         |
| `max_lines` | 默认 `None`（不限制）                                                          |

## 运行示例

- [`examples/code_editor/demo.py`](../../examples/code_editor/demo.py)：Python 高亮、智能缩进、值 API 双向联动、只读、行数上限、多语言、主题与缩进宽度。
