# Tree 树形控件

`Tree` 用于文件导航、大纲和多级分类。节点按层级缩进，展开、行选择和复选框分别管理。外观沿用 Listbox，滚动使用 ScrollShadow，节点业务菜单可交给 ContextMenu。

## 快速开始

```python
from hero_side_ui import HeroSideUIProvider, Tree, TreeItem

HeroSideUIProvider.setup(app)

tree = Tree(
    [
        TreeItem("src", key="src", children=[
            TreeItem("main.py", key="main", data="src/main.py"),
            TreeItem("settings.py", key="settings", data="src/settings.py"),
        ]),
        {"key": "readme", "title": "README.md", "description": "使用说明"},
    ],
    default_expanded_keys={"src"},
    selection_mode="multiple",
    show_checkboxes=True,
    check_behavior="cascade",
    color="primary",
)
tree.selection_changed.connect(print)
```

节点的键在整棵树中唯一。同一个节点对象不能在同一棵树中出现两次。节点序列会转换成结构快照，循环引用、重复键和非法字段会在替换结构前报错。修改标题或子节点请调用 Tree 的更新方法。

## 构造参数

| 参数                                                                     | 默认值           | 说明                                                                                   |
| ------------------------------------------------------------------------ | ---------------- | -------------------------------------------------------------------------------------- |
| `items`                                                                  | 空序列           | 根节点序列，接受 `TreeItem` 和嵌套字典                                                 |
| `selection_mode`                                                         | `"single"`       | `none`、`single`、`multiple`                                                           |
| `selection_behavior`                                                     | `"replace"`      | 多选时普通点击替换选择，或用 `toggle` 逐项切换                                         |
| `selected_keys`、`expanded_keys`、`checked_keys`                         | `None`           | 各状态的受控键集合，空集合也表示受控                                                   |
| `default_selected_keys`、`default_expanded_keys`、`default_checked_keys` | 空序列           | 对应非受控状态的初始键                                                                 |
| `disallow_empty_selection`                                               | `False`          | 用户交互至少保留一项已有选择                                                           |
| `show_checkboxes`                                                        | `False`          | 显示行内复选框                                                                         |
| `check_behavior`                                                         | `"independent"`  | 独立勾选，或用 `cascade` 启用父子级联                                                  |
| `context_menu`                                                           | `True`           | 启用内置节点右键菜单                                                                   |
| `context_menu_actions`                                                   | `None`           | 显示全部可用节点动作，或传 `expand`、`collapse`、`check` 的子集                        |
| `variant`                                                                | `"faded"`        | `solid`、`shadow`、`bordered`、`flat`、`faded`、`light`                                |
| `color`                                                                  | `"default"`      | `default`、`primary`、`secondary`、`success`、`warning`、`danger`                      |
| `size`、`radius`                                                         | `"md"`、`None`   | 尺寸 `sm`、`md`、`lg`。圆角 `None` 跟随尺寸，也可指定 `none`、`sm`、`md`、`lg`、`full` |
| `indent`                                                                 | 18               | 每层缩进像素                                                                           |
| `max_height`                                                             | `None`           | 最大高度，单位 px。默认纵向撑满父布局分配的空间                                        |
| `empty_content`                                                          | `"暂无节点"`     | 空态文案                                                                               |
| `hide_selected_icon`                                                     | `True`           | 默认用背景和前景色表示选中。传 `False` 可显示行尾对勾                                  |
| `hide_scrollbar`                                                         | `False`          | 隐藏滚动条并释放其槽位                                                                 |
| `show_scroll_shadow`                                                     | `False`          | 显示滚动边缘的渐变阴影                                                                 |
| `disable_animation`                                                      | `False`          | 禁用本组件的分支、展开箭头、行、复选框和定位动画                                       |
| `is_disabled`                                                            | `False`          | 停用整棵树的用户交互                                                                   |
| `theme`、`parent`                                                        | `"auto"`、`None` | 主题模式与 Qt 父控件                                                                   |

键集合参数接受字符串序列。单个字符串按一个完整键处理。不存在的键会被过滤，只有父节点可以展开，禁用或不可选的节点不会进入选中集合。

Tree 默认随父布局拉伸，节点从顶部排列。内容超过可用高度时，可在树内滚动。使用 `max_height=320` 可以限制高度。默认预留滚动条槽位，只在内容可以滚动时显示滚动条，因此折叠与展开期间行宽保持稳定。`hide_scrollbar=True` 使用完整宽度并保留滚动操作。`show_scroll_shadow=True` 可独立开启边缘渐变。

