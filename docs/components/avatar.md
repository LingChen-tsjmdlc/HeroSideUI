# Avatar —— 头像

`Avatar` 显示单个用户头像，支持图片、姓名首字母、自定义图标与自定义兜底控件；`AvatarGroup` 把多个头像重叠堆叠或排成网格，超出数量时折叠为 `+N` 计数。

## 本页内容

- [Avatar —— 头像](#avatar--头像)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [图片与来源](#图片与来源)
    - [姓名首字母](#姓名首字母)
    - [兜底优先级](#兜底优先级)
    - [语义色](#语义色)
    - [尺寸](#尺寸)
    - [圆角](#圆角)
    - [描边环](#描边环)
    - [禁用状态](#禁用状态)
    - [加载失败兜底](#加载失败兜底)
    - [点击与悬停交互](#点击与悬停交互)
    - [主题与动画](#主题与动画)
    - [头像组堆叠](#头像组堆叠)
    - [头像组网格](#头像组网格)
    - [组级配置下发](#组级配置下发)
    - [自定义计数控件](#自定义计数控件)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [Avatar 构造参数](#avatar-构造参数)
    - [AvatarGroup 构造参数](#avatargroup-构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

`AvatarGroup` 与 `Avatar` 一并导出，负责多头像的堆叠与计数。

```python
from hero_side_ui import Avatar, AvatarGroup
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Avatar, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

avatar = Avatar(name="Jane Wu", color="primary", is_bordered=True)
avatar.loaded.connect(lambda: print("loaded"))
layout.addWidget(avatar)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 图片与来源

`src` 接受本地路径、URL、`QPixmap` 等图像来源；`None` 时走兜底。图片由 `ImageLoader` 异步加载，加载成功发 `loaded()`，失败发 `failed()`，成功后淡入。

```python
from PySide6.QtGui import QPixmap

avatar = Avatar(src="examples/avatar/assets/photo.jpg", size="lg")
avatar.loaded.connect(lambda: print("loaded"))
avatar.failed.connect(lambda: print("failed"))
layout.addWidget(avatar)

layout.addWidget(Avatar(src="https://example.com/avatar.png"))
layout.addWidget(Avatar(src=QPixmap("photo.jpg")))
```

> 注意：远程图片异步加载，需要先连接信号再观察第一次加载结果；运行期用 `set_src()` 换源会重新加载。

### 姓名首字母

`name` 用于生成首字母缩写：有空格时取首末单词首字符，无空格取首字符，空输入返回空串。`safe_initials()` 是对应的公开函数。

```python
from hero_side_ui.components.avatar.avatar import safe_initials

for n in ("Jane Wu", "张伟", "Junior"):
    print(safe_initials(n))
    layout.addWidget(Avatar(name=n, color="primary"))
```

### 兜底优先级

`fallback` 是完全自定义的兜底 `QWidget`，优先级最高；其次是 `name` 生成的首字母，再其次是 `icon` 指定的图标，最后是默认人像图标 `heroui--avatar-person`。

```python
from PySide6.QtWidgets import QLabel

layout.addWidget(Avatar())
layout.addWidget(Avatar(name="Jane Wu", color="danger"))
layout.addWidget(Avatar(icon="heroicons--user-solid", color="success"))
layout.addWidget(Avatar(fallback=QLabel("?"), color="secondary"))
```

### 语义色

`color` 取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`，默认 `default`，决定头像底色、文字与描边环配色。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Avatar(name=c[0].upper(), color=c))
```

### 尺寸

`size` 取 `sm` / `md` / `lg`，默认 `md`，也接受 `small` / `medium` / `large` 长名称；非法值回退 `md`。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Avatar(name="JW", size=s))
```

| 档位 | 头像边长 | 首字母字号 |
| ---- | -------- | ---------- |
| `sm` | 32px     | `xs`       |
| `md` | 40px     | `xs`       |
| `lg` | 56px     | `sm`       |

### 圆角

`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `full`（圆形）；档位对应像素见「API → 可选值」。

```python
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Avatar(name="R", color="primary", radius=r))
```

### 描边环

`is_bordered` 默认 `False`，为 `True` 时在头像外圈绘制语义色描边环，环与背景之间留偏移间隔；开启后外圈几何会一并扩大。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Avatar(name=c[0].upper(), color=c, is_bordered=True))
```

### 禁用状态

`is_disabled` 默认 `False`；禁用时头像半透明、光标变为禁止样式，并拦截点击与悬停信号。

```python
layout.addWidget(Avatar(name="AB", color="danger"))
layout.addWidget(Avatar(name="AB", color="danger", is_disabled=True))
```

### 加载失败兜底

`show_fallback` 默认 `False`；有 `src` 但图片加载中或失败时，为 `True` 会显示首字母等兜底层，否则只保留空白或底色。

```python
layout.addWidget(Avatar(src="https://invalid.example/broken.png", name="404",
                        color="danger", show_fallback=True))
layout.addWidget(Avatar(src="https://invalid.example/broken.png", color="danger"))
```

### 点击与悬停交互

`is_pressable` 默认 `False`，开启后光标变手型并支持按下/释放/点击信号；`on_click` 是 `clicked` 的便捷回调，`on_hover` 接收进入/离开的布尔值。

```python
avatar = Avatar(name="JW", color="primary", is_pressable=True,
                on_click=lambda: print("clicked"),
                on_hover=lambda entered: print("hover:", entered))
avatar.pressed.connect(lambda: print("pressed"))
avatar.released.connect(lambda: print("released"))
avatar.hovered.connect(lambda: print("entered"))
avatar.unhovered.connect(lambda: print("left"))
layout.addWidget(avatar)
```

> 注意：只有释放点仍在头像内时才算 `clicked`；禁用态不发出交互信号。

### 主题与动画

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；`disable_animation` 关闭图片淡入动画。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Avatar(name="JW", theme=t))
layout.addWidget(Avatar(name="JW", disable_animation=True))
```

### 头像组堆叠

`AvatarGroup` 的第一个位置参数 `avatars` 是头像列表；`max` 默认 5 限制显示数量，超出部分折叠为 `+N` 计数；`total` 可手动指定未显示数量。

```python
avatars = [Avatar(name=str(i), color="primary") for i in range(8)]
layout.addWidget(AvatarGroup(avatars, color="primary", is_bordered=True, max=3))
layout.addWidget(AvatarGroup(avatars, color="primary", is_bordered=True,
                             max=3, total=10))
```

### 头像组网格

`is_grid` 默认 `False`（重叠堆叠），设为 `True` 走网格排布，头像之间正间距不重叠。

```python
avatars = [Avatar(name=str(i)) for i in range(9)]
layout.addWidget(AvatarGroup(avatars, is_grid=False, color="secondary"))
layout.addWidget(AvatarGroup(avatars, is_grid=True, color="secondary",
                             is_bordered=True, max=7))
```

### 组级配置下发

`color` / `radius` / `size` 为 `None` 时不下发，保留子头像自身设定；`is_bordered` / `is_disabled` 是布尔开关，总会下发；`theme` 非 `auto` 时同步给子头像。`disable_animation` 关闭组内 hover 让位动画。

```python
avatars = [Avatar(name=str(i)) for i in range(4)]
layout.addWidget(AvatarGroup(avatars, color="success", radius="lg", size="lg",
                             is_bordered=True, theme="dark"))
layout.addWidget(AvatarGroup(avatars, color=None, size=None,
                             is_disabled=True, disable_animation=True))
```

### 自定义计数控件

`render_count` 接受 `fn(count) -> QWidget`，用自定义控件替换默认的 `+N` 文本。

```python
from hero_side_ui import Text

avatars = [Avatar(name=str(i)) for i in range(6)]
layout.addWidget(AvatarGroup(
    avatars, color="primary", is_bordered=True, max=3, total=10,
    render_count=lambda n: Text(f"+{n} others", size="sm", weight="medium"),
))
```

`avatars()` 返回全部子头像（含未显示的），`remaining_count()` 返回未显示数量，`count_widget()` 返回当前计数控件。

### 运行期更新

头像与组的外观、来源、状态都能运行期修改。

```python
avatar = Avatar(name="JW")
avatar.set_src("photo.jpg")
avatar.set_name("Jane Wu")
avatar.set_icon("heroicons--user-solid")
avatar.set_color("danger")
avatar.set_radius("lg")
avatar.set_size("lg")
avatar.set_bordered(True)
avatar.set_disabled(False)
avatar.set_show_fallback(True)
avatar.set_pressable(True)
avatar.set_theme("dark")
print(avatar.status(), avatar.pixmap())
```

## 状态、键盘与焦点

- 交互由鼠标事件驱动：`mousePressEvent()` / `mouseReleaseEvent()` 维护按压态，`enterEvent()` / `leaveEvent()` 发 `hovered()` / `unhovered()`；组件未设置 `StrongFocus`，不提供键盘激活。
- 图片状态可用 `status()` 读取，取值 `pending` / `loading` / `loaded` / `failed`；`pixmap()` 返回已加载图像。
- `loaded()` 在图片加载成功时发出，`failed()` 在失败时发出；首字母、图标画布与自定义兜底都设置了鼠标事件透明，不干扰 `is_pressable` 的点击命中。
- 禁用态拦截交互信号并显示禁止光标；组内堆叠模式下 hover 会让后续头像平移让位，`disable_animation` 可关闭该动画。

## 行为与边界

- 兜底优先级：自定义 `fallback` 控件 > `name` 首字母 > `icon` 图标 > 默认人像图标。
- `size` 非法值静默回退 `md`；`is_bordered` 开启后描边环占外圈，内容盒子尺寸不变但整体几何扩大。
- `theme="auto"` 时注册到 `ThemeProvider`，全局亮暗切换会刷新底色、文字与人像图标配色。
- 远程图片由 `ImageLoader` 异步加载；`show_fallback=True` 时加载中与失败都显示兜底层。
- `AvatarGroup` 的 `color` / `radius` / `size` 为 `None` 表示不下发，其余布尔配置总是覆盖子头像。
- `max` 之外的头像仍保留在组内，`avatars()` 可读取完整列表；`total` 覆盖自动计算的未显示数量。

## API

### Avatar 构造参数

| 参数                | 类型                             | 默认值      | 说明                                |
| ------------------- | -------------------------------- | ----------- | ----------------------------------- |
| `src`               | `ImageSrc`                       | `None`      | 图像来源（路径 / URL / `QPixmap`）  |
| `name`              | `str \| None`                    | `None`      | 姓名，用于生成首字母兜底            |
| `icon`              | `str \| None`                    | `None`      | 自定义兜底图标名                    |
| `fallback`          | `QWidget \| None`                | `None`      | 完全自定义的兜底控件，优先级最高    |
| `color`             | `str`                            | `"default"` | 语义色，决定底色与描边环            |
| `radius`            | `str`                            | `"full"`    | 圆角档位，`full` 为圆形             |
| `size`              | `str`                            | `"md"`      | `sm` / `md` / `lg`，非法值回退 `md` |
| `is_bordered`       | `bool`                           | `False`     | 是否绘制描边环                      |
| `is_disabled`       | `bool`                           | `False`     | 半透明并拦截交互                    |
| `show_fallback`     | `bool`                           | `False`     | 有 `src` 但加载中/失败时显示兜底    |
| `disable_animation` | `bool`                           | `False`     | 关闭图片淡入                        |
| `is_pressable`      | `bool`                           | `False`     | 启用点击交互与手型光标              |
| `on_click`          | `Callable[[], None] \| None`     | `None`      | `clicked` 的便捷回调                |
| `on_hover`          | `Callable[[bool], None] \| None` | `None`      | hover 回调，参数为是否进入          |
| `theme`             | `str`                            | `"auto"`    | `auto` / `light` / `dark`           |
| `parent`            | `QWidget \| None`                | `None`      | Qt 父对象                           |

### AvatarGroup 构造参数

| 参数                | 类型                               | 默认值   | 说明                          |
| ------------------- | ---------------------------------- | -------- | ----------------------------- |
| `avatars`           | `list[Avatar] \| None`             | `None`   | 头像列表，唯一位置参数        |
| `max`               | `int`                              | `5`      | 最多显示数量，超出折叠为 `+N` |
| `total`             | `int \| None`                      | `None`   | 手动指定未显示数量            |
| `color`             | `str \| None`                      | `None`   | 组级语义色，`None` 不下发     |
| `radius`            | `str \| None`                      | `None`   | 组级圆角，`None` 不下发       |
| `size`              | `str \| None`                      | `None`   | 组级尺寸，`None` 不下发       |
| `is_bordered`       | `bool`                             | `False`  | 组级描边开关                  |
| `is_disabled`       | `bool`                             | `False`  | 组级禁用开关                  |
| `is_grid`           | `bool`                             | `False`  | 网格排布，正间距不重叠        |
| `render_count`      | `Callable[[int], QWidget] \| None` | `None`   | 自定义 `+N` 计数控件工厂      |
| `disable_animation` | `bool`                             | `False`  | 关闭 hover 让位动画           |
| `theme`             | `str`                              | `"auto"` | 非 `auto` 时同步给子头像      |
| `parent`            | `QWidget \| None`                  | `None`   | Qt 父对象                     |

### 公共方法

| 方法                                                  | 所属类        | 说明                                      |
| ----------------------------------------------------- | ------------- | ----------------------------------------- |
| `set_src(src)`                                        | `Avatar`      | 替换图像来源并重新加载                    |
| `set_name(name)`                                      | `Avatar`      | 更新姓名并刷新首字母兜底层                |
| `set_icon(icon)`                                      | `Avatar`      | 更新兜底图标名并重渲染                    |
| `set_color(color)`                                    | `Avatar`      | 切换语义色并重算配色                      |
| `set_radius(radius)`                                  | `Avatar`      | 切换圆角档位并重绘                        |
| `set_size(size)`                                      | `Avatar`      | 切换尺寸档位并重算几何                    |
| `set_bordered(bordered)`                              | `Avatar`      | 切换描边环并重算尺寸                      |
| `set_disabled(disabled)`                              | `Avatar`      | 切换禁用态与交互拦截                      |
| `set_show_fallback(show)`                             | `Avatar`      | 切换加载失败时是否显示兜底                |
| `set_pressable(pressable)`                            | `Avatar`      | 切换点击交互                              |
| `set_theme(theme)`                                    | `Avatar`      | 切换主题并维护 `ThemeProvider` 注册       |
| `status()`                                            | `Avatar`      | 返回图片加载状态                          |
| `pixmap()`                                            | `Avatar`      | 返回已加载图像                            |
| `paintEvent(event)`                                   | `Avatar`      | 自绘描边环、底色与图像                    |
| `enterEvent(event)` / `leaveEvent(event)`             | `Avatar`      | 发 `hovered()` / `unhovered()`            |
| `mousePressEvent(event)` / `mouseReleaseEvent(event)` | `Avatar`      | 维护按压态与点击判定                      |
| `apply(icon_name, px, color)`                         | `_IconCanvas` | 应用图标名、尺寸与颜色并重渲染            |
| `avatars()`                                           | `AvatarGroup` | 返回全部子头像（含未显示的）              |
| `remaining_count()`                                   | `AvatarGroup` | 返回未显示的头像数量                      |
| `count_widget()`                                      | `AvatarGroup` | 返回 `+N` 计数控件                        |
| `eventFilter(obj, event)`                             | `AvatarGroup` | 监听堆叠模式的 Enter / Leave 触发让位平移 |

### 信号

| 信号        | 载荷 | 触发时机                          |
| ----------- | ---- | --------------------------------- |
| `loaded`    | —    | 图片加载成功                      |
| `failed`    | —    | 图片加载失败                      |
| `clicked`   | —    | `is_pressable` 且释放点仍在头像内 |
| `pressed`   | —    | 鼠标按下且可点击                  |
| `released`  | —    | 鼠标松开                          |
| `hovered`   | —    | 鼠标进入且非禁用                  |
| `unhovered` | —    | 鼠标离开且非禁用                  |

### 可选值

| 档位表                | 取值                                                                   | 实际值                                                       |
| --------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------ |
| `VALID_AVATAR_SIZES`  | `sm` / `md` / `lg`                                                     | 32px / 40px / 56px；长名称 `small` / `medium` / `large` 兼容 |
| `VALID_AVATAR_COLORS` | `default` / `primary` / `secondary` / `success` / `warning` / `danger` | 见「语义色」小节                                             |
| `RADIUS`              | `none` / `sm` / `md` / `lg` / `full`                                   | 0px / 4px / 8px / 14px / 圆形                                |
| `status()`            | `pending` / `loading` / `loaded` / `failed`                            | 图片加载状态                                                 |

## 运行示例

- [`examples/avatar/demo.py`](../../examples/avatar/demo.py)：尺寸、语义色、圆角、描边环、禁用、首字母、图片与加载失败兜底、点击悬停、头像组堆叠/网格/自定义计数。
