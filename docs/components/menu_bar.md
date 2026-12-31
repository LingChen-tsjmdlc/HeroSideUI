# MenuBar —— 菜单栏

`MenuBar` 管理顶层分类与各自的 `ContextMenu`，可放在窗口标题栏或内容布局中，并在 macOS 上挂接系统菜单栏；`MenuBarGroup` 是分类配置。

## 本页内容

- [MenuBar —— 菜单栏](#menubar--菜单栏)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [分类配置](#分类配置)
    - [前后自定义控件](#前后自定义控件)
    - [尺寸](#尺寸)
    - [窗口级快捷键与访问键](#窗口级快捷键与访问键)
    - [主题与动画](#主题与动画)
    - [菜单控制与信号](#菜单控制与信号)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [相关类型与可选值](#相关类型与可选值)
  - [运行示例](#运行示例)

## 安装与导入

`MenuBarGroup` 是纯配置类，字段为 `key` / `label` / `items` / `access_key` / `enabled`。

```python
from hero_side_ui import MenuBar, MenuBarGroup
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, MenuBar, MenuBarGroup

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
bar = MenuBar([
    MenuBarGroup("file", "文件", [("new", "新建"), ("open", "打开…")], access_key="F"),
    MenuBarGroup("edit", "编辑", [("copy", "复制"), ("paste", "粘贴")], access_key="E"),
])
bar.action.connect(lambda group, key: print(group, key))
layout.addWidget(bar)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 分类配置

`groups` 是唯一位置参数，按显示顺序排列 `MenuBarGroup`；每个分类的 `key` 在菜单栏内唯一，`items` 是 `ContextMenu` 支持的菜单项与分组，`access_key` 是单个 ASCII 字母或数字，`enabled` 控制是否允许打开分类。运行期用 `set_groups()` 整体替换、`set_group_enabled()` 单独启停，`menu(group_key)` 读取该分类的 `ContextMenu`。

```python
groups = [
    MenuBarGroup("file", "文件", [
        ("new", "新建"),
        {"key": "open", "content": "打开…", "shortcut": "Ctrl+O"},
        {"key": "save", "content": "保存", "shortcut": "Ctrl+S"},
    ], access_key="F"),
    MenuBarGroup("edit", "编辑", [
        {"key": "copy", "content": "复制", "shortcut": "Ctrl+C"},
        {"key": "select", "content": "选择", "children": [("all", "全选")]},
    ], access_key="E"),
    MenuBarGroup("help", "帮助", [("about", "关于")], access_key="H"),
]
bar = MenuBar(groups)
bar.set_group_enabled("help", False)
print(bar.menu("file"))
bar.set_groups(groups[:2])
layout.addWidget(bar)
```

> 注意：分类键、访问键或控件归属非法时抛 `ValueError`；分类项或自定义控件类型非法时抛 `TypeError`。

### 前后自定义控件

`leading` 放在分类之前，`trailing` 放在分类之后，接受任意 `QWidget` 或 `None`；运行期用 `set_leading()` / `set_trailing()` 更换。

```python
from PySide6.QtWidgets import QLabel

bar = MenuBar(groups, leading=QLabel("应用名"), trailing=QLabel("状态"))
bar.set_leading(QLabel("新标题"))
bar.set_trailing(None)
layout.addWidget(bar)
```

### 尺寸

`size` 取 `sm` / `md` / `lg`，默认 `md`，决定分类按钮尺寸；非法值抛 `ValueError`。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(MenuBar(groups, size=s))
```

### 窗口级快捷键与访问键

`window_shortcuts` 默认 `True`，响应窗口级 Alt、F10 与访问键；开启时按住 Alt 会显示每个可见访问键对应的键帽（`Kbd`），`AccessKeyHints.set_anchors()` 维护锚点。设为 `False` 关闭窗口级输入。

```python
for flag in (True, False):
    layout.addWidget(MenuBar(groups, window_shortcuts=flag))
```

> 注意：`window_shortcuts` 与 `disable_animation` 必须是布尔值，否则抛 `ValueError`。

### 主题与动画

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随全局主题；`disable_animation` 关闭内置按钮和弹层动画。非法主题抛 `ValueError`。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(MenuBar(groups, theme=t))
layout.addWidget(MenuBar(groups, disable_animation=True))
```

### 菜单控制与信号

`open_menu(group_key)` 打开一个可用的窗口内菜单，`close_menu()` 收起窗口内正在展开的分类或溢出列表，`active_menu_key()` 读取当前展开的分类。`action(str, str)` 发分类键与命令键，`active_menu_changed(object)` 发展开的分类键（收起时为 `None`）。

```python
bar.action.connect(lambda group, key: print("action:", group, key))
bar.active_menu_changed.connect(lambda key: print("active:", key))
bar.open_menu("file")
print(bar.active_menu_key())
bar.close_menu()
```

### 运行期更新

分类、前后控件与启用状态都能运行期修改，无需重建菜单栏。

```python
bar.set_groups(groups)
bar.set_group_enabled("edit", True)
bar.set_leading(None)
bar.set_trailing(None)
bar.open_menu("edit")
bar.close_menu()
```

## 状态、键盘与焦点

- `eventFilter()` 处理本窗口的访问键和分类入口接收的方向键；`showEvent()` 在显示后绑定本窗口的菜单输入，`hideEvent()` 隐藏时结束菜单会话并解除绑定。
- 按住 Alt 显示访问键键帽，`F10` 与访问键可进入分类；方向键在分类按钮与菜单间切换。
- `active_menu_changed(object)` 在展开分类变化（收起为 `None`）时发出，`action(str, str)` 在菜单项激活时发分类键与命令键。
- `overflow_changed()` 在空间不足出现溢出按钮时发出，`hovered()` 在分类按钮悬停时发出；`MenuButton.enterEvent()` 会把指针进入通知菜单栏。
- `changeEvent()` 在整个菜单栏禁用或恢复时同步入口；`theme="auto"` 时跟随全局主题。

## 行为与边界

- 分类键在菜单栏内唯一，`access_key` 是单个 ASCII 字母或数字；非法键、访问键或控件归属抛 `ValueError`，类型非法抛 `TypeError`。
- `leading` / `trailing` 必须是 `QWidget` 或 `None`，且不能是同一个控件实例。
- 空间不足时分类折叠成溢出按钮，`MenuStrip.minimumSizeHint()` 允许压缩到只显示溢出按钮；溢出菜单复用 `ContextMenu`。
- macOS 上（`QApplication.platformName() == "cocoa"`）通过 `NativeMenuBar` 挂接系统菜单：`attach()` 挂到宿主窗口、`detach()` 移除、`refresh(key)` 合并同轮数据变更。
- `window_shortcuts` 只影响窗口级 Alt / F10 / 访问键；`disable_animation` 只关闭内置按钮与弹层动画。
- `set_groups()` 会用经过校验的分类更新菜单栏；`menu(group_key)` 返回的是该分类的 `ContextMenu` 控制器。

## API

### 构造参数

| 参数                | 类型                     | 默认值   | 说明                               |
| ------------------- | ------------------------ | -------- | ---------------------------------- |
| `groups`            | `Iterable[MenuBarGroup]` | `()`     | 按显示顺序排列的分类，唯一位置参数 |
| `leading`           | `QWidget \| None`        | `None`   | 分类之前的自定义控件               |
| `trailing`          | `QWidget \| None`        | `None`   | 分类之后的自定义控件               |
| `size`              | `str`                    | `"md"`   | `sm` / `md` / `lg`                 |
| `theme`             | `str`                    | `"auto"` | `auto` / `light` / `dark`          |
| `window_shortcuts`  | `bool`                   | `True`   | 响应窗口级 Alt / F10 / 访问键      |
| `disable_animation` | `bool`                   | `False`  | 关闭内置按钮与弹层动画             |
| `parent`            | `QWidget \| None`        | `None`   | Qt 父控件                          |

除 `groups` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                                          | 所属类           | 说明                         |
| ------------------------------------------------------------------------------------------------------------- | ---------------- | ---------------------------- |
| `set_groups(groups)`                                                                                          | `MenuBar`        | 用校验后的分类更新菜单栏     |
| `menu(group_key)`                                                                                             | `MenuBar`        | 读取指定分类的 `ContextMenu` |
| `set_group_enabled(group_key, enabled)`                                                                       | `MenuBar`        | 启停单个分类                 |
| `set_leading(widget)` / `set_trailing(widget)`                                                                | `MenuBar`        | 更换前后自定义控件           |
| `open_menu(group_key)` / `close_menu()` / `active_menu_key()`                                                 | `MenuBar`        | 菜单开关与当前分类           |
| `showEvent(event)` / `hideEvent(event)` / `changeEvent(event)` / `eventFilter(obj, event)`                    | `MenuBar`        | 窗口绑定与输入处理           |
| `set_anchors(anchors)` / `schedule_layout()`                                                                  | `AccessKeyHints` | 访问键键帽与布局定位         |
| `attach()` / `detach()` / `refresh(key)`                                                                      | `NativeMenuBar`  | macOS 系统菜单挂接           |
| `preferred_height()` / `sizeHint()` / `set_height_limit(height)` / `set_active(active)` / `enterEvent(event)` | `MenuButton`     | 分类按钮几何与状态           |
| `set_buttons(buttons)` / `minimumSizeHint()` / `resizeEvent(event)` / `event(event)` / `anchor(key)`          | `MenuStrip`      | 分类条布局与锚点             |

### 信号

| 信号                  | 载荷         | 触发时机                      |
| --------------------- | ------------ | ----------------------------- |
| `action`              | `str`, `str` | 菜单项激活，发分类键与命令键  |
| `active_menu_changed` | `object`     | 展开分类变化，收起时为 `None` |
| `overflow_changed`    | —            | 溢出按钮出现或消失            |
| `hovered`             | —            | 分类按钮悬停                  |

### 相关类型与可选值

| 项             | 取值 / 说明                                                       |
| -------------- | ----------------------------------------------------------------- |
| `MenuBarGroup` | `key` / `label` / `items` / `access_key` / `enabled`              |
| `size`         | `sm` / `md` / `lg`                                                |
| `theme`        | `auto` / `light` / `dark`                                         |
| `access_key`   | 单个 ASCII 字母或数字                                             |
| 平台行为       | macOS（`cocoa`）走 `NativeMenuBar` 系统菜单，其余平台用窗口内菜单 |

## 运行示例

- [`examples/menu_bar/demo.py`](../../examples/menu_bar/demo.py)：窗口标题栏、独立内容布局与 macOS 系统菜单，含文件/编辑/视图/帮助分类与访问键。
