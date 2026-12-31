# Pagination —— 分页

`Pagination` 是 HeroUI v2 风格分页器，按当前页生成页码与省略号，支持受控页码、变体、语义色、紧凑模式、上一页/下一页控制与滑动光标动画。

## 本页内容

- [Pagination —— 分页](#pagination--分页)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [总页数与页码](#总页数与页码)
    - [页码范围与省略号](#页码范围与省略号)
    - [变体与语义色](#变体与语义色)
    - [尺寸与圆角](#尺寸与圆角)
    - [紧凑模式](#紧凑模式)
    - [上一页与下一页控制](#上一页与下一页控制)
    - [首尾循环与禁用](#首尾循环与禁用)
    - [动画开关](#动画开关)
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
from hero_side_ui import Pagination
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Pagination

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
pager = Pagination(total=10, initial_page=3)
pager.page_changed.connect(lambda page: print("page:", page))
layout.addWidget(pager)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 总页数与页码

`total` 是唯一位置参数（总页数 ≥1），`initial_page` 默认 1，`page` 是受控页码（优先于 `initial_page`）；`total()` / `current_page()` 读取，`set_total()` / `set_page()` 修改，页码变化发 `page_changed(int)`。

```python
for total, page in ((10, 3), (1, 1), (50, 25)):
    layout.addWidget(Pagination(total, initial_page=page))
pager.set_page(5)
print(pager.total(), pager.current_page())
pager.set_total(20)
```

### 页码范围与省略号

`siblings` 默认 1（当前页两侧兄弟页码数），`boundaries` 默认 1（首尾保留页码数），`dots_jump` 默认 5（点击省略号跳转的页数）；运行期用 `set_siblings()` / `set_boundaries()` / `set_dots_jump()` 修改并重建范围。

```python
for siblings, boundaries in ((1, 1), (2, 1), (0, 2)):
    layout.addWidget(Pagination(30, initial_page=15,
                               siblings=siblings, boundaries=boundaries,
                               dots_jump=5))
pager.set_siblings(2)
pager.set_boundaries(2)
pager.set_dots_jump(10)
```

点击省略号按 `dots_jump` 跨度跳转；可用 `go_first()` / `go_last()` / `go_next()` / `go_previous()` 程序化翻页。

```python
pager.go_next()
pager.go_previous()
pager.go_first()
pager.go_last()
```

### 变体与语义色

`variant` 取 `flat` / `bordered` / `light` / `faded`，默认 `flat`；`color` 取六档语义色，默认 `primary`。非法值抛 `ValueError`，运行期用 `set_variant()` / `set_color()`。

```python
for v in ("flat", "bordered", "light", "faded"):
    layout.addWidget(Pagination(10, initial_page=3, variant=v))
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Pagination(10, initial_page=3, color=c))
```

### 尺寸与圆角

`size` 取 `sm` / `md` / `lg`，默认 `md`；`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `md`。非法值抛 `ValueError`，运行期用 `set_size()` / `set_radius()`。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Pagination(10, initial_page=3, size=s))
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Pagination(10, initial_page=3, radius=r))
```

### 紧凑模式

`is_compact` 默认 `False`，为 `True` 时页码项拼成连续胶囊（首尾项按位置裁圆角）；运行期用 `set_compact()`。

```python
for flag in (False, True):
    layout.addWidget(Pagination(10, initial_page=3, is_compact=flag))
pager.set_compact(True)
```

### 上一页与下一页控制

`show_controls` 默认 `False`，为 `True` 时显示上一页/下一页按钮；`loop` 决定末页/首页时控制按钮的可用状态。运行期用 `set_show_controls()` 修改并重建范围。

```python
layout.addWidget(Pagination(10, initial_page=1, show_controls=True))
layout.addWidget(Pagination(10, initial_page=10, show_controls=True, loop=True))
pager.set_show_controls(True)
```

### 首尾循环与禁用

`loop` 默认 `False`，开启后 `go_next()` 在末页回到首页、`go_previous()` 在首页回到末页；`is_disabled` 默认 `False`，禁用时整体半透明并关闭交互。运行期用 `set_loop()` / `set_disabled()`。

```python
for loop, disabled in ((False, False), (True, False), (True, True)):
    layout.addWidget(Pagination(10, initial_page=10, loop=loop,
                               is_disabled=disabled, show_controls=True))
pager.set_loop(True)
pager.set_disabled(False)
```

### 动画开关

`disable_animation` 默认 `False`，关闭全部动画（滑动光标停在原位，当前页改为自填充）；`disable_cursor_animation` 默认 `False`，只关闭滑动光标（隐藏 cursor、当前页自填充）。运行期用 `set_disable_animation()` / `set_disable_cursor_animation()`。

```python
for kwargs in ({}, {"disable_cursor_animation": True},
               {"disable_animation": True}):
    layout.addWidget(Pagination(10, initial_page=3, **kwargs))
pager.set_disable_cursor_animation(True)
pager.set_disable_animation(False)
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；非法值抛 `ValueError`，运行期用 `set_theme()`。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Pagination(10, initial_page=3, theme=t))
```

### 运行期更新

页码、范围、外观、控制与动画配置都能运行期修改。

```python
pager.set_total(20)
pager.set_page(7)
pager.set_siblings(2)
pager.set_boundaries(1)
pager.set_dots_jump(5)
pager.set_variant("bordered")
pager.set_color("success")
pager.set_size("lg")
pager.set_radius("full")
pager.set_compact(False)
pager.set_show_controls(True)
pager.set_loop(True)
pager.set_disabled(False)
pager.set_disable_animation(False)
pager.set_disable_cursor_animation(False)
pager.set_theme("dark")
print(pager.current_page(), pager.total())
```

## 状态、键盘与焦点

- `page_changed(int)` 在页码变化时发出（等价官方 `onChange`）；`activated()` 是页码项内部激活信号。
- 页码项支持鼠标与键盘：`focusInEvent()` 仅在键盘 Tab 聚焦时亮 focus ring，省略号项在 hover / 聚焦时切换图标；`mousePressEvent()` / `mouseReleaseEvent()` 驱动按压缩放。
- 滑动光标由 `_CursorWidget` 绘制，切页时启动新旧文字交叉淡入与位置滑动；`resizeEvent()` / `showEvent()` 会在显示或尺寸变化后异步重定位光标。
- `theme="auto"` 时跟随 `ThemeProvider`，同时注册到 `FontProvider`；全局字体变化会刷新光标字号。

## 行为与边界

- `total` 至少 1；初始页码会夹取到 `1..total`，`set_total()` 会夹取当前页并重建页码范围。
- `variant` / `color` / `size` / `radius` / `theme` 非法值抛 `ValueError`。
- `siblings` / `boundaries` 下限 0，`dots_jump` 下限 1；三者变化都会重建页码范围。
- `loop` 只影响 `go_next()` / `go_previous()` 与上一页/下一页控制按钮的禁用态。
- `disable_animation` 关闭全部动画并让当前页自填充；`disable_cursor_animation` 只隐藏滑动光标。
- `_PaginationItem.page()` 仅对页码类型返回整数，省略号/控制项返回 `None`；`is_before()` 标识左侧省略号。

## API

### 构造参数

| 参数                       | 类型              | 默认值      | 说明                                    |
| -------------------------- | ----------------- | ----------- | --------------------------------------- |
| `total`                    | `int`             | 必填        | 总页数 ≥1，唯一位置参数                 |
| `initial_page`             | `int`             | `1`         | 初始页码                                |
| `page`                     | `int \| None`     | `None`      | 受控页码，优先于 `initial_page`         |
| `siblings`                 | `int`             | `1`         | 当前页两侧兄弟页码数                    |
| `boundaries`               | `int`             | `1`         | 首尾保留页码数                          |
| `dots_jump`                | `int`             | `5`         | 点击省略号跳转的页数                    |
| `variant`                  | `str`             | `"flat"`    | `flat` / `bordered` / `light` / `faded` |
| `color`                    | `str`             | `"primary"` | 六档语义色                              |
| `size`                     | `str`             | `"md"`      | `sm` / `md` / `lg`                      |
| `radius`                   | `str`             | `"md"`      | `none` / `sm` / `md` / `lg` / `full`    |
| `is_compact`               | `bool`            | `False`     | 紧凑连续胶囊模式                        |
| `is_disabled`              | `bool`            | `False`     | 禁用                                    |
| `show_controls`            | `bool`            | `False`     | 显示上一页/下一页控制                   |
| `loop`                     | `bool`            | `False`     | 首尾循环                                |
| `disable_animation`        | `bool`            | `False`     | 关闭全部动画                            |
| `disable_cursor_animation` | `bool`            | `False`     | 只关闭滑动光标                          |
| `theme`                    | `str`             | `"auto"`    | `auto` / `light` / `dark`               |
| `parent`                   | `QWidget \| None` | `None`      | Qt 父控件                               |

除 `total` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                                                                                           | 所属类            | 说明             |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------- | ---------------- |
| `total()` / `current_page()` / `set_page(page)`                                                                                                                | `Pagination`      | 页数与页码读写   |
| `go_next()` / `go_previous()` / `go_first()` / `go_last()`                                                                                                     | `Pagination`      | 程序化翻页       |
| `set_total(total)` / `set_siblings(n)` / `set_boundaries(n)` / `set_dots_jump(n)`                                                                              | `Pagination`      | 页数与范围配置   |
| `set_variant(variant)` / `set_color(color)` / `set_size(size)` / `set_radius(radius)`                                                                          | `Pagination`      | 外观档位         |
| `set_compact(compact)` / `set_disabled(disabled)` / `set_show_controls(show)` / `set_loop(loop)`                                                               | `Pagination`      | 模式与行为       |
| `set_disable_animation(disable)` / `set_disable_cursor_animation(disable)`                                                                                     | `Pagination`      | 动画开关         |
| `set_theme(theme)`                                                                                                                                             | `Pagination`      | 主题             |
| `resizeEvent(ev)` / `showEvent(ev)`                                                                                                                            | `Pagination`      | 光标重定位       |
| `configure(...)` / `set_item_size(w, h)` / `set_page_text(text)` / `start_text_swap(...)` / `set_scale(scale)` / `set_opacity(opacity)` / `has_page_text()`    | `_CursorWidget`   | 滑动光标         |
| `item_type()` / `page()` / `is_before()` / `set_position_flags(...)` / `set_active(active)` / `set_show_active_fill(show)` / `apply_state(...)` / `sizeHint()` | `_PaginationItem` | 页码项状态与几何 |
| `set_icon_color(color)` / `set_icon_size(size)` / `set_hover(hover)`                                                                                           | `_DotsIcon`       | 省略号图标       |

### 信号

| 信号           | 载荷  | 触发时机                        |
| -------------- | ----- | ------------------------------- |
| `page_changed` | `int` | 页码变化（等价官方 `onChange`） |
| `activated`    | —     | 页码项内部激活                  |

### 可选值

| 档位表                   | 取值                                                                   |
| ------------------------ | ---------------------------------------------------------------------- |
| `VALID_VARIANTS`         | `flat` / `bordered` / `light` / `faded`                                |
| `VALID_COLORS`           | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `VALID_SIZES`            | `sm` / `md` / `lg`                                                     |
| `VALID_RADII`            | `none` / `sm` / `md` / `lg` / `full`                                   |
| `VALID_THEMES` / `theme` | `light` / `dark`；`auto` 跟随全局                                      |

## 运行示例

- [`examples/pagination/demo.py`](../../examples/pagination/demo.py)：变体、语义色、尺寸、圆角、紧凑、控制、循环与禁用。
- [`examples/pagination/demo_custom_controls.py`](../../examples/pagination/demo_custom_controls.py)：自定义翻页控制。
