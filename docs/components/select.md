# Select —— 选择器

`Select` 是只读下拉选择框，组合 `Input`（触发器，强制只读）、`Popover`、`ScrollShadow` 与 `Listbox`；点击展开候选列表，**不支持键入**，可理解为 `Autocomplete` 的只读降级版。`SelectItem` / `SelectSection` 是候选项与分组的兼容别名。

## 本页内容

- [Select —— 选择器](#select--选择器)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [候选数据](#候选数据)
    - [选择模式与选中](#选择模式与选中)
    - [禁用项与必选](#禁用项与必选)
    - [清除按钮与占位](#清除按钮与占位)
    - [变体与语义色](#变体与语义色)
    - [尺寸、圆角与标签位置](#尺寸圆角与标签位置)
    - [图标与箭头旋转](#图标与箭头旋转)
    - [空态与列表外观覆盖](#空态与列表外观覆盖)
    - [输入状态透传](#输入状态透传)
    - [全宽、动画与主题](#全宽动画与主题)
    - [开关控制与信号](#开关控制与信号)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [相关类型与可选值](#相关类型与可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import Select, SelectItem, SelectSection
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Select

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
sel = Select(
    label="Favorite Animal", placeholder="Select an animal",
    items=[{"key": "cat", "label": "Cat", "description": "Small domestic feline"},
           {"key": "dog", "label": "Dog"}, {"key": "fox", "label": "Fox"}],
    default_selected_keys={"cat"},
)
sel.selection_changed.connect(lambda key: print("selected:", key))
layout.addWidget(sel)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 候选数据

`items` 是唯一位置参数，支持 `dict`（`key` / `label` / `description` / `start_content` / `end_content` / `shortcut` / `is_disabled` 等字段）、`(key, label)` 元组、`ListboxItem` 与 `SelectSection`；`set_items()` 重设条目并同步选中值、触发器文本与弹层高度。

```python
dict_items = [{"key": "cat", "label": "Cat", "description": "Small domestic feline"},
              {"key": "dog", "label": "Dog"}]
tuple_items = [("apple", "Apple"), ("banana", "Banana")]
sel = Select(items=dict_items)
sel.set_items(tuple_items)
layout.addWidget(sel)
```

### 选择模式与选中

`selection_mode` 取 `single` / `multiple`，默认 `single`；`selected_keys` 是受控集合，`default_selected_keys` 是初始选中；`selection_changed(object)` 的载荷随模式变化：单选为 `str | None`，多选为 `set[str]`。`selected_keys()` / `set_selected_keys()` 与 `selected_key()` / `set_selected_key()` 读写，`selection_mode()` 读取模式，`set_selection_mode()` 切换（切到 single 时收敛多选）。

```python
for mode in ("single", "multiple"):
    s = Select(items=[("a", "A"), ("b", "B"), ("c", "C")],
               selection_mode=mode, default_selected_keys={"a"})
    s.selection_changed.connect(lambda payload: print("selection:", payload))
    layout.addWidget(s)
    print(mode, s.selected_keys(), s.selected_key(), s.selection_mode())
s.set_selected_keys({"b"})
s.set_selection_mode("single")
```

> 注意：多选时不会自动关闭浮层，便于连续选择；触发钮文本按 items 顺序拼接，超过档位上限折叠为 `+N`。
> 注意：`selection_changed` 虽声明为 `Signal(object)`，实际载荷按模式区分，连接回调请用 `lambda *_` 或能处理两种类型的函数。

### 禁用项与必选

`disabled_keys` 指定禁用项，`disallow_empty_selection` 默认 `False`，开启后不允许从有选中撤销到空。运行期用 `set_disabled_keys()` / `set_disallow_empty_selection()`。

```python
s = Select(items=[("a", "A"), ("b", "B"), ("c", "C")],
           selection_mode="multiple", default_selected_keys={"a"},
           disabled_keys={"c"}, disallow_empty_selection=True)
s.set_disabled_keys({"b"})
layout.addWidget(s)
```

### 清除按钮与占位

`is_clearable` 默认 `False`，为 `True` 时右侧显示清除按钮（有值并在 hover / focus 状态下）；`clear_icon` 默认 `heroicons--x-mark-16-solid`，`selector_icon` 默认 `heroicons--chevron-down`；`placeholder` 默认 `"Select an option"` 是触发钮无值时的占位文案。运行期用 `set_is_clearable()` / `set_placeholder()`。

```python
for flag in (True, False):
    layout.addWidget(Select(label=f"is_clearable={flag}", items=[("a", "A")],
                            is_clearable=flag, placeholder="请选择"))
s.set_is_clearable(True)
s.set_placeholder("重新选择")
```

### 变体与语义色

`variant` 取 `flat` / `faded` / `bordered` / `underlined`，默认 `flat`；`color` 取六档语义色，默认 `default`，同时驱动触发钮着色、列表高亮与 selector 图标颜色。运行期用 `set_variant()` / `set_color()`，非法值忽略。

```python
for v in ("flat", "faded", "bordered", "underlined"):
    layout.addWidget(Select(label=v, items=[("a", "A")], variant=v))
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Select(label=c, items=[("a", "A")], color=c))
```

### 尺寸、圆角与标签位置

`size` 取 `sm` / `md` / `lg`，默认 `md`；`radius` 默认 `None`（跟随尺寸默认圆角）；`label_placement` 取 `inside` / `outside` / `outside-left` / `outside-top`，默认 `inside`。三项透传给内部 `Input`，运行期用 `set_size()` / `set_radius()` / `set_label_placement()`。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Select(label=s, items=[("a", "A")], size=s))
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Select(label=r, items=[("a", "A")], radius=r))
for p in ("inside", "outside", "outside-left", "outside-top"):
    layout.addWidget(Select(label="Favorite", items=[("a", "A")], label_placement=p))
```

### 图标与箭头旋转

`selector_icon` 与 `clear_icon` 接受图标名或 SVG 路径；`disable_selector_icon_rotation` 默认 `False`，为 `True` 时关闭展开时的箭头旋转动画。运行期用 `set_disable_selector_icon_rotation()`。

```python
layout.addWidget(Select(label="默认图标", items=[("a", "A")]))
layout.addWidget(Select(label="自定义图标", items=[("a", "A")],
                        selector_icon="heroicons--chevron-double-down",
                        clear_icon="heroicons--backspace-solid",
                        disable_selector_icon_rotation=True))
```

### 空态与列表外观覆盖

`empty_content` 默认 `None`（`Listbox` 默认 icon + 中英双语），非空字符串时显示单行文字；`listbox_variant` 默认 `flat`，取 `solid` / `shadow` / `bordered` / `flat` / `faded` / `light`；`listbox_color` 默认 `None` 跟随 `color`，显式传入可让触发钮配色与列表高亮色分开。运行期用 `set_empty_content()`。

```python
layout.addWidget(Select(label="空状态", items=[]))
layout.addWidget(Select(label="自定义空状态", items=[], empty_content="暂无选项"))
for v in ("solid", "shadow", "bordered", "flat", "faded", "light"):
    layout.addWidget(Select(label=v, items=[("a", "A")], listbox_variant=v))
layout.addWidget(Select(label="分色", items=[("a", "A")],
                        color="primary", listbox_color="danger"))
```

### 输入状态透传

`label` / `description` 是触发钮标签与辅助说明，`start_content` 接受图标名或 `QWidget`；`is_disabled` / `is_invalid` / `is_required` / `is_readonly` 默认 `False`，透传给内部 `Input`：`is_readonly=True` 时浮层仍可打开浏览但候选项不可选，禁用时顺带关闭浮层。运行期用 `set_is_disabled()` / `set_is_invalid()` / `set_is_required()` / `set_is_readonly()` / `set_label()` / `set_description()`。

```python
for name, kwargs in (("disabled", {"is_disabled": True}),
                     ("invalid", {"is_invalid": True}),
                     ("required", {"is_required": True}),
                     ("readonly", {"is_readonly": True})):
    layout.addWidget(Select(label=name, items=[("a", "A")], **kwargs))
layout.addWidget(Select(label="带说明", items=[("a", "A")],
                        description="请选择一项",
                        start_content="heroicons--magnifying-glass-solid"))
```

### 全宽、动画与主题

`full_width` 默认 `True` 撑满可用宽度，`False` 时回到建议宽度；`disable_animation` 关闭过渡动画；`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`。运行期用 `set_full_width()` / `set_theme()`。

```python
for fw in (True, False):
    layout.addWidget(Select(label=f"full_width={fw}", items=[("a", "A")],
                            full_width=fw))
for t in ("auto", "light", "dark"):
    layout.addWidget(Select(label=t, items=[("a", "A")], theme=t))
layout.addWidget(Select(label="无动画", items=[("a", "A")], disable_animation=True))
```

### 开关控制与信号

`open()` / `close()` / `toggle()` / `is_open()` 控制与读取浮层；`selection_changed` 在选中变化时发出，`open_changed(bool)` 在开关变化时发出，`closed()` 在关闭后发出，`cleared()` 在点击清除按钮后发出。

```python
sel.selection_changed.connect(lambda payload: print("selection:", payload))
sel.open_changed.connect(lambda opened: print("open:", opened))
sel.closed.connect(lambda: print("closed"))
sel.cleared.connect(lambda: print("cleared"))
sel.open()
print(sel.is_open())
sel.toggle()
sel.close()
```

### 运行期更新

数据、选中、外观、状态、空态、宽度与主题都能运行期修改。

```python
sel.set_items([("x", "X"), ("y", "Y")])
sel.set_selected_key("x")
sel.set_selection_mode("multiple")
sel.set_disabled_keys({"y"})
sel.set_disallow_empty_selection(False)
sel.set_variant("bordered")
sel.set_color("success")
sel.set_size("lg")
sel.set_radius("full")
sel.set_label_placement("outside")
sel.set_is_disabled(False)
sel.set_is_readonly(False)
sel.set_is_clearable(True)
sel.set_empty_content("暂无选项")
sel.set_full_width(False)
sel.set_disable_selector_icon_rotation(True)
sel.set_theme("dark")
```

## 状态、键盘与焦点

- 触发钮是只读 `Input`（`line_edit` 强制 readOnly + 手型光标），`eventFilter()` 过滤 trigger 区域的鼠标与键盘事件以控制浮层与列表焦点。
- 键盘：`↓` / `↑` 在浮层未开时打开并聚焦第一个可用项、已开时移动焦点；`Home` / `End` 跳到首/尾可用项；`Enter` / `Space` 未开时打开、已开时激活当前项；`Escape` 关闭浮层。
- `enterEvent()` / `leaveEvent()` 维护 hover 态并刷新清除按钮显隐；清除按钮首次需要显示时才创建。
- `selection_changed(object)` 载荷随模式变化；`open_changed(bool)` / `closed()` / `cleared()` 汇报浮层与清除操作。
- `theme="auto"` 时跟随 `ThemeProvider`，切换主题会透传给 input / listbox / popover / scroll。

## 行为与边界

- 组合结构：`Input`（trigger）+ `Popover` + `ScrollShadow` + `Listbox`，候选列表按需创建（`LazyPopupMixin`）。
- `open()` 先按触发器宽度和下方的屏幕可用空间计算列表尺寸。列表可以超出窗口，屏幕下方放不下最小列表时才向上展开。
- `variant` / `radius` 非法值由透传 setter 忽略；`color` 同时驱动触发钮着色、列表高亮与 selector 图标颜色，`listbox_color` 可单独覆盖列表高亮。
- `is_readonly=True` 时列表可浏览不可选；`is_disabled=True` 时关闭浮层并透传禁用态。
- `disallow_empty_selection` 与 `is_clearable` 会联动清除按钮显隐；多选超量时触发钮文本折叠为 `+N`。
- 无 `placeholder` 时 label 居中（resting），选中后浮起；多选取消所有项时 label 自动归位。

## API

### 构造参数

| 参数                                                         | 类型                                             | 默认值                         | 说明                                                         |
| ------------------------------------------------------------ | ------------------------------------------------ | ------------------------------ | ------------------------------------------------------------ |
| `items`                                                      | `Iterable[dict \| tuple \| ListboxItem] \| None` | `None`                         | 候选条目，唯一位置参数                                       |
| `selection_mode`                                             | `str`                                            | `"single"`                     | `single` / `multiple`                                        |
| `selected_keys`                                              | `Iterable[str] \| None`                          | `None`                         | 受控选中集合                                                 |
| `default_selected_keys`                                      | `Iterable[str] \| None`                          | `None`                         | 初始选中集合                                                 |
| `disabled_keys`                                              | `Iterable[str] \| None`                          | `None`                         | 禁用项集合                                                   |
| `disallow_empty_selection`                                   | `bool`                                           | `False`                        | 禁止从有选中撤销到空                                         |
| `is_clearable`                                               | `bool`                                           | `False`                        | 显示清除按钮                                                 |
| `selector_icon`                                              | `str`                                            | `"heroicons--chevron-down"`    | 展开箭头图标名                                               |
| `clear_icon`                                                 | `str`                                            | `"heroicons--x-mark-16-solid"` | 清除按钮图标名                                               |
| `disable_selector_icon_rotation`                             | `bool`                                           | `False`                        | 关闭箭头旋转动画                                             |
| `empty_content`                                              | `str \| None`                                    | `None`                         | 空结果占位文案                                               |
| `placeholder`                                                | `str`                                            | `"Select an option"`           | 触发钮占位文案                                               |
| `label` / `description`                                      | `str`                                            | `""`                           | 触发钮标签与辅助说明                                         |
| `variant`                                                    | `str`                                            | `"flat"`                       | `flat` / `faded` / `bordered` / `underlined`                 |
| `color`                                                      | `str`                                            | `"default"`                    | 六档语义色                                                   |
| `size`                                                       | `str`                                            | `"md"`                         | `sm` / `md` / `lg`                                           |
| `radius`                                                     | `str \| None`                                    | `None`                         | 圆角档位，缺省跟随尺寸                                       |
| `label_placement`                                            | `str`                                            | `"inside"`                     | 四种标签位置                                                 |
| `full_width`                                                 | `bool`                                           | `True`                         | 横向撑满父布局                                               |
| `start_content`                                              | `str \| QWidget \| None`                         | `None`                         | 触发钮前导内容                                               |
| `is_disabled` / `is_invalid` / `is_required` / `is_readonly` | `bool`                                           | `False`                        | 透传给 `Input` 的状态                                        |
| `listbox_variant`                                            | `str`                                            | `"flat"`                       | `solid` / `shadow` / `bordered` / `flat` / `faded` / `light` |
| `listbox_color`                                              | `str \| None`                                    | `None`                         | 列表高亮色覆盖，缺省跟随 `color`                             |
| `disable_animation`                                          | `bool`                                           | `False`                        | 关闭过渡动画                                                 |
| `theme`                                                      | `str`                                            | `"auto"`                       | `auto` / `light` / `dark`                                    |
| `parent`                                                     | `QWidget \| None`                                | `None`                         | Qt 父对象                                                    |

除 `items` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                                                                         | 所属类                | 说明                                 |
| -------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- | ------------------------------------ |
| `set_items(items)`                                                                                                                           | `Select`              | 重设候选并同步选中、触发器与弹层高度 |
| `selected_keys()` / `selected_key()` / `set_selected_keys(keys)` / `set_selected_key(key)` / `selection_mode()` / `set_selection_mode(mode)` | `Select`              | 选中状态与模式                       |
| `open()` / `close()` / `toggle()` / `is_open()`                                                                                              | `Select`              | 浮层开关                             |
| `set_label(label)` / `set_placeholder(placeholder)` / `set_description(description)`                                                         | `Select`              | 文案更新                             |
| `set_variant(variant)` / `set_color(color)` / `set_size(size)` / `set_radius(radius)` / `set_label_placement(p)`                             | `Select`              | 外观档位透传                         |
| `set_is_disabled(v)` / `set_is_invalid(v)` / `set_is_required(v)` / `set_is_readonly(v)`                                                     | `Select`              | 状态透传                             |
| `set_is_clearable(v)` / `set_disallow_empty_selection(v)` / `set_disabled_keys(keys)`                                                        | `Select`              | 清除与禁用策略                       |
| `set_empty_content(text)` / `set_full_width(v)` / `set_disable_selector_icon_rotation(v)` / `set_theme(theme)`                               | `Select`              | 空态、宽度、箭头与主题               |
| `clear_btn()` / `set_clear_visible(visible)` / `set_clear_style(icon, icon_size)` / `set_clear_side(size)`                                   | `_EndContentWidget`   | 清除按钮按需创建                     |
| `enterEvent(event)` / `leaveEvent(event)`                                                                                                    | `_SelectStylingMixin` | hover 与清除按钮显隐                 |
| `eventFilter(obj, event)`                                                                                                                    | `Select`              | trigger 区域鼠标与键盘事件           |

### 信号

| 信号                | 载荷                                            | 触发时机         |
| ------------------- | ----------------------------------------------- | ---------------- |
| `selection_changed` | `object`（单选 `str \| None`，多选 `set[str]`） | 选中项变化       |
| `open_changed`      | `bool`                                          | 浮层开关状态变化 |
| `closed`            | —                                               | 浮层关闭后       |
| `cleared`           | —                                               | 点击清除按钮     |

### 相关类型与可选值

| 项                             | 取值 / 说明                                                            |
| ------------------------------ | ---------------------------------------------------------------------- |
| `SelectItem` / `SelectSection` | 候选项与分组的兼容别名                                                 |
| `VALID_VARIANTS`               | `flat` / `faded` / `bordered` / `underlined`                           |
| `VALID_COLORS`                 | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `VALID_SIZES` / `VALID_RADII`  | `sm` / `md` / `lg`；`none` / `sm` / `md` / `lg` / `full`               |
| `VALID_LABEL_PLACEMENTS`       | `inside` / `outside` / `outside-left` / `outside-top`                  |
| `VALID_SELECTION_MODES`        | `single` / `multiple`                                                  |

## 运行示例

- [`examples/select/demo.py`](../../examples/select/demo.py)：单选/多选、语义色、变体、尺寸、状态、主题、禁用项与空态。
