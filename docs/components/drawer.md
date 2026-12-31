# Drawer —— 抽屉

`Drawer` 是宿主窗口内的侧滑面板 + 遮罩 + Esc 关闭组合：遮罩覆盖宿主内容，面板贴边滑入，内容通过 `content_widget()` / `add_widget()` / `set_content()` 装配。

## 本页内容

- [Drawer —— 抽屉](#drawer--抽屉)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [尺寸](#尺寸)
    - [贴边方向](#贴边方向)
    - [圆角](#圆角)
    - [遮罩](#遮罩)
    - [开合状态](#开合状态)
    - [关闭行为](#关闭行为)
    - [关闭按钮](#关闭按钮)
    - [内容装配](#内容装配)
    - [宿主窗口](#宿主窗口)
    - [回调与信号](#回调与信号)
    - [动画与主题](#动画与主题)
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
from hero_side_ui import Drawer
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Body, Button, Drawer, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
btn = Button("打开抽屉")
layout.addWidget(btn)

drawer = Drawer(size="md", placement="right", backdrop="opaque", parent=window)
drawer.add_widget(Body("抽屉内容"))
drawer.open_changed.connect(lambda opened: print("open:", opened))
btn.clicked.connect(drawer.open_drawer)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 尺寸

`size` 默认 `md`，可取十档字符串 `xs` / `sm` / `md` / `lg` / `xl` / `2xl` / `3xl` / `4xl` / `5xl` / `full`，也可传数字像素值**强制滑出轴长度**（不看内容）。档位是横向定宽、纵向自适应上限，`full` 铺满滑出轴。

```python
for s in ("xs", "sm", "md", "lg", "xl", "2xl", "3xl", "4xl", "5xl", "full"):
    Drawer(size=s, parent=window)
for px in (240, 360, 520, 720):
    Drawer(size=px, parent=window)
```

| 档位                  | 滑出轴上限             |
| --------------------- | ---------------------- |
| `xs` / `sm` / `md`    | 320px / 384px / 448px  |
| `lg` / `xl` / `2xl`   | 512px / 576px / 672px  |
| `3xl` / `4xl` / `5xl` | 768px / 896px / 1024px |
| `full`                | 铺满滑出轴             |

### 贴边方向

`placement` 取 `left` / `right` / `top` / `bottom`，默认 `right`；非法值抛 `ValueError`。运行期用 `set_placement()` / `placement()` 切换与读取。

```python
for p in ("left", "right", "top", "bottom"):
    d = Drawer(placement=p, parent=window)
    d.add_widget(Body(p))
    d.open_drawer()
```

### 圆角

`radius` 取 `none` / `sm` / `md` / `lg`，默认 `lg`，非法值抛 `ValueError`；面板按贴边方向削掉靠边侧的圆角。运行期用 `set_radius()` / `radius()`。

```python
for r in ("none", "sm", "md", "lg"):
    Drawer(radius=r, parent=window)
```

### 遮罩

`backdrop` 取 `transparent` / `opaque` / `blur`，默认 `opaque`，非法值抛 `ValueError`；已打开时用 `set_backdrop()` 会立刻换掉遮罩，`backdrop()` 读取当前值。

```python
for b in ("transparent", "opaque", "blur"):
    d = Drawer(backdrop=b, parent=window)
    d.open_drawer()
d.set_backdrop("blur")
print(d.backdrop())
```

### 开合状态

`is_open` 默认 `False`，为 `True` 时构造后立即打开；`is_open()` / `set_is_open()` / `toggle()` / `open_drawer()` / `close_drawer()` 控制开合，变化发 `open_changed(bool)`。

```python
d = Drawer(parent=window)
d.set_is_open(True)
print(d.is_open())
d.toggle()
d.open_drawer()
d.close_drawer()
```

### 关闭行为

`is_dismissable` 默认 `True`（点遮罩可关闭），`is_keyboard_dismiss_disabled` 默认 `False`（允许 Esc 关闭）。运行期有 `set_is_dismissable()` / `is_dismissable()` / `set_is_keyboard_dismiss_disabled()` / `is_keyboard_dismiss_disabled()`。

```python
for dismiss, esc_off in ((True, False), (False, False), (True, True)):
    Drawer(is_dismissable=dismiss,
           is_keyboard_dismiss_disabled=esc_off, parent=window)
```

> 注意：多个抽屉叠开时按宿主窗口维护栈，只有栈顶的抽屉启用 Esc，避免同键快捷键冲突。

### 关闭按钮

`hide_close_button` 默认 `False` 隐藏内置关闭按钮，`close_button` 可传入自定义按钮控件；运行期用 `set_hide_close_button()` / `set_close_button()`。

```python
from hero_side_ui import Button

Drawer(hide_close_button=True, parent=window)
Drawer(close_button=Button("关闭", size="sm"), parent=window)
```

### 内容装配

`content_widget()` 返回对外开放的内容容器，`add_widget()` 追加组件，`set_content()` 用单个组件替换全部内容；`_DrawerPanel.clear_content()` 清空并刷新几何缓存。

```python
from PySide6.QtWidgets import QLabel

d = Drawer(parent=window)
d.add_widget(Body("第一行"))
d.add_widget(Body("第二行"))
print(d.content_widget())
d.set_content(QLabel("替换后的单块内容"))
d.open_drawer()
```

### 宿主窗口

`host` 是被覆盖的宿主窗口，默认 `None`（取 `parent` 的顶层窗口，再延迟到首次打开取活动窗口）；运行期用 `set_host()` / `host()` 更换与读取。

```python
d = Drawer(host=window)
print(d.host())
d.set_host(window)
```

### 回调与信号

`on_open_change` 是开合状态回调 `fn(bool)`，`on_close` 是完全关闭后的回调；`open_changed(bool)` 在开合时发出，`closed()` 在完全关闭后发出。

```python
d = Drawer(on_open_change=lambda opened: print("open:", opened),
           on_close=lambda: print("closed"), parent=window)
d.open_changed.connect(lambda opened: print("signal:", opened))
d.closed.connect(lambda: print("signal closed"))
d.open_drawer()
```

### 动画与主题

`disable_animation` 关闭滑入滑出与遮罩淡入淡出；`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`。运行期用 `set_disable_animation()` / `disable_animation()` / `set_theme()`。

```python
for t in ("auto", "light", "dark"):
    Drawer(theme=t, parent=window)
Drawer(disable_animation=True, parent=window)
```

### 运行期更新

尺寸、方向、圆角、遮罩、关闭策略、宿主与主题都能运行期修改。

```python
d = Drawer(parent=window)
d.set_size("xl")
d.set_placement("left")
d.set_radius("md")
d.set_backdrop("blur")
d.set_is_dismissable(True)
d.set_is_keyboard_dismiss_disabled(False)
d.set_hide_close_button(False)
d.set_disable_animation(False)
d.set_host(window)
d.set_theme("dark")
print(d.size(), d.placement(), d.radius(), d.backdrop(), d.disable_animation())
```

## 状态、键盘与焦点

- `open_changed(bool)` 在开合时发出，`closed()` 在退场动画完成后发出；`on_open_change` / `on_close` 是等价回调。
- Esc 只关闭栈顶抽屉；`is_keyboard_dismiss_disabled=True` 时该抽屉不响应 Esc。
- 点击遮罩区（面板之外）在 `is_dismissable=True` 时关闭抽屉；`eventFilter()` 监听宿主 Resize 同步几何并把面板摆回贴边位。
- `closeEvent()` 在组件关闭时从宿主摘掉事件过滤器；`_DrawerPanel.resizeEvent()` 重新摆放右上角关闭按钮。
- `theme="auto"` 时注册到 `ThemeProvider`，全局主题广播只刷新面板与内置关闭按钮样式。

## 行为与边界

- `radius` / `placement` / `backdrop` / `size` 非法值抛 `ValueError`。
- `size` 字符串档位是横向定宽、纵向自适应上限 `min(内容 hint, 档位, 宿主)`；数字是强制滑出轴长度，不看内容。
- 宿主未指定时取 `parent` 顶层窗口，再延迟到首次打开取活动窗口；抽屉是宿主窗口的子 widget，不是顶层窗口。
- 层级顺序：宿主内容 < 遮罩 < `Drawer` < 面板；遮罩与面板都不抢焦点。
- 内容装配后若布局高度变化，面板几何缓存会刷新；打开过程中新增内容也会同步长高。
- 开放抽屉按宿主窗口维护弱引用栈，只有栈顶启用 Esc，避免多个同键 `QShortcut` 同时启用触发 Qt 二义性。

## API

### 构造参数

| 参数                           | 类型                             | 默认值     | 说明                                      |
| ------------------------------ | -------------------------------- | ---------- | ----------------------------------------- |
| `size`                         | `str \| int`                     | `"md"`     | 十档字符串或数字像素，非法抛 `ValueError` |
| `radius`                       | `str`                            | `"lg"`     | `none` / `sm` / `md` / `lg`               |
| `placement`                    | `str`                            | `"right"`  | `left` / `right` / `top` / `bottom`       |
| `backdrop`                     | `str`                            | `"opaque"` | `transparent` / `opaque` / `blur`         |
| `is_open`                      | `bool`                           | `False`    | 构造后立即打开                            |
| `is_dismissable`               | `bool`                           | `True`     | 点遮罩是否可关闭                          |
| `is_keyboard_dismiss_disabled` | `bool`                           | `False`    | 禁用 Esc 关闭                             |
| `hide_close_button`            | `bool`                           | `False`    | 隐藏内置关闭按钮                          |
| `close_button`                 | `QWidget \| None`                | `None`     | 自定义关闭按钮                            |
| `disable_animation`            | `bool`                           | `False`    | 关闭滑入滑出与遮罩淡入淡出                |
| `on_open_change`               | `Callable[[bool], None] \| None` | `None`     | 开合状态回调                              |
| `on_close`                     | `Callable[[], None] \| None`     | `None`     | 完全关闭后的回调                          |
| `host`                         | `QWidget \| None`                | `None`     | 被覆盖的宿主窗口                          |
| `theme`                        | `str`                            | `"auto"`   | `auto` / `light` / `dark`                 |
| `parent`                       | `QWidget \| None`                | `None`     | Qt 父对象                                 |

### 公共方法

| 方法                                                                                                                            | 所属类         | 说明                           |
| ------------------------------------------------------------------------------------------------------------------------------- | -------------- | ------------------------------ |
| `is_open()` / `set_is_open(value)` / `toggle()` / `open_drawer()` / `close_drawer()`                                            | `Drawer`       | 开合控制                       |
| `set_size(size)` / `size()` / `set_radius(radius)` / `radius()` / `set_placement(placement)` / `placement()`                    | `Drawer`       | 尺寸、圆角与方向               |
| `set_backdrop(backdrop)` / `backdrop()`                                                                                         | `Drawer`       | 遮罩类型                       |
| `set_is_dismissable(value)` / `is_dismissable()` / `set_is_keyboard_dismiss_disabled(value)` / `is_keyboard_dismiss_disabled()` | `Drawer`       | 关闭策略                       |
| `set_hide_close_button(value)` / `set_close_button(widget)`                                                                     | `Drawer`       | 关闭按钮                       |
| `set_disable_animation(value)` / `disable_animation()` / `set_theme(theme)`                                                     | `Drawer`       | 动画与主题                     |
| `set_host(host)` / `host()`                                                                                                     | `Drawer`       | 宿主窗口                       |
| `content_widget()` / `add_widget(widget)` / `set_content(widget)`                                                               | `Drawer`       | 内容装配                       |
| `mousePressEvent(event)` / `eventFilter(obj, event)` / `closeEvent(event)`                                                      | `Drawer`       | 遮罩点击、宿主几何与事件过滤器 |
| `content_widget()` / `add_widget(widget)` / `set_content(widget)` / `clear_content()`                                           | `_DrawerPanel` | 面板内容容器                   |
| `apply_style(radius, placement, is_full)` / `bg_color()` / `set_theme(theme)` / `apply_provider_theme(theme)`                   | `_DrawerPanel` | 面板外观与主题                 |
| `set_hide_close_button(hide)` / `set_close_button(widget)` / `resizeEvent(event)`                                               | `_DrawerPanel` | 关闭按钮与几何                 |

### 信号

| 信号              | 载荷   | 触发时机                 |
| ----------------- | ------ | ------------------------ |
| `open_changed`    | `bool` | 抽屉打开或关闭状态变化   |
| `closed`          | —      | 退场动画完成、完全关闭后 |
| `close_requested` | —      | 请求关闭时（内部信号）   |

### 可选值

| 档位表                    | 取值                                                                                    |
| ------------------------- | --------------------------------------------------------------------------------------- |
| `VALID_DRAWER_SIZES`      | `xs` / `sm` / `md` / `lg` / `xl` / `2xl` / `3xl` / `4xl` / `5xl` / `full`（或数字像素） |
| `VALID_DRAWER_RADII`      | `none` / `sm` / `md` / `lg`                                                             |
| `VALID_DRAWER_PLACEMENTS` | `left` / `right` / `top` / `bottom`                                                     |
| `VALID_DRAWER_BACKDROPS`  | `transparent` / `opaque` / `blur`                                                       |
| `theme`                   | `auto` / `light` / `dark`                                                               |

## 运行示例

- [`examples/drawer/demo.py`](../../examples/drawer/demo.py)：四种贴边方向、十档尺寸与数字尺寸、四档圆角、三种遮罩、关闭行为与回调。