`TreeItem(title, key, children=(), ...)` 还支持 `description`、`icon`、`data`、`is_disabled`、`is_selectable`、`start_content`、`end_content`。图标支持库内名称及 Iconify 名称。使用 `currentColor` 的图标和标题共用前景色，随主题、悬停和选中状态更新。自定义内容传无参工厂，每次调用返回新的无父控件，例如 `end_content=lambda: Chip("入口", size="sm")`。行接管这些控件。用 `set_items()` 替换整棵树时，已显示行及其槽控件从数据重建，业务持久状态可保存在树外。给子行尚未创建的分支更新 `children` 时，已有行可直接复用。

`is_disabled=True` 跳过当前行的导航、展开、选择和勾选，右键仍提供整棵树的操作。`is_selectable=False` 保留导航、展开、勾选和右键能力，适用于分类行。显示自定义后置内容时，ListboxItem 使用该内容占据行尾，选中状态仍可从背景辨认。

## 空分支

`TreeItem(is_branch=True)` 在 `children` 为空时仍保留展开箭头。展开时默认只改变箭头方向和展开状态，不插入空态行。指定 `empty_item` 可显示自定义文字或控件，并自动让该项成为可展开分支。自定义内容仅在分支展开且没有实际子项时显示，不占用节点键。

```python
from hero_side_ui import Chip, Tree, TreeItem

tree = Tree([
    TreeItem("空文件夹", "plain", is_branch=True),
    TreeItem("输出目录", "output", empty_item="暂无输出文件"),
    TreeItem("附件", "attachments", empty_item=lambda: Chip("没有附件", size="sm")),
])
```

## 交互

| 操作                    | 行为                                                                   |
| ----------------------- | ---------------------------------------------------------------------- |
| 点击行                  | 聚焦并选择。多选时 Ctrl/Cmd 增减，Shift 按可见顺序连选                 |
| 点击箭头或双击父节点    | 展开或收起                                                             |
| 双击叶子节点            | 激活节点                                                               |
| 点击复选框              | 修改勾选集合                                                           |
| ↑、↓、Home、End         | 跳到相邻或首末可用可见节点。多选时可用 Shift 扩展范围                  |
| →、←                    | 展开或进入子节点，收起或返回父节点。RTL 下交换左右含义                 |
| Enter                   | 切换父节点展开，或激活叶子节点                                         |
| Space                   | 显示复选框时切换勾选。多选时可操作整组选中项。否则切换选择             |
| Ctrl/Cmd+A              | 多选时加入所有可见、可选节点                                           |
| Tab、Shift+Tab          | 在树的当前行与外围控件之间移动。嵌入的可聚焦自定义控件仍可接受原生焦点 |
| 输入标题前缀            | 聚焦下一匹配行，同一字符连按可在匹配项间循环                           |
| 右键、菜单键、Shift+F10 | 对目标节点请求业务菜单                                                 |

焦点、选择和勾选彼此独立。收起父节点后保留后代的已选、勾选和展开记录。焦点在被隐藏的后代时回到可用的祖先。

多选模式下，空格作用于当前展开路径上的选中项。组里还有未勾选项时补齐整组，整组已勾选时取消整组。当前没有可见选中项时，空格切换焦点行的复选框。单击行内复选框仍按该节点的勾选规则处理。

级联勾选覆盖折叠分支。一个父节点的可参与子节点均勾选时，父节点为全选。有部分子节点勾选或半选时，父节点为半选。禁用子分支从父节点的级联计算中独立出来，用户批量勾选不会跨过它。程序可通过 setter 为禁用分支写入初始或外部状态。没有可参与孩子的父节点按独立节点勾选。

## 状态、信号和动态数据

`selected_keys()`、`expanded_keys()`、`checked_keys()`、`indeterminate_keys()` 返回独立副本。`checked_keys()` 包含全选的父节点和叶子。半选由树结构和勾选集合计算。

| 信号                     | 参数                  |
| ------------------------ | --------------------- |
| `selection_changed`      | 选中键集合            |
| `expanded_changed`       | 展开键集合            |
| `checked_changed`        | 完整勾选键集合        |
| `action`                 | 激活的叶子节点键      |
| `context_menu_requested` | 节点键、全局 `QPoint` |

在非受控模式下，用户操作更新状态后发出信号。在受控模式下，信号提供候选集合，应用可接受、修改或拒绝。下面的连接表示直接接受。程序调用 setter 和更新结构时无用户信号反馈。

```python
tree = Tree(items, selected_keys={"main"}, expanded_keys=set())
tree.selection_changed.connect(tree.set_selected_keys)
tree.expanded_changed.connect(tree.set_expanded_keys)
```

