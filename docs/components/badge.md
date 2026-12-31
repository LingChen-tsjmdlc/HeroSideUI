# Badge —— 徽章

`Badge` 包裹任意 `QWidget`，在它的四角之一叠加角标；角标可以是圆点、单字符或多字符药丸，形态由内容自动判定，也支持自定义配色、形状、位置与显隐动画。

## 本页内容

- [Badge —— 徽章](#badge--徽章)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [包裹内容](#包裹内容)
    - [角标内容](#角标内容)
    - [语义色](#语义色)
    - [变体](#变体)
    - [尺寸](#尺寸)
    - [形状](#形状)
    - [位置](#位置)
    - [描边](#描边)
    - [隐藏角标](#隐藏角标)
    - [主题与动画](#主题与动画)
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
from hero_side_ui import Badge
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Badge, Button, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

badge = Badge(Button("消息"), content="5", color="danger")
layout.addWidget(badge)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 包裹内容

`widget` 是被包裹的内容控件，可为 `None` 之后再用 `set_widget()` 设置。容器宽度恰好等于内容，不会被父布局拉宽。

```python
from hero_side_ui import Avatar

layout.addWidget(Badge(Button("消息"), content="5", color="danger"))
layout.addWidget(Badge(Avatar(name="JW", color="primary"), content="3",
                       color="primary", shape="circle"))
layout.addWidget(Badge(content="1"))
```

### 角标内容

`content` 决定角标形态：空串为圆点、单字符为正方形、多字符为圆角矩形。运行期用 `set_content()` 更新并自动重算形态。

```python
for c in ("", "9", "99+"):
    layout.addWidget(Badge(Button("通知", size="sm"), content=c, color="primary"))
```

### 语义色

`color` 取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`，默认 `default`，决定角标底色、文字与描边配色。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Badge(Button("通知", size="sm"), content="9", color=c))
```

### 变体

`variant` 取 `solid` / `flat` / `faded` / `shadow`，默认 `solid`，非法值回退 `solid`：`solid` 实底、`flat` 淡雾底、`faded` 淡底加描边、`shadow` 带投影。

```python
for v in ("solid", "flat", "faded", "shadow"):
    layout.addWidget(Badge(Button("通知", size="sm"), content="9",
                           variant=v, color="primary"))
```

### 尺寸

`size` 取 `sm` / `md` / `lg`，默认 `md`，非法值回退 `md`；影响圆点直径、单字符方形边长、多字符高度与角标字号。

```python
from hero_side_ui import Avatar

for s in ("sm", "md", "lg"):
    layout.addWidget(Badge(Avatar(name="JW", size="lg"), content="9",
                           size=s, color="primary", shape="circle"))
```

### 形状

`shape` 取 `circle` / `rectangle`，默认 `rectangle`，非法值回退 `rectangle`；它决定角标相对被包裹控件的锚点偏移方式，圆内容应传 `circle`。

```python
from hero_side_ui import Avatar

for s in ("circle", "rectangle"):
    layout.addWidget(Badge(Avatar(name="JW", size="lg"), content="3",
                           shape=s, color="primary"))
```

### 位置

`placement` 取 `top-right` / `top-left` / `bottom-right` / `bottom-left`，默认 `top-right`，非法值回退 `top-right`。

```python
for p in ("top-right", "top-left", "bottom-right", "bottom-left"):
    layout.addWidget(Badge(Button("通知", size="sm"), content="9",
                           placement=p, color="danger"))
```

### 描边

`show_outline` 默认 `True`，在角标外绘制宿主背景色描边；设为 `False` 去掉描边。

```python
for flag in (True, False):
    layout.addWidget(Badge(Button("通知", size="sm"), content="9",
                           show_outline=flag, color="primary"))
```

### 隐藏角标

`is_invisible` 默认 `False`，为 `True` 时构造后即隐藏角标但保留被包裹控件；`set_invisible()` 运行期切换，`is_invisible()` 读取当前状态，`disable_animation` 决定是否走显隐过渡。

```python
badge = Badge(Button("通知", size="sm"), content="9", color="primary")
layout.addWidget(badge)
badge.set_invisible(True)
print(badge.is_invisible())
badge.set_invisible(False)
layout.addWidget(Badge(Button("通知", size="sm"), content="9",
                       is_invisible=True, disable_animation=True))
```

### 主题与动画

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；`disable_animation` 关闭角标显隐过渡。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Badge(Button("通知", size="sm"), content="9", theme=t))
```

### 运行期更新

被包裹控件、角标内容、外观与位置都能运行期修改，无需重建徽章。

```python
badge = Badge(Button("通知", size="sm"), content="9")
badge.set_widget(Button("消息", size="sm"))
badge.set_content("99+")
badge.set_color("success")
badge.set_variant("shadow")
badge.set_size("lg")
badge.set_shape("circle")
badge.set_placement("bottom-left")
badge.set_show_outline(False)
badge.set_disable_animation(True)
badge.set_theme("dark")
print(badge.widget(), badge.content())
```

## 状态、键盘与焦点

- 组件是纯展示的 `QWidget`，没有键盘焦点与交互信号；被包裹控件自己处理鼠标与键盘。
- 角标是子控件，其几何在 `resizeEvent()` 与 `showEvent()` 时按被包裹控件的实际位置重算。
- `is_invisible()` 返回角标当前是否隐藏；隐藏只作用于角标，不影响被包裹控件。
- 描边颜色跟随宿主背景色，亮暗主题切换时会同步刷新。

## 行为与边界

- 角标形态自动判定：空串 → 圆点，单字符 → 正方形，多字符 → 圆角矩形。
- `variant` / `size` / `shape` / `placement` 非法值分别静默回退 `solid` / `md` / `rectangle` / `top-right`。
- 被包裹控件是 `QWidget` 子件，会被 Qt 裁剪到父矩形内；容器四角预留空间，让角标能悬出内容而不被裁掉。
- 角标锚点相对被包裹控件的实际几何计算，并钳制在容器内；`shape="circle"` 用对角线贴合圆形内容，`rectangle` 用矩形百分比偏移。
- `theme="auto"` 时注册到 `ThemeProvider`，全局亮暗切换会重算角标配色与描边。
- `set_widget()` 会替换被包裹控件；容器宽度策略是 `Maximum`，不会被父布局拉伸。

## API

### 构造参数

| 参数                | 类型              | 默认值        | 说明                                                      |
| ------------------- | ----------------- | ------------- | --------------------------------------------------------- |
| `widget`            | `QWidget \| None` | `None`        | 被包裹的内容控件                                          |
| `content`           | `str`             | `""`          | 角标文本，空串为圆点                                      |
| `color`             | `str`             | `"default"`   | 语义色                                                    |
| `variant`           | `str`             | `"solid"`     | `solid` / `flat` / `faded` / `shadow`                     |
| `size`              | `str`             | `"md"`        | `sm` / `md` / `lg`                                        |
| `shape`             | `str`             | `"rectangle"` | `circle` / `rectangle`，影响锚点偏移                      |
| `placement`         | `str`             | `"top-right"` | `top-right` / `top-left` / `bottom-right` / `bottom-left` |
| `show_outline`      | `bool`            | `True`        | 是否绘制宿主背景色描边                                    |
| `is_invisible`      | `bool`            | `False`       | 构造时是否隐藏角标                                        |
| `disable_animation` | `bool`            | `False`       | 关闭显隐过渡                                              |
| `theme`             | `str`             | `"auto"`      | `auto` / `light` / `dark`                                 |
| `parent`            | `QWidget \| None` | `None`        | Qt 父对象                                                 |

### 公共方法

| 方法                                                     | 所属类       | 说明                                |
| -------------------------------------------------------- | ------------ | ----------------------------------- |
| `set_widget(widget)`                                     | `Badge`      | 替换被包裹的内容控件                |
| `widget()`                                               | `Badge`      | 返回当前被包裹控件                  |
| `set_content(content)`                                   | `Badge`      | 更新角标文本并重算形态              |
| `content()`                                              | `Badge`      | 返回当前角标文本                    |
| `set_color(color)`                                       | `Badge`      | 切换语义色并重算配色                |
| `set_variant(variant)`                                   | `Badge`      | 切换变体并重算配色                  |
| `set_size(size)`                                         | `Badge`      | 切换尺寸并同步角标字号              |
| `set_shape(shape)`                                       | `Badge`      | 切换形状并重算几何                  |
| `set_placement(placement)`                               | `Badge`      | 切换位置并重算几何                  |
| `set_show_outline(show)`                                 | `Badge`      | 切换描边                            |
| `set_invisible(invisible)`                               | `Badge`      | 切换角标显隐，按配置决定是否播动画  |
| `is_invisible()`                                         | `Badge`      | 返回角标当前是否隐藏                |
| `set_disable_animation(disabled)`                        | `Badge`      | 切换显隐过渡开关                    |
| `set_theme(theme)`                                       | `Badge`      | 切换主题并维护 `ThemeProvider` 注册 |
| `resizeEvent(event)` / `showEvent(event)`                | `Badge`      | 尺寸或显示变化时重算角标几何        |
| `set_mark_style(bg, border_color, border_width, radius)` | `_BadgeMark` | 写入角标自绘参数并触发重绘          |
| `paintEvent(event)`                                      | `_BadgeMark` | 自绘圆角底色与描边                  |

### 可选值

| 档位表                   | 取值                                                                   |
| ------------------------ | ---------------------------------------------------------------------- |
| `VALID_BADGE_VARIANTS`   | `solid` / `flat` / `faded` / `shadow`                                  |
| `VALID_BADGE_SIZES`      | `sm` / `md` / `lg`                                                     |
| `VALID_BADGE_SHAPES`     | `circle` / `rectangle`                                                 |
| `VALID_BADGE_PLACEMENTS` | `top-right` / `top-left` / `bottom-right` / `bottom-left`              |
| `color`                  | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `BADGE_SIZES`            | 每档的圆点直径、单字符边长、多字符高度、横向内边距与字号，见源码档位表 |

## 运行示例

- [`examples/badge/demo.py`](../../examples/badge/demo.py)：变体、语义色、尺寸、形状、四角位置、圆点/单字符/多字符、描边与显隐切换。
