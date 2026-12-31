# Skeleton —— 骨架屏

`Skeleton` 是 HeroUI 风格骨架屏：未加载时显示扫光骨架层，`is_loaded` 切换时在骨架层与内容层之间交叉淡入淡出；传入 `child` 时自动匹配内容形状，也可以独立设置尺寸作为占位块使用。

## 本页内容

- [Skeleton —— 骨架屏](#skeleton--骨架屏)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [内容层与形状](#内容层与形状)
    - [加载态切换](#加载态切换)
    - [圆角](#圆角)
    - [动画开关](#动画开关)
    - [主题与自定义样式](#主题与自定义样式)
    - [独立占位块](#独立占位块)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import Skeleton
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Skeleton

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
content = QWidget()
content.setFixedHeight(96)
content.setStyleSheet("background-color: #d4d4d8; border-radius: 8px;")
skeleton = Skeleton(child=content, radius="lg")
layout.addWidget(skeleton)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 内容层与形状

`child` 是内容层承载的子控件，默认 `None`；传入时骨架自动匹配内容形状（尺寸、圆角由内置内容布局决定），运行期用 `set_child()` 清空内容层并挂入新控件。

```python
from PySide6.QtWidgets import QWidget

img = QWidget()
img.setFixedHeight(96)
img.setStyleSheet("background-color: #d4d4d8; border-radius: 8px;")
s = Skeleton(child=img)
layout.addWidget(s)
new_content = QWidget()
new_content.setFixedHeight(64)
s.set_child(new_content)
```

### 加载态切换

`is_loaded` 默认 `False`；为真时骨架层初始透明度为 0、内容层为 1，为假且未禁用动画时启动扫光。`set_loaded()` 在骨架层与内容层之间做交叉淡入淡出，`is_loaded()` 读取状态。

```python
for flag in (False, True):
    layout.addWidget(Skeleton(child=QWidget(), is_loaded=flag))
skeleton.set_loaded(True)
print(skeleton.is_loaded())
skeleton.set_loaded(False)
```

```python
from hero_side_ui import Button

btn = Button("切换加载态")
btn.clicked.connect(lambda: skeleton.set_loaded(not skeleton.is_loaded()))
layout.addWidget(btn)
```

### 圆角

`radius` 默认 `lg`，取圆角档位；运行期用 `set_radius()` 设置并触发重绘。

```python
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Skeleton(radius=r, is_loaded=False))
skeleton.set_radius("full")
```

### 动画开关

`disable_animation` 默认 `False`，为 `True` 时不绘制扫光条带并关闭淡入淡出（直接切到终态）；运行期用 `set_disable_animation()` 切换并同步两层透明度与扫光状态。

```python
for flag in (False, True):
    layout.addWidget(Skeleton(disable_animation=flag))
skeleton.set_disable_animation(True)
skeleton.set_loaded(True)
```

### 主题与自定义样式

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；运行期用 `set_theme()` 切换并按需刷新内置样式。`set_stylesheet(qss)` 应用自定义 QSS 并标记样式由用户接管。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Skeleton(theme=t))
skeleton.set_theme("dark")
skeleton.set_stylesheet("QWidget#HeroSkeleton { background: #e4e4e7; }")
```

### 独立占位块

不传 `child` 时可用 `setFixedSize()` 当作独立占位块，常与其他 `Skeleton` 拼成卡片或文本行布局。

```python
for height in (12, 12, 24):
    block = Skeleton(radius="lg")
    block.setFixedHeight(height)
    layout.addWidget(block)
```

### 运行期更新

加载态、圆角、动画、内容、主题与样式都能运行期修改。

```python
skeleton.set_loaded(True)
skeleton.set_radius("lg")
skeleton.set_disable_animation(False)
skeleton.set_child(QWidget())
skeleton.set_theme("auto")
print(skeleton.is_loaded())
```

## 状态、键盘与焦点

- 组件是展示型 `QWidget`，无交互信号与键盘焦点；内容层设置 `WA_TransparentForMouseEvents`，不拦截鼠标。
- `showEvent()` 在显示未加载的骨架时启动共享扫光，`paintEvent()` 绘制骨架背景、顶部描边与扫光渐变条带，`resizeEvent()` 在尺寸变化时触发重绘。
- 扫光由 `SkeletonShimmerAnimation` 驱动，首次使用时建立并在后续显隐间复用；`disable_animation=True` 时不绘制扫光条带。
- `theme="auto"` 时向 `ThemeProvider` 注册，全局亮暗切换会按需刷新内置样式。

## 行为与边界

- `is_loaded=True` 时骨架层初始透明度 0、内容层 1；`is_loaded=False` 且未禁用动画时启动扫光。
- `set_loaded()` 做交叉淡入淡出；`disable_animation=True` 时直接对齐到终态。
- `set_child()` 会清空内容层再挂入新控件；不传 `child` 时需自己设置尺寸或让布局分配。
- `set_stylesheet()` 应用自定义 QSS 后标记样式由用户接管，后续主题切换不再刷新内置样式。

## API

### 构造参数

| 参数                | 类型              | 默认值   | 说明                      |
| ------------------- | ----------------- | -------- | ------------------------- |
| `child`             | `QWidget \| None` | `None`   | 内容层承载的子控件        |
| `is_loaded`         | `bool`            | `False`  | 初始是否已完成加载        |
| `disable_animation` | `bool`            | `False`  | 关闭扫光与淡入淡出        |
| `radius`            | `str`             | `"lg"`   | 圆角档位                  |
| `theme`             | `str`             | `"auto"` | `auto` / `light` / `dark` |
| `parent`            | `QWidget \| None` | `None`   | Qt 父对象                 |

### 公共方法

| 方法                                                            | 所属类     | 说明                          |
| --------------------------------------------------------------- | ---------- | ----------------------------- |
| `set_loaded(loaded)` / `is_loaded()`                            | `Skeleton` | 加载态读写与交叉淡入淡出      |
| `set_disable_animation(disable)`                                | `Skeleton` | 动画开关与透明度同步          |
| `set_radius(radius)`                                            | `Skeleton` | 圆角与重绘                    |
| `set_child(child)`                                              | `Skeleton` | 替换内容层子控件              |
| `set_theme(theme)`                                              | `Skeleton` | 主题切换                      |
| `set_stylesheet(qss)`                                           | `Skeleton` | 应用自定义 QSS 并标记用户接管 |
| `showEvent(event)` / `paintEvent(event)` / `resizeEvent(event)` | `Skeleton` | 扫光启动与绘制                |

### 可选值

| 档位表      | 取值                                         |
| ----------- | -------------------------------------------- |
| `radius`    | `none` / `sm` / `md` / `lg` / `full`         |
| `theme`     | `auto` / `light` / `dark`                    |
| `is_loaded` | `False`（骨架层可见） / `True`（内容层可见） |

## 运行示例

- [`examples/skeleton/demo.py`](../../examples/skeleton/demo.py)：卡片布局骨架、独立占位块，以及用按钮切换 `is_loaded` 的交叉淡入淡出。
