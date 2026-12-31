# 主题定制

`HeroSideUIProvider.setup()` 是创建组件前的一次性配置入口，用来确定全局色板、文字色、底色、圆角、阴影、字体、字号和交互开关；配置由所有组件按同一套取值读取，运行期的亮暗切换另见[亮暗模式](theme-provider.md)。

## 本页内容

- [主题定制](#主题定制)
  - [本页内容](#本页内容)
  - [快速开始](#快速开始)
  - [配置总览](#配置总览)
  - [默认取值](#默认取值)
    - [默认样式代码](#默认样式代码)
    - [默认色板](#默认色板)
    - [默认字色、底色、圆角与字号](#默认字色底色圆角与字号)
    - [默认阴影](#默认阴影)
  - [用法](#用法)
    - [色板 colors](#色板-colors)
    - [实色底文字色 color\_foreground](#实色底文字色-color_foreground)
    - [圆角 radius](#圆角-radius)
    - [底色与文字色](#底色与文字色)
    - [阴影 shadow](#阴影-shadow)
    - [字体与字号](#字体与字号)
    - [全局交互开关](#全局交互开关)
    - [组件局部配置](#组件局部配置)
    - [运行期主题切换](#运行期主题切换)
    - [从零配一套品牌主题](#从零配一套品牌主题)
    - [校验与告警](#校验与告警)
    - [生效规则与还原](#生效规则与还原)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [HeroSideUIProvider.setup 参数](#herosideuiprovidersetup-参数)
    - [相关方法](#相关方法)
    - [可选值](#可选值)
  - [相关文档](#相关文档)

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Button, HeroSideUIProvider, Text

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light", radius={"sm": 6, "md": 10, "lg": 16})

window = QWidget()
layout = QVBoxLayout(window)
layout.addWidget(Button("保存", color="primary", radius="md"))
layout.addWidget(Text("主题配置在创建组件前完成"))
window.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app`、`window` 与 `layout`；所有配置片段都应合并到启动时的同一次 `setup()` 调用中。

## 配置总览

`setup()` 的参数分成四组：颜色、形状、字体、交互。除布尔开关外，参数默认均为 `None`，省略即使用内置默认值。

| 参数                     | 影响范围                                             | 默认值                                      |
| ------------------------ | ---------------------------------------------------- | ------------------------------------------- |
| `theme`                  | 初始亮暗模式                                         | `auto`                                      |
| `colors`                 | 六个语义色的 50~950 色阶，供背景、边框与交互态取色   | 内置六个语义色系                            |
| `color_foreground`       | 实色底上的正文、图标与标题色                         | 内置实色底文字色                            |
| `radius`                 | `sm` / `md` / `lg` 三档圆角，组件的 `radius=` 读取它 | `sm=4`、`md=8`、`lg=14`                     |
| `background`             | 窗口底色                                             | 亮 `#FAFBFD` / 暗 `#0D0D0F`                 |
| `foreground`             | 默认文字与图标色                                     | 亮 `#11181C` / 暗 `#ECEDEE`                 |
| `content_background`     | Card 等内容区域底色                                  | 亮 `#FEFEFF` / 暗 `#18181B`                 |
| `popup_background`       | Popover、Tooltip、Toast 等弹出层底色                 | 亮 `#FEFEFF` / 暗 `#27272A`                 |
| `shadow`                 | 亮暗各 `sm` / `md` / `lg` 三档阴影                   | 内置多层阴影                                |
| `font_family`            | 正文字体                                             | 内置思源黑体                                |
| `mono_family`            | 代码字体                                             | 内置 Maple Mono                             |
| `font_size`              | `xs` / `sm` / `md` / `lg` / `xl` 五档字号            | `xs=10`、`sm=13`、`md=16`、`lg=19`、`xl=22` |
| `font_base_size`         | `font_size["md"]` 的简写                             | `16`                                        |
| `smooth_scroll`          | 全局平滑滚动                                         | `True`                                      |
| `scroll_style`           | 全局滚动条样式                                       | `True`                                      |
| `context_menu`           | 统一文本右键菜单                                     | `True`                                      |
| `context_menu_options`   | 统一文本菜单的外观与行为                             | 内置菜单选项                                |
| `filter_libpng_warnings` | 过滤 libpng 的已知 iCCP 配置警告                     | `True`                                      |

> 注意：`setup(app=None, ...)` 省略 `app` 时使用当前 `QApplication`；调用前没有应用实例会抛 `RuntimeError`。`setup()` 应在创建组件前调用，晚调用的取值配置会产生警告，已创建的组件需由应用显式刷新样式。

启动期一次性配置和运行期状态是两件事：`setup()` 定的是"取值"，`ThemeProvider` 管的是"当前用亮色还是暗色"。切换模式的入口见[亮暗模式](theme-provider.md)。

## 默认取值

不传主题参数时，`setup(app)` 使用下面这套默认取值；传了某个参数只覆盖对应部分，其余仍是这些值。

### 默认样式代码

下面这段**等价于 `HeroSideUIProvider.setup(app)` 的默认配置**，可以直接复制后改色值或档位，得到自己的主题；`font_family` 与 `mono_family` 省略即使用内置字体。

```python
import sys
from PySide6.QtWidgets import QApplication
from hero_side_ui import HeroSideUIProvider

app = QApplication(sys.argv)

DEFAULT_COLORS = {
    "default": [
        "#fafafa", "#f4f4f5", "#e4e4e7", "#d4d4d8", "#a1a1aa", "#71717a",
        "#52525b", "#3f3f46", "#27272a", "#18181b", "#09090b",
    ],
    "primary": [
        "#e6f1fe", "#cce3fd", "#99c7fb", "#66aaf9", "#338ef7", "#006FEE",
        "#005bc4", "#004493", "#002e62", "#001731", "#000c19",
    ],
    "secondary": [
        "#f2eafa", "#e4d4f4", "#c9a9e9", "#ae7ede", "#9353d3", "#7828c8",
        "#6020a0", "#481878", "#301050", "#180828", "#0c0414",
    ],
    "success": [
        "#e8faf0", "#d1f4e0", "#a2e9c1", "#74dfa2", "#45d483", "#17c964",
        "#12a150", "#0e793c", "#095028", "#052814", "#03140a",
    ],
    "warning": [
        "#fefce8", "#fdedd3", "#fbdba7", "#f9c97c", "#f7b750", "#f5a524",
        "#c4841d", "#936316", "#62420e", "#312107", "#191104",
    ],
    "danger": [
        "#fee7ef", "#fdd0df", "#faa0bf", "#f871a0", "#f54180", "#f31260",
        "#c20e4d", "#920b3a", "#610726", "#310413", "#19020a",
    ],
}

DEFAULT_COLOR_FOREGROUND = {
    "default": {"light": "#FEFEFF", "dark": "#D4D4D8"},
    "primary": {"light": "#FEFEFF", "dark": "#FEFEFF"},
    "secondary": {"light": "#FEFEFF", "dark": "#FEFEFF"},
    "success": {"light": "#FEFEFF", "dark": "#FEFEFF"},
    "warning": {"light": "#11181C", "dark": "#11181C"},
    "danger": {"light": "#FEFEFF", "dark": "#FEFEFF"},
}

DEFAULT_SHADOW = {
    "light": {
        "sm": [
            {"y": 0, "blur": 5, "color": "#020304", "opacity": 0.02},
            {"y": 2, "blur": 10, "color": "#020304", "opacity": 0.06},
            {"y": 0, "blur": 1, "color": "#020304", "opacity": 0.30},
        ],
        "md": [
            {"y": 0, "blur": 15, "color": "#020304", "opacity": 0.03},
            {"y": 2, "blur": 30, "color": "#020304", "opacity": 0.08},
            {"y": 0, "blur": 1, "color": "#020304", "opacity": 0.30},
        ],
        "lg": [
            {"y": 0, "blur": 30, "color": "#020304", "opacity": 0.04},
            {"y": 30, "blur": 60, "color": "#020304", "opacity": 0.12},
            {"y": 0, "blur": 1, "color": "#020304", "opacity": 0.30},
        ],
    },
    "dark": {
        "sm": [
            {"y": 0, "blur": 5, "color": "#020304", "opacity": 0.05},
            {"y": 2, "blur": 10, "color": "#020304", "opacity": 0.20},
            {"y": 0, "blur": 1, "color": "#FEFEFF", "opacity": 0.15, "inset": True},
        ],
        "md": [
            {"y": 0, "blur": 15, "color": "#020304", "opacity": 0.06},
            {"y": 2, "blur": 30, "color": "#020304", "opacity": 0.22},
            {"y": 0, "blur": 1, "color": "#FEFEFF", "opacity": 0.15, "inset": True},
        ],
        "lg": [
            {"y": 0, "blur": 30, "color": "#020304", "opacity": 0.07},
            {"y": 30, "blur": 60, "color": "#020304", "opacity": 0.26},
            {"y": 0, "blur": 1, "color": "#FEFEFF", "opacity": 0.15, "inset": True},
        ],
    },
}

HeroSideUIProvider.setup(
    app,
    theme="auto",
    colors=DEFAULT_COLORS,
    color_foreground=DEFAULT_COLOR_FOREGROUND,
    radius={"sm": 4, "md": 8, "lg": 14},
    background={"light": "#FAFBFD", "dark": "#0D0D0F"},
    foreground={"light": "#11181C", "dark": "#ECEDEE"},
    content_background={"light": "#FEFEFF", "dark": "#18181B"},
    popup_background={"light": "#FEFEFF", "dark": "#27272A"},
    shadow=DEFAULT_SHADOW,
    font_size={"xs": 10, "sm": 13, "md": 16, "lg": 19, "xl": 22},
    smooth_scroll=True,
    scroll_style=True,
    context_menu=True,
    filter_libpng_warnings=True,
)
```

> 注意：这段里的色阶与 `color_foreground` 必须成对出现；改动 `colors` 中某个色系时，`DEFAULT_COLOR_FOREGROUND` 里也要保留该色系的文字色。

### 默认色板

`colors` 默认提供六个语义色系，每系 `50` 到 `950` 共 11 档，色值均为 `#RRGGBB`。

| 档位 | `default` | `primary` | `secondary` | `success` | `warning` | `danger`  |
| ---- | --------- | --------- | ----------- | --------- | --------- | --------- |
| 50   | `#fafafa` | `#e6f1fe` | `#f2eafa`   | `#e8faf0` | `#fefce8` | `#fee7ef` |
| 100  | `#f4f4f5` | `#cce3fd` | `#e4d4f4`   | `#d1f4e0` | `#fdedd3` | `#fdd0df` |
| 200  | `#e4e4e7` | `#99c7fb` | `#c9a9e9`   | `#a2e9c1` | `#fbdba7` | `#faa0bf` |
| 300  | `#d4d4d8` | `#66aaf9` | `#ae7ede`   | `#74dfa2` | `#f9c97c` | `#f871a0` |
| 400  | `#a1a1aa` | `#338ef7` | `#9353d3`   | `#45d483` | `#f7b750` | `#f54180` |
| 500  | `#71717a` | `#006FEE` | `#7828c8`   | `#17c964` | `#f5a524` | `#f31260` |
| 600  | `#52525b` | `#005bc4` | `#6020a0`   | `#12a150` | `#c4841d` | `#c20e4d` |
| 700  | `#3f3f46` | `#004493` | `#481878`   | `#0e793c` | `#936316` | `#920b3a` |
| 800  | `#27272a` | `#002e62` | `#301050`   | `#095028` | `#62420e` | `#610726` |
| 900  | `#18181b` | `#001731` | `#180828`   | `#052814` | `#312107` | `#310413` |
| 950  | `#09090b` | `#000c19` | `#0c0414`   | `#03140a` | `#191104` | `#19020a` |

组件通过 `color=` 选色系，再由变体与状态决定取哪一档；改色阶时须同时给出该色系的 `color_foreground`。

### 默认字色、底色、圆角与字号

`color_foreground` 默认给出实色底上的正文、图标与标题色。

| 色系        | 亮色      | 暗色      |
| ----------- | --------- | --------- |
| `default`   | `#FEFEFF` | `#D4D4D8` |
| `primary`   | `#FEFEFF` | `#FEFEFF` |
| `secondary` | `#FEFEFF` | `#FEFEFF` |
| `success`   | `#FEFEFF` | `#FEFEFF` |
| `warning`   | `#11181C` | `#11181C` |
| `danger`    | `#FEFEFF` | `#FEFEFF` |

`background`、`foreground`、`content_background`、`popup_background` 默认按亮暗各给一个色值。

| 参数                 | 亮色      | 暗色      |
| -------------------- | --------- | --------- |
| `background`         | `#FAFBFD` | `#0D0D0F` |
| `foreground`         | `#11181C` | `#ECEDEE` |
| `content_background` | `#FEFEFF` | `#18181B` |
| `popup_background`   | `#FEFEFF` | `#27272A` |

| `radius` 档位 | 默认值 |
| ------------- | ------ |
| `sm`          | 4      |
| `md`          | 8      |
| `lg`          | 14     |

| `font_size` 档位 | 默认值 |
| ---------------- | ------ |
| `xs`             | 10     |
| `sm`             | 13     |
| `md`             | 16     |
| `lg`             | 19     |
| `xl`             | 22     |

正文字体默认内置思源黑体 VF，代码字体默认内置 Maple Mono；`theme` 默认 `auto`，`smooth_scroll`、`scroll_style`、`context_menu`、`filter_libpng_warnings` 默认均为 `True`。

### 默认阴影

`shadow` 默认按亮暗各给 `sm`、`md`、`lg` 三档，每档三层；表中每层为 `y` / `blur` / `opacity`，颜色统一为 `#020304`。

| 主题 / 档位 | 第一层        | 第二层         | 第三层                  |
| ----------- | ------------- | -------------- | ----------------------- |
| 亮 `sm`     | 0 / 5 / 0.02  | 2 / 10 / 0.06  | 0 / 1 / 0.30            |
| 亮 `md`     | 0 / 15 / 0.03 | 2 / 30 / 0.08  | 0 / 1 / 0.30            |
| 亮 `lg`     | 0 / 30 / 0.04 | 30 / 60 / 0.12 | 0 / 1 / 0.30            |
| 暗 `sm`     | 0 / 5 / 0.05  | 2 / 10 / 0.20  | 内描边 `#FEFEFF` / 0.15 |
| 暗 `md`     | 0 / 15 / 0.06 | 2 / 30 / 0.22  | 内描边 `#FEFEFF` / 0.15 |
| 暗 `lg`     | 0 / 30 / 0.07 | 30 / 60 / 0.26 | 内描边 `#FEFEFF` / 0.15 |

不传参数即可使用这套默认值，也可以读出当前值核对。

```python
import sys
from PySide6.QtWidgets import QApplication
from hero_side_ui import HeroSideUIProvider
from hero_side_ui.themes import HEROUI_COLORS
from hero_side_ui.themes.theme_values import get_font_sizes, get_shadow_layers

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app)

print(HEROUI_COLORS["primary"][500])
print(get_font_sizes())
print(len(get_shadow_layers("md", "light")))
```

> 注意：想固定查看某一套默认外观，可把 `theme="light"` 或 `theme="dark"` 传给 `setup()`；运行期切换见[亮暗模式](theme-provider.md)。

## 用法

### 色板 colors

`colors` 覆盖六个语义色系的色阶，可只写需要改的色系；色值用 `#RRGGBB`，色阶按 `50`、`100`、`200`、`300`、`400`、`500`、`600`、`700`、`800`、`900`、`950` 从浅到深排列。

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

| 色系        | 典型用途                 |
| ----------- | ------------------------ |
| `default`   | 中性色交互样式、未选中态 |
| `primary`   | 页面主操作               |
| `secondary` | 并列的次要操作           |
| `success`   | 成功、确认               |
| `warning`   | 需要注意的操作           |
| `danger`    | 删除、不可撤销           |

色阶支持三种写法：11 个色值的列表或元组、以色阶整数为键的字典、以及省略 `950` 的十档旧写法（会自动补齐 `950`）。

```python
HeroSideUIProvider.setup(
    app,
    colors={
        "success": {
            50: "#E8FAF0", 100: "#D1F4E0", 200: "#A2E9C1", 300: "#74DFA2",
            400: "#45D483", 500: "#17C964", 600: "#12A150", 700: "#0E793C",
            800: "#095028", 900: "#052814", 950: "#03140A",
        },
    },
    color_foreground={"success": "#FEFEFF"},
)
```

组件通过 `color=` 选择色系，通过状态与变体在色阶上取具体档位；未写 `color` 时按各组件默认值取 `default` 或 `primary`。`default` 色系控制中性色交互样式，窗口底色、卡片底色与弹出层底色由底色参数单独给出，不在色板里。

> 注意：改了某个色系的色阶，必须同时在 `color_foreground` 里给出该色系的文字色，否则校验直接失败。色阶不是从浅到深排列、或色值不是 `#RRGGBB`，也属于校验错误或告警。

### 实色底文字色 color_foreground

`color_foreground` 决定实色底上正文、图标和标题用什么颜色；单个色值表示亮暗主题共用，分主题配置时须同时写 `light` 和 `dark`。

```python
HeroSideUIProvider.setup(
    app,
    color_foreground={
        "primary": "#FEFEFF",
        "default": {"light": "#FEFEFF", "dark": "#D4D4D8"},
    },
)
```

需要按变体、状态或位置细分时，在主题下逐层配置。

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

| 层级 | 可用键                                                                                |
| ---- | ------------------------------------------------------------------------------------- |
| 主题 | `light`、`dark`                                                                       |
| 变体 | `solid`、`bordered`、`flat`、`light`、`faded`、`ghost`、`shadow`、`dot`、`underlined` |
| 状态 | `disabled`、`invalid`、`selected`、`focus`、`hover`，按此顺序查找                     |
| 位置 | `text`、`icon`、`title`、`description`、`label`、`label_resting`、`placeholder`       |
| 回退 | 主题、变体、状态层的 `default` 仅作用于 `text`、`icon`、`title`                       |

位置键可以写在变体或状态下，值为 `#RRGGBB`。占位符、标签、说明使用各自的位置键，禁用态使用 `disabled` 分支；未配置的位置沿用组件配色，实例上显式设置的文字色或图标色优先。

> 注意：未知键或错误层级抛 `ValueError`；没有组件读取的组合、以及字色与实色底对比度偏低的配置会产生警告。建议字色与对应实色的对比度不低于 4.5:1，依据见 [WCAG 2.1 对比度（最低）](https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html)。

### 圆角 radius

`radius` 提供 `sm`、`md`、`lg` 三个非负整数，组件的 `radius="md"` 等参数读取对应档位；`full` 档由组件按自身高度折算，不在配置里给值。

```python
HeroSideUIProvider.setup(app, radius={"sm": 6, "md": 10, "lg": 16})
layout.addWidget(Button("圆角 sm", color="primary", radius="sm"))
layout.addWidget(Button("圆角 lg", color="primary", radius="lg"))
```

> 注意：三档必须同时给出，且满足 `sm <= md <= lg`；值必须是非负整数，否则抛 `ValueError`。

### 底色与文字色

`background`、`foreground`、`content_background`、`popup_background` 各接受同时含 `light` 与 `dark` 的 `#RRGGBB` 字典，分别管窗口底色、默认文字色、卡片等内容区域的底色、弹出层底色。

```python
HeroSideUIProvider.setup(
    app,
    background={"light": "#FAFBFD", "dark": "#0D0D0F"},
    foreground={"light": "#11181C", "dark": "#ECEDEE"},
    content_background={"light": "#FEFEFF", "dark": "#18181B"},
    popup_background={"light": "#FEFEFF", "dark": "#27272A"},
)
```

| 参数                 | 用在哪些地方                                         |
| -------------------- | ---------------------------------------------------- |
| `background`         | 应用窗口底色，同时同步到 `QApplication` 的窗口调色板 |
| `foreground`         | 默认文字与图标色；`Text` 未传 `color` 时取它         |
| `content_background` | `Card` 等内容区域的底色                              |
| `popup_background`   | `Popover`、`Tooltip`、`Toast` 等弹出层的底色         |

悬停与选中背景仍取对应语义色阶，调整底色时可配套修改 `colors["default"]`。

> 注意：亮色下窗口底色、卡片底色、弹出层底色应一层比一层不暗（明度递增），否则层次会倒挂并产生警告；只写 `light` 或缺 `dark` 都会抛 `ValueError`。

### 阴影 shadow

`shadow` 按亮暗主题各给 `sm`、`md`、`lg` 三档，每档 1~4 层；组件的 `shadow=` 选择档位。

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

| 层字段    | 取值               | 说明               |
| --------- | ------------------ | ------------------ |
| `y`       | 数字               | 纵向偏移，逻辑像素 |
| `blur`    | 数字且 `>= 0`      | 模糊半径，逻辑像素 |
| `color`   | `#RRGGBB`          | 阴影颜色           |
| `opacity` | `0`~`1`            | 阴影不透明度       |
| `inset`   | 布尔，默认 `False` | 是否使用内侧描边   |

> 注意：每层必填 `y`、`blur`、`color`、`opacity`；含未知键、层数不在 1~4 之间、或缺 `light` / `dark` / 任一档位，都会抛 `ValueError`。布局内组件的阴影在本体外绘制，窗口和滚动视口边缘会裁剪阴影，外层布局需留出显示空间。

### 字体与字号

`font_family` 与 `mono_family` 接受已安装的字体名或 `.ttf`、`.otf`、`.ttc` 文件路径；`font_size` 提供五档字号，`font_base_size` 只改 `md`。

```python
HeroSideUIProvider.setup(
    app,
    font_family="Microsoft YaHei",
    mono_family="C:/fonts/MapleMono.ttf",
    font_size={"xs": 12, "sm": 14, "md": 16, "lg": 18, "xl": 20},
)
```

```python
HeroSideUIProvider.setup(app, font_base_size=18)
```

| 档位 | 默认值 | 用途               |
| ---- | ------ | ------------------ |
| `xs` | 10     | 辅助提示、角标     |
| `sm` | 13     | 次要说明、紧凑控件 |
| `md` | 16     | 正文与多数控件     |
| `lg` | 19     | 强调文字           |
| `xl` | 22     | 大标题             |

`font_family` 作用于正文与大多数组件，`mono_family` 作用于代码类显示（`CodeBlock`、`CodeEditor`）。五档字号经 `FontProvider` 同步到 `Text` 的字号档位与各组件预设；`Text` 的 `2xl` 及以上字号由组件自身定义，不受这五档约束。运行期更换正文字体使用 `FontProvider` 的 `set_family()`；`font_base_size` 会同步 `FontProvider` 的基准字号，二者都省略时保留该基准字号、五档字号恢复默认。

> 注意：`font_size` 必须同时给五档 8~28 的整数，且满足 `xs <= sm <= md <= lg <= xl`；`font_base_size` 与 `font_size` 同时提供时必须等于 `font_size["md"]`。相对字体路径按程序工作目录解析，字体不存在或加载失败抛 `ValueError`。

### 全局交互开关

`smooth_scroll`、`scroll_style`、`context_menu` 决定启动时激活哪些全局设施；关掉后可按需手动启用对应模块。

```python
from hero_side_ui import ContextMenuProvider, ScrollStyle, SmoothScroll

HeroSideUIProvider.setup(
    app,
    smooth_scroll=False,
    scroll_style=False,
    context_menu=False,
    context_menu_options={"variant": "flat", "size": "sm"},
    filter_libpng_warnings=False,
)

SmoothScroll.set_global_default(lines_per_step=5, duration=250)
ScrollStyle.instance().apply_global()
ContextMenuProvider.apply_global()
```

| 开关                     | 关闭后的表现                                                                              |
| ------------------------ | ----------------------------------------------------------------------------------------- |
| `smooth_scroll`          | 不安装全局平滑滚动；仍可对单个滚动控件调用 `SmoothScroll.attach()`                        |
| `scroll_style`           | 不注入全局滚动条样式；宿主可继续使用系统原生滚动条，也可调用 `ScrollStyle.apply_global()` |
| `context_menu`           | 不启用统一文本右键菜单；运行期可用 `ContextMenuProvider.apply_global()` 打开              |
| `filter_libpng_warnings` | 不过滤 libpng 的已知 iCCP 配置警告                                                        |

`context_menu_options` 可只覆盖部分选项，未写的沿用默认值。

```python
HeroSideUIProvider.setup(
    app,
    context_menu_options={"variant": "flat", "size": "sm", "max_width": 320},
)
```

| 选项                                   | 默认值    | 可用值                                               |
| -------------------------------------- | --------- | ---------------------------------------------------- |
| `variant`                              | `solid`   | `solid`、`bordered`、`flat`、`faded`、`light`        |
| `color`                                | `default` | 六个语义色名                                         |
| `size`                                 | `md`      | `sm`、`md`、`lg`                                     |
| `radius`                               | `md`      | `none`、`sm`、`md`、`lg`、`full`                     |
| `shadow`                               | `md`      | `sm`、`md`、`lg`，`none` 或 `None` 关闭              |
| `min_width`、`max_width`、`max_height` | `None`    | 正整数逻辑像素或 `None`，且 `min_width <= max_width` |
| `overflow`                             | `scroll`  | `scroll` 滚动查看，`truncate` 使用省略号             |
| `close_on_scroll`                      | `True`    | 外部滚动时是否关闭菜单                               |
| `disable_animation`                    | `False`   | 是否关闭淡入淡出动画                                 |

统一文本菜单支持右键、菜单键和 `Shift+F10`，动作按编辑器的只读、密码、禁用及撤销状态更新；单个控件可用 `ContextMenuProvider.set_policy()` 设 `native`、`disabled` 或 `auto`。

```python
from PySide6.QtWidgets import QLineEdit
from hero_side_ui import ContextMenuProvider, Input

field = Input(label="名称")
ContextMenuProvider.set_policy(field, "native")

native_edit = QLineEdit()
ContextMenuProvider.register(native_edit)
ContextMenuProvider.unregister(native_edit)
```

| 策略       | 效果                             |
| ---------- | -------------------------------- |
| `native`   | 恢复 Qt 原生菜单                 |
| `disabled` | 禁止菜单                         |
| `auto`     | 清除局部策略，继承最近祖先的设置 |

策略作用于控件及其后代。库内 `Text`、`Input`、`Textarea`、`CodeEditor` 等文本组件默认接入；普通 `QLabel`、`QLineEdit`、`QTextEdit`、`QPlainTextEdit` 通过 `register(widget)` 接入、`unregister(widget)` 撤销登记，`QLabel` 须启用文本选择。

运行期开关使用 `ContextMenuProvider.disable_global()` 与 `apply_global()`，已配置的菜单选项会保留；完全自定义的菜单见 [`ContextMenu`](../components/context_menu.md)。

> 注意：滚动设施按首次启动时的开关激活，运行期重复 `setup()` 不会重新激活；`context_menu` 每次调用都会更新开关。重复调用会关闭当前自动文本菜单并重设菜单选项。

### 组件局部配置

全局取值是组件的默认来源，组件仍可用自己的参数做局部覆盖。

```python
from hero_side_ui import Button, Card, Text

layout.addWidget(Button("删除", color="danger", variant="bordered", radius="sm"))
layout.addWidget(Card(shadow="lg"))
layout.addWidget(Text("操作失败", color="#C20E4D", size="sm"))
```

支持显式文字色的组件可单独设色；组件 `theme=` 决定它是否跟随全局亮暗切换，见[亮暗模式](theme-provider.md)。

### 运行期主题切换

`setup(theme=...)` 只定初始模式；应用运行中切换亮暗由 `ThemeProvider` 负责，取值配置不需要重新调用 `setup()`。

```python
from hero_side_ui import ThemeProvider, ThemeSwitcher

provider = ThemeProvider.instance()
provider.set_mode("dark")
provider.toggle()
provider.set_mode("auto")
layout.addWidget(ThemeSwitcher(size="md"))
```

组件默认 `theme="auto"` 跟随全局模式，显式 `theme="light"` 或 `theme="dark"` 固定该组件外观；用户可点击的切换入口见 [`ThemeSwitcher`](../components/theme_switcher.md)，完整模式与广播行为见[亮暗模式](theme-provider.md)。

### 从零配一套品牌主题

配一整套主题时，把所需参数合并进同一次 `setup()`，顺序按"色板与字色 → 底色 → 圆角 → 阴影 → 字体字号 → 开关"组织，便于核对彼此的约束。

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Button, Card, HeroSideUIProvider, Text

app = QApplication(sys.argv)

BRAND = [
    "#EFF6FF", "#DBEAFE", "#BFDBFE", "#93C5FD", "#60A5FA",
    "#3B82F6", "#2563EB", "#1D4ED8", "#1E40AF", "#1E3A8A", "#172554",
]

HeroSideUIProvider.setup(
    app,
    theme="auto",
    colors={"primary": BRAND},
    color_foreground={"primary": {"light": "#FEFEFF", "dark": "#FEFEFF"}},
    background={"light": "#FAFBFD", "dark": "#0D0D0F"},
    foreground={"light": "#11181C", "dark": "#ECEDEE"},
    content_background={"light": "#FEFEFF", "dark": "#18181B"},
    popup_background={"light": "#FEFEFF", "dark": "#27272A"},
    radius={"sm": 6, "md": 10, "lg": 16},
    font_family="Microsoft YaHei",
    font_size={"xs": 12, "sm": 14, "md": 16, "lg": 18, "xl": 20},
    smooth_scroll=True,
    scroll_style=True,
)

window = QWidget()
layout = QVBoxLayout(window)
layout.addWidget(Button("品牌主操作", color="primary", radius="md"))
layout.addWidget(Card())
layout.addWidget(Text("整套配置在创建组件前一次性完成", size="sm"))
window.show()

sys.exit(app.exec())
```

> 注意：`colors` 里出现的每个色系都要在 `color_foreground` 里有对应项；`background`、`foreground`、`content_background`、`popup_background` 都要同时写 `light` 与 `dark`。校验先于任何生效动作，任一项不合法时整体抛错，不会应用一半配置。

### 校验与告警

`setup()` 先校验全部参数，全部通过后才应用；错误一次列全，警告逐条输出。

```python
try:
    HeroSideUIProvider.setup(
        app,
        colors={"primary": ["#FFFFFF"]},
        radius={"sm": 2},
        font_size={"xs": 30, "sm": 14, "md": 16, "lg": 18, "xl": 20},
    )
except ValueError as error:
    print(error)
```

| 结果           | 触发条件                                                                                                                                                                                                     |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `ValueError`   | 未知色名、色阶档数或色值格式不对、缺 `color_foreground`、圆角或字号档位缺失与顺序错误、底色参数缺 `light`/`dark`、阴影键或层数不合法、字体不存在、`font_base_size` 与 `font_size["md"]` 不一致、菜单选项非法 |
| `RuntimeError` | 调用前没有 `QApplication` 实例                                                                                                                                                                               |
| 警告           | 色阶不是从浅到深、窗口底色/卡片底色/弹出层底色层次倒挂、字色与实色底对比度偏低、没有组件读取的字色组合、组件创建之后才应用主题参数                                                                           |

> 注意：警告不阻断配置生效；对比度与层次类警告只是提示视觉结果可能不理想。`setup()` 在组件创建之后才应用取值配置时，已创建的组件不会自动刷新。

### 生效规则与还原

重复调用 `setup()` 会重新应用色板、圆角、背景、阴影、代码字体和字号档位，省略项恢复默认；`theme` 与 `font_family` 省略时保留当前模式与正文字体。

```python
HeroSideUIProvider.setup(app, radius={"sm": 4, "md": 8, "lg": 14})
HeroSideUIProvider.setup(app)          # 取值类参数恢复默认，模式与正文字体保留
HeroSideUIProvider.teardown()          # 撤销应用级设施并恢复默认主题取值
```

`teardown()` 还原 `QApplication` 的窗口调色板、移除全局滚动条样式与平滑滚动、停止 libpng 警告过滤，并把主题取值恢复默认；可重复调用，之后可再次 `setup()`。

> 注意：`teardown()` 不改动已创建组件，也不还原已设置的正文字体，这两者继续由宿主管理。运行期切换亮暗模式不使用 `setup()`，见[亮暗模式](theme-provider.md)。

## 行为与边界

- `setup()` 只负责"取值"：色板、圆角、底色、阴影、字号等在创建组件前确定；运行期的模式变化由 `ThemeProvider` 广播给已注册组件。
- 六个语义色系的色阶是组件取色的共同来源，`color=` 选色系，变体与状态决定具体档位；实色底上的文字色由 `color_foreground` 单独给出。
- `background` 与 `foreground` 方向相反：前者是窗口底色，后者是文字色，亮暗主题下各自成对配置。
- 每次调用重新应用取值类参数，省略即恢复默认；菜单与滚动等全局设施按各自规则处理重复调用。
- 非法配置在生效前整体拒绝，错误一次列全；告警类问题只提示，不阻止启动。
- `teardown()` 撤销应用级设施，不触碰已创建组件与已设置的字体。

## API

### HeroSideUIProvider.setup 参数

| 参数                     | 类型                   | 默认值 | 说明                                        |
| ------------------------ | ---------------------- | ------ | ------------------------------------------- |
| `app`                    | `QApplication \| None` | `None` | 省略时取当前应用实例                        |
| `theme`                  | `str \| None`          | `None` | `auto` / `light` / `dark`，省略保留当前模式 |
| `colors`                 | `dict \| None`         | `None` | `{色名: 色阶}`，11 档或省略 `950` 的十档    |
| `color_foreground`       | `dict \| None`         | `None` | 实色底文字色，支持主题/变体/状态/位置层级   |
| `radius`                 | `dict \| None`         | `None` | `sm` / `md` / `lg` 三档非负整数             |
| `background`             | `dict \| None`         | `None` | `{"light": hex, "dark": hex}`               |
| `foreground`             | `dict \| None`         | `None` | 默认文字色                                  |
| `content_background`     | `dict \| None`         | `None` | Card 等内容区域底色                         |
| `popup_background`       | `dict \| None`         | `None` | 弹出层底色                                  |
| `shadow`                 | `dict \| None`         | `None` | 亮暗各三档，每档 1~4 层                     |
| `font_family`            | `str \| None`          | `None` | 正文字体名或字体文件路径                    |
| `mono_family`            | `str \| None`          | `None` | 代码字体名或字体文件路径                    |
| `font_size`              | `dict \| None`         | `None` | 五档字号                                    |
| `font_base_size`         | `int \| None`          | `None` | `font_size["md"]` 的简写                    |
| `smooth_scroll`          | `bool`                 | `True` | 全局平滑滚动                                |
| `scroll_style`           | `bool`                 | `True` | 全局滚动条样式                              |
| `context_menu`           | `bool`                 | `True` | 统一文本右键菜单                            |
| `context_menu_options`   | `dict \| None`         | `None` | 菜单外观与行为选项                          |
| `filter_libpng_warnings` | `bool`                 | `True` | 过滤 libpng 的已知 iCCP 配置警告            |

除 `app` 外均为仅关键字参数。

### 相关方法

| 方法                                                       | 所属类                | 说明                             |
| ---------------------------------------------------------- | --------------------- | -------------------------------- |
| `setup(app, **options)`                                    | `HeroSideUIProvider`  | 启动期一次性配置                 |
| `teardown()`                                               | `HeroSideUIProvider`  | 撤销应用级设施并恢复默认主题取值 |
| `instance()` / `peek()`                                    | `ThemeProvider`       | 取全局单例 / 取已存在单例        |
| `set_mode(mode)` / `toggle()`                              | `ThemeProvider`       | 运行期模式切换                   |
| `set_family(...)` / `set_base_size_px(...)`                | `FontProvider`        | 运行期字体与基准字号             |
| `set_global_default(...)` / `attach(...)` / `opt_out(...)` | `SmoothScroll`        | 平滑滚动全局默认与单个控件挂载   |
| `instance().apply_global()` / `remove_global()`            | `ScrollStyle`         | 全局滚动条样式开关               |
| `apply_global()` / `disable_global()` / `set_policy(...)`  | `ContextMenuProvider` | 统一文本菜单开关与局部策略       |

### 可选值

| 档位表                  | 取值                                                                                          |
| ----------------------- | --------------------------------------------------------------------------------------------- |
| `theme`                 | `auto` / `light` / `dark`                                                                     |
| 色系                    | `default` / `primary` / `secondary` / `success` / `warning` / `danger`                        |
| 色阶                    | `50` / `100` / `200` / `300` / `400` / `500` / `600` / `700` / `800` / `900` / `950`          |
| `radius`                | `sm` / `md` / `lg`                                                                            |
| `shadow` 档位           | `sm` / `md` / `lg`，`light` / `dark` 各一套                                                   |
| `font_size`             | `xs` / `sm` / `md` / `lg` / `xl`                                                              |
| `color_foreground` 变体 | `solid` / `bordered` / `flat` / `light` / `faded` / `ghost` / `shadow` / `dot` / `underlined` |
| `color_foreground` 状态 | `disabled` / `invalid` / `selected` / `focus` / `hover`                                       |
| `color_foreground` 位置 | `text` / `icon` / `title` / `description` / `label` / `label_resting` / `placeholder`         |

## 相关文档

- [亮暗模式](theme-provider.md)：模式选择、运行期切换、组件级覆盖与广播边界。
- [`Text`](../components/text.md)：字号与字重档位。
- [`ThemeSwitcher`](../components/theme_switcher.md)：带图标的切换按钮。
- [`ScrollShadow`](../components/scroll_shadow.md)：滚动边缘渐隐。
