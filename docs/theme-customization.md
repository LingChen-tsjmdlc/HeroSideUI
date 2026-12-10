# 主题定制：颜色、圆角、阴影、字体与统一右键菜单

状态：设计已于 2026-11-16 确认，**代码已于 2026-11-16 实现完成**（实现中与设计的出入见第 10 节"实现记录"）。测试已写好但未运行，由项目维护者运行。仍有若干项待看真实窗口后定（见第 8 节），其余以本文为准。

## 1. 目标

默认设计语言是 HeroUI v2。用户可以在 `HeroSideUIProvider.setup()` 里直接改色板、圆角、底色、文字色、阴影和字体字号，不需要额外的配置文件。

统一文本右键菜单也在同一个 `setup()` 中配置：`context_menu` 控制自动接入，`context_menu_options` 设置菜单外观、宽高限制、滚动关闭与动画，详见第 3.9 节。

原则：

- 配置只写在 `setup()` 的调用处，不引入配置文件，也不提供 `default_values()` 这类读取默认值的新 API。
- 写了哪一组就必须把这一组写全，不自动生成、不补全。没写的组保持默认。
- 全部是 keyword-only 新参数，现有参数一个不动，旧调用不受影响。
- 只做启动时配置。组件创建之前调用 `setup`，组件创建时读到的就是新值。
- **默认值里不出现纯黑 `#000000` 和纯白 `#FFFFFF`**，一律略微偏一点点。纯黑纯白在屏幕上显得生硬，也和库整体的偏冷色调不搭。这条只约束库自己的默认值；用户自己写的值不受限制。

| 原来                    | 现在                                           | 用在哪                                       |
| ----------------------- | ---------------------------------------------- | -------------------------------------------- |
| `#FFFFFF`               | `#FEFEFF`（近白，带一丝冷调）                  | 亮色弹出层底；实色底上的字；暗色阴影的内描边 |
| `#000000`（字）         | `#11181C`（与默认文字色同一个值）              | warning 黄底上的字                           |
| `#000000`（阴影、遮罩） | `#020304`（近黑，比暗色窗口底 `#0D0D0F` 更暗） | 所有阴影的颜色、模态遮罩                     |

对比度几乎没变（白字：primary 4.66 变 4.62，secondary 7.15 变 7.10；warning 黑字 10.29 变 8.79，仍远高于 4.5）。三层底色的层级见 3.4 的“三层底色怎么搭”。

## 2. 参数总览

主题取值相关参数如下，另外提供 2 个统一文本右键菜单参数：

| 参数                     | 写法                                             | 默认                   | 管什么                                           |
| ------------------------ | ------------------------------------------------ | ---------------------- | ------------------------------------------------ |
| `colors`                 | `{色名: 色阶列表或字典}`                         | HeroSide 色板          | 6 个语义色系的 `50`–`950` 色阶，兼容旧版十档写法 |
| `color_foreground`       | `{色名: "#hex" 或 {"light","dark"}}`             | 近白字，warning 深色字 | 实色底上的文字 / 图标色                          |
| `radius`                 | `{"sm","md","lg"}` 整数 px                       | 4 / 8 / 14             | 三档圆角                                         |
| `background`             | `{"light","dark"}` hex                           | `#FAFBFD` / `#0D0D0F`  | 窗口底色                                         |
| `foreground`             | 同上                                             | `#11181C` / `#ECEDEE`  | 所有文字、图标默认色                             |
| `content_background`     | 同上                                             | `#FEFEFF` / `#18181B`  | 内容面底色（Card 等）                            |
| `popup_background`       | 同上                                             | `#FEFEFF` / `#27272A`  | 弹出层底色（Popover 等）                         |
| `shadow`                 | `{"light","dark"}` × `{"sm","md","lg"}` × 层列表 | 官方 HeroUI 三档       | 阴影                                             |
| `mono_family`            | 字体名或字体文件路径                             | 内置 Maple Mono        | 代码字体                                         |
| `font_size`              | `{"xs","sm","md","lg","xl"}` 整数 px             | 10 / 13 / 16 / 19 / 22 | 五档字号                                         |
| `font_family`（已有）    | 字体名或字体文件路径                             | 内置思源黑体           | 正文字体，新增路径写法与校验                     |
| `font_base_size`（已有） | 整数 px                                          | 16                     | 收敛为 `font_size["md"]` 的简写                  |
| `context_menu`           | `True` / `False`                                 | `True`                 | 是否自动接管库内文本组件的右键菜单               |
| `context_menu_options`   | 菜单选项字典或 `None`                            | ContextMenu 默认外观   | 统一文本菜单的外观、尺寸与行为，见 3.9           |

### 完整示例：全部写成默认值

下面是把所有参数都写出来的样子，**每一项的值就是库的默认值**：原样复制运行，界面和不传这些参数完全一样。要定制时，对着它改你要改的那一项，其余整段删掉即可（没写的参数自动用默认值）。

```python
HeroSideUIProvider.setup(
    app,
    theme="auto",                     # "auto" 跟随系统 | "light" | "dark"

    # ---- 统一文本右键菜单：省略字段使用默认值 ----
    context_menu=True,
    context_menu_options={
        "variant": "solid",
        "color": "default",
        "size": "md",
        "radius": "md",
        "shadow": "md",
        "min_width": None,
        "max_width": None,
        "max_height": None,
        "overflow": "scroll",
        "close_on_scroll": True,
        "disable_animation": False,
    },

    # 色板包含六个语义色系，每个按 50、100、200……900、950 排列。
    colors={
        "default":   ["#fafafa", "#f4f4f5", "#e4e4e7", "#d4d4d8", "#a1a1aa",
                      "#71717a", "#52525b", "#3f3f46", "#27272a", "#18181b", "#09090b"],
        "primary":   ["#e6f1fe", "#cce3fd", "#99c7fb", "#66aaf9", "#338ef7",
                      "#006FEE", "#005bc4", "#004493", "#002e62", "#001731", "#000c19"],
        "secondary": ["#f2eafa", "#e4d4f4", "#c9a9e9", "#ae7ede", "#9353d3",
                      "#7828c8", "#6020a0", "#481878", "#301050", "#180828", "#0c0414"],
        "success":   ["#e8faf0", "#d1f4e0", "#a2e9c1", "#74dfa2", "#45d483",
                      "#17c964", "#12a150", "#0e793c", "#095028", "#052814", "#03140a"],
        "warning":   ["#fefce8", "#fdedd3", "#fbdba7", "#f9c97c", "#f7b750",
                      "#f5a524", "#c4841d", "#936316", "#62420e", "#312107", "#191104"],
        "danger":    ["#fee7ef", "#fdd0df", "#faa0bf", "#f871a0", "#f54180",
                      "#f31260", "#c20e4d", "#920b3a", "#610726", "#310413", "#19020a"],
    },

    # ---- 实色底上的文字色：写一个 hex = 亮暗通用；写字典 = 亮暗分开 ----
    color_foreground={
        "default":   {"light": "#FEFEFF", "dark": "#D4D4D8"},
        "primary":   "#FEFEFF",
        "secondary": "#FEFEFF",
        "success":   "#FEFEFF",
        "warning":   "#11181C",
        "danger":    "#FEFEFF",
    },

    # ---- 圆角：三个都要写，单位 px ----
    radius={"sm": 4, "md": 8, "lg": 14},

    # ---- 底色与文字色：亮暗各一个 ----
    # 【建议】亮色三层：窗口底略灰，Card 和弹出层都是近白，层次交给阴影。
    #   原因：灰色填充（输入框、flat 按钮、悬停底色）取 default-100，放在近白上看得清；
    #   若把窗口底调得更深，填充会和窗口底撞色。暗色三层逐级变亮，没有这个问题。
    background={"light": "#FAFBFD", "dark": "#0D0D0F"},          # 窗口底色
    foreground={"light": "#11181C", "dark": "#ECEDEE"},          # 默认文字色
    content_background={"light": "#FEFEFF", "dark": "#18181B"},  # Card 等内容面
    popup_background={"light": "#FEFEFF", "dark": "#27272A"},    # 弹出层（亮色与 Card 同色，靠阴影和 1px 细线分开）

    # ---- 阴影：亮暗各三档，每档若干层，写法见 3.5 ----
    # 【建议】阴影色用近黑 #020304，必须比暗色窗口底 #0D0D0F 更暗，否则暗色下阴影完全看不见。
    # y = 向下偏移 px，blur = 模糊半径 px，opacity = 0~1，inset = 画在边框内侧
    shadow={
        "light": {
            "sm": [
                {"y": 0,  "blur": 5,  "color": "#020304", "opacity": 0.02},
                {"y": 2,  "blur": 10, "color": "#020304", "opacity": 0.06},
                {"y": 0,  "blur": 1,  "color": "#020304", "opacity": 0.30},
            ],
            "md": [
                {"y": 0,  "blur": 15, "color": "#020304", "opacity": 0.03},
                {"y": 2,  "blur": 30, "color": "#020304", "opacity": 0.08},
                {"y": 0,  "blur": 1,  "color": "#020304", "opacity": 0.30},
            ],
            "lg": [
                {"y": 0,  "blur": 30, "color": "#020304", "opacity": 0.04},
                {"y": 30, "blur": 60, "color": "#020304", "opacity": 0.12},
                {"y": 0,  "blur": 1,  "color": "#020304", "opacity": 0.30},
            ],
        },
        "dark": {
            "sm": [
                {"y": 0,  "blur": 5,  "color": "#020304", "opacity": 0.05},
                {"y": 2,  "blur": 10, "color": "#020304", "opacity": 0.20},
                {"y": 0,  "blur": 1,  "color": "#FEFEFF", "opacity": 0.15, "inset": True},
            ],
            "md": [
                {"y": 0,  "blur": 15, "color": "#020304", "opacity": 0.06},
                {"y": 2,  "blur": 30, "color": "#020304", "opacity": 0.22},
                {"y": 0,  "blur": 1,  "color": "#FEFEFF", "opacity": 0.15, "inset": True},
            ],
            "lg": [
                {"y": 0,  "blur": 30, "color": "#020304", "opacity": 0.07},
                {"y": 30, "blur": 60, "color": "#020304", "opacity": 0.26},
                {"y": 0,  "blur": 1,  "color": "#FEFEFF", "opacity": 0.15, "inset": True},
            ],
        },
    },

    # ---- 字体：字体名，或 .ttf / .otf 文件路径 ----
    font_family="Source Han Sans CN VF",   # 正文，内置思源黑体
    mono_family="Maple Mono NF CN",        # 代码，内置 Maple Mono

    # ---- 字号：五档，单位 px ----
    font_size={"xs": 10, "sm": 13, "md": 16, "lg": 19, "xl": 22},
)
```

只想改一两项时，只写那几项就行，例如只改主色和圆角：

```python
HeroSideUIProvider.setup(
    app,
    colors={"primary": ["#fff1f2", "#ffe4e6", "#fecdd3", "#fda4af", "#fb7185",
                        "#e11d48", "#be123c", "#9f1239", "#881337", "#4c0519"]},
    color_foreground={"primary": "#FEFEFF"},   # 改了色阶就必须同时写字色
    radius={"sm": 2, "md": 6, "lg": 10},
)
```

## 3. 各参数说明

### 3.1 colors

- 可以传 11 个 HEX 色值的列表，顺序为 `50`、`100`、`200`……`900`、`950`，也可以传以这些整数色号为键的字典。
- 色名只有 6 个：`default`、`primary`、`secondary`、`success`、`warning`、`danger`，不能新增色名。库里原有的 `neutral`（纯灰）色阶已删除，见本节末尾。
- 每个色系须提供原有的 10 档，色值用 `#RRGGBB`。省略 `950` 时，默认 `900` 搭配内置 `950`。自定义 `900` 时，库会将它的 RGB 通道减半并向上取整，为该色系补齐 `950`。
- 亮暗主题共用这套色阶。组件原有的暗色镜像仍使用 `50↔900`、`100↔800` 等映射。色阶从浅到深排列，顺序不符合时会给出警告。

**注意：`default`（灰色）比其他色影响大。**

