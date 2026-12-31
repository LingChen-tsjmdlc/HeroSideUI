# ThemeSwitcher —— 主题切换器

`ThemeSwitcher` 是内嵌太阳/月亮图标的圆形按钮，点击调用 `ThemeProvider` 切换全局亮暗主题，图标随主题广播同步；可自定义图标、图标颜色、图标尺寸与按钮外观档位。

## 本页内容

- [ThemeSwitcher —— 主题切换器](#themeswitcher--主题切换器)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [亮暗图标](#亮暗图标)
    - [图标颜色](#图标颜色)
    - [图标尺寸](#图标尺寸)
    - [按钮外观](#按钮外观)
    - [主题联动](#主题联动)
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
from hero_side_ui import ThemeProvider, ThemeSwitcher
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication
from hero_side_ui import HeroSideUIProvider, ThemeProvider, ThemeSwitcher

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

switcher = ThemeSwitcher(size="md")
ThemeProvider.instance().theme_changed.connect(lambda theme: print("当前主题：", theme))
switcher.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app` 与 `switcher`。

## 用法

### 亮暗图标

`sun_icon` 与 `moon_icon` 分别默认内置太阳、月亮图标名，可换成其它内置图标名或 SVG 文件路径；亮色主题显示太阳图标，暗色主题显示月亮图标。运行期用 `set_sun_icon()` / `set_moon_icon()` 修改。

```python
for sun, moon in (
    ("flowbite--sun-solid", "ri--moon-clear-fill"),
    ("heroicons--sun-solid", "heroicons--moon-solid"),
):
    s = ThemeSwitcher(sun_icon=sun, moon_icon=moon)
    s.show()

switcher.set_sun_icon("heroicons--sun-solid")
switcher.set_moon_icon("heroicons--moon-solid")
```

### 图标颜色

`sun_color` 与 `moon_color` 默认分别为金黄、月光蓝，接收十六进制字符串或 `QColor`。运行期用 `set_sun_color()` / `set_moon_color()` 修改。

```python
from PySide6.QtGui import QColor

for sun, moon in (
    ("#F5A524", "#7DD3FC"),
    ("#FF8800", QColor("teal")),
):
    s = ThemeSwitcher(sun_color=sun, moon_color=moon)
    s.show()

switcher.set_sun_color("#FF8800")
switcher.set_moon_color(QColor("#7DD3FC"))
```

### 图标尺寸

`icon_size` 默认 `None`，按 `size` 档位选取默认像素尺寸；传入整数可显式指定。运行期用 `set_icon_size()` 修改。

```python
for px in (None, 12, 18, 26):
    s = ThemeSwitcher(icon_size=px)
    s.show()

switcher.set_icon_size(22)
```

### 按钮外观

`variant` 默认 `"flat"`，`color` 默认 `"default"`，`size` 默认 `"md"`，`radius` 默认 `"full"`（圆形）；取值与 `Button` 一致。图标按钮强制 `icon_only=True`，不显示文字。

```python
for v in ("solid", "bordered", "flat", "light", "faded", "shadow", "ghost"):
    s = ThemeSwitcher(variant=v)
    s.show()

for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    s = ThemeSwitcher(color=c)
    s.show()

for size in ("sm", "md", "lg", "xl"):
    s = ThemeSwitcher(size=size)
    s.show()

for r in (None, "none", "sm", "md", "lg", "full"):
    s = ThemeSwitcher(radius=r)
    s.show()
```

### 主题联动

点击按钮会调用 `ThemeProvider.instance().toggle()` 切换全局主题，所有 `theme="auto"` 的组件一起跟随；`set_theme()` 被覆写为始终走 `auto` 路径并刷新图标，不能把按钮锁在某个主题上。

```python
from hero_side_ui import ThemeProvider

provider = ThemeProvider.instance()
provider.theme_changed.connect(lambda theme: print("主题变为：", theme))
switcher.set_theme("dark")
print(provider.current_theme)
```

### 运行期更新

图标、图标颜色、图标尺寸与主题刷新入口都可在运行时调用，改动后立即重绘当前主题对应的图标。

```python
switcher.set_sun_icon("flowbite--sun-solid")
switcher.set_moon_icon("ri--moon-clear-fill")
switcher.set_sun_color("#F5A524")
switcher.set_moon_color("#7DD3FC")
switcher.set_icon_size(18)
switcher.set_theme("auto")
```

## 状态、键盘与焦点

- 组件继承 `Button`，保留按钮的悬停、按压、焦点与键盘激活行为，点击后由 `clicked` 触发主题切换。
- 主题广播到达时先更新按钮自身的亮暗样式，再按当前主题重新加载太阳或月亮图标。
- 同一窗口中放多个 `ThemeSwitcher`，任意一次切换都会让所有实例同步刷新图标。

## 行为与边界

- `icon_only` 强制为 `True`，`theme` 固定为 `auto`；`set_theme()` 忽略传入值，始终调用父类 `set_theme("auto")` 并刷新图标。
- `icon_size=None` 时按 `size` 取默认像素尺寸，未知尺寸档位使用兜底值；显式传入整数后 `setIconSize()` 与图标一起刷新。
- `sun_color` / `moon_color` 传入字符串时统一转成 `QColor`，`QColor` 直接沿用。
- 图标来源可以是内置图标名或 SVG 文件路径，颜色参数作用于图标着色而非按钮背景。
- 组件本身不发出额外信号；`clicked` 等沿用 `Button` 原生信号，主题变化由 `ThemeProvider.theme_changed` 观察。

## API

### 构造参数

| 参数         | 类型              | 默认值                  | 说明                                   |
| ------------ | ----------------- | ----------------------- | -------------------------------------- |
| `sun_icon`   | `str`             | `"flowbite--sun-solid"` | 亮色模式图标名或 SVG 路径              |
| `moon_icon`  | `str`             | `"ri--moon-clear-fill"` | 暗色模式图标名或 SVG 路径              |
| `sun_color`  | `str \| QColor`   | `"#F5A524"`             | 太阳图标颜色                           |
| `moon_color` | `str \| QColor`   | `"#7DD3FC"`             | 月亮图标颜色                           |
| `icon_size`  | `int \| None`     | `None`                  | 图标像素尺寸，未传时按 `size` 选默认值 |
| `variant`    | `str`             | `"flat"`                | 按钮变体                               |
| `color`      | `str`             | `"default"`             | 按钮语义色                             |
| `size`       | `str`             | `"md"`                  | 按钮尺寸档位                           |
| `radius`     | `str \| None`     | `"full"`                | 按钮圆角档位                           |
| `parent`     | `QObject \| None` | `None`                  | Qt 父对象                              |

### 公共方法

| 方法                                                         | 所属类          | 说明                         |
| ------------------------------------------------------------ | --------------- | ---------------------------- |
| `set_sun_icon(name_or_path)` / `set_moon_icon(name_or_path)` | `ThemeSwitcher` | 设置亮暗模式图标             |
| `set_sun_color(color)` / `set_moon_color(color)`             | `ThemeSwitcher` | 设置图标颜色                 |
| `set_icon_size(size_px)`                                     | `ThemeSwitcher` | 设置图标像素尺寸             |
| `set_theme(theme)`                                           | `ThemeSwitcher` | 强制按 `auto` 运行并刷新图标 |

其余 `set_color()` / `set_variant()` / `set_size()` / `set_radius()` 等沿用 `Button` 原生 API。

### 信号

| 信号            | 载荷   | 触发时机                                           |
| --------------- | ------ | -------------------------------------------------- |
| `clicked`       | `bool` | 点击按钮时（`Button` 原生信号），内部据此切换主题  |
| `theme_changed` | `str`  | `ThemeProvider` 全局主题变化时，可用于观察切换结果 |

### 可选值

| 档位表    | 取值                                                                   |
| --------- | ---------------------------------------------------------------------- |
| `variant` | `solid` / `bordered` / `flat` / `light` / `faded` / `shadow` / `ghost` |
| `color`   | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `size`    | `sm` / `md` / `lg` / `xl`                                              |
| `radius`  | `none` / `sm` / `md` / `lg` / `full` / `None`                          |

## 运行示例

- [`examples/theme_toggle/demo.py`](../../examples/theme_toggle/demo.py)：一键切换全局亮暗主题，对比跟随 `auto` 的组件与硬锁主题的组件。
