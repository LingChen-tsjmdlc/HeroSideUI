# Link —— 链接

`Link` 是 HeroUI 风格链接组件，支持六档语义色、三档尺寸、五种下划线策略、块级 hover 色块、外链打开与锚点图标；点击可由鼠标或键盘触发。

## 本页内容

- [Link —— 链接](#link--链接)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [链接文本与地址](#链接文本与地址)
    - [语义色](#语义色)
    - [尺寸](#尺寸)
    - [下划线策略](#下划线策略)
    - [块级模式](#块级模式)
    - [外链与锚点图标](#外链与锚点图标)
    - [禁用与文本可选中](#禁用与文本可选中)
    - [动画与主题](#动画与主题)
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
from hero_side_ui import Link
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Link

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
link = Link("HeroSideUI", href="https://github.com/LingChen-tsjmdlc/HeroSideUI")
link.clicked.connect(lambda: print("clicked"))
layout.addWidget(link)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 链接文本与地址

`children` 是链接文本（唯一位置参数），`href` 是链接地址；`children_text()` / `href()` 读取，`set_children()` / `set_href()` 更新。

```python
layout.addWidget(Link("HeroSideUI", href="https://github.com/LingChen-tsjmdlc/HeroSideUI"))
link = Link("旧文案")
link.set_children("新文案")
link.set_href("https://example.com")
print(link.children_text(), link.href())
```

### 语义色

`color` 取 `foreground` / `primary` / `secondary` / `success` / `warning` / `danger`，默认 `primary`；`foreground` 走主题正文色，其余走 HeroUI 语义色。`Link.valid_colors()` 返回合法值，运行期用 `set_color()`。

```python
for c in ("foreground", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Link(c.capitalize(), color=c))
print(Link.valid_colors())
```

### 尺寸

`size` 取 `sm` / `md` / `lg`，默认 `md`，决定文本字号、图标尺寸与内边距；`Link.valid_sizes()` 返回合法档位，运行期用 `set_size()`。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Link(f"Size {s}", size=s))
print(Link.valid_sizes())
```

### 下划线策略

`underline` 取 `none` / `hover` / `always` / `active` / `focus`，默认 `none`：`hover` 悬停时出现，`always` 常驻，`active` 按下时出现，`focus` 的桌面语义是点击后持续显示直到点其它链接。`Link.valid_underlines()` 返回合法值，运行期用 `set_underline()`。

```python
for u in ("none", "hover", "always", "active", "focus"):
    layout.addWidget(Link(u.capitalize(), underline=u))
print(Link.valid_underlines())
```

### 块级模式

`is_block` 默认 `False`，为 `True` 时成为块级链接：hover 显示色块背景，并改变内边距与透明度策略。运行期用 `set_is_block()`。

```python
layout.addWidget(Link("行内链接"))
layout.addWidget(Link("块级链接", is_block=True, color="primary"))
```

### 外链与锚点图标

`is_external` 默认 `False`，开启后点击用系统浏览器打开 `href`；`show_anchor_icon` 默认 `False`，开启后显示锚点图标（默认 `icon-park-outline--share`）；`anchor_icon` 可传图标名或自定义 `QWidget`。运行期用 `set_is_external()` / `set_show_anchor_icon()` / `set_anchor_icon()`。

```python
from PySide6.QtWidgets import QLabel

layout.addWidget(Link("外部链接", href="https://example.com",
                     is_external=True, show_anchor_icon=True))
layout.addWidget(Link("自定义图标", show_anchor_icon=True,
                      anchor_icon="heroicons--arrow-top-right-on-square-solid"))
layout.addWidget(Link("自定义控件", show_anchor_icon=True,
                      anchor_icon=QLabel("↗")))
```

> 注意：`show_anchor_icon=False` 时 `anchor_icon` 仍会被记录，但不会挂载到布局。

### 禁用与文本可选中

`is_disabled` 默认 `False`（禁用时同步光标、焦点、透明度与视觉），`is_text_selectable` 默认 `False` 决定文本能否选中复制。运行期用 `set_is_disabled()`。

```python
layout.addWidget(Link("禁用", is_disabled=True))
layout.addWidget(Link("可选中", is_text_selectable=True))
```

### 动画与主题

`disable_animation` 关闭下划线、透明度与块级背景的过渡；`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`。运行期用 `set_disable_animation()` / `set_theme()`。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Link(t.capitalize(), theme=t))
layout.addWidget(Link("无动画", disable_animation=True, underline="hover"))
```

### 运行期更新

文本、地址、外观、外链行为、锚点图标、禁用态与主题都能运行期修改。

```python
link = Link("初始")
link.set_children("更新")
link.set_href("https://example.com")
link.set_size("lg")
link.set_color("success")
link.set_underline("always")
link.set_is_block(True)
link.set_is_external(True)
link.set_show_anchor_icon(True)
link.set_anchor_icon("heroicons--arrow-top-right-on-square-solid")
link.set_is_disabled(False)
link.set_disable_animation(False)
link.set_theme("dark")
print(link.href(), link.children_text())
```

## 状态、键盘与焦点

- `clicked()` 在释放在组件内或键盘触发时发出；`pressed()` 在鼠标按下时发出，`released()` 在鼠标释放时发出。
- `keyPressEvent()` 对 Enter / Space 标记 press 并触发视觉反馈，`keyReleaseEvent()` 触发激活（click + 外链）；`focusInEvent()` / `focusOutEvent()` 刷新下划线与透明度。
- `enterEvent()` / `leaveEvent()` 标记 hover 并驱动下划线、透明度与块级背景动画；`paintEvent()` 只绘制块级模式的 hover 色块。
- 禁用态同步光标、焦点、透明度与视觉；`theme="auto"` 时注册到 `ThemeProvider`，全局亮暗切换会重算配色。

## 行为与边界

- `size` / `color` / `underline` 非法值由内部校验回退；合法档位可用 `valid_sizes()` / `valid_colors()` / `valid_underlines()` 查询。
- `underline="focus"` 的桌面语义是点击后持久显示，直到点击其它链接转移。
- `is_external=True` 时用 `webbrowser` 打开 `href`；`clicked` 信号仍会发出，可在回调里同时处理自定义逻辑。
- `show_anchor_icon=False` 时 `anchor_icon` 只记录不挂载；`set_show_anchor_icon(True)` 会按需挂载。
- 块级模式改变内边距与透明度策略；`sizeHint()` 由内部布局决定。

## API

### 构造参数

| 参数                 | 类型                     | 默认值      | 说明                                                                      |
| -------------------- | ------------------------ | ----------- | ------------------------------------------------------------------------- |
| `children`           | `str`                    | `""`        | 链接文本，唯一位置参数                                                    |
| `href`               | `str`                    | `""`        | 链接地址                                                                  |
| `size`               | `str`                    | `"md"`      | `sm` / `md` / `lg`                                                        |
| `color`              | `str`                    | `"primary"` | `foreground` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `underline`          | `str`                    | `"none"`    | `none` / `hover` / `always` / `active` / `focus`                          |
| `is_block`           | `bool`                   | `False`     | 块级模式，hover 色块                                                      |
| `is_external`        | `bool`                   | `False`     | 点击用浏览器打开 `href`                                                   |
| `is_disabled`        | `bool`                   | `False`     | 禁用                                                                      |
| `show_anchor_icon`   | `bool`                   | `False`     | 显示锚点图标                                                              |
| `anchor_icon`        | `str \| QWidget \| None` | `None`      | 锚点图标名或自定义控件                                                    |
| `disable_animation`  | `bool`                   | `False`     | 关闭过渡动画                                                              |
| `is_text_selectable` | `bool`                   | `False`     | 文本是否可选中                                                            |
| `theme`              | `str`                    | `"auto"`    | `auto` / `light` / `dark`                                                 |
| `parent`             | `QWidget \| None`        | `None`      | Qt 父对象                                                                 |

除 `children` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                               | 所属类           | 说明              |
| -------------------------------------------------------------------------------------------------- | ---------------- | ----------------- |
| `set_children(text)` / `children_text()`                                                           | `Link`           | 链接文本读写      |
| `set_href(href)` / `href()`                                                                        | `Link`           | 链接地址读写      |
| `set_size(size)` / `set_color(color)` / `set_underline(underline)`                                 | `Link`           | 外观档位          |
| `set_is_block(is_block)` / `set_is_external(is_external)` / `set_is_disabled(is_disabled)`         | `Link`           | 块级、外链与禁用  |
| `set_show_anchor_icon(show)` / `set_anchor_icon(anchor_icon)`                                      | `Link`           | 锚点图标          |
| `set_disable_animation(disable)` / `set_theme(theme)`                                              | `Link`           | 动画与主题        |
| `valid_sizes()` / `valid_colors()` / `valid_underlines()`                                          | `Link`           | 合法档位查询      |
| `sizeHint()`                                                                                       | `Link`           | 建议尺寸          |
| `paintEvent(event)` / `enterEvent(event)` / `leaveEvent(event)`                                    | `Link`           | 绘制与 hover 状态 |
| `mousePressEvent(event)` / `mouseReleaseEvent(event)`                                              | `Link`           | 鼠标按下与释放    |
| `keyPressEvent(event)` / `keyReleaseEvent(event)` / `focusInEvent(event)` / `focusOutEvent(event)` | `Link`           | 键盘与焦点        |
| `set_color(color)` / `set_icon_name(icon_name, color)` / `set_size_px(size, color)`                | `_LinkIconLabel` | 锚点图标渲染      |

### 信号

| 信号       | 载荷 | 触发时机                      |
| ---------- | ---- | ----------------------------- |
| `clicked`  | —    | 释放在组件内或键盘激活        |
| `pressed`  | —    | 鼠标按下或 Enter / Space 按下 |
| `released` | —    | 鼠标释放                      |

### 可选值

| 档位表                  | 取值                                                                      |
| ----------------------- | ------------------------------------------------------------------------- |
| `VALID_LINK_SIZES`      | `sm` / `md` / `lg`                                                        |
| `VALID_LINK_COLORS`     | `foreground` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `VALID_LINK_UNDERLINES` | `none` / `hover` / `always` / `active` / `focus`                          |
| `theme`                 | `auto` / `light` / `dark`                                                 |
| 默认锚点图标            | `icon-park-outline--share`                                                |

## 运行示例

- [`examples/link/demo.py`](../../examples/link/demo.py)：默认链接、尺寸、六色、五种下划线、块级模式、外链与锚点图标、自定义图标、禁用与动画开关。
