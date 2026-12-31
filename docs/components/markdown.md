# Markdown —— Markdown 渲染

`Markdown` 解析 Markdown 并以块级控件和行内富文本显示，支持声明式行内样式、行内 HTML 覆盖、块级自定义渲染器与主题跟随；解析器启用 commonmark、表格、删除线与脚注插件。

## 本页内容

- [Markdown —— Markdown 渲染](#markdown--markdown-渲染)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [内容与动态替换](#内容与动态替换)
    - [声明式行内样式](#声明式行内样式)
    - [行内 HTML 覆盖](#行内-html-覆盖)
    - [块级自定义渲染器](#块级自定义渲染器)
    - [行内控件逃生舱](#行内控件逃生舱)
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

解析依赖 `markdown-it-py`、`mdit-py-plugins`、`pygments`，已包含在组件库依赖中。

```python
from hero_side_ui import Markdown
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Markdown

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
md = Markdown("# 标题\n\n正文 **粗体** 与 [链接](https://example.com)")
layout.addWidget(md)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 内容与动态替换

`text` 是初始 Markdown 文本（唯一位置参数）；`markdown()` 返回当前源文本，`set_markdown()` 动态替换内容并重建渲染。

```python
md = Markdown("# 一级标题\n\n这是一个段落。")
layout.addWidget(md)
print(md.markdown())
md.set_markdown("## 新标题\n\n- 第一项\n- 第二项")
```

解析器支持标题、段落、粗斜体、删除线、引用（含嵌套）、有序/无序嵌套列表、行内代码、分隔线、链接、图片，以及扩展的表格、围栏代码块与脚注。

```python
md.set_markdown("# 新标题\n\n- 第一项\n- 第二项\n\n**粗体** 与 `code`")
```

### 声明式行内样式

`inline_styles` 是推荐主入口：`{type: {样式属性}}`，一次配置到处套用，编译成富文本并保留全程连续框选；运行期用 `set_inline_styles()`。

```python
md = Markdown(
    "**粗体**、*斜体*、`code` 与 [链接](https://example.com)",
    inline_styles={
        "strong": {"color": "danger"},
        "em": {"color": "secondary"},
        "code": {"bg": "default-100", "fg": "default-700"},
        "link": {"color": "primary", "underline": "always"},
    },
)
layout.addWidget(md)
```

| 可配置类型 | 说明         |
| ---------- | ------------ |
| `strong`   | 粗体片段     |
| `em`       | 斜体片段     |
| `s`        | 删除线片段   |
| `code`     | 行内代码片段 |
| `link`     | 链接片段     |

### 行内 HTML 覆盖

`inline_overrides` 是底层入口：`{type: callable(InlineContext) -> str}`，返回原始 HTML 片段，用于 `inline_styles` 表达不了的场景；`InlineContext.default()` 可调用内置默认渲染器。运行期用 `set_inline_overrides()`。

```python
md = Markdown(
    "**自定义粗体**",
    inline_overrides={
        "strong": lambda c: f"<span style='color:#f31260'>{c.children}</span>",
    },
)
layout.addWidget(md)
```

`InlineContext` 提供 `default()`、`children` 以及 `href`（仅 link）、`src` / `alt`（仅 image）等上下文信息。

### 块级自定义渲染器

`block_renderers` 接受 `{type: callable(BlockContext) -> QWidget}`，块级元素独占整行、可整块替换且不影响行内框选；`BlockContext.render_children(parent)` 递归渲染子节点，`inline_html()` 渲染行内子节点为 HTML。运行期用 `set_block_renderers()`。

```python
from PySide6.QtWidgets import QLabel

md = Markdown(
    "> 引用块\n\n普通段落",
    block_renderers={
        "blockquote": lambda c: QLabel("自定义引用：" + c.inline_html()),
        "paragraph": lambda c: QLabel(c.inline_html()),
    },
)
layout.addWidget(md)
```

| 可覆盖块类型                   | 说明            |
| ------------------------------ | --------------- |
| `paragraph`                    | 段落            |
| `heading`                      | 标题            |
| `blockquote`                   | 引用块          |
| `bullet_list` / `ordered_list` | 无序 / 有序列表 |
| `table`                        | 表格            |
| `hr`                           | 分隔线          |
| `fence`                        | 围栏代码块      |

### 行内控件逃生舱

`inline_widgets` 默认空，接受 `{type: callable(InlineWidgetContext) -> QWidget}`，把行内元素渲染成独立 `QWidget`；仅用于极少数需要交互的行内角标，该处会打断连续选区。运行期用 `set_inline_widgets()`。

```python
from PySide6.QtWidgets import QLabel

md = Markdown("[链接](https://example.com)",
              inline_widgets={"link": lambda c: QLabel(c.node.content or "link")})
layout.addWidget(md)
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；`theme()` 返回当前实际主题（light/dark），`set_theme()` 切换并重建渲染，`auto` 时注册到 `ThemeProvider`。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Markdown("**粗体** 与 `code`", theme=t))
print(md.theme())
```

### 运行期更新

内容、行内样式、覆盖器、块级渲染器与主题都能运行期修改，变更会重建渲染。

```python
md = Markdown("初始")
md.set_markdown("# 新内容")
md.set_inline_styles({"strong": {"color": "success"}})
md.set_inline_overrides({})
md.set_block_renderers({})
md.set_inline_widgets({})
md.set_theme("dark")
print(md.markdown(), md.theme())
```

## 状态、键盘与焦点

- 渲染结果由块级 `QWidget` 与行内富文本组成，文字可连续框选；`inline_widgets` 会打断该处选区。
- 任务列表勾选框是只读的：复用 `Checkbox` 外观，仅拦截鼠标与键盘事件保持正常配色。
- 脚注角标首次可见时尝试挂 `Tooltip`（与定时器兜底双路），底部有定义列表。
- `theme="auto"` 时注册到 `ThemeProvider`，主题切换复用默认文本块、只更新主题并保留原控件。

## 行为与边界

- 解析器启用 commonmark + table + strikethrough + footnote；任务列表 / 定义列表属其它扩展插件，未启用时按纯文本呈现。
- `inline_styles` 是推荐主入口，`inline_overrides` 是底层 HTML 入口，`inline_widgets` 默认空且会打断连续选区。
- `block_renderers` 只覆盖块级元素，可用 key 见「块级自定义渲染器」表；`BlockContext.render_children()` 绕过块级 override 走默认渲染。
- `set_markdown()` / `set_inline_styles()` / `set_inline_overrides()` / `set_block_renderers()` / `set_inline_widgets()` / `set_theme()` 都会重建渲染；未变化的默认文本块在 `refresh_text()` 中保留原控件只更新主题。
- 表格走 `Table` 组件，围栏代码块由 `CodeBlock` 相关能力渲染。

## API

### 构造参数

| 参数               | 类型                                | 默认值   | 说明                             |
| ------------------ | ----------------------------------- | -------- | -------------------------------- |
| `text`             | `str`                               | `""`     | 初始 Markdown 文本，唯一位置参数 |
| `theme`            | `str`                               | `"auto"` | `auto` / `light` / `dark`        |
| `inline_styles`    | `dict[str, dict] \| None`           | `None`   | 声明式行内样式（推荐主入口）     |
| `inline_overrides` | `dict[str, InlineOverride] \| None` | `None`   | 行内 HTML 覆盖（底层入口）       |
| `block_renderers`  | `dict[str, BlockRenderer] \| None`  | `None`   | 块级自定义渲染器                 |
| `inline_widgets`   | `dict[str, InlineWidget] \| None`   | `None`   | 行内控件逃生舱，默认为空         |
| `parent`           | `QWidget \| None`                   | `None`   | Qt 父对象                        |

除 `text` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                                 | 所属类             | 说明                        |
| ---------------------------------------------------------------------------------------------------- | ------------------ | --------------------------- |
| `set_markdown(text)` / `markdown()`                                                                  | `Markdown`         | 内容读写与重建              |
| `set_inline_styles(styles)` / `set_inline_overrides(overrides)`                                      | `Markdown`         | 行内样式与覆盖              |
| `set_block_renderers(renderers)` / `set_inline_widgets(widgets)`                                     | `Markdown`         | 块级与行内渲染器            |
| `set_theme(theme)` / `theme()`                                                                       | `Markdown`         | 主题读写                    |
| `default()`                                                                                          | `InlineContext`    | 调用内置默认渲染器返回 HTML |
| `strong(inner)` / `em(inner)` / `s(inner)` / `code(text)` / `link(inner, href)` / `wrap(inner, fmt)` | `InlineStyleSheet` | 行内片段渲染                |
| `render_children(parent)` / `inline_html()`                                                          | `BlockContext`     | 子节点渲染与行内 HTML       |
| `render(root, parent)` / `render_node(node, parent, ...)` / `refresh_text(node, widget)`             | `MarkdownRenderer` | 语法树渲染与主题刷新        |

### 可选值

| 档位表                 | 取值                                                                                               |
| ---------------------- | -------------------------------------------------------------------------------------------------- |
| `theme`                | `auto` / `light` / `dark`                                                                          |
| `inline_styles` 类型   | `strong` / `em` / `s` / `code` / `link`                                                            |
| `block_renderers` 类型 | `paragraph` / `heading` / `blockquote` / `bullet_list` / `ordered_list` / `table` / `hr` / `fence` |
| 解析插件               | commonmark / table / strikethrough / footnote                                                      |

## 运行示例

- [`examples/markdown/demo.py`](../../examples/markdown/demo.py)：基础与扩展语法、表格、围栏代码块、脚注，以及行内 HTML / 块级 widget / 声明式样式三种自定义渲染。
