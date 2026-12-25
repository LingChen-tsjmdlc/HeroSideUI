# 主题定制

在创建组件前，通过 `HeroSideUIProvider.setup()` 配置全局主题、字体和交互行为。

## 1. 基本用法

```python
from PySide6.QtWidgets import QApplication
from hero_side_ui import Button, HeroSideUIProvider

app = QApplication([])
HeroSideUIProvider.setup(app, theme="light", radius={"sm": 6, "md": 10, "lg": 16})

button = Button("保存", color="primary", radius="md")
button.show()
app.exec()
```

下文片段中的 `app` 为已创建的 `QApplication`。将所需参数合并到启动时的同一次 `setup()` 调用中。

## 2. 参数

除布尔开关外，以下参数默认均为 `None`。首次初始化的效果见表，重复调用规则见[生效规则](#4-生效规则)。

| 参数 | 初始效果 | 配置用途 |
| --- | --- | --- |
| `theme` | `auto` | `auto` 跟随系统，或固定为 `light`、`dark` |
| `colors` | 内置六个语义色系 | 背景、边框和交互色阶 |
| `color_foreground` | 内置实色底文字色 | 按主题、变体、状态配置文字与图标色 |
| `radius` | `sm=4`、`md=8`、`lg=14` | 圆角档位，逻辑像素 |
| `background` | 亮 `#FAFBFD` / 暗 `#0D0D0F` | 窗口底色 |
| `foreground` | 亮 `#11181C` / 暗 `#ECEDEE` | 默认文字色 |
| `content_background` | 亮 `#FEFEFF` / 暗 `#18181B` | Card 等内容面底色 |
| `popup_background` | 亮 `#FEFEFF` / 暗 `#27272A` | 弹层底色 |
| `shadow` | 内置 `sm`、`md`、`lg` 阴影 | 亮暗主题的多层阴影 |
| `font_family` | 内置思源黑体 | 正文字体名或文件路径 |
| `mono_family` | 内置 Maple Mono | 代码字体名或文件路径 |
| `font_size` | `xs=10`、`sm=13`、`md=16`、`lg=19`、`xl=22` | 五档字号，逻辑像素 |
| `font_base_size` | 16 | `font_size["md"]` 的简写 |
| `smooth_scroll` | 默认 `True` | 全局平滑滚动 |
| `scroll_style` | 默认 `True` | 全局滚动条样式 |
| `context_menu` | 默认 `True` | 统一文本右键菜单 |
| `context_menu_options` | 内置菜单选项 | 菜单外观与行为 |
| `filter_libpng_warnings` | 默认 `True` | 过滤 libpng 的已知 iCCP 配置警告 |

`setup(app=None, ...)` 省略 `app` 时使用当前 `QApplication`，没有应用实例时抛出 `RuntimeError`。

## 3. 配置

### 3.1 colors

支持 `default`、`primary`、`secondary`、`success`、`warning`、`danger`。可只覆盖部分色系，每个色系必须同时提供对应的 `color_foreground`。

```python
HeroSideUIProvider.setup(
    app,
    colors={
        "primary": [
            "#EFF6FF", "#DBEAFE", "#BFDBFE", "#93C5FD", "#60A5FA",
            "#3B82F6", "#2563EB", "#1D4ED8", "#1E40AF", "#1E3A8A",
            "#172554",
        ],
    },
    color_foreground={"primary": "#11181C"},
)
```

色阶依次为 `50`、`100`、`200`、`300`、`400`、`500`、`600`、`700`、`800`、`900`、`950`，使用 `#RRGGBB`。也接受同序元组或以色阶整数为键的字典。十档旧写法会自动补齐 `950`。

`default` 控制中性色交互样式。窗口、内容面和弹层底色分别由[背景参数](#34-背景与文字色)控制。

### 3.2 color_foreground

单个色值配置亮暗主题共用的实色底正文、图标和标题色。分主题配置时须同时写 `light` 和 `dark`。

```python
HeroSideUIProvider.setup(
    app,
    color_foreground={
        "primary": "#FEFEFF",
        "default": {"light": "#FEFEFF", "dark": "#D4D4D8"},
    },
)
```

变体、状态和位置放在主题下逐层配置。

```python
HeroSideUIProvider.setup(
    app,
    color_foreground={
        "primary": {
            "light": {"flat": {"default": "#1E40AF", "hover": "#172554"}},
            "dark": {"flat": {"default": "#BFDBFE", "hover": "#DBEAFE"}},
        },
    },
)
```

| 层级 | 可用键 |
| --- | --- |
| 主题 | `light`、`dark` |
| 变体 | `solid`、`bordered`、`flat`、`light`、`faded`、`ghost`、`shadow`、`dot`、`underlined` |
| 状态 | `disabled`、`invalid`、`selected`、`focus`、`hover`，按此顺序查找 |
| 位置 | `text`、`icon`、`title`、`description`、`label`、`label_resting`、`placeholder` |
| 回退 | 主题、变体、状态层的 `default` 仅作用于 `text`、`icon`、`title` |

位置键可写在变体或状态下，值为 `#RRGGBB`。占位符、标签、说明使用各自的位置键，禁用态使用 `disabled` 分支。未配置的位置沿用组件配色，实例显式文字或图标色优先。

组件读取各自支持的变体和状态。未知键或错误层级抛出 `ValueError`，没有组件读取的组合与低对比度配色会产生警告。

### 3.3 radius

提供 `sm`、`md`、`lg` 三个非负整数，满足 `sm <= md <= lg`。组件的 `radius="md"` 等参数读取对应档位。

```python
HeroSideUIProvider.setup(app, radius={"sm": 6, "md": 10, "lg": 16})
```

### 3.4 背景与文字色

四个参数各自接受包含 `light`、`dark` 的 `#RRGGBB` 字典。

```python
HeroSideUIProvider.setup(
    app,
    background={"light": "#FAFBFD", "dark": "#0D0D0F"},
    foreground={"light": "#11181C", "dark": "#ECEDEE"},
    content_background={"light": "#FEFEFF", "dark": "#18181B"},
    popup_background={"light": "#FEFEFF", "dark": "#27272A"},
)
```

悬停和选中背景仍取对应语义色阶，调整底色时可配套修改 `colors["default"]`。

### 3.5 shadow

`light`、`dark` 各提供 `sm`、`md`、`lg`，每档 1–4 层。

```python
HeroSideUIProvider.setup(
    app,
    shadow={
        "light": {
            "sm": [{"y": 1, "blur": 6, "color": "#020304", "opacity": 0.12}],
            "md": [{"y": 3, "blur": 12, "color": "#020304", "opacity": 0.16}],
            "lg": [{"y": 6, "blur": 20, "color": "#020304", "opacity": 0.20}],
        },
        "dark": {
            "sm": [{"y": 1, "blur": 6, "color": "#020304", "opacity": 0.24}],
            "md": [{"y": 3, "blur": 12, "color": "#020304", "opacity": 0.30}],
            "lg": [{"y": 6, "blur": 20, "color": "#020304", "opacity": 0.36}],
        },
    },
)
```

每层必填 `y`、`blur`、`color`、`opacity`。`y` 和 `blur` 为逻辑像素，`blur >= 0`，`color` 为 `#RRGGBB`，`opacity` 为 0–1。可选 `inset=True` 使用内侧描边，默认 `False`。组件的 `shadow="md"` 选择对应档位。

布局内组件的阴影在本体外绘制，窗口和滚动视口边缘会裁剪阴影，外层布局需留出显示空间。

### 3.6 字体与字号

`font_family`、`mono_family` 接受已安装字体名或 `.ttf`、`.otf`、`.ttc` 文件路径。相对路径按程序工作目录解析，字体不存在或加载失败时抛出 `ValueError`。

```python
HeroSideUIProvider.setup(
    app,
    font_size={"xs": 12, "sm": 14, "md": 16, "lg": 18, "xl": 20},
)
```

`font_size` 必须提供五档 8–28 的整数，满足 `xs <= sm <= md <= lg <= xl`。`font_base_size` 仅修改 `md`，其余档位使用默认值并校验顺序。两者同时提供时，`font_base_size` 须等于 `font_size["md"]`。

`Text` 的 `2xl` 及以上字号由组件定义。运行期更换正文字体见[FontProvider](font_provider.md)。

### 3.7 组件局部配置

组件的 `color`、`size`、`radius` 参数读取全局取值。支持显式文字色的组件可单独设色。

```python
from hero_side_ui import Button, Text

button = Button("删除", color="danger", variant="bordered", radius="sm")
message = Text("操作失败", color="#C20E4D")
```

### 3.8 运行期主题切换

```python
from hero_side_ui import ThemeProvider

provider = ThemeProvider.instance()
provider.set_mode("dark")
provider.toggle()
provider.set_mode("auto")
```

组件默认 `theme="auto"` 跟随全局模式。显式 `theme="light"` 或 `theme="dark"` 固定组件模式。用户可点击的切换入口见[ThemeSwitcher](theme_switcher.md)。

### 3.9 统一文本右键菜单

Text、Input、Textarea、CodeEditor 等文本组件默认接入统一菜单。`context_menu_options` 可只覆盖部分选项。

```python
HeroSideUIProvider.setup(
    app,
    context_menu_options={"variant": "flat", "size": "sm", "max_width": 320},
)
```

| 选项 | 默认值 | 可用值 |
| --- | --- | --- |
| `variant` | `solid` | `solid`、`bordered`、`flat`、`faded`、`light` |
| `color` | `default` | 六个语义色名 |
| `size` | `md` | `sm`、`md`、`lg` |
| `radius` | `md` | `none`、`sm`、`md`、`lg`、`full` |
| `shadow` | `md` | `sm`、`md`、`lg`，`none` 或 `None` 关闭 |
| `min_width`、`max_width`、`max_height` | `None` | 正整数逻辑像素或 `None`，`min_width <= max_width` |
| `overflow` | `scroll` | `scroll` 滚动查看，`truncate` 使用省略号 |
| `close_on_scroll` | `True` | 外部滚动时关闭菜单 |
| `disable_animation` | `False` | 关闭淡入淡出动画 |

支持右键、菜单键和 `Shift+F10`，动作按编辑器的只读、密码、禁用及撤销状态更新。

```python
from hero_side_ui import ContextMenuProvider, Input

field = Input(label="名称")
ContextMenuProvider.set_policy(field, "native")
```

`native` 恢复原生菜单，`disabled` 禁止菜单，`auto` 清除局部策略并继承最近祖先的设置。策略作用于控件及其后代。

普通 `QLabel`、`QLineEdit`、`QTextEdit`、`QPlainTextEdit` 通过 `register(widget)` 接入，`unregister(widget)` 撤销登记。`QLabel` 须启用文本选择。

运行期开关使用 `ContextMenuProvider.disable_global()` 和 `apply_global()`，已配置的菜单选项会保留。自定义菜单见[ContextMenu](context_menu.md)。

## 4. 生效规则

- `setup()` 应在创建组件前调用。晚调用的主题取值配置会产生警告，已有组件需由应用显式刷新样式。
- 每次调用重新应用色板、圆角、背景、阴影、代码字体和字号档位，省略项恢复默认。省略 `theme`、`font_family` 时保留当前模式与正文字体。
- `font_size` 或 `font_base_size` 会同步 `FontProvider` 的基准字号。二者都省略时保留该基准字号，五档字号恢复默认。
- 重复调用关闭当前自动文本菜单并重设菜单选项。运行期切换主题使用 `ThemeProvider`。
- 非法配置抛出 `ValueError`。`teardown()` 撤销应用级设施并恢复默认主题取值，已创建组件与已设置的正文字体继续由宿主管理。
