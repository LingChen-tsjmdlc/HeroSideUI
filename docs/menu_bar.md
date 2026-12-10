# MenuBar 菜单栏

## 放在哪里

`MenuBar` 是 `QWidget`，可以放入 Qt 布局。使用 `Window.set_menu_bar()` 时由 Window 按风格摆放。

| 平台    | 使用 Window 菜单栏槽时的位置                                                     |
| ------- | -------------------------------------------------------------------------------- |
| Windows | 在标题栏里，位于左槽和中槽之间                                                   |
| Linux   | 在标题栏下方单独占一行，靠左排列，位于内容区上方                                 |
| macOS   | 分类进入屏幕顶部系统菜单栏，`leading` 和 `trailing` 有内容时显示在窗口标题栏下方 |

```text
[ 应用图标 + 窗口标题 ] [ 文件  编辑  视图  帮助 ] [ 中槽 ] [ 右槽 ] [ 最小化 / 最大化 / 关闭 ]
```

菜单栏槽接受任意 `QWidget`。槽为空时不占空间。Windows 的应用图标和默认窗口标题在左槽。菜单分类和自定义前后控件由 MenuBar 管理。

```text
[ 应用图标 + 窗口标题 ] [ 返回  前进   文件  编辑  视图   搜索 ] [ 中槽 ] [ 右槽 ] [ 窗口按钮 ]
                          └ leading ┘                     └ trailing ┘
```

