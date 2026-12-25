# ThemeProvider — 全局主题管理器

管理全局 `auto`、`light`、`dark` 模式。初始配色与字体通过[主题定制](theme-customization.md)中的 `HeroSideUIProvider.setup()` 配置。

## 快速开始

已创建 `QApplication` 并调用 `setup()` 后，可在运行期切换主题。

```python
from hero_side_ui import Button, ThemeProvider

provider = ThemeProvider.instance()
button = Button("切换主题")
button.clicked.connect(provider.toggle)

provider.set_mode("dark")
provider.set_mode("auto")
```

## 模式与组件主题

| `mode` | 行为 |
| --- | --- |
| `auto` | 跟随系统亮暗设置，监听系统变化 |
| `light` | 固定亮色 |
| `dark` | 固定暗色 |

组件默认 `theme="auto"` 跟随全局模式。显式 `theme="light"` 或 `theme="dark"` 固定该组件的外观。

```python
from hero_side_ui import Button

button = Button("固定暗色", theme="dark")
button.set_theme("auto")
```

`toggle()` 根据当前实际主题在亮暗之间切换，并将模式设为 `light` 或 `dark`。

## API 参考

### 属性

| 属性 | 类型 | 说明 |
| --- | --- | --- |
| `mode` | `str` | 当前模式，`auto`、`light` 或 `dark`，只读 |
| `current_theme` | `str` | 当前实际主题，`light` 或 `dark`，只读 |
| `registered_count` | `int` | 已登记组件数量，只读 |

### 方法

| 方法 | 说明 |
| --- | --- |
| `ThemeProvider.instance()` | 获取全局单例 |
| `set_mode(mode)` | 设置模式，非法值抛出 `ValueError` |
| `toggle()` | 切换当前亮暗主题 |
| `register(widget)` | 手动登记提供 `set_theme(theme)` 的控件，必要时同步当前主题 |
| `unregister(widget)` | 取消登记 |
| `is_registered(widget)` | 返回控件是否已登记 |

库内组件自动管理登记。登记使用弱引用，销毁后自动清理。

### 信号

| 信号 | 参数 | 触发条件 |
| --- | --- | --- |
| `mode_changed` | `str`，`auto`、`light` 或 `dark` | 模式改变 |
| `theme_changed` | `str`，`light` 或 `dark` | 实际主题改变 |

可见组件在切换时同步更新，视口外组件分批刷新。

## 示例

带太阳、月亮图标的切换按钮见[ThemeSwitcher](theme_switcher.md)。
