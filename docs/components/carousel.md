# Carousel —— 轮播

`Carousel` 管理可拖动切换的页面与可选的自动轮播，支持横纵方向、多种切页效果、前进后退按钮、指示器、播放控制与键盘导航；`CarouselTransitionFrame` 描述自定义切页在某一时刻的画面状态。

## 本页内容

- [Carousel —— 轮播](#carousel--轮播)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [页面管理](#页面管理)
    - [初始页与方向](#初始页与方向)
    - [循环切换](#循环切换)
    - [自动播放与间隔](#自动播放与间隔)
    - [悬停与焦点暂停](#悬停与焦点暂停)
    - [拖动与键盘](#拖动与键盘)
    - [前进后退按钮](#前进后退按钮)
    - [按钮位置](#按钮位置)
    - [播放控制按钮](#播放控制按钮)
    - [指示器](#指示器)
    - [切页效果](#切页效果)
    - [切页时长与效果参数](#切页时长与效果参数)
    - [自定义切页](#自定义切页)
    - [圆角](#圆角)
    - [主题与动画开关](#主题与动画开关)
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

`CarouselTransitionFrame` 是自定义切页回调返回的数据类，一并导出。

```python
from hero_side_ui import Carousel, CarouselTransitionFrame
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget
from hero_side_ui import Carousel, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

slides = [QLabel(f"第 {i} 页") for i in range(3)]
carousel = Carousel(slides, show_controls=True, indicator="dots")
carousel.index_changed.connect(lambda i: print("index:", i))
layout.addWidget(carousel)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名，`slides` 是可复用的页面列表。

## 用法

### 页面管理

`slides` 是唯一位置参数，按顺序展示的 `QWidget`；构造时会校验重复页面与父子循环。`count()` / `current_index()` / `current_widget()` 读取状态，`add_slide()` / `insert_slide()` / `take_slide()` 增删页面，`set_current_index()` / `go_next()` / `go_previous()` 切页。

```python
from PySide6.QtWidgets import QLabel

carousel = Carousel([QLabel(f"第 {i} 页") for i in range(3)])
layout.addWidget(carousel)
carousel.add_slide(QLabel("追加页"))
carousel.insert_slide(1, QLabel("插入页"))
carousel.set_current_index(2)
print(carousel.count(), carousel.current_index(), carousel.current_widget())
carousel.go_next()
old = carousel.take_slide(0)
```

### 初始页与方向

`initial_index` 默认 0，越界会钳制；`orientation` 取 `horizontal` / `vertical`，默认 `horizontal`，非法值抛 `ValueError`。

```python
from PySide6.QtWidgets import QLabel

for o in ("horizontal", "vertical"):
    layout.addWidget(Carousel([QLabel(f"{o} {i}") for i in range(3)],
                              initial_index=1, orientation=o))
```

### 循环切换

`loop` 默认 `False`，为 `True` 时越过首尾会循环切换；运行期用 `set_loop()` 修改。

```python
layout.addWidget(Carousel(slides, loop=False))
layout.addWidget(Carousel(slides, loop=True))
```

### 自动播放与间隔

`autoplay` 默认 `False`，满足条件时自动切页；`interval` 默认 4000（毫秒）控制两次切页间的停留时间。`play()` / `pause()` / `set_autoplay()` / `is_playing()` / `set_interval()` 运行期控制，开关变化发 `autoplay_changed(bool)`。

```python
c = Carousel(slides, autoplay=True, interval=2000)
c.autoplay_changed.connect(lambda on: print("autoplay:", on))
layout.addWidget(c)
c.pause()
print(c.is_playing())
c.play()
c.set_interval(3000)
```

### 悬停与焦点暂停

`pause_on_hover` 与 `pause_on_focus` 默认都是 `True`：指针悬停或轮播内有键盘焦点时暂缓自动切页。

```python
for hover, focus in ((True, True), (False, True), (True, False)):
    layout.addWidget(Carousel(slides, autoplay=True,
                              pause_on_hover=hover, pause_on_focus=focus))
```

### 拖动与键盘

`draggable` 默认 `True`，接受鼠标拖动手势；轮播设置 `StrongFocus`，`keyPressEvent()` 只在轮播本身聚焦时处理切页键。

```python
layout.addWidget(Carousel(slides, draggable=True))
layout.addWidget(Carousel(slides, draggable=False))
```

### 前进后退按钮

`show_controls` 默认 `True`，指针悬停时显示前进和后退按钮；运行期用 `set_show_controls()` 切换。

```python
layout.addWidget(Carousel(slides, show_controls=True))
layout.addWidget(Carousel(slides, show_controls=False))
```

### 按钮位置

`controls_position` 取 `horizontal_top` / `horizontal_center` / `horizontal_bottom` / `vertical_left` / `vertical_center` / `vertical_right`，默认 `horizontal_center`；与方向、箭头和指示器组合非法时构造抛 `ValueError`。

```python
for p in ("horizontal_top", "horizontal_center", "horizontal_bottom",
          "vertical_left", "vertical_center", "vertical_right"):
    layout.addWidget(Carousel(slides, controls_position=p))
```

### 播放控制按钮

`show_playback_control` 默认 `False`，开启后悬停时显示播放和暂停按钮；运行期用 `set_show_playback_control()` 切换。

```python
layout.addWidget(Carousel(slides, autoplay=True, show_playback_control=True))
layout.addWidget(Carousel(slides, autoplay=True, show_playback_control=False))
```

### 指示器

`indicator` 取 `dots` / `counter` / `none`，默认 `dots`，非法值抛 `ValueError`；运行期用 `set_indicator()` 切换。

```python
for i in ("dots", "counter", "none"):
    layout.addWidget(Carousel(slides, indicator=i))
```

### 切页效果

`transition` 默认 `slide`，内置 `slide` / `blur` / `scale` / `fade` / `spring`，也可传把时间进度映射为画面的回调；运行期用 `set_transition()` 切换。

```python
for t in ("slide", "blur", "scale", "fade", "spring"):
    layout.addWidget(Carousel(slides, transition=t))
```

### 切页时长与效果参数

`transition_duration` 默认 300（毫秒）；`blur_radius` / `scale_factor` / `fade_opacity` / `spring_strength` 分别控制 blur、scale、fade、spring 的内置参数，运行期用 `set_transition_duration()` / `set_transition_options()` 修改。

```python
layout.addWidget(Carousel(slides, transition="blur", blur_radius=14.0))
layout.addWidget(Carousel(slides, transition="scale", scale_factor=0.95))
layout.addWidget(Carousel(slides, transition="fade", fade_opacity=0.0))
layout.addWidget(Carousel(slides, transition="spring", spring_strength=1.0))
layout.addWidget(Carousel(slides, transition_duration=600))
```

> 注意：`blur_radius` 为 0~32、`scale_factor` 大于 0 且不超过 1、`fade_opacity` 为 0~1、`spring_strength` 为 0.25~2，超出范围构造时抛 `ValueError`。

### 自定义切页

`transition` 可传回调，返回 `CarouselTransitionFrame` 描述某时刻的位移、缩放、两页不透明度与模糊半径。

```python
def custom(t: float) -> CarouselTransitionFrame:
    return CarouselTransitionFrame(
        position=t, scale=1.0,
        outgoing_opacity=1.0 - t, incoming_opacity=t,
        outgoing_blur=0.0, incoming_blur=0.0,
    )

layout.addWidget(Carousel(slides, transition=custom))
```

### 圆角

`radius` 取 `none` / `sm` / `md` / `lg` 及对应长名，默认 `md`；档位对应像素见「API → 可选值」。运行期用 `set_radius()` 切换并重新裁切当前页面。

```python
for r in ("none", "sm", "md", "lg"):
    layout.addWidget(Carousel(slides, radius=r))
```

### 主题与动画开关

`theme` 取 `auto` / `light` / `dark`，默认 `auto`；`disable_animation` 立即应用切页、回弹及控件的过渡终态。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Carousel(slides, theme=t))
layout.addWidget(Carousel(slides, disable_animation=True))
```

### 运行期更新

切页效果、控件、播放与圆角都能运行期修改。

```python
c = Carousel(slides)
c.set_transition("fade")
c.set_transition_duration(500)
c.set_transition_options(blur_radius=10.0, scale_factor=0.9,
                         fade_opacity=0.1, spring_strength=1.0)
c.set_indicator("counter")
c.set_show_controls(True)
c.set_show_playback_control(True)
c.set_controls_position("horizontal_bottom")
c.set_loop(True)
c.set_autoplay(True)
c.set_radius("lg")
```

## 状态、键盘与焦点

- 轮播设置 `StrongFocus`；`keyPressEvent()` 只在轮播本身聚焦时处理切页键，键盘聚焦时描绘细轮廓。
- `eventFilter()` 监听新加入的子控件和视口内发起的拖动；`enterEvent()` / `leaveEvent()` 应用悬停暂停策略，`showEvent()` / `hideEvent()` 管理计时与手势生命周期。
- `index_changed(int)` 在当前页面或索引变化时发出，`transition_finished(int)` 在未被替代的显式切页完成时发出，`autoplay_changed(bool)` 在自动播放开关变化时发出。
- 指针悬停、轮播内有键盘焦点、隐藏状态都会暂缓自动切页；满足条件时从下一次计时开始。

## 行为与边界

- `orientation`、`indicator`、`radius`、`theme` 非法值抛 `ValueError`；`slides` 非 `QWidget` 抛 `TypeError`，页面重复或形成父子循环抛 `ValueError`。
- `controls_position` 与方向、箭头、指示器、播放控件的组合由布局校验，冲突时抛 `ValueError`。
- `interval` 与 `transition_duration` 有合法性校验；四个内置效果参数超出范围时抛 `ValueError`。
- `initial_index` 越界会钳制到合法范围；`loop=False` 时首尾不可越界。
- `take_slide()` 把页面控件交还调用方；`insert_slide()` 保留当前选中控件。
- 视口按主题档位裁剪页面与叠层，`resizeEvent()` 会用相同滚动进度重新摆放页面。
- 视觉效果对象仅在用到时创建；`disable_animation` 直接应用终态。

## API

### 构造参数

| 参数                    | 类型                | 默认值                | 说明                               |
| ----------------------- | ------------------- | --------------------- | ---------------------------------- |
| `slides`                | `Iterable[QWidget]` | `()`                  | 按顺序展示的页面控件，唯一位置参数 |
| `initial_index`         | `int`               | `0`                   | 初始页索引，越界钳制               |
| `orientation`           | `str`               | `"horizontal"`        | `horizontal` / `vertical`          |
| `loop`                  | `bool`              | `False`               | 首尾循环切换                       |
| `autoplay`              | `bool`              | `False`               | 满足播放条件时自动切页             |
| `show_playback_control` | `bool`              | `False`               | 悬停时显示播放/暂停按钮            |
| `interval`              | `int`               | `4000`                | 自动切页停留时间，毫秒             |
| `pause_on_hover`        | `bool`              | `True`                | 悬停时暂缓自动切页                 |
| `pause_on_focus`        | `bool`              | `True`                | 有键盘焦点时暂缓自动切页           |
| `draggable`             | `bool`              | `True`                | 接受鼠标拖动                       |
| `show_controls`         | `bool`              | `True`                | 悬停时显示前进/后退按钮            |
| `controls_position`     | `str`               | `"horizontal_center"` | 箭头排布位置，共六档               |
| `indicator`             | `str`               | `"dots"`              | `dots` / `counter` / `none`        |
| `radius`                | `str`               | `"md"`                | 视口圆角档位                       |
| `transition`            | `_Transition`       | `"slide"`             | 效果名或自定义回调                 |
| `transition_duration`   | `int`               | `300`                 | 一次切页总时长，毫秒               |
| `blur_radius`           | `float`             | 默认效果参数          | blur 最大模糊半径，0~32            |
| `scale_factor`          | `float`             | 默认效果参数          | scale 缩放比例，大于 0 且不超过 1  |
| `fade_opacity`          | `float`             | 默认效果参数          | fade 最小不透明度，0~1             |
| `spring_strength`       | `float`             | 默认效果参数          | spring 回弹强度，0.25~2            |
| `disable_animation`     | `bool`              | `False`               | 立即应用切页与回弹终态             |
| `theme`                 | `str`               | `"auto"`              | `auto` / `light` / `dark`          |
| `parent`                | `QWidget \| None`   | `None`                | Qt 父控件                          |

除 `slides` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                               | 所属类           | 说明                         |
| -------------------------------------------------------------------------------------------------- | ---------------- | ---------------------------- |
| `count()` / `current_index()` / `current_widget()`                                                 | `Carousel`       | 页面数量、当前索引与当前页面 |
| `set_current_index(index, animate)` / `go_next()` / `go_previous()`                                | `Carousel`       | 切页导航                     |
| `add_slide(widget)` / `insert_slide(index, widget)` / `take_slide(index)`                          | `Carousel`       | 增删页面，移除时交还控件     |
| `play()` / `pause()` / `set_autoplay(enabled)` / `is_playing()` / `set_interval(interval)`         | `Carousel`       | 自动播放控制                 |
| `set_loop(loop)` / `set_indicator(indicator)`                                                      | `Carousel`       | 循环与指示器                 |
| `set_show_controls(show)` / `set_show_playback_control(show)` / `set_controls_position(position)`  | `Carousel`       | 控件显隐与位置               |
| `set_transition(transition)` / `set_transition_duration(duration)` / `set_transition_options(...)` | `Carousel`       | 切页效果与参数               |
| `set_radius(radius)`                                                                               | `Carousel`       | 更改视口圆角并重新裁切       |
| `enterEvent(event)` / `leaveEvent(event)`                                                          | `Carousel`       | 悬停暂停策略                 |
| `showEvent(event)` / `hideEvent(event)` / `changeEvent(event)`                                     | `Carousel`       | 显示、隐藏与方向变化         |
| `keyPressEvent(event)` / `eventFilter(watched, event)`                                             | `_CarouselInput` | 键盘切页与拖动监听           |
| `set_pages(page, total, animate, direction)`                                                       | `_PageCounter`   | 更新页码显示                 |
| `set_dots(count, index, loop, animated, direction)` / `scrub(anchor, neighbor, offset)`            | `_Indicator`     | 指示器与拖动进度同步         |
| `set_theme(theme)`                                                                                 | `_Indicator`     | 指示器主题配色               |
| `apply_radius()` / `corner_radius()`                                                               | `_Viewport`      | 视口圆角裁剪与半径查询       |
| `resizeEvent(event)`                                                                               | `_Viewport`      | 视口变化时重排页面           |
| `apply(appearance, corner_radius)` / `draw(painter)` / `paint_frame(painter)`                      | `_PageEffect`    | 页面变换与实时画面合成       |
| `refresh(target, pages)` / `paint(painter, shape)`                                                 | `_GlassSample`   | 背景采样与绘制               |
| `advance(target, seconds, leading)`                                                                | `_Edge`          | 弹簧位置与速度推进           |

### 信号

| 信号                  | 载荷   | 触发时机                 |
| --------------------- | ------ | ------------------------ |
| `index_changed`       | `int`  | 当前页面或索引变化时     |
| `transition_finished` | `int`  | 未被替代的显式切页完成时 |
| `autoplay_changed`    | `bool` | 自动播放开关变化时       |
| `extent_changed`      | —      | 指示器范围变化时         |

### 可选值

| 档位表                    | 取值                                                                                                                  |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| `transition`              | `slide` / `blur` / `scale` / `fade` / `spring`，或自定义回调                                                          |
| `indicator`               | `dots` / `counter` / `none`                                                                                           |
| `controls_position`       | `horizontal_top` / `horizontal_center` / `horizontal_bottom` / `vertical_left` / `vertical_center` / `vertical_right` |
| `radius`                  | `none` 0px / `sm` 4px / `md` 8px / `lg` 14px（含长名别名）                                                            |
| `orientation`             | `horizontal` / `vertical`                                                                                             |
| `theme`                   | `auto` / `light` / `dark`                                                                                             |
| `CarouselTransitionFrame` | 字段：`position` / `scale` / `outgoing_opacity` / `incoming_opacity` / `outgoing_blur` / `incoming_blur`              |

## 运行示例

- [`examples/carousel/demo.py`](../../examples/carousel/demo.py)：图片浏览、卡片轮播、全部切页效果、按钮位置、指示器、自动播放与交互控制。
