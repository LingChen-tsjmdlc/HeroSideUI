# Tabs —— 标签页

`Tabs` 用标签列表、选中指示器和面板栈组织内容，支持四种变体、语义色、圆角、方位、图标标签与完全自定义标签控件，并可在运行时切换选中项与外观档位。

## 本页内容

- [Tabs —— 标签页](#tabs--标签页)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [标签条目与面板](#标签条目与面板)
    - [变体](#变体)
    - [颜色](#颜色)
    - [尺寸](#尺寸)
    - [圆角](#圆角)
    - [方位](#方位)
    - [主题](#主题)
    - [宽度禁用与动画](#宽度禁用与动画)
    - [图标标签](#图标标签)
    - [自定义标签](#自定义标签)
    - [选中与信号](#选中与信号)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [Tabs 构造参数](#tabs-构造参数)
    - [TabItem 构造参数](#tabitem-构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import TabItem, Tabs
```

`Tabs` 是标签页容器；`TabItem` 是单个标签按钮，支持纯文本、图标加文本和自定义控件三档内容，通常由 `add_tab()` 创建并返回。

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QLabel
from hero_side_ui import HeroSideUIProvider, Tabs

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

tabs = Tabs(["Photos", "Music", "Videos"], variant="solid", color="primary")
tabs.selection_changed.connect(lambda index, key: print("切换到：", key))
tabs.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app` 与 `tabs`。

## 用法

### 标签条目与面板

`items` 默认 `None`，元素可为字符串、`(title, content)` 或 `(title, content, key)` 元组，或含 `title` / `content` / `key` / `disabled` / `start_icon` / `end_icon` / `custom` 的字典。运行期用 `add_tab()` 追加一个标签及其面板，`remove_tab()` / `clear()` 移除，`count()` / `tab_at()` / `panel_at()` 查询。

```python
from PySide6.QtWidgets import QLabel

def panel(text):
    return QLabel(text)

t = Tabs([
    "Photos",
    ("Music", panel("音乐面板")),
    ("Videos", panel("视频面板"), "videos"),
    {"title": "Settings", "content": panel("设置面板"), "key": "settings", "disabled": True},
])
tab = t.add_tab("Archive", panel("归档面板"), key="archive", disabled=False)
print(t.count(), tab.title(), t.tab_at(0).key(), t.panel_at(1))
t.remove_tab(0)
t.clear()
```

### 变体

`variant` 默认 `"solid"`，取 `solid` / `bordered` / `light` / `underlined`，决定标签列表底色、边框与选中指示器的形态；`underlined` 强制无圆角。运行期用 `set_variant()` 切换。

```python
for v in ("solid", "bordered", "light", "underlined"):
    t = Tabs(["Photos", "Music", "Videos"], variant=v, color="primary")
    t.show()

tabs.set_variant("bordered")
```

### 颜色

`color` 默认 `"default"`，取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`，作用于选中指示器与选中文字。运行期用 `set_color()` 切换。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    t = Tabs(["A", "B", "C"], color=c)
    t.show()

tabs.set_color("success")
```

### 尺寸

`size` 默认 `"md"`，取 `sm` / `md` / `lg`，影响标签字号、高度与列表间距。运行期用 `set_size()` 切换。

```python
for s in ("sm", "md", "lg"):
    t = Tabs(["Photos", "Music", "Videos"], size=s)
    t.show()

tabs.set_size("lg")
```

### 圆角

`radius` 默认 `None`（按 `"md"` 处理），取 `none` / `sm` / `md` / `lg` / `full`，作用于标签列表与选中指示器；`underlined` 变体下强制为 `none`。运行期用 `set_radius()` 切换。

```python
for r in (None, "none", "sm", "md", "lg", "full"):
    t = Tabs(["A", "B", "C"], radius=r)
    t.show()

tabs.set_radius("full")
```

### 方位

`placement` 默认 `"top"`，取 `top` / `bottom` / `start` / `end`，决定标签列表相对面板的位置：`top` / `bottom` 为水平标签行，`start` / `end` 为垂直标签列。运行期用 `set_placement()` 切换。

```python
for p in ("top", "bottom", "start", "end"):
    t = Tabs(["Photos", "Music", "Videos"], placement=p)
    t.show()

tabs.set_placement("start")
tabs.set_placement("top")
```

### 主题

`theme` 默认 `"auto"`，取 `auto` / `light` / `dark`；`auto` 跟随全局 `ThemeProvider`，固定主题只作用于本组件。运行期用 `set_theme()` 切换。

```python
for theme in ("auto", "light", "dark"):
    t = Tabs(["A", "B", "C"], theme=theme)
    t.show()

tabs.set_theme("dark")
tabs.set_theme("auto")
```

### 宽度禁用与动画

`full_width` 默认 `False`，为 `True` 时标签铺满可用宽度；`is_disabled` 默认 `False`，整体禁用标签列表；`disable_animation` 默认 `False`，关闭指示器与文字色的过渡动画。运行期对应 `set_full_width()` / `set_disabled()` / `set_disable_animation()`。

```python
for full in (False, True):
    for disabled in (False, True):
        for no_anim in (False, True):
            t = Tabs(["A", "B", "C"], full_width=full,
                     is_disabled=disabled, disable_animation=no_anim)
            t.show()

tabs.set_full_width(True)
tabs.set_disabled(False)
tabs.set_disable_animation(True)
```

### 图标标签

`add_tab()` 的 `start_icon` / `end_icon` 接收图标名、SVG 路径或 `QPixmap`，分别放在文字前后；返回的 `TabItem` 可用 `set_start_icon()` / `set_end_icon()` 修改，`has_icons()` 查询。

```python
t = Tabs(color="primary", variant="bordered")
t.add_tab("Next", start_icon="heroicons--chevron-right-solid")
t.add_tab("Show", end_icon="heroicons--eye-solid")
t.add_tab("Hide", start_icon="heroicons--eye-slash-solid", end_icon="heroicons--check-solid")

item = t.tab_at(0)
print(item.has_icons())
item.set_start_icon(None)
item.set_end_icon("heroicons--eye-solid")
```

### 自定义标签

`add_tab()` 的 `custom` 传入任意控件后进入自定义模式：不再绘制文字与图标，选中态可由 `TabItem.selected_changed` 自行监听。`TabItem` 另提供 `title()` / `set_title()`、`key()` / `set_key()`、`set_disabled()` / `is_disabled()`、`set_custom()` / `custom()`。

```python
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

def badge(text):
    w = QWidget()
    h = QHBoxLayout(w)
    h.addWidget(QLabel(text))
    return w

t = Tabs(color="primary", variant="bordered")
t.add_tab("Inbox")
item = t.add_tab(custom=badge("Notifications"), key="noti")
item.selected_changed.connect(lambda checked: print("选中：", checked))
print(item.title(), item.key(), item.custom(), item.is_disabled())
item.set_key("notify")
item.set_disabled(True)
item.set_disabled(False)
item.set_custom(None)
t.add_tab("Trash")
```

### 选中与信号

`set_selected()` 接受索引或 `key`，可用 `animate` 控制本次是否带过渡；`current_index()` / `current_key()` 读取当前选中项，`selection_changed` 在选中变化时携带索引与 key。

```python
t = Tabs(variant="bordered", color="primary", full_width=True)
t.add_tab("登录", key="login")
t.add_tab("注册", key="signup")
t.selection_changed.connect(lambda i, k: print("切换到", k, "#", i))
t.set_selected(0, animate=False)
t.set_selected("signup")
print(t.current_index(), t.current_key())
```

### 运行期更新

变体、颜色、尺寸、圆角、方位、主题、宽度、禁用与动画都有对应运行期入口，改动后样式、布局与指示器位置会一起刷新。

```python
tabs.set_variant("solid")
tabs.set_color("primary")
tabs.set_size("md")
tabs.set_radius("md")
tabs.set_placement("top")
tabs.set_theme("auto")
tabs.set_full_width(False)
tabs.set_disabled(False)
tabs.set_disable_animation(False)
tabs.set_selected(0)
```

## 状态、键盘与焦点

- `TabItem` 继承 `QAbstractButton`，设 `StrongFocus` 与悬停属性，点击区域只覆盖文字与内边距，背景由指示器层负责。
- 标签由互斥的 `QButtonGroup` 管理，`toggled` 驱动选中文字色过渡；`TabItem.selected_changed` 把选中态暴露给自定义控件。
- 悬停时未选中标签的文字透明度变化，离开后恢复；禁用标签使用禁用光标并同步自定义控件透明度。
- 整体 `is_disabled` 时标签列表被禁用并降低透明度；单个标签禁用时点击与程序化切换都会被忽略。
- 指示器层位于所有标签之下，按当前变体绘制圆角块或下划线，尺寸变化与显示时异步重定位。

## 行为与边界

- 构造期 `variant` / `color` / `size` / `placement` / `theme` 非法值抛 `ValueError`；动态 setter 同样会校验，非法值抛 `ValueError`。
- `underlined` 变体强制无圆角；`radius=None` 按 `md` 处理；`theme` 从 `auto` 切到固定主题时会注销全局注册。
- 构造完成后自动选中第一个未禁用的标签且不带动画；`set_selected()` 索引越界、key 不存在或目标禁用时直接返回。
- `remove_tab()` 越界时忽略，移除后重新映射按钮组 id 并收敛当前索引；`clear()` 把当前索引重置为 `-1`。
- `add_tab()` 未传 `content` 时创建空 `QWidget` 作面板；组件本身不渲染卡片底，面板内容由调用方自行组合。
- `TabItem` 的 `key` 未传时回退到 `title`；`custom` 模式下 `set_title()` 不影响视觉，传 `None` 给 `set_custom()` 会回退到文字或图标模式。
- `full_width=False` 时宽度跟内容走，`True` 时改为撑满；`disable_animation` 会同步到所有标签并关闭指示器过渡。
- `theme="auto"` 时向 `ThemeProvider` 注册并响应全局亮暗广播；`TabItem` 独立使用时会自行跟随全局主题，被 `Tabs` 注入样式后改由容器统一下发。

## API

### Tabs 构造参数

| 参数                | 类型                                 | 默认值      | 说明                          |
| ------------------- | ------------------------------------ | ----------- | ----------------------------- |
| `items`             | `list[str \| tuple \| dict] \| None` | `None`      | 初始标签列表，唯一位置参数    |
| `variant`           | `str`                                | `"solid"`   | 变体                          |
| `color`             | `str`                                | `"default"` | 语义色                        |
| `size`              | `str`                                | `"md"`      | 尺寸档位                      |
| `radius`            | `str \| None`                        | `None`      | 圆角档位，`None` 按 `md` 处理 |
| `placement`         | `str`                                | `"top"`     | 标签列表方位                  |
| `theme`             | `str`                                | `"auto"`    | `auto` / `light` / `dark`     |
| `full_width`        | `bool`                               | `False`     | 标签是否铺满可用宽度          |
| `is_disabled`       | `bool`                               | `False`     | 是否整体禁用                  |
| `disable_animation` | `bool`                               | `False`     | 是否关闭过渡动画              |
| `parent`            | `QWidget \| None`                    | `None`      | Qt 父控件                     |

除 `items` 外均为仅关键字参数。

### TabItem 构造参数

| 参数         | 类型                     | 默认值 | 说明                           |
| ------------ | ------------------------ | ------ | ------------------------------ |
| `title`      | `str`                    | `""`   | 标签标题，唯一位置参数         |
| `key`        | `str \| None`            | `None` | 唯一标识，未传时回退到 `title` |
| `start_icon` | `str \| QPixmap \| None` | `None` | 起始图标名、SVG 路径或位图     |
| `end_icon`   | `str \| QPixmap \| None` | `None` | 结束图标名、SVG 路径或位图     |
| `custom`     | `QWidget \| None`        | `None` | 自定义内容控件                 |
| `parent`     | `QWidget \| None`        | `None` | Qt 父控件                      |

### 公共方法

| 方法                                                                                       | 所属类          | 说明                                 |
| ------------------------------------------------------------------------------------------ | --------------- | ------------------------------------ |
| `add_tab(title, content, *, key, disabled, start_icon, end_icon, custom)`                  | `Tabs`          | 添加标签与面板，返回新建的 `TabItem` |
| `remove_tab(index)` / `clear()` / `count()`                                                | `Tabs`          | 移除、清空与数量查询                 |
| `tab_at(index)` / `panel_at(index)`                                                        | `Tabs`          | 取回标签或面板，越界返回 `None`      |
| `current_index()` / `current_key()` / `set_selected(index_or_key, *, animate)`             | `Tabs`          | 选中项读取与切换                     |
| `set_variant(v)` / `set_color(c)` / `set_size(s)` / `set_radius(r)`                        | `Tabs`          | 外观档位切换                         |
| `set_placement(p)` / `set_theme(t)`                                                        | `Tabs`          | 方位与主题切换                       |
| `set_full_width(full)` / `set_disabled(disabled)` / `set_disable_animation(disable)`       | `Tabs`          | 宽度、禁用与动画开关                 |
| `resizeEvent(ev)` / `showEvent(ev)`                                                        | `Tabs`          | 尺寸变化与显示时重定位指示器         |
| `title()` / `set_title(title)` / `key()` / `set_key(key)`                                  | `TabItem`       | 标题与标识读写                       |
| `set_disabled(disabled)` / `is_disabled()`                                                 | `TabItem`       | 单个标签禁用态                       |
| `set_start_icon(src)` / `set_end_icon(src)` / `has_icons()`                                | `TabItem`       | 图标设置与查询                       |
| `set_custom(widget)` / `custom()`                                                          | `TabItem`       | 自定义内容设置与读取                 |
| `apply_style(...)` / `set_checked_silent(checked)`                                         | `TabItem`       | 样式下发与无动画选中                 |
| `sizeHint()` / `showEvent(event)` / `enterEvent(ev)` / `leaveEvent(ev)` / `paintEvent(ev)` | `TabItem`       | 尺寸、主题跟随、悬停与自绘           |
| `configure(...)` / `paintEvent(ev)`                                                        | `_CursorWidget` | 指示器配置与绘制                     |

### 信号

| 信号                | 载荷         | 触发时机                                 |
| ------------------- | ------------ | ---------------------------------------- |
| `selection_changed` | `int`, `str` | `Tabs` 选中项变化时，载荷为索引与 key    |
| `selected_changed`  | `bool`       | `TabItem` 选中态变化时，供自定义控件监听 |

### 可选值

| 档位表      | 取值                                                                   |
| ----------- | ---------------------------------------------------------------------- |
| `variant`   | `solid` / `bordered` / `light` / `underlined`                          |
| `color`     | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `size`      | `sm` / `md` / `lg`                                                     |
| `radius`    | `none` / `sm` / `md` / `lg` / `full`                                   |
| `placement` | `top` / `bottom` / `start` / `end`                                     |
| `theme`     | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/tabs/demo.py`](../../examples/tabs/demo.py)：变体、颜色、尺寸、圆角、方位、图标标签与自定义标签控件。
- [`examples/tabs/login_signup.py`](../../examples/tabs/login_signup.py)：登录/注册切换与 `selection_changed` 联动。
