# Dialog —— 对话框

`Dialog` 是基于 `Window` 的模态对话框，提供标题栏、图标、小标题、正文、按钮区与结果码；支持一行调用的 `alert` / `confirm` / `choose`，以及九宫格位置、遮罩、模态方式、置顶策略和自定义内容。

## 本页内容

- [Dialog —— 对话框](#dialog--对话框)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [标题、小标题与正文](#标题小标题与正文)
    - [图标与语义色](#图标与语义色)
    - [图标尺寸与文字可选中](#图标尺寸与文字可选中)
    - [按钮区](#按钮区)
    - [按钮对齐与顺序](#按钮对齐与顺序)
    - [结果码与结果数据](#结果码与结果数据)
    - [一行调用](#一行调用)
    - [自定义内容](#自定义内容)
    - [宽度与高度](#宽度与高度)
    - [尺寸约束与可缩放](#尺寸约束与可缩放)
    - [九宫格位置与偏移](#九宫格位置与偏移)
    - [模态方式](#模态方式)
    - [遮罩](#遮罩)
    - [置顶策略](#置顶策略)
    - [Esc 与标题栏按钮](#esc-与标题栏按钮)
    - [窗口外观与主题](#窗口外观与主题)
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

使用前先创建 `QApplication`，全局主题由 `HeroSideUIProvider` 提供。

```python
from hero_side_ui import Dialog
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication
from hero_side_ui import Dialog, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

dlg = Dialog(title="删除确认", heading="此操作不可撤销",
             message="确定要删除这个文件吗？", icon="danger")
dlg.finished.connect(lambda code: print("result:", code))
code = dlg.exec()
print(code)
```

创建后不显示，用 `exec()` 阻塞打开或用 `open()` 非阻塞打开；以下示例沿用 `app` 与导入名。

## 用法

### 标题、小标题与正文

`title` 是标题栏文字，`heading` 是正文区小标题（次要色），`message` 是正文；`heading` 与 `message` 都没有时内容区为空，可用 `set_body()` 自定义。运行期用 `set_title()` / `set_heading()` / `set_message()` 更新。

```python
dlg = Dialog(title="标题", heading="小标题", message="正文内容")
dlg.set_heading("新的小标题")
dlg.set_message("新的正文")
dlg.set_title("新的标题栏")
dlg.open()
```

### 图标与语义色

`icon` 默认 `info`，可取预设 `info` / `success` / `warning` / `danger` / `question`、内置图标名或自定义 `QWidget`，也可传 `None` 去掉图标；`color` 默认 `None`（跟随图标预设色），显式指定时决定图标与主按钮语义色。

```python
for name in ("info", "success", "warning", "danger", "question", None):
    Dialog(title=str(name), message="示例正文", icon=name).open()
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    Dialog(title=c, message="示例正文", icon="info", color=c).open()
```

| 预设图标   | 默认语义色 |
| ---------- | ---------- |
| `info`     | `primary`  |
| `success`  | `success`  |
| `warning`  | `warning`  |
| `danger`   | `danger`   |
| `question` | `primary`  |

### 图标尺寸与文字可选中

`icon_size` 默认取 `DIALOG_SPEC["icon_size"]`，`message_selectable` 默认 `True` 允许正文选中复制；运行期用 `set_icon_size()` / `set_message_selectable()` 修改。

```python
for size in (24, 32, 48):
    Dialog(title="图标尺寸", message="正文", icon="info", icon_size=size).open()
for flag in (True, False):
    Dialog(title="选中", message="正文", message_selectable=flag).open()
```

### 按钮区

`set_footer(buttons)` 用一组按钮规格替换整个按钮区，`add_button(button, role, data)` 追加按钮；按钮可以是文字或 `QAbstractButton`，`role` 决定默认 Enter 行为，`data` 是随按钮携带的结果数据。`buttons()` 返回按钮列表，`set_default_button()` 指定 Enter 触发的按钮。

```python
from PySide6.QtWidgets import QPushButton

dlg = Dialog(title="选择", message="请选择")
dlg.set_footer(["取消", "确定"])
dlg.add_button("跳过", role="none", data=-1)
dlg.add_button(QPushButton("自定义"))
dlg.set_default_button(dlg.buttons()[-1])
dlg.open()
```

### 按钮对齐与顺序

`footer_align` 取 `start` / `center` / `end` / `stretch`，默认 `end`；`button_order` 取 `auto` / `ok_first` / `cancel_first`，默认 `auto`。运行期用 `set_footer_align()` / `set_button_order()` 修改。

```python
for a in ("start", "center", "end", "stretch"):
    Dialog(title=a, message="正文", footer_align=a).open()
for o in ("auto", "ok_first", "cancel_first"):
    Dialog(title=o, message="正文", button_order=o).open()
```

### 结果码与结果数据

`Dialog.Accepted` 是 1、`Dialog.Rejected` 是 0；`result()` 返回结果码，`result_data()` 返回任意结果数据（每次打开重置），`set_result_data()` 写入，`set_result_data_provider()` 设置关闭时才取值的函数。`accept()` / `reject()` / `done(code, data)` 以指定结果码关闭。

```python
from hero_side_ui import Input

field = Input(label="新名称")
dlg = Dialog(title="重命名", message="输入新名称")
dlg.set_footer(["取消", "确定"])
dlg.set_result_data_provider(lambda: field.text())
dlg.finished.connect(lambda code: print(dlg.result(), dlg.result_data()))
dlg.open()
```

### 一行调用

`alert()` 只有「确定」并阻塞到关闭，`confirm()` 返回布尔值，`choose()` 用自定义按钮返回整数结果码；三个方法都接受 `parent` / `title` / `message` / `heading` / `icon` / `color` / `width` / `placement` / `backdrop` / `stay_on_top` / `theme` 等参数。

```python
Dialog.alert(message="保存成功", icon="success")
ok = Dialog.confirm(title="删除确认", message="确定删除？", icon="danger", color="danger")
print(ok)
code = Dialog.choose(title="选择", message="如何处理？",
                     buttons=[("取消", 0), ("跳过", -1), ("确定", 1)])
print(code)
```

### 自定义内容

`set_body(widget)` 用自己的控件替换内置内容区，旧控件由对话框销毁；`body_widget()` 返回当前内容控件。

```python
from PySide6.QtWidgets import QLabel

dlg = Dialog(title="自定义")
dlg.set_body(QLabel("任意 Qt 控件"))
print(dlg.body_widget())
dlg.open()
```

### 宽度与高度

`width` 默认 `DIALOG_SPEC["default_width"]`；`height` 默认 `None`（高度随内容走），传数值则固定高度。运行期用 `set_height()` 固定或恢复自动高度。

```python
for w in (320, 420, 560):
    Dialog(title=f"width={w}", message="正文", width=w).open()
for h in (None, 240):
    Dialog(title=f"height={h}", message="正文", height=h).open()
```

### 尺寸约束与可缩放

`min_width` / `min_height` / `max_width` / `max_height` 约束尺寸，`resizable` 默认 `False`；未传 `max_height` 时自动高度上限是屏幕可用高度乘 `DIALOG_SPEC["max_height_ratio"]`。

```python
Dialog(title="约束", message="正文",
       min_width=300, max_width=600, min_height=160, max_height=480).open()
Dialog(title="可缩放", message="正文", resizable=True).open()
```

### 九宫格位置与偏移

`placement` 默认 `center`，共九档位置；`placement_offset` 默认 `(0, 0)`，在位置上再偏移 `(dx, dy)`。运行期用 `set_placement()` / `set_placement_offset()` 修改，已显示时立即重新定位。

```python
for p in ("top-left", "top", "top-right", "left", "center",
          "right", "bottom-left", "bottom", "bottom-right"):
    Dialog(title=p, message="正文", placement=p,
           placement_offset=(10, 10)).open()
```

### 模态方式

`modality` 取 `window` / `application` / `none`，默认 `window`；运行期用 `set_modality()` / `modality()` 修改与读取，已显示时会重新显示一次让它生效。

```python
for m in ("window", "application", "none"):
    Dialog(title=m, message="正文", modality=m).open()
```

### 遮罩

`backdrop` 取 `none` / `dim` / `blur`，默认 `none`；对父窗口做变暗或模糊处理，已显示时立即切换。运行期用 `set_backdrop()` / `backdrop()`。

```python
for b in ("none", "dim", "blur"):
    Dialog(title=b, message="正文", backdrop=b).open()
```

### 置顶策略

`stay_on_top` 取 `none` / `parent` / `system`，默认 `system`；运行期用 `set_stay_on_top()` / `stay_on_top()`，已显示时会重新显示一次让它生效。

```python
for s in ("none", "parent", "system"):
    Dialog(title=s, message="正文", stay_on_top=s).open()
```

### Esc 与标题栏按钮

`dismiss_on_escape` 默认 `False`，开启后 Esc 等于取消；`show_minimize` / `show_maximize` 默认 `False`，`show_close` 默认 `True`。标题栏关闭按钮与 `close()` 都视为取消（结果码 0）。

```python
for flag in (False, True):
    Dialog(title="Esc", message="正文", dismiss_on_escape=flag).open()
Dialog(title="无关闭按钮", message="正文", show_close=False,
       show_minimize=True, show_maximize=True).open()
```

### 窗口外观与主题

`system` 是窗口外观系统（`auto` / `windows` / `mac` / `linux`），`radius` 默认 `system`（可用档位或数值），`title_bar_height` 默认 `None`；`theme` 取 `auto` / `light` / `dark`，默认 `auto`。

```python
for s in ("auto", "windows", "mac", "linux"):
    Dialog(title=s, message="正文", system=s).open()
for r in ("system", "none", "lg", 16):
    Dialog(title=str(r), message="正文", radius=r).open()
for t in ("auto", "light", "dark"):
    Dialog(title=t, message="正文", theme=t).open()
```

### 运行期更新

文案、图标、按钮、位置、模态、遮罩、置顶与主题都能运行期修改。

```python
dlg = Dialog(title="初始", message="正文")
dlg.set_title("更新")
dlg.set_heading("小标题")
dlg.set_message("新正文")
dlg.set_icon("question")
dlg.set_color("primary")
dlg.set_icon_size(40)
dlg.set_message_selectable(False)
dlg.set_footer(["取消", "确定"])
dlg.set_footer_align("center")
dlg.set_button_order("ok_first")
dlg.set_height(None)
dlg.set_placement("top")
dlg.set_placement_offset((0, 20))
dlg.set_modality("window")
dlg.set_backdrop("dim")
dlg.set_stay_on_top("parent")
dlg.set_dismiss_on_escape(True)
dlg.set_theme("dark")
```

## 状态、键盘与焦点

- `finished(int)` 每次关闭都发结果码；结果码为 1 时发 `accepted()`，为 0 时发 `rejected()`；`activated(int, object)` 携带结果码与数据。
- `keyPressEvent()` 在 `dismiss_on_escape=True` 时把 Esc 当作取消，Enter 触发默认按钮：显式指定且仍在按钮区内的优先，否则取第一个 reject 角色的按钮。
- `closeEvent()` 把标题栏关闭按钮与 `close()` 视为取消；`hideEvent()` 中被代码 `hide()` 也视为取消，系统最小化等自发隐藏不算。
- 点击被模态挡住的主窗口会闪烁对话框并响提示音，是系统自带行为。
- `theme="auto"` 时跟随 `ThemeProvider`，全局亮暗切换会同步窗口底色、正文与按钮区。

## 行为与边界

- 构造后不显示，必须调用 `exec()`（阻塞）或 `open()`（非阻塞，结果靠信号拿）。
- `heading` 与 `message` 都没有则内容区为空；`set_body()` 替换内容时旧控件由对话框销毁，`set_footer()` 替换按钮时旧按钮同样销毁。
- 高度默认随内容走，未传 `max_height` 时上限为屏幕可用高度乘 `DIALOG_SPEC["max_height_ratio"]`；`set_height(None)` 恢复自动高度。
- 位置按九宫格贴父窗口；`placement_offset` 是在该位置上的额外偏移。
- `modality` / `stay_on_top` 在已显示时修改会重新显示一次让设置生效；`backdrop` 已显示时立即切换。
- `set_result_data()` 写入的数据在关闭时可能被 `done()` 或按钮携带的 `data` 覆盖；`set_result_data_provider()` 的函数在关闭那一刻取值。
- 按钮规格写法有误时 `set_items()` 会抛错且不改动现有按钮。

## API

### 构造参数

| 参数                              | 类型                     | 默认值                         | 说明                                        |
| --------------------------------- | ------------------------ | ------------------------------ | ------------------------------------------- |
| `title`                           | `str`                    | `""`                           | 标题栏文字                                  |
| `heading`                         | `str \| None`            | `None`                         | 正文区小标题                                |
| `message`                         | `str \| None`            | `None`                         | 正文文案                                    |
| `icon`                            | `str \| QWidget \| None` | `"info"`                       | 预设图标 / 内置图标名 / 自定义控件 / `None` |
| `color`                           | `str \| None`            | `None`                         | 图标与主按钮语义色，`None` 跟随图标         |
| `icon_size`                       | `int`                    | `DIALOG_SPEC["icon_size"]`     | 图标边长                                    |
| `message_selectable`              | `bool`                   | `True`                         | 正文是否可选中复制                          |
| `width`                           | `int`                    | `DIALOG_SPEC["default_width"]` | 窗口宽度                                    |
| `height`                          | `int \| None`            | `None`                         | 固定高度，`None` 随内容                     |
| `min_width` / `min_height`        | `int \| None`            | `None`                         | 最小尺寸                                    |
| `max_width` / `max_height`        | `int \| None`            | `None`                         | 最大尺寸                                    |
| `resizable`                       | `bool`                   | `False`                        | 是否可缩放                                  |
| `placement`                       | `str`                    | `"center"`                     | 九宫格位置                                  |
| `placement_offset`                | `tuple[int, int]`        | `(0, 0)`                       | 位置额外偏移                                |
| `modality`                        | `str`                    | `"window"`                     | `window` / `application` / `none`           |
| `backdrop`                        | `str`                    | `"none"`                       | `none` / `dim` / `blur`                     |
| `stay_on_top`                     | `str`                    | `"system"`                     | `none` / `parent` / `system`                |
| `footer_align`                    | `str`                    | `"end"`                        | `start` / `center` / `end` / `stretch`      |
| `button_order`                    | `str`                    | `"auto"`                       | `auto` / `ok_first` / `cancel_first`        |
| `dismiss_on_escape`               | `bool`                   | `False`                        | Esc 是否等于取消                            |
| `show_minimize` / `show_maximize` | `bool`                   | `False`                        | 标题栏最小化 / 最大化按钮                   |
| `show_close`                      | `bool`                   | `True`                         | 标题栏关闭按钮                              |
| `system`                          | `str \| None`            | `None`                         | 窗口外观系统                                |
| `radius`                          | `str \| float \| None`   | `"system"`                     | 圆角档位或数值                              |
| `title_bar_height`                | `int \| None`            | `None`                         | 标题栏高度                                  |
| `theme`                           | `str`                    | `"auto"`                       | `auto` / `light` / `dark`                   |
| `parent`                          | `QWidget \| None`        | `None`                         | Qt 父对象                                   |

全部为仅关键字参数。

### 公共方法

| 方法                                                                                                                           | 所属类    | 说明               |
| ------------------------------------------------------------------------------------------------------------------------------ | --------- | ------------------ |
| `exec()` / `open()` / `accept()` / `reject()` / `done(code, data)`                                                             | `Dialog`  | 打开与结果码控制   |
| `result()` / `result_data()` / `set_result_data(data)` / `set_result_data_provider(provider)`                                  | `Dialog`  | 结果与结果数据     |
| `set_title(title)` / `set_heading(text)` / `set_message(text)` / `set_icon(icon)` / `icon()` / `set_color(color)` / `color()`  | `Dialog`  | 文案与图标         |
| `set_icon_size(size)` / `set_message_selectable(value)`                                                                        | `Dialog`  | 图标尺寸与文字选中 |
| `set_body(widget)` / `body_widget()`                                                                                           | `Dialog`  | 自定义内容区       |
| `set_footer(buttons)` / `add_button(button, role, data)` / `buttons()` / `set_default_button(button)`                          | `Dialog`  | 按钮区装配         |
| `set_footer_align(align)` / `set_button_order(order)`                                                                          | `Dialog`  | 按钮对齐与顺序     |
| `set_height(height)`                                                                                                           | `Dialog`  | 固定或恢复自动高度 |
| `set_placement(placement)` / `placement()` / `set_placement_offset(offset)`                                                    | `Dialog`  | 位置与偏移         |
| `set_modality(modality)` / `modality()` / `set_backdrop(backdrop)` / `backdrop()` / `set_stay_on_top(value)` / `stay_on_top()` | `Dialog`  | 模态、遮罩与置顶   |
| `set_dismiss_on_escape(value)` / `dismiss_on_escape()`                                                                         | `Dialog`  | Esc 策略           |
| `set_theme(theme)`                                                                                                             | `Dialog`  | 主题切换           |
| `current_bg_color()`                                                                                                           | `Dialog`  | 窗口底色           |
| `alert(...)` / `confirm(...)` / `choose(...)`                                                                                  | `Dialog`  | 一行调用的阻塞弹窗 |
| `setVisible(visible)` / `moveEvent(event)` / `closeEvent(event)` / `hideEvent(event)` / `keyPressEvent(event)`                 | `Dialog`  | 显示与事件语义     |
| `height_for_width(width)` / `is_empty()` / `set_selectable(value)`                                                             | `_Body`   | 内容区尺寸与状态   |
| `set_items(items)` / `add_item(button, role, data)` / `configure(...)` / `default_button(explicit)`                            | `_Footer` | 按钮区底层接口     |
| `show(host, kind)` / `fade_out()` / `clear()`                                                                                  | `_Shade`  | 遮罩生命周期       |

### 信号

| 信号        | 载荷            | 触发时机                   |
| ----------- | --------------- | -------------------------- |
| `finished`  | `int`           | 每次关闭都发结果码         |
| `accepted`  | —               | 结果码为 1                 |
| `rejected`  | —               | 结果码为 0                 |
| `activated` | `int`, `object` | 按钮激活，携带结果码与数据 |

### 可选值

| 档位表                       | 取值                                                                                                       |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------- |
| `VALID_DIALOG_ICONS`         | `info` / `success` / `warning` / `danger` / `question`                                                     |
| `VALID_DIALOG_COLORS`        | `default` / `primary` / `secondary` / `success` / `warning` / `danger`                                     |
| `VALID_DIALOG_PLACEMENTS`    | `top-left` / `top` / `top-right` / `left` / `center` / `right` / `bottom-left` / `bottom` / `bottom-right` |
| `VALID_DIALOG_MODALITIES`    | `window` / `application` / `none`                                                                          |
| `VALID_DIALOG_BACKDROPS`     | `none` / `dim` / `blur`                                                                                    |
| `VALID_DIALOG_STAY_ON_TOP`   | `none` / `parent` / `system`                                                                               |
| `VALID_DIALOG_FOOTER_ALIGNS` | `start` / `center` / `end` / `stretch`                                                                     |
| `VALID_DIALOG_BUTTON_ORDERS` | `auto` / `ok_first` / `cancel_first`                                                                       |
| `system`                     | `auto` / `windows` / `mac` / `linux`                                                                       |
| 结果码                       | `Dialog.Rejected` = 0，`Dialog.Accepted` = 1，可用 `done()` 自定义整数                                     |

## 运行示例

- [`examples/dialog/demo.py`](../../examples/dialog/demo.py)：一行调用、图标、结果码与结果数据、九宫格位置、遮罩、模态与置顶、自动高度与按钮配置。
