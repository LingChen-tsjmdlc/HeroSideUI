# 主题定制实现记录

保留 2026 年 11 月 16–17 日的实现、测量与排查记录。当前用法见[主题定制](../theme-customization.md)。

## 阴影离屏测量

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

- 本体小于九宫格最小边长 `t`（如 lg 小于 184px）又带尺寸动画时，每个新尺寸要合成一次，2 倍屏下 lg 约 47ms 会掉帧。小控件应使用 sm 或 md。不影响静态显示和位移动画。
- 首次出现某档位有一次性冷启动成本，在 `setup()` 里预热当前主题三档。
- 窗口拖到不同缩放的显示器上，会各合成一次。

## 实现与修复记录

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

不属于主题定制，但同一轮处理。完整约定与全部组件总表见 [width.md](../width.md)。

- 输入类（Input / Textarea / NumberInput / DateInput / TimeInput / Select / Autocomplete / DatePicker）：预设里的 `min_width` 改名 `default_width`，只当 `sizeHint`（新增 `_shared/fields/width_mixin.py` 的 `SuggestedWidthMixin`），外框用 `release_width_floor` 解除下限；删除 Input / DateInput 拦截 `setFixedWidth` 等三个方法与 `_user_width_locked`，以及 Select 的设宽转发。顺带修好：Textarea 设宽被无视、Autocomplete 与 DatePicker 设窄宽度时内层外框超出外壳。
- NumberInput 不再有建议宽度，删除 `NUMBER_INPUT_MIN_WIDTHS`（公开导出，属于不兼容改动）。
- 内容型（Button / Chip / Checkbox / Radio / Switch / Badge / Pagination / Tabs / InputOtp）水平策略统一为 `Maximum`，对齐官方 `inline-flex` / `max-w-fit`；这些组件的 `minimumSizeHint` 等于 `sizeHint`，所以仍不会被压窄。Button 原为 `Minimum`（会被布局拉宽）。Badge 竖排不再被拉满、头像不再居中错位。
- Select、Accordion 补 `full_width=True`；Autocomplete 改 Expanding；DatePicker / DateRangePicker 的 `full_width=True` 现在真的是 Expanding；Slider 沿滑动方向建议长度 200。
- 顺带修：`ShadowController.eventFilter` 在目标 Python 包装先被回收时不再抛异常。
- 测试：新增 `tests/shared/test_width_contract.py`；同步 `test_number_input.py`、`test_date_input_widget.py`。已写未跑。
- 已知变化：横排并排两个 Button 不再各被拉到一半宽，各自内容宽（官方横排也是如此）。

### 宽度数字有来历（2026-11-16）

查证后发现各组件的宽度数字来路不一：有照抄官方的，有自己拍的，也有抄错的（Button 最小宽实测 60 / 84 / 106，官方是 64 / 80 / 96）。原则：每个数字只能是三类之一——官方有则照抄；官方没有但 Qt 必须补则全库只用一个；其余按内容算。详见 [width.md](../width.md) 末节。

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
