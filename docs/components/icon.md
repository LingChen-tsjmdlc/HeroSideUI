# Icon —— 图标

`Icon` 是 `pyside-iconify` 的 `IconWidget` 子类，加上内置 SVG 资源、HeroUI 颜色/尺寸 token 与局部主题支持；渲染、加载信号、hover 与动画仍由依赖库提供。

## 本页内容

- [Icon —— 图标](#icon--图标)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [图标来源](#图标来源)
    - [尺寸](#尺寸)
    - [颜色与颜色 Token](#颜色与颜色-token)
    - [主题专用色与悬停色](#主题专用色与悬停色)
    - [不透明度与显式宽高](#不透明度与显式宽高)
    - [旋转与翻转](#旋转与翻转)
    - [旋转动画与持续旋转](#旋转动画与持续旋转)
    - [动画类型与速度](#动画类型与速度)
    - [附加样式与备用图标](#附加样式与备用图标)
    - [禁用与局部主题](#禁用与局部主题)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

图标渲染依赖 `pyside-iconify`，已包含在组件库依赖中；内置图标断网也可用，未内置的 Iconify 名走依赖库加载路径。

```python
from hero_side_ui import Icon
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Icon

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
layout.addWidget(Icon("heroicons--check-solid", size="lg", color="success"))

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 图标来源

`icon` 是唯一位置参数，接受内置图标名、Iconify 名（如 `mdi:home`）或本地 SVG 路径；运行期用 `set_icon()`（等价 `setIcon()`）更换，内部先按 HeroSideUI 规则解析来源。

```python
for name in ("heroicons--eye-solid", "heroicons--check-solid",
             "flowbite--sun-solid", "ri--moon-clear-fill"):
    layout.addWidget(Icon(name, size=32))
layout.addWidget(Icon("mdi:home", size=32, color="primary"))
ic = Icon("heroicons--eye-solid")
ic.set_icon("heroicons--check-solid")
print(ic.has_cached_data())
```

### 尺寸

`size` 默认 `md`，可取 `sm` / `md` / `lg` 三档（16px / 24px / 32px）、数字像素或 `"48px"` 这样的字符串；`width` / `height` 可显式指定宽高。运行期用 `set_size()`（等价 `setSize()`）。

```python
for s in ("sm", "md", "lg", "48px", 40):
    layout.addWidget(Icon("heroicons--eye-solid", size=s, color="primary"))
layout.addWidget(Icon("heroicons--star-solid", width=40, height=40))
```

### 颜色与颜色 Token

`color` 默认 `None`，接受 HeroUI 语义色 token（`primary` / `secondary` / `success` / `warning` / `danger` / `default`）、`色名-色阶` token（如 `danger-500`）或原始颜色值；色阶不在调色板时抛 `ValueError`。运行期用 `set_color()`（等价 `setColor()`）。

```python
for c in ("primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Icon("heroicons--check-solid", color=c, size="lg"))
for c in ("default-500", "primary-300", "danger-500"):
    layout.addWidget(Icon("heroicons--star-solid", color=c, size="lg"))
layout.addWidget(Icon("heroicons--star-solid", color="#006FEE", size="lg"))
```

> 注意：token 未带色阶时取 500 档；`theme` 非法或颜色 token 色阶不存在都会抛 `ValueError`。

### 主题专用色与悬停色

`color_light_theme` / `color_dark_theme` 分别指定亮/暗主题下的主色，`hover_color` 指定悬停色，`hover_color_light_theme` / `hover_color_dark_theme` 是对应主题下的悬停色；都支持颜色 token。运行期可用 `setColorLightTheme()` / `setColorDarkTheme()`。

```python
layout.addWidget(Icon("heroicons--eye-solid", size="lg",
                      color_light_theme="primary-500",
                      color_dark_theme="primary-300"))
layout.addWidget(Icon("heroicons--eye-solid", size="lg",
                      hover_color="primary",
                      hover_color_light_theme="primary-400",
                      hover_color_dark_theme="primary-300"))
```

### 不透明度与显式宽高

`opacity` 默认 `None`，`width` / `height` 默认 `None`（由 `size` 决定）；`qss` 可附加样式表。

```python
for o in (1.0, 0.6, 0.3):
    layout.addWidget(Icon("heroicons--eye-solid", size="lg", opacity=o))
layout.addWidget(Icon("heroicons--eye-solid", width=48, height=32,
                      qss="background: transparent;"))
```

### 旋转与翻转

`rotate` 默认 0，`rotate_overflow` 默认 `False`（允许旋转溢出边界），`h_flip` / `v_flip` 默认 `False` 控制水平/垂直翻转。

```python
for angle in (0, 45, 90, 180):
    layout.addWidget(Icon("heroicons--arrow-right-solid", size="lg", rotate=angle))
for flip in ("h_flip", "v_flip"):
    layout.addWidget(Icon("heroicons--arrow-right-solid", size="lg", **{flip: True}))
```

### 旋转动画与持续旋转

`spin` 默认 `False`，为 `True` 时持续旋转；`spin_period` 控制旋转周期，`autoplay` 默认 `True` 决定是否自动播放，`speed` 默认 1.0 是动画速度倍率。

```python
layout.addWidget(Icon("heroicons--arrow-path-solid", size="lg", spin=True))
layout.addWidget(Icon("heroicons--arrow-path-solid", size="lg", spin=True,
                      spin_period=2.0, autoplay=True, speed=0.5))
```

### 动画类型与速度

`animation` 指定动画类型（如 `spin` / `pulse`），`animation_period` 是动画周期，`animation_depth` 是动画幅度；这些由 `pyside-iconify` 驱动。

```python
layout.addWidget(Icon("heroicons--clock", animation="spin", size="lg", color="primary"))
layout.addWidget(Icon("heroicons--check-solid", animation="pulse", size="lg",
                      color="success", animation_period=1.5, animation_depth=0.4))
```

### 附加样式与备用图标

`qss` 附加样式表；`fallback` 是加载失败时的备用图标，默认哨兵值表示未指定。

```python
layout.addWidget(Icon("mdi:unknown-icon", size="lg",
                      fallback="heroicons--question-mark-circle-solid"))
```

### 禁用与局部主题

`is_disabled` 默认 `False`；`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`，也可固定局部主题。运行期用 `set_theme()` 切换并维护注册状态。

```python
layout.addWidget(Icon("heroicons--eye-solid", size="lg", is_disabled=True))
for t in ("auto", "light", "dark"):
    layout.addWidget(Icon("heroicons--eye-solid", size="lg", theme=t))
```

### 运行期更新

来源、尺寸、颜色与主题都能运行期修改，无需重建图标。

```python
ic = Icon("heroicons--eye-solid")
ic.set_icon("heroicons--check-solid")
ic.set_size("lg")
ic.set_color("success")
ic.set_theme("dark")
```

## 状态、键盘与焦点

- 组件是展示型 `IconWidget`，无键盘焦点；hover、加载信号与动画由 `pyside-iconify` 提供。
- `has_cached_data()` 检查当前图标的数据是否已加载到图标注册表；`paintEvent()` 在绘制前恢复内置资源登记再交给父类绘制。
- `theme="auto"` 时注册到 `ThemeProvider`，全局亮暗切换会按主题专用色重算着色。
- 未内置的 Iconify 名走依赖库正常加载路径，加载失败时可用 `fallback` 提供备用图标。

## 行为与边界

- `icon` 是唯一位置参数，其余均为仅关键字参数。
- `theme` 非法或颜色 token 色阶不存在时抛 `ValueError`；token 未带色阶时取 500 档。
- `size` 的档位来自 `ICON_SIZES`（`sm` 16 / `md` 24 / `lg` 32），也接受数字或像素字符串；`width` / `height` 显式覆盖。
- 内置 SVG 资源断网可用；`IconSource` 的来源解析由 `hero_side_ui.icons` 统一处理。
- 现有组件（如 `Button`）复用同一图标入口，`Icon` 只是带 token 与局部主题的 `IconWidget` 子类。

## API

### 构造参数

| 参数                                                 | 类型         | 默认值   | 说明                                              |
| ---------------------------------------------------- | ------------ | -------- | ------------------------------------------------- |
| `icon`                                               | `IconSource` | 必填     | 内置名 / Iconify 名 / 本地 SVG 路径，唯一位置参数 |
| `size`                                               | `str \| int` | `"md"`   | `sm` / `md` / `lg` 或像素值                       |
| `color`                                              | —            | `None`   | 主色，支持 HeroUI token 与色阶 token              |
| `color_light_theme` / `color_dark_theme`             | —            | `None`   | 亮/暗主题专用主色                                 |
| `hover_color`                                        | —            | `None`   | 悬停主色                                          |
| `hover_color_light_theme` / `hover_color_dark_theme` | —            | `None`   | 亮/暗主题专用悬停色                               |
| `opacity`                                            | —            | `None`   | 不透明度                                          |
| `width` / `height`                                   | —            | `None`   | 显式宽高                                          |
| `rotate`                                             | —            | `0`      | 旋转角度                                          |
| `rotate_overflow`                                    | `bool`       | `False`  | 允许旋转溢出边界                                  |
| `spin`                                               | `bool`       | `False`  | 持续旋转                                          |
| `spin_period`                                        | —            | `None`   | 旋转周期                                          |
| `animation`                                          | —            | `None`   | 动画类型                                          |
| `animation_period` / `animation_depth`               | —            | `None`   | 动画周期 / 幅度                                   |
| `autoplay`                                           | `bool`       | `True`   | 是否自动播放                                      |
| `speed`                                              | `float`      | `1.0`    | 动画速度倍率                                      |
| `h_flip` / `v_flip`                                  | `bool`       | `False`  | 水平 / 垂直翻转                                   |
| `qss`                                                | —            | `None`   | 附加样式表                                        |
| `fallback`                                           | —            | 未指定   | 加载失败时的备用图标                              |
| `is_disabled`                                        | `bool`       | `False`  | 禁用                                              |
| `theme`                                              | `str`        | `"auto"` | `auto` / `light` / `dark`，非法抛 `ValueError`    |
| `parent`                                             | —            | `None`   | Qt 父对象                                         |

除 `icon` 外均为仅关键字参数。

### 公共方法

| 方法                                                     | 所属类 | 说明                                |
| -------------------------------------------------------- | ------ | ----------------------------------- |
| `set_icon(icon)` / `setIcon(icon)`                       | `Icon` | 按 HeroSideUI 规则解析来源后换图标  |
| `set_size(size)` / `setSize(size)`                       | `Icon` | 支持尺寸 token                      |
| `set_color(color)` / `setColor(color)`                   | `Icon` | 支持 HeroUI 颜色 token              |
| `setColorLightTheme(color)` / `setColorDarkTheme(color)` | `Icon` | 主题专用色，支持 token              |
| `set_theme(theme)`                                       | `Icon` | 切换主题并维护 `ThemeProvider` 注册 |
| `has_cached_data()`                                      | `Icon` | 当前图标数据是否已加载              |
| `paintEvent(event)`                                      | `Icon` | 绘制前恢复内置资源登记              |

### 可选值

| 档位表       | 取值                                                                   |
| ------------ | ---------------------------------------------------------------------- |
| `ICON_SIZES` | `sm` 16px / `md` 24px / `lg` 32px                                      |
| 语义色 token | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| 色阶 token   | `色名-色阶`，如 `primary-300`；省略色阶取 500                          |
| `theme`      | `auto` / `light` / `dark`                                              |
| `animation`  | 由 `pyside-iconify` 提供，如 `spin` / `pulse`                          |

## 运行示例

- [`examples/icon/demo.py`](../../examples/icon/demo.py)：内置图标、颜色 token、尺寸档位、hover / 禁用 / 局部主题、动画，以及与原生 `IconWidget` 的在线图标对比。
