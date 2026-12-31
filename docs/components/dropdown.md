# Dropdown —— 下拉菜单

`Dropdown` 是触发式下拉菜单，组合触发器（默认 `Button`）、`Popover`、`ScrollShadow` 与 `Listbox`；点击触发器展开，支持选中模式、分组、单项配色、十二种方位与自定义顶/底内容。

## 本页内容

- [Dropdown —— 下拉菜单](#dropdown--下拉菜单)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [触发器](#触发器)
    - [菜单数据](#菜单数据)
    - [选择模式与选中](#选择模式与选中)
    - [禁用项与空选择](#禁用项与空选择)
    - [变体与语义色](#变体与语义色)
    - [尺寸与圆角](#尺寸与圆角)
    - [阴影与遮罩](#阴影与遮罩)
    - [方位与翻转](#方位与翻转)
    - [关闭策略](#关闭策略)
    - [宽度与高度](#宽度与高度)
    - [空状态与选中图标](#空状态与选中图标)
    - [自定义内容](#自定义内容)
    - [禁用、动画与主题](#禁用动画与主题)
    - [手动开关与运行期更新](#手动开关与运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

`DropdownItem` / `DropdownSection` 是候选项与分组的兼容别名，一并导出。

```python
from hero_side_ui import Dropdown, DropdownItem, DropdownSection
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Button, Dropdown, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

dd = Dropdown(
    trigger=Button("Open Menu"),
    items=[{"key": "new", "label": "New file", "shortcut": "Ctrl+N"},
           {"key": "open", "label": "Open file"},
           {"key": "delete", "label": "Delete", "color": "danger"}],
)
dd.action.connect(lambda key: print("action:", key))
layout.addWidget(dd.trigger_widget())

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 触发器

`trigger` 是自定义触发器，`None` 时自建 `Button("Open Menu")`；`trigger_widget()` 读取，`set_trigger()` 更换。触发器样式跟随菜单的变体、语义色和尺寸，组合组件下发前会做回落。

```python
from PySide6.QtWidgets import QLabel

for t in (None, Button("动作"), QLabel("点我")):
    layout.addWidget(Dropdown(trigger=t, items=["A", "B"]).trigger_widget())
dd.set_trigger(Button("新触发器"))
```

### 菜单数据

`items` 支持字符串、`(key, label)` 元组、`dict`（`key` / `label` / `description` / `shortcut` / `start_content` / `end_content` / `show_divider` / `color` 等）、`ListboxItem` 与 `DropdownSection`；`set_items()` 整体替换，`add_item()` 追加，`add_section()` 追加分组，`menu()` 返回内部 `Listbox`。

```python
dd = Dropdown(items=[
    "纯文本项",
    ("k", "元组项"),
    {"key": "new", "label": "New file", "description": "Create a new file",
     "shortcut": "Ctrl+N", "start_content": "heroicons--information-circle-solid"},
    {"key": "delete", "label": "Delete", "color": "danger", "show_divider": True},
])
dd.add_item("追加项")
dd.add_section("分组", show_divider=True)
print(dd.menu())
dd.set_items(["A", "B", "C"])
```

### 选择模式与选中

`selection_mode` 取 `none` / `single` / `multiple`，默认 `none`；`selected_keys` 是受控集合，`default_selected_keys` 是初始选中；`selected_keys()` / `selected_key()` / `set_selected_keys()` / `set_selected_key()` 读写，`selection_mode()` 读取模式，变化发 `selection_changed(object)`。

```python
for mode in ("none", "single", "multiple"):
    d = Dropdown(items=[("a", "A"), ("b", "B"), ("c", "C")],
                 selection_mode=mode, default_selected_keys={"a"})
    d.selection_changed.connect(lambda keys: print("selection:", keys))
    print(mode, d.selected_keys(), d.selected_key())
    d.set_selected_keys({"b"})
```

### 禁用项与空选择

`disabled_keys` 指定禁用项；`disallow_empty_selection` 默认 `False`，开启后不允许从有勾选变为空。运行期用 `set_disabled_keys()` / `set_disallow_empty_selection()`。

```python
d = Dropdown(items=[("a", "A"), ("b", "B"), ("c", "C")],
             selection_mode="multiple", default_selected_keys={"a"},
             disabled_keys={"c"}, disallow_empty_selection=True)
d.set_disabled_keys({"b"})
```

### 变体与语义色

`variant` 取 `solid` / `shadow` / `bordered` / `flat` / `faded` / `light`，默认 `solid`；`color` 取六档语义色，默认 `default`。菜单变体落到触发器上时不支持的会回落到 `solid`。

```python
for v in ("solid", "shadow", "bordered", "flat", "faded", "light"):
    layout.addWidget(Dropdown(items=["A", "B"], variant=v).trigger_widget())
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    layout.addWidget(Dropdown(items=["A", "B"], color=c).trigger_widget())
```

### 尺寸与圆角

`size` 取 `sm` / `md` / `lg`，默认 `md`；`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `md`，作用于浮层与菜单项。

```python
for s in ("sm", "md", "lg"):
    layout.addWidget(Dropdown(items=["A"], size=s).trigger_widget())
for r in ("none", "sm", "md", "lg", "full"):
    Dropdown(items=["A"], radius=r)
```

### 阴影与遮罩

`shadow` 默认 `md`，取 `none` / `sm` / `md` / `lg`；`backdrop` 默认 `transparent`，取 `transparent` / `opaque` / `blur`。运行期用 `set_shadow()` / `set_backdrop()`。

```python
for s in ("none", "sm", "md", "lg"):
    Dropdown(items=["A"], shadow=s)
for b in ("transparent", "opaque", "blur"):
    Dropdown(items=["A"], backdrop=b)
```

### 方位与翻转

`placement` 默认 `bottom`，共十二档方位；`allow_flip` 默认 `True`，空间不足时允许翻转。运行期用 `set_placement()` 切换。

```python
for p in ("bottom", "bottom-start", "bottom-end", "top", "top-start", "top-end",
          "left", "left-start", "left-end", "right", "right-start", "right-end"):
    Dropdown(items=["A"], placement=p, allow_flip=True)
```

### 关闭策略

`close_on_select` 默认 `True`，选中后自动收起；运行期用 `set_close_on_select()` 切换。

```python
for flag in (True, False):
    Dropdown(items=["A", "B"], selection_mode="single", close_on_select=flag)
```

### 宽度与高度

`min_width` 默认 `None` 控制菜单最小宽度；`max_height` 默认 `None`，只有传值才固定滚动高度。运行期用 `set_min_width()` / `set_max_height()`。

```python
for w in (None, 160, 240):
    Dropdown(items=["A long menu item"], min_width=w)
for h in (None, 160, 320):
    Dropdown(items=[(str(i), f"第 {i} 项") for i in range(30)], max_height=h)
```

### 空状态与选中图标

`empty_content` 默认 `None`（`Listbox` 默认 icon + 中英双语），非空字符串时显示单行文字；`hide_selected_icon` 默认 `False` 隐藏选中项对勾。运行期用 `set_empty_content()` / `set_hide_selected_icon()`。

```python
Dropdown(items=[], empty_content=None)
Dropdown(items=[], empty_content="暂无选项")
Dropdown(items=["A"], selection_mode="single", hide_selected_icon=True)
```

### 自定义内容

`top_content` / `bottom_content` 接受任意 `QWidget`，放在列表上方或下方；运行期用 `set_top_content()` / `set_bottom_content()`。

```python
from PySide6.QtWidgets import QLabel

Dropdown(items=["A", "B"], top_content=QLabel("菜单标题"),
         bottom_content=QLabel("共 2 项"))
```

### 禁用、动画与主题

`is_disabled` 默认 `False`（禁用时收起菜单），`disable_animation` 关闭列表动画，`theme` 取 `auto` / `light` / `dark`，默认 `auto`。运行期用 `set_is_disabled()` / `is_disabled()` / `set_disable_animation()` / `set_theme()`。

```python
Dropdown(items=["A"], is_disabled=True)
Dropdown(items=["A"], disable_animation=True)
for t in ("auto", "light", "dark"):
    Dropdown(items=["A"], theme=t)
```

### 手动开关与运行期更新

`open()` / `close()` / `toggle()` / `is_open()` 控制与读取菜单；外观、选中与数据都能运行期修改。

```python
dd = Dropdown(items=["A", "B"])
dd.open()
print(dd.is_open(), dd.selection_mode(), dd.is_disabled())
dd.toggle()
dd.close()
dd.set_items(["C", "D"])
dd.set_selection_mode("single")
dd.set_selected_key("C")
dd.set_variant("bordered")
dd.set_color("primary")
dd.set_size("lg")
dd.set_radius("none")
dd.set_placement("top-start")
dd.set_close_on_select(False)
dd.set_min_width(200)
dd.set_max_height(240)
dd.set_backdrop("blur")
dd.set_shadow("lg")
dd.set_empty_content("暂无选项")
dd.set_disable_animation(True)
dd.set_theme("dark")
```

## 状态、键盘与焦点

- `_DropdownTriggerMixin` 的事件过滤器处理触发器的鼠标释放与上下键开菜单；`open()` 在禁用或已开时忽略，`close()` 在已关时忽略。
- `action(str)` 在条目被激活时发出 key，`selection_changed(object)` 在选中变化时发出，`open_changed(bool)` / `opened()` / `closed()` 在开合时发出。
- 列表导航由内部 `Listbox` 承接，`ScrollShadow` 提供滚动阴影；`max_height` 传值后才出现固定滚动区。
- `theme="auto"` 时跟随 `ThemeProvider`，全局亮暗切换会联动弹层、列表、滚动区与触发器。

## 行为与边界

- 组合结构：触发器 + `Popover` + `ScrollShadow` + `Listbox`；菜单变体落到 `Button` 触发器时不支持的回落 `solid`（如 `shadow`）。
- `radius` 作用于浮层与菜单项，浮层不跟随 `full`，退化为 `lg`。
- 菜单可以跨出窗口。上下展开时优先使用指定方向的屏幕可用空间，放不下最小菜单时再比较两侧空间。设置 `max_height` 可以进一步限制菜单高度。
- `set_items()` 重置菜单项；`add_item()` 在 `Listbox` 参数之外额外支持 `color` / `close_on_select`。
- `set_selection_mode()` 会同步已有选中，`set_is_disabled()` 在禁用时收起菜单。
- `empty_content` 为 `None` 时走 `Listbox` 默认空状态；`hide_selected_icon` 只影响选中项对勾。

## API

### 构造参数

| 参数                       | 类型                                                    | 默认值          | 说明                                                         |
| -------------------------- | ------------------------------------------------------- | --------------- | ------------------------------------------------------------ |
| `trigger`                  | `QWidget \| None`                                       | `None`          | 自定义触发器，`None` 时自建按钮                              |
| `items`                    | `Iterable[dict \| tuple \| str \| ListboxItem] \| None` | `None`          | 初始菜单项                                                   |
| `placement`                | `str`                                                   | `"bottom"`      | 十二档弹层方位                                               |
| `allow_flip`               | `bool`                                                  | `True`          | 空间不足时翻转方位                                           |
| `close_on_select`          | `bool`                                                  | `True`          | 选中后自动收起                                               |
| `selection_mode`           | `str`                                                   | `"none"`        | `none` / `single` / `multiple`                               |
| `selected_keys`            | `Iterable[str] \| None`                                 | `None`          | 受控选中集合                                                 |
| `default_selected_keys`    | `Iterable[str] \| None`                                 | `None`          | 初始选中集合                                                 |
| `disabled_keys`            | `Iterable[str] \| None`                                 | `None`          | 禁用项集合                                                   |
| `disallow_empty_selection` | `bool`                                                  | `False`         | 禁止清空选中                                                 |
| `variant`                  | `str`                                                   | `"solid"`       | `solid` / `shadow` / `bordered` / `flat` / `faded` / `light` |
| `color`                    | `str`                                                   | `"default"`     | 六档语义色                                                   |
| `size`                     | `str`                                                   | `"md"`          | `sm` / `md` / `lg`                                           |
| `radius`                   | `str`                                                   | `"md"`          | `none` / `sm` / `md` / `lg` / `full`                         |
| `shadow`                   | `str`                                                   | `"md"`          | `none` / `sm` / `md` / `lg`                                  |
| `backdrop`                 | `str`                                                   | `"transparent"` | `transparent` / `opaque` / `blur`                            |
| `min_width`                | `int \| None`                                           | `None`          | 菜单最小宽度                                                 |
| `max_height`               | `int \| None`                                           | `None`          | 菜单最大高度，传值才固定滚动                                 |
| `empty_content`            | `str \| None`                                           | `None`          | 空结果占位文本                                               |
| `hide_selected_icon`       | `bool`                                                  | `False`         | 隐藏选中项对勾                                               |
| `top_content`              | `QWidget \| None`                                       | `None`          | 列表上方自定义内容                                           |
| `bottom_content`           | `QWidget \| None`                                       | `None`          | 列表下方自定义内容                                           |
| `is_disabled`              | `bool`                                                  | `False`         | 禁用并收起菜单                                               |
| `disable_animation`        | `bool`                                                  | `False`         | 关闭列表动画                                                 |
| `theme`                    | `str`                                                   | `"auto"`        | `auto` / `light` / `dark`                                    |
| `parent`                   | `QWidget \| None`                                       | `None`          | Qt 父对象                                                    |

除 `trigger` / `items` 外均为仅关键字参数。

### 公共方法

| 方法                                                                                                                                         | 所属类                  | 说明                   |
| -------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | ---------------------- |
| `open()` / `close()` / `toggle()` / `is_open()`                                                                                              | `Dropdown`              | 菜单开关与状态         |
| `trigger_widget()` / `set_trigger(widget)`                                                                                                   | `Dropdown`              | 触发器读写             |
| `set_items(items)` / `add_item(item_or_title, **kwargs)` / `add_section(title_or_section, show_divider)` / `menu()`                          | `Dropdown`              | 菜单项与分组           |
| `selected_keys()` / `selected_key()` / `set_selected_keys(keys)` / `set_selected_key(key)` / `set_selection_mode(mode)` / `selection_mode()` | `Dropdown`              | 选中状态               |
| `set_disabled_keys(keys)` / `set_disallow_empty_selection(v)`                                                                                | `Dropdown`              | 禁用项与空选择策略     |
| `set_variant(variant)` / `set_color(color)` / `set_size(size)` / `set_radius(radius)`                                                        | `Dropdown`              | 外观档位               |
| `set_shadow(shadow)` / `set_backdrop(kind)` / `set_placement(placement)` / `set_close_on_select(v)`                                          | `Dropdown`              | 弹层与关闭策略         |
| `set_min_width(w)` / `set_max_height(h)` / `set_empty_content(text)` / `set_hide_selected_icon(v)`                                           | `Dropdown`              | 尺寸与空状态           |
| `set_top_content(w)` / `set_bottom_content(w)`                                                                                               | `Dropdown`              | 自定义内容             |
| `set_is_disabled(v)` / `is_disabled()` / `set_disable_animation(v)` / `set_theme(theme)`                                                     | `Dropdown`              | 禁用、动画与主题       |
| `eventFilter(obj, event)`                                                                                                                    | `_DropdownTriggerMixin` | 触发器鼠标与上下键事件 |

### 信号

| 信号                | 载荷     | 触发时机           |
| ------------------- | -------- | ------------------ |
| `action`            | `str`    | 条目被激活时发 key |
| `selection_changed` | `object` | 选中集合变化       |
| `open_changed`      | `bool`   | 菜单开合状态变化   |
| `opened`            | —        | 菜单打开           |
| `closed`            | —        | 菜单关闭           |

### 可选值

| 档位表                             | 取值                                                                                                                                                    |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `VALID_VARIANTS`                   | `solid` / `shadow` / `bordered` / `flat` / `faded` / `light`                                                                                            |
| `VALID_COLORS`                     | `default` / `primary` / `secondary` / `success` / `warning` / `danger`                                                                                  |
| `VALID_SIZES` / `VALID_RADII`      | `sm` / `md` / `lg`；`none` / `sm` / `md` / `lg` / `full`                                                                                                |
| `VALID_SELECTION_MODES`            | `none` / `single` / `multiple`                                                                                                                          |
| `VALID_PLACEMENTS`                 | `bottom` / `bottom-start` / `bottom-end` / `top` / `top-start` / `top-end` / `left` / `left-start` / `left-end` / `right` / `right-start` / `right-end` |
| `DropdownItem` / `DropdownSection` | 候选项与分组的兼容别名                                                                                                                                  |

## 运行示例

- [`examples/dropdown/demo.py`](../../examples/dropdown/demo.py)：六色 × 六变体全排列、尺寸、圆角、阴影、遮罩、十二方位、分组、选中模式、禁用、单项配色与非按钮触发器。
