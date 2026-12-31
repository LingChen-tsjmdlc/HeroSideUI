# Table —— 表格

`Table` 用网格布局与独立自绘单元格渲染数据，外壳复用 `Card`；支持语义色、圆角阴影、单选多选、排序、吸顶表头、虚拟化滚动与自定义单元格。

## 本页内容

- [Table —— 表格](#table--表格)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [列定义与行数据](#列定义与行数据)
    - [颜色](#颜色)
    - [尺寸](#尺寸)
    - [圆角与阴影](#圆角与阴影)
    - [列宽布局](#列宽布局)
    - [选择模式与选中项](#选择模式与选中项)
    - [行外观](#行外观)
    - [外壳与宽度](#外壳与宽度)
    - [空状态](#空状态)
    - [顶部与底部内容](#顶部与底部内容)
    - [滚动吸顶与虚拟化](#滚动吸顶与虚拟化)
    - [排序](#排序)
    - [动画与主题](#动画与主题)
    - [信号与运行期更新](#信号与运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import Table
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication
from hero_side_ui import HeroSideUIProvider, Table

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

COLUMNS = [
    {"key": "name", "label": "NAME"},
    {"key": "role", "label": "ROLE"},
    {"key": "status", "label": "STATUS"},
]
ROWS = [
    {"key": "1", "name": "Tony Reichert", "role": "CEO", "status": "Active"},
    {"key": "2", "name": "Zoey Lang", "role": "Tech Lead", "status": "Paused"},
    {"key": "3", "name": "Jane Fisher", "role": "Sr. Developer", "status": "Active"},
]

table = Table(selection_mode="multiple")
table.set_columns(COLUMNS)
table.set_rows(ROWS)
table.selection_changed.connect(lambda keys: print("选中：", keys))
table.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app`、`table`、`COLUMNS` 与 `ROWS`。

## 用法

### 列定义与行数据

列由 `set_columns()` 定义，每个字典可用 `key`、`label`、`align`、`allows_sorting`、`width`；行由 `set_rows()` 批量设置（每行需含 `key`，可选 `_disabled`），也可 `add_row()` 追加（单元格值可为 `dict` 或按列顺序的 `list`）。`set_render_cell()` 接收 `fn(row_key, col_key, value)` 回调，返回字符串或控件自定义单元格；`columns()` / `rows()` 读取当前定义与行顺序，`clear()` 清空。

```python
from PySide6.QtWidgets import QLabel
from hero_side_ui import Chip

columns = [
    {"key": "name", "label": "NAME", "allows_sorting": True},
    {"key": "role", "label": "ROLE", "align": "start"},
    {"key": "status", "label": "STATUS", "align": "center", "width": 120},
]

def render_cell(row_key, col_key, value):
    if col_key == "status":
        return Chip(str(value), color="success", variant="flat", size="sm")
    return value

t = Table()
t.set_columns(columns)
t.set_render_cell(render_cell)
t.add_row("1", {"name": "Tony", "role": "CEO", "status": "Active"})
t.add_row("2", ["Zoey", "Tech Lead", "Paused"], is_disabled=True)
print(t.columns(), t.rows())
t.set_rows(ROWS)
t.set_render_cell(None)
t.clear()
```

### 颜色

`color` 默认 `"default"`，取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`，决定选中行条与勾选框配色；运行期用 `set_color()` 切换。

```python
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    t = Table(color=c, selection_mode="multiple")
    t.set_columns(COLUMNS)
    t.set_rows(ROWS)
    t.set_selected_keys({"1"})

table.set_color("primary")
```

### 尺寸

`size` 默认 `"md"`，取 `sm` / `md` / `lg`，影响单元格字号、内边距与行高；运行期用 `set_size()` 切换并触发表格重建。

```python
for s in ("sm", "md", "lg"):
    t = Table(size=s)
    t.set_columns(COLUMNS)
    t.set_rows(ROWS)

table.set_size("lg")
table.set_size("md")
```

### 圆角与阴影

`radius` 默认 `"lg"`，取 `none` / `sm` / `md` / `lg` / `full`，影响表头与选中、悬停行条的圆角；`shadow` 默认 `"sm"`，取 `none` / `sm` / `md` / `lg`，作用于外壳。运行期用 `set_radius()` / `set_shadow()` 切换。

```python
for r in ("none", "sm", "md", "lg", "full"):
    t = Table(radius=r)
    t.set_columns(COLUMNS)
    t.set_rows(ROWS)

for s in ("none", "sm", "md", "lg"):
    t = Table(shadow=s)
    t.set_columns(COLUMNS)
    t.set_rows(ROWS)

table.set_radius("full")
table.set_shadow("lg")
```

### 列宽布局

`layout` 默认 `"auto"`，取 `auto` / `fixed`：`auto` 按内容分配列宽，`fixed` 按列定义中的 `width` 分配等宽列。非法值回退 `auto`。

```python
for mode in ("auto", "fixed"):
    t = Table(layout=mode)
    t.set_columns([
        {"key": "name", "label": "NAME", "width": 200},
        {"key": "role", "label": "ROLE", "width": 160},
    ])
    t.set_rows(ROWS)
```

### 选择模式与选中项

`selection_mode` 默认 `"none"`，取 `none` / `single` / `multiple`；`selected_keys` 与 `disabled_keys` 分别给出初始选中与禁用行 key 集合，`disallow_empty_selection` 默认 `False`，禁止清空最后一项选中。运行期用 `set_selection_mode()`、`set_selected_keys()`、`set_disabled_keys()`、`selected_keys()`、`selection_mode()`、`disabled_keys()` 与 `set_disallow_empty_selection()` 操作。

```python
for mode in ("none", "single", "multiple"):
    for flag in (False, True):
        t = Table(
            selection_mode=mode,
            selected_keys={"1", "3"},
            disabled_keys={"2"},
            disallow_empty_selection=flag,
        )
        t.set_columns(COLUMNS)
        t.set_rows(ROWS)
        print(t.selection_mode(), t.selected_keys(), t.disabled_keys())

table.set_selection_mode("single")
table.set_disabled_keys({"2", "3"})
table.set_selected_keys({"1"})
table.set_disallow_empty_selection(True)
```

### 行外观

`is_striped` 默认 `False`，开启斑马纹；`is_compact` 默认 `False`，压缩单元格内边距；`hide_header` 默认 `False`，隐藏表头行。运行期对应 `set_is_striped()` / `set_is_compact()` / `set_hide_header()`。

```python
for striped, compact, hidden in (
    (False, False, False), (True, False, False),
    (False, True, False), (False, False, True),
):
    t = Table(is_striped=striped, is_compact=compact, hide_header=hidden)
    t.set_columns(COLUMNS)
    t.set_rows(ROWS)

table.set_is_striped(True)
table.set_is_compact(True)
table.set_hide_header(False)
```

### 外壳与宽度

`full_width` 默认 `True`，让表格撑满可用宽度；`remove_wrapper` 默认 `False`，去掉 `Card` 外壳改为无边框网格宿主。两者只在构造期决定骨架。

```python
for full, bare in ((True, False), (False, False), (True, True), (False, True)):
    t = Table(full_width=full, remove_wrapper=bare)
    t.set_columns(COLUMNS)
    t.set_rows(ROWS)
```

### 空状态

`empty_content` 默认 `None`，无数据行时显示提示文字；未给出时用默认提示。

```python
for text in (None, "暂无数据", "No users found"):
    t = Table(empty_content=text)
    t.set_columns(COLUMNS)

table.set_rows([])
table.set_rows(ROWS)
```

### 顶部与底部内容

`top_content` 与 `bottom_content` 默认 `None`，接收任意控件；`top_content_placement` 与 `bottom_content_placement` 默认 `"inside"`，取 `inside` / `outside` 决定插在外壳内部还是外部布局。运行期用 `set_top_content()` / `set_bottom_content()` 替换，传 `None` 清空。

```python
from PySide6.QtWidgets import QLabel

for where in ("inside", "outside"):
    t = Table(
        top_content_placement=where,
        bottom_content_placement=where,
        top_content=QLabel("顶部工具区"),
        bottom_content=QLabel("底部分页区"),
    )
    t.set_columns(COLUMNS)
    t.set_rows(ROWS)

table.set_top_content(QLabel("筛选"))
table.set_bottom_content(QLabel("共 3 条"))
table.set_top_content(None)
```

### 滚动吸顶与虚拟化

`max_height` 默认 `None`，给出数值后表体套入滚动容器；`is_header_sticky` 默认 `False`，滚动时把表头钉在视口顶部；`is_virtualized` 默认 `False`，只渲染可视区附近的行。三者常在大数据量场景组合使用。

```python
for height, sticky, virtual in (
    (None, False, False), (300, False, False),
    (300, True, False), (420, True, True),
):
    t = Table(max_height=height, is_header_sticky=sticky, is_virtualized=virtual)
    t.set_columns(COLUMNS)
    t.set_rows(ROWS)
```

> 注意：启用虚拟化但未给 `max_height` 时，组件会自动取一个兜底高度以建立滚动容器。

### 排序

列定义中的 `allows_sorting` 允许该列表头点击排序；点击同一列依次进入升序、降序、无排序，新列首次进入升序。`set_sort_descriptor()` 可设置初始或外部排序状态，`sort_descriptor()` 读取当前描述，`sort_changed` 信号把列与方向交给调用方自行排序。

```python
t = Table()
t.set_columns([
    {"key": "name", "label": "NAME", "allows_sorting": True},
    {"key": "role", "label": "ROLE", "allows_sorting": True},
])
t.set_rows(ROWS)

def on_sort(column, direction):
    ordered = ROWS if direction is None else sorted(
        ROWS, key=lambda r: str(r.get(column, "")), reverse=direction == "descending"
    )
    t.set_rows(ordered)

t.sort_changed.connect(on_sort)
for d in ("ascending", "descending", None):
    t.set_sort_descriptor("name", d)
    print(t.sort_descriptor())
```

### 动画与主题

`disable_animation` 默认 `False`，关闭行状态与勾选框的过渡动画；`theme` 默认 `"auto"`，取 `auto` / `light` / `dark`，`auto` 跟随全局 `ThemeProvider`。运行期用 `set_theme()` 切换。

```python
for animated in (False, True):
    for theme in ("auto", "light", "dark"):
        t = Table(disable_animation=animated, theme=theme)
        t.set_columns(COLUMNS)
        t.set_rows(ROWS)

table.set_theme("dark")
table.set_theme("auto")
```

### 信号与运行期更新

`selection_changed` 携带选中集合，`row_action` 携带被点击的行 key，`sort_changed` 携带排序列与方向；外观、选择、数据、排序与主题都有对应运行期入口。

```python
table.selection_changed.connect(lambda keys: print("选中：", keys))
table.row_action.connect(lambda key: print("行操作：", key))
table.sort_changed.connect(lambda col, direction: print("排序：", col, direction))

table.set_color("success")
table.set_size("sm")
table.set_radius("md")
table.set_shadow("sm")
table.set_is_striped(False)
table.set_is_compact(False)
table.set_hide_header(False)
table.set_disallow_empty_selection(False)
table.set_selection_mode("multiple")
table.set_selected_keys({"1"})
table.set_disabled_keys(set())
table.set_theme("auto")
table.set_columns(COLUMNS)
table.set_rows(ROWS)
```

## 状态、键盘与焦点

- 单元格自绘并在鼠标进入、离开时上报所属行的悬停态，左键在格内释放时上报行点击。
- 行状态由悬停、选中、奇偶行、禁用与斑马纹共同决定，按 `disable_animation` 决定是否使用过渡；`apply_style` 把父表格的样式维度下发到每个单元格。
- `multiple` 模式的表头带全选勾选框，按全选、部分选中、未选中三态显示；`disallow_empty_selection` 下取消最后一项改为发出 `row_action`。
- 表头点击触发三状态排序循环，组件只发出 `sort_changed` 并同步箭头状态，不自行重排数据。

## 行为与边界

- 构造期 `color` / `size` / `radius` / `shadow` / `layout` / `selection_mode` 非法值分别回退到各自默认档位；`set_theme()` 只接受 `auto` / `light` / `dark`，其它值直接返回。
- `set_color()` / `set_size()` / `set_radius()` / `set_shadow()` 传入非法档位直接返回，不抛异常；`set_selection_mode()` 非法或同名模式也直接返回。
- `set_columns()` 与当前列定义一致时跳过重建；`set_rows()` 只保留落在新行集合内的选中项，`clear()` 同时清空选中与悬停态。
- `add_row()` 遇到已有 key 直接返回；单元格值为 `list` 时按列顺序映射，长度不匹配静默截断；`str` 包成 `Text`，`QWidget` 直接放入，`None` 为空。
- `set_selected_keys()` 在 `none` 模式直接返回，过滤不存在与禁用的行，`single` 模式只保留一项；`set_disabled_keys()` 与行内联 `_disabled` 合并成禁用集合。
- `radius="full"` 时行条与表头为全圆角，外壳 `Card` 退回 `lg`；`remove_wrapper=True` 时不再绘制外壳阴影。
- `set_sort_descriptor()` 的 `direction` 非 `ascending` / `descending` 时把排序列与方向一并清空；`align` 非法值回退 `start`。
- `top_content_placement` / `bottom_content_placement` 非法值回退 `inside`；替换内容时旧控件会被安全删除。
- `theme="auto"` 时向 `ThemeProvider` 注册并响应全局亮暗广播；字体由 `FontProvider` 注册，全局字体变化后重测量行高并更新虚拟滚动范围。

## API

### 构造参数

| 参数                       | 类型                    | 默认值      | 说明                      |
| -------------------------- | ----------------------- | ----------- | ------------------------- |
| `color`                    | `str`                   | `"default"` | 语义色                    |
| `size`                     | `str`                   | `"md"`      | 尺寸档位                  |
| `radius`                   | `str`                   | `"lg"`      | 圆角档位                  |
| `shadow`                   | `str`                   | `"sm"`      | 外壳阴影档位              |
| `layout`                   | `str`                   | `"auto"`    | 列宽布局模式              |
| `selection_mode`           | `str`                   | `"none"`    | 选择模式                  |
| `selected_keys`            | `Iterable[str] \| None` | `None`      | 初始选中行 key 集合       |
| `disabled_keys`            | `Iterable[str] \| None` | `None`      | 初始禁用行 key 集合       |
| `disallow_empty_selection` | `bool`                  | `False`     | 是否禁止清空选中项        |
| `is_striped`               | `bool`                  | `False`     | 是否显示斑马纹            |
| `is_compact`               | `bool`                  | `False`     | 是否紧凑模式              |
| `hide_header`              | `bool`                  | `False`     | 是否隐藏表头              |
| `full_width`               | `bool`                  | `True`      | 是否撑满可用宽度          |
| `remove_wrapper`           | `bool`                  | `False`     | 是否去掉 `Card` 外壳      |
| `empty_content`            | `str \| None`           | `None`      | 空状态提示文字            |
| `top_content`              | `QWidget \| None`       | `None`      | 顶部内容控件              |
| `bottom_content`           | `QWidget \| None`       | `None`      | 底部内容控件              |
| `top_content_placement`    | `str`                   | `"inside"`  | 顶部内容位置              |
| `bottom_content_placement` | `str`                   | `"inside"`  | 底部内容位置              |
| `max_height`               | `int \| None`           | `None`      | 表体最大高度              |
| `is_header_sticky`         | `bool`                  | `False`     | 表头是否吸顶              |
| `is_virtualized`           | `bool`                  | `False`     | 是否启用虚拟化            |
| `disable_animation`        | `bool`                  | `False`     | 是否关闭过渡动画          |
| `theme`                    | `str`                   | `"auto"`    | `auto` / `light` / `dark` |
| `parent`                   | `QWidget \| None`       | `None`      | Qt 父控件                 |

全部为仅关键字参数。

### 公共方法

| 方法                                                                                                  | 所属类               | 说明                           |
| ----------------------------------------------------------------------------------------------------- | -------------------- | ------------------------------ |
| `set_columns(columns)` / `columns()`                                                                  | `Table`              | 设置与读取列定义               |
| `set_rows(rows)` / `add_row(key, cells, is_disabled)` / `rows()` / `clear()`                          | `Table`              | 行的批量设置、追加、读取与清空 |
| `set_render_cell(fn)`                                                                                 | `Table`              | 设置自定义单元格渲染回调       |
| `set_color(c)` / `set_size(s)` / `set_radius(r)` / `set_shadow(s)`                                    | `Table`              | 外观档位切换                   |
| `set_is_striped(v)` / `set_is_compact(v)` / `set_hide_header(v)`                                      | `Table`              | 行外观与表头显隐               |
| `set_top_content(w)` / `set_bottom_content(w)`                                                        | `Table`              | 顶部与底部内容替换             |
| `set_theme(theme)`                                                                                    | `Table`              | 切换主题模式                   |
| `selected_keys()` / `set_selected_keys(keys)`                                                         | `Table`              | 选中项读取与设置               |
| `selection_mode()` / `set_selection_mode(mode)`                                                       | `Table`              | 选择模式读取与切换             |
| `disabled_keys()` / `set_disabled_keys(keys)`                                                         | `Table`              | 禁用集合读取与设置             |
| `set_disallow_empty_selection(v)`                                                                     | `Table`              | 设置是否禁止空选               |
| `sort_descriptor()` / `set_sort_descriptor(column, direction)`                                        | `Table`              | 排序状态读取与设置             |
| `set_content(content)` / `update_content(content)` / `content()`                                      | `_TableCell`         | 单元格内容设置、复用更新与读取 |
| `bind_row(...)` / `rebind_row(...)` / `apply_style(...)` / `set_position(...)` / `set_row_state(...)` | `_TableCell`         | 行绑定、样式下发与状态刷新     |
| `reset()` / `render()` / `render_window(...)`                                                         | `_RowRenderer`       | 行槽销毁、全量渲染与窗口渲染   |
| `configure(...)`                                                                                      | `_SortIcon`          | 排序箭头外观与显隐             |
| `key()` / `allows_sorting()` / `set_sort_state(...)` / `apply_style(...)`                             | `_TableColumnHeader` | 列头信息与排序状态             |
| `setGeometry(rect)`                                                                                   | `_TableGrid`         | 网格几何更新与吸顶表头定位     |

### 信号

| 信号                | 载荷               | 触发时机                                          |
| ------------------- | ------------------ | ------------------------------------------------- |
| `selection_changed` | `set`              | 选中集合变化时                                    |
| `row_action`        | `str`              | 行被点击、`none` 模式点击或必选模式取消最后一项时 |
| `sort_changed`      | `object`, `object` | 表头排序状态变化时，载荷为列 key 与方向或 `None`  |
| `sort_clicked`      | `str`              | 列头排序区域被点击时（列头内部信号）              |

### 可选值

| 档位表                                               | 取值                                                                   |
| ---------------------------------------------------- | ---------------------------------------------------------------------- |
| `color`                                              | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `size`                                               | `sm` / `md` / `lg`                                                     |
| `radius`                                             | `none` / `sm` / `md` / `lg` / `full`                                   |
| `shadow`                                             | `none` / `sm` / `md` / `lg`                                            |
| `layout`                                             | `auto` / `fixed`                                                       |
| `selection_mode`                                     | `none` / `single` / `multiple`                                         |
| 列 `align`                                           | `start` / `center` / `end`                                             |
| `top_content_placement` / `bottom_content_placement` | `inside` / `outside`                                                   |
| 排序方向                                             | `ascending` / `descending` / `None`                                    |
| `theme`                                              | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/table/demo.py`](../../examples/table/demo.py)：语义色、选择模式、排序、自定义单元格、分页与空状态。
- [`examples/table/demo_advanced.py`](../../examples/table/demo_advanced.py)：吸顶表头、最大高度滚动与外部顶部/底部内容。
- [`examples/table/demo_virtual.py`](../../examples/table/demo_virtual.py)：虚拟化大数据量滚动。
