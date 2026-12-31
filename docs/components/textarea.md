# Textarea —— 多行输入

`Textarea` 是 HeroUI 风格的多行输入框，支持三种变体、语义色、浮动标签、按内容自动调整高度、手动拖拽手柄、三个右侧内容槽，以及禁用、只读、非法与清除等状态。

## 本页内容

- [Textarea —— 多行输入](#textarea--多行输入)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [文本内容与占位符](#文本内容与占位符)
    - [变体](#变体)
    - [颜色](#颜色)
    - [尺寸与圆角](#尺寸与圆角)
    - [标签位置](#标签位置)
    - [自动高度](#自动高度)
    - [手动调整高度](#手动调整高度)
    - [状态与宽度](#状态与宽度)
    - [辅助文字](#辅助文字)
    - [右侧内容槽](#右侧内容槽)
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
from hero_side_ui import Textarea
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication
from hero_side_ui import HeroSideUIProvider, Textarea

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

textarea = Textarea(label="描述", placeholder="请输入内容…", variant="flat", color="primary")
textarea.text_changed.connect(lambda text: print("内容：", text))
textarea.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app` 与 `textarea`。底层 `QTextEdit` 通过 `textarea.text_edit` 暴露原生 API。

## 用法

### 文本内容与占位符

`label` 默认 `""`，`value` 默认 `""` 为初始文本，`placeholder` 默认 `""` 为占位文本。运行期用 `text()` 读取，`set_text()` / `set_value()` 设置，`clear()` 清空，`set_placeholder()` / `set_label()` 修改占位符与标签（会同步刷新标签动画）。`text_changed` 携带当前文本，`cleared` 在点击清除按钮清空时发出。

```python
t = Textarea(label="备注", value="初始内容", placeholder="继续输入…")
t.text_changed.connect(lambda value: print("变更：", value))
t.cleared.connect(lambda: print("已清空"))
print(t.text())
t.set_text("新的内容")
t.set_value("等价写法")
t.set_placeholder("写点什么…")
t.set_label("反馈")
t.clear()
```

### 变体

`variant` 默认 `"flat"`，取 `flat` / `faded` / `bordered`；传入 `underlined` 会静默降级为 `flat`。运行期用 `set_variant()` 切换。

```python
for v in ("flat", "faded", "bordered", "underlined"):
    t = Textarea(label=v, variant=v, color="primary")

textarea.set_variant("bordered")
textarea.set_variant("flat")
```

### 颜色

`color` 默认 `"default"`，取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`，作用于聚焦边框、标签与非法态配色。运行期用 `set_color()` 切换。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    t = Textarea(label=c, color=c, variant="bordered")

textarea.set_color("success")
```

### 尺寸与圆角

`size` 默认 `"md"`，取 `sm` / `md` / `lg`，影响输入与标签字号；`radius` 默认 `None`，可取圆角档位名。运行期用 `set_size()` / `set_radius()` 切换并刷新样式。

```python
for s in ("sm", "md", "lg"):
    for r in (None, "none", "sm", "md", "lg", "full"):
        t = Textarea(label=f"{s}/{r}", size=s, radius=r)

textarea.set_size("lg")
textarea.set_radius("md")
textarea.set_radius(None)
```

### 标签位置

`label_placement` 默认 `"inside"`，取 `inside` / `outside` / `outside-top` / `outside-left`：`inside` 与 `outside` 使用浮动标签，另两档把标签固定放在外部。运行期用 `set_label_placement()` 切换并重排布局。

```python
for p in ("inside", "outside", "outside-top", "outside-left"):
    t = Textarea(label="描述", label_placement=p, variant="flat")

textarea.set_label_placement("outside-left")
textarea.set_label_placement("inside")
```

### 自动高度

`min_rows` 默认 `3`、`max_rows` 默认 `8`，自动高度在此区间内按内容驱动；`disable_autosize` 默认 `False`，为 `True` 时高度锁定在最小行数。运行期用 `set_min_rows()` / `set_max_rows()` / `set_disable_autosize()` 修改，`height_changed` 携带新高度与行高。

```python
for rows in ((3, 8), (1, 12), (4, 4)):
    t = Textarea(label=f"{rows[0]}~{rows[1]} 行", min_rows=rows[0], max_rows=rows[1])

for flag in (False, True):
    t = Textarea(label="固定/自动", min_rows=4, disable_autosize=flag)

textarea.height_changed.connect(lambda h, row_h: print("高度：", h, row_h))
textarea.set_min_rows(2)
textarea.set_max_rows(10)
textarea.set_disable_autosize(True)
textarea.set_disable_autosize(False)
```

### 手动调整高度

`resizable` 默认 `False`，取 `False` / `True` / `"vertical"` / `"horizontal"` / `"both"`，控制右下角拖拽手柄的轴向；`True` 等同 `"vertical"`。运行期用 `set_resizable()` 切换，关闭时清除手动高度并恢复自动高度。

```python
for value in (False, True, "vertical", "horizontal", "both", "none"):
    t = Textarea(label=f"resizable={value}", resizable=value)

textarea.set_resizable("vertical")
textarea.set_resizable(False)
```

### 状态与宽度

`is_disabled`、`is_invalid`、`is_required`、`is_readonly`、`is_clearable` 均默认 `False`，`full_width` 默认 `True`。运行期分别用 `set_is_disabled()` / `set_is_invalid()` / `set_is_required()` / `set_is_readonly()` / `set_is_clearable()` 修改；`focus_in` / `focus_out` 报告焦点进出。

```python
for flag in (False, True):
    t = Textarea(label="状态", value="内容", is_disabled=flag, is_invalid=flag,
                 is_required=flag, is_readonly=flag, is_clearable=flag,
                 full_width=flag)

textarea.focus_in.connect(lambda: print("获得焦点"))
textarea.focus_out.connect(lambda: print("失去焦点"))
textarea.set_is_disabled(False)
textarea.set_is_invalid(True)
textarea.set_is_required(True)
textarea.set_is_readonly(False)
textarea.set_is_clearable(True)
```

### 辅助文字

`description` 默认 `""`，显示在输入框下方作为说明；`error_message` 默认 `""`，在非法态或显式给出时作为错误提示。运行期用 `set_description()` / `set_error_message()` 修改。

```python
for desc, err in (("", ""), ("反馈会帮助我们改进", ""), ("", "描述不能为空"), ("说明文字", "同时给出错误")):
    t = Textarea(label="描述", description=desc, error_message=err, is_invalid=bool(err))

textarea.set_description("请输入至少十个字")
textarea.set_error_message("描述不能为空")
```

### 右侧内容槽

`top_right_content` / `center_right_content` / `bottom_right_content` 默认 `None`，分别放在输入框右上角、垂直居中与右下角，接收控件或图标名；`on_top_right_content_click` 等参数给出点击回调；`bottom_right_offset` 默认 `(8, 8)`、`center_right_offset` 默认 `8` 控制绝对槽的偏移。运行期有对应的 `set_*_content()`、`set_on_*_content_click()` 与 `set_*_offset()` 入口。

```python
from PySide6.QtWidgets import QLabel
from hero_side_ui import Button

send = Button("Send", size="sm", color="primary")

t = Textarea(
    label="消息",
    top_right_content=QLabel("0/200"),
    center_right_content="heroicons--paper-airplane-solid",
    bottom_right_content=send,
    on_top_right_content_click=lambda: print("计数器"),
    on_center_right_content_click=lambda: print("居中图标"),
    on_bottom_right_content_click=lambda: print("发送"),
    bottom_right_offset=(10, 10),
    center_right_offset=12,
)

textarea.set_top_right_content(QLabel("计数"))
textarea.set_center_right_content(None)
textarea.set_bottom_right_content(send)
textarea.set_on_bottom_right_content_click(lambda: print("发送"))
textarea.set_bottom_right_offset(10, 10)
textarea.set_center_right_offset(8)
```

### 主题

`theme` 默认 `"auto"`，取 `auto` / `light` / `dark`；`auto` 跟随全局 `ThemeProvider`，固定主题只作用于本组件。运行期用 `set_theme()` 切换。

```python
for theme in ("auto", "light", "dark"):
    t = Textarea(label=theme, theme=theme)

textarea.set_theme("dark")
textarea.set_theme("auto")
```

### 运行期更新

文本、占位符、标签、外观档位、高度策略、状态、辅助文字、内容槽与主题都有对应运行期入口，改动后样式与几何会一起刷新。

```python
textarea.set_text("动态内容")
textarea.set_placeholder("继续输入…")
textarea.set_label("反馈内容")
textarea.set_variant("flat")
textarea.set_color("primary")
textarea.set_size("md")
textarea.set_radius("md")
textarea.set_label_placement("inside")
textarea.set_min_rows(3)
textarea.set_max_rows(8)
textarea.set_disable_autosize(False)
textarea.set_resizable(False)
textarea.set_is_disabled(False)
textarea.set_is_invalid(False)
textarea.set_is_required(False)
textarea.set_is_readonly(False)
textarea.set_is_clearable(False)
textarea.set_description("")
textarea.set_error_message("")
textarea.set_theme("auto")
```

## 状态、键盘与焦点

- 焦点与悬停由事件过滤器统一维护，点击输入框空白区域或浮动标签都会把焦点交给底层 `QTextEdit`。
- `focus_in` / `focus_out` 在输入框获得与失去焦点时发出；标签在聚焦或有内容时动画浮起，颜色随变体与语义色变化。
- `is_readonly` 时底层编辑器设为只读，内容可复制但不可编辑；`is_disabled` 时整体禁用交互。
- `is_clearable` 时右上角出现清除按钮，点击后清空文本并发出 `cleared`；清除按钮始终排在 `top_right_content` 之外，两者可共存。
- 高度变化由内容与行数策略驱动，手柄拖动会覆盖自动高度；`height_changed` 报告新高度与当前行高。

## 行为与边界

- `variant="underlined"` 静默降级为 `flat`；`resizable` 未知字符串回退到 `vertical`，`"none"` / `"false"` / `"off"` 表示关闭，另有 `v` / `h` / `all` 等简写别名。
- `min_rows` 至少为 `1`，`max_rows` 不小于 `min_rows`；`set_min_rows()` 会同步抬高 `max_rows`，`set_max_rows()` 会把过小的值夹到 `min_rows`。
- `disable_autosize=True` 或手动拖动手柄时高度不再随内容变化；`set_resizable(False)` 清除手动高度并恢复自动高度。
- `theme` 从 `auto` 切到固定主题时注销全局注册；`auto` 模式响应 `ThemeProvider` 广播并刷新样式，字体由 `FontProvider` 统一注册。
- 三个右侧槽中 `center_right_content` 与 `bottom_right_content` 为绝对定位，随输入框高度实时重摆；偏移分别由 `center_right_offset` 与 `bottom_right_offset` 决定。
- `set_*_content()` 的 `on_click` 参数不传时保留原回调；回调也可单独通过 `set_on_*_content_click()` 修改。
- 输入区默认接入平滑滚动；底层 `QTextEdit` 关闭富文本并去掉文档默认边距，可通过 `text_edit` 使用 Qt 原生 API。

## API

### 构造参数

| 参数                            | 类型                     | 默认值      | 说明                      |
| ------------------------------- | ------------------------ | ----------- | ------------------------- |
| `label`                         | `str`                    | `""`        | 标签文本                  |
| `value`                         | `str`                    | `""`        | 初始文本                  |
| `placeholder`                   | `str`                    | `""`        | 占位文本                  |
| `variant`                       | `str`                    | `"flat"`    | 变体                      |
| `color`                         | `str`                    | `"default"` | 语义色                    |
| `size`                          | `str`                    | `"md"`      | 尺寸档位                  |
| `radius`                        | `str \| None`            | `None`      | 圆角档位                  |
| `label_placement`               | `str`                    | `"inside"`  | 标签位置                  |
| `min_rows`                      | `int`                    | `3`         | 自动高度最小行数          |
| `max_rows`                      | `int`                    | `8`         | 自动高度最大行数          |
| `disable_autosize`              | `bool`                   | `False`     | 是否锁定高度              |
| `is_disabled`                   | `bool`                   | `False`     | 是否禁用                  |
| `is_invalid`                    | `bool`                   | `False`     | 是否标记非法              |
| `is_required`                   | `bool`                   | `False`     | 是否必填                  |
| `is_readonly`                   | `bool`                   | `False`     | 是否只读                  |
| `is_clearable`                  | `bool`                   | `False`     | 是否显示清除按钮          |
| `full_width`                    | `bool`                   | `True`      | 是否撑满可用宽度          |
| `resizable`                     | `bool \| str`            | `False`     | 手动拖拽轴向              |
| `description`                   | `str`                    | `""`        | 辅助说明文字              |
| `error_message`                 | `str`                    | `""`        | 错误提示文字              |
| `top_right_content`             | `QWidget \| str \| None` | `None`      | 右上角内容                |
| `center_right_content`          | `QWidget \| str \| None` | `None`      | 垂直居中内容              |
| `bottom_right_content`          | `QWidget \| str \| None` | `None`      | 右下角内容                |
| `on_top_right_content_click`    | `callable \| None`       | `None`      | 右上角内容点击回调        |
| `on_center_right_content_click` | `callable \| None`       | `None`      | 垂直居中内容点击回调      |
| `on_bottom_right_content_click` | `callable \| None`       | `None`      | 右下角内容点击回调        |
| `bottom_right_offset`           | `tuple[int, int]`        | `(8, 8)`    | 右下角槽的右、底偏移      |
| `center_right_offset`           | `int`                    | `8`         | 垂直居中槽的右侧偏移      |
| `theme`                         | `str`                    | `"auto"`    | `auto` / `light` / `dark` |
| `parent`                        | `QWidget \| None`        | `None`      | Qt 父控件                 |

前三个参数为位置参数，其余均为仅关键字参数。

### 公共方法

| 方法                                                                                                                                       | 所属类                 | 说明                     |
| ------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------- | ------------------------ |
| `text()` / `set_text(text)` / `set_value(value)` / `clear()`                                                                               | `Textarea`             | 文本读取、设置与清空     |
| `set_placeholder(s)` / `set_label(s)`                                                                                                      | `Textarea`             | 占位符与标签修改         |
| `set_variant(v)` / `set_color(c)` / `set_size(s)` / `set_radius(r)`                                                                        | `Textarea`             | 外观档位切换             |
| `set_label_placement(p)`                                                                                                                   | `Textarea`             | 标签位置切换             |
| `set_min_rows(rows)` / `set_max_rows(rows)` / `set_disable_autosize(disabled)`                                                             | `Textarea`             | 自动高度策略             |
| `set_resizable(value)`                                                                                                                     | `Textarea`             | 手动拖拽轴向切换         |
| `set_theme(theme)`                                                                                                                         | `Textarea`             | 主题切换                 |
| `set_is_disabled(v)` / `set_is_invalid(v)` / `set_is_required(v)` / `set_is_readonly(v)` / `set_is_clearable(v)`                           | `Textarea`             | 状态切换                 |
| `set_description(s)` / `set_error_message(s)`                                                                                              | `Textarea`             | 辅助与错误文字           |
| `set_top_right_content(content, on_click)` / `set_center_right_content(content, on_click)` / `set_bottom_right_content(content, on_click)` | `Textarea`             | 三个右侧内容槽           |
| `set_on_top_right_content_click(cb)` / `set_on_center_right_content_click(cb)` / `set_on_bottom_right_content_click(cb)`                   | `Textarea`             | 槽位点击回调             |
| `set_bottom_right_offset(right_px, bottom_px)` / `set_center_right_offset(right_px)`                                                       | `Textarea`             | 绝对槽偏移               |
| `eventFilter(obj, event)`                                                                                                                  | `Textarea`             | 焦点、悬停与点击事件过滤 |
| `resizeEvent(event)` / `showEvent(event)` / `reset_manual_height()`                                                                        | `_TextareaLayoutMixin` | 高度重算与绝对槽重摆     |
| `set_mode(mode)` / `set_line_color(color)`                                                                                                 | `_ResizeGrip`          | 拖拽轴向与手柄线条色     |
| `mousePressEvent(event)` / `mouseMoveEvent(event)` / `mouseReleaseEvent(event)` / `paintEvent(event)`                                      | `_ResizeGrip`          | 手柄拖拽与自绘           |

### 信号

| 信号                          | 载荷         | 触发时机                                        |
| ----------------------------- | ------------ | ----------------------------------------------- |
| `text_changed`                | `str`        | 文本内容变化时，载荷为当前文本                  |
| `cleared`                     | —            | 点击清除按钮清空时                              |
| `height_changed`              | `int`, `int` | 高度变化时，载荷为新高度与行高                  |
| `focus_in` / `focus_out`      | —            | 输入框获得或失去焦点时                          |
| `drag_started` / `drag_ended` | —            | 拖拽手柄按下与松开时（`_ResizeGrip`）           |
| `drag_delta`                  | `int`, `int` | 拖拽手柄移动时，载荷为轴向位移（`_ResizeGrip`） |

### 可选值

| 档位表            | 取值                                                                   |
| ----------------- | ---------------------------------------------------------------------- |
| `variant`         | `flat` / `faded` / `bordered`                                          |
| `color`           | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `size`            | `sm` / `md` / `lg`                                                     |
| `radius`          | `none` / `sm` / `md` / `lg` / `full` / `None`                          |
| `label_placement` | `inside` / `outside` / `outside-top` / `outside-left`                  |
| `resizable`       | `False` / `True` / `vertical` / `horizontal` / `both` / `none`         |
| `theme`           | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/textarea/demo.py`](../../examples/textarea/demo.py)：变体、颜色、尺寸、标签位置、自动高度、状态、三个内容槽与事件演示。
