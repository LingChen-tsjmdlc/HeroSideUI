# ScrollShadow —— 滚动阴影容器

`ScrollShadow` 继承 `QScrollArea`，在可滚动视口两端叠加背景色渐变蒙版，暗示还能往哪个方向滚动；内容通过内置插槽布局装配，像普通容器一样使用。

## 本页内容

- [ScrollShadow —— 滚动阴影容器](#scrollshadow--滚动阴影容器)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [内容装配](#内容装配)
    - [滚动方向](#滚动方向)
    - [渐变长度与边界偏移](#渐变长度与边界偏移)
    - [显隐策略](#显隐策略)
    - [启用、滚动条与淡出目标色](#启用滚动条与淡出目标色)
    - [主题](#主题)
    - [信号与状态读取](#信号与状态读取)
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
from hero_side_ui import ScrollShadow
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Body, HeroSideUIProvider, ScrollShadow

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
scroller = ScrollShadow()
body = Body("一段很长的内容……" * 40)
body.setWordWrap(True)
scroller.add_widget(body)
layout.addWidget(scroller)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 内容装配

`add_widget()` 向内置容器追加子控件，`insert_widget(index, widget)` 按位置插入，`add_stretch()` 对 QBoxLayout 追加弹性空间；`content()` 返回内置内容容器，`layout()` 返回内部布局，可像普通容器一样改边距或间距。

```python
scroller = ScrollShadow()
for i in range(20):
    scroller.add_widget(Body(f"第 {i} 行内容"))
scroller.add_stretch()
scroller.layout().setContentsMargins(12, 12, 12, 12)
scroller.layout().setSpacing(8)
layout.addWidget(scroller)
print(scroller.content())
```

> 注意：`setWidget()` 会替换整个内容容器，替换后 `add_widget()` / `layout()` / `content()` 不再指向原容器；需要保留插槽 API 时不要用它。

### 滚动方向

`orientation` 取 `vertical` / `horizontal`，默认 `vertical`，决定渐变沿顶/底还是左/右两端，以及滚动条策略与内容布局方向；非法值抛 `ValueError`。运行期用 `set_orientation()` / `orientation()`。

```python
from PySide6.QtWidgets import QWidget

for o in ("vertical", "horizontal"):
    sc = ScrollShadow(orientation=o)
    for i in range(20):
        box = QWidget()
        box.setFixedSize(120, 80)
        box.setStyleSheet("background: #006FEE; border-radius: 8px;")
        sc.add_widget(box)
    layout.addWidget(sc)
```

### 渐变长度与边界偏移

`size` 默认 40，是渐变长度（像素）；`offset` 默认 0，是判定可滚动时使用的边界偏移。运行期用 `set_size()` / `set_offset()`，`size_px()` 读取当前渐变长度。

```python
for s in (20, 40, 80):
    sc = ScrollShadow(size=s)
    sc.add_widget(Body("一段很长的内容……" * 40))
    layout.addWidget(sc)
scroller.set_size(60)
scroller.set_offset(10)
print(scroller.size_px())
```

### 显隐策略

`visibility` 默认 `auto`，可选 `auto` / `both` / `top` / `bottom` / `left` / `right` / `none`：`auto` 按滚动位置自动显隐且不可滚动时全部隐藏，其余为强制显示指定端。非法值抛 `ValueError`，运行期用 `set_visibility()`。

```python
for v in ("auto", "both", "top", "bottom", "none"):
    sc = ScrollShadow(visibility=v)
    sc.add_widget(Body("一段很长的内容……" * 40))
    layout.addWidget(sc)
scroller.set_visibility("auto")
```

`visibility_changed(str)` 发上一次广播的显隐标签，`effective_visibility()` 可读取该标签（广播做了去抖，避免重复通知）。

### 启用、滚动条与淡出目标色

`is_enabled` 默认 `True` 控制是否启用阴影；`hide_scrollbar` 默认 `False` 隐藏滚动条；`fade_color` 默认 `None`（跟随容器背景），传入显式淡出目标色时会同步自身与视口背景。运行期用 `set_is_enabled()` / `set_hide_scrollbar()` / `set_fade_color()`。

```python
for kwargs in ({"is_enabled": False}, {"hide_scrollbar": True},
               {"fade_color": "#006FEE"}):
    sc = ScrollShadow(**kwargs)
    sc.add_widget(Body("一段很长的内容……" * 40))
    layout.addWidget(sc)
scroller.set_is_enabled(True)
scroller.set_hide_scrollbar(False)
scroller.set_fade_color(None)
```

> 注意：视口与内置内容容器默认关闭自动填背景，让父容器底色透上来；只有显式 `fade_color` 才会重新打开填充。

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；运行期用 `set_theme()` 切换并刷新阴影。

```python
for t in ("auto", "light", "dark"):
    sc = ScrollShadow(theme=t)
    sc.add_widget(Body("一段很长的内容……" * 40))
    layout.addWidget(sc)
scroller.set_theme("dark")
```

### 信号与状态读取

`visibility_changed(str)` 在显隐标签变化时发出；`orientation()` / `size_px()` / `effective_visibility()` 读取当前配置与状态，`takeWidget()` 取出内容控件并把内部阴影留在滚动容器中。

```python
scroller.visibility_changed.connect(lambda label: print("visibility:", label))
print(scroller.orientation(), scroller.size_px(), scroller.effective_visibility())
```

### 运行期更新

方向、渐变、显隐、开关、淡出目标色与主题都能运行期修改，变更会刷新阴影。

```python
scroller.set_orientation("vertical")
scroller.set_size(40)
scroller.set_offset(0)
scroller.set_visibility("auto")
scroller.set_is_enabled(True)
scroller.set_hide_scrollbar(False)
scroller.set_fade_color(None)
scroller.set_theme("auto")
```

## 状态、键盘与焦点

- 阴影带 `_ShadowEdge` 是 `WA_TransparentForMouseEvents` 的透明渐变带，不拦截滚动与点击；`sync()` 按视口边缘对齐并按绘制参数失效范围刷新渐变，`paintEvent()` 保留原有渐变与圆角裁剪。
- `eventFilter()` 在视口或内容容器尺寸/显示变化时刷新阴影，`ChildPolished` 时把新加入的子控件上层的渐变带重新 `raise_()` 保持绘制顺序。
- `showEvent()` 在首次显示后重算一次淡出目标色，`changeEvent()` 在 palette 变更时重绘阴影。
- `theme="auto"` 时注册到 `ThemeProvider`，全局亮暗切换会重算渐变目标色。

## 行为与边界

- `orientation` / `visibility` 非法值抛 `ValueError`。
- `visibility="auto"` 按滚动位置自动显隐，不可滚动时全部隐藏；`effective_visibility()` 返回的是上一次广播的标签（有去抖）。
- `setWidget()` 是高级用法，替换整个内容容器后插槽 API 失效；`takeWidget()` 取出内容控件但把内部阴影留在滚动容器中。
- 视口与内置内容容器默认不自动填背景，父容器底色透上来；显式 `fade_color` 会覆盖这一行为。
- 渐变带与外部容器圆角对齐（`radius > 0` 时按视口轮廓裁剪），新增子控件后仍保持在上层绘制。

## API

### 构造参数

| 参数             | 类型              | 默认值       | 说明                                                           |
| ---------------- | ----------------- | ------------ | -------------------------------------------------------------- |
| `orientation`    | `str`             | `"vertical"` | `vertical` / `horizontal`，非法抛 `ValueError`                 |
| `size`           | `int`             | `40`         | 渐变长度（像素）                                               |
| `offset`         | `int`             | `0`          | 判定可滚动时的边界偏移                                         |
| `visibility`     | `str`             | `"auto"`     | `auto` / `both` / `top` / `bottom` / `left` / `right` / `none` |
| `is_enabled`     | `bool`            | `True`       | 是否启用阴影                                                   |
| `hide_scrollbar` | `bool`            | `False`      | 隐藏滚动条                                                     |
| `fade_color`     | `str \| None`     | `None`       | 显式淡出目标色，缺省跟随容器背景                               |
| `theme`          | `str`             | `"auto"`     | `auto` / `light` / `dark`                                      |
| `parent`         | `QWidget \| None` | `None`       | Qt 父对象                                                      |

### 公共方法

| 方法                                                                                   | 所属类         | 说明                   |
| -------------------------------------------------------------------------------------- | -------------- | ---------------------- |
| `add_widget(widget)` / `insert_widget(index, widget)` / `add_stretch(stretch)`         | `ScrollShadow` | 内容插槽装配           |
| `content()` / `layout()` / `setWidget(widget)` / `takeWidget()`                        | `ScrollShadow` | 内容容器与布局         |
| `set_orientation(o)` / `orientation()` / `set_size(s)` / `size_px()` / `set_offset(o)` | `ScrollShadow` | 方向、渐变长度与偏移   |
| `set_visibility(v)` / `effective_visibility()`                                         | `ScrollShadow` | 显隐策略与标签         |
| `set_is_enabled(v)` / `set_hide_scrollbar(v)` / `set_fade_color(c)` / `set_theme(t)`   | `ScrollShadow` | 开关、淡出目标色与主题 |
| `showEvent(event)` / `changeEvent(event)` / `eventFilter(obj, event)`                  | `ScrollShadow` | 首次显示与几何刷新     |
| `sync(...)` / `paintEvent(event)`                                                      | `_ShadowEdge`  | 渐变带对齐与绘制       |

### 信号

| 信号                 | 载荷  | 触发时机                   |
| -------------------- | ----- | -------------------------- |
| `visibility_changed` | `str` | 显隐标签变化（去抖后广播） |

### 可选值

| 档位表        | 取值                                                           |
| ------------- | -------------------------------------------------------------- |
| `orientation` | `vertical` / `horizontal`                                      |
| `visibility`  | `auto` / `both` / `top` / `bottom` / `left` / `right` / `none` |
| `theme`       | `auto` / `light` / `dark`                                      |

## 运行示例

- [`examples/scroll_shadow/demo.py`](../../examples/scroll_shadow/demo.py)：纵向/横向、渐变长度、强制显隐、隐藏滚动条、嵌在 Card 中使用与禁用状态。
