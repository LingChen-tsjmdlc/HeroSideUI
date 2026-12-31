# SystemTray —— 系统托盘

`SystemTray` 包装 `QSystemTrayIcon`，负责图标注入、点击触发器分发与托盘菜单弹出；菜单内容复用 `ContextMenu` 的数据结构，并按平台选择原生菜单或 HeroSideUI 自绘菜单。

## 本页内容

- [SystemTray —— 系统托盘](#systemtray--系统托盘)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [图标与提示](#图标与提示)
    - [菜单数据](#菜单数据)
    - [快捷菜单绑定](#快捷菜单绑定)
    - [触发器与动作绑定](#触发器与动作绑定)
    - [自建菜单外观](#自建菜单外观)
    - [菜单风格](#菜单风格)
    - [悬停预览](#悬停预览)
    - [显隐与平台可用性](#显隐与平台可用性)
    - [菜单项动作与触发信号](#菜单项动作与触发信号)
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
from hero_side_ui import ContextMenu, SystemTray
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication
from hero_side_ui import HeroSideUIProvider, SystemTray

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

_ITEMS = [
    {"key": "open", "content": "打开主窗口", "shortcut": ["ctrl", "O"]},
    {"key": "quit", "content": "退出", "color": "danger", "show_divider": True},
]

tray = SystemTray(icon="mdi:home", tooltip="HeroSideUI", items=_ITEMS)
tray.triggered.connect(lambda name: print(name))
tray.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app`、`tray` 与 `_ITEMS`。退出程序前请调用 `tray.hide()`，避免系统托盘残留图标。

## 用法

### 图标与提示

`icon` 默认 `None`，取 Iconify 名、内置图标名或文件路径，`None` 时用内置品牌图标；`tooltip` 默认 `None`，为系统原生悬浮提示文字。运行期用 `set_icon()` / `set_tooltip()` 修改，传 `None` 分别恢复品牌图标、清除提示。

```python
for source in (None, "mdi:home", "mdi:bell-outline"):
    t = SystemTray(icon=source, tooltip="托盘示例")
    print(t.is_available())

tray.set_icon("mdi:palette-outline")
tray.set_tooltip("已切换图标")
tray.set_icon(None)
tray.set_tooltip(None)
```

### 菜单数据

`items` 默认 `None`，格式与 `ContextMenu` 一致：菜单项或分组序列，可用 `key`、`content`、`description`、`icon`、`shortcut`、`children`、`is_disabled`、`color`、`show_divider` 等字段。也可以用 `menu=` 直接传入自建 `ContextMenu` 实例，二者同传时以 `menu` 为准并给出告警。运行期用 `set_items()` 重建内容，`menu()` / `native_menu()` 分别取回自绘菜单与原生菜单实例。

```python
from PySide6.QtWidgets import QApplication

grouped = [
    {"key": "open", "content": "打开主窗口", "icon": "mdi:window-open", "shortcut": ["ctrl", "O"]},
    {"key": "theme", "content": "主题", "children": [
        {"key": "light", "content": "浅色"},
        {"key": "dark", "content": "深色", "show_divider": True},
    ]},
    {"key": "quit", "content": "退出", "color": "danger", "show_divider": True},
]

t = SystemTray(items=grouped)
t.show()
t.set_items(_ITEMS)

external = ContextMenu(items=grouped)
t2 = SystemTray(menu=external, items=grouped)
print(t2.menu() is external)
```

> 注意：菜单来自 `menu=` 实例时，`set_items()` 抛 `RuntimeError`，内容由调用方自行管理。

### 快捷菜单绑定

`menu_on` 默认 `"right"`，取 `left` / `right` / `both` / `None`，把对应单击自动绑定到 `"open_menu"`；`None` 表示交给 `bind()` 自行接管。原生菜单风格下该参数不参与默认绑定。

```python
for on in ("left", "right", "both"):
    t = SystemTray(items=_ITEMS, menu_on=on)
    print(t.bindings())

t = SystemTray(items=_ITEMS, menu_on=None)
t.bind("left", "open_menu")
t.show()
```

### 触发器与动作绑定

`binds` 默认 `None`，是触发器到动作的初始绑定表，等价于逐个调用 `bind()`。触发器语法为 `[修饰键+]按键[@双击]`：按键取 `left` / `right` / `middle`，修饰键取 `ctrl` / `shift` / `alt` 且可组合，`@double` 表示双击；大小写不敏感，规范化后统一小写并按 `ctrl`、`shift`、`alt` 排序。动作取 `"open_menu"`、`"none"` 或任意可调用对象；原生风格额外支持 `menu:<key>` 形式的菜单项动作。运行期用 `bind()` / `unbind()` 增删，`bindings()` 返回只读快照。

```python
def on_left():
    print("左键单击")

def on_double():
    print("双击")

t = SystemTray(
    items=_ITEMS,
    binds={
        "left": on_left,
        "ctrl+shift+right": "open_menu",
        "middle": "none",
        "right": "open_menu",
        "left@double": on_double,
    },
)
t.bind("alt+middle", "open_menu")
t.unbind("middle")
t.bind("menu:open", on_left)
print(t.bindings())
```

> 注意：菜单非空时，`left` 或 `right` 的单击绑定中必须至少有一个 `"open_menu"`，否则守卫校验抛 `ValueError`；仅中键或纯双击入口不算数。

### 自建菜单外观

`menu_size` 默认 `"sm"`，是组件自建菜单的尺寸档位；`menu_shortcut_labels` 默认 `False`，为 `True` 时数组快捷键以可读文字名渲染，否则用符号或图标形态。两者只对自建菜单生效：传入 `menu=` 实例时档位归调用方管，原生菜单恒为符号形态。

```python
for size in ("sm", "md", "lg"):
    for labels in (False, True):
        t = SystemTray(items=_ITEMS, menu_size=size, menu_shortcut_labels=labels)
        print(t.menu())
```

### 菜单风格

`menu_style` 默认 `"auto"`，取 `auto` / `native` / `custom`：`auto` 在 macOS 与 Linux 走系统原生菜单、Windows 走 HeroSideUI 自绘菜单；`native` 强制原生菜单；`custom` 恒用自绘菜单。`default_menu_style()` 返回当前平台默认风格，`menu_style()` 返回构造后生效的风格（构造后固定，不做运行时切换）。

```python
for style in ("auto", "native", "custom"):
    if style == "native" and SystemTray.default_menu_style() == "custom":
        continue
    t = SystemTray(items=_ITEMS, menu_style=style)
    print(t.menu_style(), t.menu(), t.native_menu())

print(SystemTray.default_menu_style(), tray.menu_style())
```

> 注意：`native` 仅在 macOS / Linux 支持，Windows 上传入会告警并回退 `auto`；Linux 下右键由桌面面板代理，自绘菜单路径右键无法弹出。

### 悬停预览

`preview` 默认 `None`，接收文字或任意控件，悬停托盘图标后以 `Popover` 气泡弹出；传入内容会清空系统原生 `tooltip`，仍想保留原生提示就不要传 `preview`、只设 `tooltip`。运行期用 `set_preview()` 修改（传 `None` 恢复原生提示行为），`close_preview()` 立即关闭，`preview_visible()` 查询当前是否显示。

```python
from PySide6.QtWidgets import QLabel

for value in (None, "悬停托盘图标时显示", QLabel("自定义预览控件")):
    t = SystemTray(tooltip="原生提示", preview=value)
    t.show()
    print(t.preview_visible())

tray.set_preview("后台同步已开启")
tray.close_preview()
tray.set_preview(None)
```

### 显隐与平台可用性

`is_available()` 预检系统是否支持托盘；`show()` 挂载图标、`hide()` 撤下图标，`is_visible()` 读取挂载状态。系统不支持托盘时 `show()` 只发告警不崩溃。

```python
if SystemTray.is_available():
    tray.show()
    print(tray.is_visible())
    tray.hide()
    print(tray.is_visible())
    tray.show()
```

### 菜单项动作与触发信号

自绘菜单的菜单项动作用 `menu().action` 信号接住；原生菜单未绑定 `menu:<key>` 回调时，统一由 `triggered` 携带 `menu:<key>` 发出。`triggered` 也是未绑定触发器的统一出口，载荷为规范化描述符。

```python
def on_action(key):
    print("菜单项：", key)

def on_triggered(name):
    print("触发器：", name)

tray.menu().action.connect(on_action)
tray.triggered.connect(on_triggered)
tray.bind("menu:quit", lambda: print("退出"))
```

### 运行期更新

图标、提示、菜单内容、预览、触发器绑定与主题都有对应的运行期入口；`set_theme()` 是 `ThemeProvider` 的注册入口，主题变化时重渲染托盘图标。

```python
tray.set_icon("mdi:home")
tray.set_tooltip("HeroSideUI 托盘")
tray.set_items(_ITEMS)
tray.set_preview("后台同步已开启")
tray.bind("ctrl+left", "open_menu")
tray.unbind("ctrl+left")
tray.set_theme("dark")
tray.close_preview()
```

## 状态、键盘与焦点

- 托盘图标由操作系统绘制，组件本身不是 `QWidget`，没有 Qt 焦点链；点击通过 `QSystemTrayIcon.activated` 进入分发。
- 激活原因映射为 `left`（单击/双击）、`right`、`middle`，并在事件到达时快照 `ctrl` / `shift` / `alt` 修饰键，组合成规范化描述符。
- 只有绑定了 `@double` 的按键才进入双击判别：同按键同修饰键的第二次点击合成双击，超时按单击派发，修饰键不同的第二次点击不合并。
- 自绘菜单在激活模式下接管焦点，点击应用外部区域触发失活关闭；Windows 下另有菜单外鼠标按下监视补齐那些不会抢前台的窗口。
- 原生菜单会话与悬停预览互斥：菜单弹出时关闭预览，会话结束前不再弹预览。

## 行为与边界

- `menu_on` / `menu_style` 非法值抛 `ValueError`；`binds` 的键或动作类型非法抛 `TypeError` / `ValueError`；菜单入口守卫失败抛 `ValueError`。
- `menu` 与 `items` 同传时以 `menu` 为准并告警；原生风格下 `menu=` 实例被忽略并告警，原生菜单由 `items` 数据树转换而来。
- 原生风格中 macOS 点击图标由系统消费用于弹菜单；一旦绑定 `left` / `right` 单击触发器就卸载原生菜单，把点击还给触发器。Linux 的右键恒由面板代理消费，`right` 绑定收不到。
- `menu_style="native"` 在 Windows 上回退 `auto` 并告警；`menu_style="custom"` 在 Linux 下右键路径被面板拦截，无法弹出自绘菜单。
- `set_items()` 在原生风格下会清空缓存并按需重建原生菜单；在外部 `menu=` 实例下抛 `RuntimeError`。
- 传入 `preview` 会清空原生 tooltip；图标收在未展开的溢出区时几何无效，此时跳过悬停预览。
- 组件继承 `QObject`，使用前需创建 `QApplication`；`parent` 决定生命周期归属，程序退出前应调用 `hide()`。

## API

### 构造参数

| 参数                   | 类型                     | 默认值    | 说明                                   |
| ---------------------- | ------------------------ | --------- | -------------------------------------- |
| `icon`                 | `IconSource \| None`     | `None`    | 图标名或路径，`None` 用内置品牌图标    |
| `tooltip`              | `str \| None`            | `None`    | 系统原生悬浮提示                       |
| `items`                | `list[dict] \| None`     | `None`    | 菜单项或分组序列，格式同 `ContextMenu` |
| `menu`                 | `ContextMenu \| None`    | `None`    | 自建菜单实例，与 `items` 二选一        |
| `menu_on`              | `str \| None`            | `"right"` | `left` / `right` / `both` / `None`     |
| `binds`                | `dict \| None`           | `None`    | 触发器到动作的初始绑定表               |
| `menu_size`            | `str`                    | `"sm"`    | 自建菜单尺寸档位                       |
| `menu_shortcut_labels` | `bool`                   | `False`   | 数组快捷键是否用可读文字名渲染         |
| `menu_style`           | `str`                    | `"auto"`  | `auto` / `native` / `custom`           |
| `preview`              | `str \| QWidget \| None` | `None`    | 悬停弹出的预览内容                     |
| `parent`               | `QObject \| None`        | `None`    | 生命周期所有者                         |

`icon`、`tooltip`、`items` 为位置参数，其余均为仅关键字参数。

### 公共方法

| 方法                                                                                                             | 所属类                | 说明                                 |
| ---------------------------------------------------------------------------------------------------------------- | --------------------- | ------------------------------------ |
| `is_available()`                                                                                                 | `SystemTray`          | 预检当前系统是否支持托盘（静态方法） |
| `default_menu_style()`                                                                                           | `SystemTray`          | 当前平台默认菜单风格（静态方法）     |
| `menu_style()`                                                                                                   | `SystemTray`          | 读取生效的菜单风格                   |
| `show()` / `hide()` / `is_visible()`                                                                             | `SystemTray`          | 挂载、撤下与读取挂载状态             |
| `set_icon(icon)` / `set_tooltip(text)`                                                                           | `SystemTray`          | 更换图标与提示                       |
| `set_preview(value)` / `close_preview()` / `preview_visible()`                                                   | `SystemTray`          | 预览内容的设置、关闭与状态查询       |
| `set_items(items)`                                                                                               | `SystemTray`          | 重建菜单内容并重跑守卫               |
| `menu()` / `native_menu()`                                                                                       | `SystemTray`          | 取回自绘菜单或原生菜单实例           |
| `bind(trigger, action)` / `unbind(trigger)` / `bindings()`                                                       | `SystemTray`          | 绑定、解绑与只读快照                 |
| `set_theme(theme)`                                                                                               | `SystemTray`          | 主题变化时重渲染托盘图标             |
| `click(trigger, supports_double)`                                                                                | `DoubleClickResolver` | 提交一次点击并判别单击或双击         |
| `set_double_interval(interval_ms)` / `cancel_pending(key)` / `pending_triggers()` / `take_recent_double(single)` | `DoubleClickResolver` | 判别窗口时长、待定点击与双击去重     |

### 信号

| 信号        | 载荷  | 触发时机                                                                                          |
| ----------- | ----- | ------------------------------------------------------------------------------------------------- |
| `triggered` | `str` | 未绑定触发器被触发，或原生菜单项激活且未绑定 `menu:<key>` 回调；载荷为规范化描述符或 `menu:<key>` |
| `action`    | `str` | 自绘菜单项激活，经 `menu()` 实例连接，载荷为菜单项 `key`                                          |

### 可选值

| 档位表         | 取值                                  |
| -------------- | ------------------------------------- |
| `menu_on`      | `left` / `right` / `both` / `None`    |
| `menu_style`   | `auto` / `native` / `custom`          |
| 触发器按键     | `left` / `right` / `middle`           |
| 触发器修饰键   | `ctrl` / `shift` / `alt`              |
| 触发器点击次数 | 单击（省略） / `@double`              |
| 绑定动作       | `"open_menu"` / `"none"` / 可调用对象 |

## 运行示例

- [`examples/system_tray/demo.py`](../../examples/system_tray/demo.py)：托盘挂载、触发器绑定、菜单项动作、悬停预览与平台菜单风格切换。
- [`examples/system_tray/probe_tray_env.py`](../../examples/system_tray/probe_tray_env.py)：托盘环境探测。
