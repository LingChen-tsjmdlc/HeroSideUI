# Tree —— 树

`Tree` 展示带独立展开、选中与勾选状态的多层节点，支持受控/非受控状态、级联勾选、键盘导航、内置右键菜单、虚拟滚动与动态增删改，节点由 `TreeItem` 或嵌套字典描述。

## 本页内容

- [Tree —— 树](#tree--树)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [节点数据](#节点数据)
    - [增删改节点](#增删改节点)
    - [选择模式与受控状态](#选择模式与受控状态)
    - [展开状态](#展开状态)
    - [勾选状态](#勾选状态)
    - [内置右键菜单](#内置右键菜单)
    - [行外观](#行外观)
    - [空态与高度](#空态与高度)
    - [滚动与动画](#滚动与动画)
    - [定位与焦点](#定位与焦点)
    - [禁用与主题](#禁用与主题)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [TreeItem 字段](#treeitem-字段)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import Tree, TreeItem
```

`Tree` 是树容器；`TreeItem` 是与行控件生命周期独立的节点数据，字段为 `title`、`key`、`children`、`description`、`icon`、`data`、`is_disabled`、`is_selectable`、`start_content`、`end_content`、`is_branch`、`empty_item`。

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Tree, TreeItem

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

ITEMS = [
    TreeItem("项目", "project", children=[
        TreeItem("main.py", "main.py", icon="heroicons--document-solid"),
        TreeItem("settings.py", "settings.py"),
    ]),
    TreeItem("附录", "appendix", is_selectable=False),
]

tree = Tree(ITEMS, selection_mode="multiple", default_expanded_keys={"project"},
            default_selected_keys={"main.py"})
tree.selection_changed.connect(lambda keys: print("选中：", keys))
layout.addWidget(tree)

window.show()
sys.exit(app.exec())
```

以下示例沿用这里创建的 `app`、`window`、`layout`、`tree` 与 `ITEMS`。

## 用法

### 节点数据

`items` 默认 `()`，接收 `TreeItem` 或嵌套字典组成的根节点序列；字典用同名键描述节点。节点 `key` 需整棵树内唯一且稳定非空，`children` 可继续嵌套字典或 `TreeItem`；`is_branch=True` 让没有子节点的条目仍保留可展开状态，`empty_item` 是空分支展开时显示的文字或控件工厂。`set_items()` 校验并替换整棵树且按稳定键保留状态，`items()` / `item_by_key()` 读取节点。

```python
from PySide6.QtWidgets import QLabel

mixed = [
    {
        "key": "chapter", "title": "第一章",
        "children": [{"key": "scope", "title": "范围"}],
    },
    TreeItem("附录", "appendix", description="补充材料", data={"page": 12},
             is_disabled=False, is_selectable=False,
             start_content=lambda: QLabel("A"),
             end_content=lambda: QLabel("B"),
             is_branch=True, empty_item="暂无内容"),
]

t = Tree(mixed)
print(t.items(), t.item_by_key("appendix"))
t.set_items(ITEMS)
```

### 增删改节点

`add_item()` 在根或指定 `parent_key` 下按 `index` 插入节点；`update_item()` 按稳定键更新节点字段或子树；`remove_item()` 删除节点与后代并返回删除前的数据快照。

```python
tree.add_item(TreeItem("new.py", "new.py", data="project/new.py"),
              parent_key="project")
tree.add_item(TreeItem("README", "readme"), index=0)
tree.update_item("readme", title="README.md", description="项目说明")
snapshot = tree.remove_item("new.py")
print(snapshot)
```

### 选择模式与受控状态

`selection_mode` 默认 `"single"`，取 `none` / `single` / `multiple`；`selection_behavior` 默认 `"replace"`，取 `replace` / `toggle` 决定多选点击行为；`selected_keys` 非 `None` 时进入受控模式，`default_selected_keys` 是非受控模式的初始选中集合；`disallow_empty_selection` 默认 `False`，禁止清除最后一项选中。受控模式下用户交互只发 `selection_changed`，需自行调用 `set_selected_keys()` 回写。

```python
for mode in ("none", "single", "multiple"):
    for behavior in ("replace", "toggle"):
        t = Tree(ITEMS, selection_mode=mode, selection_behavior=behavior,
                 default_selected_keys={"main.py"}, disallow_empty_selection=True)

controlled = Tree(ITEMS, selection_mode="multiple", selected_keys={"main.py"})
controlled.selection_changed.connect(controlled.set_selected_keys)
print(controlled.selected_keys())
controlled.set_selected_keys({"settings.py"})
```

### 展开状态

`expanded_keys` 非 `None` 时进入受控展开，`default_expanded_keys` 是非受控的初始展开集合；`expand_all()` / `collapse_all()` 批量切换，`set_item_expanded()` 设置单个分支，`set_expanded_keys()` 直接设置集合（可用 `animate` 控制动画），`expanded_keys()` 读取。受控模式下把 `expanded_changed` 接回 setter 即可响应用户操作。

```python
for keys in ((), {"project"}, {"project", "appendix"}):
    t = Tree(ITEMS, default_expanded_keys=keys)

controlled = Tree(ITEMS, expanded_keys={"project"})
controlled.expanded_changed.connect(controlled.set_expanded_keys)
print(controlled.expanded_keys())
tree.expand_all()
tree.set_item_expanded("project", True)
tree.set_expanded_keys({"project"}, animate=False)
tree.collapse_all()
```

### 勾选状态

`show_checkboxes` 默认 `False` 显示每行复选框；`check_behavior` 默认 `"independent"`，取 `independent` / `cascade`（级联到后代并计算半选）；`checked_keys` 与 `default_checked_keys` 分别对应受控与非受控初始勾选集合。`checked_keys()` / `indeterminate_keys()` 读取完整勾选与半选集合，`checked_changed` 在受控模式下接回 `set_checked_keys()`。

```python
for behavior in ("independent", "cascade"):
    t = Tree(ITEMS, show_checkboxes=True, check_behavior=behavior,
             default_checked_keys={"settings.py"}, default_expanded_keys={"project"})

controlled = Tree(ITEMS, show_checkboxes=True, checked_keys=set())
controlled.checked_changed.connect(controlled.set_checked_keys)
print(controlled.checked_keys(), controlled.indeterminate_keys())
```

### 内置右键菜单

`context_menu` 默认 `True` 启用内置节点右键菜单；`context_menu_actions` 默认 `None`（全部），可从 `expand` / `collapse` / `check` 中挑选，全树的「展开全部」「折叠全部」始终保留。运行期用 `set_context_menu_enabled()` / `set_context_menu_actions()` 修改；关闭内置菜单后 `context_menu_requested` 仍可用于自定义菜单。

```python
for enabled in (False, True):
    for actions in (None, ("expand", "collapse"), ("check",)):
        t = Tree(ITEMS, context_menu=enabled, context_menu_actions=actions)

tree.set_context_menu_actions(("expand", "collapse", "check"))
tree.set_context_menu_enabled(False)
tree.context_menu_requested.connect(lambda key, pos: print("菜单：", key, pos))
tree.set_context_menu_enabled(True)
```

### 行外观

`variant` 默认 `"faded"`，`color` 默认 `"default"`，`size` 默认 `"md"`，`radius` 默认 `None`（跟随尺寸），`indent` 默认 `18` 为每层缩进像素数，`hide_selected_icon` 默认 `True` 隐藏行尾选中标记；档位沿用 `Listbox`。运行期用 `set_appearance(**options)` 批量更新，只覆盖传入的选项。

```python
for v in ("solid", "shadow", "bordered", "flat", "faded", "light"):
    t = Tree(ITEMS, variant=v)
for c in ("default", "primary", "secondary", "success", "warning", "danger"):
    t = Tree(ITEMS, color=c)
for s in ("sm", "md", "lg"):
    t = Tree(ITEMS, size=s)
for r in (None, "none", "sm", "md", "lg", "full"):
    t = Tree(ITEMS, radius=r)

tree.set_appearance(variant="bordered", color="primary", size="lg",
                    radius="md", indent=24, hide_selected_icon=False)
```

### 空态与高度

`empty_content` 默认 `"暂无节点"`，空树时显示的文案；`max_height` 默认 `None`，为 `None` 时沿垂直方向撑满布局分配的空间，给正整数时限制整棵树的最大高度。

```python
for text in ("暂无节点", "这个目录还没有文件"):
    t = Tree([], empty_content=text)

for h in (None, 200, 400):
    t = Tree(ITEMS, max_height=h)
```

### 滚动与动画

`hide_scrollbar` 默认 `False`，隐藏滚动条并释放其预留空间；`show_scroll_shadow` 默认 `False`，在可滚动边缘显示渐变阴影；`disable_animation` 默认 `False`，关闭行、勾选、分支与定位动画。运行期用 `set_show_scroll_shadow()` 与 `set_appearance(disable_animation=...)` 修改。

```python
for bar, shadow, no_anim in ((False, False, False), (True, True, False), (True, False, True)):
    t = Tree(ITEMS, hide_scrollbar=bar, show_scroll_shadow=shadow,
             disable_animation=no_anim, max_height=300)

tree.set_show_scroll_shadow(True)
tree.set_appearance(disable_animation=True)
tree.set_appearance(disable_animation=False)
```

### 定位与焦点

`reveal_item()` 展开目标的所有祖先并滚动到该行，`locate_item()` 展开整棵树后滚动并聚焦目标行，`scroll_to_item()` 只滚动当前路径可见的节点，`focus_item()` 聚焦节点并按需展开祖先；四者都返回是否成功，且可用 `animate` 控制动画。`visible_keys()` 返回当前展开路径上的键顺序，`focused_key()` 返回树内焦点所在节点。

```python
for method in ("reveal_item", "locate_item", "scroll_to_item", "focus_item"):
    print(method, getattr(tree, method)("settings.py", animate=False))
print(tree.visible_keys(), tree.focused_key())
```

### 禁用与主题

`is_disabled` 默认 `False`，停用整棵树的用户交互；`theme` 默认 `"auto"`，取 `auto` / `light` / `dark`，运行期用 `set_theme()` 切换。

```python
for flag in (False, True):
    t = Tree(ITEMS, is_disabled=flag)
for t in ("auto", "light", "dark"):
    widget = Tree(ITEMS, theme=t)

tree.set_theme("dark")
tree.set_theme("auto")
```

### 运行期更新

数据、三套状态、外观、菜单、滚动渐变与主题都有对应运行期入口；受控状态由信号回写，非受控状态可直接调用 setter。

```python
tree.set_items(ITEMS)
tree.set_selected_keys({"main.py"})
tree.set_expanded_keys({"project"}, animate=False)
tree.set_checked_keys(set())
tree.set_appearance(variant="faded", color="default", size="md",
                    radius=None, indent=18, hide_selected_icon=True)
tree.set_show_scroll_shadow(False)
tree.set_context_menu_actions(None)
tree.set_context_menu_enabled(True)
tree.set_theme("auto")
```

## 状态、键盘与焦点

- 方向键在可聚焦节点间导航，`Home` / `End` 跳到首尾，`Shift` 连选，`Ctrl`/`Cmd+A` 在多选模式下全选。
- 左右键展开或收起分支、进出父节点；回车、空格分别用于激活与切换勾选；双击父节点切换展开，双击叶子发出 `action`。
- 可打印字符触发逐字定位；`Menu` 键或 `Shift+F10` 打开节点菜单，`contextMenuEvent()` 把鼠标与键盘菜单请求统一路由。
- 最近获得焦点的行成为整棵树的 `Tab` 入口；`focus_item()` 可按需先展开祖先再聚焦。
- `selection_changed` / `expanded_changed` / `checked_changed` 携带用户请求的新集合，`action` 携带被激活的叶子键，`context_menu_requested` 携带节点键与全局坐标。

## 行为与边界

- `selection_mode`、`selection_behavior`、`check_behavior`、`theme`、`variant`、`color`、`size`、`radius` 非法值抛 `ValueError`；`indent` 必须是非负整数，`max_height` 必须是正整数或 `None`；节点或内容工厂不合法抛 `TypeError`，树结构不合法抛 `ValueError`。
- `selected_keys` / `expanded_keys` / `checked_keys` 非 `None` 即为受控：用户交互只发信号，不改内部状态，需要把信号接回对应 setter。
- `set_items()` 按稳定键保留选中、展开与勾选状态；`remove_item()` 会一并删除后代并返回删除前的快照。
- `check_behavior="cascade"` 会把勾选级联到后代并计算半选集合，`indeterminate_keys()` 返回这些半选键；禁用分支与重复节点会被跳过。
- `context_menu_actions` 只允许 `expand` / `collapse` / `check`，未知键抛 `ValueError`；关闭内置菜单不影响 `context_menu_requested`。
- `set_appearance()` 未知选项抛 `ValueError`，切换尺寸时会先结束进行中的虚拟滚动过渡；切换 `disable_animation` 会重建默认右键菜单。
- 行数较多时启用虚拟滚动，只创建可视区行并在滚动时复用；调用定位类方法会自动展开必要的祖先。
- `theme="auto"` 时向 `ThemeProvider` 注册并同步滚动区、空态文案、内置菜单与已创建行的主题。

## API

### 构造参数

| 参数                       | 类型                         | 默认值          | 说明                              |
| -------------------------- | ---------------------------- | --------------- | --------------------------------- |
| `items`                    | `Iterable[TreeItem \| dict]` | `()`            | 根节点序列，唯一位置参数          |
| `selection_mode`           | `str`                        | `"single"`      | `none` / `single` / `multiple`    |
| `selection_behavior`       | `str`                        | `"replace"`     | 多选点击行为 `replace` / `toggle` |
| `selected_keys`            | `Iterable[str] \| None`      | `None`          | 受控选中集合，`None` 为非受控     |
| `default_selected_keys`    | `Iterable[str]`              | `()`            | 非受控初始选中集合                |
| `expanded_keys`            | `Iterable[str] \| None`      | `None`          | 受控展开集合                      |
| `default_expanded_keys`    | `Iterable[str]`              | `()`            | 非受控初始展开集合                |
| `checked_keys`             | `Iterable[str] \| None`      | `None`          | 受控勾选集合                      |
| `default_checked_keys`     | `Iterable[str]`              | `()`            | 非受控初始勾选集合                |
| `disallow_empty_selection` | `bool`                       | `False`         | 禁止清除最后一项选中              |
| `show_checkboxes`          | `bool`                       | `False`         | 是否显示每行复选框                |
| `check_behavior`           | `str`                        | `"independent"` | `independent` / `cascade`         |
| `context_menu`             | `bool`                       | `True`          | 是否启用内置右键菜单              |
| `context_menu_actions`     | `Iterable[str] \| None`      | `None`          | 菜单节点动作，`None` 为全部       |
| `variant`                  | `str`                        | `"faded"`       | 行变体                            |
| `color`                    | `str`                        | `"default"`     | 行与复选框语义色                  |
| `size`                     | `str`                        | `"md"`          | 尺寸档位                          |
| `radius`                   | `str \| None`                | `None`          | 圆角档位，缺省跟随尺寸            |
| `indent`                   | `int`                        | `18`            | 每层缩进像素数                    |
| `max_height`               | `int \| None`                | `None`          | 整棵树最大高度                    |
| `empty_content`            | `str`                        | `"暂无节点"`    | 空树文案                          |
| `hide_selected_icon`       | `bool`                       | `True`          | 是否隐藏行尾选中标记              |
| `hide_scrollbar`           | `bool`                       | `False`         | 是否隐藏滚动条                    |
| `show_scroll_shadow`       | `bool`                       | `False`         | 是否显示滚动边缘渐变              |
| `disable_animation`        | `bool`                       | `False`         | 是否关闭动画                      |
| `is_disabled`              | `bool`                       | `False`         | 是否停用整棵树                    |
| `theme`                    | `str`                        | `"auto"`        | `auto` / `light` / `dark`         |
| `parent`                   | `QWidget \| None`            | `None`          | Qt 父控件                         |

除 `items` 外均为仅关键字参数。

### TreeItem 字段

| 字段            | 类型                                   | 默认值  | 说明                         |
| --------------- | -------------------------------------- | ------- | ---------------------------- |
| `title`         | `str`                                  | 必填    | 行标题                       |
| `key`           | `str`                                  | 必填    | 整棵树内唯一且稳定的非空标识 |
| `children`      | `Iterable[TreeItem \| dict]`           | `()`    | 子节点序列                   |
| `description`   | `str`                                  | `""`    | 标题下方的说明               |
| `icon`          | `str \| None`                          | `None`  | HeroSideUI 图标名            |
| `data`          | `object`                               | `None`  | 随节点保存的应用数据         |
| `is_disabled`   | `bool`                                 | `False` | 禁用节点自身的用户操作       |
| `is_selectable` | `bool`                                 | `True`  | 是否允许选择                 |
| `start_content` | `Callable[[], QWidget] \| None`        | `None`  | 前置控件工厂                 |
| `end_content`   | `Callable[[], QWidget] \| None`        | `None`  | 后置控件工厂                 |
| `is_branch`     | `bool`                                 | `False` | 无子节点时仍保留可展开状态   |
| `empty_item`    | `str \| Callable[[], QWidget] \| None` | `None`  | 空分支展开时的文字或控件工厂 |

### 公共方法

| 方法                                                                                                                                       | 所属类          | 说明                               |
| ------------------------------------------------------------------------------------------------------------------------------------------ | --------------- | ---------------------------------- |
| `items()` / `item_by_key(key)` / `set_items(items)`                                                                                        | `Tree`          | 节点读取、查找与整树替换           |
| `add_item(item, *, parent_key, index)` / `update_item(key, **changes)` / `remove_item(key)`                                                | `Tree`          | 节点增删改                         |
| `selected_keys()` / `expanded_keys()` / `checked_keys()` / `indeterminate_keys()`                                                          | `Tree`          | 三套状态与半选集合读取             |
| `set_selected_keys(keys)` / `set_expanded_keys(keys, *, animate)` / `set_checked_keys(keys)`                                               | `Tree`          | 状态直接设置，无信号反馈           |
| `expand_all(*, animate)` / `collapse_all(*, animate)` / `set_item_expanded(key, expanded)`                                                 | `Tree`          | 分支展开控制                       |
| `reveal_item(key, *, animate)` / `locate_item(key, *, animate)` / `scroll_to_item(key, *, animate)` / `focus_item(key, *, reveal)`         | `Tree`          | 定位、滚动与聚焦                   |
| `visible_keys()` / `focused_key()`                                                                                                         | `Tree`          | 当前可导航键顺序与树内焦点         |
| `set_appearance(**options)` / `set_theme(theme)` / `set_show_scroll_shadow(visible)`                                                       | `Tree`          | 外观、主题与滚动渐变               |
| `set_context_menu_enabled(enabled)` / `set_context_menu_actions(actions)`                                                                  | `Tree`          | 内置菜单开关与动作                 |
| `sizeHint()` / `changeEvent(event)` / `contextMenuEvent(event)`                                                                            | `Tree`          | 尺寸、布局方向与菜单事件           |
| `items()` / `visible(expanded)` / `ancestors(key)` / `check_targets(keys)` / `check_state(...)`                                            | `TreeModel`     | 树模型结构与勾选计算               |
| `nextCheckState()`                                                                                                                         | `_TreeCheckbox` | 等树处理点击信号，避免受控时先切换 |
| `sizeHint()` / `refresh_style()` / `sync_state(...)` / `keyPressEvent(event)` / `mouseDoubleClickEvent(event)` / `contextMenuEvent(event)` | `TreeRow`       | 行样式、键盘与鼠标交互             |
| `refresh_spacing()` / `ensure_children()` / `set_expanded(expanded, animate)` / `finish_transition()`                                      | `TreeBranch`    | 分支布局与展开动画                 |
| `eventFilter(obj, event)`                                                                                                                  | `TreeVirtual`   | 视口尺寸变化时同步行数             |

### 信号

| 信号                     | 载荷            | 触发时机                                     |
| ------------------------ | --------------- | -------------------------------------------- |
| `selection_changed`      | `set`           | 用户请求新的选中键集合时                     |
| `expanded_changed`       | `set`           | 用户请求新的展开键集合时                     |
| `checked_changed`        | `set`           | 用户请求新的完整勾选键集合时                 |
| `action`                 | `str`           | 双击或回车激活叶子节点时，载荷为节点键       |
| `context_menu_requested` | `str`, `QPoint` | 节点上请求右键菜单时，载荷为节点键与全局坐标 |

### 可选值

| 档位表                 | 取值                                                                   |
| ---------------------- | ---------------------------------------------------------------------- |
| `selection_mode`       | `none` / `single` / `multiple`                                         |
| `selection_behavior`   | `replace` / `toggle`                                                   |
| `check_behavior`       | `independent` / `cascade`                                              |
| `context_menu_actions` | `expand` / `collapse` / `check` / `None`                               |
| `variant`              | `solid` / `shadow` / `bordered` / `flat` / `faded` / `light`           |
| `color`                | `default` / `primary` / `secondary` / `success` / `warning` / `danger` |
| `size`                 | `sm` / `md` / `lg`                                                     |
| `radius`               | `none` / `sm` / `md` / `lg` / `full` / `None`                          |
| `theme`                | `auto` / `light` / `dark`                                              |

## 运行示例

- [`examples/tree/demo.py`](../../examples/tree/demo.py)：文件树、受控大纲、独立与级联勾选、外观切换、内置/自定义菜单、节点增删改与定位。
