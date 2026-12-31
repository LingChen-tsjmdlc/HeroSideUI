# ScreenColorPicker —— 屏幕取色器

`ScreenColorPicker` 从真实桌面选择像素颜色：按显示器捕获桌面并显示采样浮标，移动光标时实时预览，确认后汇报色值；可选即时读取光标下像素与确认时复制到剪贴板。

## 本页内容

- [ScreenColorPicker —— 屏幕取色器](#screencolorpicker--屏幕取色器)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [初始色与当前值](#初始色与当前值)
    - [触发按钮与文字](#触发按钮与文字)
    - [取色会话](#取色会话)
    - [静态画面与即时取色](#静态画面与即时取色)
    - [色值格式与剪贴板](#色值格式与剪贴板)
    - [禁用与主题](#禁用与主题)
    - [信号与失败处理](#信号与失败处理)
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

使用前先创建 `QApplication`，全局主题由 `HeroSideUIProvider` 提供；取色依赖 `QScreen.grabWindow()`，平台权限可能影响能否取得屏幕图像。

```python
from hero_side_ui import ScreenColorPicker
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, ScreenColorPicker

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
picker = ScreenColorPicker()
picker.color_selected.connect(lambda v: print("selected:", str(v)))
layout.addWidget(picker)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 初始色与当前值

`value` 默认 `#006FEE`，接受 `QColor`、`ColorValue`、六位 HEX 或八位 ARGB；`value()` 返回最近选择颜色的副本，`set_value()` 更新当前颜色与内置预览。初始颜色无效抛 `ValueError`。

```python
from PySide6.QtGui import QColor

layout.addWidget(ScreenColorPicker("#006FEE"))
layout.addWidget(ScreenColorPicker(QColor(120, 40, 200)))
layout.addWidget(ScreenColorPicker("#80123456"))
picker.set_value("#7828C8")
print(picker.value().name())
```

### 触发按钮与文字

`text` 是触发按钮上的可选文字（默认只显示色块和滴管），`show_trigger` 默认 `True` 创建内置取色按钮；`trigger_widget()` 返回内置按钮，关闭时返回 `None`。

```python
from hero_side_ui import Button

layout.addWidget(ScreenColorPicker(text="屏幕取色"))
p = ScreenColorPicker(show_trigger=False)
btn = Button("开始取色")
btn.clicked.connect(p.start)
layout.addWidget(btn)
print(p.trigger_widget())
```

### 取色会话

`start()` 抓取桌面并进入取色会话，返回是否成功；`cancel()` 取消活动会话并释放桌面帧，`is_active()` 读取会话是否在运行。会话中会显示光标旁的色值提示，按 Esc 取消、点击确认。

```python
p = ScreenColorPicker()
p.start()
print(p.is_active())
p.cancel()
```

> 注意：同一时刻只允许一个取色会话（`_current` 是类级弱引用）；宿主隐藏时 `eventFilter()` 会取消会话。

### 静态画面与即时取色

`live` 默认 `False`，使用覆盖层出现前抓取的一帧静态桌面画面；为 `True` 时即时读取光标下的像素（透明输入层不影响采样，浮标在屏幕边缘会挪到指针另一边）。

```python
for flag in (False, True):
    layout.addWidget(ScreenColorPicker(live=flag, text=f"live={flag}"))
layout.addWidget(ScreenColorPicker(show_trigger=False, live=True, color_format="rgb"))
```

### 色值格式与剪贴板

`color_format` 默认 `hex`，决定浮标文案与复制内容；`copy` 默认 `False`，为 `True` 时确认时把色值写入剪贴板。非法格式抛 `ValueError`。

```python
for fmt in ("hex", "rgb", "hsl", "hsb", "cmyk", "lab"):
    layout.addWidget(ScreenColorPicker(color_format=fmt, text=fmt))
layout.addWidget(ScreenColorPicker(show_trigger=False, live=True,
                                  color_format="rgb", copy=True))
```

| 格式          | 浮标与复制文案                      |
| ------------- | ----------------------------------- |
| `hex`         | `#AARRGGBB` 形式的 HEX              |
| `rgb`         | `rgb(r, g, b)`                      |
| `hsl` / `hsb` | `hsl(h, s%, l%)` / `hsb(h, s%, b%)` |
| `cmyk`        | `cmyk(c%, m%, y%, k%)`              |
| `lab`         | `lab(l% a b)`                       |

### 禁用与主题

`is_disabled` 默认 `False`；`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`，运行期用 `set_theme()` 同步触发器与预览的主题。

```python
layout.addWidget(ScreenColorPicker(is_disabled=True))
for t in ("auto", "light", "dark"):
    layout.addWidget(ScreenColorPicker(theme=t))
picker.set_theme("dark")
```

### 信号与失败处理

`color_selected(object)` 每次确认时发 `ColorValue`（即使颜色相同）；`value_changed(object)` 在光标下颜色实时变化时发 `ColorValue`，取消时恢复到上次确认色；`canceled()` 在会话取消时发出，`failed(str)` 在无法取得屏幕图像时发原因。

```python
picker.color_selected.connect(lambda v: print("selected:", str(v)))
picker.value_changed.connect(lambda v: print("preview:", str(v)))
picker.canceled.connect(lambda: print("canceled"))
picker.failed.connect(lambda reason: print("failed:", reason))
picker.start()
```

> 注意：`ColorValue` 是 `str` 子类，可直接当大写 `#AARRGGBB` 字符串使用。

### 运行期更新

当前颜色、主题与会话状态都能运行期操作。

```python
picker.set_value("#17C964")
picker.set_theme("light")
picker.start()
print(picker.is_active(), picker.value())
picker.cancel()
```

## 状态、键盘与焦点

- 取色会话中 `_SamplingOverlay` 接收鼠标移动与释放：移动更新浮标，点击确认时 `confirm_at()` 会重新取样、等待可能遮住该像素的旧浮标移开；`keyPressEvent()` 处理 Esc 取消。
- `value_changed(object)` 是实时预览，取消时恢复到上次确认色；`color_selected(object)` 每次确认都发。
- `show_sample()` 更新光标旁色值提示，`hide_sample()` 在指针移出当前显示器时隐藏提示；`prepare_live()` 准备透明输入层，`covers()` 判断实时浮标是否还占据当前采样位置。
- `theme="auto"` 时跟随 `ThemeProvider`，全局亮暗切换会同步触发器与预览配色。
- `canceled()` 在活动会话被取消时发出；`failed(str)` 汇报无法取得屏幕图像的原因。

## 行为与边界

- 初始颜色或 `color_format` 非法抛 `ValueError`；格式大小写不敏感。
- 桌面帧按显示器捕获（`_capture_desktop()` / `_live_screens()`），在覆盖层出现前读取真实桌面；Cocoa 的局部抓取接口接收虚拟桌面全局坐标。
- Windows 上会把仅用于接收点击的遮罩从桌面抓取中排除；macOS 上按显示器逻辑坐标采样对应物理像素。
- `live=False` 用一帧静态画面，`live=True` 即时读取光标下像素；透明输入层与浮标都不影响采样颜色。
- 同一时刻只允许一个会话；宿主隐藏时会话自动取消并释放桌面帧。
- `show_trigger=False` 时 `trigger_widget()` 返回 `None`，需用 `start()` 由外部按钮启动。

## API

### 构造参数

| 参数           | 类型              | 默认值      | 说明                                                |
| -------------- | ----------------- | ----------- | --------------------------------------------------- |
| `value`        | `QColor \| str`   | `"#006FEE"` | 初始 `QColor` / `ColorValue` / 六位 HEX / 八位 ARGB |
| `text`         | `str`             | `""`        | 触发按钮可选文字                                    |
| `show_trigger` | `bool`            | `True`      | 是否创建内置取色按钮                                |
| `live`         | `bool`            | `False`     | 即时读取光标下像素，`False` 用一帧静态画面          |
| `color_format` | `str`             | `"hex"`     | `hex` / `rgb` / `hsl` / `hsb` / `cmyk` / `lab`      |
| `copy`         | `bool`            | `False`     | 确认时把色值写入剪贴板                              |
| `is_disabled`  | `bool`            | `False`     | 初始禁用                                            |
| `theme`        | `str`             | `"auto"`    | `auto` / `light` / `dark`                           |
| `parent`       | `QWidget \| None` | `None`      | Qt 父组件                                           |

除 `value` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                                 | 所属类              | 说明                       |
| ---------------------------------------------------------------------------------------------------- | ------------------- | -------------------------- |
| `start()` / `cancel()` / `is_active()`                                                               | `ScreenColorPicker` | 会话开关与状态             |
| `value()` / `set_value(value)` / `set_theme(theme)`                                                  | `ScreenColorPicker` | 当前色与主题               |
| `trigger_widget()`                                                                                   | `ScreenColorPicker` | 返回内置取色按钮或 `None`  |
| `eventFilter(watched, event)` / `hideEvent(event)`                                                   | `ScreenColorPicker` | 宿主隐藏时取消会话         |
| `color_at(point)`                                                                                    | `_DesktopFrame`     | 按局部逻辑坐标采样物理像素 |
| `set_sample(position, color, label)` / `covers(position)` / `showEvent(event)` / `paintEvent(event)` | `_SampleTip`        | 色值浮标                   |
| `prepare_live()` / `show_sample(position)` / `hide_sample()` / `confirm_at(position)`                | `_SamplingOverlay`  | 透明输入层与采样           |
| `mouseMoveEvent(event)` / `leaveEvent(event)` / `mouseReleaseEvent(event)` / `keyPressEvent(event)`  | `_SamplingOverlay`  | 鼠标与键盘交互             |

### 信号

| 信号               | 载荷                     | 触发时机                                 |
| ------------------ | ------------------------ | ---------------------------------------- |
| `color_selected`   | `object`（`ColorValue`） | 每次确认，即使颜色相同                   |
| `value_changed`    | `object`（`ColorValue`） | 光标下颜色实时变化，取消时恢复上次确认色 |
| `canceled`         | —                        | 活动取色会话被取消                       |
| `failed`           | `str`                    | 无法取得屏幕图像时发原因                 |
| `chosen`           | `QColor`                 | 采样层确认颜色                           |
| `sampled`          | `QColor`                 | 采样层取到新颜色                         |
| `cursor_requested` | —                        | 采样层请求光标样式                       |

### 可选值

| 档位表           | 取值                                           |
| ---------------- | ---------------------------------------------- |
| `_COLOR_FORMATS` | `hex` / `rgb` / `hsl` / `hsb` / `cmyk` / `lab` |
| `theme`          | `auto` / `light` / `dark`                      |
| `ColorValue`     | `str` 子类，可直接用作大写 `#AARRGGBB`         |

## 运行示例

- [`examples/color_picker/demo.py`](../../examples/color_picker/demo.py)：标准色板、颜色选择器与屏幕取色器并排对比，含静态取色与实时 RGB 取色并复制。
