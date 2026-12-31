# Listbox —— 列表框

`Listbox` 是 HeroUI 风格列表框，管理顶部/底部附加内容、`ListboxItem` / `ListboxSection` 条目与空态；支持六种变体、六色、三档尺寸、三种选择模式与键盘导航。

## 本页内容

- [Listbox —— 列表框](#listbox--列表框)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [条目与分组](#条目与分组)
    - [变体与语义色](#变体与语义色)
    - [尺寸与圆角](#尺寸与圆角)
    - [选择模式与选中](#选择模式与选中)
    - [禁用项与必选](#禁用项与必选)
    - [空态与选中图标](#空态与选中图标)
    - [附加内容](#附加内容)
    - [键盘导航](#键盘导航)
    - [禁用、动画与主题](#禁用动画与主题)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [Listbox 构造参数](#listbox-构造参数)
    - [ListboxItem 与 ListboxSection](#listboxitem-与-listboxsection)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

`ListboxItem` 是条目控件，`ListboxSection` 是分组容器，一并导出。

```python
from hero_side_ui import Listbox, ListboxItem, ListboxSection
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Listbox

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
lb = Listbox(selection_mode="single")
lb.add_item("New file", key="new", description="Create a new file", shortcut="Ctrl+N")
lb.add_item("Copy link", key="copy")
lb.action.connect(lambda key: print("action:", key))
layout.addWidget(lb)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 条目与分组

`add_item()` 接受标题字符串或 `ListboxItem`，可带 `key` / `description` / `start_content` / `end_content` / `shortcut` / `is_disabled` / `show_divider`；`add_section()` 追加分组；`clear()` 清空并重置选中，`replace_items()` 替换顶层条目，`items()` / `item_by_key()` 查询。

```python
lb = Listbox()
lb.add_item("New file", key="new", description="Create a new file", shortcut="Ctrl+N")
lb.add_item(ListboxItem("Delete", key="delete", description="Permanently remove",
                        show_divider=True))
section = lb.add_section("分组", show_divider=True)
section.add_item("组内项", key="nested")
print(lb.items(), lb.item_by_key("new"))
lb.replace_items([ListboxItem("替换项", key="r")])
lb.clear()
```

### 变体与语义色

`variant` 取 `solid` / `shadow` / `bordered` / `flat` / `faded` / `light`，默认 `solid`；`color` 取六档语义色，默认 `default`。非法值分别回退 `solid` / `default`；运行期用 `set_variant()` / `set_color()`。

```python
for v in ("solid", "shadow", "bordered", "flat", "faded", "light"):
    lb = Listbox(variant=v)
    lb.add_item("First", key="a")
    layout.addWidget(lb)
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    lb = Listbox(variant="flat", color=c)
    lb.add_item("First", key="a")
    layout.addWidget(lb)
```

### 尺寸与圆角

`size` 取 `sm` / `md` / `lg`，默认 `md`；`radius` 默认 `None`（跟随尺寸 token），可取圆角档位。运行期用 `set_size()` / `set_radius()`。

```python
for s in ("sm", "md", "lg"):
    lb = Listbox(size=s)
    lb.add_item("First", key="a")
    layout.addWidget(lb)
for r in ("none", "sm", "md", "lg", "full"):
    lb = Listbox(radius=r)
    lb.add_item("First", key="a")
    layout.addWidget(lb)
```

### 选择模式与选中

`selection_mode` 取 `none` / `single` / `multiple`，默认 `none`；`selected_keys` 是初始选中集合，`selected_keys()` / `set_selected_keys()` 读写，`selection_mode()` 读取模式；选中变化发 `selection_changed(set)`，非法模式回退 `none`。

```python
for mode in ("none", "single", "multiple"):
    lb = Listbox(selection_mode=mode, selected_keys={"b"})
    for key in ("a", "b", "c"):
        lb.add_item(key.upper(), key=key)
    lb.selection_changed.connect(lambda keys: print("selection:", keys))
    print(mode, lb.selected_keys(), lb.selection_mode())
    layout.addWidget(lb)
```

### 禁用项与必选

`disabled_keys` 指定禁用项；`disallow_empty_selection` 默认 `False`，开启后至少保留一项被选中。`disabled_keys()` / `set_disabled_keys()` / `set_disallow_empty_selection()` 运行期操作。

```python
lb = Listbox(selection_mode="multiple", selected_keys={"a"},
             disabled_keys={"c"}, disallow_empty_selection=True)
for key in ("a", "b", "c"):
    lb.add_item(key.upper(), key=key)
lb.set_disabled_keys({"b"})
print(lb.disabled_keys())
layout.addWidget(lb)
```

### 空态与选中图标

`empty_content` 默认 `None`（默认 icon + 中英双语），非空字符串时显示单行文字；`hide_selected_icon` 默认 `False` 隐藏选中对勾，`should_highlight_on_focus` 默认 `False` 控制聚焦高亮。运行期用 `set_empty_content()` / `set_hide_selected_icon()` / `set_should_highlight_on_focus()`，`_EmptyContentMixin.set_empty_visible()` 可由外部按过滤结果控制空态显隐。

```python
layout.addWidget(Listbox(empty_content=None))
layout.addWidget(Listbox(empty_content="暂无选项"))
layout.addWidget(Listbox(selection_mode="single", hide_selected_icon=True,
                        should_highlight_on_focus=True))
```

### 附加内容

`top_content` / `bottom_content` 接受任意 `QWidget`，放在列表上方或下方；运行期用 `set_top_content()` / `set_bottom_content()` 替换（旧内容会被移除）。

```python
from PySide6.QtWidgets import QLabel

lb = Listbox(top_content=QLabel("列表标题"), bottom_content=QLabel("共 2 项"))
lb.add_item("A", key="a")
lb.set_top_content(QLabel("新标题"))
layout.addWidget(lb)
```

### 键盘导航

方向键 / Home / End / 回车 / 空格由 `_KeyboardNavMixin` 处理；`focus_first_enabled()` 把焦点落到第一个可用项，`focused_index()` / `first_enabled_index()` / `last_enabled_index()` 查询，`set_focus_index()` 直接设置焦点项，`activate_focused()` 激活当前焦点项。

```python
lb = Listbox(selection_mode="single")
for key in ("a", "b", "c"):
    lb.add_item(key.upper(), key=key)
layout.addWidget(lb)
lb.focus_first_enabled()
print(lb.focused_index(), lb.first_enabled_index(), lb.last_enabled_index())
lb.set_focus_index(1)
lb.activate_focused()
```

### 禁用、动画与主题

`is_disabled` 默认 `False`（整体半透明但保留键盘焦点语义），`disable_animation` 关闭过渡动画，`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`。运行期用 `set_is_disabled()` / `is_disabled()` / `set_disable_animation()` / `set_theme()`。

```python
for t in ("auto", "light", "dark"):
    layout.addWidget(Listbox(theme=t))
layout.addWidget(Listbox(is_disabled=True))
layout.addWidget(Listbox(disable_animation=True))
```

### 运行期更新

外观、选中、禁用、空态、附加内容与主题都能运行期修改。

```python
lb = Listbox()
lb.add_item("A", key="a")
lb.set_variant("flat")
lb.set_color("success")
lb.set_size("lg")
lb.set_radius("full")
lb.set_selection_mode("single")
lb.set_selected_keys({"a"})
lb.set_disabled_keys(set())
lb.set_disallow_empty_selection(False)
lb.set_empty_content("暂无选项")
lb.set_hide_selected_icon(False)
lb.set_should_highlight_on_focus(True)
lb.set_disable_animation(False)
lb.set_is_disabled(False)
lb.set_theme("dark")
```

## 状态、键盘与焦点

- `selection_changed(set)` 在选中集合变化时发出，`action(str)` 在条目被激活时发出；`open_changed(bool)` 为预留信号。
- `ListboxItem` 有 `activated(str)` / `selected_changed(bool)` / `foreground_changed(QColor)` 三个信号；`set_selected()` 以编程方式设置选中态（不触发 `toggled`，由父 `Listbox` 控制）。
- 键盘事件由 `_KeyboardNavMixin` 兜底，`ListboxItem.keyPressEvent()` 把方向键 / Home / End 转发给父 `Listbox`，Enter / Space 走默认激活。
- `ListboxItem` 的 `enterEvent()` / `leaveEvent()` / `focusInEvent()` / `focusOutEvent()` 刷新调色板，`paintEvent()` 绘制背景、边框、选中对勾与分隔线，禁用态降低不透明度。
- `theme="auto"` 时跟随 `ThemeProvider`；`ListboxItem.showEvent()` 在首次独立显示时启用全局主题跟随。

## 行为与边界

- `variant` / `color` / `size` / `selection_mode` 非法值静默回退默认值；`radius=None` 回落尺寸 token。
- `disallow_empty_selection=True` 时至少保留一项被选中；`set_disabled_keys()` 刷新各项 enabled 状态。
- `clear()` 清空所有 item 与 section 并重置选中集合；`replace_items()` 替换顶层条目且复用调用方再次传入的实例。
- `visible_content_height()` 返回未隐藏条目的内容总高度，无可见条目时按空态占位计算。
- 虚拟滚动由 `ListboxVirtual` 管理：`invalidate()` 安排重新测量，`observe()` 记录显隐与几何变化，`sync()` 同步视口行，`ensure()` 先滚动到逻辑项再物化用于键盘焦点，`restore()` 回到普通布局。
- `ListboxItem.apply_style(...)` 由父 `Listbox` 注入统一样式；`resizeEvent()` 会在尺寸变化后重新判断快捷键是否放得下。

## API

### Listbox 构造参数

| 参数                        | 类型                    | 默认值      | 说明                                                         |
| --------------------------- | ----------------------- | ----------- | ------------------------------------------------------------ |
| `variant`                   | `str`                   | `"solid"`   | `solid` / `shadow` / `bordered` / `flat` / `faded` / `light` |
| `color`                     | `str`                   | `"default"` | 六档语义色                                                   |
| `size`                      | `str`                   | `"md"`      | `sm` / `md` / `lg`                                           |
| `radius`                    | `str \| None`           | `None`      | 圆角档位，`None` 回落尺寸 token                              |
| `selection_mode`            | `str`                   | `"none"`    | `none` / `single` / `multiple`                               |
| `selected_keys`             | `Iterable[str] \| None` | `None`      | 初始选中集合                                                 |
| `disabled_keys`             | `Iterable[str] \| None` | `None`      | 初始禁用集合                                                 |
| `disallow_empty_selection`  | `bool`                  | `False`     | 至少保留一项被选中                                           |
| `empty_content`             | `str \| None`           | `None`      | 空态文案，`None` 走默认 icon + 双语                          |
| `hide_selected_icon`        | `bool`                  | `False`     | 隐藏选中对勾                                                 |
| `should_highlight_on_focus` | `bool`                  | `False`     | 聚焦时高亮                                                   |
| `disable_animation`         | `bool`                  | `False`     | 关闭过渡动画                                                 |
| `is_disabled`               | `bool`                  | `False`     | 整个列表禁用                                                 |
| `top_content`               | `QWidget \| None`       | `None`      | 列表上方附加内容                                             |
| `bottom_content`            | `QWidget \| None`       | `None`      | 列表下方附加内容                                             |
| `theme`                     | `str`                   | `"auto"`    | `auto` / `light` / `dark`                                    |
| `parent`                    | —                       | `None`      | Qt 父对象                                                    |

全部为仅关键字参数。

### ListboxItem 与 ListboxSection

`ListboxItem` 常用字段：`title` / `key` / `description` / `start_content` / `end_content` / `shortcut` / `is_disabled` / `show_divider`。`ListboxSection` 字段：`title` / `show_divider`，并提供 `add_item()` / `items()` / `set_title()` / `set_show_divider()`。

### 公共方法

| 方法                                                                                                                                                                                | 所属类               | 说明                   |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------- | ---------------------- |
| `add_item(...)` / `add_section(...)` / `clear()` / `replace_items(items)` / `items()` / `item_by_key(key)`                                                                          | `Listbox`            | 条目与分组管理         |
| `selection_mode()` / `set_selection_mode(mode)` / `selected_keys()` / `set_selected_keys(keys)` / `disabled_keys()` / `set_disabled_keys(keys)` / `set_disallow_empty_selection(v)` | `Listbox`            | 选中与禁用             |
| `set_variant(v)` / `set_color(c)` / `set_size(s)` / `set_radius(r)`                                                                                                                 | `Listbox`            | 外观档位               |
| `set_hide_selected_icon(v)` / `set_should_highlight_on_focus(v)` / `set_disable_animation(v)`                                                                                       | `Listbox`            | 视觉开关               |
| `set_is_disabled(v)` / `is_disabled()` / `set_theme(theme)`                                                                                                                         | `Listbox`            | 禁用与主题             |
| `set_top_content(w)` / `set_bottom_content(w)`                                                                                                                                      | `Listbox`            | 附加内容               |
| `visible_content_height()`                                                                                                                                                          | `Listbox`            | 未隐藏条目的内容总高度 |
| `set_empty_content(text)` / `set_empty_visible(visible)`                                                                                                                            | `_EmptyContentMixin` | 空态                   |
| `handle_nav_key(key)` / `focus_first_enabled()` / `focused_index()` / `activate_focused()` / `move_focus(step)` / `set_focus_index(idx)`                                            | `_KeyboardNavMixin`  | 键盘导航               |
| `key()` / `set_key(key)` / `title()` / `set_title(t)` / `description()` / `set_description(d)` / `shortcut_text()` / `set_shortcut(s)`                                              | `ListboxItem`        | 条目文案               |
| `is_disabled()` / `set_disabled(v)` / `is_selected()` / `set_selected(v)` / `show_divider()` / `set_show_divider(v)`                                                                | `ListboxItem`        | 条目状态               |
| `set_start_content(content)` / `set_end_content(content)` / `apply_style(...)`                                                                                                      | `ListboxItem`        | 条目槽位与样式         |
| `owner()` / `invalidate()` / `observe(item)` / `restore()` / `sync(...)` / `ensure(item)`                                                                                           | `ListboxVirtual`     | 虚拟滚动管理           |

### 信号

| 信号                 | 载荷     | 触发时机                   |
| -------------------- | -------- | -------------------------- |
| `selection_changed`  | `set`    | 选中集合变化               |
| `action`             | `str`    | 条目被激活                 |
| `open_changed`       | `bool`   | 预留信号                   |
| `activated`          | `str`    | `ListboxItem` 激活         |
| `selected_changed`   | `bool`   | `ListboxItem` 选中状态变化 |
| `foreground_changed` | `QColor` | `ListboxItem` 前景色变化   |

### 可选值

| 档位表                  | 取值                                                                   |
| ----------------------- | ---------------------------------------------------------------------- |
| `VALID_VARIANTS`        | `solid` / `shadow` / `bordered` / `flat` / `faded` / `light`           |
| `VALID_COLORS`          | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `VALID_SIZES`           | `sm` / `md` / `lg`                                                     |
| `VALID_SELECTION_MODES` | `none` / `single` / `multiple`                                         |
| `theme`                 | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/listbox/demo.py`](../../examples/listbox/demo.py)：六变体 × 六色 × 三尺寸、状态、分组、选择模式与自定义内容。
