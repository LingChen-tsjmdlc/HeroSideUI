# 颜色选择

| 组件                                    | 用途                                       | 默认打开方式                              |
| --------------------------------------- | ------------------------------------------ | ----------------------------------------- |
| [ColorPicker](#colorpicker)             | 用色域、滑轨、HEX 和数值通道编辑自定义颜色 | 独立 Window                               |
| [ColorPalette](#colorpalette)           | 从自动色、主题色和标准色中快速选择         | Popover。「更多颜色…」默认打开独立 Window |
| [ScreenColorPicker](#screencolorpicker) | 从真实桌面的像素取色                       | 全屏取色会话                              |

三个组件均可独立使用，`value()` 返回已提交的 `QColor` 副本。初始颜色可以传 `QColor`、`ColorValue`、六位 HEX 或八位 HEX。八位 HEX 默认以 `#AARRGGBB` 解析，色板可以通过 `hex_format` 指定其他顺序。先创建 `QApplication`，再调用 `HeroSideUIProvider.setup(app)`。

三个组件都用 `value_changed(ColorValue)` 通知实时颜色变化，用 `color_selected(ColorValue)` 通知用户确认。确认同一颜色也会发出 `color_selected`。调用 `set_value()` 只在当前颜色发生变化时发出 `value_changed`。原先接在 `value_changed` 上的保存逻辑应改接 `color_selected`。

## 回调返回值

`ColorValue` 继承自 `str`。打印、保存到 JSON 或按字符串使用时，得到大写 `#AARRGGBB`，例如 `#805A6EF5`。同一个对象可直接传给任一组件的 `set_value()`，并可按下表读取其他格式。

| 方法                      | 返回值                                                                                               |
| ------------------------- | ---------------------------------------------------------------------------------------------------- |
| `get_HEX(format="argb")`  | `"argb"` 得到 `#AARRGGBB`，`"rgb"` 得到 `#RRGGBB`，`"rgba"` 得到 `#RRGGBBAA`。也可直接传通道顺序名。 |
| `get_RGB()`、`get_RGBA()` | RGB 或 RGBA 整数元组，每个通道为 0–255，RGBA 的 Alpha 在最后。                                       |
| `get_alpha()`             | Alpha 整数，0 为全透明，255 为完全不透明。                                                           |
| `get_HSL()`、`get_HSB()`  | 色相角度、饱和度百分比和亮度或明度百分比。                                                           |
| `get_CMYK()`、`get_LAB()` | 由当前 RGB 推导的 CMYK 百分比或 D50 Lab 数值。CMYK 是近似转换。                                      |
| `to_qcolor()`             | 保留原始分量精度的 `QColor` 副本，可继续使用 `getRgbF()` 等 Qt 接口。                                |

```python
from hero_side_ui import ColorValue

def on_selected(color: ColorValue) -> None:
    print(color)                 # #805A6EF5
    print(color.get_RGBA())      # (90, 110, 245, 128)
    print(color.get_alpha())     # 128
    print(color.get_HEX("rgba"))  # #5A6EF580

picker.color_selected.connect(on_selected)
```

三个组件的内置触发按钮都使用 `flat`。传 `show_trigger=False` 后，`trigger_widget()` 返回 `None`，应用只需把自己的控件加入布局。给组件传 `parent=host`，让它随宿主销毁。按钮、快捷键和菜单动作都可以调用下面各节的打开方法。需要定位时，`near` 可以是任意可见的 `QWidget`，例如自定义色块或工具栏容器。

## ColorPicker

### 默认窗口与触发按钮

`ColorPicker()` 的内置按钮与色板相同，由显示已提交颜色的圆角色块和向下箭头组成。默认点击打开可移动、大小随内容调整的独立窗口。指定 `presentation="popover"` 后，面板在控件旁展开，箭头在打开时旋转 180°，关闭时转回朝下。可用 `placement` 设置首选位置，或传入 `disable_animation=True` 让箭头直接切换方向。

```python
from hero_side_ui import ColorPicker

window_picker = ColorPicker("#006FEE", text="选择文字颜色")
popover_picker = ColorPicker("#7828C8", presentation="popover", placement="right-start")
```

下面用应用自己的按钮打开选择器。`near` 提供窗口定位参考，也可用于 Popover 锚定。

```python
from hero_side_ui import Button, ColorPicker

# host 是现有窗口或内容区，layout 是它的布局。
button = Button("修改背景色", variant="flat", color="primary")
layout.addWidget(button)
picker = ColorPicker("#F4F4F5", title="背景颜色", show_trigger=False, parent=host)
button.clicked.connect(lambda: picker.open(near=button))
picker.color_selected.connect(print)
```

窗口模式允许直接调用 `picker.open()`。有内置按钮时，以按钮所在窗口为定位参考。关闭内置按钮时，以可见父窗口为参考，没有可见窗口时在屏幕可用区域居中。Popover 用 `near` 定位，省略时使用内置按钮。如果关掉了内置按钮，Popover 需要显式传入锚点。外部控件的文字、颜色、图标和布局由应用管理。继续使用内置按钮时，可通过 `trigger_widget()` 调整按钮属性。

### 构造参数

| 参数                     | 默认值                          | 行为                                                                                                         |
| ------------------------ | ------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `value`                  | `"#006FEE"`                     | 初始提交色，接受 `QColor`、`ColorValue`、六位 HEX 或八位 ARGB。`show_alpha=False` 时按不透明色处理。         |
| `text`                   | `""`                            | 内置按钮的可选文字。默认显示色块和箭头。                                                                     |
| `title`                  | `"自定义颜色"`                  | 编辑面板标题，同时用于独立窗口的标题栏。                                                                     |
| `show_trigger`           | `True`                          | 创建自带颜色块的按钮。传 `False` 时，由应用调用 `open()`。                                                   |
| `presentation`           | `"window"`                      | `"window"` 打开独立窗口，`"popover"` 在锚点旁展开。                                                          |
| `placement`              | `"bottom-start"`                | Popover 的首选位置，靠近边界会避让。可用 `top`、`bottom`、`left`、`right`，每个方向可加 `-start` 或 `-end`。 |
| `show_alpha`             | `False`                         | 启用透明度滑轨和 A 数值栏。开启后保留传入颜色的 Alpha。                                                      |
| `professional`           | `False`                         | 初始是否启用专业模式。也可通过 `set_professional()` 切换。                                                   |
| `show_mode_switch`       | `True`                          | 显示面板右上角的专业模式开关。传 `False` 可将模式切换交给应用。                                              |
| `color_models`           | `("hsb", "hsl", "lab", "cmyk")` | 专业数值组及显示顺序。可传子集或空序列。相同模型只显示一次。RGB 数值栏始终显示，专业模式仍提供全部九种色域。 |
| `hex_format`             | `"rgb"`                         | 初始 HEX 格式。可选 `"rgb"`、`"rgba"`、`"argb"`，用户也可用输入框右端的菜单切换。                            |
| `slider_track_thickness` | `14`                            | 调色滑轨与透明度滑轨的厚度，单位为逻辑像素，最小为 1。实际厚度由滑块尺寸限制。                               |
| `is_disabled`            | `False`                         | 初始禁用。禁用期间内置按钮和 `open()` 均不会打开面板。                                                       |
| `disable_animation`      | `False`                         | 关闭弹层开合、箭头旋转和内部控件的过渡动画。复制反馈仍会显示 1 秒。                                          |
| `theme`                  | `"auto"`                        | 跟随全局主题。可显式选 `"light"` 或 `"dark"`。                                                               |
| `parent`                 | `None`                          | Qt 父组件。用外部按钮时通常传宿主窗口或内容容器。                                                            |

### 普通模式、专业模式与透明度

普通模式用横轴选择色相、纵轴选择饱和度，下方滑轨调整明度。主色域保持 3:2，右侧显示原色和新色。数值区先显示 RGB 或 RGBA，再显示 HEX。编辑器按模式调整容器高度。屏幕或宿主空间较小时，数值区可换行，中间内容可滚动，标题和带分割线的底部操作区保持可见。滚动条厚度使用全局 [ScrollStyle](scroll_style.md)，可调用 `ScrollStyle.instance().set_thickness(px)`。

下面的配置分别给出只需 RGB 的弹层，以及固定显示专业通道的独立窗口。

```python
from PySide6.QtGui import QColor

from hero_side_ui import ColorPicker

compact = ColorPicker(presentation="popover", show_mode_switch=False)
advanced = ColorPicker(
    QColor(90, 110, 245, 128),
    show_alpha=True,
    professional=True,
    show_mode_switch=False,
    color_models=("lab", "cmyk"),
    hex_format="rgba",
    slider_track_thickness=16,
)
```

所有数值栏使用 `NumberInput`。RGB 为 0–255 整数，A 数值和透明度滑轨都用 0–100% 的不透明度。回车或失焦时，数值按所在通道范围钳制。HEX 编辑时保留 `#`，并实时把 `a–f` 转为大写。回车、失焦或确认时校验 HEX，格式无效时会提示并阻止确认。

| `hex_format` | 显示格式                         | 同一个颜色的示例 |
| ------------ | -------------------------------- | ---------------- |
| `"rgb"`      | `#RRGGBB`                        | `#5A6EF5`        |
| `"rgba"`     | `#RRGGBBAA`，Alpha 在末尾（CSS） | `#5A6EF580`      |
| `"argb"`     | `#AARRGGBB`，Alpha 在开头（Qt）  | `#805A6EF5`      |

切换 HEX 格式会保留当前颜色和 Alpha。输入六位 HEX 时也沿用当前 Alpha。八位输入按当前下拉格式解释，选 `"rgb"` 时只接受六位。`show_alpha=False` 时仍可切换三种显示格式，八位值的 Alpha 固定为 `FF`。各输入框的复制按钮将当前显示值写入剪贴板，HEX 复制结果包含 `#`。绿色对勾用 250 毫秒淡入、停留 1 秒，再用 250 毫秒淡回。

专业模式可点击色域标题右端的设置图标，选择下面九种平面。该按钮使用 `flat` 变体和 `icon-park-outline:setting-config` 图标。`color_models` 只控制数值组。切换平面保留当前颜色，回到普通模式时使用默认平面，再启用专业模式会恢复上次选择。色域支持方向键，按住 Shift 可加大步进。

| 平面                 | 横轴   | 纵轴   | 下方调色滑轨 |
| -------------------- | ------ | ------ | ------------ |
| 色相与饱和度（默认） | 色相   | 饱和度 | 明度 B       |
| 饱和度与明度         | 饱和度 | 明度 B | 色相         |
| 色相与明度           | 色相   | 明度 B | 饱和度       |
| `a*` 与 `b*`         | `a*`   | `b*`   | `L*`         |
| `b*` 与 `L*`         | `b*`   | `L*`   | `a*`         |
| `a*` 与 `L*`         | `a*`   | `L*`   | `b*`         |
| 蓝与绿               | B      | G      | R            |
| 蓝与红               | B      | R      | G            |
| 红与绿               | R      | G      | B            |

HSB 与 HSV 表示同一模型，HSL 的 L 表示亮度。Lab 以 D50 为白点，超出 sRGB 色域时保留正在编辑的 Lab 分量，并预览裁切后的颜色。CMYK 通道用于屏幕近似，印刷转换需使用目标 ICC 色彩配置。

### 方法与信号

| 方法                                 | 行为                                                |
| ------------------------------------ | --------------------------------------------------- |
| `open(near=None)`                    | 从已提交颜色开始一次编辑。`near` 的定位规则见上方。 |
| `close() -> bool`                    | 取消编辑并关闭。已经关闭时也返回 `True`。           |
| `is_open() -> bool`                  | 查询是否正在编辑。                                  |
| `value() -> QColor`                  | 返回已提交颜色的副本。                              |
| `set_value(color)`                   | 设置提交色。面板已打开时也用新颜色重建草稿。        |
| `trigger_widget() -> Button \| None` | 返回内置按钮。`show_trigger=False` 时返回 `None`。  |
| `set_professional(enabled)`          | 切换模式并保留当前草稿。                            |
| `set_theme(theme)`                   | 更新选择器及其内部控件的主题。                      |

| 信号                         | 发出时机                                                                |
| ---------------------------- | ----------------------------------------------------------------------- |
| `value_changed(ColorValue)`  | 调色色值实时变化、取消后恢复提交色，或 `set_value()` 改变当前色时发出。 |
| `color_selected(ColorValue)` | 每次成功点击「确定」时发出，即使颜色与上次相同。                        |
| `preview_changed(QColor)`    | 原有草稿预览信号。编辑中的草稿改变或恢复时发出。                        |
| `opened()`                   | 编辑面板打开时发出。                                                    |
| `closed()`                   | 本次编辑结束时发出，确认与取消都会触发。                                |

点击「取消」、按 Esc 或在 Popover 外点击可放弃草稿。独立窗口的宿主或 Popover 的锚点隐藏时，也会结束编辑。用 `value_changed` 更新预览，用 `color_selected` 保存设置。下例中的两个回调均接受 `ColorValue`。

```python
picker.value_changed.connect(apply_preview)
picker.color_selected.connect(save_color)
```

## ColorPalette

色板的默认按钮由圆角色块和向下箭头组成。「自动」使用左对齐的 md 粗体文字，色块紧随文字并与色区中的色块同尺寸。Popover 依次显示「自动」、加粗的「主题色」和「标准色」，以及带右侧向右箭头的全宽「更多颜色…」。选择色块或自动色即提交并收起。「更多颜色…」沿用当前颜色和锚点，确认后提交新的值，取消继续使用原值。 色块外圈用随主题变化的深色或浅色描边标记当前选中项。鼠标悬停不会增加外圈。

| 参数                   | 默认值           | 行为                                                                                                  |
| ---------------------- | ---------------- | ----------------------------------------------------------------------------------------------------- |
| `value`                | `"#006FEE"`      | 初始颜色。传 `None` 启用自动色。                                                                      |
| `text`                 | `""`             | 内置按钮的可选文字。空字符串时显示色块与下拉箭头。                                                    |
| `show_trigger`         | `True`           | 创建内置色块按钮。传 `False` 后，用 `open(near=控件)` 打开。                                          |
| `size`                 | `"md"`           | 内置按钮和色块的尺寸。可选 `"sm"`、`"md"`、`"lg"`。                                                   |
| `theme_colors`         | `None`           | 默认使用 HeroSide 与 Tailwind CSS 的完整色阶。也可传入自定义组，每组一列，最多 128 组，每组 1–13 色。 |
| `standard_colors`      | `None`           | 默认使用两套色表各色系的 `500` 色号。可传扁平或嵌套元组，每组 1–13 色，合计最多 256 色。              |
| `show_theme_colors`    | `True`           | 显示「主题色」标题及色块。                                                                            |
| `show_standard_colors` | `True`           | 显示「标准色」标题及色块。                                                                            |
| `hex_format`           | `"argb"`         | 解析初始色、自动色、色块和 `set_value()` 中 HEX 的通道顺序。                                          |
| `shade_count`          | `5`              | 给显式传入的扁平主题基准色追加的色阶行数，范围 0–5。                                                  |
| `scroll_columns`       | `2`              | 点击箭头或拨动普通滚轮一格时移动的列数，接受 1–10 的整数。                                            |
| `sync_scroll`          | `False`          | 同步主题色与标准色的横向滚动。                                                                        |
| `show_automatic`       | `True`           | 显示「自动」入口。应用仍可调用 `set_value(None)` 切换自动色。                                         |
| `automatic_color`      | `None`           | 自动色。`None` 使用当前主题的前景色，也可传固定颜色。                                                 |
| `allow_custom`         | `True`           | 未设置 `show_more_colors` 时，控制是否显示「更多颜色…」。                                             |
| `show_more_colors`     | `None`           | 传 `True` 或 `False` 显示或隐藏「更多颜色…」。`None` 沿用 `allow_custom`。                            |
| `custom_presentation`  | `"window"`       | 「更多颜色…」使用的容器，可选 `"popover"`。                                                           |
| `show_alpha`           | `True`           | 「更多颜色…」默认显示透明度滑杆和 A 数值栏。传 `False` 时仅在编辑已有透明度的颜色时显示。             |
| `placement`            | `"bottom-start"` | 色板的 Popover 首选位置，取值同 ColorPicker 的 `placement`。                                          |
| `is_disabled`          | `False`          | 初始禁用。                                                                                            |
| `disable_animation`    | `False`          | 关闭色板、横向滚动和自定义选择器的过渡动画。                                                          |
| `theme`                | `"auto"`         | 跟随全局主题，或固定为 `"light"`、`"dark"`。                                                          |
| `parent`               | `None`           | Qt 父组件。                                                                                           |

| 方法或信号                              | 行为                                                                                            |
| --------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `open(near=None)`                       | 在指定控件旁打开，省略 `near` 时使用内置按钮。                                                  |
| `close() -> bool`、`is_open() -> bool`  | 收起或查询色板 Popover。                                                                        |
| `trigger_widget() -> Button \| None`    | 返回内置按钮。`show_trigger=False` 时返回 `None`。                                              |
| `value() -> QColor`、`set_value(color)` | 读取解析后的颜色或设置颜色。传 `None` 恢复自动色。                                              |
| `is_automatic() -> bool`                | 查询是否采用自动色。                                                                            |
| `set_theme(theme)`                      | 切换主题。自动模式下重新解析随主题变化的前景色。                                                |
| `value_changed(ColorValue)`             | 色块、自动色或「更多颜色…」的当前色实际变化时发出。编辑自定义颜色时实时发出，取消后恢复提交色。 |
| `color_selected(ColorValue)`            | 每次点选色块、自动色，或确认「更多颜色…」时发出，即使颜色与上次相同。                           |
| `automatic_changed(bool)`               | 进入或离开自动模式时发出，即使解析后的颜色相同。                                                |
| `opened()`、`closed()`                  | 色板 Popover 打开或关闭时发出。                                                                 |

默认色板先展示 HeroSide 的 6 个语义色系，再展示 Tailwind CSS v3.4.17 的 22 个带编号色系。两套色表都覆盖 `50`–`950`。主题色按色号从浅到深排列，标准色按相同顺序取 `500`。创建组件时会读取当前 HeroSide 色阶，包括通过 Provider 配置的语义色。 [Tailwind CSS 官方色表](https://v3.tailwindcss.com/docs/customizing-colors)

主题色和标准色各自最多显示 10 列。有更多列可浏览时，对应标题右侧会出现左右箭头。点击箭头或拨动普通滚轮一格，默认平滑移动两列。传入 `scroll_columns=4` 可改为每次四列。到达两端时，对应方向的按钮会禁用。触控板仍按像素增量滚动。

两个色区默认独立滚动。传入 `sync_scroll=True` 后，两个色区会跟随同一横向位置。列数较少的一侧到达边界后会保持在边界，直到滚回它能显示的位置。

用 Tab 或方向键浏览色块时，短线提示键盘焦点。Enter 或空格选择，Esc 收起。也可以传空元组隐藏对应色区。主题色兼容扁平写法，每个基准色按 `shade_count` 自动生成色阶。

`hex_format` 支持 `"rgb"`、`"rgba"`、`"argb"`，也可以写成 `"RRGGBB"`、`"RRGGBBAA"`、`"AARRGGBB"`。`rgb` 接受六位，`rgba` 和 `argb` 还接受按指定顺序排列的八位色值。六位色值视为完全不透明。默认 `"argb"` 下，`"#80006FEE"` 表示 Alpha 为 `0x80` 的蓝色。

```python
from hero_side_ui import ColorPalette

palette = ColorPalette(
    None,
    size="lg",
    hex_format="AARRGGBB",
    theme_colors=(("#006FEE", "#80006FEE"), ("#7828C8", "#407828C8")),
    standard_colors=("#18181B", "#80FFFFFF", "#18A860"),
)
```

使用自定义触发控件时，向 `open()` 传入可见的锚点。省略锚点且关闭了内置按钮时，色板保持关闭。打开后，色板会在锚点移动或改变尺寸时重新定位，锚点隐藏时收起。

```python
from hero_side_ui import Button, ColorPalette

palette_button = Button("打开预设色板", variant="flat")
layout.addWidget(palette_button)
palette = ColorPalette(
    show_trigger=False,
    show_automatic=False,
    show_theme_colors=False,
    show_more_colors=False,
    parent=host,
)
palette_button.clicked.connect(lambda: palette.open(near=palette_button))
```

## ScreenColorPicker

内置按钮由当前颜色的圆角色块和右侧的滴管图标组成，点击按钮或调用 `start()` 都可开始取色。默认冻结开始取色时的桌面画面，浮标显示色块和 HEX。`live=True` 让桌面继续播放，即使指针停在原处，浮标也会更新。左键或 Enter 确认，右键或 Esc 取消。启动另一个取色器会结束前一次会话。

| 参数           | 默认值      | 行为                                                                                                                           |
| -------------- | ----------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `value`        | `"#006FEE"` | 初始色块，接受 `QColor`、`ColorValue`、六位 HEX 或八位 ARGB，以不透明色显示。                                                  |
| `text`         | `""`        | 触发按钮的可选文字。默认显示色块和滴管。                                                                                       |
| `show_trigger` | `True`      | 创建可点击的色块和滴管按钮。传 `False` 后可直接调用 `start()`。                                                                |
| `live`         | `False`     | 为 `True` 时实时读取指针下的桌面像素。默认使用启动时的桌面截图。                                                               |
| `color_format` | `"hex"`     | 浮标和剪贴板的色值格式。支持 `"hex"`、`"rgb"`、`"cmyk"`、`"hsl"`、`"hsb"`、`"lab"`，大小写均可。`"L*a*b*"` 是 `"lab"` 的别名。 |
| `copy`         | `False`     | 成功确认后将浮标格式的色值复制到系统剪贴板。取消和调用 `set_value()` 时保持剪贴板原值。                                        |
| `is_disabled`  | `False`     | 初始禁用。禁用期间 `start()` 返回 `False`。                                                                                    |
| `theme`        | `"auto"`    | 跟随全局主题，或固定为 `"light"`、`"dark"`。                                                                                   |
| `parent`       | `None`      | Qt 父组件。                                                                                                                    |

| 方法或信号                              | 行为                                                                            |
| --------------------------------------- | ------------------------------------------------------------------------------- |
| `start() -> bool`                       | 开始桌面采样，进入取色会话时返回 `True`。                                       |
| `cancel()`、`is_active() -> bool`       | 取消本次会话或查询会话状态。                                                    |
| `trigger_widget() -> Button \| None`    | 返回内置取色按钮。`show_trigger=False` 时返回 `None`。                          |
| `value() -> QColor`、`set_value(color)` | 读取或更新当前颜色。`set_value()` 不会开始采样。                                |
| `set_theme(theme)`                      | 设置按钮与颜色预览的主题。                                                      |
| `color_selected(ColorValue)`            | 每次确认采样时发出，即使颜色与前一次相同。可直接连到 `ColorPicker.set_value`。  |
| `value_changed(ColorValue)`             | 指针下的采样色或 `set_value()` 设置的颜色实际变化时发出。取消时恢复上次确认色。 |
| `canceled()`                            | 活动会话被取消时发出，也包括宿主隐藏或显示器布局发生变化。                      |
| `failed(str)`                           | 无法启动屏幕采样或无法读取确认位置的像素时发出，附带错误消息。                  |

RGB 使用 0–255 的整数通道，HSL/HSB 使用度数和百分比，Lab 以 D50 为白点，CMYK 使用与 ColorPicker 一致的近似转换。浮标和剪贴板文本中的浮点通道最多保留两位小数。例如 `color_format="rgb"` 时，浮标和剪贴板会显示 `rgb(0, 111, 238)`，回调收到的 `ColorValue` 默认文本是 `#FF006FEE`。屏幕读取的是合成后的像素，Alpha 为 `FF`。

屏幕读取依赖 Qt 的显示后端和系统权限。Windows 的实时模式需要支持排除取色输入层的桌面合成环境，通常为 Windows 10 2004 及以上。读取失败时，应用可通过 `failed` 显示提示。下面使用应用自己的按钮启动实时取色，并把 RGB 文本复制到剪贴板、把颜色传给选择器。

```python
from hero_side_ui import Button, ScreenColorPicker

sample_button = Button("从屏幕取样", variant="flat")
layout.addWidget(sample_button)
screen_picker = ScreenColorPicker(
    show_trigger=False, live=True, color_format="rgb", copy=True, parent=host
)
sample_button.clicked.connect(screen_picker.start)
screen_picker.color_selected.connect(picker.set_value)
screen_picker.failed.connect(print)
```

## 运行示例

```powershell
uv run .\examples\color_picker\demo.py
```

「文字颜色」展示只显示 `500` 色号的外部色板按钮，每次滚动四列。旁边可以试用 Popover 选色、默认的静态 HEX 取色，以及会复制色值的实时 RGB 取色。「预设色板」的 `sm`、`md`、`lg` 都使用默认色表并独立滚动。「自定义」展示半透明色块和同步滚动。「背景颜色」提供内置按钮和自定义按钮打开 Window。