上例中的「返回」「前进」和「搜索」都在同一个 Window 菜单栏槽内。要让搜索框位于标题栏中央，可以放进现有的中槽。[Window 标题栏插槽](window.md#它长什么样)

## 快速用法

```python
from hero_side_ui import MenuBar, MenuBarGroup, Window

menu_bar = MenuBar([
    MenuBarGroup(
        "file",
        "文件",
        items=[
            {"key": "open", "content": "打开…", "shortcut": "Ctrl+O"},
            {"key": "save", "content": "保存", "shortcut": "Ctrl+S"},
        ],
        access_key="F",
    ),
    MenuBarGroup(
        "edit",
        "编辑",
        items=[{"key": "undo", "content": "撤销", "shortcut": "Ctrl+Z"}],
        access_key="E",
    ),
])

# handle_action(group_key, item_key) 由应用提供。
menu_bar.action.connect(handle_action)
window = Window()
window.set_menu_bar(menu_bar)
```

嵌入已有页面时，用 `layout.addWidget(menu_bar)` 挂到页面布局。Windows 和 Linux 会直接在布局内绘制分类。macOS 上，当使用 Qt 的 Cocoa 平台插件时，菜单跟随该布局所属的顶层窗口进入系统菜单栏。两种放法使用同一套菜单数据和动作信号。

添加自定义控件时，可以在构造时传 `leading=navigation_widget` 和 `trailing=search_widget`，也可以随时用 `set_leading()` 和 `set_trailing()` 换掉它们。

## 构造参数

### MenuBar 参数

| 参数                | 类型                          | 默认     | 用途                                                                                                      |
| ------------------- | ----------------------------- | -------- | --------------------------------------------------------------------------------------------------------- |
| `groups`            | `Iterable[MenuBarGroup]`      | `()`     | 从左到右的分类。可以先创建空菜单栏，再调用 `set_groups()`                                                 |
| `leading`           | `QWidget \| None`             | `None`   | 放在第一个分类之前，例如返回和前进按钮                                                                    |
| `trailing`          | `QWidget \| None`             | `None`   | 放在最后一个分类或溢出按钮之后，例如搜索按钮                                                              |
| `size`              | `"sm" \| "md" \| "lg"`        | `"md"`   | 顶层分类的字号和留白。分类宽度随文字变化，高度受标题栏可用空间限制                                        |
| `theme`             | `"auto" \| "light" \| "dark"` | `"auto"` | 分类按钮和内置菜单的主题。默认随 HeroSideUI 主题切换                                                      |
| `window_shortcuts`  | `bool`                        | `True`   | Windows 和 Linux 下响应当前窗口的 `Alt`、`F10` 和分类访问键。设为 `False` 时，仍可用 Tab 聚焦菜单栏并操作 |
| `disable_animation` | `bool`                        | `False`  | 关闭内置按钮和菜单的过渡。自定义控件按自身配置运行                                                        |
| `parent`            | `QWidget \| None`             | `None`   | Qt 父控件。也可由布局或 Window 插槽接管                                                                   |

### MenuBarGroup

| 字段         | 类型                               | 默认   | 用途                                                                         |
| ------------ | ---------------------------------- | ------ | ---------------------------------------------------------------------------- |
| `key`        | `str`                              | 必填   | 分类标识，在同一菜单栏内唯一，例如 `"file"`                                  |
| `label`      | `str`                              | 必填   | 顶层按钮文字，例如 `"文件"`，也用于无障碍名称                                |
| `items`      | ContextMenu 支持的菜单项和分组序列 | `()`   | 分类下的命令和子菜单，可直接沿用 ContextMenu 的数据                          |
| `access_key` | `str \| None`                      | `None` | 单个英文字母或数字，大小写等价。例如 `"F"` 对应 `Alt+F`，按住 Alt 时显示键帽 |
| `enabled`    | `bool`                             | `True` | 分类是否允许展开。禁用时保留按钮并在键盘导航中跳过                           |

分类的 `key` 和 `label` 必须非空。重复分类键、重复访问键或非法参数抛出 `ValueError`。分类下可以使用相同的命令键，例如「文件」和「编辑」都提供 `"reset"`，动作信号会同时提供分类键与命令键。菜单项、分隔线、图标、子菜单和勾选复用现有数据模型。[ContextMenu 菜单项与分组](context_menu.md#五个独立区域)

## 运行时 API

### MenuBar API

| 方法                                           | 行为                                                                                                                                   |
| ---------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| `set_groups(groups)`                           | 更新整组分类。校验成功后关闭当前菜单，按新顺序刷新，复用同键分类的 ContextMenu 并更新其菜单项                                          |
| `menu(group_key) -> ContextMenu`               | 返回指定分类的菜单控制器，供调用方修改菜单项、勾选和禁用状态                                                                           |
| `set_group_enabled(group_key, enabled)`        | 启用或禁用分类。禁用正在展开的分类时立即关闭该菜单                                                                                     |
| `set_leading(widget)` / `set_trailing(widget)` | 设置菜单前后的自定义控件。传 `None` 移除，旧控件隐藏并解除父子关系，供调用方复用                                                       |
| `open_menu(group_key) -> bool`                 | 打开指定的窗口内分类。已经打开该分类时保持打开。成功返回 `True`。分类禁用、没有菜单项、菜单栏不可见或使用 macOS 系统菜单时返回 `False` |
| `close_menu()`                                 | 收起窗口内分类及其子菜单，或收起溢出列表。macOS 系统菜单由 AppKit 控制收起                                                             |
| `active_menu_key() -> str \| None`             | 返回当前展开的分类键。收起时为 `None`                                                                                                  |

接收 `group_key` 的方法找不到该分类时抛出 `KeyError`。同一个 QWidget 只能占用一个位置。需要按编辑器状态更新菜单时，可以用 `menu("edit").about_to_show` 在弹出前调用 `set_disabled_keys()`。勾选菜单同样可以通过该分类的 `set_selection_mode()`、`set_selected_keys()` 和 `selection_changed` 配置。弹出菜单默认使用 `sm`，可通过该分类的 `set_size()` 调整。[ContextMenu 公共方法与信号](context_menu.md#公共方法)

### Window

| 方法                                    | 行为                                                                                                |
| --------------------------------------- | --------------------------------------------------------------------------------------------------- |
| `set_menu_bar(widget: QWidget \| None)` | 通过独立的菜单栏槽挂载任意 QWidget。传 `None` 清空。旧控件的归属沿用 Window 现有槽位规则            |
| `menu_bar_widget() -> QWidget \| None`  | 读取当前菜单栏槽中的控件                                                                            |
| `set_title_text_visible(visible: bool)` | 设置标题栏默认标题控件是否显示标题文字。默认为 `True`。隐藏后保留应用图标以及 Qt 的 `windowTitle()` |

例如想采用「应用图标、文件、编辑」的布局，可以设置 `window.set_title_text_visible(False)`，再挂载 MenuBar。左槽放入自定义 QWidget 时，其内容由调用方决定。[Window 原有插槽 API](window.md#公共方法)

## 信号

| 信号                  | 参数                            | 触发时机                                                                                             |
| --------------------- | ------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `action`              | `group_key: str, item_key: str` | 激活可用的菜单命令。嵌套子菜单的叶子项也携带所属的顶层分类键                                         |
| `active_menu_changed` | `group_key: str \| None`        | 打开、切换或关闭分类时。窗口内菜单直接从「文件」切换到「编辑」只发送一次 `"edit"`。关闭时发送 `None` |

`access_key` 用于打开窗口内分类。Windows 和 Linux 菜单项的 `shortcut` 是提示文字。业务快捷键可由宿主用窗口级 `QAction` 或 `QShortcut` 绑定，和 `action` 信号调用同一个命令。

## Windows 和 Linux 的交互与布局

- **鼠标**。点击分类，从按钮下方左对齐打开菜单。点击同一分类收起。已经打开菜单时，移到另一个可用分类会切换。点击外部、窗口失活或关闭时收起菜单。
- **键盘**。单按 `Alt` 或按 `F10` 进入当前窗口的菜单栏。左右键切换可用分类，下键或 `Enter` 展开，`Alt+F` 等访问键直接打开对应分类。在菜单内，方向键优先处理子菜单导航，根层未处理的横向操作可以切换顶层分类。`Esc` 从当前子菜单逐层返回。关闭最后一层后，在焦点仍由菜单管理时恢复原焦点。前后自定义控件走正常的 Tab 顺序。
- **访问键提示**。开启 `window_shortcuts` 后，按住 `Alt` 时会在可用分类下方显示访问键。放进「…」的分类在列表里显示提示。松开 `Alt` 或切走窗口时收起提示。
- **窄窗口**。先压缩能省略的标题文字。分类放不下时，按从右到左的顺序收入末尾的「…」，保留原分类顺序。「…」显示分类列表，激活后打开同一个分类菜单。键盘访问键、程序调用也可以经由「…」定位隐藏分类。窗口控制按钮和其他标题栏槽按各自的尺寸约束布局，避免重叠。
- **外观**。分类沿用 `Button` 的 `flat`、`default` 色彩，平时显示文字，悬停或展开时显示背景高亮。子菜单用 ContextMenu 的竖排外观和主题。标题栏分类可点击，空白区域沿用 Window 拖动。

## macOS 系统菜单

- 每个窗口使用一个 MenuBar。显示窗口后，Qt 的 Cocoa 平台插件通过原生 `QMenuBar` 将分类交给系统。系统根据当前活动窗口选择要显示的菜单。
- 原生菜单支持文字、图标、分组、分隔线、禁用状态、勾选和子菜单。自定义菜单项请同时提供有意义的文字或描述。QWidget 区域、预览、主题和动画属于窗口内菜单。
- 系统负责菜单的打开、键盘跟踪和关闭。`window_shortcuts` 和 `access_key` 适用于窗口内分类。为了保持命令快捷键由应用统一管理，系统菜单省略模型里仅用于提示的 `shortcut` 字段。可用 `QShortcut` 或 `QAction` 实际绑定命令。
- 在系统菜单里选中命令后，由系统收起菜单。`close_on_select=False` 适用于窗口内菜单。
- 分类的 `about_to_show` 在系统准备显示该菜单时触发，参数为 `QPoint()`。可以在回调里更新该分类的禁用项、勾选或菜单项。跟踪过程中其他菜单模型的变更会在菜单收起后同步。
- `Window(system=...)` 控制窗口布局风格。系统菜单能力取决于实际 Qt 平台。`--system mac` 在 Windows 或 Linux 上只预览标题栏风格。

## 运行 Demo

```powershell
uv run ./examples/menu_bar/demo.py
uv run ./examples/menu_bar/demo.py --content
uv run ./examples/menu_bar/demo.py --system linux --theme dark
```

「文件」菜单可以新建文档、打开和保存 UTF-8 文件。「编辑」菜单支持撤销、复制和在子菜单中全选。「视图」菜单可切换自动换行和窗口标题。使用标题栏放置并缩窄窗口可以查看溢出菜单。macOS 上点击系统顶部的「文件」或「编辑」，再切到其他窗口查看菜单归属。