`primary`、`secondary`、`success`、`warning`、`danger` 这 5 个色，只影响用到它们的组件。比如改 `primary`，只有蓝色按钮、蓝色链接这类东西会变。

`default` 不一样，它有两个身份：

1. 它是一个普通的颜色名，`Button color="default"` 就是用它。
2. 它还是全库所有"灰色"的来源：分隔线、边框、次要文字、占位文字、鼠标悬停（hover）的底色，都是从它取的。全库有 41 个文件直接用到它。

所以改 `default`，变的不只是灰色按钮，而是全库每一处灰色。比如你把它换成偏暖的灰，分隔线、边框、说明文字都会跟着变暖；换成偏蓝的灰，它们都会偏蓝。想让整个界面的灰调统一换味道，改它一处就够了；不想动这些，就别改它。

#### 怎么改 `default`

`default` 和 `primary` 一样配置在 `colors` 中，按 `50`、`100`、`200`……`900`、`950` 排列。窗口底色和默认文字色分别由 `background` 和 `foreground` 配置。

```python
HeroSideUIProvider.setup(
    app,
    colors={
        # 暖灰（Tailwind stone）
        "default": ["#fafaf9", "#f5f5f4", "#e7e5e4", "#d6d3d1", "#a8a29e",
                    "#78716c", "#57534e", "#44403c", "#292524", "#1c1917", "#0c0a09"],
    },
    # 改了 default 就必须写它的字色（3.2 的规则）
    color_foreground={"default": {"light": "#FEFEFF", "dark": "#D4D4D8"}},
)
```

`default` 的 11 档内置色值如下。

| 50        | 100       | 200       | 300       | 400       | 500       | 600       | 700       | 800       | 900       | 950       |
| --------- | --------- | --------- | --------- | --------- | --------- | --------- | --------- | --------- | --------- | --------- |
| `#fafafa` | `#f4f4f5` | `#e4e4e7` | `#d4d4d8` | `#a1a1aa` | `#71717a` | `#52525b` | `#3f3f46` | `#27272a` | `#18181b` | `#09090b` |

两点规则：

- 必须从浅到深排。分隔线和次要文字在暗色下靠镜像反转取色，排乱了暗色会反相。
- 改了它，必须同时写 `color_foreground` 里的 `default`，否则报错。

#### 改完 `default` 不会联动的东西

`default` 只管"灰色的色阶"。下面这些是各自独立的参数，**你改了 `default`，它们不会跟着变**：

| 参数                 | 管什么                 |
| -------------------- | ---------------------- |
| `background`         | 窗口最底层的背景色     |
| `foreground`         | 默认文字色             |
| `content_background` | Card 这类"面"的底色    |
| `popup_background`   | 弹出层的底色           |
| `color_foreground`   | 实色按钮上的字是黑是白 |

举个容易踩的例子：默认值下，暗色的 `content_background`（`#18181B`）恰好等于 `default` 的第 900 档。但改了 `default` 之后，它们是两回事：你把 `default` 换成暖灰，分隔线和说明文字会变暖，Card 的暗色底仍是冷的 `#18181B`。想要整套都是暖色，要自己把 `background`、`content_background`、`popup_background` 也一起改成暖色。这是"不自动生成、你自己写"的结果。

#### `neutral` 已删除

库里原来还有一组 `neutral`（纯灰），只给两处用：滚动条的默认颜色，和 Textarea 右下角的拖拽柄。它和 `default` 只差一点点（`default` 是微蓝的灰，`neutral` 是纯灰），却多出一个色名要用户去认，而且用户换了 `default` 之后，滚动条还停在纯灰上，对不上。所以删掉，这两处改用 `default`：

| 位置               | 原来                                     | 改为                                     | 颜色变化     |
| ------------------ | ---------------------------------------- | ---------------------------------------- | ------------ |
| 滚动条把手（亮色） | neutral 300 / 400：`#d4d4d4` / `#a3a3a3` | default 300 / 400：`#d4d4d8` / `#a1a1aa` | 极小，略偏蓝 |
| 滚动条把手（暗色） | neutral 700 / 600：`#404040` / `#525252` | default 700 / 600：`#3f3f46` / `#52525b` | 极小，略偏蓝 |
| Textarea 拖拽柄    | neutral 400 / 500：`#a3a3a3` / `#737373` | default 400 / 500：`#a1a1aa` / `#71717a` | 极小，略偏蓝 |

好处：用户改 `default` 灰调，滚动条和拖拽柄跟着变，整套灰统一。

删除要改的地方（全仓核查过）：

- `themes/colors.py`：删除 `neutral` 色阶和文件头注释里的说明。
- `core/scroll_style.py`：`VALID_COLORS` 去掉 `neutral`；全局默认色由 `"neutral"` 改为 `"default"`；相关注释更新。滚动条阴影边框的触发条件是"使用全局色"，不依赖 `neutral` 这个字符串，所以那套逻辑不用改。
- `components/textarea/_styling.py`：拖拽柄颜色改取 `default`；`_resize_grip.py` 里写着 `neutral-400` 的注释更新。
- `components/pagination/_constants.py`、`components/table/_constants.py`：`VALID_COLORS` 里的 `k != "neutral"` 过滤不再需要，去掉。
- `components/radio/_base.py`：`VALID_COLORS = tuple(HEROUI_COLORS.keys())` 现在会错误地接受 `color="neutral"`，删掉 `neutral` 后顺带修正。
- 文档：`scroll_style.md`、`textarea.md`、`text.md` 里提到 `neutral` 的地方；`code_block.md` 写着"代码区底色用 neutral-100 / neutral-800"，但代码实际取的是 `default` 的 50 / 900，文档本来就是错的，一并更正，`code_block.py` 里的两处 `neutral` 注释同步更正。
- 示例与测试：`examples/text/demo.py` 的色名列表去掉 `neutral`；`tests/core/test_scroll_style.py`、`tests/components/test_textarea.py` 里 `neutral` 的断言改为 `default` 的值。

**对外可见的不兼容变更**（发版说明里写明）：

- `ScrollStyle.set_color("neutral")` 以后抛 `ValueError`，改用 `"default"`。
- `Text(color="neutral-500")` 这类色名写法以后不再识别，改用 `"default-500"`。
- 滚动条把手、Textarea 拖拽柄的默认颜色有上表所列的极小变化。

### 3.2 color_foreground

指 solid 按钮、实色 Chip、Alert、Avatar、Toast 等"实色底上的文字 / 图标"的颜色。官方 HeroUI 按 500 档底色自动算黑字或白字，本库不自动算，改成显式配置。

| 色                                     | 亮色      | 暗色                                                  |
| -------------------------------------- | --------- | ----------------------------------------------------- |
| primary / secondary / success / danger | `#FEFEFF` | `#FEFEFF`                                             |
| warning                                | `#11181C` | `#11181C`                                             |
| default                                | `#FEFEFF` | `#D4D4D8`（暗色下 default 实色底用 700 档，不是 500） |

```python
color_foreground={
    "primary": "#FEFEFF",                                # 一个 hex：亮暗通用
    "default": {"light": "#FEFEFF", "dark": "#D4D4D8"},  # 字典：亮暗分开
}
```

规则：

1. **改了 `colors` 里某个色，就必须在 `color_foreground` 里写它**，否则报错。色阶一变，原来的白字可能就看不清，不能悄悄沿用。
2. 没改色阶的色保持上表默认；也允许只改字色不改色阶。
3. 只提示、不改写：用户写的字色与底色（500 档，暗色下的 default 用 700 档）对比度低于 4.5:1 时给警告，写明实际比值。**只检查用户传入的值，不检查库的默认值**：默认值里 success 白字只有 2.18:1、danger 4.11:1，本来就低于 4.5，这是 HeroUI 沿用至今的外观，不在本次改动范围。
4. 统一入口 `get_color_foreground(color, theme)`，所有位置改成走它。

#### 按变体、状态、位置细分

上面的写法只管"实色底上的字"。如果 flat、bordered 这类变体的字也要换，可以把 `light` / `dark` 写成对象，一层层往下细分：

```text
颜色 -> 主题（light / dark）-> 变体 -> 状态 -> 位置
```

每一层都可以直接写一个 `#RRGGBB`，也可以写成对象继续细分。没写到的地方，用上一层的 `default`；再没有，就是组件原来的颜色。

```python
color_foreground={
    "warning": {
        "light": {
            "solid": "#11181C",                   # 实色黄底上用近黑字
            "flat": {
                "default": "#5B3A00",             # flat 里没单独写的正文、图标、标题
                "hover": "#4A2F00",               # 悬停时换一个
                "placeholder": "#7A5C00",         # 占位符单独换
            },
            "bordered": "#5B3A00",
        },
        "dark": {
            "default": "#FFE08A",                 # 暗色整体用浅黄字
            "solid": "#11181C",                   # 但实色底（solid / shadow / ghost 悬停）上要用深色字
            "shadow": "#11181C",
            "ghost": {"hover": "#11181C"},
        },
    },
}
```

规则：

1. **旧写法含义不变。** 单个 hex 仍然只管"实色底上的字"（`solid`，和 `ghost` 悬停）。不写 `color_foreground` 的颜色，所有组件和以前一模一样。
2. 一侧写 hex、另一侧写对象可以混用；`light` 和 `dark` 必须同时写，两边各管各的。
3. 变体同名即共享：写 `"flat"` 对所有读 `flat` 的组件都生效。
4. `default` 只管 `text`、`icon`、`title` 三个位置。占位符、标签、说明文字不吃它，没单独写就保持原来的颜色。
   主题层的 `default` 会落到所有“没有单独写”的变体上，包括实色底的 `solid`、`shadow` 和 `ghost` 悬停。暗色下写了浅色的 `default`，记得给这几个变体单独写深色字。
5. 禁用状态只吃明确写给 `disabled` 的值，不吃 `default`。
6. 多个状态同时成立时，先查 `disabled`，再 `invalid`、`selected`、`focus`、`hover`。
7. 灰色（`default`）在 Tabs、分页、日历、列表行、Popover、Tooltip 里不读这些配置，因为它们的灰色底是浅色。
8. 实例上明确传入的颜色（如 `Icon(color=...)`、`Button(icon_color=...)`）优先于配置。

可以写的名字：

| 层   | 名字                                                                                      |
| ---- | ----------------------------------------------------------------------------------------- |
| 变体 | `solid` `bordered` `flat` `light` `faded` `ghost` `shadow` `dot` `underlined`             |
| 状态 | `hover` `focus` `selected` `invalid` `disabled`                                           |
| 位置 | `text` `icon` `title` `description` `label` `label_resting` `placeholder`、另有 `default` |

名字写错、写在不对的层（比如在主题层直接写 `hover`）会报错，一次列出所有问题。

哪些组件读哪些名字（写了没有任何组件读的组合会给警告，只要有一个组件读就是合法的）：

| 组件                                                                                           | 变体                                       | 状态                          | 位置                                                                                |
| ---------------------------------------------------------------------------------------------- | ------------------------------------------ | ----------------------------- | ----------------------------------------------------------------------------------- |
| Button                                                                                         | solid bordered flat light faded ghost      | hover disabled                | text icon                                                                           |
| Chip                                                                                           | solid bordered light flat faded shadow dot | 无                            | text icon                                                                           |
| Badge                                                                                          | solid flat faded shadow                    | 无                            | text                                                                                |
| Alert                                                                                          | solid bordered flat faded                  | 无                            | title description icon                                                              |
| Toast                                                                                          | solid bordered flat                        | 无                            | title description icon（关闭按钮、进度条跟图标）                                    |
| Input、NumberInput、Select、Autocomplete、Textarea、DateInput、TimeInput、DatePicker、InputOtp | flat faded bordered underlined             | invalid                       | text placeholder label label_resting description（InputOtp 只有 text、placeholder） |
| Listbox、Dropdown 的行                                                                         | solid shadow flat bordered faded light     | hover focus selected disabled | title                                                                               |
| Table 的行（选中行按 flat 读）                                                                 | flat                                       | selected                      | title                                                                               |
| Avatar、Calendar、Pagination、Tabs、Checkbox、Switch、Popover、Tooltip、Slider                 | 当作 solid                                 | selected（选中的那种）        | text icon                                                                           |

