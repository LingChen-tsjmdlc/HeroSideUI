# Card —— 卡片

`Card` 是带 `CardHeader` / `CardBody` / `CardFooter` 插槽的容器，支持阴影、圆角、hover 过渡、按压交互、磨砂效果与禁用态；阴影不占布局，卡片尺寸就是可视尺寸。

## 本页内容

- [Card —— 卡片](#card--卡片)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [三段结构](#三段结构)
    - [阴影](#阴影)
    - [圆角](#圆角)
    - [悬停过渡](#悬停过渡)
    - [按压交互](#按压交互)
    - [禁用状态](#禁用状态)
    - [磨砂效果](#磨砂效果)
    - [全宽](#全宽)
    - [主题](#主题)
    - [分割线](#分割线)
    - [插槽内边距](#插槽内边距)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [Card 构造参数](#card-构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

`CardHeader` / `CardBody` / `CardFooter` 是三个插槽容器，一并导出。

```python
from hero_side_ui import Card, CardBody, CardFooter, CardHeader
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget
from hero_side_ui import Card, CardBody, CardFooter, CardHeader, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

card = Card(shadow="sm", radius="lg")
card.add_header(CardHeader())
card.add_body(CardBody())
card.add_footer(CardFooter())
card.body().layout().addWidget(QLabel("卡片内容"))
layout.addWidget(card)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 三段结构

`CardHeader` / `CardBody` / `CardFooter` 分别是上、中、下插槽容器，用 `add_header()` / `add_body()` / `add_footer()` 装配，`header()` / `body()` / `footer()` 读取；插槽自带布局，可直接 `addWidget()`。

```python
from PySide6.QtWidgets import QLabel

card = Card()
head = CardHeader()
head.layout().addWidget(QLabel("标题"))
body = CardBody()
body.layout().addWidget(QLabel("正文内容"))
foot = CardFooter()
foot.layout().addWidget(QLabel("底部"))
card.add_header(head)
card.add_body(body)
card.add_footer(foot)
layout.addWidget(card)
print(card.header(), card.body(), card.footer())
```

### 阴影

`shadow` 取 `none` / `sm` / `md` / `lg`，默认 `sm`；阴影由公共阴影层绘制，不占布局尺寸。运行期用 `set_shadow()` 切换。

```python
for s in ("none", "sm", "md", "lg"):
    card = Card(shadow=s)
    card.add_body(CardBody())
    layout.addWidget(card)
```

> 注意：贴着父控件边缘的一侧阴影会被父控件裁掉，需要时给父容器留边距。

### 圆角

`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `lg`；档位对应像素见「API → 可选值」。

```python
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Card(radius=r, shadow="none"))
```

### 悬停过渡

`is_hoverable` 默认 `False`，开启后鼠标进入/离开播放底色过渡；`current_bg_color()` 返回主题与 hover 解析后的实际底色。

```python
for flag in (False, True):
    card = Card(is_hoverable=flag)
    card.add_body(CardBody())
    layout.addWidget(card)
print(card.current_bg_color())
```

### 按压交互

`is_pressable` 默认 `False`，开启后有按压缩放与水波纹，释放点仍在卡内才发 `pressed()`；`CardPressMixin` 会把内容子树的鼠标按压透传给卡片。

```python
card = Card(is_pressable=True)
card.pressed.connect(lambda: print("pressed"))
card.add_body(CardBody())
layout.addWidget(card)
```

### 禁用状态

`is_disabled` 默认 `False`，禁用时拦截交互并显示禁用配色。运行期用 `set_is_disabled()` 切换。

```python
layout.addWidget(Card(is_disabled=False))
layout.addWidget(Card(is_disabled=True))
```

### 磨砂效果

`is_blurred` 控制内容区半透明磨砂，`is_footer_blurred` 只作用于 footer 并带上边分隔线；两者默认 `False`。`CardFooter.set_blurred()` 也可单独标记。

```python
card = Card(is_blurred=True)
card.add_body(CardBody())
layout.addWidget(card)

card2 = Card(is_footer_blurred=True)
footer = CardFooter()
footer.set_blurred(True)
card2.add_footer(footer)
layout.addWidget(card2)
```

### 全宽

`full_width` 默认 `False`，为 `True` 时横向撑满父布局；缺省时宽度策略为 `Preferred`。

```python
layout.addWidget(Card(full_width=False))
layout.addWidget(Card(full_width=True))
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；运行期用 `set_theme()` 切换并维护注册状态。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Card(theme=t))
```

### 分割线

`add_divider()` 在末尾追加水平分割线，`insert_divider(index)` 在指定位置插入。

```python
card = Card()
card.add_header(CardHeader())
card.add_body(CardBody())
card.add_divider()
card.add_footer(CardFooter())
layout.addWidget(card)
```

### 插槽内边距

三个插槽都有 `set_padding(p)` 设置四向内边距；`CardBody` 还会在尺寸变化时同步内部自动换行文字的高度。

```python
body = CardBody()
body.set_padding(20)
card = Card()
card.add_body(body)
layout.addWidget(card)
```

### 运行期更新

外观与交互开关都能运行期修改，无需重建卡片。

```python
card = Card()
card.set_shadow("lg")
card.set_radius("md")
card.set_theme("dark")
card.set_is_hoverable(True)
card.set_is_pressable(True)
card.set_is_disabled(False)
card.set_is_blurred(True)
card.set_is_footer_blurred(True)
card.set_full_width(True)
```

## 状态、键盘与焦点

- `enterEvent()` / `leaveEvent()` 在 `is_hoverable` 时驱动 hover 过渡进度；`current_bg_color()` 返回当前实际底色。
- `CardPressMixin` 用事件过滤器把内容子树的鼠标按压透传给卡片，文字等子控件仍可正常处理自己的事件；`mouseReleaseEvent()` 只在释放点位于卡内时发 `pressed()`。
- 组件是 `QWidget` 容器，不设置键盘焦点，交互以鼠标为主。
- `theme="auto"` 时注册到 `ThemeProvider`，全局亮暗切换会重算卡片与插槽样式。

## 行为与边界

- 阴影由公共阴影层在父控件里挂兄弟层绘制，不占卡片布局尺寸；`set_shadow()` 会重算外壳边距。
- `is_pressable` 开启时按需补建按压缩放与水波纹效果，挂在内层内容控件上。
- `is_footer_blurred` 会联动已有 footer 的磨砂态；`CardFooter.set_blurred()` 只记录标记，样式由 `Card` 统一下发。
- 三个插槽的 `set_padding()` 只更新仍由 `Card` 管理的边距；自定义过的边距不会被默认值覆盖。
- `add_header()` / `add_body()` / `add_footer()` 追加插槽并应用分区样式；`header()` / `body()` / `footer()` 返回当前插槽或 `None`。

## API

### Card 构造参数

| 参数                | 类型              | 默认值   | 说明                                  |
| ------------------- | ----------------- | -------- | ------------------------------------- |
| `shadow`            | `str`             | `"sm"`   | `none` / `sm` / `md` / `lg`           |
| `radius`            | `str`             | `"lg"`   | 圆角档位                              |
| `is_hoverable`      | `bool`            | `False`  | 启用 hover 底色过渡                   |
| `is_pressable`      | `bool`            | `False`  | 启用按压缩放、水波纹与 `pressed` 信号 |
| `is_disabled`       | `bool`            | `False`  | 禁用态                                |
| `is_blurred`        | `bool`            | `False`  | 内容区半透明磨砂                      |
| `is_footer_blurred` | `bool`            | `False`  | footer 磨砂并带上边分隔线             |
| `full_width`        | `bool`            | `False`  | 横向撑满父布局                        |
| `theme`             | `str`             | `"auto"` | `auto` / `light` / `dark`             |
| `parent`            | `QWidget \| None` | `None`   | Qt 父对象                             |

### 公共方法

| 方法                                                                   | 所属类                                   | 说明                              |
| ---------------------------------------------------------------------- | ---------------------------------------- | --------------------------------- |
| `add_header(header)` / `add_body(body)` / `add_footer(footer)`         | `Card`                                   | 追加三段插槽并应用分区样式        |
| `header()` / `body()` / `footer()`                                     | `Card`                                   | 返回当前插槽或 `None`             |
| `add_divider()` / `insert_divider(index)`                              | `Card`                                   | 追加或插入水平分割线              |
| `current_bg_color()`                                                   | `Card`                                   | 返回主题与 hover 解析后的实际底色 |
| `set_shadow(s)` / `set_radius(r)` / `set_theme(t)`                     | `Card`                                   | 更新外观档位与主题                |
| `set_is_hoverable(v)` / `set_is_pressable(v)` / `set_is_disabled(v)`   | `Card`                                   | 更新交互开关                      |
| `set_is_blurred(v)` / `set_is_footer_blurred(v)` / `set_full_width(v)` | `Card`                                   | 更新磨砂与宽度策略                |
| `enterEvent(event)` / `leaveEvent(event)`                              | `Card`                                   | 驱动 hover 过渡                   |
| `install_press_forwarding(content)` / `eventFilter(obj, event)`        | `CardPressMixin`                         | 把内容子树鼠标事件透传给卡片      |
| `mousePressEvent(event)` / `mouseReleaseEvent(event)`                  | `CardPressMixin`                         | 按压动画与 `pressed` 判定         |
| `set_padding(p)`                                                       | `CardHeader` / `CardBody` / `CardFooter` | 设置插槽四向内边距                |
| `set_blurred(b)`                                                       | `CardFooter`                             | 记录 footer 磨砂标记              |
| `resizeEvent(event)`                                                   | `CardBody`                               | 同步内部换行文字高度              |

### 信号

| 信号      | 载荷 | 触发时机                          |
| --------- | ---- | --------------------------------- |
| `pressed` | —    | `is_pressable` 且释放点仍在卡内时 |

### 可选值

| 档位表   | 取值                                                             |
| -------- | ---------------------------------------------------------------- |
| `shadow` | `none` / `sm` / `md` / `lg`                                      |
| `radius` | `none` 0px / `sm` 4px / `md` 8px / `lg` 14px / `full` 按高度折算 |
| `theme`  | `auto` / `light` / `dark`                                        |

## 运行示例

- [`examples/card/demo.py`](../../examples/card/demo.py)：阴影、圆角、hover、按压、禁用、磨砂、全宽与三段插槽装配。
