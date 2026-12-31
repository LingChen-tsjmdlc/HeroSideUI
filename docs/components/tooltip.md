# Tooltip —— 工具提示

`Tooltip` 是悬停触发的轻量提示，作为无遮罩浮层支持十二种方位、语义色、箭头、显隐延迟与自动翻转；既能作为独立工具窗口，也能嵌入宿主窗口跟随触发器滚动。

## 本页内容

- [Tooltip —— 工具提示](#tooltip--工具提示)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [内容与触发器](#内容与触发器)
    - [弹出方位](#弹出方位)
    - [颜色](#颜色)
    - [尺寸圆角与阴影](#尺寸圆角与阴影)
    - [距离与箭头](#距离与箭头)
    - [显隐延迟与手动开关](#显隐延迟与手动开关)
    - [触发器反馈与禁用](#触发器反馈与禁用)
    - [动画与嵌入模式](#动画与嵌入模式)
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
from hero_side_ui import Button, Tooltip
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication
from hero_side_ui import Button, HeroSideUIProvider, Tooltip

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

button = Button("悬停我", color="primary", variant="flat")
tip = Tooltip(content="这是一条提示", placement="top", show_arrow=True)
tip.attach(button)
tip.opened.connect(lambda: print("opened"))
button.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app`、`button` 与 `tip`。示例里新建的提示需自行持有引用，避免被回收。

## 用法

### 内容与触发器

`content` 默认 `None`，可为字符串（自动包成文字标签）、任意控件或空占位；`attach(trigger)` 把任意控件设为悬停触发器。运行期用 `set_content()` 替换内容，提示正在显示时会自动刷新尺寸与位置。

```python
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

for value in (None, "纯文字提示", QLabel("自定义控件")):
    t = Tooltip(content=value)
    t.attach(button)

widget = QWidget()
layout = QVBoxLayout(widget)
layout.addWidget(QLabel("第一行"))
layout.addWidget(QLabel("第二行"))
tip.set_content(widget)
tip.set_content("当前计数：0")
```

### 弹出方位

`placement` 默认 `"top"`，取 `top` / `top-start` / `top-end` / `bottom` / `bottom-start` / `bottom-end` / `left` / `left-start` / `left-end` / `right` / `right-start` / `right-end`；空间不足时会自动翻转到可用方位。运行期用 `set_placement()` 切换。

```python
for p in ("top", "top-start", "top-end", "bottom", "bottom-start", "bottom-end",
          "left", "left-start", "left-end", "right", "right-start", "right-end"):
    t = Tooltip(content=p, placement=p, show_arrow=True)
    t.attach(button)

tip.set_placement("bottom-end")
```

### 颜色

`color` 默认 `"default"`，取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`。运行期用 `set_color()` 切换，内容文字色会一起刷新。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    t = Tooltip(content=f"{c} tooltip", color=c)
    t.attach(button)

tip.set_color("primary")
```

### 尺寸圆角与阴影

`size` 默认 `"md"`，取 `sm` / `md` / `lg`，影响内边距；`radius` 默认 `"md"`，取 `none` / `sm` / `md` / `lg` / `full`；`shadow` 默认 `"sm"`，取 `none` / `sm` / `md` / `lg`。运行期对应 `set_size()` / `set_radius()` / `set_shadow()`。

```python
for s in ("sm", "md", "lg"):
    t = Tooltip(content=f"size={s}", size=s)
    t.attach(button)
for r in ("none", "sm", "md", "lg", "full"):
    t = Tooltip(content=f"radius={r}", radius=r)
    t.attach(button)
for s in ("none", "sm", "md", "lg"):
    t = Tooltip(content=f"shadow={s}", shadow=s)
    t.attach(button)
```

### 距离与箭头

`offset` 默认 `7`，是与触发器边缘的额外距离（像素）；`show_arrow` 默认 `False`，为 `True` 时绘制指向触发器的箭头。运行期用 `set_offset()` / `set_show_arrow()` 修改。

```python
for off in (0, 3, 7, 14, 24):
    t = Tooltip(content=f"offset={off}", offset=off, show_arrow=True)
    t.attach(button)

for flag in (False, True):
    t = Tooltip(content=f"show_arrow={flag}", show_arrow=flag)
    t.attach(button)

tip.set_offset(14)
tip.set_show_arrow(False)
```

### 显隐延迟与手动开关

`open_delay` 默认 `0`、`close_delay` 默认 `150`，单位毫秒，`0` 表示立即开、立即关；也可绕过悬停调度用 `open()` / `close()` 手动开关，`is_open()` 查询状态。运行期用 `set_open_delay()` / `set_close_delay()` 修改。

```python
for od, cd in ((0, 150), (500, 150), (0, 0), (300, 500)):
    t = Tooltip(content=f"{od}/{cd}", open_delay=od, close_delay=cd)
    t.attach(button)

tip.open()
print(tip.is_open())
tip.close()
tip.set_open_delay(100)
tip.set_close_delay(300)
```

### 触发器反馈与禁用

`trigger_scale_on_open` 默认 `True`，打开时给触发器设置打开态视觉反馈；`is_disabled` 默认 `False`，禁用后不再响应悬停，且已打开的提示会立即关闭。运行期用 `set_is_disabled()` 修改。

```python
for flag in (False, True):
    t = Tooltip(content="触发器反馈", trigger_scale_on_open=flag)
    t.attach(button)
    t2 = Tooltip(content="禁用示例", is_disabled=flag)
    t2.attach(button)

tip.set_is_disabled(True)
tip.set_is_disabled(False)
```

### 动画与嵌入模式

`disable_animation` 默认 `False`，关闭显隐动画；`embedded` 默认 `False`，为 `True` 时提示作为宿主窗口的子控件而非独立工具窗口，随触发器移动与滚动自动跟随。

```python
for flag in (False, True):
    t = Tooltip(content="动画", disable_animation=flag)
    t.attach(button)
    t2 = Tooltip(content="嵌入模式", embedded=flag)
    t2.attach(button)
```

### 主题

`theme` 默认 `"auto"`，取 `auto` / `light` / `dark`；`auto` 跟随全局 `ThemeProvider`，固定主题只作用于本提示。运行期用 `set_theme()` 切换，切换后会重新刷新内容文字色。

```python
for t in ("auto", "light", "dark"):
    tip_t = Tooltip(content=t, theme=t)
    tip_t.attach(button)

tip.set_theme("dark")
tip.set_theme("auto")
```

### 运行期更新

内容、外观档位、方位、距离、延迟、箭头与主题都有对应运行期入口，改动后会刷新绘制与几何。

```python
tip.set_content("更新后的提示")
tip.set_color("secondary")
tip.set_size("lg")
tip.set_radius("md")
tip.set_shadow("md")
tip.set_placement("top")
tip.set_offset(7)
tip.set_open_delay(0)
tip.set_close_delay(150)
tip.set_show_arrow(True)
tip.set_is_disabled(False)
tip.set_theme("auto")
```

## 状态、键盘与焦点

- 提示不抢焦点，设 `NoFocus`；触发器与提示自身的进入、离开事件由事件过滤器统一调度开关。
- `opened` / `closed` 在打开态确立与关闭收尾时发出；淡出期间再次悬停可以取消关闭并重新打开。
- 触发器几何变化时，已打开的提示会跟随重定位；顶层模式还会在滚动时连接祖先链的滚动条做跟随。
- 悬停到提示本体上会停掉关闭计时器，离开后重新按 `close_delay` 调度关闭。
- `trigger_scale_on_open=True` 时通过动态属性与样式抛光给触发器提供打开态反馈。

## 行为与边界

- 构造期 `placement` 非法值回落到 `top`；`set_placement()` 遇到非法值忽略本次设置。
- `open_delay` / `close_delay` 非正数时立即打开或关闭；`is_disabled` 下不响应触发器的进入事件。
- 顶层提示可以超出窗口边缘，按触发器所在屏幕的可用区域避让。显式设置 `embedded=True` 时，提示作为子控件留在宿主窗口内。
- `set_content()` 会安全删除旧内容控件；字符串内容由组件包成文字标签，`None` 为空占位。
- `set_theme()` 从 `auto` 切到固定主题时注销全局注册；主题广播与手动切换都会显式刷新内容文字色。
- 提示通过命中穿透让鼠标事件落到下层控件；`theme="auto"` 时向 `ThemeProvider` 注册并响应亮暗广播。

## API

### 构造参数

| 参数                    | 类型                     | 默认值      | 说明                           |
| ----------------------- | ------------------------ | ----------- | ------------------------------ |
| `content`               | `str \| QWidget \| None` | `None`      | 初始内容，唯一位置参数         |
| `color`                 | `str`                    | `"default"` | 语义色                         |
| `size`                  | `str`                    | `"md"`      | 尺寸档位                       |
| `radius`                | `str`                    | `"md"`      | 圆角档位                       |
| `shadow`                | `str`                    | `"sm"`      | 阴影档位                       |
| `placement`             | `str`                    | `"top"`     | 期望弹出方位                   |
| `offset`                | `int`                    | `7`         | 与触发器边缘的额外距离（像素） |
| `open_delay`            | `int`                    | `0`         | 打开延迟（毫秒）               |
| `close_delay`           | `int`                    | `150`       | 关闭延迟（毫秒）               |
| `show_arrow`            | `bool`                   | `False`     | 是否绘制箭头                   |
| `trigger_scale_on_open` | `bool`                   | `True`      | 是否给触发器打开态视觉反馈     |
| `is_disabled`           | `bool`                   | `False`     | 是否禁用                       |
| `disable_animation`     | `bool`                   | `False`     | 是否关闭显隐动画               |
| `embedded`              | `bool`                   | `False`     | 是否作为宿主子控件             |
| `theme`                 | `str`                    | `"auto"`    | `auto` / `light` / `dark`      |
| `parent`                | `QWidget \| None`        | `None`      | Qt 父对象                      |

除 `content` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                | 所属类    | 说明                                   |
| ----------------------------------------------------------------------------------- | --------- | -------------------------------------- |
| `attach(trigger)`                                                                   | `Tooltip` | 绑定悬停触发器                         |
| `set_content(content)`                                                              | `Tooltip` | 替换内容并刷新尺寸与位置               |
| `is_open()` / `open()` / `close()`                                                  | `Tooltip` | 打开态查询与手动开关                   |
| `set_color(c)` / `set_size(s)` / `set_radius(r)` / `set_shadow(s)`                  | `Tooltip` | 外观档位切换                           |
| `set_placement(p)` / `set_offset(offset)` / `set_show_arrow(enabled)`               | `Tooltip` | 方位、距离与箭头                       |
| `set_open_delay(delay)` / `set_close_delay(delay)`                                  | `Tooltip` | 显隐延迟                               |
| `set_theme(theme)` / `set_is_disabled(disabled)`                                    | `Tooltip` | 主题与禁用状态                         |
| `showEvent(event)` / `hideEvent(event)` | `Tooltip` | 原生外框处理与状态清理                         |
| `eventFilter(obj, event)`                                                           | `Tooltip` | 触发器与自身的进入、离开、几何事件调度 |
| `paintEvent(event)`                                                                 | `Tooltip` | 阴影、主体与箭头自绘                   |

### 信号

| 信号     | 载荷 | 触发时机     |
| -------- | ---- | ------------ |
| `opened` | —    | 打开态确立时 |
| `closed` | —    | 关闭收尾时   |

### 可选值

| 档位表      | 取值                                                                                                                                                    |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `color`     | `default` / `primary` / `secondary` / `success` / `warning` / `danger`                                                                                  |
| `size`      | `sm` / `md` / `lg`                                                                                                                                      |
| `radius`    | `none` / `sm` / `md` / `lg` / `full`                                                                                                                    |
| `shadow`    | `none` / `sm` / `md` / `lg`                                                                                                                             |
| `placement` | `top` / `top-start` / `top-end` / `bottom` / `bottom-start` / `bottom-end` / `left` / `left-start` / `left-end` / `right` / `right-start` / `right-end` |
| `theme`     | `auto` / `light` / `dark`                                                                                                                               |

## 运行示例

- [`examples/tooltip/demo.py`](../../examples/tooltip/demo.py)：十二种方位、颜色、距离、延迟、箭头、尺寸圆角与自定义控件内容。
