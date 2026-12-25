# 装配批次验收记录

开头状态对应 2026 年 12 月 11 日，后续批次见[测量记录](README.md)。

[逐组件前后数据与批次结论](assembly_changes.md)

2026 年 12 月 11 日，Windows 11 26200、Qt 6.12.0、Python 3.11.15，深色主题。源码基点为 `998e5ce85579f6134ffd5020d4afe158f8234a54`，复测使用该基点上的工作区改动。原生场景使用 2560 × 1440、DPR 1、59.951 Hz 的桌面。离屏绘制的 DPR 2 为输出缓冲的像素比。

**批次状态为未放行。** Windows 原生字段网格、部分弹层滚动长尾、1,000 项混合页面和长列表高 DPI 绘制仍有指标超预算。后续 Table 批次尚未开工。[实施顺序与放行条件](optimization_plan.md#implementation-order)

## 原生 10 列字段网格

两个场景各创建 1,000 个实际字段，保留原始网格、内容和弹层入口。每档尺寸采 1,000 步，从改变实际滚动条开始，到 Qt 完成本轮更新为止。首绘从 `show()` 单独计时。滚动线为 p95 ≤ 6.5 ms 和 p99 ≤ 8.33 ms。

| 场景 | 构建 / 首绘 | 1280 × 760 p50 / p95 / p99 | 2560 × 1440 p50 / p95 / p99 | 2K 超过 8.33 ms |
|---|---:|---:|---:|---:|
| Autocomplete | 3.658 s / 1.631 s | 5.08 / 8.86 / 14.83 ms | 7.29 / 13.07 / 18.21 ms | 259 / 1,000 |
| Select | 3.459 s / 1.144 s | 6.44 / 11.57 / 25.61 ms | 8.36 / 14.26 / 22.87 ms | 514 / 1,000 |

接手前同场景的 Autocomplete 构建为 15.206 s。早期 90 步原生采样的 2K 滚动 p95 / p99 为 124.12 / 302.08 ms。现有实现保留视口两端渐变，通过窄带减少重绘。原生剖析显示慢帧集中在 Qt 更新阶段。渐变与滚动内容交叠的区域需要再次绘制，输入框文案、背景、文本编辑区及触发按钮是主要工作量。上一轮同为 1,000 步采样，Autocomplete 构建为 3.287 s，2K 滚动 p95 / p99 为 12.29 / 20.62 ms。

## Listbox

离屏宿主 1280 × 760，沿用 `add_item()` 逐项入口。每档 5 次独立重建、1,000 次滚动采样、125 次 DPR 1 整窗绘制、75 次 DPR 2 整窗绘制。300、1,000、3,000 项的样式分别下发 300、1,000、3,000 次。

| 条目数 | 构建 p95 | 首绘 p95 | 滚动 p95 / p99 | 绘制 p95 DPR 1 / 2 |
|---:|---:|---:|---:|---:|
| 300 | 0.372 s | 0.100 s | 2.69 / 3.28 ms | 2.37 / 3.98 ms |
| 1,000 | 0.989 s | 0.272 s | 2.90 / 3.60 ms | 2.30 / 3.79 ms |
| 3,000 | 3.495 s | 0.985 s | 5.79 / 7.70 ms | 4.60 / 5.64 ms |

1,000 和 3,000 项构建达到 2.5 s 和 8 s 的门槛，三档滚动在两轮测量均达到 120 Hz CPU 预算。3,000 项 DPR 2 整窗重绘 p95 先测得 7.58 ms，复测为 5.64 ms，120 Hz 绘制预算仍需确认稳定性。三档 DPR 2 均超过 3.2 ms。3,000 项首绘超过大面板 800 ms 的第一阶段目标。

## 单组件和真实内容弹层

每项构建和打开各采 30 次。打开样本要求弹层可见，重开取确认关闭后下一次打开。单组件滚动场景各取 1,000 个样本。

| 组件 | 热构建 p95 | 首开 / 重开 p95 | CPU 绘制 p95 | 滚动 p95 / p99 |
|---|---:|---:|---:|---:|
| Autocomplete | 3.80 ms | 66.73 / 7.07 ms | 1.25 ms | 3.23 / 4.30 ms |
| Select | 4.34 ms | 64.07 / 6.52 ms | 1.35 ms | 3.35 / 5.22 ms |
| Dropdown | 1.64 ms | 53.46 / 6.89 ms | 1.59 ms | 2.20 / 2.72 ms |
| ContextMenu | 1.83 ms | 85.07 / 13.88 ms | 3.08 ms | 4.23 / 7.26 ms |
| MenuBar | 5.56 ms | 93.07 / 14.91 ms | 3.49 ms | 5.12 / 7.53 ms |
| Calendar | **22.04 ms** | — | 1.78 ms | — |
| RangeCalendar | **24.65 ms** | — | 1.80 ms | — |
| DatePicker | 5.90 ms | 34.80 / 6.01 ms | 2.28 ms | — |
| DateRangePicker | 8.53 ms | 75.93 / 11.81 ms | 4.76 ms | — |

表中的 10 ms 门槛适用于复合控件热构建。首开和重开门槛分别为 100 ms 和 50 ms。Calendar、RangeCalendar 的设置日期操作 p95 分别为 4.40 和 2.54 ms，各只有 12 个样本。整批的公开行为、跨平台外观对照和 120 / 240 Hz 实际呈现仍待完整验证。现有桌面采样记录的是 CPU 与 Qt 更新耗时。

菜单的滚动结果来自 `menu-final-retest.json`，每项采 1,000 次有效位移。到达某一端时，采样器用同样的步长反向移动。

相关回归分片已通过。一次 Windows 上的离屏联合回归在构造 Dropdown 的图形效果时以访问冲突退出，同一命令重跑为 64 项通过。崩溃尚未稳定复现。

## 12 月 13 日构建复测

Windows 原生复测在暗色主题下调用预览的同一个网格构建函数，每个场景创建 1,000 个夹具，计时到网格装配完成。每个 ScrollShadow 夹具含 80 个可选中文本控件，共计 80,000 个。单件结果来自独立的离屏基准，每项取 30 个构建样本。

| 场景 | 用户预览构建 | 原生复测构建 | 离屏单件构建 p95 |
|---|---:|---:|---:|
| Calendar | 18.306 s | 23.822 s | 25.045 ms |
| RangeCalendar | 18.670 s | 21.997 s | 22.314 ms |
| DateRangePicker | 10.709 s | 10.928 s | 7.136 ms |
| ScrollShadow（每个 80 个 Text） | 65.714 s | 82.677 s | 44.037 ms |

日历继续超出 10 ms 复合控件门槛。DateRangePicker 本轮单件 p95 从 10.556 ms 降至 7.136 ms，批量构建仍约 11 s。DatePicker 本轮单件 p95 为 10.134 ms。ScrollShadow 的 80 个 Text 装配场景没有独立的批量构建门槛，主要耗时来自文本控件初始化与加入布局。批次维持未放行。

随后合并文本右键菜单、平滑滚动和滚动条悬停的应用级 Qt 事件分派，并在创建日历日期格时直接应用最终状态。Text 在建立文本交互之前设置颜色和选区调色板。下表沿用相同的 Windows 1,000 项夹具，离屏单件采样增加到每项 60 次。

| 场景 | 原生 1,000 项构建 | 离屏单件构建 p95 |
|---|---:|---:|
| Calendar | 12.652 s | 8.785 ms |
| RangeCalendar | 16.020 s | 9.555 ms |
| DateRangePicker | 8.158 s | 7.286 ms |
| ScrollShadow（每个 80 个 Text） | 60.428 s | 28.064 ms |

Calendar、RangeCalendar、DateRangePicker 和 DatePicker（5.999 ms）达到本轮单件 10 ms 门槛，ContextMenuItem（1.099 ms）和 Input（1.419 ms）达到 2 ms。ScrollShadow 原规模相对此前本机复测减少 22.249 s，80,000 个 Text 的完整装配仍需约一分钟。整批放行仍取决于原生字段滚动、长列表首绘和高 DPI 绘制。

## 12 月 13 日 ScrollShadow 与下拉弹层

渐变带在该端首次可见时创建，后续复用。两端都无需显示时跳过阴影颜色查找和几何计算，圆角裁剪路径按外观复用。Windows 原生空容器分别测了三批，每批 1,000 个。原版预览装配保留 1,000 个 ScrollShadow 和 80,000 个可选中的 Text。

| 场景 | 本轮改动前 | 本轮改动后 |
|---|---:|---:|
| Windows 原生 1,000 个空容器，配对复测三批中位数 | 683.4 ms | 565.5 ms |
| Windows 原生 1,000 个空容器，配对复测各批单件 p95 | 1.04–1.15 ms | 0.90–1.05 ms |
| Windows 原生预览原规模构建，配对复测各一次 | 50.208 s | 50.581 s |

配对复测只替换 ScrollShadow 的实现，两端都校验了实际容器和 Text 数量。此前独立构建分别测到 60.428 s 和 50.678 s。配对结果显示，空容器构建有改善，原规模构建在这轮阴影改动后仍约 50 秒。

弹层按原有 12 项夹具调用组件打开入口。Windows 原生采样分别启动三个进程并等待弹层稳定。下表每行每种平台均有 1,000 个实际滚动位移。在 Windows 原生另外两轮中，Dropdown 的 p99 分别为 11.61 ms 和 11.11 ms，Select 为 8.31 ms 和 3.97 ms，Autocomplete 为 3.95 ms 和 4.11 ms。相同 540 × 420 宿主下，弹层有效滚动范围保持一致。

| 弹层 | 滚动范围 | Windows 原生 p95 / p99 | 离屏 p95 / p99 | 离屏首开 / 重开 p95 |
|---|---:|---:|---:|---:|
| Dropdown | 206 px | 6.24 / **12.53** ms | 3.13 / 5.15 ms | 40.06 / 9.69 ms |
| Select | 412 px | 2.80 / 3.52 ms | 1.99 / 4.04 ms | 38.78 / 7.58 ms |
| Autocomplete | 412 px | 3.42 / **9.61** ms | 3.26 / 4.30 ms | 43.47 / 8.65 ms |

120 Hz CPU 滚动预算为 p95 ≤ 6.5 ms、p99 ≤ 8.33 ms。三种弹层离屏均达标，Windows 原生 Dropdown 和 Autocomplete 的 p99 仍有超标轮次。原生试跑时 Select 也有一轮 p99 为 9.47 ms。1,000 个原生字段网格的 2560 × 1440 滚动 p95 / p99 为 Autocomplete **11.87 / 28.28 ms**、Select **14.68 / 18.10 ms**。两者原生构建分别为 2.899 s 和 3.030 s。桌面为 59.951 Hz，记录的是 CPU 与 Qt 更新耗时。

| 大内容场景 | 构建 p95 | 首绘 p95 | 离屏滚动 p95 / p99 | DPR 2 整窗绘制 p95 |
|---|---:|---:|---:|---:|
| 3,000 Text | 1.036 s | 147 ms | 3.81 / 5.22 ms | 3.09 ms |
| 1,000 混合项 | 1.660 s | 329 ms | **12.22 / 25.79 ms** | **22.17 ms** |
| 3,000 ListboxItem | 1.879 s | 545 ms | 3.74 / 5.53 ms | 5.23 ms |

5 轮独立装配，各场景共 1,000 次有效滚动位移。1,000 混合项达到 16 ms 的阶段性 p95 目标，仍超出 120 Hz CPU 预算。3,000 ListboxItem 首绘达到 800 ms 的阶段目标，DPR 2 整窗绘制超过 3.2 ms。ScrollShadow 横向、纵向在两种背景色和三个滚动位置共 12 组截图逐像素比对一致，DPR 1 和 2 各比对一次。三个弹层均通过实际投递 Qt 滚轮事件并检查两端渐变。事件路由、文本与日期相关回归通过 413 项，ScrollShadow 与三个弹层相关回归通过 251 项，两组有重叠。

## 12 月 13 日 ScrollShadow 整体装配复测

预览在创建外层滚动区、网格、内层 ScrollShadow 和 Text 时传入各自最终父级，减少 Qt 给已装配子树重新设置父级的成本。夹具仍同步构建 1,000 个 ScrollShadow 和 80,000 个可选中的 Text。原生复测逐行验证了文字和选择标志，首个容器有 1,540 px 的垂直滚动范围，首绘截图与旧版哈希一致。另测过滚到末端后的阴影和预览重载。

| Windows 预览阶段 | 改动前 | 仅为内层容器和 Text 指定父级 | 整条装配路径指定父级 |
|---|---:|---:|---:|
| 命令打印的夹具构建 | 49.30–50.53 s | 20.99 s | 21.77–22.01 s |
| 构造窗口，含夹具构建与网格布局 | 71.91–73.29 s | 57.08 s | 35.10–35.41 s |
| 窗口 show 至 Qt 完成首绘 | 11.28–11.53 s | 10.54 s | 11.15 s |

离屏 60 次的单个 80 行夹具构建 p95 为 20.13 ms，滚动 p95 / p99 为 1.33 / 1.74 ms，共 1,000 次有效位移。ScrollShadow、Text 和文本右键菜单的 212 项回归通过。完整装配仍需约 22 秒，原生首绘仍超过 11 秒。两项继续单列，避免构建改动只把耗时移到首次显示。

## 12 月 13 日日期组件构建复测

Windows 原生预览保留原有数据、8 列布局和 1,000 个真实组件。改动前后各跑两轮，每次启动独立进程。日历先应用容器样式再装配子树，星期名称随表头创建。日期输入复用 ICU 格式模板，统一计算日期段字体，并在有描述或错误时创建辅助标签。预览为三种日期控件直接传入最终父级。

| 场景 | 1,000 项构建改动前 | 1,000 项构建改动后 | 离屏单件构建 p95 前 → 后 |
|---|---:|---:|---:|
| Calendar | 12.44–13.55 s | 7.62–8.22 s | 10.01 → 9.54 ms |
| RangeCalendar | 12.19–12.21 s | 7.98–8.52 s | 10.43 → 9.20 ms |
| DateRangePicker | 6.40–6.60 s | 3.83–3.99 s | 6.05 → 4.71 ms |

改动后补测一轮先独立构建组件、再加入布局，三个场景分别为 7.84 s、7.88 s、4.16 s。两种装配方式的耗时接近，日历的批量收益主要来自组件构建路径。含窗口和网格布局的构建时间，Calendar 从 15.21–16.78 s 降至 10.21–10.91 s，RangeCalendar 从 14.86 s 降至 10.62–11.18 s，DateRangePicker 从 8.79–9.04 s 降至 6.11–6.12 s。此后从 show 到收到首个绘制事件，三个场景分别为 3.16–3.53 s、3.21–3.72 s、1.20–1.62 s。

离屏每项构建采 60 次，三项均低于单件 10 ms 构建门槛。DateRangePicker 首开 p95 从 39.46 降至 37.60 ms，重开从 14.16 降至 12.82 ms。离屏单件首绘 p95 中，Calendar 从 8.27 升至 10.23 ms，RangeCalendar 从 9.69 升至 9.86 ms，DateRangePicker 从 7.88 降至 6.96 ms。日期组件、时间输入与字体合同共 267 项回归通过。深浅主题、范围、多月、从右到左布局和标签位置共九组离屏截图逐像素一致。批量构建尚无数值门槛，整批状态维持未放行。[Windows 原生分段耗时](data/assembly-2026-12-13/date-native-build.json) · [离屏基线](data/assembly-2026-12-13/date-single-before.json) · [离屏复测](data/assembly-2026-12-13/date-single-after.json)

## 12 月 14 日日期组件构建复测

日历日期格按已知行列直接定位，每月使用一个 Qt 按钮组分发点击，星期名条使用单层布局。每个日期格仍是独立的 Qt 按钮，换月可复用，运行时切换从右到左布局会同步镜像日期列。日期数字绘制复用当月的常态与选中字体。日期输入去掉一层容器，直接定位始终浮起的标签。日期组件的图标按钮首次应用样式时就使用最终边长。

| 场景 | 原生 1,000 项构建前 | 原生 1,000 项构建后 | 两轮平均耗时降幅 | 离屏单件构建 p95 |
|---|---:|---:|---:|---:|
| Calendar | 9.85–10.76 s | 6.70–7.30 s | 32% | 7.69 ms |
| RangeCalendar | 9.65–11.20 s | 6.68–6.85 s | 35% | 8.70 ms |
| DateRangePicker | 4.37–4.56 s | 3.40–3.47 s | 23% | 7.38 ms |

前后各跑两轮独立进程，使用 Windows 平台、深色主题和相同的 8 列预览。所有样本均核对了 1,000 个实际组件。构造窗口加上从 show 到首个绘制事件，改动后三项分别为 12.59–13.50 s、12.14–13.06 s、6.75–6.79 s。

离屏单件各采 60 次。Calendar 首绘 p95 为 8.23 ms，较 12 月 13 日的 10.23 ms 回落。DateRangePicker 本轮首开和重开 p95 为 49.78 和 11.39 ms。另用改动前后的代码各重跑 60 次 DateRangePicker，单件构建中位数从 4.46 降至 3.78 ms，p95 从 9.45 升至 9.70 ms，弹层首开和重开 p95 分别从 53.65 升至 56.94 ms、从 15.57 升至 19.29 ms。构建、首开和重开仍分别低于 10、100 和 50 ms 的门槛，长尾仍有波动。386 项日期、时间输入、字体和按钮回归通过，九组离屏外观截图逐像素一致。批量构建尚无数值门槛，整批状态维持未放行。[Windows 原生分段耗时](data/assembly-2026-12-14/date-native-build.json) · [离屏单件复测](data/assembly-2026-12-14/date-single-after.json) · [范围选择器配对基线](data/assembly-2026-12-14/date-range-picker-paired-before.json) · [范围选择器配对结果](data/assembly-2026-12-14/date-range-picker-paired-after.json)

## 12 月 14 日第一轮剩余指标复测

继续沿用相同夹具和性能门槛。Input 每轮采 100 次单件热构建，Windows 原生场景各采 1,000 次有效滚动位移，Listbox 以原有 3,000 条、DPR 2 整窗绘制夹具采 75 次。ScrollShadow 专项暂缓。

| 场景 | 本轮改动前 | 本轮复测 | 预算 |
|---|---:|---:|---:|
| Input 热构建 p95 | 2.265 ms | 1.400 / 1.493 ms | ≤ 2 ms |
| Autocomplete 原生 1,000 项网格滚动 p95 / p99 | 13.457 / 29.517 ms | 10.623 / 21.390 ms | ≤ 6.5 / 8.33 ms |
| Select 原生 1,000 项网格滚动 p95 / p99 | 12.785 / 15.639 ms | 12.166 / 14.463 ms | ≤ 6.5 / 8.33 ms |
| Dropdown 原生弹层滚动 p95 / p99，三轮 | 4.779 / 10.410 ms | 2.613 / 3.222、3.006 / 8.770、2.890 / 9.397 ms | ≤ 6.5 / 8.33 ms |
| Listbox 3,000 项 DPR 2 整窗绘制 p95 | 7.070 ms | 4.598 ms | ≤ 3.2 ms |

Input 编辑区使用固定的透明背景样式和原生调色板，悬停和聚焦只更新外框的交互颜色。Select 复用已计算的只读文案版式。Popover 缓存合适尺寸的静态外框，缩放绘制仍走直接路径。Listbox 省略对勾占位子控件及未显示对勾时的绘制，保留左右布局中的原有像素位置。纯列表的 3,000 项构建 p95 为 2.055 s，首绘 p95 为 678.148 ms。

## 12 月 14 日后续验收

Listbox 将对勾控制器延迟到首次播放选中动画，单行标题直接加入原横向布局。添加描述时，标题和描述再共用一个纵向布局。Select 首次打开弹层时通过列表项同步对勾终态。Listbox 的 3,000 项构建 p95 从 2.118 s 降到 1.503–1.675 s。双主题、三种尺寸、左右布局、两档宽度、两种变体以及 DPR 1 和 2 共 96 组整窗对照截图逐像素一致。滚轮复核覆盖真实弹层滚动和两端渐变显隐。

| 场景 | 本次复测 | 预算 |
|---|---:|---:|
| Autocomplete 原生 2560 × 1440 网格滚动 p95 / p99，两轮 | 9.436 / 12.712、14.227 / 21.342 ms | ≤ 6.5 / 8.33 ms |
| Select 原生 2560 × 1440 网格滚动 p95 / p99，两轮 | 10.363 / 12.494、14.807 / 18.107 ms | ≤ 6.5 / 8.33 ms |
| Listbox 3,000 项 DPR 2 整窗绘制 p95，三轮 | 4.053、3.706、4.711 ms | ≤ 3.2 ms |
| Dropdown 原生弹层滚动 p95 / p99，三轮 | 2.331 / 3.216、2.737 / 3.604、2.743 / 3.579 ms | ≤ 6.5 / 8.33 ms |

两个网格各保留 1,000 个真实控件和每个窗口尺寸 1,000 次有效滚动位移。Listbox 保留 3,000 个实际列表项、23 个可见条目和每轮 75 次整窗绘制。Windows 离屏单进程复测曾在构造 Dropdown 按压效果时触发访问冲突。随后分项复测通过，按文件分配进程的同批回归共通过 372 项。[Autocomplete 样本](data/assembly-2026-12-14/autocomplete-native-followup.json) · [Select 样本](data/assembly-2026-12-14/select-native-followup.json) · [三轮绘制和网格对照样本](data/assembly-2026-12-14/)

同一工作树另跑一轮原夹具。Autocomplete 和 Select 的 Windows 2560 × 1440 网格各采 1,000 步，p95 / p99 分别为 11.529 / 28.638 ms 和 12.177 / 15.054 ms。Listbox 保留 3,000 项和 23 个可见项，75 次 DPR 2 整窗绘制 p95 为 4.970 ms。三项均超过上表预算。只复用视口中段的试验缩小了网格重绘区域，但跨滚动边界时出现像素差异，耗时也超过预算。将 Listbox 标题交给行绘制的试验在像素一致时仍超过预算。这两项试验留在临时脚本中。[Autocomplete 样本](data/assembly-2026-12-14/autocomplete-native-recheck.json) · [Select 样本](data/assembly-2026-12-14/select-native-recheck.json) · [Listbox 样本](data/assembly-2026-12-14/listbox-3000-recheck.json)

## 12 月 14 日 Listbox 纯文本行绘制

`Listbox.add_item()` 创建的纯文本行由行自身绘制标题和勾选标记，添加描述、快捷键或前后置内容时按需创建子控件布局。运行保留 3,000 个实际列表项、23 个可见列表项和 98,246 px 的滚动范围，每轮采 75 次 DPR 2 整窗绘制。初版三轮 p95 为 **2.926、2.977、2.984 ms**，构建 p95 为 **0.682、0.732、0.716 s**。Windows 原生截图发现选中态的省略文字在标题裁剪边缘有少量色差，补上裁剪后，Windows 与离屏各 96 组截图逐像素一致，覆盖双主题、三种尺寸、左右布局、窄宽窗口、选中、禁用、分割线、快捷键和运行时修改。修正版最近一次 DPR 2 绘制 p95 为 **3.727 ms**，尚未稳定低于 3.2 ms，构建 p95 为 **0.889 s**。[初版第 1 轮](data/assembly-2026-12-14/listbox-3000-inline-1.json) · [初版第 2 轮](data/assembly-2026-12-14/listbox-3000-inline-2.json) · [初版第 3 轮](data/assembly-2026-12-14/listbox-3000-inline-3.json) · [修正版复测](data/assembly-2026-12-14/listbox-3000-inline-clip.json)

进一步复用普通标题的文字排版，三轮绘制 p95 为 **3.546、2.509、3.176 ms**，其中一轮超过门槛。离屏和 Windows 各 96 组截图仍逐像素一致，另有 96 组 Windows 双向文本与内容边距截图一致。[第 1 轮](data/assembly-2026-12-14/listbox-3000-inline-static-1.json) · [第 2 轮](data/assembly-2026-12-14/listbox-3000-inline-static-2.json) · [第 3 轮](data/assembly-2026-12-14/listbox-3000-inline-static-3.json)

两个原生字段网格仍超出预算。将输入框焦点与悬停过滤移到对应 Qt 事件的试验未带来稳定收益，已撤回。缓存字段绘制可降低中位数，但未稳定达到 p95 / p99 门槛，且试验版本没有覆盖样式与编辑状态切换的缓存失效。

保留缩放绘制的正确裁剪及局部样式表兼容后，工作树三轮 Listbox DPR 2 绘制 p95 为 **4.015、4.258、3.555 ms**。Windows 原生及缩放后的像素对照复测通过，Listbox 两个测试文件共通过 79 项。两个原生网格在每个窗口尺寸 1,000 次滚动下的 2560 × 1440 p95 / p99 为 Autocomplete **10.875 / 14.776 ms**、Select **13.096 / 16.952 ms**。直接平移 Windows backing store 的原型偶尔达到滚动预算，但产生渐变残影。补齐重绘的版本在各 11 个滚动位置像素一致，p95 仍超线。原型均留在临时脚本。[Listbox 第 1 轮](data/assembly-2026-12-14/listbox-3000-inline-current-1.json) · [第 2 轮](data/assembly-2026-12-14/listbox-3000-inline-current-2.json) · [第 3 轮](data/assembly-2026-12-14/listbox-3000-inline-current-3.json) · [Autocomplete](data/assembly-2026-12-14/autocomplete-native-inline-recheck.json) · [Select](data/assembly-2026-12-14/select-native-inline-recheck.json)

## 12 月 14 日 Select 省略文案缓存

Select 只读字段的文字缓存原先要求省略后的文案与原文相同。原生网格的 `sm` 列文本区约 68 px，几乎每个字段都需要省略，缓存命中为 0。现在只要文案不含从右到左字符、嵌入控制和制表符，就缓存实际显示的 `QStaticText`，并跳过透明面板的绘制。

| 场景 | 改动前，同一工作树 | 改动后两轮 | 预算 |
|---|---:|---:|---:|
| Autocomplete 原生 2560 × 1440 网格滚动 p95 / p99 | 11.133 / 15.637 ms | 11.902 / 14.886、11.347 / 13.934 ms | ≤ 6.5 / 8.33 ms |
| Select 原生 2560 × 1440 网格滚动 p95 / p99 | 13.742 / 33.663 ms | 10.844 / 13.561、10.441 / 13.287 ms | ≤ 6.5 / 8.33 ms |
| Dropdown 原生弹层滚动 p95 / p99 | 3.358 / 9.463 ms | 2.094 / 2.740 ms | ≤ 6.5 / 8.33 ms |
| Autocomplete 原生弹层滚动 p95 / p99 | 1.871 / 2.548 ms | 2.196 / 4.802 ms | ≤ 6.5 / 8.33 ms |
| Listbox 3,000 项 DPR 2 整窗绘制 p95 | 3.032 ms | 2.520、3.500、2.400 ms | ≤ 3.2 ms |

Select 的 2K 滚动中位数从 7.584 降到 6.466–6.692 ms，Autocomplete 本轮未改代码，数值在运行间波动。三个弹层各有一轮达标，Autocomplete 弹层有 1 步超过 8.33 ms，Dropdown 在改动前的一轮为 19 步。Listbox 四轮中三轮过线。两个网格、弹层长尾和 Listbox 仍未稳定达标，批次维持未放行。

改动前后各在同一个控件上渲染对比。离屏 960 组逐像素一致。Windows 原生 960 组中 936 组一致，其余 24 组都在字母 A 的脚端有一个抗锯齿像素不同，DPR 1 和 2 各占一半。对比覆盖双主题、两种尺寸、左右布局、三档宽度、启用与禁用、中英文、数字、标点、空格、表情、制表符和混合双向文本。Input、Select、Autocomplete、数字和日期输入共 252 项回归通过。Listbox 用改动前的行实现重新生成基线，整窗、自定义样式和缩放三组各 96 组截图逐像素一致。

逐步统计显示，2K 网格每步滚动重绘约 250–360 个控件，其中 `Select`、`Input`、`InputWrapper` 各 50 个。一个字段的整行重绘约 0.1 ms，8 px 条带和整行耗时相同，底部 40 px 渐变带每步额外重绘约两行。慢样本的重绘数量与快样本相差不到 5%。交换间隔设为 0、关闭 Python 垃圾回收均未改变长尾。[Select 第 1 轮](data/assembly-2026-12-14/select-native-elided-cache-1.json) · [Select 第 2 轮](data/assembly-2026-12-14/select-native-elided-cache-2.json) · [Autocomplete 第 1 轮](data/assembly-2026-12-14/autocomplete-native-elided-cache-1.json) · [Autocomplete 第 2 轮](data/assembly-2026-12-14/autocomplete-native-elided-cache-2.json) · [Dropdown 弹层](data/assembly-2026-12-14/dropdown-native-popup-elided-cache.json) · [Autocomplete 弹层](data/assembly-2026-12-14/autocomplete-native-popup-elided-cache.json) · [Listbox 三轮](data/assembly-2026-12-14/)

同一 2K 网格上调用 `set_visibility("none")` 隐藏两端渐变，各连续采三轮 400 步。Select 的 p50 从 6.33–6.68 ms 降到 3.47–3.80 ms，p95 从 10.61–11.48 ms 降到 5.32–7.42 ms。Autocomplete 的 p50 从 6.44–7.22 ms 降到 3.74–3.89 ms，p95 从 8.90–12.23 ms 降到 5.29–7.67 ms。把渐变高度设为 0 结果相同，恢复后回到原值。两端渐变带约占每步滚动耗时的 45%，是剩余超标项里最大的单项，但隐藏后 p95 仍在 6.5 ms 上下波动，单独去掉渐变也不能稳定达标。此前“隐藏渐变控件没有收益”的分解试验无效，因为滚动时 `_sync_shadows` 会把隐藏的渐变控件重新显示。

渐变带挂在滚动内容上是有意为之，见 `_sync_shadows`。每步滚动时 Qt 先平移视口像素，再由 `sync` 把渐变控件移回视口边缘，移动会把渐变带及其上方一步滚距的区域标为重绘。同一网格上测了两种写法。把渐变控件改挂到视口会失去像素平移，每步重绘约 2,770 个控件，p50 为 39–41 ms。在内容移动前预先反向移动渐变控件，p50 为 32–35 ms。两者都远差于现有的 7.6–8.2 ms，已放弃。隐藏渐变时每步重绘约 110 个控件，显示时约 310 个。

## 12 月 14 日原生网格触发器绘制缓存复测

Select 和 Autocomplete 放在 ScrollShadow 中且使用内置触发器时，复用静止字段的绘制结果。Qt 在字段或子控件更新时淘汰其位图，悬停和聚焦时仍实时绘制。非整数 DPR 时沿用直接绘制。原生对照沿用 1,000 个真实字段、2560 × 1440 窗口和每轮 1,000 次有效滚动位移，使用 Qt 默认位图缓存容量。

| 场景 | 同工作树关闭触发器缓存 | 最终实现两轮 | 预算 |
|---|---:|---:|---:|
| Select 网格滚动 p95 / p99 | 11.233 / 13.273 ms | 5.894 / 7.776、6.054 / 7.917 ms | ≤ 6.5 / 8.33 ms |
| Autocomplete 网格滚动 p95 / p99 | 11.024 / 15.045 ms | 5.653 / 7.531、5.548 / 7.358 ms | ≤ 6.5 / 8.33 ms |

Select 原生首绘由基线 0.798 s 增至 1.027–1.406 s，Autocomplete 由 0.931 s 增至 1.090–1.391 s。最终两轮的滚动分位数达标，仍各有 1–7 次位移超过 8.33 ms。两种字段在 Windows 的 DPR 1、1.25 和 2 下，分别对照初始、换值、悬停、聚焦、主题变化和改宽后的触发器截图，共 36 组逐像素一致。

ScrollShadow 原生装配复测确认保留了 1,000 个容器和 80,000 个可选中 Text，夹具构建 25.163 s，窗口完整构造 40.435 s，首次绘制 11.339 s。此前同规模夹具构建为 21.77–22.01 s。另取原夹具测了 50 个容器和 4,000 个 Text。剖析记录中，Text 构造累计 1.461 s，其中 Qt 启用文字选区的 `setTextInteractionFlags` 为 0.577 s。ScrollShadow 自身的构造累计 0.076 s。[ScrollShadow 样本](data/assembly-2026-12-14/scroll-shadow-native-trigger-recheck.json)

[Select 基线](data/assembly-2026-12-14/select-native-trigger-baseline.json) · [第 1 轮](data/assembly-2026-12-14/select-native-trigger-cache-1.json) · [第 2 轮](data/assembly-2026-12-14/select-native-trigger-cache-2.json) · [Autocomplete 基线](data/assembly-2026-12-14/autocomplete-native-trigger-baseline.json) · [第 1 轮](data/assembly-2026-12-14/autocomplete-native-trigger-cache-1.json) · [第 2 轮](data/assembly-2026-12-14/autocomplete-native-trigger-cache-2.json)

## 12 月 14 日 ScrollShadow 批量构建复测

`Text` 复用相同配置的 `QFont`，并缓存默认正文与选区的调色板和 QSS。按基线、改动、改动、基线的顺序，在同一 Windows 工作树运行四个独立进程。基线只替换 `Text._apply_font` 和 `Text._apply_color` 为改动前的实现。四轮均验证了 1,000 个 ScrollShadow 和 80,000 个原生可选中的 Text。

| 指标 | 两轮基线 | 两轮改动后 |
|---|---:|---:|
| 夹具构建 | 29.081 / 30.243 s | 23.890 / 21.555 s |
| 窗口完整构造 | 43.242 / 45.058 s | 37.576 / 35.672 s |
| 首次绘制 | 11.444 / 11.092 s | 11.436 / 11.187 s |

两轮平均夹具构建减少 6.940 s（23.4%），窗口构造减少 7.526 s（17.0%），首绘耗时仍约 11 s。Windows 浅深主题、DPR 1 和 2 的 20 组截图逐像素一致，覆盖滚动顶部、中段、底部、文字选区、透明度、富文本和父级 QSS。滚到底后用鼠标选中末行文字，并通过 Ctrl+C 核对剪贴板。Text、ScrollShadow、文本右键菜单、Link、主题配置与字体相关回归共 436 项通过。组合夹具尚无批量构建合格线。

[基线 1](data/assembly-2026-12-14/scroll-text-paired-baseline-1.json) · [基线 2](data/assembly-2026-12-14/scroll-text-paired-baseline-2.json) · [改动后 1](data/assembly-2026-12-14/scroll-text-paired-cached-1.json) · [改动后 2](data/assembly-2026-12-14/scroll-text-paired-cached-2.json)

## 复现

原始样本由下列命令写入 `%TEMP%\hsui-assembly-recheck`。原始结果分别见 [12 月 11 日样本](data/assembly-2026-12-11/) 和 [12 月 13 日 ScrollShadow 与弹层样本](data/assembly-2026-12-13/)。

```powershell
$out = Join-Path $env:TEMP 'hsui-assembly-recheck'
New-Item -Path $out -ItemType Directory -Force | Out-Null
uv run --no-sync .\benchmarks\preview.py --case Calendar --count 1000
uv run --no-sync .\benchmarks\preview.py --case RangeCalendar --count 1000
uv run --no-sync .\benchmarks\preview.py --case DateRangePicker --count 1000
.venv\Scripts\python.exe -B benchmarks/run.py --suite single --filter '^(Calendar|RangeCalendar|DateRangePicker):' --repeat 60 --timeout 180 --output "$out/date-single-after.json"
.venv\Scripts\python.exe -B benchmarks/native_preview.py --case autocomplete --count 1000 --steps 1000 --output "$out/autocomplete-native-retest.json"
.venv\Scripts\python.exe -B benchmarks/native_preview.py --case select --count 1000 --steps 1000 --output "$out/select-native-retest.json"
.venv\Scripts\python.exe -B benchmarks/run.py --suite mass --filter '^listbox:(300|1000|3000)$' --repeat 5 --scroll-steps 200 --timeout 360 --output "$out/listbox.json"
.venv\Scripts\python.exe -B benchmarks/run.py --suite mass --filter '^listbox:3000$' --repeat 5 --scroll-steps 200 --timeout 360 --output "$out/listbox-3000-retest.json"
.venv\Scripts\python.exe -B benchmarks/run.py --suite single --filter '^(ContextMenu|MenuBar|Calendar|RangeCalendar|DatePicker|DateRangePicker|Select|Autocomplete|Dropdown):' --repeat 30 --scroll-steps 1000 --timeout 360 --output "$out/single.json"
.venv\Scripts\python.exe -B benchmarks/run.py --suite single --filter '^Autocomplete:' --repeat 30 --scroll-steps 1000 --timeout 360 --output "$out/autocomplete-popup-final-retest.json"
.venv\Scripts\python.exe -B benchmarks/run.py --suite single --filter '^(ContextMenu|MenuBar|Calendar|RangeCalendar|DatePicker|DateRangePicker):' --repeat 30 --scroll-steps 1000 --timeout 360 --output "$out/menu-date.json"
.venv\Scripts\python.exe -B benchmarks/run.py --suite single --filter '^(ContextMenu|MenuBar|Calendar|RangeCalendar):' --repeat 30 --scroll-steps 1000 --timeout 360 --output "$out/assembly-final-retest.json"
.venv\Scripts\python.exe -B benchmarks/run.py --suite single --filter '^(ContextMenu|MenuBar):' --repeat 30 --scroll-steps 1000 --timeout 360 --output "$out/menu-final-retest.json"
.venv\Scripts\python.exe -B benchmarks/run.py --suite single --filter '^(DatePicker|DateRangePicker):' --repeat 30 --timeout 360 --output "$out/picker-final-retest.json"
.venv\Scripts\python.exe -B benchmarks/run.py --suite single --filter '^(Calendar|RangeCalendar):' --repeat 30 --timeout 360 --output "$out/calendar-final-retest.json"
.venv\Scripts\python.exe -B benchmarks/native_preview.py --case dropdown-popup --steps 1000 --output "$out/dropdown-native-popup.json"
.venv\Scripts\python.exe -B benchmarks/native_preview.py --case select-popup --steps 1000 --output "$out/select-native-popup.json"
.venv\Scripts\python.exe -B benchmarks/native_preview.py --case autocomplete-popup --steps 1000 --output "$out/autocomplete-native-popup.json"
.venv\Scripts\python.exe -B benchmarks/native_preview.py --case scroll-shadow --count 1000 --output "$out/scroll-shadow-native-build.json"
.venv\Scripts\python.exe -B benchmarks/run.py --suite single --filter '^(Dropdown|Autocomplete|Select|ScrollShadow):' --repeat 30 --scroll-steps 1000 --timeout 180 --output "$out/scroll-popup-offscreen-after.json"
.venv\Scripts\python.exe -B benchmarks/run.py --suite mass --filter '^(mixed:1000|text:3000|listbox:3000)$' --repeat 5 --scroll-steps 200 --timeout 360 --output "$out/scroll-mass-retest.json"
```
