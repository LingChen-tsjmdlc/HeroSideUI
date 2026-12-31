# Window —— 窗口

`Window` 是无边框窗口，自绘标题栏带左、中、右三个槽与窗口控制按钮；主窗口、子窗口与模态窗口都用它，未显式给出的配置默认继承最近的 `Window` 祖先。

## 本页内容

- [Window —— 窗口](#window--窗口)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [内容与槽](#内容与槽)
    - [窗口风格](#窗口风格)
    - [圆角](#圆角)
    - [标题栏高度](#标题栏高度)
    - [控制按钮与可缩放](#控制按钮与可缩放)
    - [初始尺寸与限制](#初始尺寸与限制)
    - [子窗口与配置继承](#子窗口与配置继承)
    - [最大化与状态信号](#最大化与状态信号)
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
from hero_side_ui import Window
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QLabel
from hero_side_ui import HeroSideUIProvider, Window

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = Window(width=900, height=600)
window.setWindowTitle("我的窗口")
window.set_content(QLabel("内容区"))
window.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app` 与 `window`。

## 用法

### 内容与槽

`set_content()` 放入内容区控件，传 `None` 清空，旧内容由窗口销毁；`content_widget()` 取回已带纵向布局的内容容器。`set_left()` / `set_center()` / `set_right()` 替换标题栏三个槽，`set_menu_bar()` 挂载菜单栏槽，`menu_bar_widget()` 读取它；`default_title_widget()` 返回一个跟随窗口标题与图标的「图标 + 标题」小部件，`set_title_text_visible()` 可只隐藏默认标题文字而保留图标。

```python
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget
from hero_side_ui import Button

window.set_content(QLabel("主内容"))
print(window.content_widget().layout())

row = QWidget()
lay = QHBoxLayout(row)
lay.addWidget(window.default_title_widget())
lay.addWidget(Button("新建", size="sm", variant="light"))
window.set_left(row)
window.set_center(Button("中槽", size="sm", variant="flat"))
window.set_right(Button("右槽", size="sm", variant="flat"))
window.set_menu_bar(QLabel("文件  编辑  视图"))
print(window.menu_bar_widget())
window.set_title_text_visible(False)
window.set_left(None)
window.set_center(None)
window.set_right(None)
window.set_menu_bar(None)
```

### 窗口风格

`system` 默认 `None`（跟随父窗口，无父窗口为 `auto`），取 `auto` / `windows` / `mac` / `linux`；`auto` 按当前平台解析。运行期用 `set_system()` 切换，`system()` 读取自己设置的值，`resolved_system()` 读取继承与 `auto` 都解析完后的实际风格。风格决定标题栏按钮形态、默认标题所在槽与菜单栏摆放位置。

```python
for s in (None, "auto", "windows", "mac", "linux"):
    w = Window(system=s)
    print(w.system(), w.resolved_system())

window.set_system("mac")
window.set_system("windows")
window.set_system(None)
```

### 圆角

`radius` 默认 `"system"`，由系统决定圆角与阴影；`None` 或 `0` 为直角；`"sm"` / `"md"` / `"lg"` 或正数（像素）启用自绘圆角，全平台一致。模式在构造时决定，不继承父窗口。运行期用 `set_radius()` 在同一模式内切换，`radius()` 读取当前值。

```python
for r in ("system", None, 0, "sm", "md", "lg", 12):
    w = Window(radius=r)
    print(w.radius())

custom = Window(radius="md")
custom.set_radius("lg")
custom.set_radius(16)
```

> 注意：系统模式与自绘圆角模式不可互相切换，跨模式调用 `set_radius()` 抛 `ValueError`，需在构造时选定。

### 标题栏高度

`title_bar_height` 默认 `None`（跟随父窗口，无父窗口按风格取标准值），最小 `20`；运行期用 `set_title_bar_height()` 设置，`title_bar_height()` 读取自己设置的值，`resolved_title_bar_height()` 读取继承后的实际高度。

```python
for h in (None, 24, 32, 48):
    w = Window(title_bar_height=h)
    print(w.title_bar_height(), w.resolved_title_bar_height())

window.set_title_bar_height(40)
window.set_title_bar_height(None)
```

### 控制按钮与可缩放

`show_minimize` / `show_maximize` / `show_close` 默认 `None`（跟随父窗口，无父窗口为 `True`），`resizable` 同样默认 `None`；`resizable=False` 会同时隐藏最大化按钮。运行期用 `set_controls()` 单独或批量设置（没传的保持不变、传 `None` 恢复继承），`set_resizable()` 改可缩放开关；`resolved_controls()` 与 `resolved_resizable()` 读取继承后的值。

```python
for flag in (None, False, True):
    w = Window(show_minimize=flag, show_maximize=flag,
               show_close=flag, resizable=flag)
    print(w.resolved_controls(), w.resolved_resizable())

window.set_controls(minimize=False, maximize=False, close=True)
window.set_controls(minimize=None)
window.set_resizable(False)
window.set_resizable(None)
```

### 初始尺寸与限制

`width` / `height` 默认取窗口规格中的默认值，不继承；`min_width`、`min_height` 默认 `None` 取保底值，`max_width`、`max_height` 默认 `None` 表示不限，四者都不继承。运行期可用 Qt 原生 `setMinimumSize()` / `setMaximumSize()` / `setFixedSize()` 系列覆盖（组件会记录用户值并叠加默认下限）。

```python
for w, h, mw, mh, xw, xh in (
    (800, 600, None, None, None, None),
    (1200, 800, 400, 300, 1600, 1000),
    (460, 300, 460, 300, 460, 300),
):
    win = Window(width=w, height=h, min_width=mw, min_height=mh,
                 max_width=xw, max_height=xh)

window.setMinimumSize(400, 300)
window.setMaximumSize(1600, 1000)
window.setFixedWidth(900)
```

### 子窗口与配置继承

`parent` 传入 `Window` 后成为子窗口，显示在父窗口之上且不单独占任务栏；`system`、`title_bar_height`、三个控制按钮开关与 `resizable` 会向最近的 `Window` 祖先继承，父窗口配置变化会同步刷新所有子窗口。关闭窗口时先关掉仍显示的子窗口。

```python
from PySide6.QtCore import Qt

window.set_system("mac")
child = Window(parent=window, width=460, height=300)
child.setWindowTitle("子窗口")
print(child.system(), child.resolved_system(), child.resolved_title_bar_height())

modal = Window(parent=window, width=400, height=260)
modal.setWindowModality(Qt.WindowModality.WindowModal)
modal.show()
window.set_system("windows")
print(child.resolved_system())
child.close()
modal.close()
```

### 最大化与状态信号

`showMaximized()` / `showNormal()` / `showFullScreen()` 由平台层处理最大化、还原与全屏；`maximized_changed` 在最大化状态变化（含系统层面）时发出布尔值，`system_changed` 在解析后的风格变化时发出风格名。

```python
window.maximized_changed.connect(lambda on: print("最大化：", on))
window.system_changed.connect(lambda name: print("风格：", name))
window.showMaximized()
print(window.isMaximized())
window.showNormal()
window.showFullScreen()
window.showNormal()
```

### 主题

`theme` 默认 `"auto"`，取 `auto` / `light` / `dark`；`auto` 跟随全局 `ThemeProvider`。运行期用 `set_theme()` 切换，非法值抛 `ValueError`。

```python
for t in ("auto", "light", "dark"):
    w = Window(theme=t)

window.set_theme("dark")
window.set_theme("auto")
```

### 运行期更新

内容、槽、风格、圆角、标题栏高度、控制按钮、可缩放、尺寸限制与主题都有对应运行期入口；配置变化会沿子窗口树传播。

```python
window.set_content(QLabel("更新后的内容"))
window.set_left(None)
window.set_center(None)
window.set_right(None)
window.set_menu_bar(None)
window.set_title_text_visible(True)
window.set_system("windows")
window.set_title_bar_height(32)
window.set_controls(minimize=True, maximize=True, close=True)
window.set_resizable(True)
window.setMinimumSize(400, 300)
window.set_theme("auto")
```

## 状态、键盘与焦点

- 标题栏空白处按下会请求拖动窗口，双击空白处请求最大化或还原；三个控制按钮分别执行最小化、最大化/还原与关闭。
- 窗口状态变化与激活状态变化由 `changeEvent()` 同步到标题栏控制按钮，激活与否会影响按钮视觉。
- 最大化或全屏时圆角归零、关闭缩放热区；被最大尺寸钳制的「软最大化」不算真正最大化，窗口被拖走后自动退出该状态。
- 原生平台由窗口消息驱动非客户区命中与按钮悬停、按下态；非原生平台使用缩放热区控件承接边缘拖动。
- `theme="auto"` 时向 `ThemeProvider` 注册并响应全局亮暗广播，刷新窗口底色、标题栏、控制按钮与描边配色。

## 行为与边界

- 任一构造参数取值非法抛 `ValueError`；`set_system()` / `set_radius()` / `set_title_bar_height()` / `set_controls()` / `set_resizable()` / `set_theme()` 同样会校验。
- `radius` 的自绘模式在构造时确定：自绘圆角用透明窗口与自绘超椭圆，系统模式用不透明窗口与系统圆角；`set_radius()` 不允许跨模式切换。
- `system`、`title_bar_height`、`show_minimize`、`show_maximize`、`show_close`、`resizable` 可继承最近的 `Window` 祖先；`radius`、`width`、`height` 与尺寸限制不继承。
- 最大化按钮是否可用还受可缩放与固定尺寸影响；设置最大尺寸不会禁用最大化，最大化目标由屏幕工作区与最大尺寸共同计算。
- `set_content()` 与三个槽的 setter 会销毁旧内容；`set_menu_bar()` 传入非 `QWidget` 抛 `TypeError`，传入窗口自身或祖先抛 `ValueError`。
- 默认标题按风格落位：`mac` 放在中槽，其它风格放在左槽；`windows` 风格把菜单栏放标题栏槽，其它风格放在独立菜单栏行。
- `set_menu_bar()` 在切换风格时会自动重摆；`closeEvent()` 先关闭仍显示的子窗口再关自己。

## API

### 构造参数

| 参数               | 类型                   | 默认值                          | 说明                                              |
| ------------------ | ---------------------- | ------------------------------- | ------------------------------------------------- |
| `system`           | `str \| None`          | `None`                          | `auto` / `windows` / `mac` / `linux`，`None` 继承 |
| `radius`           | `str \| float \| None` | `"system"`                      | 圆角模式与档位，构造时定模式                      |
| `title_bar_height` | `int \| None`          | `None`                          | 标题栏高度（像素），最小 `20`                     |
| `show_minimize`    | `bool \| None`         | `None`                          | 显示最小化按钮，`None` 继承                       |
| `show_maximize`    | `bool \| None`         | `None`                          | 显示最大化/还原按钮，`None` 继承                  |
| `show_close`       | `bool \| None`         | `None`                          | 显示关闭按钮，`None` 继承                         |
| `resizable`        | `bool \| None`         | `None`                          | 能否拖边缘缩放，`None` 继承                       |
| `width`            | `int`                  | `WINDOW_SPEC["default_width"]`  | 初始宽度，不继承                                  |
| `height`           | `int`                  | `WINDOW_SPEC["default_height"]` | 初始高度，不继承                                  |
| `min_width`        | `int \| None`          | `None`                          | 最小宽度，`None` 取保底值                         |
| `min_height`       | `int \| None`          | `None`                          | 最小高度，`None` 取保底值                         |
| `max_width`        | `int \| None`          | `None`                          | 最大宽度，`None` 不限                             |
| `max_height`       | `int \| None`          | `None`                          | 最大高度，`None` 不限                             |
| `theme`            | `str`                  | `"auto"`                        | `auto` / `light` / `dark`                         |
| `parent`           | `QWidget \| None`      | `None`                          | 传入即为子窗口                                    |

全部为仅关键字参数。

### 公共方法

| 方法                                                                                                                                                          | 所属类           | 说明                   |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------- | ---------------------- |
| `set_content(widget)` / `content_widget()`                                                                                                                    | `Window`         | 内容区设置与容器读取   |
| `set_left(w)` / `set_center(w)` / `set_right(w)` / `set_menu_bar(w)` / `menu_bar_widget()`                                                                    | `Window`         | 标题栏槽与菜单栏槽     |
| `default_title_widget()` / `set_title_text_visible(visible)`                                                                                                  | `Window`         | 默认标题部件与文字显隐 |
| `set_theme(theme)`                                                                                                                                            | `Window`         | 主题切换               |
| `paintEvent(event)` / `resizeEvent(event)` / `moveEvent(event)` / `showEvent(event)` / `changeEvent(event)` / `closeEvent(event)`                             | `Window`         | 自绘、几何与窗口事件   |
| `set_system(s)` / `system()` / `resolved_system()`                                                                                                            | `_ConfigMixin`   | 风格配置与解析         |
| `set_radius(r)` / `radius()`                                                                                                                                  | `_ConfigMixin`   | 圆角切换与读取         |
| `set_title_bar_height(h)` / `title_bar_height()` / `resolved_title_bar_height()`                                                                              | `_ConfigMixin`   | 标题栏高度配置与解析   |
| `set_controls(*, minimize, maximize, close)` / `resolved_controls()`                                                                                          | `_ConfigMixin`   | 控制按钮显隐与解析     |
| `set_resizable(v)` / `resizable()` / `resolved_resizable()`                                                                                                   | `_ConfigMixin`   | 可缩放配置与解析       |
| `isMaximized()` / `showMaximized()` / `showNormal()` / `showFullScreen()` / `nativeEvent(t, m)`                                                               | `_PlatformMixin` | 窗口状态与原生消息     |
| `setMinimumSize(...)` / `setMaximumSize(...)` / `setFixedSize(...)` 及宽高变体                                                                                | `_SizeMixin`     | 尺寸限制与固定尺寸     |
| `configure(...)` / `set_window_state(...)` / `set_group_hover(...)` / `set_window_active(...)` / `set_native_state(...)` / `kind()`                           | `_CtrlButton`    | 控制按钮状态           |
| `button(kind)` / `visible_count()` / `preferred_width()` / `button_rect(kind)`                                                                                | `_Controls`      | 按钮组查询             |
| `apply(radius, border, draw_border)`                                                                                                                          | `_FrameOverlay`  | 圆角与描边             |
| `set_active(active)` / `relayout(width, height, edge)`                                                                                                        | `_GripSet`       | 缩放热区               |
| `set_title(title)` / `set_icon(icon)` / `set_text_visible(visible)` / `sizeHint()` / `minimumSizeHint()`                                                      | `_TitleWidget`   | 默认标题部件           |
| `content()` / `set_align(align)` / `set_content(widget)` / `hint_width()`                                                                                     | `_Slot`          | 槽内容与尺寸提示       |
| `controls()` / `slot(name)` / `refresh_layout()` / `mouseDoubleClickEvent(event)`                                                                             | `_TitleBar`      | 标题栏结构与交互       |
| `native_hit_test(x, y)` / `native_can_maximize()` / `native_can_resize()` / `native_max_state(hover, down)` / `native_max_clicked()` / `native_size_limits()` | `NativeHost`     | 原生层回调协议         |

### 信号

| 信号                | 载荷   | 触发时机                                               |
| ------------------- | ------ | ------------------------------------------------------ |
| `maximized_changed` | `bool` | 最大化状态变化（含系统层面）时                         |
| `system_changed`    | `str`  | 解析后的风格变化时，载荷为 `windows` / `mac` / `linux` |
| `drag_requested`    | —      | 标题栏空白处按下请求拖动时（`_TitleBar`）              |
| `double_clicked`    | —      | 标题栏空白处双击请求最大化或还原时（`_TitleBar`）      |

### 可选值

| 档位表   | 取值                                                        |
| -------- | ----------------------------------------------------------- |
| `system` | `auto` / `windows` / `mac` / `linux` / `None`               |
| `radius` | `"system"` / `None` / `0` / `sm` / `md` / `lg` / 正数像素值 |
| `theme`  | `auto` / `light` / `dark`                                   |

## 运行示例

- [`examples/window/demo.py`](../../examples/window/demo.py)：风格、圆角、标题栏高度、控制按钮、三个槽、菜单栏、尺寸限制、子窗口继承与模态窗口。