警告的样子：对比度过低时，`setup()` 发出一条汇总的警告，中文在上、英文在下：

```text
有 2 处配色对比度过低：当前亮色模式下，warning 颜色 浅底（flat）变体 正文位置对比度是 4.21，推荐 4.5 对比度。当前暗色模式下，warning 颜色 未单独设置的 solid、shadow 变体 正文位置对比度是 1.58，推荐 4.5 对比度。
2 color pair(s) with too low contrast: In light mode, ...
```

多条时按亮色、暗色分句，同一句里用分号连起来。想拿到结构化的清单（比如做自己的界面），用 `hero_side_ui.core._foreground_config` 里的 `collect_foreground_issues` 和 `format_contrast_report`，`examples/foreground/demo.py` 就是这么用的。

检查规则：只检查你写的值，只提示不改写。字色与它所在的背景对比度不足会警告（正文、标题、说明、标签、占位符 4.5:1，图标 3:1），禁用和出错状态不检查；背景按变体取：实色取 500 档，`flat`、`light` 把 500 按透明度叠在窗口底色上，`faded` 取 default 的 100 / 800，输入框取各自的底色，其余取窗口底色。

另外，Toast 的 `solid` 变体里 success 色的字，默认是深色（绿底用浅字看不清）；你写了 `color_foreground["success"]` 之后，才改读你的配置。

### 3.3 radius

- 组件的 `radius="lg"` 是档位名，永远不变；`setup` 里的 `"lg": 10` 是这个档位的像素值。名字固定、数值可配，不存在"预设档冲突"。
- `sm`、`md`、`lg` 三个必须全写，值是非负整数，要求 `sm <= md <= lg`。
- `none` 恒为 0，`full` 按高度动态算，两者不可配。
- 内部的 `no/small/medium/large` 长名别名现在是 import 时复制的字符串，必须随之同步。

### 3.4 四个面与文字色

写法一致：`{"light": "#RRGGBB", "dark": "#RRGGBB"}`，亮暗都要写。

| 参数                 | 含义                                       | 谁在用                                                                                 |
| -------------------- | ------------------------------------------ | -------------------------------------------------------------------------------------- |
| `background`         | 窗口底色，页面最底层                       | `ThemeProvider` 同步到 `QApplication` 的 `Window` 调色板                               |
| `foreground`         | 所有文字、图标的默认色，含 `Text` 默认字色 | 所有组件；`ThemeProvider` 同步到 `WindowText`                                          |
| `content_background` | 内容面，浮在窗口上的"面"                   | Card、Toast、Radio 卡片、Accordion、Drawer、Calendar 头部                              |
| `popup_background`   | 弹出层，浮在内容面上的层                   | Popover、Tooltip、Slider 浮标，以及基于 Popover 的 Dropdown、Select、Autocomplete 弹层 |

要点：

- `content_background` 对应官方 content1；官方 content2~4 是 hover、层叠用的，仍从 `default` 色阶取，不开放。
- `popup_background` 是桌面端的有意偏离：官方 Popover 与 Card 同色，本库暗色下弹层比 Card 亮一档，贴在 Card 上才分得出层级。不叫 `overlay`，官方里它是模态遮罩的 `#000`。
- 暗色下层级靠"窗口底 < 内容面 < 弹层"逐级变亮，改暗色值时三个要一起看。
- Card 暗色底原来是 `default[900]`，改后走 `content_background`：默认值相同，但此后不再跟随 `default` 色阶，一个来源、一个入口。
- 所有文字统一用 `foreground`，不做"每层各自的前景色"。

#### 三层底色怎么搭（窗口底 → Card → 弹出层）

**先说结论（建议）：亮色三层这样定，层次交给阴影，不靠底色。**

| 主题         | 窗口底    | Card      | 弹出层    | 靠什么分开                                                              |
| ------------ | --------- | --------- | --------- | ----------------------------------------------------------------------- |
| 亮色（建议） | `#FAFBFD` | `#FEFEFF` | `#FEFEFF` | 窗口与 Card：略灰对近白，加阴影；Card 与弹出层：同色，靠阴影和 1px 细线 |
| 暗色         | `#0D0D0F` | `#18181B` | `#27272A` | 底色逐级变亮                                                            |

暗色窗口底由库原来的 `#0B0D12`（带青蓝，色相 268°）改为 `#0D0D0F`（色相 286°），与 Card、弹出层、`default` 灰阶的边框和悬停色统一到同一个灰调上，整体不再偏青蓝。明度几乎不变。实现时 `theme_provider.py` 里写着“偏冷一点 `#0B0D12`”的注释和值一起改掉。

这和原版 HeroUI 的思路一致：原版亮色下三层都是同一个纯白，分层全靠阴影。我们只是把纯白换成近白，并保留库原来略灰的窗口底。

**为什么亮色不靠底色分层。** 库里输入框、灰色按钮、悬停底色这些"灰色填充"，亮色下都取 `default-100`（`#f4f4f5`）。它要看得清，所在的底色就不能和它太近：

| 灰填充放在哪 | 底色                                | 明度差（3 以上才清楚） |
| ------------ | ----------------------------------- | ---------------------- |
| Card 上      | `#FEFEFF`（建议）                   | 3.5                    |
| 窗口上       | `#FAFBFD`（建议）                   | 2.4                    |
| 窗口上       | `#F1F3F6`（曾试过的新默认，已放弃） | **−0.4**，几乎隐形     |
| 窗口上       | `#E9ECF1`（方案 A）                 | 2.9，勉强              |

想用底色把三层都拉开，窗口底就得降到跟灰填充撞色；想避免撞色，就要把全库 24 处灰填充改深（方案 B），输入框整体变重，外观变动太大。所以沿用原版思路。

**这个建议的代价，直说：** 亮色下 Card 上弹出的层和 Card 是同一个颜色，只靠阴影和 1px 细线分开。如果你在意"颜色必须分得开"，可改选：

- 方案 A：窗口底降到 `#E9ECF1`，弹出层额外加描边。窗口与 Card 更分明，但输入框在窗口上偏弱（2.9）。
- 方案 B：窗口底 `#F1F3F6`、Card `#F8F9FB`、弹出层 `#FEFEFF`，同时把灰填充改成 `default-200`。三层颜色都不同，但输入框整体变深。

对比页面见 `.workbuddy/scratch/light_scheme_compare.py`（五列：原版 HeroUI、近白原版、库旧默认、A、B）。

暗色没有这个问题：暗色下三层明度差是 4.7 和 7.4，靠底色就够。暗色的阴影本来就只能"若隐若现"，窗口底已接近黑，阴影最多压暗到 0；官方暗色也是靠 1px 白色内描边表现边缘，不靠阴影。

改这三个值时，规则是：**从底往上，每一层都不能比下一层更暗**（允许相等）。用户写错顺序时只给警告，不报错。

Toast 该算哪一层，见第 8 节。

### 3.5 shadow

#### 数据格式

阴影和圆角一样是全库公共的配置。官方 HeroUI 的阴影每档是 3 层叠加（远处柔光、近处投影、1px 边线），所以每档是"层列表"：

```python
shadow={
    "light": {
        "sm": [
            {"y": 0, "blur": 5,  "color": "#020304", "opacity": 0.02},
            {"y": 2, "blur": 10, "color": "#020304", "opacity": 0.06},
            {"y": 0, "blur": 1,  "color": "#020304", "opacity": 0.30},
        ],
        "md": [...], "lg": [...],
    },
    "dark": {"sm": [...], "md": [...], "lg": [...]},
}
```

规则：

1. 亮暗分开，各 `sm/md/lg` 三档都要写全。阴影色可配（每层有 `color`）。
2. 每档 1 到 4 层；每层 `y`（下偏移）、`blur`（CSS 模糊半径）、`color`、`opacity`（0 到 1）。
3. 可选 `"inset": True`，表示画在边框内侧的 1px 描边（暗色默认值用它）。
4. `none` 恒为无阴影。不支持 x 偏移和 spread（官方默认值都是 0）。
5. 组件的 `shadow="md"` 是档位名，永远不变；Card、Image、Kbd、Popover、Tooltip、Toast、Slider 浮标、Switch 滑块共用这一套值。

#### 默认值（取自官方 HeroUI `default-layout.ts`）

每项依次为 `y / blur / opacity`，外阴影统一用近黑 `#020304`，暗色的 inset 层用近白 `#FEFEFF`。

| 档  | 亮色                               | 暗色                                     |
| --- | ---------------------------------- | ---------------------------------------- |
| sm  | `0/5/.02`、`2/10/.06`、`0/1/.30`   | `0/5/.05`、`2/10/.20`、inset `0/1/.15`   |
| md  | `0/15/.03`、`2/30/.08`、`0/1/.30`  | `0/15/.06`、`2/30/.22`、inset `0/1/.15`  |
| lg  | `0/30/.04`、`30/60/.12`、`0/1/.30` | `0/30/.07`、`30/60/.26`、inset `0/1/.15` |

#### 为什么要统一并换渲染

现状没有公共阴影，有 6 处互不相干：

| 位置                     | 格式                               | 备注                                        |
| ------------------------ | ---------------------------------- | ------------------------------------------- |
| `CARD_SHADOWS`           | offset_y / blur / opacity          | 注释写"对齐 shadow-small"                   |
| `IMAGE_SHADOWS`          | 同上                               | 数值与 Card 不同                            |
| `KBD_SHADOW`             | 同上                               | 注释写"与 Card sm 同源"，实际是复制了一份数 |
| `POPOVER_SHADOWS`        | layers / blur / offset_y / alpha   | 多层叠加，Tooltip 也用它                    |
| `TOAST_SHADOWS`          | 同 Popover 格式                    | 数值与 Popover 不同                         |
| Slider 浮标、Switch 滑块 | 模块常量 / 写死 `QColor(0,0,0,35)` | 不在任何表里                                |

Chip、Button 的 `shadow` 变体是带色阴影，由语义色派生，不在此列；ScrollShadow 是渐隐遮罩，不是阴影。

现有 lg 阴影质量差，根因在画法（代码分析，尚未在屏幕上复核），换数值解决不了：

1. Card 用一圈圈放大的圆角矩形叠出模糊，每圈 alpha 取整。lg 最大 alpha 约 30，分到 15 圈上每圈只有 2 左右，取整后是一层层台阶，不是平滑渐变，衰减也不是高斯。
2. 外扩预留 `blur/2 + offset + 2`，lg 只有 25px，30px 的模糊尾巴被截断。
3. 官方 lg 是三层、最大 `0 30px 60px`；本库 lg 只有一层 `blur 30, offset 8`，体量差一倍。

#### 渲染方案

统一渲染函数 `paint_shadow(painter, rect, radius, layers)` 与 `shadow_margin(layers)`，放在 `core/shadow_paint.py`。模糊只在缓存未命中时发生，每次绘制只是贴图：

| #   | 做法                                                           | 作用                                                                  |
| --- | -------------------------------------------------------------- | --------------------------------------------------------------------- |
| 1   | 一档的所有层预合成一张图                                       | 绘制成本不随层数增加                                                  |
| 2   | "挖空本体"烘焙进缓存图，运行时不设裁剪路径                     | 抗锯齿裁剪原来占单次绘制约 65%；半透明本体下也不透出阴影，与 CSS 一致 |
| 3   | 九宫格拉伸：本体够大时，一张固定图切成 4 角 + 4 边拼出任意尺寸 | 缩放、动画不重新模糊                                                  |
| 4   | 缓存键 = 档位层内容 + 圆角 + 像素密度                          | 同档位全库共用；高分屏分别缓存                                        |
| 5   | 按字节限额的 LRU，默认 32MB                                    | lg 在 2 倍屏下单张近 3MB，按张数管不住内存                            |
| 6   | 暗色内描边用一次 1px 描边绘制                                  | 避免每次做路径相减                                                    |

九宫格最小本体边长 `t = 2 × (max(圆角, 模糊 + |y|) + 2)`，小于它时按实际尺寸整张合成并缓存。三档的 `t`：sm 32px、md 68px、lg 184px。模糊用 Qt 自带实现，不新增依赖（项目没有 numpy）；Qt 模糊半径 × 0.45 ≈ CSS 的 σ，是实测标定的系数。

