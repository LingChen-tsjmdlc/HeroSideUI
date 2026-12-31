# 亮暗模式

`ThemeProvider` 管全局亮暗状态：决定当前用亮色还是暗色、跟随系统还是固定、何时切换，以及把变化广播给已注册的组件；色板、底色、圆角等"取值"由[主题定制](theme-customization.md)在启动时确定。

## 本页内容

- [亮暗模式](#亮暗模式)
  - [本页内容](#本页内容)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [三种模式](#三种模式)
    - [初始模式与运行期切换](#初始模式与运行期切换)
    - [一键切换入口](#一键切换入口)
    - [组件级主题覆盖](#组件级主题覆盖)
    - [跟随系统主题](#跟随系统主题)
    - [全局窗口调色板](#全局窗口调色板)
    - [广播与刷新边界](#广播与刷新边界)
    - [自定义组件接入](#自定义组件接入)
    - [运行期更新](#运行期更新)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [ThemeProvider 属性](#themeprovider-属性)
    - [ThemeProvider 方法](#themeprovider-方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [相关文档](#相关文档)

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Button, HeroSideUIProvider, ThemeProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="auto")

provider = ThemeProvider.instance()
provider.theme_changed.connect(lambda theme: print("当前主题：", theme))

window = QWidget()
layout = QVBoxLayout(window)
button = Button("切换主题")
button.clicked.connect(provider.toggle)
layout.addWidget(button)
window.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与 `provider`。

## 用法

### 三种模式

`mode` 是用户设定的模式，`current_theme` 是当前实际生效的亮暗主题；`auto` 模式下两者可能不同。

```python
print(provider.mode, provider.current_theme)
```

| `mode`  | 实际主题         | 什么时候用                         |
| ------- | ---------------- | ---------------------------------- |
| `auto`  | 跟随系统亮暗设置 | 默认；希望应用与系统一致并实时跟随 |
| `light` | 固定亮色         | 应用只提供亮色外观，或用户手动锁定 |
| `dark`  | 固定暗色         | 应用只提供暗色外观，或用户手动锁定 |

| 属性               | 类型  | 说明                            |
| ------------------ | ----- | ------------------------------- |
| `mode`             | `str` | `auto` / `light` / `dark`，只读 |
| `current_theme`    | `str` | `light` / `dark`，只读          |
| `registered_count` | `int` | 已登记组件数量，只读            |

> 注意：`auto` 模式下系统主题未知时会回退到按应用调色板亮度判断；没有应用实例时按亮色处理。`set_mode()` 只接受三种模式，其它值抛 `ValueError`。

### 初始模式与运行期切换

启动时的初始模式由 `setup(theme=...)` 给出；之后用 `set_mode()` 指定模式、`toggle()` 在亮暗之间反转。

```python
provider.set_mode("light")
provider.set_mode("dark")
provider.toggle()
provider.set_mode("auto")
```

`toggle()` 按 `current_theme` 反转并把模式设为 `light` 或 `dark`，因此一键切换之后会退出 `auto` 模式。

```python
def on_mode(mode):
    print("模式：", mode)

def on_theme(theme):
    print("实际主题：", theme)

provider.mode_changed.connect(on_mode)
provider.theme_changed.connect(on_theme)
provider.set_mode("light")
```

> 注意：`set_mode()` 传入与当前相同的模式时直接返回，不会发信号；`theme_changed` 只在实际主题变化时发出，比如从 `light` 切到 `auto` 而系统当前也是亮色时，不会触发主题变化信号。

### 一键切换入口

`ThemeSwitcher` 是带太阳/月亮图标的按钮，点击即调用 `toggle()`，图标随主题广播同步。

```python
from hero_side_ui import ThemeSwitcher

layout.addWidget(ThemeSwitcher(size="md"))
```

也可以把切换动作接到任意按钮或快捷键上。

```python
from PySide6.QtGui import QShortcut, QKeySequence
from PySide6.QtWidgets import QPushButton

btn = QPushButton("切换")
btn.clicked.connect(provider.toggle)
layout.addWidget(btn)
shortcut = QShortcut(QKeySequence("Ctrl+Shift+D"), window)
shortcut.activated.connect(provider.toggle)
```

> 注意：`clicked` 携带 `checked` 参数，直接连到无参槽时使用 `lambda *_: ...` 形式；`ThemeSwitcher` 自身始终以 `auto` 主题运行，不能把它硬锁到某个模式。

### 组件级主题覆盖

组件的 `theme=` 决定它是否跟随全局广播：`auto` 注册并跟随，`light` / `dark` 硬锁为单个组件的外观。

```python
from hero_side_ui import Button, Card, Text

layout.addWidget(Button("跟随全局", theme="auto"))
layout.addWidget(Button("固定亮色", theme="light", color="primary"))
layout.addWidget(Card(theme="dark"))
layout.addWidget(Text("固定暗色", theme="dark"))
```

运行期用组件自己的 `set_theme()` 切换；切回 `auto` 会重新注册并跟随全局，`light` / `dark` 会注销注册。

```python
following = Button("跟随全局")
following.set_theme("dark")
following.set_theme("auto")
layout.addWidget(following)
```

> 注意：硬锁的组件不参与广播，全局切换时外观保持不变；`ThemeSwitcher` 覆写了 `set_theme()`，传入任何值都按 `auto` 处理。

### 跟随系统主题

`auto` 模式读取系统亮暗设置，并在系统主题变化时自动刷新；切到固定模式后不再响应系统变化。

```python
provider.set_mode("auto")
print(provider.mode, provider.current_theme)
provider.set_mode("dark")   # 此后系统主题变化不影响应用
```

系统检测优先使用 Qt 6.5+ 的配色方案接口，取不到结果时按应用调色板的窗口色亮度判断；支持系统主题变化信号的 Qt 版本上，`auto` 模式会实时跟随。

> 注意：系统主题变化只在 `auto` 模式生效；部分平台或较老 Qt 版本没有系统主题变化信号，此时 `auto` 仍能取到初始值，但不会实时跟随。

### 全局窗口调色板

主题变化时会自动同步 `QApplication` 的窗口底色与窗口文字色，普通 `QWidget` / `QMainWindow` 无需注册也能跟随；可以用三个入口控制这项同步。

```python
provider.set_auto_app_palette(False)   # 不再自动同步全局窗口调色板
provider.set_auto_app_palette(True)    # 恢复并按当前主题立即同步
provider.release_app_palette()         # 停止同步并还原首次改动前的窗口调色板
provider.acquire_app_palette()         # 恢复释放前的同步开关
```

| 方法                            | 效果                                         |
| ------------------------------- | -------------------------------------------- |
| `set_auto_app_palette(enabled)` | 开关自动同步；打开时立即按当前主题同步一次   |
| `release_app_palette()`         | 停止同步，并还原首次改动前的窗口底色与文字色 |
| `acquire_app_palette()`         | 恢复 `release_app_palette()` 之前的开关状态  |

> 注意：释放时只还原窗口底色与窗口文字色这两个角色，宿主后来改动的其他角色保持不变；未改动过调色板时只停止同步。`HeroSideUIProvider.setup()` 会调用 `acquire_app_palette()`，`teardown()` 会撤销应用级设施。

### 广播与刷新边界

主题变化会先同步全局窗口调色板，再广播给已注册组件；可见组件同步更新，滚动视口外的组件分批刷新。

```python
provider.theme_changed.connect(lambda theme: print("广播完成：", theme))
provider.mode_changed.connect(lambda mode: print("模式变化：", mode))
provider.set_mode("dark")
print(provider.registered_count)
```

| 信号            | 载荷  | 触发时机                                     |
| --------------- | ----- | -------------------------------------------- |
| `mode_changed`  | `str` | 模式变化时，载荷为 `auto` / `light` / `dark` |
| `theme_changed` | `str` | 实际主题变化时，载荷为 `light` / `dark`      |

> 注意：广播是分批改写的，信号发出时可见组件已同步；不要假设所有视口外组件在同一帧内完成刷新。`theme_changed` 适合用来更新宿主自己的状态栏、日志或缓存，不应在槽里再次调用 `set_mode()` 造成递归。

### 自定义组件接入

自定义控件要跟随全局主题，需提供 `set_theme(theme)` 并注册；推荐同时提供 `_apply_provider_theme(theme)` 供广播路径使用。

```python
from PySide6.QtWidgets import QLabel
from hero_side_ui import ThemeProvider

class ThemedLabel(QLabel):
    def __init__(self, text=""):
        super().__init__(text)
        self._theme = ThemeProvider.instance().current_theme
        self._paint()

    def set_theme(self, theme):
        self._theme = theme
        self._paint()

    def _apply_provider_theme(self, theme):
        self.set_theme(theme)

    def _paint(self):
        self.setStyleSheet("color: #11181C" if self._theme == "light" else "color: #ECEDEE")

label = ThemedLabel("自定义组件")
ThemeProvider.instance().register(label)
layout.addWidget(label)

print(ThemeProvider.instance().is_registered(label))
ThemeProvider.instance().unregister(label)
```

`peek()` 可以在不触发初始化的前提下取已存在的单例。

```python
existing = ThemeProvider.peek()
if existing is not None:
    print(existing.current_theme, existing.registered_count)
```

> 注意：`register()` 要求控件有 `set_theme()`，否则抛 `TypeError`；登记使用弱引用，控件销毁后自动清理。新登记的控件若已按当前主题构造，不会重复刷新，只有主题确实不一致时才补推一次。

### 运行期更新

模式、组件级覆盖、全局调色板同步与自定义组件登记都可在运行时调整。

```python
provider.set_mode("auto")
provider.toggle()
provider.set_mode("light")
provider.set_auto_app_palette(True)
provider.release_app_palette()
provider.acquire_app_palette()
following.set_theme("auto")
provider.register(label)
provider.unregister(label)
print(provider.mode, provider.current_theme, provider.registered_count)
```

## 行为与边界

- `setup(theme=...)` 设的是初始模式，运行期切换由 `ThemeProvider` 负责；两者不要混用。
- `mode` 是用户设定，`current_theme` 是实际生效的亮暗值；`auto` 模式下由系统决定后者。
- 组件默认 `theme="auto"` 跟随全局；显式 `light` / `dark` 的组件不注册、不参与广播。
- 主题变化时按"全局窗口调色板 → 已注册组件"的顺序刷新，可见组件同步、视口外组件分批。
- `toggle()` 退出 `auto` 模式；`set_mode()` 传相同模式直接返回；`theme_changed` 只在实际主题变化时发出。
- 自动同步全局窗口调色板默认开启，可显式关闭或释放；释放只还原窗口底色与文字色。
- `teardown()` 撤销应用级设施后，`setup()` 可再次调用；运行期切换主题不依赖 `setup()`。

## API

### ThemeProvider 属性

| 属性               | 类型  | 说明                                     |
| ------------------ | ----- | ---------------------------------------- |
| `mode`             | `str` | 当前模式 `auto` / `light` / `dark`，只读 |
| `current_theme`    | `str` | 当前实际主题 `light` / `dark`，只读      |
| `registered_count` | `int` | 已注册组件数量，只读                     |

### ThemeProvider 方法

| 方法                            | 说明                                             |
| ------------------------------- | ------------------------------------------------ |
| `ThemeProvider.instance()`      | 获取全局单例，首次调用触发基础设施启动           |
| `ThemeProvider.peek()`          | 返回已存在的单例，尚未创建时返回 `None`          |
| `set_mode(mode)`                | 设置模式并广播，非法值抛 `ValueError`            |
| `toggle()`                      | 在亮暗间反转并把模式设为 `light` / `dark`        |
| `register(widget)`              | 登记跟随全局主题的控件，控件需有 `set_theme()`   |
| `unregister(widget)`            | 取消登记                                         |
| `is_registered(widget)`         | 返回控件是否已登记                               |
| `set_auto_app_palette(enabled)` | 开关主题变化时自动同步 `QApplication` 窗口调色板 |
| `release_app_palette()`         | 停止同步并还原首次改动前的窗口底色与文字色       |
| `acquire_app_palette()`         | 恢复释放前的同步开关并重新同步                   |

### 信号

| 信号            | 载荷  | 触发时机                                     |
| --------------- | ----- | -------------------------------------------- |
| `mode_changed`  | `str` | 模式变化时，载荷为 `auto` / `light` / `dark` |
| `theme_changed` | `str` | 实际主题变化时，载荷为 `light` / `dark`      |

### 可选值

| 档位表            | 取值                      |
| ----------------- | ------------------------- |
| `mode` / `theme=` | `auto` / `light` / `dark` |
| `current_theme`   | `light` / `dark`          |

## 相关文档

- [主题定制](theme-customization.md)：`HeroSideUIProvider.setup()` 的色板、底色、圆角、阴影、字体与交互开关。
- [`ThemeSwitcher`](../components/theme_switcher.md)：带图标的一键切换按钮。
- [`Text`](../components/text.md)：文字色与字号档位。
