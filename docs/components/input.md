# Input —— 输入框

`Input` 是内嵌 `QLineEdit` 的单行输入框，提供四种变体、六色、三档尺寸、四种标签位置，以及前后内容槽、清除按钮、浮动标签与下划线展开动画。

## 本页内容

- [Input —— 输入框](#input--输入框)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [标签与位置](#标签与位置)
    - [值与占位符](#值与占位符)
    - [变体](#变体)
    - [颜色](#颜色)
    - [尺寸与圆角](#尺寸与圆角)
    - [禁用与只读](#禁用与只读)
    - [必填错误态与说明](#必填错误态与说明)
    - [清除按钮](#清除按钮)
    - [前后内容](#前后内容)
    - [密码与校验](#密码与校验)
    - [全宽与主题](#全宽与主题)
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
from hero_side_ui import Input
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Input

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
email = Input(label="Email", placeholder="you@example.com", color="primary")
email.text_changed.connect(lambda text: print("changed:", text))
layout.addWidget(email)
window.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与 `email`。`text_changed` 是组件代理的 `QLineEdit` 信号，载荷为当前文本；需要原生 API 时用 `email.line_edit`。

## 用法

### 标签与位置

`label` 默认 `""`；`label_placement` 默认 `"inside"`，取 `inside` / `outside` / `outside-top` / `outside-left`，控制标签与外框的相对位置。`inside` 与 `outside` 使用浮动标签，聚焦或有值时浮起到顶部。运行期用 `set_label()` / `set_label_placement()` 修改。

```python
for p in ("inside", "outside", "outside-top", "outside-left"):
    layout.addWidget(Input(label="Email", label_placement=p, color="primary"))

email.set_label("邮箱")
email.set_label_placement("outside")
```

### 值与占位符

`value` 是构造期初始文本，`placeholder` 是占位文案，均默认为空字符串。运行期用 `text()` 读取、`set_text()` / `set_value()` 写入、`clear()` 清空、`set_placeholder()` 更换占位文案。

```python
for v, p in (("", "you@example.com"), ("Jerry", ""), ("", "")):
    layout.addWidget(Input(label="Name", value=v, placeholder=p))

email.set_value("user@example.com")
email.set_text("another@example.com")
print(email.text())
email.set_placeholder("请输入邮箱")
email.clear()
```

### 变体

`variant` 默认 `"flat"`，取 `flat` / `faded` / `bordered` / `underlined`，决定外框形态；运行期用 `set_variant()` 切换。

```python
for v in ("flat", "faded", "bordered", "underlined"):
    layout.addWidget(Input(label=v.title(), variant=v, color="primary"))
```

| 变体         | 外框                             |
| ------------ | -------------------------------- |
| `flat`       | 浅色填充底，聚焦时语义色描边     |
| `faded`      | 淡底 + 常驻细描边                |
| `bordered`   | 透明底 + 明显描边                |
| `underlined` | 只有底边，聚焦时下划线由中心展开 |

### 颜色

`color` 默认 `"default"`，取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`，影响聚焦时的外框、标签、下划线与清除按钮配色。运行期用 `set_color()` 切换。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Input(label=c.title(), color=c, is_clearable=True))

email.set_color("success")
```

### 尺寸与圆角

`size` 默认 `"md"`，取 `sm` / `md` / `lg`，影响高度、字号、标签与槽位尺寸；`radius` 默认 `None`（跟随尺寸默认圆角），可取 `none` / `sm` / `md` / `lg` / `full`，其中 `full` 按高度折算为胶囊形。运行期用 `set_size()` / `set_radius()` 切换。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Input(label=f"Size {s}", size=s, color="primary"))
for r in (None, "none", "sm", "md", "lg", "full"):
    layout.addWidget(Input(label=str(r), radius=r))

email.set_size("lg")
email.set_radius("full")
```

### 禁用与只读

`is_disabled` 与 `is_readonly` 均默认 `False`：禁用切换整个输入框的配色与交互，只读保留可选中、可复制的文本但不允许编辑。运行期用 `set_is_disabled()` / `set_is_readonly()` 切换，`is_readonly()` 读取当前只读态。

```python
for flag in (False, True):
    layout.addWidget(Input(label="Disabled", is_disabled=flag))
    layout.addWidget(Input(label="Readonly", value="只读内容", is_readonly=flag))

email.set_is_readonly(True)
print(email.is_readonly())
email.set_is_readonly(False)
email.set_is_disabled(True)
email.set_is_disabled(False)
```

### 必填错误态与说明

`is_required` 默认 `False`，在标签上显示必填标记；`is_invalid` 默认 `False`，把外框切到危险色；`error_message` 在下方显示错误文案，`description` 显示辅助说明文字。运行期对应 `set_is_required()` / `set_is_invalid()` / `set_error_message()` / `set_description()`。

```python
for flag in (False, True):
    layout.addWidget(Input(label="Username", is_required=flag, is_invalid=flag,
                           error_message="请输入合法的用户名" if flag else ""))
for v in ("flat", "faded", "bordered", "underlined"):
    layout.addWidget(Input(label=f"Email ({v})", variant=v, is_invalid=True,
                           error_message="请输入合法的邮箱地址"))

email.set_description("我们会用它发送确认邮件")
email.set_is_required(True)
email.set_is_invalid(False)
email.set_error_message("")
```

### 清除按钮

`is_clearable` 默认 `False`；开启后有内容且处于悬停或聚焦状态时显示清除按钮，点击触发 `cleared` 信号。运行期用 `set_is_clearable()` 切换。

```python
for flag in (False, True):
    f = Input(label=f"clearable={flag}", is_clearable=flag, color="primary")
    f.cleared.connect(lambda: print("cleared"))
    layout.addWidget(f)

email.set_is_clearable(True)
```

### 前后内容

`start_content` / `end_content` 默认 `None`，可接受图标名或 SVG 路径字符串、任意 `QWidget`；`on_start_content_click` / `on_end_content_click` 是字符串图标的点击回调，组件会自动把字符串图标包成可点击按钮。运行期用 `set_start_content(content, on_click)`、`set_end_content(content, on_click)` 与 `set_on_*_content_click()` 更新。

```python
from hero_side_ui import Button

layout.addWidget(Input(label="Search", start_content="heroicons--magnifying-glass-solid"))
go = Button("GO", size="sm", variant="flat", color="primary")
layout.addWidget(Input(label="Query", end_content=go))
layout.addWidget(Input(label="Amount", end_content="heroicons--x-mark-solid",
                      on_end_content_click=lambda: print("clicked")))

email.set_start_content("heroicons--envelope-solid")
email.set_end_content(None)
email.set_on_start_content_click(lambda: print("start clicked"))
```

### 密码与校验

密码模式、验证器、长度限制等由底层 `QLineEdit` 的原生 API 提供；配合 `text_changed` 与错误态 setter 可以做实时校验，`editing_finished` 与 `returned` 适合作为提交触发。

```python
from PySide6.QtCore import QRegularExpression
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import QLineEdit

pwd = Input(label="Password", variant="bordered", color="primary",
            end_content="heroicons--eye-solid")
pwd.line_edit.setEchoMode(QLineEdit.EchoMode.Password)

def toggle():
    show = pwd.line_edit.echoMode() == QLineEdit.EchoMode.Password
    pwd.line_edit.setEchoMode(
        QLineEdit.EchoMode.Normal if show else QLineEdit.EchoMode.Password
    )
    pwd.set_end_content("heroicons--eye-slash-solid" if show else "heroicons--eye-solid",
                        on_click=toggle)

pwd.set_on_end_content_click(toggle)

email.line_edit.setValidator(
    QRegularExpressionValidator(QRegularExpression(r"[^@\s]+@[^@\s]+\.[^@\s]+"))
)
email.line_edit.setMaxLength(64)

def on_change(text):
    ok = "@" in text and "." in text
    email.set_is_invalid(not ok)
    email.set_error_message("" if ok else "请输入合法的邮箱地址")

email.text_changed.connect(on_change)
email.editing_finished.connect(lambda: print("编辑结束"))
email.returned.connect(lambda: print("回车"))
```

### 全宽与主题

`full_width` 默认 `True` 撑满父布局，为 `False` 时回到建议宽度；`set_width()` 固定宽度，`set_suggested_width()` 调整建议宽度。`theme` 默认 `"auto"`，取 `auto` / `light` / `dark`，`auto` 跟随全局亮暗切换。运行期用 `set_theme()` 切换。

```python
for flag in (False, True):
    layout.addWidget(Input(label=f"full_width={flag}", full_width=flag))
for t in ("auto", "light", "dark"):
    layout.addWidget(Input(label=t, theme=t))

email.set_suggested_width(320)
email.set_width(320)
email.set_theme("dark")
email.set_theme("auto")
```

### 运行期更新

文本、标签、外观档位、状态、槽位、宽度与主题都有对应运行期入口，改动后视觉与几何会一起刷新。

```python
email.set_value("user@example.com")
email.set_placeholder("请输入邮箱")
email.set_label("邮箱")
email.set_label_placement("inside")
email.set_variant("bordered")
email.set_color("primary")
email.set_size("md")
email.set_radius("md")
email.set_is_disabled(False)
email.set_is_invalid(False)
email.set_is_required(True)
email.set_is_readonly(False)
email.set_is_clearable(True)
email.set_description("")
email.set_error_message("")
email.set_start_content(None)
email.set_end_content(None)
email.set_width(320)
email.set_theme("auto")
email.refresh_filled_state(animate=False)
print(email.click_targets())
```

## 状态、键盘与焦点

- 底层是原生 `QLineEdit`，具备原生文本编辑、剪贴板、选区、组合输入与 `Tab` 焦点顺序；需要无障碍标注时由调用方设置 `setAccessibleName()` / `setAccessibleDescription()`。
- 悬停与聚焦状态由事件过滤器维护，驱动外框配色、浮动标签与下划线展开动画；初始浮起状态不走动画，避免显示瞬间标签与占位符重叠。
- `is_clearable` 时清除按钮只在有内容且悬停或聚焦时显示；直接写入底层 `QLineEdit` 后可调用 `refresh_filled_state()` 重新同步按钮与标签。
- `text_changed` 携带当前文本，`editing_finished` 在失焦或回车时发出，`returned` 在按下回车时发出，`cleared` 在点击清除按钮时发出。
- `theme="auto"` 时向 `ThemeProvider` 注册并响应亮暗广播；构造期同时向 `FontProvider` 注册，字体变化后字号同步。

## 行为与边界

- `is_invalid` 与 `error_message` 相互独立：可以只标红不显示文案，也可以只换文案；`error_message` 只在错误态为真时显示。
- `start_content` / `end_content` 传入字符串图标时会自动包成可点击按钮并挂回调；传入 `QWidget` 时其行为由调用方管理。
- 四种标签位置由 `set_label_placement()` 直接切换，不依赖 `placeholder`；`label_placement` 非法值按组件默认位置处理。
- `full_width=False` 时回到 `SuggestedWidthMixin` 的建议宽度；`set_width()` 是高层宽度接管，`set_suggested_width()` 只改建议值。
- 外观 setter 只刷新样式与配色，不重置外部几何定制；`click_targets()` 返回构成点击区域的控件，供外部统一监听鼠标事件。
- 错误态在四种变体下都可用；`is_required` 只是标签上的必填标记，不参与 Qt 层面的校验。
- `setText()`、`setValidator()`、`setEchoMode()`、`setMaxLength()` 等原生 API 需经 `line_edit` 调用。

## API

### 构造参数

| 参数                     | 类型                     | 默认值      | 说明                                                  |
| ------------------------ | ------------------------ | ----------- | ----------------------------------------------------- |
| `label`                  | `str`                    | `""`        | 标签文本                                              |
| `value`                  | `str`                    | `""`        | 初始文本                                              |
| `placeholder`            | `str`                    | `""`        | 占位符                                                |
| `variant`                | `str`                    | `"flat"`    | `flat` / `faded` / `bordered` / `underlined`          |
| `color`                  | `str`                    | `"default"` | 语义色                                                |
| `size`                   | `str`                    | `"md"`      | `sm` / `md` / `lg`                                    |
| `radius`                 | `str \| None`            | `None`      | 圆角档位，缺省跟随尺寸                                |
| `label_placement`        | `str`                    | `"inside"`  | `inside` / `outside` / `outside-left` / `outside-top` |
| `is_disabled`            | `bool`                   | `False`     | 禁用                                                  |
| `is_invalid`             | `bool`                   | `False`     | 错误态                                                |
| `is_required`            | `bool`                   | `False`     | 必填标记                                              |
| `is_readonly`            | `bool`                   | `False`     | 只读                                                  |
| `is_clearable`           | `bool`                   | `False`     | 显示清除按钮                                          |
| `full_width`             | `bool`                   | `True`      | 横向撑满父布局                                        |
| `description`            | `str`                    | `""`        | 辅助说明                                              |
| `error_message`          | `str`                    | `""`        | 错误提示                                              |
| `start_content`          | `str \| QWidget \| None` | `None`      | 前置内容                                              |
| `end_content`            | `str \| QWidget \| None` | `None`      | 后置内容                                              |
| `on_start_content_click` | `Callable \| None`       | `None`      | 前置图标点击回调                                      |
| `on_end_content_click`   | `Callable \| None`       | `None`      | 后置图标点击回调                                      |
| `theme`                  | `str`                    | `"auto"`    | `auto` / `light` / `dark`                             |
| `parent`                 | `QWidget \| None`        | `None`      | Qt 父对象                                             |

前三个参数为位置参数，其余均为仅关键字参数。

### 公共方法

| 方法                                                                            | 所属类  | 说明                                 |
| ------------------------------------------------------------------------------- | ------- | ------------------------------------ |
| `text()` / `set_text(text)` / `set_value(value)` / `clear()`                    | `Input` | 文本读写与清空                       |
| `set_placeholder(text)` / `set_label(text)` / `set_label_placement(placement)`  | `Input` | 占位符、标签与位置                   |
| `set_color(c)` / `set_variant(v)` / `set_size(s)` / `set_radius(r)`             | `Input` | 外观档位                             |
| `set_theme(theme)`                                                              | `Input` | 主题切换                             |
| `set_is_disabled(v)` / `set_is_invalid(v)` / `set_is_required(v)`               | `Input` | 状态标记                             |
| `set_is_readonly(v)` / `is_readonly()` / `set_is_clearable(v)`                  | `Input` | 只读与清除按钮                       |
| `set_description(text)` / `set_error_message(text)`                             | `Input` | 辅助与错误文案                       |
| `set_start_content(content, on_click)` / `set_end_content(content, on_click)`   | `Input` | 前后内容                             |
| `set_on_start_content_click(cb)` / `set_on_end_content_click(cb)`               | `Input` | 图标点击回调                         |
| `set_width(w)` / `set_suggested_width(w)`                                       | `Input` | 固定宽度与建议宽度                   |
| `refresh_filled_state(animate)` / `click_targets()` / `eventFilter(obj, event)` | `Input` | 填充态、点击区域与事件过滤           |
| `line_edit`                                                                     | `Input` | 底层 `QLineEdit` 属性，原生 API 入口 |

### 信号

| 信号               | 载荷  | 触发时机                   |
| ------------------ | ----- | -------------------------- |
| `text_changed`     | `str` | 文本变化时，载荷为当前文本 |
| `editing_finished` | —     | 编辑结束（失焦或回车）时   |
| `returned`         | —     | 按下回车时                 |
| `cleared`          | —     | 点击清除按钮清空时         |

### 可选值

| 档位表            | 取值                                                                   |
| ----------------- | ---------------------------------------------------------------------- |
| `variant`         | `flat` / `faded` / `bordered` / `underlined`                           |
| `color`           | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `size`            | `sm` / `md` / `lg`                                                     |
| `radius`          | `none` / `sm` / `md` / `lg` / `full` / `None`                          |
| `label_placement` | `inside` / `outside` / `outside-left` / `outside-top`                  |
| `theme`           | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/input/demo.py`](../../examples/input/demo.py)：四种变体、六色、三尺寸、四种标签位置，含禁用、只读、必填、错误态、密码眼睛、槽位与事件演示。