#### 实测数据（离屏环境，不是真实窗口）

| 项目                             | 原型第一版 | 当前方案                                                     |
| -------------------------------- | ---------- | ------------------------------------------------------------ |
| 单次绘制，md、120×70             | 0.178 ms   | 0.025 ms                                                     |
| 单次绘制，md、400×300 / 1200×800 | 未测       | 0.076 / 0.166 ms                                             |
| 120 个面板整屏重绘（亮色）       | 42 ms      | 14 ms，其中阴影净增约 0.05 ms/个                             |
| 缩放动画，60 个面板每帧都变尺寸  |            | 13 ms/帧；逐控件 `QGraphicsDropShadowEffect` 为 23 ms/帧     |
| 冷启动合成一档                   |            | 1 倍屏 sm 1.3 / md 3.2 / lg 14.7 ms；2 倍屏 2.9 / 10 / 47 ms |
| 九宫格与整张合成的差异           |            | 最大 alpha 差 5/255，本体内 alpha 为 0                       |

说明：`QGraphicsDropShadowEffect` 在"内容不变的静态重绘"里并不慢（Qt 会缓存），选九宫格的理由是尺寸变化和动画时不重新模糊，以及 effect 会把整棵子树离屏渲染、破坏子控件自带的 effect（如 Button 的按压缩放）。缩放动画的 13 ms 含面板自身的绘制，未单独拆出阴影。

已知限制：

- 本体小于 `t`（如 lg 小于 184px）又带尺寸动画时，每个新尺寸要合成一次，2 倍屏下 lg 约 47ms 会掉帧。小控件应使用 sm 或 md。不影响静态显示和位移动画。
- 首次出现某档位有一次性冷启动成本，在 `setup()` 里预热当前主题三档。
- 窗口拖到不同缩放的显示器上，会各合成一次。

#### 阴影不占布局位置

现状：阴影留白算进控件自身尺寸，档位越大留白越大，卡片间距随档位变大，也没法与无阴影控件边缘对齐。CSS 的 box-shadow 不占位置，本库对齐这一点。

| 控件类型                                         | 做法                                                                                                                                                                                                                               |
| ------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 在布局里的控件（Card、Image 等）                 | 控件尺寸就是本体尺寸。阴影由附着的 `ShadowLayer` 绘制：挂在目标最近的“裁剪边界”（滚动区视口或窗口）下、叠在目标上方的透明覆盖层，不进布局，鼠标穿透，几何 / 显隐 / 层级跟随目标（监听 Move / Resize / Show / Hide / ZOrderChange） |
| 独立浮窗（Popover、Tooltip、Toast、Slider 浮标） | 本身是透明顶层窗口，留白在窗口内、不参与布局；只把留白换成统一的 `shadow_margin`                                                                                                                                                   |
| Kbd                                              | 同 Card：挂一个兄弟阴影层（sm 档）                                                                                                                                                                                                 |

`ShadowLayer` 的边界，与 CSS `overflow` 一致：包着目标的普通容器不裁阴影，只有滚动区视口和窗口裁（贴窗口边的卡片那一侧会被截断，需给外层留边距）；本体区域在缓存图里已挖空，阴影盖在目标上方也不会遮住它；同一窗口里相邻卡片的阴影会轻微落在邻居边缘上，和 CSS 里“后面的元素盖住前面的阴影”略有不同，差别很小。

受影响最大的是 Card（外层布局四周留 `shadow_margin`，外壳 = 内容 + 2×留白；Table 外壳复用 Card，同受影响）和 Image（wrapper = 图片 + 留白）。**Card 内部凡依赖"外壳 = 内容 + 留白"的代码（`resizeEvent`、尺寸提示、磨砂快照、按压缩放）都要核对，这是整个重构风险最高的一处。**

原型：`.workbuddy/scratch/shadow_prototype.py`（临时文件，实现时以它为基础，之后移除）。

外观变化（已确认）：Card、Image、Kbd、Popover、Tooltip、Toast 全部共用官方默认值，外观比现在更接近官方，浮层阴影体量变大，lg 变化最明显。

### 3.6 字体与字号

开放三项：正文字体、代码字体、字号档位。字重、行高、字距、`2xl` 及以上的标题字号、hinting 不开放（原因见 3.8）。

#### 现状

1. `font_base_size` 几乎不起作用：它只在"不传字号"时给 `make_qfont` 当默认值，`Text` 的 `SIZE_MAP` 写死，各组件字号写在各自预设里。
2. 字号零碎：预设共 126 个字号条目，有 10、11、12、13、14、15、16、18、19 九种取值。
3. 代码字体另成一套：`_shared/code/font.py` 默认内置 Maple Mono，失败回退 Consolas；Markdown 行内代码又单独写死 `Consolas`。

#### 设计

**字号档位：xs 10 / sm 13 / md 16 / lg 19 / xl 22，步长 3。** 依据是视觉判断：组件 `sm / md / lg`（13 / 16 / 19）层级更分明，与现有 Button 一致，经多人看过对比图后确定。

- 档位名与 `Text(size=...)`、组件的 `size=` 同名。全库统一，没有"档位加偏移"，各组件字号直接取档位；用户把 `sm` 改成 14，所有 `sm` 档文字一起变。
- 规则同 `radius`：五档全写，整数 px，要求 `xs <= sm <= md <= lg <= xl`，范围 8 到 28。`2xl`~`9xl`（24~128）保持常量。
- 与官方的关系：官方只有 `tiny 12 / small 14 / medium 16 / large 18` 四档（步长 2）。本库是桌面端修正，数值不同。想要官方数值的用户写：`font_size={"xs": 12, "sm": 14, "md": 16, "lg": 18, "xl": 20}`，用户文档要给出这一行。

`Text` 的默认字号随档位变化，这是对外可见的破坏性变更：

| `Text(size=...)` | 现在 | 默认之后 | 变化 |
| ---------------- | ---- | -------- | ---- |
| `xs`             | 12   | 10       | −2   |
| `sm`             | 14   | 13       | −1   |
| `md`             | 16   | 16       | 不变 |
| `lg`             | 18   | 19       | +1   |
| `xl`             | 20   | 22       | +2   |

库当前是 v0.8.1，未到 1.0，接受该变更；发版说明里写明，并给出上面的一键还原配置。

**字体：** `font_family`、`mono_family` 的值可以是已安装的字体名，也可以是 `.ttf` / `.otf` 文件路径（存在则先注册再使用，随应用分发字体、不依赖对方电脑是否安装）。字体名不存在或文件注册失败时报错并写明原因，不再静默回退。`mono_family` 取代 `_shared/code/font.py` 的内置默认逻辑和 Markdown 写死的 `Consolas`，CodeBlock、CodeEditor、Markdown 行内代码统一从它取（Kbd 用的是正文字体，不属于代码字体），默认仍是内置 Maple Mono。换成非内置的 `font_family` 后字重路由失效（见 `font_provider.md`），用户文档要写明。

**`font_base_size`：** 收敛为 `font_size["md"]` 的简写。只传它时只改 `md` 档并校验单调；与 `font_size` 同时传且不一致则报错。这是行为变化：以前几乎无效，现在会带动全库 `md` 档文字。

#### 已知限制：100% 缩放下小字号汉字的笔画粗细不匀

16px 的思源黑体一条笔画只有约 1.15 个物理像素，屏幕只能画整数像素，所以同一个字里有的横画实、有的虚。这是像素网格的限制，不是 bug：关闭 hinting（现状）保住了笔画真实厚度，但各笔画落在不同的亚像素位置；打开 hinting 则吸附成 1px 或 2px，更不均。抗锯齿方式（LCD 或灰度）、字体引擎都不改变结论。

实测（Windows、100% 缩放，样本为"正三王工士"的横画）：发虚笔画占比 10px 85%、12px 36%、13px 62%、14px 23%、16px 31%、19px 及以上 0%。缩放 150% 以上基本均匀。

处理：**暂不处理，文档注明。** 建议高分屏用户使用 125% 以上缩放。本方案的 `xs 10` 和 `sm 13` 恰好落在 100% 缩放下最不均的字号上，选定字号档位时要知道这一点。

#### 预设吸附结果（已按预设逐项统计）

现有预设 126 条字号，吸附到最近档位后，**69 条变化、57 条不变，预设里每条变化都恰好 1px**。

| 现有   | 10  | 11  | 12  | 13  | 14  | 15  | 16  | 18  | 19  |
| ------ | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 吸附到 | 10  | 10  | 13  | 13  | 13  | 16  | 16  | 19  | 19  |
| 变化   | 0   | −1  | +1  | 0   | −1  | +1  | 0   | +1  | 0   |

变化较多的组件（变化条数 / 总条数）：Input 8/15、Textarea 8/15、Listbox 7/9、Accordion 5/9、Progress 5/12、Table 4/6、Slider 4/9，其余 1 到 3 条。预设里的 `500`、`600` 是字重，不参与吸附。

### 3.7 不由参数控制的颜色

按下表归位，不新增参数。原则：**中性色全部从 `default` 色阶派生，语义色全部从对应色阶取，组件里不允许写 hex 字面量。**

| 颜色                      | 归属                                                                                       |
| ------------------------- | ------------------------------------------------------------------------------------------ |
| 分隔线、边框、快捷键边框  | `default` 色阶（现状已是）                                                                 |
| 次级文字、占位文字、label | `default` 色阶（见 5.1）                                                                   |
| hover / 按下色            | `default` 色阶派生（官方 content2~4 也是如此）                                             |
| 选区高亮底                | `primary[500]` 加透明度（现状已是）                                                        |
| 模态遮罩                  | 恒为黑色透明度，不可配（官方 overlay 是 `#000`，这里按“默认值不用纯黑”改用近黑 `#020304`） |
| 焦点环                    | 取 `primary[500]`（实现前先查各组件现状）                                                  |
| 代码高亮配色              | 另一套语法配色，不在本次范围                                                               |

hover 色的一处影响：`state_palette.py` 里菜单 hover 色按"暗色弹层底 = `#27272a`"标定，默认的 `popup_background` 暗色值恰好等于 `default[800]`。用户把 `popup_background` 或 `content_background` 改得明显偏离时，hover 色可能不协调，可通过改 `default` 色阶来调。用户文档写一句说明，代码不动。

### 3.8 不开放的项

| 项                          | 原因                                                                 |
| --------------------------- | -------------------------------------------------------------------- |
| 字重                        | 6 档与内置字体的物理 instance 一一对应，开放只会配出看不出区别的档位 |
| 行高                        | Qt 标签的行高由字体度量决定，没有 CSS 那种独立的 line-height         |
| 字距                        | 本库没有字距属性，中文场景几乎不用                                   |
| `2xl`~`9xl`                 | 标题级字号，由使用方显式传 `Text(size=...)`                          |
| hinting                     | 全局固定关闭，是渲染质量决策                                         |
| 模态遮罩色、disabled 透明度 | 不是风格偏好                                                         |

### 3.9 统一文本右键菜单

Text、Input、Textarea、CodeEditor，以及复用它们的 NumberInput、Autocomplete、CodeBlock、Markdown 等组件，默认自动使用库内 ContextMenu。无需逐个挂接：

```python
HeroSideUIProvider.setup(
    app,
    theme="auto",
    context_menu=True,
    context_menu_options={
        "variant": "flat",
        "color": "primary",
        "size": "sm",
        "radius": "lg",
        "shadow": "lg",
        "max_width": 320,
        "overflow": "truncate",
        "close_on_scroll": True,
        "disable_animation": False,
    },
)
```

`context_menu_options` 只写需要调整的项，未写的使用默认值：

