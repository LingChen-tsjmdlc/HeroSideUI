# ContextMenu 右键菜单

本文定义 ContextMenu 新组件的需求与接口约定。

Text、Input、Textarea 等文本组件默认使用统一右键菜单，全局配置、局部策略与接入规则见 [主题定制 3.9：统一文本右键菜单](theme-customization.md#39-统一文本右键菜单)。下文介绍自定义菜单本身。

在目标控件上点右键（或按菜单键、Shift+F10），默认弹出竖排菜单。也可以将根层设为横排，按文字选区自动弹出。两种布局共用子菜单、勾选、分割线、快捷键和动作信号。

## 快速开始

```python
from hero_side_ui import ContextMenu

menu = ContextMenu(
    target=my_widget,  # 在这个控件上右键时弹出
    items=[
        {"key": "new", "content": "新建", "shortcut": ["command", "shift", "N"]},
        {"key": "copy", "content": "复制", "icon": "mdi:content-copy", "shortcut": "Ctrl+C"},
        {"key": "paste", "content": "粘贴", "icon": "mdi:content-paste", "shortcut": "Ctrl+V"},
        {"key": "more", "content": "更多", "icon": "mdi:dots-horizontal", "children": [
            {"key": "rename", "content": "重命名"},
            {"key": "move", "content": "移动到..."},
        ]},
        {"key": "delete", "content": "删除", "icon": "mdi:delete-outline", "color": "danger"},
    ],
)
menu.action.connect(lambda key: print(f"action: {key}"))
```

`icon` 直接收 Iconify 名称（如 `mdi:content-copy`），由 `Icon` 组件渲染。不想绑控件时，自己在合适的时机调用 `menu.popup(全局坐标)`。

## 横排选区工具条

```python
from hero_side_ui import ContextMenu, Textarea

editor = Textarea(value="划选这段文字，然后试试复制。")
menu = ContextMenu(
    target=editor,
    parent=editor,
    orientation="horizontal",
    trigger_on_selection=True,
    trigger_on_context_menu=True,
    items=[
        {"key": "copy", "content": "复制", "icon": "lucide--copy", "icon_only": True},
    ],
)
menu.action.connect(lambda key: editor.text_edit.copy() if key == "copy" else None)
```

拖选松开左键后自动弹出。使用 Shift 加方向键或全选快捷键时，等待选区稳定约 120 ms。自动工具条优先贴在可见选区上方，空间不足时放到下方。显示和点击菜单项时编辑器保留焦点和选区。选区触发的工具条在清空选区、外部点击、焦点离开来源或按 Esc 时关闭。

自动触发支持可选文本 `Text`、`Input`、`Textarea`、`CodeEditor`，以及基于 QLabel、QLineEdit、QTextEdit、QPlainTextEdit 的宿主。可以将菜单挂在编辑器外层组件上，组件内实际选中文字的控件会成为 `source_widget()`。密码输入框的选区会被忽略。其他自定义编辑器可计算全局选区矩形，再调用 `popup_near(rect, source=editor)` 贴靠显示。

右键和选区触发分别配置。关闭 `trigger_on_context_menu` 后，宿主可照常使用自己的右键菜单。右键按点击位置定位。

横排总宽超过 `max_width` 或可用屏幕宽度时，默认的 `overflow="scroll"` 会让滚轮横向滚动整条工具条，滚动条隐藏。横排的第一级子菜单优先从对应按钮下方展开，靠下时向上翻，子菜单内容为竖排。子菜单还可以继续声明 `children`，更深层沿左右方向展开并在碰到边缘时折返。

用菜单键或 Shift+F10 打开横排菜单后，可用左右键选项、上下键进入子菜单、Enter 执行。选区自动触发时方向键仍由文本控件处理，可以继续调整选区。

## 和 Dropdown 的区别

菜单外观一样，区别在"怎么打开、贴在哪"和菜单项怎么拼：

|            | Dropdown           | ContextMenu                                                            |
| ---------- | ------------------ | ---------------------------------------------------------------------- |
| 触发       | 点击触发器         | 目标控件上右键 / 菜单键 / Shift+F10                                    |
| 贴靠位置   | 触发器控件         | 鼠标点击处的一个点                                                     |
| 靠边处理   | 上下或左右整体翻转 | 四个角里挑放得下的一个                                                 |
| 菜单项     | 复用 `ListboxItem` | 五个独立区域，自定义控件放入 `start_widget` / `content` / `end_widget` |
| 图标       | 静态 SVG 名        | 走 `Icon` 组件，可直接用 `mdi:home` 这类 Iconify 名                    |
| 子菜单     | 无                 | 有                                                                     |
| 占不占布局 | 占（自带触发器）   | 不占，只是挂在别的控件上                                               |

## API

### 构造参数

| 参数                                      | 类型                                                         | 默认         | 说明                                                               |
| ----------------------------------------- | ------------------------------------------------------------ | ------------ | ------------------------------------------------------------------ |
| `target`                                  | `QWidget \| None`                                            | `None`       | 初始触发控件；可稍后 `attach()`，也可手动 `popup()`                |
| `items`                                   | `Iterable[dict \| tuple \| str \| ContextMenuItem]`          | `None`       | 菜单项，字段见「五个独立区域」                                     |
| `orientation`                             | `vertical / horizontal`                                      | `"vertical"` | 根层布局方向，子菜单使用竖排                                       |
| `trigger_on_selection`                    | `bool`                                                       | `False`      | 挂接文本控件后自动响应划选                                         |
| `trigger_on_context_menu`                 | `bool`                                                       | `True`       | 接管挂接控件的右键、菜单键和 Shift+F10                             |
| `close_on_select`                         | `bool`                                                       | `True`       | 激活可用叶子项后是否关闭整串菜单                                   |
| `close_on_scroll`                         | `bool`                                                       | `True`       | 宿主页面或菜单外部滚动时关闭整串菜单；菜单内部滚动不关闭当前层     |
| `submenu_side`                            | `left / right`                                               | `"right"`    | 首层子菜单的首选方向；后续层沿用父层实际方向，碰到边缘时可再次反向 |
| `selection_mode`                          | `none / single / multiple`                                   | `"none"`     | 纯动作菜单用 `none`；要打勾用 `single` / `multiple`                |
| `selected_keys` / `default_selected_keys` | `Iterable[str]`                                              | `None`       | 受控值 / 非受控初始勾选，具体行为见「勾选状态」                    |
| `disabled_keys`                           | `Iterable[str]`                                              | `None`       | 禁用项                                                             |
| `disallow_empty_selection`                | `bool`                                                       | `False`      | 阻止用户取消最后一个已选项；程序仍可清空                           |
| `hide_selected_icon`                      | `bool`                                                       | `False`      | 隐藏选中项的对勾标记                                               |
| `shortcut_labels`                         | `bool`                                                       | `False`      | 数组快捷键用可读文字名（如 Control）渲染；False 用符号或图标       |
| `variant`                                 | `solid / bordered / flat / faded / light`                    | `"solid"`    | 菜单项 hover 变体                                                  |
| `color`                                   | `default / primary / secondary / success / warning / danger` | `"default"`  | 菜单项 hover 配色                                                  |
| `size`                                    | `sm / md / lg`                                               | `"md"`       | 尺寸档位                                                           |
| `radius`                                  | `none / sm / md / lg / full`                                 | `"md"`       | 圆角；`full` 时菜单外框退化为 `lg`                                 |
| `shadow`                                  | `str`                                                        | `"md"`       | 菜单阴影档位                                                       |
| `min_width`                               | `int \| None`                                                | `None`       | 菜单最小宽度，最终仍受可用区域宽度限制                             |
| `max_width`                               | `int \| None`                                                | `None`       | 每层菜单内容区的最大宽度（不含阴影）；与最小宽度冲突时上限优先     |
| `overflow`                                | `scroll / truncate`                                          | `"scroll"`   | 超宽时横向滚动，或省略文字并裁剪自定义区域                         |
| `max_height`                              | `int \| None`                                                | `None`       | 菜单最大高度，内容更高时滚动；`None` 为只被屏幕剩余空间截断        |
| `is_disabled`                             | `bool`                                                       | `False`      | 禁用，右键不再弹出                                                 |
| `disable_animation`                       | `bool`                                                       | `False`      | 关闭整窗淡入淡出和菜单项勾选动画，直接应用终态                     |
| `theme`                                   | `auto / light / dark`                                        | `"auto"`     | 主题                                                               |

点位弹出时位置由点击处和可用区域决定。矩形锚定可以通过 `popup_near()` 设置首选上下方向。

### 公共方法

| 方法                                                             | 说明                                                                         |
| ---------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| `popup(global_pos=None, *, source=None)`                         | 在指定全局坐标弹出；位置省略时取鼠标位置；`source` 指定本次触发控件          |
| `popup_near(global_rect, *, source=None, placement="top", alignment="center", preserve_focus=True, keep_source_open=False)` | 靠全局 `QRect` 弹出。上下方向可选 `top` 或 `bottom`，横向对齐可选 `center` 或 `start`。焦点和点击来源后的行为可独立控制 |
| `set_trigger_on_selection(v)` / `set_trigger_on_context_menu(v)` | 动态切换自动划选或右键触发                                                   |
| `close()` / `is_open()`                                          | 关闭 / 是否展开                                                              |
| `attach(widget)` / `detach(widget)`                              | 给控件加上 / 去掉已启用的触发方式；一个菜单可挂多个控件                      |
| `source_widget()`                                                | 返回本次触发控件，在 `about_to_show` 中可读；无来源或本次会话结束后为 `None` |
| `set_items(items)`                                               | 重置全部菜单项                                                               |
| `add_item(item_or_title, **kwargs)`                              | 追加一项；额外支持 `color` / `close_on_select`                               |
| `add_section(title, *, show_divider=False)`                      | 追加一个分组，返回 `ContextMenuSection`                                      |
| `items()` / `item_by_key(key)`                                   | `items()` 返回根层菜单项（含根层分组内项）；`item_by_key()` 搜索整棵树       |
| `menu()`                                                         | 取内部菜单视图（只读式访问）                                                 |
| `selected_keys()` / `set_selected_keys(keys)`                    | 勾选集合                                                                     |
| `selected_key()` / `set_selected_key(key)`                       | 单选模式下的便捷取值                                                         |
| `set_disabled_keys(keys)`                                        | 禁用项                                                                       |
| `set_selection_mode(mode)`                                       | 切换 `none` / `single` / `multiple`                                          |
| `set_close_on_select(v)`                                         | 点击后是否关闭                                                               |
| `set_close_on_scroll(v)` / `close_on_scroll()`                   | 设置 / 读取宿主滚动时是否关闭，当前会话立即生效                              |
| `set_max_width(v)` / `max_width()`                               | 设置 / 读取每层最大宽度；传 `None` 恢复仅受可用区域限制，打开时立即重排      |
| `set_overflow(v)` / `overflow()`                                 | 设置 / 读取横向溢出策略 `scroll` 或 `truncate`，打开时立即重排               |
| `set_submenu_side(side)` / `submenu_side()`                      | 设置 / 读取首选展开方向；修改在下次弹出时生效                                |
| `set_shortcut_labels(v)` / `shortcut_labels()`                   | 设置 / 读取数组快捷键的文字名渲染开关，已展开的菜单立即生效                  |
| `set_variant / set_color / set_size / set_radius / set_shadow`   | 外观                                                                         |
| `set_min_width / set_max_height / set_theme`                     | 尺寸与主题                                                                   |
| `set_is_disabled(v)` / `is_disabled()`                           | 禁用开关                                                                     |

`ContextMenuItem` / `ContextMenuSection` 是组件自己的菜单项与分组类，不复用 `ListboxItem` / `ListboxSection`。菜单项提供五个独立 setter：`set_icon()`、`set_start_widget()`、`set_content()`、`set_end_widget()`、`set_shortcut()`，各自只更新对应区域，接受类型见「五个独立区域」。

### 信号

| 信号                | 载荷                      | 触发                                                                         |
| ------------------- | ------------------------- | ---------------------------------------------------------------------------- |
| `action`            | `str`（菜单项 key）       | 点击可用菜单项（子菜单里的项也走这个）                                       |
| `selection_changed` | `str \| set[str] \| None` | 用户请求改变勾选；single 给 key 或 `None`，multiple 给集合，详见「勾选状态」 |
| `about_to_show`     | `QPoint`（全局坐标）      | 弹出之前                                                                     |
| `opened` / `closed` | 无                        | 整串菜单弹出 / 全部关闭                                                      |
| `model_changed` | 无 | 菜单项、勾选、禁用或外观状态同步后触发，可用于刷新外部菜单视图 |
| `root_navigation_requested` | `int` | 竖排根菜单收到未用于子菜单导航的左键或右键时触发，左为 `-1`，右为 `1` |

`about_to_show` 用来按点击位置动态调整菜单。右键菜单的内容常常取决于点在了哪里（比如选中了文件才能"删除"），在这个信号里改 `set_disabled_keys` 或 `set_items` 即可，改完再显示。发出信号前已确定本次 `source_widget()` 和弹出前的焦点；此时还没有显示菜单窗口。信号中的坐标始终是全局坐标，读取触发控件内部位置时先用 `mapFromGlobal()` 转换。

## 五个独立区域

菜单项从左到右依次排列五个区域。五个字段各管各的位置，同时传入就同时显示，没有别名或覆盖关系；默认均为 `None`，未提供的区域不占空间，也不保留额外间距。

| 区域           | 字段           | 接受类型                   | 行为                                                        |
| -------------- | -------------- | -------------------------- | ----------------------------------------------------------- |
| 图标           | `icon`         | `str \| None`              | 图标名交给 `Icon` 渲染，支持内置离线名和 Iconify 名         |
| 自定义前置内容 | `start_widget` | `QWidget \| None`          | 原样放入自定义控件                                          |
| 主内容         | `content`      | `str \| QWidget \| None`   | 字符串显示主文案，有 `description` 时上下排布；控件原样放入 |
| 自定义后置内容 | `end_widget`   | `QWidget \| None`          | 原样放入自定义控件                                          |
| 快捷键         | `shortcut`     | `str \| list[str] \| None` | 字符串显示普通提示，数组自动创建 `Kbd`                      |

普通菜单通常只设置 `icon + content + shortcut`。需要前后附加内容时再传 `start_widget` / `end_widget`，不会替换图标或快捷键：

```python
from hero_side_ui import Text

{
    "key": "share",
    "icon": "mdi:share-variant",
    "start_widget": Text("团队"),
    "content": "分享给同事",
    "end_widget": Text("仅内部"),
    "shortcut": ["command", "shift", "S"],
}
```

这些字段适用于 dict、`ContextMenuItem` 构造和 `add_item()`。`label` / `title` 仍可作为字符串 `content` 的简写，不对应额外区域。

### 悬停预览

`preview` 字段接受一段文字或一个控件。鼠标悬停在该菜单项上约 350ms 后，预览内容会在行的侧边弹出（优先右侧，越界折返左侧），移开鼠标、悬停到其他行或菜单收起时立即关闭。带 `children` 的项优先展开子菜单，不弹预览。

```python
# 文字预览：自动换行，宽度上限 320px
{"key": "info", "content": "详细信息", "preview": "这段说明文字会在悬停时弹出。"}

# 控件预览：任意 QWidget
{"key": "chart", "content": "用量", "preview": MyChartWidget()}
```

预览浮层的主题、圆角与阴影跟随菜单配置；类型不合法（既非字符串也非控件）在构造菜单时抛 `TypeError`。

### 独立更新区域

| 方法                      | 接受类型                   |
| ------------------------- | -------------------------- |
| `set_icon(value)`         | `str \| None`              |
| `set_start_widget(value)` | `QWidget \| None`          |
| `set_content(value)`      | `str \| QWidget \| None`   |
| `set_end_widget(value)`   | `QWidget \| None`          |
| `set_shortcut(value)`     | `str \| list[str] \| None` |

每个 setter 只替换自己的区域，传 `None` 清空该区域，不影响另外四个。`icon` 不接受控件；自定义 `Icon` 控件放到 `start_widget`。`shortcut` 不接受控件；自定义 `Kbd` 控件放到 `end_widget`。`start_widget` / `end_widget` 不接受字符串或数组，需要文字时传 `Text(...)`。不符合各字段类型的输入抛出 `TypeError`。

### 数组快捷键

`shortcut` 传字符串时保留普通快捷键文案，不拆分为按键。传字符串数组时，按原顺序交给现有 [Kbd](kbd.md) 的 `keys` 参数：已知按键名显示对应图标或符号，其他字符串显示文字。

```python
from hero_side_ui import Kbd

{"key": "new", "content": "新建", "shortcut": ["command", "shift", "N"]}

# shortcut 区域自动创建 Kbd，按键内容相当于：
Kbd(keys=["command", "shift", "N"])

# 也可以在创建菜单项后独立更新快捷键：
item.set_shortcut(["command", "shift", "N"])
```

上述数组组合显示 `⌘`、`⇧` 和文字 `N`，采用现有 `Kbd` 的组合按键样式，尺寸与主题跟随菜单。空数组 `[]` 表示清空 `shortcut` 区域；数组成员必须都是字符串，否则抛出 `TypeError`。需要自定义 `Kbd` 外观时，将自己创建的控件传给 `end_widget`；若同时设置 `shortcut`，两个区域都会显示。

菜单级参数 `shortcut_labels=True` 时，数组快捷键改用可读文字名渲染（如 `Ctrl` 显示为文字 Control），运行时可用 `set_shortcut_labels()` 切换：

### 控件所有权

`start_widget`、`content`、`end_widget` 传入的控件交给菜单项管理；`icon` 和 `shortcut` 自动生成的内部控件也由菜单项持有，遵循相同的替换与释放规则：

| 操作                           | 原控件如何处理                                                    |
| ------------------------------ | ----------------------------------------------------------------- |
| 向自定义区域传入 `QWidget`     | 挂到菜单项下，由菜单项持有并最终释放                              |
| 替换区域或传 `None` 清空       | 旧控件通过 `deleteLater()` 释放，字符串或数组生成的内部控件也一样 |
| 再次传入该区域当前的同一个控件 | 保持原样，不销毁或重新挂接                                        |
| `set_items()` 替换菜单项       | 释放未被新列表继续使用的旧菜单项及其全部区域控件                  |
| `close()` 关闭菜单             | 只关闭显示，保留菜单项和区域，下次弹出继续使用                    |
| 销毁 `ContextMenu`             | 释放其菜单窗口、菜单项和区域控件                                  |

直接传入的 `ContextMenuItem` 和通过 `add_section()` 创建的分组同样由菜单管理。一个控件或菜单项只能属于一个区域、分组或菜单，需要多处使用时分别创建实例。外部代码可以保留引用并更新其内容，但替换或销毁后不能继续使用旧引用。

`target`、`attach()` 和 `popup(source=...)` 传入的触发控件只被借用，不转移所有权，也不会被菜单销毁。

### 自定义控件的交互

- `Icon`、`Text`、`Kbd` 等展示内容仍属于整行点击区域，点击后按菜单项规则激活。
- 区域内的按钮、输入框、滑块等交互控件处理自己的鼠标事件；操作它们不会顺带触发行的 `action`、勾选或 `close_on_select`。
- 交互控件获得焦点后，方向键、`Enter`、`Space` 由它处理，不触发菜单行导航；`Tab` / `Shift+Tab` 可在本层可聚焦的区域控件之间移动。需要执行业务或关闭菜单时，连接控件自己的信号并调用 `menu.close()`。
- `Esc` 先用于关闭区域控件自己打开的弹层；没有内部弹层时关闭当前菜单层。禁用菜单项时，其区域交互也一并禁用。

### 图标从哪来

`icon` 字段的图标名走现有的 [Icon](icon.md) 组件，它是 `pyside-iconify` 的 `IconWidget` 子类：

- Iconify 名可以直接传，`mdi:home`、`lucide:copy` 这类都行。
- 随包内置的离线图标名（`heroicons--check-solid` 等）也能传，不需要联网。
- 在线图标的加载、缓存、亮暗主题配色由 `Icon` 自己管，ContextMenu 不插手。首次使用需要网络，离线分发时用 `pyside-iconify` 的 `add_icon()` / `load_bundle()` 预置。

`examples/context_menu/demo.py` 里用 Iconify 资源名做图标，比如 `mdi:home`。在线图标首次加载需要网络，示例里按需创建即可，做法参见 [Icon 的示例](icon.md)。

### 箭头和对勾是内置标记

带 `children` 的项按实际展开方向显示箭头，横排父项显示上 / 下箭头，竖排父项显示左 / 右箭头。勾选模式下选中项会显示对勾。`icon_only=True` 时图标与这些内置标记仍可显示。

### 其他字段

`items` 支持 `str`、`(key, 文案)` 二元组、`dict`、或直接给 `ContextMenuItem` 实例。常用字段：

| 字段              | 类型   | 说明                                                                                           |
| ----------------- | ------ | ---------------------------------------------------------------------------------------------- |
| `key`             | `str`  | 唯一标识，`action` 信号回传它                                                                  |
| `description`     | `str`  | 内容区副标题，有值时主副文案上下排布；只减小字号，与主文案同色                                 |
| `is_disabled`     | `bool` | 禁用该项                                                                                       |
| `show_divider`    | `bool` | 竖排项下方或横排项末尾画分割线                                                                 |
| `icon_only`       | `bool` | 只显示图标和内置标记，必须提供 `icon`。字符串 `content` 用作提示和无障碍名称，省略时使用 `key` |
| `color`           | `str`  | 单项配色覆盖，如 `"danger"` 做危险操作                                                         |
| `close_on_select` | `bool` | 单项覆盖全局的 `close_on_select`                                                               |
| `children`        | `list` | 子菜单项，写法同 `items`，层数不限，可以一直嵌下去                                             |

`color` / `close_on_select` 支持 dict、`ContextMenuItem` 构造与 `add_item()`。带非空 `children` 的项点击不发 `action`，只展开子菜单；`children=[]` 按叶子项处理。

`key` 在根菜单和全部子菜单中必须唯一，重复时抛出 `ValueError`。字符串项默认以文案作为 key；dict 未传 key 时可使用非空字符串 `content`（或 `label` / `title`）作为 key。内容为自定义控件或空文案时必须显式提供 key；需要同名文案时也应分别指定 key。

### 勾选状态

根菜单和全部子菜单共用一个勾选集合，只有没有 `children` 的叶子项可以被勾选；带子菜单的项只负责展开。

勾选标记复用 Listbox 的描勾动画：确认选中后延迟 80ms，用 400ms 沿路径描出；取消时用 120ms 反向擦除。受控菜单在调用方回写确认值后播放。初始值、菜单关闭期间的更新和 `disable_animation=True` 直接显示终态；关闭某层时取消该层未完成的描勾任务。`close_on_select=False` 时可以连续操作并观察完整动画。

| 写法                                               | 状态由谁更新                                                                                                        |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| 不传 `selected_keys`，可传 `default_selected_keys` | 非受控：默认值只用于初始化；用户操作先更新菜单内部状态，再发 `selection_changed`                                    |
| 传入非 `None` 的 `selected_keys`，包括空集合       | 受控：用户操作只发出候选值，不自行改变勾选；调用方通过 `set_selected_keys()` 或 `set_selected_key()` 确认后更新显示 |

同时传两个参数时，`selected_keys` 优先。构造时确定是否受控；后续调用 setter 不切换模式。受控菜单的 `selected_keys()` 返回已确认的值，不返回尚未确认的候选值。

- `none` 不维护勾选，也不发 `selection_changed`；可用叶子项仍发 `action`。
- `single` 选择一个叶子项，再次激活已选项保持选中；信号给单个 key，空选中用 `None` 表示。
- `multiple` 切换被激活叶子项的勾选；信号给完整的候选集合，而不是只给本次变动的 key。
- `disallow_empty_selection=True` 阻止用户取消最后一个已选项；初始为空时不自动选择，调用方仍可通过 setter 显式清空。禁用项不接受用户操作，但允许保留已设置的勾选。
- 同一候选集合与当前值相同时不发 `selection_changed`；每次激活可用叶子项仍发 `action`，即使勾选没有变化。先处理 `selection_changed`，再发 `action`，最后按单项或全局 `close_on_select` 关闭整串菜单。
- 程序调用选择 setter 只更新显示，不反向发 `selection_changed` 或 `action`，避免受控回写循环。勾选中的未知 key 或非叶子 key 被忽略；`single` 收到多个有效 key 时按菜单树顺序保留第一个。
- `set_items()` 后保留仍存在的叶子项勾选，移除失效 key，并关闭已展开的子菜单；这属于程序更新，不发勾选变化信号。
- 切换选择模式同样属于程序更新：切到 `none` 清空勾选，切到 `single` 时按菜单树顺序最多保留一项；不会重新应用 `default_selected_keys`，也不改变受控与否。

受控写法中，业务确认后显式回写；不接受本次操作时可以不回写：

```python
menu = ContextMenu(
    target=canvas,
    selection_mode="multiple",
    selected_keys={"grid"},
    close_on_select=False,
    items=[("grid", "网格"), ("rulers", "标尺"), ("guides", "辅助线")],
)

def confirm_selection(keys):
    canvas.set_overlays(keys)
    menu.set_selected_keys(keys)

menu.selection_changed.connect(confirm_selection)
```

### 完全自定义

```python
from hero_side_ui import ContextMenu, Icon, Kbd, Text

menu = ContextMenu(target=editor, items=[
    {
        "key": "share",
        "start_widget": Icon("mdi:share-variant", size=18),
        "content": Text("分享给同事"),
        "end_widget": Kbd(children="Ctrl+S"),
    },
])
it = menu.item_by_key("share")
it.set_end_widget(Text("自定义"))  # 只替换 end_widget，其他区域保持原样
```

## 分组菜单

用 `add_section()` 增量构建：

```python
menu = ContextMenu(target=canvas)
sec = menu.add_section("排列", show_divider=True)
sec.add_item("置于顶层", key="front")
sec.add_item("置于底层", key="back")
menu.add_item("删除", key="delete", color="danger")
```

## 常见用法

### 按右键的位置改菜单

右键菜单的内容经常要看点在了哪里。在 `about_to_show` 里改，改完才会显示：

```python
menu = ContextMenu(target=file_list, items=[
    "新建",
    {"key": "delete", "content": "删除", "color": "danger"},
])

def before_show(pos):
    local_pos = file_list.mapFromGlobal(pos)
    hit = file_list.item_at(local_pos)   # 自己的业务判断
    menu.set_disabled_keys([] if hit else ["delete"])

menu.about_to_show.connect(before_show)
```

### 可勾选的菜单

勾选模式对整个菜单统一，用来做"显示 / 隐藏"这类开关项：

```python
menu = ContextMenu(
    target=canvas,
    selection_mode="multiple",
    default_selected_keys=["grid"],
    close_on_select=False,         # 勾完不关，方便连着勾好几项
    items=[("grid", "网格"), ("rulers", "标尺"), ("guides", "辅助线")],
)
menu.selection_changed.connect(lambda keys: canvas.set_overlays(keys))
```

### 一个菜单挂多个控件

```python
menu = ContextMenu(items=["复制", "粘贴"])
menu.attach(editor)
menu.attach(preview)
# 不用了：menu.detach(preview)
```

### 触发来源和宿主窗口

`target=widget` 等价于构造后 `attach(widget)`。鼠标或键盘触发时，`source_widget()` 返回本次挂接的控件；事件来自它内部的编辑区或 viewport 时，仍返回挂接控件，便于业务判断来源。`about_to_show` 里的坐标可用 `source_widget().mapFromGlobal(pos)` 转成该控件的局部坐标。

手动弹出时可以显式传来源，不要求先 attach：

```python
menu.popup(global_pos, source=editor)
```

没有传 `source` 的手动调用，其 `source_widget()` 为 `None`，不会沿用上一次的触发控件。宿主与屏幕按以下规则确定：

1. 有本次触发控件时，以它所在的应用宿主窗口为边界；触发控件自身位于浮层中时，沿现有浮层宿主关系找到应用窗口。
2. 无触发控件时，取弹出前活动的应用宿主窗口，排除菜单窗口自身；仍取不到则只按屏幕可用区域定位。
3. 屏幕优先取全局弹出点所在的屏幕；点不在任何屏幕时，退回触发控件所在屏幕，再退回主屏幕。
4. 有可见宿主时使用宿主客户区与上述屏幕可用区的交集；宿主不可见或交集为空时退回该屏幕可用区。根菜单与所有子菜单沿用本次宿主关系。

重复 `attach()` 同一个控件不会重复监听；`detach()` 撤销本菜单安装的监听及接管的原生菜单行为，保留宿主自己的处理。活动触发控件被 detach 或销毁时关闭整串菜单；其他已挂接控件销毁时只清除它的挂接记录。菜单不通过挂接关系延长目标控件的生命周期。

## 子菜单

菜单项数据里写 `children` 就是带子菜单的项，展开侧的边上显示箭头。`children` 里还能继续写 `children`，**层数不限**，开到第几层就新建第几层窗口，同一时刻只显示从根到当前这一条链。

| 操作                     | 行为                                     |
| ------------------------ | ---------------------------------------- |
| 鼠标移到带子菜单的项上   | 稍等一会儿（约 200ms）展开，避免划过就弹 |
| 点击带子菜单的项         | 立即展开，不触发 `action`                |
| 指向子菜单展开侧的方向键 | 展开子菜单并聚焦首个可用项               |
| 指向父菜单所在侧的方向键 | 收起当前子菜单，回到上一层               |
| `Esc`                    | 只关最上面一层                           |
| 点菜单外面               | 整串菜单一起关                           |

**左右方向键跟着实际展开方向变**，进入键与子菜单指示箭头使用同一份定位结果：

| 子菜单的实际展开侧 | 从父菜单进入该子菜单 | 从该子菜单返回父菜单 |
| ------------------ | -------------------- | -------------------- |
| 右侧               | `→`                  | `←`                  |
| 左侧               | `←`                  | `→`                  |

自动翻向左侧后，用 `←` 进入、`→` 返回。已展开的每一层记录自己相对父菜单的实际方向，返回时据此处理；子菜单收起后焦点回到父菜单中打开它的那一项。跨越反向位置时，如果同一个键既能返回父级又能展开当前项的子级，优先展开子级；`Esc` 始终可以关闭当前层。

父菜单和子菜单是一家人：点子菜单不会把父菜单关掉。子菜单里的项点击后同样发 `action`，所以 key 要在整串菜单里保持唯一。

### 展开方向

`submenu_side` 决定首层子菜单的首选方向，后续层优先沿用父层的实际展开方向：

| 值              | 行为               |
| --------------- | ------------------ |
| `right`（默认） | 首选贴在父项的右边 |
| `left`          | 首选贴在父项的左边 |

碰到可用区域边缘时会自动反向，**再次碰到另一侧边缘时继续折返，不限制反向次数**。每层优先沿用父层的实际方向，该侧放不下时再尝试另一侧。举例，默认 `right`、连续展开多层：

| 层级      | 方向    | 原因                         |
| --------- | ------- | ---------------------------- |
| 1 / 2 / 3 | `right` | 右边放得下                   |
| 4         | `left`  | 再往右会碰到屏幕边缘         |
| 5         | `left`  | 沿用第 4 层翻过来的方向      |
| 6         | `right` | 再往左碰到边缘，重新向右折返 |
| 7         | `right` | 沿用第 6 层的方向            |

每一层展开时都独立判断：继承的方向放得下就沿用，放不下时尝试另一侧；两侧都放不下则取超出最少的一侧，并列时保持继承的方向。后续层的折返不会搬动已经展开的窗口。收起后重新展开某个分支时，仍从该分支父层的实际方向开始判断。

两侧都放不下时，才将菜单位置夹到可用区域内，必要时允许与父菜单重叠。宽度受可用区域和 `max_width` 双重限制，`min_width` 也服从这两个上限；超宽内容按 `overflow` 处理。横向滚动时，子菜单贴靠父菜单项当前可见的边缘。

下次重新 `popup()` 会回到 `submenu_side` 的设定值。`set_submenu_side()` 修改的是下一次弹出的首选方向，不重排当前已展开的菜单链。

### 最大宽度与横向溢出

`max_width=None` 时仅受可用区域宽度限制；传入正整数可进一步限制每一层的内容区宽度，不包含外框阴影。宽度上限优先于 `min_width`，例如 `min_width=500, max_width=260` 的菜单最多宽 260px。

- `overflow="scroll"`（默认）：每个超宽选项保留自己的自然内容宽度，鼠标放在该项上时，普通滚轮直接横向滚动该项，也支持触控板像素滚动。各项偏移互不影响，始终隐藏横向滚动条，不为它占用高度；未超宽的选项继续响应本层纵向滚动。输入框、滑块等区域控件优先处理自己的滚轮事件。
- `overflow="truncate"`：不提供横向滚动，字符串标题和说明文字使用省略号，自定义控件保持原有尺寸，超出可见区域的部分被裁剪。完整文案和控件值仍然保留。

`set_max_width()` 和 `set_overflow()` 可在打开期间调用，每一层立即重新布局。重新弹出某层菜单时，其中的选项都回到各自内容的最左端。

### 放不下的高度

每一层都独立算可用高度，内容超高就在**这一层内部滚动**，不会把菜单撑出屏幕。可用区域按「触发来源和宿主窗口」确定，`max_height` 可以再压一个上限；没传 `max_height` 时只被可用高度截断。每层独立维护滚动位置，不带动其他层滚动。

某层开始滚动时，关闭它已展开的全部后代菜单并取消原来的待展开任务，避免子菜单悬在已经移走的父项旁边；滚动层自身保持打开。焦点若在被关闭的子菜单中，则回到滚动层，不把已滚动的列表拉回原位置。最后一次滚动后等待 200ms，重新命中鼠标所在的可见菜单项：若它可用且带子菜单，就高亮并展开，鼠标保持不动也能触发。连续滚动会不断重置等待时间；鼠标离开、停在叶子项或禁用项上时不展开。关闭、重建菜单或键盘导航会取消这次任务，键盘导航引起的自动滚动不触发鼠标悬停展开。

### 宿主页面滚动

默认 `close_on_scroll=True`：在菜单外部使用滚轮 / 触控板，或来源控件祖先滚动区域的横向、纵向滚动条发生变化时，立即关闭整串菜单。关闭不吞掉滚动事件，宿主继续正常滚动。

设置 `close_on_scroll=False` 后，页面滚动时保留菜单，菜单保持在原来的全局弹出点；它不随触发控件移动。该属性可用 `set_close_on_scroll()` 在本次会话中即时修改。手动 `popup(source=None)` 也响应菜单外的滚动事件。

菜单及其区域控件、内部弹层中的滚动始终不触发整串关闭；菜单本身横向或纵向滚动时，仍按上一节的规则收起后代。外部点击、宿主隐藏或关闭等原有关闭规则继续生效。

```python
menu = ContextMenu(
    target=editor,
    items=[{"key": "long", "content": "很长的菜单标题……"}],
    close_on_scroll=True,
    max_width=320,
    overflow="scroll",  # 改为 "truncate" 使用文字省略和区域裁剪
)
menu.set_close_on_scroll(False)
menu.set_max_width(280)
menu.set_overflow("truncate")
```

### 指定方向

```python
menu = ContextMenu(
    target=editor,
    submenu_side="left",        # 首选往左展开，放不下时按规则反向
    items=[
        {"key": "export", "content": "导出", "children": [
            {"key": "png", "content": "PNG"},
            {"key": "more", "content": "更多格式", "children": [
                "JPEG", "WEBP", "TIFF",
            ]},
        ]},
    ],
)
menu.set_submenu_side("right")  # 修改下一次弹出的首选方向
```

## 弹出位置

以鼠标点击处为一个角，按下面顺序挑第一个整块放得下的：

1. 向右下展开（点击处是菜单左上角）
2. 向左下展开（点击处是菜单右上角）
3. 向右上展开
4. 向左上展开

四种都放不下时，取超出最少的一种，再将位置夹到可用区域内，并按可用高度截断、滚动；过宽时同样受可用宽度限制。"放得下"指落在本次宿主窗口与屏幕的可用区域内，宿主选择与退回规则见「触发来源和宿主窗口」。这里说的是根菜单；子菜单的贴靠与超高滚动见「子菜单」。

## 键盘交互

| 按键                 | 行为                                                   |
| -------------------- | ------------------------------------------------------ |
| 菜单键 / `Shift+F10` | 在目标控件上弹出，优先取文本插入光标处，否则取控件中心 |
| `Up` / `Down`        | 上下移动到可用项，跳过分组标题和禁用项                 |
| `Home` / `End`       | 跳到首个 / 末个可用项                                  |
| `Enter` / `Space`    | 激活当前项                                             |
| `→` / `←`            | 跟随实际展开方向进入 / 返回，见「子菜单」              |
| `Tab` / `Shift+Tab`  | 在本层可聚焦的区域控件间移动                           |
| `Esc`                | 关闭最上面一层；有父菜单时回到父项，否则关闭根菜单     |

键盘触发时，优先使用目标控件或其焦点子控件提供的有效文本光标矩形，并转换到全局坐标；没有可用矩形时取挂接控件中心，不使用当前鼠标位置。

菜单弹出时由菜单窗口接管键盘焦点，并高亮首个可用项；菜单行导航只在焦点由菜单管理时生效，区域控件获得焦点后的行为见「自定义控件的交互」。关闭某个子菜单只把焦点退回父菜单；整串关闭后，若焦点仍在这串菜单内部，且弹出前的焦点控件仍有效、可见并可聚焦，才还给它。外部点击已将焦点移到别处时保留新焦点。

## 注意事项

默认每层窗口用 150ms 淡入、120ms 淡出。关闭请求立即结束逻辑会话、撤销输入与滚动监听并恢复适当的焦点，退场只保留视觉过渡；`opened` / `closed` 在会话开始 / 结束时各发一次。快速重开会取消尚未完成的淡出；应用退出或销毁菜单时立即停止动画并清理窗口。`disable_animation=True` 同时关闭窗口过渡与描勾动画。

运行完整交互示例：`uv run python examples/context_menu/demo.py`。窗口底部的 `Caption` 显示最近事件，页面末尾的 `Textarea` 保留最近 100 条信号记录。交互内容统一使用 HeroSideUI 的 `Button`、`Input`、`Select`、`Slider`、`NumberInput`、`ScrollShadow` 等组件；Qt 仅负责布局和容器。

| 示例区域         | 可交互验证的功能                                                                                                         |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------ |
| 纯图标格式工具条 | 划选后可切换列表、字符格式、颜色、段落对齐和缩进。打开「限制宽度，滚轮横向滚动」可试横向溢出，文字颜色下可逐级展开色系。 |
| 横排密度对照     | 点击「对照纯图标与五区域」，在同一横排菜单中查看纯图标项和同时使用五个区域的菜单项。                                     |
| 基础与输入格式   | 字符串、二元组、字典、`ContextMenuItem`，图标、主副标题、分割线、字符串 / 数组快捷键                                     |
| 五个独立区域     | 五区域同时展示，每个 setter 的独立替换、清空和恢复，自定义 `Kbd`                                                         |
| 外观对照         | 全部 variant、color、size、radius，none / sm / md / lg 阴影，auto / light / dark 主题                                    |
| 选择行为         | 非受控单选 / 多选、受控单选、受控多选确认 / 拒绝、最少一项、程序清空、已选且禁用、隐藏对勾、禁用动画、动态切换选择模式   |
| 子菜单与分组     | 八层左右展开、边缘连续折返、子菜单共享选择、内置箭头与后置区域共存，分组增量构建                                         |
| 关闭策略         | 默认点击关闭、连续选择保留、单项覆盖全局行为、宿主滚动关闭 / 保留对照                                                    |
| 尺寸与溢出       | 最小 / 最大宽度冲突、scroll / truncate、宽自定义控件、运行中改变宽度与溢出、每层独立纵向滚动                             |
| 自定义交互       | 输入框、按钮、滑块、下拉选项、数值框，Tab 切换及 Esc 返回                                                                |
| 动态内容与挂接   | 多来源禁用规则、按点击位置 set_items、打开时原地重建、add_item、attach / detach 恢复原生菜单、整串禁用开关               |
| 定位与键盘       | 文本光标定位、默认鼠标位置 / 显式位置的手动 popup、四个窗口角落避让、导航与关闭后焦点恢复                                |
| 信号             | about_to_show、opened、selection_changed、action、closed 的参数与发生顺序                                                |

`ContextMenu` 是不占布局的 `QObject`，可通过可选的 `parent` 指定生命周期所有者（例如 `ContextMenu(target=editor, parent=window)`）；`target` 自身不会自动成为菜单的所有者。不设置 `parent` 时，调用方需保留菜单引用。

- 目标控件自带右键菜单时（例如输入框的默认菜单），ContextMenu 会接管并屏蔽它，不会弹出两个。
- 一个菜单里勾选模式是统一的：要么都不可勾选，要么都是单选，要么都是多选，不支持"有的项能勾、有的项不能"。
- 同一时刻只会有一串 ContextMenu 在显示，弹出新的会先关掉旧的。
- `shortcut` 的字符串和数组都只作快捷键标注，不自动注册按键绑定；业务快捷键由应用自己管理。

## 设计说明

### 不用 Popover

ContextMenu 不基于 Popover，而是用一个专门的菜单窗口：

- Popover 贴的是控件，右键菜单贴的是一个点。
- 右键菜单围绕点击点选择四个角；Popover 按 placement 锚定控件，再尝试对向翻转。
- 子菜单和父菜单是一家人，点子菜单不能把父菜单关掉，而 Popover 的"点外面就关"只认自己。
- Popover 的箭头、遮罩、触发器缩放、滚动跟随，右键菜单一个都用不上。

本功能不修改 Popover 的实现或公共接口。Dropdown 的必要调整只涉及菜单公共计算的迁移，开合、定位和动画继续由原来的 Popover 负责。

### 视觉不会跑偏

菜单窗口直接复用已经存在的公共能力：

| 能力                             | 现有入口                                                           |
| -------------------------------- | ------------------------------------------------------------------ |
| 阴影档位、留白与绘制             | `core.shadow_paint`                                                |
| 单项 hover、选中、边框与文字配色 | `core.StatePalette`                                                |
| 弹层背景、圆角和菜单尺寸 token   | `themes.theme_values`、`RADIUS`、`DROPDOWN_SIZES`、`LISTBOX_SIZES` |
| 宿主关系、可用区域与越界量       | `_shared/overlays/bounds.py`                                       |
| 阴影留白的命中判断与事件穿透     | `_shared/overlays/hit_test.py`                                     |

ContextMenu 按自己的窗口结构组织绘制，不复制阴影算法或状态配色表，也不访问 Popover 的私有 mixin。按全局弹出点选屏幕等新需求若需要扩展共享入口，应保持原有调用契约，让 Popover 的现有行为不变。

主题和字体接入遵循现有组件契约：展示文字优先交给 `Text`；组件自身设置或度量字体时提供 `_apply_font()` 并登记到 `FontProvider`，字体变化后重算菜单尺寸。

### 和 Dropdown 共用代码

`_shared/menus/` 只放 Dropdown 与 ContextMenu 确实共用的菜单计算，例如内容高度与高度上限合成、菜单最小宽度及 `full` 圆角的档位映射。组件各自提供内容尺寸、可用空间与配置值，公共函数返回计算结果。

这些计算抽取后，Dropdown 和 ContextMenu 必须一起使用，删除 Dropdown 中被替代的旧实现。Dropdown 的内容高度应通过 `Listbox.visible_content_height()` 获取，不把读取 Listbox 私有布局的代码搬到共享层。

阴影、主题色和状态色继续使用上一节列出的现有入口，不另造一套 `_shared/menus` 外框或配色系统。Dropdown 的外框由 Popover 绘制，ContextMenu 自己绘制，两者复用相同底层绘制能力即可。

`_shared/menus/` 不导入 `components`、不创建 `Icon` / `Text` / `Kbd`、不读取组件私有字段，也不管理活动菜单链。菜单项、窗口、事件与焦点管理都留在各自组件内。

### 菜单项自己做

菜单项和菜单列表都由 ContextMenu 自己实现，不复用 `ListboxItem` / `Listbox`。区别在区域与交互：现有 Listbox 主文案和快捷键都是字符串，字符串图标走静态快照，不具备 `Icon` 控件的异步加载与自动刷新能力；菜单项也没有多层子菜单的交互模型。ContextMenu 需要五个独立区域、自定义控件交互和子菜单，因此在新组件内实现菜单项，不改造 Listbox 的现有内容模型。

菜单项从左到右是五个独立区域，末尾另有内置标记：

```
[icon] [start_widget] [content] [end_widget] [shortcut] [子菜单箭头 / 勾选对勾]
```

五个区域使用独立的内容和更新入口：`icon` 从图标名创建 `Icon`，`shortcut` 从字符串或数组创建提示，`start_widget` / `end_widget` 容纳自定义控件，`content` 容纳文案或控件。图标与快捷键的转换留在 ContextMenu 内，不放进 `_shared/menus/`，不修改 `Icon` 或 `Kbd` 的实现。区域同时存在时按图示顺序排列，不合并、不互相替换；箭头与对勾由组件在末尾管理。

外观仍和 Dropdown 对齐：尺寸档位、hover 变体、语义色、圆角、主题都取自同一套 token，所以两个组件并排看是同一套菜单。

### 一串菜单怎么管

从根菜单到当前子菜单是一条链，用一个栈记录：开一层压一层，关一层弹一层。`Esc` 只弹栈顶，点菜单外面清空整个栈。层数不设上限，窗口按需创建，也不预先给子菜单深度留位置。

本次会话保存初始的 `submenu_side`，每层另外记录自己相对父菜单的实际展开侧。新层优先沿用父层的实际方向，按「展开方向」的规则在每次越界时重新判断是否折返；箭头与左右键导航读取对应层已经采用的方向，不受更深层的再次折返影响。

每层是独立窗口，各自带滚动区，各自按可用高度截断；父菜单滚动时关闭其后代，不让子菜单脱离父项。跨层传递定位、焦点与关闭信息，不共用滚动条或滚动偏移。

### 生命周期与动态更新

- 悬停展开任务只对当前有效父项生效；换项、收起、滚动、重建菜单或销毁时取消任务，不能在整串关闭后又弹出子菜单。
- `about_to_show` 中的更新先完成，再布局和显示根菜单。已经展开时调用 `set_items()`，关闭子菜单、重建根视图并按原弹出点重新计算尺寸；焦点 key 仍有效且可用时保留，否则移到首个可用项。
- 禁用正在作为子菜单入口的项时，关闭它的后代并移动焦点；`set_is_disabled(True)` 关闭整串菜单。宿主窗口移动、缩放、隐藏、最小化或关闭时，同样关闭整串，下一次弹出重新定位。
- `opened` / `closed` 只描述整串菜单：新增或关闭子菜单不重复发这两个信号；重复关闭也不重复发 `closed`。新菜单替换旧菜单时，旧链先关闭，但不能通过恢复旧焦点打断新链。
- 销毁菜单时清理挂接记录、延迟任务、窗口和监听，不保留失效的 Qt 对象。若安装应用级事件过滤器，整串关闭时撤销，并提供供 `HeroSideUIProvider.teardown()` 调用的释放入口；接入 teardown 的对应消费者也一起更新。
- 应用退出时在 `QApplication.aboutToQuit` 阶段释放菜单窗口，保证延迟删除在主事件循环结束前完成；清理过程中不创建新的原生窗口句柄，并跳过已被 Qt 销毁的窗口。
- 菜单隐藏后清除本次会话的来源登记，缓存窗口保留 Qt 的弱临时宿主关系，使 Windows 后端能在宿主原生窗口销毁之前正确解绑 HWND owner；下一次弹出再绑定本次宿主。不能只在隐藏时清空 Qt 侧关系，否则 Windows 侧仍可能保留 owner，导致标题栏关闭路径出现 `External WM_DESTROY`。
