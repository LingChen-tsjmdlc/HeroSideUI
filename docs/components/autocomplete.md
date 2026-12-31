# Autocomplete —— 自动补全

`Autocomplete` 是输入即过滤的下拉补全框，组合 `Input`、`Popover`、`Listbox` 与 `ScrollShadow`；用户键入时按过滤函数筛候选，选中后把 label 回填到输入框，并提供受控/非受控两种状态用法。

## 本页内容

- [Autocomplete —— 自动补全](#autocomplete--自动补全)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [候选数据](#候选数据)
    - [语义色](#语义色)
    - [变体](#变体)
    - [尺寸](#尺寸)
    - [圆角](#圆角)
    - [标签位置](#标签位置)
    - [弹出时机](#弹出时机)
    - [过滤规则](#过滤规则)
    - [允许自定义值](#允许自定义值)
    - [清除按钮](#清除按钮)
    - [禁用候选项](#禁用候选项)
    - [受控与非受控状态](#受控与非受控状态)
    - [空结果占位](#空结果占位)
    - [图标与箭头旋转](#图标与箭头旋转)
    - [输入状态标记](#输入状态标记)
    - [列表外观覆盖](#列表外观覆盖)
    - [标签、占位与描述](#标签占位与描述)
    - [主题与动画](#主题与动画)
    - [开关控制与运行期更新](#开关控制与运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
    - [相关类型](#相关类型)
  - [运行示例](#运行示例)

## 安装与导入

`AutocompleteItem` 与 `AutocompleteSection` 是候选项/分组的兼容别名，由组件包一并导出。

```python
from hero_side_ui import Autocomplete, AutocompleteItem, AutocompleteSection
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Autocomplete, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

FRUITS = [("apple", "Apple"), ("banana", "Banana"), ("cherry", "Cherry")]
ac = Autocomplete(label="Favorite Fruit", placeholder="Search a fruit", items=FRUITS)
ac.selection_changed.connect(lambda key: print("selected:", key))
ac.input_changed.connect(lambda text: print("input:", text))
layout.addWidget(ac)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout`、`FRUITS` 与导入名。

## 用法

### 候选数据

`items` 是唯一位置参数，支持 `dict`（`key` / `label` / `description` 等字段）、`(key, label)` 元组和 `ListboxItem`。运行期用 `set_items()` 整体替换。

```python
from hero_side_ui import AutocompleteItem, AutocompleteSection, ListboxItem

dict_items = [{"key": "cat", "label": "Cat", "description": "Small domestic feline"},
              {"key": "dog", "label": "Dog"}]
tuple_items = FRUITS
widget_items = [ListboxItem(title="自定义项", key="custom")]
for data in (dict_items, tuple_items, widget_items):
    layout.addWidget(Autocomplete(items=data))
```

### 语义色

`color` 取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`，默认 `default`，同时驱动输入框着色与候选列表高亮色。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Autocomplete(label=c.title(), items=FRUITS, color=c))
```

### 变体

`variant` 取 `flat` / `faded` / `bordered` / `underlined`，默认 `flat`，透传给内部 `Input` 决定外框形态。

```python
for v in ("flat", "faded", "bordered", "underlined"):
    layout.addWidget(Autocomplete(label=v.title(), items=FRUITS, variant=v, color="primary"))
```

### 尺寸

`size` 取 `sm` / `md` / `lg`，默认 `md`，联动输入框、候选列表与右侧按钮的字号和几何。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Autocomplete(label=s.upper(), items=FRUITS, size=s))
```

### 圆角

`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `None`（跟随尺寸默认圆角）；档位对应像素见「API → 可选值」。

```python
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Autocomplete(label=f"Radius {r}", items=FRUITS, radius=r))
```

### 标签位置

`label_placement` 取 `inside` / `outside` / `outside-left` / `outside-top`，默认 `inside`，透传给内部 `Input`。

```python
for p in ("inside", "outside", "outside-left", "outside-top"):
    layout.addWidget(Autocomplete(label="Fruit", items=FRUITS, label_placement=p))
```

### 弹出时机

`menu_trigger` 决定何时展开候选列表，默认 `focus`；合法取值 `focus`（获得焦点即展开）、`input`（键入时展开）、`manual`（只由代码或箭头按钮控制）。

```python
for t in ("focus", "input", "manual"):
    layout.addWidget(Autocomplete(label=t, items=FRUITS, menu_trigger=t))
```

`manual` 模式下用 `open()` / `close()` / `toggle()` 控制，`is_open()` 读取当前状态。

```python
ac = Autocomplete(items=FRUITS, menu_trigger="manual")
layout.addWidget(ac)
ac.open()
print(ac.is_open())
ac.toggle()
ac.close()
```

### 过滤规则

`default_filter` 接受 `(label, query) -> bool` 函数，默认规则是大小写不敏感的子串包含匹配，空输入时全部候选通过。运行期用 `set_default_filter()` 替换并立即重新过滤。

```python
def starts_with(label: str, query: str) -> bool:
    return label.lower().startswith(query.lower()) if query else True

layout.addWidget(Autocomplete(label="默认过滤", items=FRUITS))
layout.addWidget(Autocomplete(label="前缀匹配", items=FRUITS,
                             default_filter=starts_with, color="success"))
```

### 允许自定义值

`allows_custom_value` 默认 `False`：失焦时把输入框回退到已选候选项的 label。设为 `True` 后允许保留列表外的文本，并在回车时发 `submitted(str)`。

```python
for flag in (False, True):
    ac = Autocomplete(label=f"allows_custom_value={flag}", items=FRUITS,
                      allows_custom_value=flag)
    ac.submitted.connect(lambda text: print("submitted:", text))
    layout.addWidget(ac)
```

### 清除按钮

`is_clearable` 默认 `True`，有输入内容且悬停或聚焦时显示清除按钮，点击发 `cleared()`。

```python
for flag in (True, False):
    ac = Autocomplete(label=f"is_clearable={flag}", items=FRUITS, is_clearable=flag)
    ac.cleared.connect(lambda: print("cleared"))
    layout.addWidget(ac)
```

### 禁用候选项

`disabled_keys` 指定不可选的 key 集合；运行期用 `set_disabled_keys()` 整体替换。

```python
layout.addWidget(Autocomplete(label="禁用项", items=FRUITS,
                              disabled_keys={"banana", "cherry"}, color="primary"))
```

### 受控与非受控状态

`selected_key` / `default_selected_key` 控制选中项，`input_value` / `default_input_value` 控制输入文本；带 `default_` 前缀的是初始值，其余用于程序化读写。选中变化发 `selection_changed`，输入变化发 `input_changed`。

```python
ac = Autocomplete(items=FRUITS, default_selected_key="apple",
                  default_input_value="Apple")
ac.selection_changed.connect(lambda key: print("key:", key))
layout.addWidget(ac)

ac.set_selected_key("banana")     # 程序化选中并同步文本
ac.set_input_value("che")         # 程序化输入并触发过滤
print(ac.selected_key(), ac.input_value())
```

### 空结果占位

`empty_content` 为 `None` 时使用 `Listbox` 默认空状态（图标 + 中英双语）；传字符串则显示单行占位文本。

```python
layout.addWidget(Autocomplete(label="默认空状态", items=[]))
layout.addWidget(Autocomplete(label="自定义空状态", items=[], empty_content="暂无匹配结果"))
```

### 图标与箭头旋转

`selector_icon` 是右侧展开箭头图标名，`clear_icon` 是清除按钮图标名；`disable_selector_icon_rotation` 关闭列表展开时的箭头旋转动画。

```python
layout.addWidget(Autocomplete(label="默认图标", items=FRUITS))
layout.addWidget(Autocomplete(label="自定义图标", items=FRUITS,
                              selector_icon="heroicons--chevron-double-down",
                              clear_icon="heroicons--backspace-solid",
                              disable_selector_icon_rotation=True))
```

### 输入状态标记

`is_disabled` / `is_invalid` / `is_required` / `is_readonly` 均默认 `False`，透传给内部 `Input` 并影响列表交互：`is_readonly` 时列表仍可浏览但不可选，禁用时收起下拉。

```python
for name, kwargs in (("disabled", {"is_disabled": True}),
                     ("invalid", {"is_invalid": True, "color": "danger"}),
                     ("required", {"is_required": True, "color": "warning"}),
                     ("readonly", {"is_readonly": True, "default_selected_key": "banana"})):
    layout.addWidget(Autocomplete(label=name, items=FRUITS, **kwargs))
```

### 列表外观覆盖

`listbox_variant` 取 `solid` / `shadow` / `bordered` / `flat` / `faded` / `light`，默认 `flat`；`listbox_color` 默认 `None` 跟随 `color`，显式传入可让输入框配色与列表高亮色分开。

```python
for v in ("solid", "shadow", "bordered", "flat", "faded", "light"):
    layout.addWidget(Autocomplete(label=v, items=FRUITS, listbox_variant=v))
layout.addWidget(Autocomplete(label="分色", items=FRUITS,
                              color="primary", listbox_color="danger"))
```

### 标签、占位与描述

`label` / `placeholder` / `description` 透传给内部 `Input`；`start_content` 接受图标名或 `QWidget` 放在输入框前导位置。运行期有 `set_label()` / `set_placeholder()` / `set_description()`。

```python
layout.addWidget(Autocomplete(label="搜索", placeholder="输入关键词",
                              description="支持前缀匹配", items=FRUITS,
                              start_content="heroicons--magnifying-glass-solid"))
```

### 主题与动画

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；`disable_animation` 关闭过渡动画。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Autocomplete(label=t, items=FRUITS, theme=t))
layout.addWidget(Autocomplete(label="无动画", items=FRUITS, disable_animation=True))
```

### 开关控制与运行期更新

外观、状态、数据和过滤规则都能运行期修改，无需重建组件。

```python
ac = Autocomplete(label="初始", items=FRUITS)
ac.set_color("success")
ac.set_variant("bordered")
ac.set_size("lg")
ac.set_radius("full")
ac.set_label_placement("outside")
ac.set_theme("dark")
ac.set_is_clearable(False)
ac.set_allows_custom_value(True)
ac.set_disabled_keys({"apple"})
ac.set_empty_content("没有结果")
ac.set_disable_selector_icon_rotation(True)
ac.set_items(FRUITS[::-1])
```

## 状态、键盘与焦点

- 事件过滤器拦截输入框的焦点与键盘事件，驱动下拉展开、候选导航与选中提交；`menu_trigger="focus"` 时获得焦点即展开。
- 选中提交后有防重开守卫，避免浮层关闭把焦点还给输入框时立刻再次弹出。
- 清除按钮只在鼠标进入或聚焦、且输入框有内容时出现；hover 状态由 `enterEvent()` / `leaveEvent()` 维护。
- 键盘导航与列表选中由内部 `Listbox` 承接；`allows_custom_value=True` 时回车会把当前输入文本作为 `submitted(str)` 发出。
- `open_changed(bool, str)` 携带开关状态与触发来源（`menu_trigger` 值或 `manual`）。

## 行为与边界

- 非法 `variant` / `color` / `size` / `menu_trigger` 静默回退默认值；非法 `listbox_variant` 回退 `flat`；非法 `listbox_color` 回退到 `color`。
- 默认过滤是大小写不敏感的子串包含匹配，空查询时全部候选通过；自定义过滤函数的两个参数是候选项 label 与当前输入。
- `allows_custom_value=False` 时失焦会回退到已选候选项的 label；开启后保留列表外文本。
- `is_readonly=True` 时列表可浏览但不可选；`is_disabled=True` 时收起下拉。
- `set_items()` 整体替换候选列表；`set_disabled_keys()` 替换禁用集合并统一下发到列表。
- `set_input_value()` 程序化写入时不会递归触发输入信号造成的回环。
- 组件由 `Input` + `Popover` + `Listbox` + `ScrollShadow` 组合而成，候选列表按需创建（`LazyPopupMixin`）。

## API

### 构造参数

| 参数                             | 类型                                             | 默认值                         | 说明                                                  |
| -------------------------------- | ------------------------------------------------ | ------------------------------ | ----------------------------------------------------- |
| `items`                          | `Iterable[dict \| tuple \| ListboxItem] \| None` | `None`                         | 初始候选，唯一位置参数                                |
| `input_value`                    | `str \| None`                                    | `None`                         | 输入文本                                              |
| `default_input_value`            | `str \| None`                                    | `None`                         | 非受控初始文本                                        |
| `selected_key`                   | `str \| None`                                    | `None`                         | 选中 key                                              |
| `default_selected_key`           | `str \| None`                                    | `None`                         | 非受控初始选中 key                                    |
| `disabled_keys`                  | `Iterable[str] \| None`                          | `None`                         | 禁用项 key 集合                                       |
| `default_filter`                 | `Callable[[str, str], bool] \| None`             | `None`                         | 自定义过滤函数 `(label, query) -> bool`               |
| `allows_custom_value`            | `bool`                                           | `False`                        | 是否允许提交列表外文本                                |
| `is_clearable`                   | `bool`                                           | `True`                         | 是否显示清除按钮                                      |
| `menu_trigger`                   | `str`                                            | `"focus"`                      | `focus` / `input` / `manual`                          |
| `selector_icon`                  | `str`                                            | `"heroicons--chevron-down"`    | 右侧展开箭头图标名                                    |
| `clear_icon`                     | `str`                                            | `"heroicons--x-mark-16-solid"` | 清除按钮图标名                                        |
| `disable_selector_icon_rotation` | `bool`                                           | `False`                        | 关闭箭头旋转动画                                      |
| `empty_content`                  | `str \| None`                                    | `None`                         | 空结果占位文本                                        |
| `label`                          | `str`                                            | `""`                           | 输入框标签                                            |
| `placeholder`                    | `str`                                            | `""`                           | 输入框占位符                                          |
| `description`                    | `str`                                            | `""`                           | 输入框辅助说明                                        |
| `variant`                        | `str`                                            | `"flat"`                       | `flat` / `faded` / `bordered` / `underlined`          |
| `color`                          | `str`                                            | `"default"`                    | 语义色，同时驱动列表高亮                              |
| `size`                           | `str`                                            | `"md"`                         | `sm` / `md` / `lg`                                    |
| `radius`                         | `str \| None`                                    | `None`                         | 圆角档位，缺省跟随尺寸                                |
| `label_placement`                | `str`                                            | `"inside"`                     | `inside` / `outside` / `outside-left` / `outside-top` |
| `start_content`                  | `str \| QWidget \| None`                         | `None`                         | 输入框前导内容                                        |
| `is_disabled`                    | `bool`                                           | `False`                        | 禁用并收起下拉                                        |
| `is_invalid`                     | `bool`                                           | `False`                        | 错误态                                                |
| `is_required`                    | `bool`                                           | `False`                        | 必填标记                                              |
| `is_readonly`                    | `bool`                                           | `False`                        | 列表可浏览但不可选                                    |
| `listbox_variant`                | `str`                                            | `"flat"`                       | 列表变体覆盖                                          |
| `listbox_color`                  | `str \| None`                                    | `None`                         | 列表高亮色覆盖，缺省跟随 `color`                      |
| `disable_animation`              | `bool`                                           | `False`                        | 关闭过渡动画                                          |
| `theme`                          | `str`                                            | `"auto"`                       | `auto` / `light` / `dark`                             |
| `parent`                         | `QWidget \| None`                                | `None`                         | Qt 父对象                                             |

除 `items` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                     | 所属类                       | 说明                               |
| ---------------------------------------------------------------------------------------- | ---------------------------- | ---------------------------------- |
| `set_theme(theme)`                                                                       | `Autocomplete`               | 切换主题并联动全部子组件           |
| `set_items(items)`                                                                       | `Autocomplete`               | 重置候选列表                       |
| `selected_key()`                                                                         | `Autocomplete`               | 返回当前选中 key                   |
| `set_selected_key(key)`                                                                  | `Autocomplete`               | 程序化选中并同步输入文本           |
| `input_value()`                                                                          | `Autocomplete`               | 返回当前输入文本                   |
| `set_input_value(text)`                                                                  | `Autocomplete`               | 程序化写入文本并触发过滤           |
| `is_open()`                                                                              | `Autocomplete`               | 返回下拉是否展开                   |
| `open(trigger)`                                                                          | `Autocomplete`               | 打开下拉                           |
| `close()`                                                                                | `Autocomplete`               | 关闭下拉，已关闭时直接返回         |
| `toggle(trigger)`                                                                        | `Autocomplete`               | 按当前状态切换开 / 关              |
| `set_label(label)` / `set_placeholder(placeholder)` / `set_description(description)`     | `Autocomplete`               | 更新输入框文案                     |
| `set_variant(variant)` / `set_color(color)` / `set_size(size)` / `set_radius(radius)`    | `Autocomplete`               | 更新外观档位                       |
| `set_label_placement(p)`                                                                 | `Autocomplete`               | 更新标签位置                       |
| `set_is_disabled(v)` / `set_is_invalid(v)` / `set_is_required(v)` / `set_is_readonly(v)` | `Autocomplete`               | 更新输入状态标记                   |
| `set_is_clearable(v)`                                                                    | `Autocomplete`               | 切换清除按钮可用性                 |
| `set_allows_custom_value(v)`                                                             | `Autocomplete`               | 切换是否允许列表外文本             |
| `set_default_filter(fn)`                                                                 | `Autocomplete`               | 替换过滤函数并立即重新过滤         |
| `set_disabled_keys(keys)`                                                                | `Autocomplete`               | 替换禁用 key 集合并下发            |
| `set_empty_content(text)`                                                                | `Autocomplete`               | 设置空结果占位文本                 |
| `set_disable_selector_icon_rotation(v)`                                                  | `Autocomplete`               | 切换箭头旋转动画                   |
| `clear_btn()`                                                                            | `_EndContentWidget`          | 返回清除按钮，首次访问时创建       |
| `set_clear_visible(visible)`                                                             | `_EndContentWidget`          | 同步清除按钮显隐                   |
| `set_clear_style(icon, icon_size)`                                                       | `_EndContentWidget`          | 更新清除图标规格                   |
| `set_clear_side(size)`                                                                   | `_EndContentWidget`          | 更新清除按钮点击区大小             |
| `eventFilter(obj, event)`                                                                | `_AutocompleteKeyboardMixin` | 拦截焦点与键盘事件，驱动下拉与导航 |
| `enterEvent(event)` / `leaveEvent(event)`                                                | `_AutocompleteStylingMixin`  | 维护 hover 状态与清除按钮显隐      |

### 信号

| 信号                | 载荷                      | 触发时机                                          |
| ------------------- | ------------------------- | ------------------------------------------------- |
| `selection_changed` | `object`（`str \| None`） | 选中项变化时发出                                  |
| `input_changed`     | `str`                     | 输入文本变化时发出                                |
| `open_changed`      | `bool`, `str`             | 下拉开关变化时发出，携带状态与触发来源            |
| `cleared`           | —                         | 点击清除按钮时发出                                |
| `submitted`         | `str`                     | `allows_custom_value=True` 时回车提交当前输入文本 |

### 可选值

| 档位表                   | 取值                                                                   |
| ------------------------ | ---------------------------------------------------------------------- |
| `VALID_VARIANTS`         | `flat` / `faded` / `bordered` / `underlined`                           |
| `VALID_COLORS`           | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `VALID_SIZES`            | `sm` / `md` / `lg`                                                     |
| `VALID_LABEL_PLACEMENTS` | `inside` / `outside` / `outside-left` / `outside-top`                  |
| `VALID_MENU_TRIGGERS`    | `focus` / `input` / `manual`                                           |
| `listbox_variant`        | `solid` / `shadow` / `bordered` / `flat` / `faded` / `light`           |
| `RADIUS`                 | `none` 0px / `sm` 4px / `md` 8px / `lg` 14px / `full` 按高度折算       |

### 相关类型

`AutocompleteItem`、`AutocompleteSection` 是候选项与分组的兼容别名，作为 `items` 元素或分组配置使用。

## 运行示例

- [`examples/autocomplete/demo.py`](../../examples/autocomplete/demo.py)：默认过滤、自定义前缀过滤、六种颜色、四种变体、三档尺寸、状态标记、禁用项与空结果。