| 选项                | 默认值      | 可用值与含义                                                                 |
| ------------------- | ----------- | ---------------------------------------------------------------------------- |
| `variant`           | `"solid"`   | `solid` / `bordered` / `flat` / `faded` / `light`，菜单项交互变体            |
| `color`             | `"default"` | `default` / `primary` / `secondary` / `success` / `warning` / `danger`       |
| `size`              | `"md"`      | `sm` / `md` / `lg`                                                           |
| `radius`            | `"md"`      | `none` / `sm` / `md` / `lg` / `full`                                         |
| `shadow`            | `"md"`      | `sm` / `md` / `lg`；`"none"` 或 `None` 关闭外框阴影                          |
| `min_width`         | `None`      | 菜单主体最小宽度，正整数 px；None 使用尺寸档位的默认宽度                     |
| `max_width`         | `None`      | 每层主体最大宽度，正整数 px；None 仅受可用区域限制                           |
| `max_height`        | `None`      | 每层主体最大高度，正整数 px；None 仅受可用区域限制                           |
| `overflow`          | `"scroll"`  | `scroll` 在超宽菜单项上用滚轮横向滚动，隐藏横向滚动条；`truncate` 显示省略号 |
| `close_on_scroll`   | `True`      | 外部区域滚动时是否关闭菜单；菜单内部滚动仍用于查看内容                       |
| `disable_animation` | `False`     | 是否关闭菜单淡入淡出动画                                                     |

同时设置最小和最大宽度时，`min_width` 不能大于 `max_width`。未知字段、错误类型和非法取值会在 `setup()` 生效前统一报错。

顶层 `shadow={...}` 定义三档阴影如何绘制，菜单选项中的 `shadow="lg"` 选择使用哪一档；顶层 `radius={...}` 定义圆角像素值，菜单选项中的 `radius="lg"` 选择档位。菜单主题跟随顶层 `theme`。

#### 生效范围与局部策略

这组选项作用于自动文本菜单。手动创建的 `ContextMenu(...)` 继续由实例参数配置，显式 `attach()` 优先。`context_menu=False` 将文本菜单交回原有 Qt 处理；若希望某个组件完全不出现菜单，可设置局部 `disabled` 策略：

```python
from hero_side_ui import ContextMenuProvider

ContextMenuProvider.set_policy(my_input, "disabled")  # 禁止右键菜单
ContextMenuProvider.set_policy(my_input, "native")    # 使用原生菜单
ContextMenuProvider.set_policy(my_input, "auto")      # 清除局部覆盖，继承默认策略
```

可以直接传入 Input、Textarea 等复合组件，策略会向内部编辑器继承，以最近的显式覆盖为准。策略不会修改控件的 `contextMenuPolicy()`，已有的 `NoContextMenu`、`PreventContextMenu`、`CustomContextMenu` 优先保留。

重复 `setup()` 会关闭当前自动菜单，并替换全局菜单选项；未传的选项恢复默认，下次打开使用新配置。`teardown()` 同样恢复菜单选项默认值。运行期间仅调用 `apply_global()` / `disable_global()` 切换开关时保留已配置的选项。

#### 自动接入范围

| 组件                                        | 菜单行为                                          |
| ------------------------------------------- | ------------------------------------------------- |
| Text、Title、Body、Caption 等 Text 派生组件 | 可选择时提供复制、全选；`selectable=False` 不接入 |
| Input、Textarea、CodeEditor                 | 复用实际编辑器的 Qt 标准动作                      |
| NumberInput、Autocomplete                   | 复用内部 Input 的菜单                             |
| CodeBlock、Markdown                         | 内部可选择 Text 自动接入；选区以纯文本复制        |
| Select                                      | 保持展示输入框原有的禁用菜单策略                  |

其他组件只要复用了已登记的文本控件，同样自动获得文本菜单。动态创建或重建的控件无需额外扫描。组件在未显式 setup 时自动初始化，也采用默认启用策略。普通原生 Qt 控件需要显式登记后才接入。

#### 编辑动作与触发方式

编辑菜单依次为“撤销、重做 / **复制、粘贴、剪切、删除** / 全选”，两处斜线对应分割线。快捷键提示沿用平台的 Qt 快捷键，删除明确显示 `Delete`；实际按键继续由编辑器处理。

每次打开时重新获取动作与可用状态：未选中文字时禁用复制/剪切，剪贴板不可粘贴时禁用粘贴，没有编辑历史时禁用撤销/重做。只读编辑器保留 Qt 提供的复制和全选，密码模式沿用 Qt 的复制与剪切限制。Text 全选支持富文本、中文和表情，复制结果不包含 HTML 标签。

可以右键打开，也可以聚焦后按菜单键或 `Shift+F10`。键盘触发时优先贴近编辑光标。淡入淡出、主题、边缘避让、外部点击关闭和焦点恢复复用现有 ContextMenu。

#### 使用自定义菜单

已有的 `ContextMenu.attach()` 优先于自动文本菜单，无需另行关闭全局功能：

```python
from hero_side_ui import ContextMenu

menu = ContextMenu(
    target=my_input,
    items=[{"key": "inspect", "content": "查看业务信息"}],
    parent=my_input,
)
menu.action.connect(handle_action)

# 解除挂接或销毁自定义菜单后，自动文本菜单恢复。
menu.detach(my_input)
```

保留菜单实例，或设置 Qt 父对象以管理生命周期。显式菜单对自己的触发区域负责，不受自动菜单的局部策略影响。自定义菜单的完整接口见 [ContextMenu](context_menu.md)。

#### 原生文本控件与运行期开关

```python
# 运行期间切换开关，不丢失已经配置的全局菜单选项。
ContextMenuProvider.disable_global()
ContextMenuProvider.apply_global()

# 可选：让项目自己的 Qt 文本控件接入同一套菜单。
ContextMenuProvider.register(my_qt_line_edit)
ContextMenuProvider.unregister(my_qt_line_edit)
```

`register()` 支持 QLabel、QLineEdit、QTextEdit、QPlainTextEdit 及其子类；QLabel 仍需启用文本选择标志。登记与局部策略使用弱引用，不延长控件生命周期。

`teardown()` 移除自动路由并释放自动菜单，保留控件登记和局部策略供再次 setup 使用。菜单组件仅在首次实际触发时加载。

#### 交互示例

```powershell
uv run python examples/context_menu/demo_text.py
```

示例包含默认文本、富文本、普通/只读/密码/禁用 Input、多行与代码编辑器、复合组件、全局选项、局部策略、自定义菜单挂接与解除、动态创建控件。窗口、文字、表单、按钮、主题切换与滚动区域均使用 HeroSideUI 控件。

## 4. 生效规则

1. **先校验、后生效。** 任何一项不合法，整个 `setup` 抛一个 `ValueError`，一次列出所有问题，不会出现配置一半生效。
2. **幂等。** 每次调用 `setup` 都先把全部主题取值还原为默认值，再应用本次参数，多次调用不叠加；没写的参数回到默认值。`teardown()` 同样还原。
3. **时机。** 在 `ThemeProvider` 初始化之前应用，首屏底色就是对的。`ThemeProvider._sync_app_palette` 改为读 `background` / `foreground`。
4. **原地改写。** `HEROUI_COLORS`、`RADIUS` 原地改；其余取值存进统一的主题取值模块。组件运行时读，不在 import 时缓存。
5. **阴影缓存。** `setup` 应用阴影配置时清空缓存，并预热当前主题三档。
6. **晚调用警告。** `theme_values` 模块记录"是否已被读取过"；已读取后才调用 `setup`，说明已有组件按旧值画过了，给一次警告：已有组件不会刷新。不用 `ThemeProvider` 的注册数判断，它只统计 `theme="auto"` 的组件。
7. **显式优先。** `setup` 配的是组件外观默认值；用户在组件上显式传的颜色、字号（如 `Text(color="#ff0000")`）永远优先。

## 5. 现状与改造清单

### 5.1 文字色

没有统一来源，各组件自己写死，有三套值：

| 亮 / 暗               | 使用位置                                                                                                      |
| --------------------- | ------------------------------------------------------------------------------------------------------------- |
| `#18181b` / `#fafafa` | `theme_provider`、`text_style` 选区文字、`icon_utils`；`link`、`progress` 的亮色                              |
| `#11181C` / `#ECEDEE` | `checkbox`、`radio`、`switch`、`slider`、`tooltip`、`popover`、`calendar`、`toast`；`link`、`progress` 的暗色 |
| `#27272a` / `#e4e4e7` | **`Text` 默认字色**（`text_style.DEFAULT_TEXT_COLORS`）                                                       |

`link`、`progress` 亮色用第一套、暗色用第二套，同一组件内就不一致。统一成 `foreground`（第二套）。最重要的是第三套：`Text` 是唯一文字入口，官方 `Text` 默认就是 `text-foreground`，所以 `Text` 默认字色也走 `foreground`，会让所有 `Text` 默认字色肉眼可见地略深（亮 `#27272a` 变 `#11181C`，暗 `#e4e4e7` 变 `#ECEDEE`）。属于有意修正，变更说明里写明。入口：`get_foreground(theme)`，约 20 处字面量改走它。

次级文字从 `default` 色阶取：

| 组件                                  | 现状（亮 / 暗）       | 改为                     |
| ------------------------------------- | --------------------- | ------------------------ |
| Subtitle                              | `#71717a` / `#a1a1aa` | `default[500]` / `[400]` |
| Caption                               | `#a1a1aa` / `#71717a` | `default[400]` / `[500]` |
| Input、Textarea、DateInput 浮起 label | `#71717a`             | `default[500]`           |
| Input 静止 label                      | `#a1a1aa`             | `default[400]`           |
| InputOtp 辅助文字                     | `#a1a1aa` / `#71717a` | 同 Subtitle              |

### 5.2 内容面与弹层底色

每个组件各自决定，没有抽成统一配置：

| 组件                            | 亮色      | 暗色           | 写法                                        |
| ------------------------------- | --------- | -------------- | ------------------------------------------- |
| Card                            | `#ffffff` | `default[900]` | 字面量 + 色阶索引混用                       |
| Toast                           | `#FFFFFF` | `#18181b`      | 字面量                                      |
| Radio 卡片                      | `#ffffff` | `default[900]` | 字面量 + 色阶索引                           |
| Accordion 容器                  | `#ffffff` | `default[900]` | 同上                                        |
| Accordion splitted 条目         | `#ffffff` | `default[800]` | **遗漏**，见下                              |
| Drawer                          |           |                | 注释写明"无独立 token，用 default 色阶换算" |
| Popover / Tooltip / Slider 浮标 | `#ffffff` | `#27272a`      | 字面量                                      |

后果：改 `background` 后 Card 不跟着变；同一份配置下 Card 跟 `default` 色阶走、Toast 不跟。做法：入口 `get_content_background(theme)`、`get_popup_background(theme)`。

**Accordion 暗色不一致确认为遗漏：** `accordion.py` 的容器用 `default[900]`，`item.py` 的 splitted 条目（注释写"每项独立 Card"）用 `default[800]`；官方 splitted 条目是 `bg-content1`，与 Card 同色。条目改走 `content_background`，边框同步统一（容器暗色边框 `default[800]`，条目 `default[700]`）。这会让暗色下 splitted 条目底色略深（800 变 900），是修正，实现时如实告知。

### 5.3 实现前要处理的硬编码清单

不处理的话配置会漏网：

| 类别              | 位置                                                                                                                              | 处理                                                     |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| 圆角写死数字      | `accordion/accordion.py`、`accordion/item.py`、`listbox/item.py`、`slider/_thumb_tip.py` 共 4 处                                  | 逐个判断是否应走 `RADIUS`                                |
| 文字色字面量      | 5.1 第一张表，约 20 处，含 `Text` 默认字色                                                                                        | `get_foreground`                                         |
| 次级文字字面量    | Subtitle、Caption、Input、Textarea、DateInput、InputOtp、Alert 图标                                                               | `default` 色阶                                           |
| 语义色字面量      | `markdown.py` 的 strong、`input_otp.py` 的错误色，写死 `#f31260`                                                                  | `danger[500]`                                            |
| 亮色边框字面量    | Accordion 边框 `#f0f0f0`、Calendar 边框 `rgba(0,0,0,0.08)`                                                                        | `default` 色阶                                           |
| 实色字色          | `button`（两处）、`chip_styles`、`alert`、`avatar`、`toast`、`calendar`、`checkbox` 勾号，`state_palette.py` 选中项黑白字（6 处） | `get_color_foreground`                                   |
| 内容面 / 弹层底色 | 5.2 的表，约 12 处                                                                                                                | `get_content_background` / `get_popup_background`        |
| 磨砂态半透明底    | `card.py` 的 `#18181b` / `#ffffff` 带透明度                                                                                       | 由 `content_background` 加透明度派生                     |
| 阴影              | 6 处阴影表、各组件自绘阴影代码                                                                                                    | 并入公共 `shadow`，渲染统一走 `paint_shadow`             |
| 字号              | 预设里 126 条数字字号；`Text` 的 `SIZE_MAP`；`input_otp` 另有 1 处写死                                                            | 改为档位名，经 `get_font_px` 读取                        |
| 等宽字体          | `_shared/code/font.py`、`markdown/_inline_styles.py` 写死 `Consolas`                                                              | 统一走 `mono_family`                                     |
| `neutral` 色阶    | `colors.py`、`scroll_style.py`、`textarea/_styling.py` 等，详见 3.1 的“`neutral` 已删除”                                          | 删除色阶，滚动条与拖拽柄改取 `default`                   |
| 焦点环            | 各组件焦点环颜色来源                                                                                                              | 实现前先查：若写死 `#006FEE`，改走 `primary[500]`        |
| 白色字面量        | 约 26 个文件含 `#fff` / `white`                                                                                                   | 逐个归类：实色字色、内容面、弹层，或与主题无关（如描边） |

