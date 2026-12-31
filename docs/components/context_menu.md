# ContextMenu —— 右键菜单

`ContextMenu` 管理右键触发、勾选状态与多层子菜单，可挂接到任意控件、在指定全局坐标手动弹出，或用于文本选区工具条与系统托盘；`ContextMenuItem` 与 `ContextMenuSection` 描述菜单项与分组。

## 本页内容

- [ContextMenu —— 右键菜单](#contextmenu--右键菜单)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [挂接目标与手动弹出](#挂接目标与手动弹出)
    - [菜单数据](#菜单数据)
    - [触发方式](#触发方式)
    - [方向与横排工具条](#方向与横排工具条)
    - [选择模式与勾选](#选择模式与勾选)
    - [禁用项与空选择](#禁用项与空选择)
    - [关闭策略](#关闭策略)
    - [子菜单方向](#子菜单方向)
    - [变体与语义色](#变体与语义色)
    - [尺寸与圆角](#尺寸与圆角)
    - [阴影与宽度](#阴影与宽度)
    - [溢出与高度](#溢出与高度)
    - [快捷键提示](#快捷键提示)
    - [禁用与动画](#禁用与动画)
    - [主题](#主题)
    - [动态菜单与运行期更新](#动态菜单与运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [ContextMenu 构造参数](#contextmenu-构造参数)
    - [ContextMenuItem 与 ContextMenuSection](#contextmenuitem-与-contextmenusection)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

`ContextMenuItem` 是菜单项配置，`ContextMenuSection` 是分组容器，一并导出。

```python
from hero_side_ui import ContextMenu, ContextMenuItem, ContextMenuSection
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Button, ContextMenu, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

btn = Button("右键点我")
layout.addWidget(btn)
menu = ContextMenu(target=btn, items=[
    ("copy", "复制"), ("paste", "粘贴"), ("delete", "删除"),
])
menu.action.connect(lambda key: print("action:", key))
layout.addWidget(menu.menu() if menu.menu() is not None else QWidget())

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 挂接目标与手动弹出

`target` 是可选触发控件，`attach(widget)` 运行期挂接；`popup(global_pos, source=...)` 在指定全局坐标弹出，`popup_near(global_rect, ...)` 贴着矩形弹出，`popup_tray(global_rect)` 用于托盘激活模式。`is_open()` / `close()` 读取与结束会话。

```python
from PySide6.QtCore import QPoint
from hero_side_ui import Button

btn = Button("手动弹出")
layout.addWidget(btn)
manual = ContextMenu(items=[("manual-action", "手动弹出的菜单")], parent=window)
manual.popup(btn.mapToGlobal(QPoint(0, btn.height())), source=btn)
print(manual.is_open(), manual.source_widget())
manual.close()

edge = ContextMenu(items=["根据空间选择展开角", "菜单保持在可用区域内"], parent=window)
edge.popup()   # 省略坐标时用鼠标位置
```

> 注意：`target`、`attach()` 与 `popup(source=...)` 传入的触发控件只被借用，不转移所有权，也不会被菜单销毁。

### 菜单数据

`items` 支持字符串、`(key, title)` 元组、`dict`、`ContextMenuItem` 与 `ContextMenuSection`；`set_items()` 整体替换并保留仍有效的勾选，`add_item()` / `add_section()` 追加，`item_by_key()` 按键查找整棵树，`has_items()` 判断根层是否有项。

```python
menu = ContextMenu(items=[
    ("new", "新建"),
    {"key": "save", "title": "保存", "shortcut": "Ctrl+S"},
    ContextMenuItem("另存为", key="save-as", icon="heroicons--arrow-down-tray-solid"),
    ContextMenuSection("更多", show_divider=True),
    ("quit", "退出"),
], parent=window)
menu.add_item("帮助")
menu.add_section("编辑", show_divider=True)
print(menu.item_by_key("save"), menu.has_items())
```

### 触发方式

`trigger_on_context_menu` 默认 `True` 接管宿主右键与键盘菜单快捷键；`trigger_on_selection` 默认 `False`，开启后文本选区会自动触发菜单。运行期用 `set_trigger_on_context_menu()` / `set_trigger_on_selection()` 切换。

```python
from hero_side_ui import Textarea

field = Textarea("选中一段文字")
layout.addWidget(field)
for flags in ((True, False), (False, True)):
    ContextMenu(target=field, items=[("copy", "复制")],
                trigger_on_context_menu=flags[0], trigger_on_selection=flags[1])
```

### 方向与横排工具条

`orientation` 取 `vertical` / `horizontal`，默认 `vertical`；横排时滚轮输入会转成隐藏滚动条的横向位移，适合选区工具条。

```python
for o in ("vertical", "horizontal"):
    ContextMenu(items=[("bold", "粗体"), ("italic", "斜体")],
                orientation=o, parent=window)
```

### 选择模式与勾选

`selection_mode` 取 `none` / `single` / `multiple`，默认 `none`；`selected_keys` 是受控集合，`default_selected_keys` 是初始勾选，`selection_changed(object)` 在用户请求修改勾选时发候选值。`selected_key()` / `set_selected_key()` 是单选便捷入口。

```python
for mode in ("none", "single", "multiple"):
    m = ContextMenu(items=[("a", "A"), ("b", "B"), ("c", "C")],
                    selection_mode=mode, default_selected_keys={"a"}, parent=window)
    m.selection_changed.connect(lambda keys: print("selection:", keys))
    print(mode, m.selected_keys(), m.selected_key())
```

### 禁用项与空选择

`disabled_keys` 指定禁用项；`disallow_empty_selection` 默认 `False`，开启后不允许从有勾选变为空；`hide_selected_icon` 隐藏勾选图标。

```python
m = ContextMenu(items=[("a", "A"), ("b", "B"), ("c", "C")],
                selection_mode="multiple", default_selected_keys={"a"},
                disabled_keys={"c"}, disallow_empty_selection=True,
                hide_selected_icon=False, parent=window)
m.set_disabled_keys({"b"})
m.set_selected_keys({"a"})
```

### 关闭策略

`close_on_select` 默认 `True`，激活叶子项后关闭；`close_on_scroll` 默认 `True`，宿主滚动时关闭当前会话。运行期有 `set_close_on_select()` / `set_close_on_scroll()` / `close_on_scroll()`。

```python
for sel, scroll in ((True, True), (False, True), (True, False)):
    ContextMenu(items=[("a", "A")], close_on_select=sel,
                close_on_scroll=scroll, parent=window)
```

### 子菜单方向

`submenu_side` 默认 `right`，决定下次弹出的首选子菜单方向；运行期用 `set_submenu_side()` / `submenu_side()`。

```python
for side in ("right", "left"):
    ContextMenu(items=[("more", "更多", [("x", "X")])],
                submenu_side=side, parent=window)
```

### 变体与语义色

`variant` 取 `solid` / `bordered` / `flat` / `faded` / `light`，默认 `solid`，是菜单项悬停变体；`color` 取六档语义色，默认 `default`。

```python
for v in ("solid", "bordered", "flat", "faded", "light"):
    ContextMenu(items=[("a", "A")], variant=v, parent=window)
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    ContextMenu(items=[("a", "A")], color=c, parent=window)
```

### 尺寸与圆角

`size` 取 `sm` / `md` / `lg`，默认 `md`；`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `md`。

```python
for s in ("sm", "md", "lg"):
    ContextMenu(items=[("a", "A")], size=s, parent=window)
for r in ("none", "sm", "md", "lg", "full"):
    ContextMenu(items=[("a", "A")], radius=r, parent=window)
```

### 阴影与宽度

`shadow` 默认 `md` 控制外框阴影档位；`min_width` / `max_width` 限定菜单主体宽度，运行期有 `set_min_width()` / `set_max_width()` / `max_width()`。

```python
for w in (None, 160, 300):
    ContextMenu(items=[("a", "A long menu item")], min_width=w, parent=window)
ContextMenu(items=[("a", "A")], shadow="none", parent=window)
```

### 溢出与高度

`overflow` 取 `scroll` / `truncate`，默认 `scroll`，决定超宽内容处理；`max_height` 限定每层菜单最大高度；运行期有 `set_overflow()` / `overflow()` / `set_max_height()`。

```python
long_items = [(str(i), f"第 {i} 项") for i in range(30)]
for o in ("scroll", "truncate"):
    ContextMenu(items=long_items, overflow=o, max_height=240, parent=window)
```

### 快捷键提示

`shortcut_labels` 默认 `False`，开启后数组快捷键按文字名渲染；`ContextMenuItem.shortcut` 可给单项设置提示文本。

```python
for flag in (False, True):
    ContextMenu(items=[{"key": "save", "title": "保存", "shortcut": ["Ctrl", "S"]}],
                shortcut_labels=flag, parent=window)
```

### 禁用与动画

`is_disabled` 默认 `False` 禁用整串菜单；`disable_animation` 关闭进出场过渡。运行期用 `set_is_disabled()` / `is_disabled()`。

```python
ContextMenu(items=[("a", "A")], is_disabled=True, parent=window)
ContextMenu(items=[("a", "A")], disable_animation=True, parent=window)
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；运行期用 `set_theme()` 切换并同步主题登记。

```python
for t in ("auto", "light", "dark"):
    ContextMenu(items=[("a", "A")], theme=t, parent=window)
```

### 动态菜单与运行期更新

外观、状态与数据都能运行期修改，setter 会按需重排已展开的菜单链。

```python
m = ContextMenu(items=[("a", "A")], parent=window)
m.set_items([("b", "B"), ("c", "C")])
m.set_selection_mode("single")
m.set_selected_key("b")
m.set_variant("light")
m.set_color("primary")
m.set_size("lg")
m.set_radius("lg")
m.set_shadow("lg")
m.set_max_height(300)
m.set_shortcut_labels(True)
m.set_close_on_select(False)
m.set_submenu_side("left")
m.set_theme("dark")
```

## 状态、键盘与焦点

- 菜单支持方向键导航、Tab 在区域控件间切换、菜单键与 Shift+F10 触发；导航按键由 `MenuNavigation` 在当前层处理，`root_navigation_requested(int)` 用于回到根层。
- `about_to_show(QPoint)` 在弹出前发全局坐标，`opened()` / `closed()` 在整串会话开始与结束时发出。
- `action(str)` 在激活可用叶子项时发键；`selection_changed(object)` 发勾选候选值；`model_changed()` 在菜单树变化时发出。
- 关闭时按配置播放退场动画并把焦点交回触发控件；`source_widget()` 读取本次会话借用的触发控件。
- 悬停会同步高亮并安排子菜单或预览浮层展开；`activated(str)` / `hovered(object)` 是菜单项级信号。

## 行为与边界

- `target`、`attach()` 与 `popup(source=...)` 传入的控件只被借用，不转移所有权；`MenuChain.detach()` 可撤销挂接。
- 菜单链按需物化：`has_items()` 不创建尚未物化的节点；`reset_views()` 重建根视图并释放缓存的子菜单窗口。
- `set_items()` 会校验并替换菜单树、保留仍有效的勾选；`validate_item_groups()` 统一校验多份独立菜单的数据并保留各自键空间。
- 菜单按弹出点所在屏幕的可用区域选择展开方向，可跨出窗口。横排根层把滚轮输入转成横向位移。
- 托盘会话必须置顶；`popup_tray()` 以激活模式贴着托盘图标弹出。
- 长列表中保持鼠标不动并滚动时，停止后鼠标下带子菜单的选项会自动展开；`close_on_scroll` 可控制外部滚动的关闭策略。
- 平台差异：macOS 默认走 AppKit 原生菜单，Linux 走 StatusNotifier 协议路径；`NativeMenuBuilder` 会用现有菜单节点构建或重建原生 `QMenu`。

## API

### ContextMenu 构造参数

| 参数                       | 类型                    | 默认值       | 说明                                              |
| -------------------------- | ----------------------- | ------------ | ------------------------------------------------- |
| `target`                   | `QWidget \| None`       | `None`       | 可选触发控件，唯一位置参数之一                    |
| `items`                    | `Iterable \| None`      | `None`       | 菜单项序列，唯一位置参数之一                      |
| `orientation`              | `str`                   | `"vertical"` | `vertical` / `horizontal`                         |
| `trigger_on_selection`     | `bool`                  | `False`      | 文本选区自动触发                                  |
| `trigger_on_context_menu`  | `bool`                  | `True`       | 接管宿主右键与键盘菜单键                          |
| `close_on_select`          | `bool`                  | `True`       | 激活叶子项后关闭                                  |
| `close_on_scroll`          | `bool`                  | `True`       | 宿主滚动时关闭会话                                |
| `submenu_side`             | `str`                   | `"right"`    | 首选子菜单方向                                    |
| `selection_mode`           | `str`                   | `"none"`     | `none` / `single` / `multiple`                    |
| `selected_keys`            | `Iterable[str] \| None` | `None`       | 受控勾选集合                                      |
| `default_selected_keys`    | `Iterable[str] \| None` | `None`       | 初始勾选集合                                      |
| `disabled_keys`            | `Iterable[str] \| None` | `None`       | 禁用项 key 集合                                   |
| `disallow_empty_selection` | `bool`                  | `False`      | 不允许从有勾选变为空                              |
| `hide_selected_icon`       | `bool`                  | `False`      | 隐藏勾选图标                                      |
| `shortcut_labels`          | `bool`                  | `False`      | 数组快捷键按文字名渲染                            |
| `variant`                  | `str`                   | `"solid"`    | `solid` / `bordered` / `flat` / `faded` / `light` |
| `color`                    | `str`                   | `"default"`  | 六档语义色                                        |
| `size`                     | `str`                   | `"md"`       | `sm` / `md` / `lg`                                |
| `radius`                   | `str`                   | `"md"`       | `none` / `sm` / `md` / `lg` / `full`              |
| `shadow`                   | `str`                   | `"md"`       | 外框阴影档位                                      |
| `min_width`                | `int \| None`           | `None`       | 菜单主体最小宽度                                  |
| `max_width`                | `int \| None`           | `None`       | 菜单主体最大宽度                                  |
| `overflow`                 | `str`                   | `"scroll"`   | `scroll` / `truncate`                             |
| `max_height`               | `int \| None`           | `None`       | 每层菜单最大高度                                  |
| `is_disabled`              | `bool`                  | `False`      | 禁用整串菜单                                      |
| `disable_animation`        | `bool`                  | `False`      | 关闭进出场动画                                    |
| `theme`                    | `str`                   | `"auto"`     | `auto` / `light` / `dark`                         |
| `parent`                   | `QObject \| None`       | `None`       | Qt 父对象                                         |

除 `target` / `items` 外均为仅关键字参数。

### ContextMenuItem 与 ContextMenuSection

`ContextMenuItem` 常用字段：`title` / `key` / `icon` / `icon_only` / `start_widget` / `content` / `end_widget` / `shortcut` / `description` / `preview` / `is_disabled` / `show_divider` / `color` / `close_on_select` / `children`。`ContextMenuSection` 字段：`title` / `show_divider`。

### 公共方法

| 方法                                                                                                                                                                                                           | 所属类               | 说明                   |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------- | ---------------------- |
| `popup(global_pos, source)` / `popup_near(global_rect, ...)` / `popup_tray(global_rect)` / `close()` / `is_open()`                                                                                             | `ContextMenu`        | 弹出与会话控制         |
| `attach(widget)` / `menu()` / `source_widget()`                                                                                                                                                                | `ContextMenu`        | 挂接、根视图与来源控件 |
| `items()` / `set_items(items)` / `add_item(...)` / `add_section(...)` / `item_by_key(key)` / `has_items()`                                                                                                     | `ContextMenu`        | 菜单树读写             |
| `selected_keys()` / `set_selected_keys(keys)` / `selected_key()` / `set_selected_key(key)` / `set_selection_mode(mode)` / `set_disabled_keys(keys)`                                                            | `ContextMenu`        | 勾选状态               |
| `set_variant()` / `set_color()` / `set_size()` / `set_radius()` / `set_shadow()` / `set_theme()`                                                                                                               | `ContextMenu`        | 外观档位               |
| `set_min_width()` / `set_max_width()` / `max_width()` / `set_max_height()` / `set_overflow()` / `overflow()`                                                                                                   | `ContextMenu`        | 尺寸与溢出             |
| `set_close_on_select()` / `set_close_on_scroll()` / `close_on_scroll()` / `set_submenu_side()` / `submenu_side()` / `set_shortcut_labels()` / `shortcut_labels()`                                              | `ContextMenu`        | 行为策略               |
| `set_trigger_on_selection()` / `set_trigger_on_context_menu()` / `set_is_disabled()` / `is_disabled()`                                                                                                         | `ContextMenu`        | 触发与禁用             |
| `key()` / `children()` / `set_icon()` / `set_start_widget()` / `set_content()` / `set_end_widget()` / `set_shortcut()` / `set_is_disabled()` / `set_submenu_side()` / `set_highlighted()` / `apply_style(...)` | `ContextMenuItem`    | 菜单项配置             |
| `items()` / `add_item(...)` / `title()`                                                                                                                                                                        | `ContextMenuSection` | 分组内容与标题         |
| `attach(widget)` / `detach(widget)` / `popup(...)` / `release(...)` / `dispose()` / `hover(item)` / `open_child(item, keyboard)` / `close_last()` / `relayout()` / `reset_views()`                             | `MenuChain`          | 菜单链生命周期         |
| `set_entries(entries)` / `set_focus_item(item, ...)` / `move_focus(delta)` / `enabled_items()` / `content_size()`                                                                                              | `MenuView`           | 视图与导航             |
| `set_passive(passive)` / `set_topmost(topmost)` / `present()` / `dismiss(instant)` / `measured_size(owner, area)`                                                                                              | `MenuWindow`         | 窗口层显示控制         |
| `build(items)` / `populate(menu, entries, checkable)`                                                                                                                                                          | `NativeMenuBuilder`  | 原生菜单构建           |

### 信号

| 信号                        | 载荷     | 触发时机                   |
| --------------------------- | -------- | -------------------------- |
| `action`                    | `str`    | 激活可用叶子项时发键       |
| `selection_changed`         | `object` | 用户请求修改勾选时发候选值 |
| `about_to_show`             | `QPoint` | 弹出前发全局坐标           |
| `opened` / `closed`         | —        | 整串菜单会话开始 / 结束    |
| `model_changed`             | —        | 菜单树变化                 |
| `root_navigation_requested` | `int`    | 请求回到根层导航           |
| `activated`                 | `str`    | 菜单项级激活               |
| `hovered`                   | `object` | 菜单项悬停                 |
| `changed`                   | —        | 菜单项状态变化             |

### 可选值

| 档位表                  | 取值                                                                   |
| ----------------------- | ---------------------------------------------------------------------- |
| `VALID_VARIANTS`        | `solid` / `bordered` / `flat` / `faded` / `light`                      |
| `VALID_COLORS`          | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `VALID_SIZES`           | `sm` / `md` / `lg`                                                     |
| `VALID_RADII`           | `none` / `sm` / `md` / `lg` / `full`                                   |
| `VALID_SELECTION_MODES` | `none` / `single` / `multiple`                                         |
| `VALID_OVERFLOWS`       | `scroll` / `truncate`                                                  |
| `orientation`           | `vertical` / `horizontal`                                              |

## 运行示例

- [`examples/context_menu/demo.py`](../../examples/context_menu/demo.py)：外观、选择、滚动、手动弹出、横排工具条与键盘交互。
- [`examples/context_menu/demo_text.py`](../../examples/context_menu/demo_text.py)：文本编辑区的自定义菜单与默认菜单挂接切换。
