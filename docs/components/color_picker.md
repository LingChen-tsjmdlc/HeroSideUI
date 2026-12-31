# ColorPicker —— 颜色选择器

`ColorPicker` 通过色域、滑块或颜色通道精确编辑颜色，编辑面板可以是独立窗口或弹层；`ColorValue` 是信号载荷类型，可直接当作大写 `#AARRGGBB` 字符串使用。

## 本页内容

- [ColorPicker —— 颜色选择器](#colorpicker--颜色选择器)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [值与草稿](#值与草稿)
    - [触发按钮与标题](#触发按钮与标题)
    - [面板容器与位置](#面板容器与位置)
    - [透明度](#透明度)
    - [专业模式](#专业模式)
    - [颜色模型](#颜色模型)
    - [十六进制格式](#十六进制格式)
    - [滑轨厚度](#滑轨厚度)
    - [禁用与动画](#禁用与动画)
    - [主题](#主题)
    - [手动开关与运行期更新](#手动开关与运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值与相关类型](#可选值与相关类型)
  - [运行示例](#运行示例)

## 安装与导入

`ColorValue` 是 `str` 子类，由组件包一并导出，信号里可直接当字符串用。

```python
from hero_side_ui import ColorPicker, ColorValue
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import ColorPicker, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

picker = ColorPicker("#006FEE")
picker.value_changed.connect(lambda v: print("preview:", str(v)))
picker.color_selected.connect(lambda v: print("selected:", str(v)))
layout.addWidget(picker)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 值与草稿

`value` 接受 `QColor`、`ColorValue`、六位 HEX 或八位 ARGB，默认 `#006FEE`；`value()` 返回已提交颜色的副本，`set_value()` 更新提交色并以新颜色重建当前草稿。

```python
from PySide6.QtGui import QColor

layout.addWidget(ColorPicker("#006FEE"))
layout.addWidget(ColorPicker(QColor(120, 40, 200)))
layout.addWidget(ColorPicker("#80123456"))
p = ColorPicker()
p.set_value("#7828C8")
print(p.value().name())
```

### 触发按钮与标题

`text` 是触发按钮的可选文字（默认只显示色块和箭头），`title` 是编辑面板及独立窗口的标题；`show_trigger` 默认 `True` 创建内置触发按钮，`trigger_widget()` 返回它，关闭时返回 `None`。

```python
from hero_side_ui import Button

layout.addWidget(ColorPicker(text="选择颜色", title="自定义颜色"))
p = ColorPicker(show_trigger=False)
btn = Button("打开选择器")
btn.clicked.connect(lambda: p.open(btn))
layout.addWidget(btn)
print(p.trigger_widget())
```

### 面板容器与位置

`presentation` 取 `window` / `popover`，默认 `window`；`placement` 是弹层首选方向，默认 `bottom-start`，非法 `presentation` 抛 `ValueError`。

```python
for mode in ("window", "popover"):
    layout.addWidget(ColorPicker(text=mode, presentation=mode))
layout.addWidget(ColorPicker(presentation="popover", placement="top-start"))
```

### 透明度

`show_alpha` 默认 `False`，为 `True` 时允许编辑透明度并显示 Alpha 滑轨。

```python
layout.addWidget(ColorPicker(show_alpha=False))
layout.addWidget(ColorPicker(show_alpha=True))
```

### 专业模式

`professional` 默认 `False`，为 `True` 时初始显示专业通道与色域切换；`show_mode_switch` 默认 `True` 控制开关本身是否显示；运行期用 `set_professional()` 切换并保留草稿。

```python
layout.addWidget(ColorPicker(professional=True))
layout.addWidget(ColorPicker(professional=False))
layout.addWidget(ColorPicker(professional=True, show_mode_switch=False))
p = ColorPicker()
p.set_professional(True)
```

### 颜色模型

`color_models` 是专业模式可用模型及显示顺序，默认 `COLOR_MODELS`（`hsb` / `hsl` / `lab` / `cmyk`）；非法模型抛 `ValueError`。

```python
layout.addWidget(ColorPicker(professional=True, color_models=("hsb", "hsl")))
layout.addWidget(ColorPicker(professional=True, color_models=("hsb", "hsl", "lab", "cmyk")))
```

### 十六进制格式

`hex_format` 取 `rgb` / `rgba` / `argb`，默认 `rgb`；非法值抛 `ValueError`。也接受 `rrggbb` / `rrggbbaa` / `aarrggbb` 别名。

```python
for fmt in ("rgb", "rgba", "argb"):
    layout.addWidget(ColorPicker(hex_format=fmt))
```

### 滑轨厚度

`slider_track_thickness` 默认 14，控制明度与透明度滑轨的逻辑像素厚度，须为正整数。

```python
for t in (8, 14, 20):
    layout.addWidget(ColorPicker(slider_track_thickness=t))
```

### 禁用与动画

`is_disabled` 默认 `False`；`disable_animation` 关闭组件的开关动画。

```python
layout.addWidget(ColorPicker(is_disabled=True))
layout.addWidget(ColorPicker(disable_animation=True))
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；运行期用 `set_theme()` 切换并同步各子控件主题。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(ColorPicker(theme=t))
```

### 手动开关与运行期更新

`is_open()` 返回是否正在编辑草稿，`open(near)` 打开选择器，`close()` 结束编辑；`set_value()` 与 `set_professional()` 可运行期修改。

```python
p = ColorPicker()
p.set_value("#18A860")
p.set_professional(True)
p.set_theme("dark")
print(p.is_open())
p.open(p.trigger_widget())
p.close()
```

## 状态、键盘与焦点

- 打开编辑面板发 `opened()`，关闭发 `closed()`；`eventFilter()` 在弹层锚点或独立窗口的宿主隐藏时结束编辑。
- `value_changed(object)` 是当前颜色实时变化时的 `ColorValue`，`preview_changed(QColor)` 是草稿变化；取消时两者恢复到提交色。
- `color_selected(object)` 在每次确认时发出 `ColorValue`，即使与上次确认色相同。
- 色域 `ColorPlane` 支持鼠标拖动与键盘调整，`focus_plane()` 把键盘焦点移到取色区域；`moved(float, float)` 是取色点移动信号。
- 编辑面板有 `accepted()` / `rejected()` 确认与取消信号；`_PickerPopover.closing()` 覆盖点击外部等关闭路径，`_PickerWindow.hidden()` 覆盖窗口隐藏。

## 行为与边界

- `presentation` 非法值、`hex_format` 非法值、`color_models` 含非法模型、初始颜色无效、`slider_track_thickness < 1` 均抛 `ValueError`。
- `set_value()` 更新已提交颜色并重建当前草稿；`value()` 返回提交色的副本而不是草稿。
- 编辑面板按内容缩放，小屏幕只滚动中间内容；独立窗口复用 `Window` 的标题栏。
- `show_mode_switch=False` 时即使 `professional` 开启也不显示模式开关；`set_professional()` 切换通道显示时保留草稿。
- `ColorValue` 是 `str` 子类，可直接用作大写 `#AARRGGBB` 字符串；`HEX_FORMATS` 与 `COLOR_MODELS` 定义在共享颜色模块。
- `show_trigger=False` 时 `trigger_widget()` 返回 `None`，需用 `open(near)` 指定锚点。

## API

### 构造参数

| 参数                     | 类型              | 默认值           | 说明                                                |
| ------------------------ | ----------------- | ---------------- | --------------------------------------------------- |
| `value`                  | `QColor \| str`   | `"#006FEE"`      | 初始 `QColor` / `ColorValue` / 六位 HEX / 八位 ARGB |
| `text`                   | `str`             | `""`             | 触发按钮的可选文字                                  |
| `title`                  | `str`             | `"自定义颜色"`   | 编辑面板及独立窗口标题                              |
| `show_trigger`           | `bool`            | `True`           | 是否创建内置触发按钮                                |
| `presentation`           | `str`             | `"window"`       | `window` / `popover`，非法抛 `ValueError`           |
| `placement`              | `str`             | `"bottom-start"` | 弹层首选方向                                        |
| `show_alpha`             | `bool`            | `False`          | 是否允许编辑透明度                                  |
| `professional`           | `bool`            | `False`          | 初始显示专业通道与色域切换                          |
| `show_mode_switch`       | `bool`            | `True`           | 是否显示专业模式开关                                |
| `color_models`           | `Iterable[str]`   | `COLOR_MODELS`   | 专业模式可用模型及顺序                              |
| `hex_format`             | `str`             | `"rgb"`          | `rgb` / `rgba` / `argb`，非法抛 `ValueError`        |
| `slider_track_thickness` | `int`             | `14`             | 明度与透明度滑轨厚度，须为正                        |
| `is_disabled`            | `bool`            | `False`          | 初始禁用                                            |
| `disable_animation`      | `bool`            | `False`          | 关闭开关动画                                        |
| `theme`                  | `str`             | `"auto"`         | `auto` / `light` / `dark`                           |
| `parent`                 | `QWidget \| None` | `None`           | Qt 父组件                                           |

除 `value` 外均为仅关键字参数。

### 公共方法

| 方法                                                                           | 所属类                     | 说明                           |
| ------------------------------------------------------------------------------ | -------------------------- | ------------------------------ |
| `value()`                                                                      | `ColorPicker`              | 返回已提交颜色的副本           |
| `set_value(value)`                                                             | `ColorPicker`              | 更新提交色并重建草稿           |
| `set_professional(enabled)`                                                    | `ColorPicker`              | 切换专业模式并保留草稿         |
| `set_theme(theme)`                                                             | `ColorPicker`              | 切换主题并同步子控件           |
| `trigger_widget()`                                                             | `ColorPicker`              | 返回内置触发按钮或 `None`      |
| `is_open()` / `open(near)` / `close()`                                         | `ColorPicker`              | 编辑状态与开关控制             |
| `eventFilter(watched, event)`                                                  | `ColorPicker`              | 锚点或宿主隐藏时结束编辑       |
| `color()` / `focus_plane()` / `set_professional(enabled)` / `set_theme(theme)` | `ColorEditor`              | 草稿、焦点与面板配置           |
| `begin(color)` / `fit(available)` / `sizeHint()`                               | `ColorEditor`              | 建立草稿、按内容缩放与推荐尺寸 |
| `set_channels(mode, values)` / `axes()` / `slider_colors(values)`              | `ColorPlane` / `PlaneMode` | 通道同步与滑轨采样             |
| `close()`                                                                      | `_PickerPopover`           | 淡出开始时通知触发按钮         |
| `hideEvent(event)`                                                             | `_PickerWindow`            | 窗口隐藏时发 `hidden()`        |

### 信号

| 信号                    | 载荷                     | 触发时机                             |
| ----------------------- | ------------------------ | ------------------------------------ |
| `value_changed`         | `object`（`ColorValue`） | 当前颜色实时变化；取消时恢复到提交色 |
| `color_selected`        | `object`（`ColorValue`） | 每次确认，即使与上次相同             |
| `preview_changed`       | `QColor`                 | 草稿变化；取消时恢复                 |
| `opened`                | —                        | 调色面板打开                         |
| `closed`                | —                        | 调色面板关闭                         |
| `accepted` / `rejected` | —                        | 编辑面板确认 / 取消                  |
| `moved`                 | `float`, `float`         | 色域取色点移动                       |
| `closing`               | —                        | 弹层淡出开始                         |
| `hidden`                | —                        | 独立窗口隐藏                         |
| `size_changed`          | —                        | 编辑面板尺寸变化                     |

### 可选值与相关类型

| 档位表         | 取值                                                               |
| -------------- | ------------------------------------------------------------------ |
| `HEX_FORMATS`  | `rgb` / `rgba` / `argb`（别名 `rrggbb` / `rrggbbaa` / `aarrggbb`） |
| `COLOR_MODELS` | `hsb` / `hsl` / `lab` / `cmyk`                                     |
| `presentation` | `window` / `popover`                                               |
| `theme`        | `auto` / `light` / `dark`                                          |
| `ColorValue`   | `str` 子类，可直接作为大写 `#AARRGGBB` 字符串使用                  |

## 运行示例

- [`examples/color_picker/demo.py`](../../examples/color_picker/demo.py)：颜色选择器、色板与屏幕取色的并排对比，含专业模式与透明度设置。
