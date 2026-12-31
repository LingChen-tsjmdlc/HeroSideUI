# Switch —— 开关

`Switch` 继承 `QAbstractButton`，用胶囊轨道与滑块表达开/关两态；可选文字标签、语义色、尺寸档位、两端图标、滑块图标，以及选中、禁用、只读等状态。

## 本页内容

- [Switch —— 开关](#switch--开关)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [文字标签](#文字标签)
    - [选中状态](#选中状态)
    - [颜色](#颜色)
    - [尺寸](#尺寸)
    - [禁用与只读](#禁用与只读)
    - [过渡动画](#过渡动画)
    - [主题](#主题)
    - [两端图标](#两端图标)
    - [滑块图标](#滑块图标)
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
from hero_side_ui import Switch
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication
from hero_side_ui import HeroSideUIProvider, Switch

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

switch = Switch("自动同步", is_selected=True)
switch.selected_changed.connect(lambda on: print("自动同步：", on))
switch.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app` 与导入名。

## 用法

### 文字标签

`text` 是唯一位置参数，默认 `""`，文字绘在轨道右侧；传入文字后推荐宽度会把文字宽度计入。运行期用 `setText()` 修改。

```python
for label in ("", "自动同步", "通知", "记住我"):
    s = Switch(label, is_selected=True)
    s.show()
    print(s.sizeHint())

switch.setText("手动同步")
```

### 选中状态

`is_selected` 默认 `False`，决定初始开/关；`is_selected()` 读取当前状态，`set_is_selected()` 设置状态，二者等价于 `QAbstractButton` 的 `isChecked()` / `setChecked()`。

```python
for on in (False, True):
    s = Switch("同步", is_selected=on)
    s.show()
    print(s.is_selected())

switch.set_is_selected(False)
print(switch.is_selected())
```

### 颜色

`color` 默认 `"primary"`，取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`，决定选中时轨道与 `start_content` 的配色；未选中轨道统一为中性色。运行期用 `set_color()` 切换。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    s = Switch(c, is_selected=True, color=c)
    s.show()

switch.set_color("success")
```

### 尺寸

`size` 默认 `"md"`，取 `sm` / `md` / `lg`（另有等价别名 `small` / `medium` / `large`），同时决定轨道、滑块与标签字号。运行期用 `set_size()` 切换。

```python
for name in ("sm", "md", "lg"):
    w = Switch(name, is_selected=True, size=name)
    w.show()
    print(w.minimumSizeHint())

switch.set_size("lg")
```

### 禁用与只读

`is_disabled` 默认 `False`，禁用后整件不可用并降低不透明度；`is_read_only` 默认 `False`，只读时外观正常但鼠标与键盘都不切换状态。运行期分别用 `set_is_disabled()` / `set_is_read_only()` 修改。

```python
for flag in (False, True):
    s = Switch("禁用", is_disabled=flag)
    r = Switch("只读", is_selected=True, is_read_only=flag, color="success")
    s.show()
    r.show()

switch.set_is_read_only(True)
switch.set_is_read_only(False)
switch.set_is_disabled(True)
switch.set_is_disabled(False)
```

### 过渡动画

`disable_animation` 默认 `False`，为 `True` 时滑块位移、轨道配色与按压形变都立即到位，不做过渡。运行期用 `set_disable_animation()` 修改，关闭动画时会把当前进度收敛到选中态。

```python
for flag in (False, True):
    s = Switch("无过渡" if flag else "有过渡", disable_animation=flag)
    s.show()

switch.set_disable_animation(True)
switch.set_is_selected(True)
switch.set_disable_animation(False)
```

### 主题

`theme` 默认 `"auto"`，取 `auto` / `light` / `dark`；`auto` 跟随全局 `ThemeProvider`，固定主题只作用于本组件。运行期用 `set_theme()` 切换。

```python
for t in ("auto", "light", "dark"):
    s = Switch(t, is_selected=True, theme=t)
    s.show()

switch.set_theme("dark")
switch.set_theme("auto")
```

### 两端图标

`start_content` 与 `end_content` 默认 `None`，接收 SVG 源文本：`start_content` 在打开态显现于轨道左端，`end_content` 在关闭态显现于右端，两者随状态此消彼长。运行期用 `set_start_content()` / `set_end_content()` 修改，传 `None` 表示移除。

```python
_SUN = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><circle cx="12" cy="12" r="5" fill="currentColor"/></svg>'
_MOON = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9Z"/></svg>'
_CHECK = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="3" d="M4.5 12.75l6 6 9-13.5"/></svg>'
_X = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="none" stroke="currentColor" stroke-width="3" d="M6 6l12 12M18 6L6 18"/></svg>'

for icons in (None, (_SUN, _MOON), (_CHECK, _X)):
    s = Switch("日间 / 夜间", is_selected=True, size="lg",
               start_content=icons[0] if icons else None,
               end_content=icons[1] if icons else None)
    s.show()

switch.set_start_content(_CHECK)
switch.set_end_content(_X)
switch.set_start_content(None)
```

### 滑块图标

`thumb_icon` 默认 `None`，接收 SVG 源文本，图标居中于滑块并随之移动；可与两端图标同时使用。运行期用 `set_thumb_icon()` 修改，传 `None` 表示移除。

```python
for icon in (_CHECK, _X, _SUN, None):
    s = Switch("滑块图标", is_selected=True, size="lg", thumb_icon=icon)
    s.show()

switch.set_thumb_icon(_CHECK)
switch.set_thumb_icon(None)
```

### 运行期更新

构造参数的对应 setter 都可在运行时调用，且改动后视觉与几何会一起刷新。

```python
switch.setText("后台同步")
switch.set_is_selected(True)
switch.set_color("warning")
switch.set_size("md")
switch.set_is_disabled(False)
switch.set_is_read_only(False)
switch.set_disable_animation(False)
switch.set_theme("auto")
switch.set_start_content(_SUN)
switch.set_end_content(_MOON)
switch.set_thumb_icon(None)
```

## 状态、键盘与焦点

- 组件设 `StrongFocus`，可由 `Tab` 获得焦点；键盘切换沿用 `QAbstractButton` 原生行为，`is_read_only` 时按键被忽略。
- 鼠标左键按下触发按压形变，释放后收敛；`enterEvent()` / `leaveEvent()` 维护悬停态，离开时还会复位未结束的按压。
- `is_disabled` 时通过 `setEnabled(False)` 关闭交互，自绘整体降低不透明度；`is_read_only` 时按下与释放事件被接受但不切换。
- `selected_changed` 由 `toggled` 驱动，在选中态变化时发射新状态；Qt 原生的 `toggled` / `clicked` 信号同样保留。
- `theme="auto"` 时向 `ThemeProvider` 注册并响应全局亮暗广播；字体由 `FontProvider` 统一注册，全局字体变化后重设标签字体并刷新几何。

## 行为与边界

- `color` / `size` 未做非法值校验：未知颜色在选中时回落到 `primary` 配色，未知尺寸回落到 `md` 档位配置。
- `theme` 只把 `light` / `dark` 当固定主题，其它值按 `auto` 处理；`set_theme()` 从 `auto` 切到固定主题时会注销全局注册，背景色直接刷新而不过渡。
- `start_content` / `end_content` / `thumb_icon` 是 SVG 源文本而非图标名；其中 `currentColor` 占位符会被替换为当前状态对应的颜色。
- `set_color()` / `set_size()` 传入与当前值相同的参数会直接返回；`set_disable_animation(True)` 会把滑块与背景进度立即收敛到当前选中态。
- 宽度策略为 `Maximum`，组件宽度恰好等于内容，不被布局横向拉宽；`sizeHint()` 与 `minimumSizeHint()` 一致，带标签时计入文字宽度。
- 只读态与禁用态不产生按压形变；`setText()` 会同时重设字体并调用 `updateGeometry()`。

## API

### 构造参数

| 参数                | 类型              | 默认值      | 说明                             |
| ------------------- | ----------------- | ----------- | -------------------------------- |
| `text`              | `str`             | `""`        | 轨道右侧的标签文字，唯一位置参数 |
| `is_selected`       | `bool`            | `False`     | 初始选中状态                     |
| `color`             | `str`             | `"primary"` | 语义色                           |
| `size`              | `str`             | `"md"`      | 尺寸档位                         |
| `is_disabled`       | `bool`            | `False`     | 是否禁用                         |
| `is_read_only`      | `bool`            | `False`     | 是否只读（可视但不可切换）       |
| `disable_animation` | `bool`            | `False`     | 是否关闭过渡动画                 |
| `theme`             | `str`             | `"auto"`    | `auto` / `light` / `dark`        |
| `start_content`     | `str \| None`     | `None`      | 打开态显现的 SVG 源文本          |
| `end_content`       | `str \| None`     | `None`      | 关闭态显现的 SVG 源文本          |
| `thumb_icon`        | `str \| None`     | `None`      | 随滑块移动的 SVG 源文本          |
| `parent`            | `QWidget \| None` | `None`      | Qt 父控件                        |

除 `text` 外均为仅关键字参数。`isChecked()` / `setChecked()` / `toggled` / `clicked` 等沿用 `QAbstractButton` 原生 API。

### 公共方法

| 方法                                                                           | 所属类   | 说明                               |
| ------------------------------------------------------------------------------ | -------- | ---------------------------------- |
| `is_selected()`                                                                | `Switch` | 读取选中状态，等价于 `isChecked()` |
| `set_is_selected(selected)`                                                    | `Switch` | 设置选中状态                       |
| `set_color(color)`                                                             | `Switch` | 切换语义色并过渡轨道背景           |
| `set_size(size)`                                                               | `Switch` | 切换尺寸档位并刷新字体与几何       |
| `set_is_disabled(disabled)`                                                    | `Switch` | 设置禁用状态并同步 Qt 启用状态     |
| `set_is_read_only(read_only)`                                                  | `Switch` | 设置只读状态                       |
| `set_disable_animation(disable)`                                               | `Switch` | 开关过渡动画，关闭时立即收敛进度   |
| `set_start_content(svg)` / `set_end_content(svg)`                              | `Switch` | 设置两端图标，`None` 移除          |
| `set_thumb_icon(svg)`                                                          | `Switch` | 设置滑块图标，`None` 移除          |
| `set_theme(theme)`                                                             | `Switch` | 切换主题模式并立即刷新背景         |
| `setText(text)`                                                                | `Switch` | 设置标签文字并刷新字体与几何       |
| `sizeHint()` / `minimumSizeHint()`                                             | `Switch` | 返回含标签文字宽度的推荐尺寸       |
| `mousePressEvent(event)` / `mouseReleaseEvent(event)` / `keyPressEvent(event)` | `Switch` | 只读与禁用时的输入拦截             |
| `enterEvent(event)` / `leaveEvent(event)` / `paintEvent(event)`                | `Switch` | 悬停态与自绘                       |

### 信号

| 信号               | 载荷   | 触发时机                                           |
| ------------------ | ------ | -------------------------------------------------- |
| `selected_changed` | `bool` | 选中态变化时，载荷为新的选中状态                   |
| `toggled`          | `bool` | `QAbstractButton` 原生信号，同时驱动动画与语义信号 |
| `clicked`          | `bool` | `QAbstractButton` 原生点击信号                     |

### 可选值

| 档位表  | 取值                                                                   |
| ------- | ---------------------------------------------------------------------- |
| `color` | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `size`  | `sm` / `md` / `lg`（别名 `small` / `medium` / `large`）                |
| `theme` | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/switch/demo.py`](../../examples/switch/demo.py)：颜色、尺寸、标签、禁用与只读状态，以及两端图标和滑块图标的组合。
