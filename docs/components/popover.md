# Popover —— 弹出层

`Popover` 是弹出层容器，可把任意 `QWidget` 设为触发器，浮层自动定位并避让屏幕边界；`PopoverContent` 是内容容器。支持十二种方位、遮罩、箭头、阴影与开关动画。

## 本页内容

- [Popover —— 弹出层](#popover--弹出层)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [触发器与内容](#触发器与内容)
    - [弹出方位与翻转](#弹出方位与翻转)
    - [底色与尺寸](#底色与尺寸)
    - [圆角与阴影](#圆角与阴影)
    - [箭头与缩放反馈](#箭头与缩放反馈)
    - [遮罩类型](#遮罩类型)
    - [滚动关闭与模糊质量](#滚动关闭与模糊质量)
    - [禁用、动画与主题](#禁用动画与主题)
    - [开关控制与信号](#开关控制与信号)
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

`PopoverContent` 是内容容器，一并导出。

```python
from hero_side_ui import Button, Popover, PopoverContent
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Body, Button, HeroSideUIProvider, Popover, PopoverContent

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
btn = Button("打开弹出层")
layout.addWidget(btn)

popover = Popover(placement="bottom", color="default")
content = PopoverContent()
content.layout().addWidget(Body("弹出层内容"))
popover.set_content(content)
popover.attach(btn)
popover.opened.connect(lambda: print("opened"))

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout`、`popover` 与导入名；用 `popovers = []` 持有新建的弹出层引用避免被回收，需要交互时用 `attach()` 挂到实际加入布局的按钮（见「触发器与内容」）。

## 用法

### 触发器与内容

`Popover` 构造时不直接接收触发器与内容，用 `attach(trigger)` 把任意 `QWidget` 设为触发器，`set_content(widget)` 设置内容控件，`content()` 读取当前内容。

```python
buttons = []
for label in ("按钮 A", "按钮 B"):
    btn = Button(label)
    layout.addWidget(btn)
    p = Popover(placement="bottom")
    c = PopoverContent()
    c.layout().addWidget(Body(f"{label} 的内容"))
    p.set_content(c)
    p.attach(btn)
    buttons.append((btn, p))
```

`PopoverContent` 自带布局，可直接 `addWidget()` 装配任意 Qt 控件。

### 弹出方位与翻转

`placement` 默认 `top`，共十二档方位；`allow_flip` 默认 `True`，越界时自动翻转方向并调整起止或居中对齐。运行期用 `set_placement()` 切换，非法值被忽略。

```python
for place in ("top-start", "top", "top-end", "bottom-start", "bottom", "bottom-end",
              "right-start", "right", "right-end", "left-start", "left", "left-end"):
    btn = Button(place)
    layout.addWidget(btn)
    p = Popover(placement=place, allow_flip=True)
    p.set_content(PopoverContent())
    p.attach(btn)
    popovers.append(p)
```

### 底色与尺寸

`color` 默认 `default`，取语义色名决定底色；`size` 默认 `md`，取 `sm` / `md` / `lg` 决定字号与内边距。运行期用 `set_color()` / `set_size()`。

```python
colored = []
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    btn = Button(c)
    layout.addWidget(btn)
    p = Popover(color=c, placement="bottom")
    p.set_content(PopoverContent())
    p.attach(btn)
    colored.append(p)
sized = []
for s in ("sm", "md", "lg"):
    btn = Button(s)
    layout.addWidget(btn)
    p = Popover(size=s)
    p.set_content(PopoverContent())
    p.attach(btn)
    sized.append(p)
```

> 注意：`attach()` 传入的必须是实际加入布局的同一个控件实例；持有 `Popover` 引用可避免被回收。

### 圆角与阴影

`radius` 默认 `md`，取圆角档位；`shadow` 默认 `md`，取 `sm` / `md` / `lg` / `none`（公共阴影配置）。运行期用 `set_radius()` / `set_shadow()`，两者变化都会刷新阴影与箭头预留边距。

```python
for r in ("none", "sm", "md", "lg", "full"):
    p = Popover(radius=r)
    p.set_content(PopoverContent())
    popovers.append(p)
for sh in ("none", "sm", "md", "lg"):
    p = Popover(shadow=sh)
    p.set_content(PopoverContent())
    popovers.append(p)
```

### 箭头与缩放反馈

`arrow` 默认 `False`，为 `True` 时显示指向触发器的箭头；`trigger_scale_on_open` 默认 `True`，打开时缩放触发器作视觉反馈；`trigger_variant` 默认 `flat` 是触发控件的视觉变体。运行期用 `set_arrow()` / `set_trigger_variant()`。

```python
for arrow in (False, True):
    p = Popover(arrow=arrow, trigger_scale_on_open=arrow,
                trigger_variant="bordered")
    p.set_content(PopoverContent())
    popovers.append(p)
p.set_arrow(True)
p.set_trigger_variant("flat")
```

### 遮罩类型

`backdrop` 默认 `transparent`，可取 `transparent` / `opaque` / `blur`；`blur_quality` 默认 `fast` 控制模糊质量。运行期用 `set_backdrop()`。

```python
for b in ("transparent", "opaque", "blur"):
    p = Popover(backdrop=b, blur_quality="fast")
    p.set_content(PopoverContent())
    popovers.append(p)
p.set_backdrop("blur")
```

### 滚动关闭与模糊质量

`close_on_scroll` 默认 `True`，宿主滚动时关闭弹出层。弹层可跨过窗口和对话框的边缘，窗口外的内容仍能点击。背景遮罩只覆盖宿主窗口。

```python
for flag in (True, False):
    p = Popover(close_on_scroll=flag)
    p.set_content(PopoverContent())
    popovers.append(p)
```

### 禁用、动画与主题

`is_disabled` 默认 `False`（禁用时若已打开则立即关闭），`disable_animation` 关闭所有开关动画，`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`。运行期用 `set_is_disabled()` / `set_theme()`，`set_fade_durations()` 调整打开/关闭过渡时长。

```python
for t in ("auto", "light", "dark"):
    p = Popover(theme=t)
    p.set_content(PopoverContent())
    popovers.append(p)
p = Popover(is_disabled=True, disable_animation=True)
p.set_fade_durations(200, 120)
p.set_is_disabled(False)
```

### 开关控制与信号

`open(near)` 打开并定位到触发器，`close()` 播放淡出后收起，`toggle()` 按当前状态切换；`is_open()` / `is_closing()` 读取状态，`reposition()` 在内容布局变化后重新测量并定位已打开的浮层。`opened()` / `closed()` 在开合时发出。

```python
btn = Button("点我")
layout.addWidget(btn)
p = Popover(placement="bottom", color="default")
c = PopoverContent()
c.layout().addWidget(Body("Hello"))
p.set_content(c)
p.attach(btn)
p.opened.connect(lambda: print("opened"))
p.closed.connect(lambda: print("closed"))
p.open(btn)
print(p.is_open(), p.is_closing(), p.content())
p.reposition()
p.toggle()
p.close()
```

### 运行期更新

外观、方位、遮罩、禁用态与主题都能运行期修改。

```python
p.set_color("primary")
p.set_size("lg")
p.set_radius("lg")
p.set_shadow("lg")
p.set_placement("top-start")
p.set_backdrop("transparent")
p.set_arrow(False)
p.set_trigger_variant("flat")
p.set_fade_durations(200, 150)
p.set_is_disabled(False)
p.set_theme("dark")
```

## 状态、键盘与焦点

- `opened()` / `closed()` 在浮层打开与收起后发出；`is_closing()` 标识正在播放收起动画。
- `_GlobalClickCatcher` 拦截全局鼠标按下实现「点击外部关闭」；`close_on_scroll=True` 时宿主滚动也会关闭。
- `showEvent()` 在 Qt 原生样式处理后关闭系统外框，`hideEvent()` 把 `_is_open` 同步为 `False`，保证 `toggle()` 下次能正常打开。
- 窗口尺寸变化时，弹层会重新定位。
- `theme="auto"` 时跟随 `ThemeProvider`，全局亮暗切换会重算底色、箭头与阴影配色。

## 行为与边界

- `placement` 非法值被 `set_placement()` 忽略；合法集合为十二档方位。
- 默认以触发器中心所在屏幕的可用区域为界。首选方向放不下时，弹层会尝试反向展开、调整对齐或平移。`allow_flip=False` 保留指定方位，靠近屏幕边缘时可能有部分内容超出屏幕。
- `arrow=True` 与 `shadow` 都会改变内容四周为阴影与箭头预留的边距（`frame_margins()` 可读取）。
- `is_disabled=True` 时若浮层已打开会立即关闭；`disable_animation` 关闭所有开关动画。
- `set_content()` 替换内容控件；内容布局变化后需 `reposition()` 重新测量已打开的浮层。
- 浮层鼠标透明子树由 `HitThroughMixin` 处理命中测试；请持有 `Popover` 引用避免被 Python 回收。

## API

### 构造参数

| 参数                    | 类型              | 默认值          | 说明                              |
| ----------------------- | ----------------- | --------------- | --------------------------------- |
| `color`                 | `str`             | `"default"`     | 底色语义色名                      |
| `size`                  | `str`             | `"md"`          | `sm` / `md` / `lg`                |
| `radius`                | `str`             | `"md"`          | 圆角档位                          |
| `shadow`                | `str`             | `"md"`          | `sm` / `md` / `lg` / `none`       |
| `placement`             | `str`             | `"top"`         | 十二档弹出方位                    |
| `backdrop`              | `str`             | `"transparent"` | `transparent` / `opaque` / `blur` |
| `arrow`                 | `bool`            | `False`         | 显示指向触发器的箭头              |
| `trigger_scale_on_open` | `bool`            | `True`          | 打开时缩放触发器                  |
| `trigger_variant`       | `str`             | `"flat"`        | 触发控件视觉变体                  |
| `allow_flip`            | `bool`            | `True`          | 越界自动翻转方向                  |
| `is_disabled`           | `bool`            | `False`         | 禁用交互                          |
| `disable_animation`     | `bool`            | `False`         | 关闭所有开关动画                  |
| `close_on_scroll`       | `bool`            | `True`          | 宿主滚动时关闭                    |
| `blur_quality`          | `str`             | `"fast"`        | 模糊质量                          |
| `theme`                 | `str`             | `"auto"`        | `auto` / `light` / `dark`         |
| `parent`                | `QWidget \| None` | `None`          | Qt 父控件                         |

全部为位置参数或关键字参数均可（无仅关键字约束）。`PopoverContent` 只接受 `parent`。

### 公共方法

| 方法                                                                                                      | 所属类                 | 说明                        |
| --------------------------------------------------------------------------------------------------------- | ---------------------- | --------------------------- |
| `set_content(widget)` / `content()`                                                                       | `Popover`              | 内容控件读写                |
| `open(near)` / `close()` / `toggle()` / `is_open()` / `is_closing()`                                      | `Popover`              | 开关与状态                  |
| `reposition()` / `frame_margins()` / `set_fade_durations(duration_in, duration_out)`                      | `_PopoverApiMixin`     | 重定位、边距与过渡时长      |
| `set_color(color)` / `set_size(size)` / `set_radius(radius)` / `set_shadow(shadow)`                       | `_PopoverApiMixin`     | 外观档位                    |
| `set_placement(placement)` / `set_backdrop(kind)` / `set_arrow(enabled)` / `set_trigger_variant(variant)` | `_PopoverApiMixin`     | 方位、遮罩、箭头与触发变体  |
| `set_is_disabled(disabled)` / `set_theme(theme)`                                                          | `_PopoverApiMixin`     | 禁用与主题                  |
| `attach(trigger)`                                                                                         | `_PopoverTriggerMixin` | 把任意 `QWidget` 设为触发器 |
| `current_bg_color()` / `current_corner_radius()` / `paintEvent(event)`                                    | `_PopoverPaintMixin`   | 底色、圆角与自绘            |
| `showEvent(event)` / `hideEvent(event)` / `moveEvent(event)` / `resizeEvent(event)`                       | `Popover`              | 显示与几何事件              |
| `eventFilter(obj, event)`                                                                                 | `_GlobalClickCatcher`  | 点击外部关闭                |

### 信号

| 信号     | 载荷 | 触发时机     |
| -------- | ---- | ------------ |
| `opened` | —    | 浮层打开     |
| `closed` | —    | 浮层收起完成 |

### 可选值

| 档位表             | 取值                                                                                                                                                    |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `VALID_PLACEMENTS` | `top` / `top-start` / `top-end` / `bottom` / `bottom-start` / `bottom-end` / `left` / `left-start` / `left-end` / `right` / `right-start` / `right-end` |
| `color`            | `default` / `primary` / `secondary` / `success` / `warning` / `danger`                                                                                  |
| `size` / `radius`  | `sm` / `md` / `lg`；圆角档位含 `none` / `full`                                                                                                          |
| `shadow`           | `none` / `sm` / `md` / `lg`                                                                                                                             |
| `backdrop`         | `transparent` / `opaque` / `blur`                                                                                                                       |
| `theme`            | `auto` / `light` / `dark`                                                                                                                               |

## 运行示例

- [`examples/popover/demo.py`](../../examples/popover/demo.py)：十二种方位、语义色、阴影、圆角、遮罩、任意内容插槽、hover 触发器与箭头。