| 方法                                                                  | 说明                                                                                           |
| --------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `items()`、`item_by_key(key)`                                         | 查询根节点快照或指定节点，未知键返回 `None`                                                    |
| `visible_keys()`、`focused_key()`                                     | 查询展开后的可见顺序和当前焦点键                                                               |
| `set_items(items)`                                                    | 替换结构，保留有效的展开、选中与勾选键                                                         |
| `add_item(item, parent_key=None, index=None)`                         | 在根节点组或指定父节点下插入                                                                   |
| `update_item(key, **changes)`                                         | 修改字段，键保持稳定                                                                           |
| `remove_item(key)`                                                    | 删除节点及后代，返回删除前的节点快照                                                           |
| `set_selected_keys(keys)`、`set_checked_keys(keys)`                   | 设置完整集合                                                                                   |
| `set_expanded_keys(keys, animate=False)`                              | 设置完整展开集合，可选择播放分支动画                                                           |
| `set_item_expanded(key, expanded)`                                    | 更新一个分支，返回键是否对应父节点                                                             |
| `expand_all(animate=True)`、`collapse_all(animate=True)`              | 批量展开或收起，默认播放动画                                                                   |
| `locate_item(key, animate=True)`                                      | 展开整棵树，等展开动画结束后滚动到目标并聚焦                                                   |
| `reveal_item(key, animate=True)`、`scroll_to_item(key, animate=True)` | 展开祖先并滚动，或仅滚动到可见节点                                                             |
| `focus_item(key, reveal=True)`                                        | 聚焦可用节点，默认自动展开祖先                                                                 |
| `set_appearance(**options)`                                           | 更新 `variant`、`color`、`size`、`radius`、`indent`、`hide_selected_icon`、`disable_animation` |
| `set_theme(theme)`                                                    | 设置 `auto`、`light` 或 `dark`                                                                 |
| `set_show_scroll_shadow(visible)`                                     | 运行时切换滚动边缘渐变                                                                         |

分支首次显示时才创建子行，重新展开时复用已访问的行。首版适合内存中的树数据，展开全部时会为所有节点创建行控件。

`locate_item()` 在有效请求进入时返回 `True`。动画结束后焦点到达目标行，选中和勾选集合保持独立。`disable_animation=True` 可统一关闭动画，也可在单次方法调用时传 `animate=False`。

## 节点右键菜单

树内的默认右键菜单始终包含「展开全部」和「折叠全部」，作用于整棵树。右键分支时还会显示当前分支的「展开」「收起」，并禁用与当前状态相同的命令。启用 `show_checkboxes=True` 时，分支和叶子的菜单在分割线后显示「勾选」。树的空白区域仅显示面向整棵树的两个操作。

`context_menu_actions={"check"}` 将节点动作限制为勾选，保留两项全树操作。勾选动作与点击行内复选框一致，支持级联和受控状态。关闭内置菜单可传 `context_menu=False`。运行时可调用 `set_context_menu_actions(actions)` 和 `set_context_menu_enabled(enabled)`。

右键已选节点会保留多选集合。右键未选的可选节点会请求把选择切到该节点。要替换默认菜单，关闭内置菜单并连接仍会发出的 `context_menu_requested`。

```python
from PySide6.QtWidgets import QApplication

from hero_side_ui import ContextMenu

tree.set_context_menu_enabled(False)
menu = ContextMenu(items=[("copy", "复制路径")], parent=tree)
target = {"key": None}

def show_menu(key, global_pos):
    """记录目标节点并在请求位置打开菜单。"""
    target["key"] = key
    node = tree.item_by_key(key)
    menu.set_disabled_keys(set() if isinstance(node.data, str) else {"copy"})
    menu.popup(global_pos, source=tree)

def copy_path(action):
    """复制节点的业务路径。"""
    node = tree.item_by_key(target["key"])
    if action == "copy" and node is not None and isinstance(node.data, str):
        QApplication.clipboard().setText(node.data)

tree.context_menu_requested.connect(show_menu)
menu.action.connect(copy_path)
```

demo 的「自定义菜单」开关会切换到包含复制路径和移除节点的业务菜单。参见 [ContextMenu](context_menu.md)。

## 运行示例

```powershell
uv run python .\examples\tree\demo.py
```

文件树随窗口高度伸缩，展示级联勾选、半选、右键操作、节点增删和滚动定位。受控大纲展示外部回填和独立勾选。可以切换变体、颜色、尺寸、圆角、滚动阴影和全局主题。

「本机目录」页默认显示 `~`。可以编辑路径后按 Enter 或点击「打开目录」，也可以选中树里的文件夹并点击「浏览所选文件夹」。首次展开只在后台读取该文件夹的直接子项，等待时间较长时显示 Spinner。已读取的目录可直接重开。空文件夹展开时只旋转箭头。符号链接和 Windows 目录联接作为叶子显示。这个页面只浏览目录和文件名。

在本机目录页，「展开全部」展开树中已经列出的目录，按需读取它们的直接子项。「折叠全部」会撤销尚未完成的展开请求。