## 6. 模块与文件布局

单文件控制在 600 行内，拆成四块，`provider.py` 只负责转发：

| 文件                           | 职责                                                                               |
| ------------------------------ | ---------------------------------------------------------------------------------- |
| `themes/theme_values.py`（新） | 默认值、当前值、读取入口（`get_foreground`、`get_font_px` 等）、还原。组件只依赖它 |
| `core/_theme_config.py`（新）  | `setup` 新参数的校验与应用，错误汇总成一个 `ValueError`                            |
| `core/shadow_paint.py`（新）   | 公共阴影的渲染、缓存与外扩空间计算，以及 `ShadowLayer`、`ShadowController`         |
| `core/provider.py`             | `setup` 新增 10 个参数，调用上面的校验与应用，然后继续原有流程                     |

## 7. 验证方式

- 实现者只做 `py_compile` 和 import 冒烟，不跑 pytest、不跑 demo；测试由项目维护者运行。
- 测试内容：各种校验报错、重复 `setup` 的幂等与 `teardown` 还原、圆角别名同步、`color_foreground` 与色阶的联动规则、字号"吸附表"（断言默认配置下解析结果等于期望，且变化的恰好是 69 条）。
- 漏网扫描：在组件目录里搜 hex 字面量和数字字号，结果作为验收清单，应只剩下标注"保留"的项。
- 视觉：改一套明显不同的配置（如粉色主色加方形圆角）过一遍 demo；全组件改前改后截图对比，重点看固定高度的 6 个组件（Button、Chip、Input、Kbd、Pagination、Textarea）、Table 与 Card。
- 文档：实现完成后，本文件改写成用户文档（白话、少术语），在 `theme_provider.md` 加链接，README 补一行。

## 8. 待确认

| 事项                                                      | 当前默认                                         | 如何定                                                                                                                                                                     |
| --------------------------------------------------------- | ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `xs` 10px 对中文是否过小                                  | 10                                               | 看真实窗口（`.workbuddy/scratch/font_scale_compare.py` 右列）。后备：`xs` 改 11；或带中文的组件（Chip、Avatar 等）最小档改用 `sm`。它同时影响 `Text(size="xs")` 与辅助文字 |
| 阴影 lg 的 30px 偏移是否保留、暗色 1px 白色内描边是否保留 | 按官方保留                                       | 看真实窗口（`.workbuddy/scratch/shadow_prototype.py`）。默认值很容易改                                                                                                     |
| Toast 用哪一层底色                                        | 内容面（与 Card 同色）                           | 建议改用 `popup_background`。亮色下两层同色，没有变化；暗色下 Toast 盖在 Card 上才分得开，底色由 `#18181B` 变 `#27272A`                                                    |
| 亮色三层的取值                                            | 建议 `#FAFBFD` / `#FEFEFF` / `#FEFEFF`（见 3.4） | 看真实窗口：Card 与弹出层同色、只靠阴影分开，能否接受；不能接受就改选方案 A 或 B                                                                                           |

实现第一步的核查（不是待决策，是必须先做）：

1. 焦点环颜色来源。
2. Card 内部对"外壳 = 内容 + 留白"的依赖。
3. 字号漏网扫描：`Text(size=数字)` 与 f-string 拼出的 `font-size` 尚未逐个核对。
4. `Toast` 的 `foreground` 配色变体是否应走 `foreground` 取值。
5. 用户在 `QScrollArea` 里放内容时，系统调色板是否会盖住 `background`：`ThemeProvider` 只同步 `Window` / `WindowText` 两个角色。

## 9. 不在范围内

- 运行时热切换：只做启动时配置。`theme="light"` / `"dark"` 硬锁的组件不在主题广播里，热切换需要另做一套"全体组件名单"，是独立功能。
- 新增自定义色名。
- 局部子树主题：Qt 没有层叠机制，成本过高。
- 代码高亮配色（另一套语法配色）。

## 10. 实现记录

实现已完成。下面是实现时与设计文档有出入、或设计里没写到的地方，如实记录。

### 与设计一致、已落地

- `setup()` 新增 10 个参数，先校验后应用，一次汇总所有错误；每次调用先还原再应用（幂等）；`teardown()` 还原。
- `neutral` 色阶已删除，滚动条与 Textarea 拖拽柄改取 `default`。
- 默认值里没有纯黑纯白（测试里有遍历断言）；阴影色、遮罩色用近黑 `#020304`。
- 字号五档 10 / 13 / 16 / 19 / 22；`Text` 的 `xs ~ xl` 读档位；预设里 126 条字号中 69 条被吸附（每条 1px）。
- Card、Image、Table 的阴影不占布局；浮层（Popover、Tooltip、Toast、Slider 浮标）按档位预留窗口内留白。
- 6 张旧阴影表（`CARD_SHADOWS` / `IMAGE_SHADOWS` / `KBD_SHADOW` / `POPOVER_SHADOWS` / `TOAST_SHADOWS` 及其导出）已删除。

### 实现方式上的补充

- **字号怎么"跟着配置变"：** 预设里的字号字面量已改成档位值，`themes/__init__.py` 在导入时调用 `theme_values.bind_font_slots` 扫描所有预设，把字号槽位绑定到档位；`font_size` 变化时原地改写这些槽位，组件代码不用改。预设里若出现不在五档上的字号，导入时直接报错（防止以后又写出零碎字号）。绑定共 142 个槽位（126 条加 DateInput 等由 Input 派生出的拷贝）。
- **阴影层的本体矩形：** `ShadowLayer` 默认以目标控件的矩形为本体；Card 的外壳可能被父布局拉得比内层 `_content` 宽，所以支持"本体矩形提供者"，阴影贴着可视卡片；Image 用"内缩"，避开模糊副本的留白；Table 的阴影只包内部 Card，不包 top / bottom 附加内容。
- **`ShadowController`：** 目标没有父控件时不创建阴影层（避免凭空产生顶层窗口），目标换父控件时阴影层自动跟随。
- **晚调用检测：** 基础设施自己读主题取值（ThemeProvider 同步调色板、`setup()` 预热阴影）不算"组件已创建"，不会误触发警告。
- **对比度警告：** 只检查用户改动过的颜色，默认值不检查（success 白字 2.18:1、danger 4.11:1 是 HeroUI 沿用的外观）。
- **`mono_family`：** 配置后 `mono_family()` 直接返回该字体；`mono_family(font_path=...)` 显式传路径时仍以显式为准。

### 与设计文档的出入（需要你知道）

| 项                                               | 设计文档                     | 实际                                                                                                                                                                                                            |
| ------------------------------------------------ | ---------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Kbd 用等宽字体                                   | 写了 Kbd 从 `mono_family` 取 | Kbd 本来就用正文字体，没有改；已更正文档                                                                                                                                                                        |
| Slider 拇指、Switch 滑块、Tabs 的 default cursor | 写了"共用公共阴影"           | 这几个是被控件矩形裁剪的小件，保留各自的贴身轻投影，只把颜色改成近黑；不走 sm/md/lg 档                                                                                                                          |
| Toast 的 solid 变体文字色                        | 全部走 `color_foreground`    | success 固定用深色文字（绿底浅字对比度只有 2.18），其余取 `color_foreground`                                                                                                                                    |
| `StatePalette` 里 solid / shadow 变体的字色      | 改走 `color_foreground`      | 同左；副作用：列表项选中态的 warning solid 字色由白变深色，与 Button 一致                                                                                                                                       |
| Calendar 头部暗色底                              | 取 `content_background`      | 原来是写死的 `#101114`，现在是 `#18181B`，略亮                                                                                                                                                                  |
| Accordion 暗色边框                               | 统一边框                     | 容器与 splitted 条目统一用 `default[800]`（亮色 `default[100]`）；splitted 条目暗色底由 800 档变成内容面色                                                                                                      |
| 圆角写死数字（5.3 清单 4 处）                    | 逐个判断是否走 `RADIUS`      | Accordion 两处是 `border-radius: 0px`（light 变体有意无圆角），保留；Listbox 快捷键徽标的 4px 改走 `RADIUS['sm']`（默认值不变）；Slider 浮标的 6px 改走 `RADIUS['md']`（默认 8px，大 2px，与 Tooltip 默认一致） |
| Markdown 文档里的 `strong` 示例 `#f31260`        | 改走 `danger[500]`           | 它在文档字符串里（示例代码），不是真正的样式，没改                                                                                                                                                              |
| 阴影不占布局的影响                               | 贴边阴影被父控件裁掉         | 第一版确实被紧凑容器裁得几乎看不见（用户反馈），第二版改为挂到滚动区视口 / 窗口并叠在目标上方，只剩窗口与滚动区会裁；lg 档向外约 120px                                                                          |

### 已知问题 / 没做的

- `Text` 的默认字色（`foreground`）与次要文字都走主题取值；但用户直接给 `Text(color="#xxxxxx")` 显式传的颜色永远优先，不受配置影响（符合 4 节第 7 条）。
- 浮层窗口在 lg 档的透明留白很大（约 121px），窗口面积随之变大，只在显式用 lg 时才有。
- 离屏验证用的探针与对比脚本留在 `.workbuddy/scratch/`，不属于库代码；实现完成后可以删除。
- 全库组件的真实窗口截图对比（改前改后）还没做，建议你按第 7 节的清单过一遍 demo。

### 附带修复：弹出层不能伸出应用窗口

不属于主题定制，但同一轮处理。Popover、Tooltip、Dropdown、Select、Autocomplete、Slider 浮标都是独立的顶层窗口，原来只按屏幕边界判断翻转，所以窗口小于屏幕时，弹出层会伸到应用窗口外面。

- 新增 `_shared/overlays/bounds.py`：边界 = 触发控件所在窗口的客户区内缩 8px，再与所在屏幕可用区求交；浮层里再开的浮层沿 `_hs_host_window` 回到最外层应用窗口。
- 定位按浮层**可见主体**（不含阴影留白）判断：先试指定方向，放不下且允许翻转时试反方向，两边都放不下取越界更少的一边，仍越界就整体推回窗口内；带箭头时箭头反向偏移，仍指向触发控件。
- Select / Autocomplete 原来刻意 `allow_flip=False`（"必须优先向下"）。现在改为允许翻转，但保持优先向下：下方够放一个最小列表（80px）就留在下方、列表变矮靠滚动；下方比这还小才翻到上方。Dropdown 原本就能翻转，高度上限改按窗口内上下较大的一侧算。
- `available_height_below` 沿用旧名，语义变为"窗口内可用高度"。
- 测试：`tests/components/test_popup_bounds.py`（新）；同步 Select / Autocomplete 的 `_allow_flip` 断言与 `available_height_below` 的测试。
- 已知限制：Select / Autocomplete 的列表高度只在打开时按窗口空间算一次，打开后再拖动窗口大小，弹出层会按新边界被推回窗口内，但列表高度不会重算。

### 用户反馈后的修复（2026-11-16）

