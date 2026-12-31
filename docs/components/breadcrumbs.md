# Breadcrumbs —— 面包屑导航

`Breadcrumbs` 把 `BreadcrumbItem` 声明式配置渲染成一条导航链，支持容器变体、语义色、下划线模式、自定义分隔符与超长路径的省略号折叠；点击项时按 key 发出动作信号。

## 本页内容

- [Breadcrumbs —— 面包屑导航](#breadcrumbs--面包屑导航)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [条目配置](#条目配置)
    - [容器变体](#容器变体)
    - [语义色](#语义色)
    - [尺寸](#尺寸)
    - [圆角](#圆角)
    - [下划线模式](#下划线模式)
    - [分隔符](#分隔符)
    - [隐藏分隔符](#隐藏分隔符)
    - [折叠与省略号](#折叠与省略号)
    - [当前项与禁用](#当前项与禁用)
    - [项级内容与胶囊项](#项级内容与胶囊项)
    - [点击回调与信号](#点击回调与信号)
    - [主题](#主题)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [Breadcrumbs 构造参数](#breadcrumbs-构造参数)
    - [BreadcrumbItem 构造参数](#breadcrumbitem-构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

`BreadcrumbItem` 是纯配置类，不继承 `QWidget`，由 `Breadcrumbs` 负责渲染。

```python
from hero_side_ui import BreadcrumbItem, Breadcrumbs
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import BreadcrumbItem, Breadcrumbs, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

crumbs = Breadcrumbs(items=[
    BreadcrumbItem("首页", key="home"),
    BreadcrumbItem("组件", key="components"),
    BreadcrumbItem("面包屑", key="breadcrumbs"),
])
crumbs.action_triggered.connect(lambda key: print("action:", key))
layout.addWidget(crumbs)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 条目配置

`items` 接受 `BreadcrumbItem` 列表；`label` 是必填显示文本，`key` 为 `None` 时由容器按下标补齐。运行期用 `set_items()` 整体替换并重建。

```python
layout.addWidget(Breadcrumbs(items=[BreadcrumbItem("首页")]))
layout.addWidget(Breadcrumbs(items=[
    BreadcrumbItem("首页", key="home"),
    BreadcrumbItem("文档", key="docs"),
    BreadcrumbItem("当前页", key="current"),
]))
```

### 容器变体

`variant` 取 `solid` / `bordered` / `light`，默认 `light`，非法值回退 `light`：`light` 无底色无内边距，`solid` 容器实底，`bordered` 容器描边。

```python
for v in ("solid", "bordered", "light"):
    layout.addWidget(Breadcrumbs(
        items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页")], variant=v,
    ))
```

### 语义色

`color` 取 `foreground` / `primary` / `secondary` / `success` / `warning` / `danger`，默认 `foreground`，非法值回退 `foreground`；它是列表级默认色，项级 `color` 可覆盖。

```python
for c in ("foreground", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Breadcrumbs(
        items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页")], color=c,
    ))
```

### 尺寸

`size` 取 `sm` / `md` / `lg`，默认 `md`，非法值回退 `md`；决定字号、容器与项内边距。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Breadcrumbs(
        items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页")], size=s,
    ))
```

### 圆角

`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `sm`，非法值回退 `sm`；`full` 按内容高度折算为胶囊形，档位对应像素见「API → 可选值」。

```python
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Breadcrumbs(
        items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页")],
        variant="solid", radius=r,
    ))
```

### 下划线模式

`underline` 取 `none` / `active` / `hover` / `focus` / `always`，默认 `hover`，非法值回退 `hover`；`focus` 的桌面语义是被点击后持续显示，直到点击其它项转移。项级 `underline` 可覆盖。

```python
for u in ("none", "active", "hover", "focus", "always"):
    layout.addWidget(Breadcrumbs(
        items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页")], underline=u,
    ))
```

### 分隔符

`separator` 接受 `QWidget`、字符串或 `None`，默认 `None` 使用自绘的 chevron 箭头；字符串是桌面端扩展的文本分隔符。项级 `separator` 可覆盖全局设置。

```python
from PySide6.QtWidgets import QLabel

layout.addWidget(Breadcrumbs(
    items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页")],
))
layout.addWidget(Breadcrumbs(
    items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页")], separator="/",
))
layout.addWidget(Breadcrumbs(
    items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页")],
    separator=QLabel(">"),
))
layout.addWidget(Breadcrumbs(
    items=[BreadcrumbItem("首页", separator="·"), BreadcrumbItem("当前页")],
))
```

### 隐藏分隔符

`hide_separator` 默认 `False`，为 `True` 时全局隐藏分隔符；项级 `hide_separator` 可单项隐藏该项前的分隔符。

```python
layout.addWidget(Breadcrumbs(
    items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页")], hide_separator=True,
))
layout.addWidget(Breadcrumbs(
    items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页", hide_separator=True)],
))
```

### 折叠与省略号

`max_items` 默认 8，达到该数量触发折叠；`items_before_collapse` 默认 1、`items_after_collapse` 默认 2 决定前后保留项数，`max_items` 下限为 2。折叠位置显示省略号，点击触发第一个被折叠项；`render_ellipsis` 可自定义省略号控件。

```python
items = [BreadcrumbItem(f"第 {i} 级", key=str(i)) for i in range(10)]
layout.addWidget(Breadcrumbs(items=items, max_items=5,
                             items_before_collapse=1, items_after_collapse=2))
layout.addWidget(Breadcrumbs(items=items, max_items=5,
                             items_before_collapse=2, items_after_collapse=1))

from PySide6.QtWidgets import QLabel
layout.addWidget(Breadcrumbs(
    items=items, max_items=5,
    render_ellipsis=lambda collapsed: QLabel(f"…{len(collapsed)}"),
))
```

### 当前项与禁用

`BreadcrumbItem.is_current` 为 `None` 时由末项（`isLast`）自动推断，显式布尔值优先。`Breadcrumbs.is_disabled` 全局禁用末项之外的所有项；项级 `is_disabled` 单独控制某项。

```python
layout.addWidget(Breadcrumbs(items=[
    BreadcrumbItem("首页"), BreadcrumbItem("中间", is_current=True),
    BreadcrumbItem("末页"),
]))
layout.addWidget(Breadcrumbs(
    items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页")], is_disabled=True,
))
layout.addWidget(Breadcrumbs(items=[
    BreadcrumbItem("首页", is_disabled=True), BreadcrumbItem("当前页"),
]))
```

### 项级内容与胶囊项

`start_content` / `end_content` 在项文字前后插入 `QWidget`；`bordered` 是桌面端扩展的胶囊边框项；项级 `color` / `size` / `underline` 覆盖列表级配置。

```python
from PySide6.QtWidgets import QLabel

layout.addWidget(Breadcrumbs(items=[
    BreadcrumbItem("首页", start_content=QLabel("#")),
    BreadcrumbItem("文档", end_content=QLabel("*"), color="primary"),
    BreadcrumbItem("当前页", size="lg", underline="always"),
]))
layout.addWidget(Breadcrumbs(items=[
    BreadcrumbItem("菜单", bordered=True),
    BreadcrumbItem("当前页", bordered=True),
]))
```

### 点击回调与信号

`on_action` 是 `action_triggered(str)` 的便捷回调，`BreadcrumbItem.on_press` 是项级点击回调；`item_pressed(object)` 携带被点击的 `BreadcrumbItem`，`action_triggered(str)` 携带 key。

```python
crumbs = Breadcrumbs(
    items=[BreadcrumbItem("首页", key="home", on_press=lambda: print("home")),
           BreadcrumbItem("当前页", key="current")],
    on_action=lambda key: print("action:", key),
)
crumbs.action_triggered.connect(lambda key: print("signal:", key))
crumbs.item_pressed.connect(lambda item: print("item:", item.label))
layout.addWidget(crumbs)
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；同时注册到 `FontProvider`，全局字体变化会重建整条链。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Breadcrumbs(
        items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页")], theme=t,
    ))
```

### 运行期更新

列表级配置与整条链都能运行期修改，setter 会重建渲染。

```python
crumbs = Breadcrumbs(items=[BreadcrumbItem("首页"), BreadcrumbItem("当前页")])
crumbs.set_variant("bordered")
crumbs.set_color("primary")
crumbs.set_size("lg")
crumbs.set_disabled(False)
crumbs.set_separator("/")
crumbs.set_theme("dark")
crumbs.set_items([BreadcrumbItem("新首页"), BreadcrumbItem("新当前页")])
```

## 状态、键盘与焦点

- 项渲染件 `_Crumb` 通过 `enterEvent()` / `leaveEvent()` 维护 hover，`mousePressEvent()` / `mouseReleaseEvent()` 维护按压；只有释放点仍在项内才算一次有效点击。
- 文字颜色有常态、hover 提亮、按压变淡三种状态，禁用项半透明；`focusInEvent()` / `focusOutEvent()` 记录键点焦点并重绘。
- `underline="focus"` 时用 `set_clicked()` 记录被点击项的持久标记，点击其它项后转移。
- `action_triggered(str)` 在有效点击时发出 key，`item_pressed(object)` 发出配置对象，`pressed` 是项级渲染件信号。

## 行为与边界

- 非法 `variant` / `color` / `size` / `radius` / `underline` 静默回退各自默认值。
- `key` 为 `None` 时由容器按下标补齐；`is_current` 为 `None` 时按末项推断，显式值优先于推断。
- `is_disabled=True` 时全局禁用末项之外的项；末项始终是当前态且不受全局禁用影响。
- 折叠阈值 `max_items` 下限为 2；`items_before_collapse` 与 `items_after_collapse` 下限为 0。
- 省略号默认用三点图标，点击触发第一个被折叠项；`render_ellipsis` 返回 `None` 时回退默认图标。
- `disable_animation` 当前版本未消费；`set_items()` / `set_separator()` / `set_variant()` / `set_color()` / `set_size()` / `set_disabled()` 都会重建整条链。
- 重建时会尽量复用签名相同的项渲染件；容器宽度策略为 `Maximum`，不会被父布局拉伸。

## API

### Breadcrumbs 构造参数

| 参数                    | 类型                            | 默认值                                   | 说明                                             |
| ----------------------- | ------------------------------- | ---------------------------------------- | ------------------------------------------------ |
| `items`                 | `list[BreadcrumbItem] \| None`  | `None`                                   | 面包屑项列表，唯一位置参数                       |
| `variant`               | `str`                           | `"light"`                                | `solid` / `bordered` / `light`                   |
| `color`                 | `str`                           | `"foreground"`                           | 列表级默认色                                     |
| `size`                  | `str`                           | `"md"`                                   | `sm` / `md` / `lg`                               |
| `radius`                | `str`                           | `"sm"`                                   | `none` / `sm` / `md` / `lg` / `full`             |
| `underline`             | `str`                           | `"hover"`                                | `none` / `active` / `hover` / `focus` / `always` |
| `separator`             | `QWidget \| str \| None`        | `None`                                   | 全局分隔符，`None` 为 chevron                    |
| `max_items`             | `int`                           | `BREADCRUMBS_MAX_ITEMS`（8）             | 触发折叠的最少项数，下限 2                       |
| `items_before_collapse` | `int`                           | `BREADCRUMBS_ITEMS_BEFORE_COLLAPSE`（1） | 折叠后保留的前段项数                             |
| `items_after_collapse`  | `int`                           | `BREADCRUMBS_ITEMS_AFTER_COLLAPSE`（2）  | 折叠后保留的后段项数                             |
| `hide_separator`        | `bool`                          | `False`                                  | 全局隐藏分隔符                                   |
| `is_disabled`           | `bool`                          | `False`                                  | 全局禁用（末项除外）                             |
| `disable_animation`     | `bool`                          | `False`                                  | 关闭动画，当前版本未消费                         |
| `render_ellipsis`       | `Callable[[], QWidget] \| None` | `None`                                   | 自定义省略号控件工厂                             |
| `on_action`             | `Callable[[str], None] \| None` | `None`                                   | 点击回调，接收 key                               |
| `theme`                 | `str`                           | `"auto"`                                 | `auto` / `light` / `dark`                        |
| `parent`                | `QWidget \| None`               | `None`                                   | Qt 父对象                                        |

除 `items` 外均为仅关键字参数。

### BreadcrumbItem 构造参数

| 参数             | 类型                         | 默认值  | 说明                          |
| ---------------- | ---------------------------- | ------- | ----------------------------- |
| `label`          | `str`                        | 必填    | 显示文本，唯一位置参数        |
| `key`            | `str \| None`                | `None`  | 稳定标识，`None` 时按下标补齐 |
| `color`          | `str \| None`                | `None`  | 项级语义色覆盖                |
| `size`           | `str \| None`                | `None`  | 项级尺寸覆盖                  |
| `underline`      | `str \| None`                | `None`  | 项级下划线模式覆盖            |
| `start_content`  | `QWidget \| None`            | `None`  | 文字前插入的控件              |
| `end_content`    | `QWidget \| None`            | `None`  | 文字后插入的控件              |
| `separator`      | `QWidget \| str \| None`     | `None`  | 项级分隔符                    |
| `is_current`     | `bool \| None`               | `None`  | 是否当前项，`None` 由末项推断 |
| `hide_separator` | `bool`                       | `False` | 隐藏该项前的分隔符            |
| `is_disabled`    | `bool`                       | `False` | 禁用该项                      |
| `bordered`       | `bool`                       | `False` | 胶囊边框项（桌面扩展）        |
| `on_press`       | `Callable[[], None] \| None` | `None`  | 项级点击回调                  |

除 `label` 外均为仅关键字参数。

### 公共方法

| 方法                                                  | 所属类        | 说明                                |
| ----------------------------------------------------- | ------------- | ----------------------------------- |
| `set_items(items)`                                    | `Breadcrumbs` | 替换整条面包屑并重建                |
| `set_separator(separator)`                            | `Breadcrumbs` | 替换全局分隔符并重建                |
| `set_variant(variant)`                                | `Breadcrumbs` | 切换容器变体并重建                  |
| `set_color(color)`                                    | `Breadcrumbs` | 切换列表级默认色并重建              |
| `set_size(size)`                                      | `Breadcrumbs` | 切换尺寸档位并重建                  |
| `set_disabled(disabled)`                              | `Breadcrumbs` | 切换全局禁用并重建，末项保持当前态  |
| `set_theme(theme)`                                    | `Breadcrumbs` | 切换主题并维护 `ThemeProvider` 注册 |
| `item()`                                              | `_Crumb`      | 返回该项的配置对象                  |
| `set_hover(hover)` / `set_pressed(pressed)`           | `_Crumb`      | 更新悬停/按压态并重绘               |
| `set_clicked(clicked)`                                | `_Crumb`      | `underline="focus"` 的持久标记      |
| `enterEvent(event)` / `leaveEvent(event)`             | `_Crumb`      | 维护 hover 状态                     |
| `mousePressEvent(event)` / `mouseReleaseEvent(event)` | `_Crumb`      | 按压态与有效点击判定                |
| `focusInEvent(event)` / `focusOutEvent(event)`        | `_Crumb`      | 键盘焦点标记                        |
| `paintEvent(event)`                                   | `_Chevron`    | 自绘 chevron 分隔符                 |

### 信号

| 信号               | 载荷                         | 触发时机                         |
| ------------------ | ---------------------------- | -------------------------------- |
| `action_triggered` | `str`                        | 有效点击时发出该项 key           |
| `item_pressed`     | `object`（`BreadcrumbItem`） | 有效点击时发出配置对象           |
| `pressed`          | `object`                     | 项渲染件内部按压信号，供容器转发 |

### 可选值

| 档位表                         | 取值                                                                      |
| ------------------------------ | ------------------------------------------------------------------------- |
| `VALID_BREADCRUMBS_VARIANTS`   | `solid` / `bordered` / `light`                                            |
| `VALID_BREADCRUMBS_COLORS`     | `foreground` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `VALID_BREADCRUMBS_SIZES`      | `sm` / `md` / `lg`                                                        |
| `VALID_BREADCRUMBS_RADII`      | `none` / `sm` / `md` / `lg` / `full`（0 / 8 / 12 / 14 / 胶囊）            |
| `VALID_BREADCRUMBS_UNDERLINES` | `none` / `active` / `hover` / `focus` / `always`                          |
| 折叠预设                       | `max_items=8`、`items_before_collapse=1`、`items_after_collapse=2`        |

## 运行示例

- [`examples/breadcrumbs/demo.py`](../../examples/breadcrumbs/demo.py)：变体、语义色、尺寸、圆角、下划线、分隔符、折叠与项级配置。
