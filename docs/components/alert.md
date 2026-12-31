# Alert —— 提示框

`Alert` 是嵌入 Qt 布局的通知横幅，用语义色和变体传达提示级别，可放标题、描述、自定义图标与操作按钮，也支持关闭回调和受控显隐。

## 本页内容

- [Alert —— 提示框](#alert--提示框)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [语义色](#语义色)
    - [变体](#变体)
    - [圆角](#圆角)
    - [标题与描述](#标题与描述)
    - [自定义图标](#自定义图标)
    - [隐藏图标或图标底色](#隐藏图标或图标底色)
    - [自定义内容](#自定义内容)
    - [可关闭与关闭回调](#可关闭与关闭回调)
    - [受控可见性](#受控可见性)
    - [主题](#主题)
    - [自定义样式](#自定义样式)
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
from hero_side_ui import Alert
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Alert, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

alert = Alert(title="注意", description="这是一个基本的通知横幅。")
alert.closed.connect(lambda: print("closed"))
layout.addWidget(alert)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 语义色

`color` 决定横幅配色与默认图标，默认 `default`。合法取值 `default` / `primary` / `secondary` / `success` / `warning` / `danger`。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Alert(title=c.title(), description="传达不同语义的临时通知。", color=c))
```

| 档位        | 默认图标                                |
| ----------- | --------------------------------------- |
| `default`   | `heroicons--information-circle-solid`   |
| `primary`   | `heroicons--information-circle-solid`   |
| `secondary` | `heroicons--information-circle-solid`   |
| `success`   | `heroicons--check-solid`                |
| `warning`   | `heroicons--exclamation-triangle-solid` |
| `danger`    | `heroicons--x-circle-solid`             |

### 变体

`variant` 决定横幅的填充与描边方式，默认 `flat`。合法取值 `solid` / `bordered` / `flat` / `faded`。

```python
for v in ("solid", "bordered", "flat", "faded"):
    layout.addWidget(Alert(title=v.title(), description="不同视觉样式。",
                           variant=v, color="warning"))
```

### 圆角

`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `md`；`full` 按当前高度折算为胶囊形，档位对应像素见「API → 可选值」。

```python
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Alert(title=f"Radius {r}", radius=r, color="primary"))
```

### 标题与描述

`title` 是主文案，`description` 是补充说明，两者自动换行。运行期用 `set_title()` / `set_description()` 更新。

```python
alert = Alert(title="保存成功", description="草稿已写入本地。")
layout.addWidget(alert)

alert.set_title("已同步")
alert.set_description("所有设备均已更新。")
```

### 自定义图标

`icon` 覆盖 `color` 对应的默认图标；传 `None` 时回退到默认映射。运行期用 `set_icon()` 更换。

```python
layout.addWidget(Alert(title="自定义图标", description="覆盖默认图标。",
                       color="primary", icon="heroicons--check-solid"))
layout.addWidget(Alert(title="默认图标", description="由 color 决定。", color="success"))
```

### 隐藏图标或图标底色

`hide_icon` 把图标与圆形容器一起隐藏并让文字左对齐；`hide_icon_wrapper` 只去掉图标的圆形底色、保留图标本体。两者默认 `False`。

```python
layout.addWidget(Alert(title="完整图标", description="默认态。", color="success"))
layout.addWidget(Alert(title="无图标", description="文字左对齐。", hide_icon=True))
layout.addWidget(Alert(title="无图标底色", description="仅保留图标。", hide_icon_wrapper=True))
```

> 注意：`hide_icon` 与 `hide_icon_wrapper` 同时为 `True` 时以 `hide_icon` 为准。

### 自定义内容

`start_content` 插到布局最前（图标容器之前），`end_content` 插到关闭按钮之前；两者接受任意 `QWidget`。运行期用 `set_start_content()` / `set_end_content()` 替换。

```python
from hero_side_ui import Button

btn = Button("操作", color="primary", variant="light", size="sm")
layout.addWidget(Alert(title="带操作按钮", description="右侧放自定义控件。",
                       color="warning", end_content=btn))
layout.addWidget(Alert(title="带前导内容", description="左侧放自定义控件。",
                       start_content=Button("GO", variant="flat", size="sm")))
```

### 可关闭与关闭回调

`is_closable` 默认 `False`，为 `True` 时显示右侧关闭按钮；`on_close` 是关闭时先于 `closed` 信号调用的回调，传了回调也会让关闭按钮出现。

```python
alert = Alert(title="可关闭", description="点击右侧按钮关闭。",
              color="primary", is_closable=True,
              on_close=lambda: print("closing"))
alert.closed.connect(lambda: print("closed"))
layout.addWidget(alert)
```

> 注意：关闭只是 `hide()`，不销毁对象，可以再次 `show()` 复用。

### 受控可见性

`is_visible` 默认 `True`；设 `False` 时构造后即隐藏。运行期用 `set_visible()` / `is_visible()` 控制显隐。

```python
from hero_side_ui import Button

alert = Alert(title="受控可见性", description="由外部按钮控制。", is_visible=True)
toggle = Button("切换", variant="flat", size="sm")
toggle.clicked.connect(lambda: alert.set_visible(not alert.is_visible()))
layout.addWidget(alert)
layout.addWidget(toggle)
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto`，注册到 `ThemeProvider` 跟随全局亮暗切换；固定主题会取消注册。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Alert(title=f"Theme {t}", theme=t, color="primary"))
```

### 自定义样式

`set_stylesheet(qss)` 覆盖整条横幅的 QSS，并锁定后续主题切换不再重写样式；QSS 正确性由调用方负责。

```python
alert = Alert(title="自定义样式", description="渐变背景。", color="danger")
alert.set_stylesheet(
    "QWidget#HeroAlert {"
    "  background: qlineargradient(x1:0, y1:0, x2:1, y2:0,"
    "    stop:0 #e879f9, stop:1 #7c3aed);"
    "  border: none;"
    "  border-radius: 8px;"
    "}"
)
layout.addWidget(alert)
```

> 注意：调用 `set_stylesheet()` 后，`set_theme()` 与全局主题广播只同步内部文字与关闭按钮的主题，不再重算 QSS。

### 运行期更新

外观与文案都能运行期修改，无需重建横幅。

```python
alert = Alert(title="初始", color="default", variant="flat", radius="md")
alert.set_color("success")
alert.set_variant("bordered")
alert.set_radius("lg")
alert.set_theme("dark")
alert.set_hide_icon(False)
alert.set_hide_icon_wrapper(True)
alert.set_closable(True)
```

## 状态、键盘与焦点

- 交互入口是鼠标点击关闭按钮；组件是嵌入式 `QWidget`，未设置 `StrongFocus`，不提供键盘关闭快捷键。
- 关闭顺序固定：先调用 `on_close` 回调，再发 `closed` 信号，最后 `hide()`。回调执行时横幅仍可见。
- `close()` 被覆写为走同一套关闭流程，等价于 `hide()` 而不是销毁顶层窗口。
- `is_visible()` 返回 `QWidget.isVisible()` 的结果；`set_visible()` 直接转发到 `setVisible()`。

## 行为与边界

- `theme="auto"` 时注册到 `ThemeProvider`；从 `auto` 切到固定主题会先取消注册，避免全局广播覆盖显式设定。
- `color` 未命中默认图标映射时回退到 `primary` 对应的图标。
- `set_start_content()` / `set_end_content()` 替换内容时会销毁旧控件；传 `None` 只清空。
- `set_closable()` 无法隐藏由 `on_close` 回调带出的关闭按钮。
- `variant` 与 `radius` 由配色构建器解释，应传本文档列出的合法档位；`radius="full"` 按当前高度折算，构造阶段高度未定时会用大圆角兜底。
- `is_visible=False` 时构造后显式隐藏；默认 `True` 不在构造期调用 `setVisible(True)`，避免无父控件的横幅闪成独立窗口。

## API

### 构造参数

| 参数                | 类型                         | 默认值      | 说明                                               |
| ------------------- | ---------------------------- | ----------- | -------------------------------------------------- |
| `title`             | `str`                        | `""`        | 标题文本，自动换行                                 |
| `description`       | `str`                        | `""`        | 描述文本，自动换行                                 |
| `color`             | `str`                        | `"default"` | 语义色，同时决定默认图标                           |
| `variant`           | `str`                        | `"flat"`    | `solid` / `bordered` / `flat` / `faded`            |
| `radius`            | `str`                        | `"md"`      | 圆角档位，`full` 按当前高度折算                    |
| `icon`              | `str \| None`                | `None`      | 自定义图标名，覆盖默认映射                         |
| `start_content`     | `QWidget \| None`            | `None`      | 插在图标容器之前的自定义控件                       |
| `end_content`       | `QWidget \| None`            | `None`      | 插在关闭按钮之前的自定义控件                       |
| `is_visible`        | `bool`                       | `True`      | 为 `False` 时构造后即隐藏                          |
| `is_closable`       | `bool`                       | `False`     | 是否显示关闭按钮                                   |
| `hide_icon`         | `bool`                       | `False`     | 隐藏图标与圆形容器，文字左对齐                     |
| `hide_icon_wrapper` | `bool`                       | `False`     | 只去掉图标的圆形底色                               |
| `on_close`          | `Callable[[], None] \| None` | `None`      | 关闭时先于 `closed` 信号调用                       |
| `theme`             | `str`                        | `"auto"`    | `auto` 跟随 `ThemeProvider`，`light` / `dark` 固定 |
| `parent`            | `QWidget \| None`            | `None`      | Qt 父对象                                          |

### 公共方法

| 方法                           | 所属类  | 说明                                    |
| ------------------------------ | ------- | --------------------------------------- |
| `close()`                      | `Alert` | 走关闭流程：回调、信号、隐藏            |
| `set_color(color)`             | `Alert` | 切换语义色并重算配色与默认图标          |
| `set_variant(variant)`         | `Alert` | 切换变体并重算配色                      |
| `set_radius(radius)`           | `Alert` | 切换圆角档位                            |
| `set_theme(theme)`             | `Alert` | 切换主题并维护 `ThemeProvider` 注册状态 |
| `set_stylesheet(qss)`          | `Alert` | 覆盖 QSS 并锁定后续主题切换不重写样式   |
| `set_title(title)`             | `Alert` | 更新标题文本                            |
| `set_description(description)` | `Alert` | 更新描述文本                            |
| `set_icon(icon)`               | `Alert` | 覆盖图标名并立即重绘，`None` 回退默认   |
| `set_hide_icon(hide)`          | `Alert` | 切换图标及容器显隐与布局间距            |
| `set_hide_icon_wrapper(hide)`  | `Alert` | 切换图标圆形底色                        |
| `set_visible(visible)`         | `Alert` | 转发到 `QWidget.setVisible()`           |
| `is_visible()`                 | `Alert` | 返回当前可见性                          |
| `set_closable(closable)`       | `Alert` | 切换关闭按钮显隐                        |
| `set_start_content(widget)`    | `Alert` | 替换前导内容，旧控件销毁                |
| `set_end_content(widget)`      | `Alert` | 替换后导内容，旧控件销毁                |

### 信号

| 信号     | 载荷 | 触发时机                                                                |
| -------- | ---- | ----------------------------------------------------------------------- |
| `closed` | —    | 点击关闭按钮或调用 `close()` 时，`on_close` 回调之后、`hide()` 之前发出 |

### 可选值

| 档位表    | 取值                                                                   | 实际值                                        |
| --------- | ---------------------------------------------------------------------- | --------------------------------------------- |
| `RADIUS`  | `none` / `sm` / `md` / `lg`                                            | 0px / 4px / 8px / 14px；`full` 按当前高度折算 |
| `color`   | `default` / `primary` / `secondary` / `success` / `warning` / `danger` | 对应默认图标见「语义色」小节                  |
| `variant` | `solid` / `bordered` / `flat` / `faded`                                | 见「变体」小节                                |

## 运行示例

- [`examples/alert/demo.py`](../../examples/alert/demo.py)：11 个示例，覆盖语义色、变体、圆角、自定义图标、隐藏图标、操作按钮、受控可见性与自定义样式。