- **阴影被紧凑容器裁掉：** 第一版把阴影层挂在目标的直接父控件下，而 Image 示例里“图片 + 说明文字”被一个紧凑容器包着，阴影被裁得几乎看不见（sm / md 的可见部分全在容器外面）。改为挂到最近的裁剪边界（滚动区视口或窗口），叠在目标上方，并监听目标到边界之间所有祖先的移动 / 缩放 / 显隐（滚动区滚动时被移动的是内容控件）。同时补上了暗色主题的 1px 内描边（之前阴影层只画了外阴影）。
- **Pressable / Hoverable Card 点外面也触发：** 原来 `setFixedWidth` 等被代理到内层 `_content`，外壳被布局拉宽后，多出来的那块也响应点击。阴影不占位后代理已无意义，已删除，外壳与本体恒等大。
- **Dropdown 同时开两个、触发时灵时不灵：** 工作区里有一处没做完的“浮层阴影留白点击穿透”改动（`HitThroughMixin`），要求使用方实现 `_body_global()`，但 Popover / Tooltip 都没实现，点击外部时抛 `NotImplementedError`，浮层不会被关闭，窗口的命中测试也跟着出错。已补上实现（基于 `_body_local()`），并把 `HitThroughMixin` 挪到 `QWidget` 前面，避免它的占位实现盖住真实实现。这个“穿透”改动本身是为了解决我把浮层阴影留白放大（md 18 → 48px、lg 121px）后，透明留白吞点击的问题。
- **Invalid 复选框的蓝色：** 不是 bug。截图里是点击后选中动画的中间帧（填充不透明度约 65%）；最终状态是纯蓝实心，与官方 HeroUI 一致（`isInvalid` 只改边框和文字，选中填充盖住边框）。

### 弹层越出窗口的最终做法（2026-11-16，用户选定 A + C 兜底）

- 可用区域 = 触发控件所在窗口的客户区 ∩ 所在屏幕（`bounds.popup_area`）；越界量用 `bounds.overflow` 按弹层**可见主体**（不含阴影与箭头留白）计算。
- A（翻转）：指定方向放不下且允许翻转，就试相反方向，完整放得下就用它。
- C（切断兜底）：两边都放不下，取越界更少的一边，窗口外的部分由 `clip_to_host` 用 mask 裁掉，弹层不会伸出应用窗口。
- Select / Autocomplete 重新开启翻转（`allow_flip=True`），仍然优先向下：下方够放最小列表（80px）就留在下方、列表靠滚动；下方更小才翻到上方，此时高度按上下较大的一侧算。Dropdown 同理，按指定方向那一侧够不够 80px 来决定。
- 之前“推回窗口内 + 箭头反向偏移”的方案已被替换，`host_bounds` / `shift_into` / `shift_arrow` 不再存在。
- Slider 浮标固定在拇指上方，不翻转，只做切断。

### Pressable Card 点击文字不触发（用户反馈）

`Card(is_pressable=True)` 里插入的 `Text` / `QLabel` 会消费掉鼠标按下事件，卡片外壳收不到，水波纹和 `pressed` 信号都不触发（只有点空白处才行）。改为在内容子树上装事件过滤器：子控件照常处理自己的事件（文字仍可选中），卡片同时收到转发来的按压；同一事件沿父子链传播多次时用一次性标记去重，每个点击只加一个波纹。新增子控件通过 `ChildAdded` 事件自动装上过滤器。逻辑放在 `components/card/_press.py`，`card.py` 保持在 800 行以内。

### 组件宽度统一（2026-11-16）

不属于主题定制，但同一轮处理。完整约定与全部组件总表见 [width.md](width.md)。

- 输入类（Input / Textarea / NumberInput / DateInput / TimeInput / Select / Autocomplete / DatePicker）：预设里的 `min_width` 改名 `default_width`，只当 `sizeHint`（新增 `_shared/fields/width_mixin.py` 的 `SuggestedWidthMixin`），外框用 `release_width_floor` 解除下限；删除 Input / DateInput 拦截 `setFixedWidth` 等三个方法与 `_user_width_locked`，以及 Select 的设宽转发。顺带修好：Textarea 设宽被无视、Autocomplete 与 DatePicker 设窄宽度时内层外框超出外壳。
- NumberInput 不再有建议宽度，删除 `NUMBER_INPUT_MIN_WIDTHS`（公开导出，属于不兼容改动）。
- 内容型（Button / Chip / Checkbox / Radio / Switch / Badge / Pagination / Tabs / InputOtp）水平策略统一为 `Maximum`，对齐官方 `inline-flex` / `max-w-fit`；这些组件的 `minimumSizeHint` 等于 `sizeHint`，所以仍不会被压窄。Button 原为 `Minimum`（会被布局拉宽）。Badge 竖排不再被拉满、头像不再居中错位。
- Select、Accordion 补 `full_width=True`；Autocomplete 改 Expanding；DatePicker / DateRangePicker 的 `full_width=True` 现在真的是 Expanding；Slider 沿滑动方向建议长度 200。
- 顺带修：`ShadowController.eventFilter` 在目标 Python 包装先被回收时不再抛异常。
- 测试：新增 `tests/shared/test_width_contract.py`；同步 `test_number_input.py`、`test_date_input_widget.py`。已写未跑。
- 已知变化：横排并排两个 Button 不再各被拉到一半宽，各自内容宽（官方横排也是如此）。

### 宽度数字有来历（2026-11-16）

查证后发现各组件的宽度数字来路不一：有照抄官方的，有自己拍的，也有抄错的（Button 最小宽实测 60 / 84 / 106，官方是 64 / 80 / 96）。原则：每个数字只能是三类之一——官方有则照抄；官方没有但 Qt 必须补则全库只用一个；其余按内容算。详见 [width.md](width.md) 末节。

- **统一建议宽度 320**：新增 `themes/width.py` 的 `SUGGESTED_WIDTH`。来源是官方输入类示例里 `max-w-xs`（= 320px）出现 139 次。输入类（含 NumberInput、DateInput、TimeInput、DatePicker）、Slider、Progress 共用，不再按 sm / md / lg 分档；预设里的 `default_width` 字段、DateInput 的"按日期文字估算"、NumberInput 的无建议宽度都删了。
- **Button**：最小宽 60 / 84 / 106 → 64 / 80 / 96（QSS 里要扣掉左右留白和边框，因为官方 `min-w` 是 border-box）；lg 左右留白 20 → 24（官方 `px-6`）。只有文字很短的按钮会变。
- **Dropdown**：菜单最小宽 180 / 200 / 220 → 固定 200（官方 `min-w-[200px]`，不分档）。
- **Chip**：左右留白 8 / 10 / 12 → 8 / 12 / 16（官方 base 与 content 的 padding 叠加）。
- **删写死的数**：Tabs 标签最小宽 36 / 44 / 52；Table 复选框列宽 36 / 40 / 44 改为"方框宽 + 左右留白"（36 / 44 / 52）。
- **Radio 卡片上限**：260 / 300 / 340 → 统一借用 320，标为 Qt 补丁。
- Select / Autocomplete 打开时弹层宽度改取输入框实际宽度（输入框已显示时），不再取 `max(实际宽, sizeHint)`，否则用户把输入框设窄后弹层仍是 320。

### Toast 混用不同阴影档位时错位（用户反馈，2026-11-16）

先点 sm 再点 lg 的 Toast，卡片宽度不一、位置错开，而且 lg 离窗口边缘比 sm 更远。三个原因叠在一起，都出在我把阴影留白改成"随档位变化"（sm 18 / md 48 / lg 121）之后：

- **各画各的留白：** Region 按"所有卡片留白的最大值"统一算卡片宽度和 x，卡片自己绘制却用自己档位的留白，sm 卡片的可见主体被撑宽、错位。改为 Region 把统一留白下发给每张卡片（`set_pad_override`），卡片的 `own_pad()` 仍是它自己档位的值，大卡片退出后其余卡片自动恢复。
- **内容悬空：** 内容布局的外边距只在构造时按当时的留白设置一次，留白变了背景跟着变、图标和文字不动。留白变化（含 `set_shadow`）时现在会重设（`_apply_root_margins`）。
- **横向离边缘更远：** 竖向已经按"可见主体"对齐窗口边缘，横向却按卡片控件对齐，留白越大离边越远。`_x_for` 现在扣掉留白，6 个方位下任何档位的可见主体到窗口边缘都是 `margin`（16px）。

已知取舍：同时存在 lg 卡片时，所有卡片的透明留白都是 121px，这块透明区域会挡住它下面宿主控件的点击；只有 sm 时是 18px。这是"卡片挂在宿主窗口、留白是控件一部分"这个结构带来的，没有处理。

### Toast 拖动的是别的卡片（用户反馈，2026-11-16）

展开状态下，卡片控件含透明的阴影留白（sm 18px，lg 121px），相邻卡片的留白会盖住别的卡片的可见区域，鼠标按在可见主体上，事件却被层级更高的那张卡的透明留白接走，拖动的就是它。top 类方位是上面的新卡盖住下面老卡的上部，bottom 类相反。真实点击扫描：旧代码 6 方位 × 2 档位共 72 处点错。

修法：卡片收到按下事件时先判断点是否在自己的可见主体内，不在就找真正被点中的那张卡，拖拽转交给它（移动、释放事件也转交）；点在谁的可见主体里都不是的纯透明区，忽略。修复后同样的扫描 0 处点错。

取舍：这只修了拖拽。卡片的透明留白仍然会挡住它下面宿主控件的点击（点透明区时事件被忽略，不会传给卡片下面的控件），要彻底解决需要像弹层那样做命中穿透。

### CI（macOS）失败的修复（2026-11-16）

CI 跑的是已提交的 d4d9429。逐类定位：

- **边界测试**：`dropdown/_styling.py` 读了 `Popover._placement`（私有属性越权，边界测试禁止）。改用 Dropdown 自己持有的 `_placement`。
- **浮层比控件活得久**：浮层是顶层窗口，宿主销毁后它关闭仍会回调到已销毁的 Dropdown / Select（`QShortcut` / `_LineEdit` already deleted）。三个组件的 `closed` 回调开头加 `isValid(self)` 判断，本地用"先 `shiboken6.delete` 控件再 `closed.emit()`"复现并验证。
- **flip 测试在 mac 上压住触发器**：`space_above` / `space_below` 只量到宿主窗口边缘，没和屏幕可用区求交集，而浮层落位用的是"窗口 ∩ 屏幕"。窗口上沿在屏幕可用区之外（macOS 菜单栏下）时，菜单上限算大，翻转后被夹到屏幕边缘，压到触发器上。现在两者都走 `popup_area`。本地用"把屏幕可用区上沿设成 79"模拟验证。
- **测试写法**：`test_popup_bounds` 的 `[380]` 用例 items 数据格式写错；`test_shadow_layout` 的行布局没加弹簧，宿主比内容宽时固定宽度的卡片被均分空白，间距不再是 24（本地也失败）；tween 的 `not isValid(anim)` 依赖固定等待时长，动画靠 `deleteLater` 销毁，改为 `waitUntil`。
- **未定位**：`test_shadow_layout` 里 mac 上另外 4 个失败（卡片外壳、3 个 Image 尺寸），本地离屏、同进程连续跑前面的文件都通过，需要 CI 的断言输出。

### CI components-4：test_shadow_layout 的 5 个失败（2026-11-16）

失败信息是 `Card / Image already deleted`，根因在测试代码：`_show_row` 创建宿主窗口，只用 `qtbot.addWidget` 登记，而 pytest-qt 只持**弱引用**。调用方不接返回值时（`_show_row(qtbot, cards)`），宿主窗口立刻被回收，里面的控件在 C++ 侧一起删除。接了返回值（`host = _show_row(...)`）的用例不受影响，失败的恰好是丢弃返回值的那 5 处。Windows 上没暴露，macOS 上暴露。

修法：`_show_row` 把宿主放进模块级列表保活，autouse fixture 在每个用例后清空。`test_width_contract.py` 的 `_show` 有同样的写法，一并修了。

之前"本地同进程连跑也通过"的结论不可靠：我的替身 `qtbot` 持有强引用，把这个问题盖住了。替身已改成弱引用，改后在本地复现出与 CI 完全一致的 5 个失败，并验证修复。

