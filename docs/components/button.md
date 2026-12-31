# Button —— 按钮

`Button` 继承 `QPushButton`，用语义色、变体和尺寸档位渲染按钮，同时保留 Qt 原生信号与布局行为；`ButtonGroup` 把多个按钮水平拼接成连续圆角的一组，并为成员提供可覆盖的默认配置。

## 本页内容

- [安装与导入](#安装与导入)
- [快速开始](#快速开始)
- [用法](#用法)
  - [颜色](#颜色)
  - [变体](#变体)
  - [尺寸](#尺寸)
  - [圆角](#圆角)
  - [图标](#图标)
  - [仅图标按钮](#仅图标按钮)
  - [禁用](#禁用)
  - [全宽](#全宽)
  - [主题](#主题)
  - [动画](#动画)
  - [运行期更新与配置继承](#运行期更新与配置继承)
  - [按钮组](#按钮组)
- [状态、键盘与焦点](#状态键盘与焦点)
- [行为与边界](#行为与边界)
- [API](#api)
- [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import Button, ButtonGroup
```

`Button` 是按钮本体；`ButtonGroup` 是水平拼接的容器，负责合并相邻描边、只在组外侧保留圆角，并给成员下发可覆盖的默认配置。

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Button, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
btn = Button("保存", color="primary", variant="solid")
btn.clicked.connect(lambda: print("clicked"))
layout.addWidget(btn)
window.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与 `btn`。`clicked` 是 `QPushButton` 原生信号；组件额外提供 `configuration_changed`，供按钮组等容器在有效配置变化后刷新布局。

## 用法

### 颜色

`color` 默认 `primary`，取语义色档位；未命中的值回退到 `primary`。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Button(c.title(), color=c))
```

| 档位 | 语义 | 典型用途 |
| --- | --- | --- |
| `default` | 中性灰 | 普通操作 |
| `primary` | 主色 | 页面主操作 |
| `secondary` | 紫色 | 并列的次要操作 |
| `success` | 绿色 | 成功、确认 |
| `warning` | 橙色 | 需要注意的操作 |
| `danger` | 红色 | 删除、不可撤销 |

### 变体

`variant` 决定填充、描边与阴影方式，默认 `solid`，取 `solid` / `bordered` / `flat` / `light` / `faded` / `shadow` / `ghost`。

```python
for v in ("solid", "bordered", "flat", "light", "faded", "shadow", "ghost"):
    layout.addWidget(Button(v.title(), variant=v, color="primary"))
```

| 变体 | 视觉效果 |
| --- | --- |
| `solid` | 语义色实底 + 对比色文字，可带语义色阴影 |
| `bordered` | 透明底 + 语义色描边 |
| `flat` | 透明底，hover 时叠加语义色浅底 |
| `light` | 常驻浅色底 + 语义色文字 |
| `faded` | 更淡的底色 + 描边 |
| `shadow` | 实底 + 明显投影 |
| `ghost` | 无底色，hover/press 时才出现语义色 |

### 尺寸

`size` 默认 `md`，桌面端提供四档，也接受 `small` / `medium` / `large` 长名称。

```python
for s in ("sm", "md", "lg", "xl", "small", "medium", "large"):
    layout.addWidget(Button(s, size=s))
```

| 档位 | 总高 | 字号 | 最小宽度 | 默认圆角 | 横向内边距 |
| --- | --- | --- | --- | --- | --- |
| `sm` | 24px | 10px | 48px | 4px | 8px |
| `md` | 32px | 13px | 64px | 8px | 12px |
| `lg` | 40px | 16px | 80px | 12px | 16px |
| `xl` | 48px | 19px | 96px | 16px | 24px |

`icon_only` 模式的正方形边长取同档位总高；字号跟随全局字体配置，不覆盖 `setFont()` 设置的字体。

### 圆角

`radius` 省略或传 `None` 时跟随尺寸默认圆角，可取 `none` / `sm` / `md` / `lg` / `full`，其中 `full` 按按钮高度折算为胶囊形。

```python
for r in (None, "none", "sm", "md", "lg", "full", "no", "small", "medium", "large"):
    layout.addWidget(Button(str(r), radius=r))
```

`no` / `small` / `medium` / `large` 是对应档位的兼容别名。

### 图标

`icon` 接受图标名或 SVG 路径；图标颜色默认按变体、语义色、主题与悬停状态自动取对比色，`icon_size` 覆盖自动计算的尺寸，`icon_color` 显式指定后覆盖自动配色。运行期用 `set_icon()`（等价 `setIcon()`）、`set_icon_size()`、`set_icon_color()` 更新。

```python
layout.addWidget(Button("下载", icon="heroicons--arrow-down-tray-solid", color="primary"))
layout.addWidget(Button("删除", icon="heroicons--trash-solid", color="danger", variant="flat"))
layout.addWidget(Button("自定义", icon="heroicons--star-solid", icon_size=20,
                        icon_color="#f5a524"))
btn.set_icon("heroicons--check-solid")
btn.set_icon_size(None)
btn.set_icon_color(None)
```

### 仅图标按钮

`icon_only=True` 时按钮为正方形，`icon_only_side` 可强制指定边长；运行期用 `set_icon_only()` 与 `set_icon_only_side()` 切换，切回普通按钮时固定尺寸约束会被清除。

```python
for side in (None, 32, 44):
    layout.addWidget(Button(icon_only=True, icon="heroicons--check-solid",
                            color="primary", variant="flat", icon_only_side=side))

btn.set_icon_only(True)
btn.set_icon_only_side(40)
btn.set_icon_only_side(None)
btn.set_icon_only(False)
```

### 禁用

`is_disabled` 默认 `False`；禁用态由组件与 Qt 的 `setEnabled()` 同步，并有独立的禁用配色，按压缩放与水波纹也随之停用。

```python
for flag in (False, True):
    layout.addWidget(Button(f"禁用={flag}", is_disabled=flag))
btn.set_is_disabled(True)
btn.set_is_disabled(False)
```

### 全宽

`full_width` 默认 `False`，宽度恰好等于内容；为 `True` 时按钮横向撑满父布局，高度仍固定。运行期用 `set_full_width()` 切换。

```python
for flag in (False, True):
    layout.addWidget(Button(f"全宽={flag}", full_width=flag))
btn.set_full_width(True)
btn.set_full_width(False)
```

### 主题

`theme` 默认 `auto`，取 `auto` / `light` / `dark`；`auto` 跟随全局亮暗切换，固定主题只作用于本按钮。运行期用 `set_theme()` 切换，全局字体变化也会自动同步。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Button(t, theme=t))
btn.set_theme("dark")
btn.set_theme("auto")
```

### 动画

`disable_ripple` 与 `disable_animation` 默认 `False`，可分别或一起关闭水波纹与按压缩放；`disable_animation` 同时关闭两者的动画，键盘激活复用同一套按压反馈。运行期对应 `set_disable_ripple()` / `set_disable_animation()`。

```python
for ripple, anim in ((False, False), (True, False), (False, True), (True, True)):
    layout.addWidget(Button(f"{ripple}/{anim}", disable_ripple=ripple,
                            disable_animation=anim))
btn.set_disable_ripple(True)
btn.set_disable_animation(True)
```

### 运行期更新与配置继承

所有外观都可运行期修改；外观参数省略时按独立默认值解析，加入 `ButtonGroup` 后以组级配置为底，按钮自身显式传入或用 setter 设置的值优先。`effective_options()` 读取合并后的配置，`configuration_changed` 在有效配置变化后发出。

```python
btn.set_color("success")
btn.set_variant("bordered")
btn.set_size("lg")
btn.set_radius("full")
btn.set_theme("dark")
btn.set_icon_only(False)
print(btn.effective_options())

group = ButtonGroup([btn], color="danger", variant="flat", size="lg")
btn.set_color("primary")
btn.reset_group_override("color")
print(btn.group() is group)
btn.clear_group_context()
```

> 注意：`reset_group_override()` 的配置名必须是合法的配置键，否则抛 `ValueError`。

### 按钮组

`ButtonGroup` 水平拼接按钮、合并相邻描边，并让整组只在外侧保留圆角。组级默认值可用 `set_*()` 系列统一修改；未被成员显式覆盖的按钮会跟随变化。

```python
group = ButtonGroup(
    [Button("上一页"), Button("当前页"), Button("下一页")],
    color="primary", variant="bordered", size="md", radius="lg",
)
layout.addWidget(group)
group.set_variant("solid")
group.set_is_disabled(True)
print(group.options(), group.buttons())
old = group.set_buttons([Button("A"), Button("B")])
group.add_button(Button("C"))
group.insert_button(0, Button("D"))
group.remove_button(group.buttons()[0])
group.clear()
```

成员可用 `add_button()`、`insert_button(index, button)`、`remove_button()`、`clear()` 增删或重排；`set_buttons()` 一次替换整个序列并返回被移除的旧按钮（已解除父对象、恢复独立配置并隐藏），不会销毁它们。

> 注意：成员非 `Button` 抛 `TypeError`，重复按钮或父子循环抛 `ValueError`；组级配置无效抛 `ValueError`。

## 状态、键盘与焦点

- 按钮设 `StrongFocus`，可用 `Tab` 遍历并获得焦点环；鼠标追踪与悬停属性开启，悬停时图标色会随状态切换，光标为手型。
- `clicked`、`pressed`、`released` 沿用 `QPushButton` 原生信号；键盘激活与鼠标按压复用同一套按压动画。
- `setEnabled()` / `setDisabled()` 被重写为保留单项覆盖的 setter，禁用态同时停用按压与水波纹反馈。
- `theme="auto"` 时向 `ThemeProvider` 注册并响应亮暗广播；构造期同时向 `FontProvider` 注册，字体变化后字号与图标同步。
- 按钮组在成员显隐、换父对象或布局变化后自动重算拼接位置；成员加入或移除时通过 `set_group_context()` / `clear_group_context()` 接入或脱离组级配置。

## 行为与边界

- 构造签名不接受未知关键字参数；外观参数省略时按独立默认值与组级配置解析。
- `color` 未命中合法档位时回退 `primary`；`radius` 省略或 `None` 时跟随尺寸默认圆角。
- `icon_only` 模式下按钮为正方形，尺寸策略固定；从该模式切回普通按钮会清除固定尺寸约束。
- 仅尺寸、纯图标模式与全宽相关的改动会影响尺寸策略，其它 setter 不会重置外部几何定制。
- `full_width=True` 的按钮组会撑满父布局，并为成员提供可伸展默认值。
- `reset_group_override()` 只清除单项覆盖，让按钮重新继承组级默认值；`clear_group_context()` 让按钮彻底脱离组级配置。
- `set_buttons()` 返回被移除的旧按钮而不销毁，调用方可继续复用。

## API

### Button 构造参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `text` | `str` | `""` | 按钮文字，唯一位置参数 |
| `color` | `str \| _Unset` | `UNSET` | 语义色，未命中回退 `primary` |
| `variant` | `str \| _Unset` | `UNSET` | 视觉变体 |
| `size` | `str \| _Unset` | `UNSET` | 尺寸档位 |
| `radius` | `str \| _Unset \| None` | `UNSET` | 圆角档位，`None` 跟随尺寸默认 |
| `is_disabled` | `bool \| _Unset` | `UNSET` | 是否禁用 |
| `full_width` | `bool \| _Unset` | `UNSET` | 是否横向撑满 |
| `icon_only` | `bool \| _Unset` | `UNSET` | 方形纯图标模式 |
| `icon` | `str \| None` | `None` | 图标名或 SVG 路径 |
| `icon_size` | `int \| None` | `None` | 图标渲染尺寸，缺省自动计算 |
| `icon_color` | `str \| QColor \| None` | `None` | 显式图标色，覆盖自动对比色 |
| `parent` | `QObject \| None` | `None` | Qt 父对象 |
| `theme` | `str \| _Unset` | `UNSET` | `auto` / `light` / `dark` |
| `disable_ripple` | `bool \| _Unset` | `UNSET` | 关闭水波纹 |
| `disable_animation` | `bool \| _Unset` | `UNSET` | 关闭按压缩放与水波纹动画 |
| `icon_only_side` | `int \| None` | `None` | 仅关键字参数，纯图标模式固定边长 |

`UNSET` 哨兵区分「没传」与「显式传值」：独立按钮以 `primary` / `solid` / `md` 为底，组内按钮以组级配置为底。

### ButtonGroup 构造参数

| 参数 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `buttons` | `Iterable[Button] \| None` | `None` | 初始按钮序列，位置参数 |
| `color` | `str` | `"default"` | 组级语义色默认值 |
| `variant` | `str` | `"solid"` | 组级视觉变体默认值 |
| `size` | `str` | `"md"` | 组级尺寸默认值 |
| `radius` | `str \| None` | `None` | 组级圆角，缺省跟随尺寸 |
| `full_width` | `bool` | `False` | 撑满父布局并提供可伸展默认值 |
| `is_disabled` | `bool` | `False` | 组级禁用默认值，允许成员覆盖 |
| `icon_only` | `bool` | `False` | 组级纯图标模式默认值 |
| `disable_ripple` | `bool` | `False` | 默认关闭水波纹 |
| `disable_animation` | `bool` | `False` | 默认关闭动画 |
| `theme` | `str` | `"auto"` | `auto` / `light` / `dark` |
| `parent` | `QWidget \| None` | `None` | Qt 父控件 |

除 `buttons` 外均为仅关键字参数。

### 公共方法

| 方法 | 所属类 | 说明 |
| --- | --- | --- |
| `set_color(c)` / `set_variant(v)` / `set_size(s)` / `set_radius(r)` | `Button` | 外观档位切换 |
| `set_icon(icon)` / `setIcon(icon)` / `set_icon_color(color)` / `set_icon_size(size)` | `Button` | 图标与图标色设置 |
| `set_icon_only(icon_only)` / `set_icon_only_side(side)` | `Button` | 纯图标模式与边长 |
| `set_theme(theme)` / `set_is_disabled(disabled)` / `set_full_width(full_width)` | `Button` | 主题、禁用与全宽 |
| `set_disable_ripple(disable)` / `set_disable_animation(disable)` | `Button` | 水波纹与动画开关 |
| `setEnabled(enabled)` / `setDisabled(disabled)` | `Button` | Qt 原生启用/禁用，保留为单项覆盖 |
| `effective_options()` / `group()` | `Button` | 合并配置与所属组 |
| `set_group_context(group, defaults)` / `clear_group_context()` / `reset_group_override(name)` | `Button` | 组级配置接入、脱离与覆盖清除 |
| `set_group_position(position, rtl)` / `corner_radii()` / `border_width()` | `Button` | 拼接位置与实际圆角、描边 |
| `options()` / `buttons()` / `set_buttons(buttons)` | `ButtonGroup` | 组级配置、成员列表与整体替换 |
| `add_button(button)` / `insert_button(index, button)` / `remove_button(button)` / `clear()` | `ButtonGroup` | 成员增删与重排 |
| `set_color(c)` / `set_variant(v)` / `set_size(s)` / `set_radius(r)` | `ButtonGroup` | 组级外观默认值 |
| `set_full_width(v)` / `set_is_disabled(v)` / `set_icon_only(v)` | `ButtonGroup` | 组级行为默认值 |
| `set_disable_ripple(v)` / `set_disable_animation(v)` / `set_theme(t)` | `ButtonGroup` | 组级动画与主题默认值 |

### 信号

| 信号 | 载荷 | 触发时机 |
| --- | --- | --- |
| `configuration_changed` | — | 有效配置变化后，供按钮组等容器刷新布局 |
| `clicked` / `pressed` / `released` | `bool` 或无 | `QPushButton` 原生交互信号 |

### 可选值

| 档位表 | 取值 |
| --- | --- |
| `color` | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `variant` | `solid` / `bordered` / `flat` / `light` / `faded` / `shadow` / `ghost` |
| `size` | `sm` / `md` / `lg` / `xl`，别名 `small` / `medium` / `large` |
| `radius` | `none` / `sm` / `md` / `lg` / `full` / `None`，别名 `no` / `small` / `medium` / `large` |
| `theme` | `auto` / `light` / `dark` |

## 运行示例

- [`examples/button/demo.py`](../../examples/button/demo.py)：变体、尺寸、圆角、禁用、仅图标按钮的全套展示，带亮暗主题切换。
- [`examples/button_group/demo.py`](../../examples/button_group/demo.py)：按钮组的拼接、配置继承与动态成员。