### 第二轮 CI 日志（29 个任务）的归类（2026-11-16）

这一轮跑的仍是已提交的 d4d9429。按根因归并：

| 现象                                                                                                                                                                | 根因                                                                                                                                                                                                                   | 处理                                                                |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| components-5：`test_title_elide_fits_column` 286 ≤ 284                                                                                                              | `Toast._text_avail_width` 用 `max(width, sizeHint)`，`sizeHint = 356 + 2×留白`；留白 14 变 18 后 sizeHint(392) 超过卡片真实宽度(384)，可用宽被高估 8px，长标题截不干净（窄窗口下会挤进关闭按钮）。本地精确复现同样数字 | **组件 bug**：已定过宽（`WA_Resized`）时按实际宽，否则回落 sizeHint |
| components-5：Text 选区色 3 个                                                                                                                                      | 测试写死旧默认前景 `#18181b` / `#fafafa`，默认前景已改为 `#11181C` / `#ECEDEE`                                                                                                                                         | 测试：期望值改读 `theme_values.get_foreground`                      |
| components-2：Image 阴影 3 个                                                                                                                                       | 测试仍断言 `graphicsEffect() is not None`，阴影早已换成 `ShadowController` 的独立层                                                                                                                                    | 测试：断言阴影层存在、显隐，且没有 graphicsEffect                   |
| components-2：`test_max_height_kept_on_reopen` 80 ≠ 120                                                                                                             | 测试里 `dd.show()` 让 Dropdown 自己成了顶层窗口，窗口只有触发器那么高；菜单限制在宿主窗口内，下方可用高度 −1，上限被压到 80。本地同样失败                                                                              | 测试：放进足够大的宿主窗口                                          |
| components-2 / 3、animation、shared、components-4                                                                                                                   | 见上一节                                                                                                                                                                                                               | 已修                                                                |
| exit 139（components-2 py3.11 的 `test_icon::test_theme_auto_and_local_override`；components-4 py3.12 的 `test_select::test_theme_dark` 构造 ClearButton 时段错误） | 见下                                                                                                                                                                                                                   | **未确认**                                                          |
| Lint                                                                                                                                                                | 见上一节                                                                                                                                                                                                               | 已修                                                                |

**exit 139 的两个崩溃没有确认根因。** 能确定的只有：

- test_icon 那条在 3.12 / 3.13 上表现为 `RuntimeError: Error calling Python override of QObject::eventFilter()`，栈里 `ScrollShadow._refresh_shadow → _compute_effective_visibility → verticalScrollBar()` 被嵌套了几百层，也就是 `_refresh_shadow` 在重入自己；3.11 上同一条递归直接栈溢出成段错误。
- Windows 离屏下，把易崩的场景按固定顺序反复跑（含 teardown/setup 循环，已提交版本和当前版本各跑多次）都没有复现。
- 做了三处不依赖复现的加固：`ScrollShadow._refresh_shadow` 加重入保护；`ScrollStyle.eventFilter` 先判事件类型，不再对每个事件都创建 `obj` 的 Python 包装；两个全局过滤器不再调用 `super().eventFilter`。是否真的消除了 macOS 上的崩溃，要看下一次 CI。

### 第三轮 CI（#93）剩余失败（2026-11-17）

绝大多数任务已绿，exit 139 与 shadow_layout 的失败都消失了。剩下两处：

- **`test_blurred_plus_shadow`（components-2，三个 Python 版本）**：我上一轮改这条测试时，先 `qtbot.addWidget(img)` 登记了 img，之后 `_in_host` 又把它挂进新宿主。测试结束时 pytest-qt 先关宿主（连带删掉 img），再去关已删除的 img，报 `Image already deleted`，下一个用例又因"上一个没清理干净"连带 ERROR。改为不再单独登记 img，`waitSignal` 放在放进宿主之前。
- **`test_dropdown_flips_and_stays_complete[345-top]`（components-3，三个版本）**：只在 macOS 失败，Windows 离屏用多种屏幕上沿、窗口偏移模拟都复现不了。从日志里的数字反推：菜单顶边 79、高 339、底 418，触发器 404 到 448，要刚好不压住触发器上限应为 319，实际 339，相当于上限按"上沿 59"算，而系统把弹层窗口夹到了 79。同样条件下 Select / Autocomplete 通过，因为它们还有 `popover_max_height` 封顶，Dropdown 默认完全由内容撑开。**根因未确认**，没有凭猜测去改取值；先在这条测试的断言里附上屏幕、宿主、可用区、上下空间、上限与菜单高度，下一轮 CI 失败时就能直接读到真实数字。

### 第四轮 CI：components-4 (py3.12) 的段错误再次出现（2026-11-17）

`test_select.py` 里构造 Select 时崩在 `ClearButton.__init__` 的 `QGraphicsOpacityEffect(self)`，C++ 构造函数里的段错误。这一轮是 `test_theme_light`，上一次是 `test_theme_dark`。

已知事实：

- 两次栈完全一致（`select.py → input.py:136 → input.py:251 → clear_button.py:32`），只是触发它的测试差了一个。
- 只出现在 macOS + Python 3.12 的 components-4；3.11 / 3.13 没崩过，中间一轮 CI 也没崩。
- Windows 离屏下，连续反复跑 `test_select`（含 GC 阈值设为 1、每次分配都触发回收）复现不了。
- 本轮多装了 `pytest-xdist` 插件，崩溃点相应偏移了一个测试，这符合"触发点由对象分配计数决定"。

**根因未确认。** 现有最合理的解释是：GC 恰好在这句原生对象构造途中运行，销毁了某个已经半失效的 PySide 包装。`tests/conftest.py` 里早就记录了同类的 macOS exit 139。

做法：先不把"关闭 GC"当成默认缓解，而是让 CI 一次把证据收齐（见下一节），并用变体做对照。
`HS_DISABLE_GC=1` 保留为开关，默认不关。

### CI 诊断（2026-11-17）

> 已移除（2026-11-17）：问题定位后，追踪日志、崩溃报告脚本、诊断变体和 `HS_DISABLE_GC` 开关都已删除，CI 恢复默认。下面保留当时的方案，需要时可从提交 `10881f6` 取回。

之前每次崩溃我只有一份 Python 栈，而这个崩溃发生在 C++ 构造函数里，只能猜。现在 CI 默认收集：

| 证据       | 来源                                                                   | 看什么                                                                                                                       |
| ---------- | ---------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 逐阶段追踪 | `tests/conftest.py` 写 `HS_TRACE_FILE`，无缓冲                         | 崩溃时最后一个没有 END 的阶段、之前 30 行、GC 起止、Qt 警告、进程快照（GC 计数、顶层窗口数、线程、句柄、内存、app 级过滤器） |
| Qt 消息    | 同一追踪文件                                                           | pytest-qt 的处理器只记录不转发、且只在用例失败时展示，崩溃时全部丢失；现在包了一层同时写入                                   |
| C++ 原生栈 | macOS 崩溃报告 `.ips`，由 `.github/scripts/hs_ci_report.py crash` 解析 | 崩溃线程的完整调用栈、出错地址、加载的库                                                                                     |
| 运行环境   | 诊断步骤                                                               | 系统、内存、显示、版本                                                                                                       |
| 完整文件   | `diag-<任务名>-py<版本>` artifact                                      | 追踪日志、lldb 日志、原始崩溃报告                                                                                            |

额外三个只跑 macOS + 3.12 的 components-4 变体，失败不影响总体结果（`continue-on-error`），用来同时验证三个假设：

- `gcoff`：关闭自动 GC。它不崩而普通版崩，说明 GC 与崩溃相关。
- `malloc`：开启 macOS 堆调试（`MallocScribble` 等）。释放后使用会更早、更确定地暴露，崩溃报告会指向真正出错的位置。
- `lldb`：在调试器下运行，崩溃时停在出错指令，直接打印所有线程的 C++ 栈、寄存器和反汇编。

崩溃后读日志的顺序：`Diagnostics` 步骤里的「崩溃/卡住时正在执行的阶段」→「崩溃线程」的 C++ 栈。

### Dropdown 翻转后压住触发器（macOS CI，2026-11-17）

`test_dropdown_flips_and_stays_complete[345-top]` 在 macOS 上三个 Python 版本都失败。诊断信息给出了真实数字：

- 宿主客户区顶 59，触发器顶 404，上方空间 345，菜单高度 339（扣掉 6px 间隙后正确）；
- 菜单可见主体应在 404 - 6 - 339 = **59**，实际在 **79**；
- 79 = 屏幕可用区顶 31 + 弹层阴影边距 48。

根因：弹层窗口比可见主体多一圈 48px 透明边距（阴影），系统约束的是**整个窗口**必须落在屏幕可用区内。
我们按可见主体算可用区，菜单顶边 59 对应的窗口顶边是 11，在屏幕外（可用区顶是 31），系统把窗口整体下移 20px，菜单底边压到触发器上。
Windows 和离屏平台没有这个约束，所以本地一直复现不了。

平台差异（在真实 Windows 与离屏平台实测）：无边框 Tool 窗口请求位置在屏幕外 60px，系统不会挪动，请求在哪就在哪；只有 macOS 会把窗口夹进可用区。
所以收缩只在 `system_confines_windows()`（`platformName() == "cocoa"`）为真时生效；Windows 上窗口贴着屏幕边缘时菜单高度与改动前一致（实测 374，若对所有平台收缩会降到 326）。

修法：`popup_area` / `space_above` / `space_below` 增加 `margins` 参数，在会夹窗口的平台上屏幕一侧按窗口边距收缩；
Popover 与 Tooltip 的定位按各候选方位自己的边距求可用区；Dropdown、Select、Autocomplete 的高度上限带上浮层的边距。
这样菜单高度从 339 变为 319，窗口顶边恰好落在 31。

验证：用 CI 日志里的屏幕与宿主数字，并模拟系统夹取窗口，已提交版本复现出与 CI 逐位相同的 `body=(150, 79, 200, 339)`，修复后为 `(150, 79, 200, 319)` 且不压触发器。回归测试 `TestWindowMarginsStayOnScreen` 把这套模拟固化下来，在任何平台上都能跑。

### 测试里不再有任何固定时长的等待（2026-11-17）

CI 反复出现"重试就过"的失败，根因是测试里写死了等待时长：`qtbot.wait(450)` 认定动画 450ms 内必然结束。
CI 机器是共享虚拟机，高峰期一条用例可以慢几倍，固定时长要么偏短（偶发失败），要么偏长（白白变慢）。
时长不是 100ms 还是 5s 的问题，**任何固定时长都是在猜 CI 的速度**。

做法：全库 91 处固定等待全部改掉，只允许两种写法（见 `tests/_waits.py`）：

| 写法                 | 用途                                                        |
| -------------------- | ----------------------------------------------------------- |
| `until(qtbot, 条件)` | 等条件成立，超时（15s）只是防卡死，正常条件一成立立刻返回   |
| `flush(qtbot)`       | 处理已经投递的事件（布局、延迟回调、deleteLater），不是时长 |

三类处理：

- 等动画结束：改成等动画的可观测终点（`progress >= 0.99`、`geo_anim is None`、`popup_ready(popover)`）；
- 等"某件事没发生"：改成直接观察内部对象（例如延迟描勾的计时器 `_delay_timer.isActive()`），不靠时长推断；
- 停止/取消是同步的：不等，直接断言，再 `flush`。

`tests/test_no_fixed_waits.py` 用 AST 扫描整个 tests 目录，出现 `qtbot.wait`、`QTest.qWait`、`time.sleep`、`msleep` 一律失败，条件等待（`waitUntil`、`waitSignal`）放行。已验证它能抓到这些写法。

同时修了 11 个文件 20 处 `QTimer.singleShot(0, 函数)`：不带接收者时，控件销毁后回调仍会执行并访问已释放对象（Pagination 在慢时序下崩溃），统一改成带接收者的写法，接收者销毁后 Qt 自动取消。

验证（本地 Windows 离屏，自写替身脚本，不是真 pytest）：84 个模块 1709 个用例，正常时序 0 失败；24 个 CPU 烧录进程 + 8 路并行抢占下 0 失败。
