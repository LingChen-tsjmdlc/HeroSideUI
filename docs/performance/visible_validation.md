# 批次 2 · 可见区验收记录

2026 年 12 月 15 日，数据采集自 `35ca043b1e64d21ac5b7a91e3490af6cfbe98485` 之后的本批实现。11 个组件的改动与前后数据已记录，仍有性能和实现验收项未完成。[各组件变化表](visible_changes.md)

## 现行标准

本轮沿用 [性能优化计划](optimization_plan.md) 中的标准。轻量控件热构建 p95 ≤ 2 ms，常见复合控件 p95 ≤ 10 ms，小控件首次显示 p95 ≤ 16.7 ms。Table、Tree、Listbox 为复合数据组件，表中 1,000 / 3,000 项整体夹具按批量负载记录。Table 首阶段滚动 p95 6–9 ms，Tree 1,000 节点构建上限 900 ms，FlowLayout 首阶段滚动 p95 8–12 ms。

120 Hz 连续交互 CPU p95 ≤ 6.5 ms、p99 ≤ 8.33 ms。240 Hz CPU p95 ≤ 3.2 ms，计划优先验证单组件和局部交互。本轮完整窗口 DPR 2 绘制继续保留 3.2 ms 预算对照，放行结论限定到对应负载。200 Hz 的帧时间换算仅为先前问答，验收标准沿用原值。

## 计时与样本

Windows 原生每场景 3 轮，每轮 400 步滚动及 30 次 DPR 2 完整窗口绘制。Listbox 追加 5 轮、2,000 步滚动及 500 次绘制。离屏批量每场景 3 轮、1,200 步滚动及 45 次 DPR 2 绘制。性能进程顺序执行，采样与 pytest 分开。

滚动计时覆盖 setValue() 到当前轮 Qt 事件处理完成。完整窗口绘制复用 QPixmap，计时包含 QWidget.render()。夹具构建包含数据、同步子件和工作量探针。同步操作只计调用返回，单组件首次显示计 show() 到第一轮布局、polish 和 paint 完成。统计使用最近秩 p95 / p99，三个构建样本的 p95 为最大样本。

单组件通常改前 30 次构建、450 次绘制，改后 60 次构建、900 次绘制。Tabs 的改前和改后各以有效五标签夹具采集 60 次构建、900 次绘制。ScrollShadow 空容器改前和改后均为 120 次独立公开构造。

本机原生屏幕 2560 × 1440、DPR 1、约 59.951 Hz，物理 120 / 240 Hz 呈现待验证。DPR 2 使用双倍像素缓冲，原生字体 Microsoft YaHei UI、离屏字体 Sans Serif。环境随 JSON 记录。

## 数据来源与执行时点

原生主数据 native-after.json 合并 Table 主题修复之后的 table-native-theme-final.json 与其余四场景明确背景修复之后的 native-background-fixed-before-theme.json。离屏 mass-after.json 使用最新 Table 和 Listbox 追加数据，其余场景早于明确背景修复。来源逐项保存在 manifest.json 及各合并 JSON 的 provenance。

## 回归结果

| 独立执行范围 | 结果 | 执行时点 | 原始日志 |
| --- | --- | --- | --- |
| Tree、ScrollShadow、Accordion、Tabs、Pagination、Breadcrumbs 与共享依赖 | 626 passed, 1 skipped, 4 warnings | 明确背景及 Table 主题同步修复之前 | [日志](data/visible-2026-12-15/regression-complement-final.log) |
| Table、TreeVirtual、Listbox、Flow 与共享标签缓存 | 245 passed, 1 warning | 明确背景及 Table 主题同步修复之前，offscreen | [日志](data/visible-2026-12-15/regression-offscreen-final.log) |
| TableVirtual、TreeVirtual、Listbox | 119 passed, 1 warning | 明确背景及 Table 主题同步修复之前，Windows | [日志](data/visible-2026-12-15/regression-native-focused-final.log) |
| ScrollShadow、TableVirtual、Tabs | 138 passed, 1 warning | 明确背景修复之后，Table 主题同步修复之前，offscreen | [日志](data/visible-2026-12-15/regression-background-tabs.log) |
| TableVirtual 全部、明确背景新用例与 Tabs 夹具新用例 | 8 passed, 1 warning | Table 主题同步修复之后，Windows | [日志](data/visible-2026-12-15/regression-theme-native.log) |
| TableVirtual 全部 | 6 passed, 1 warning | Table 主题同步修复之后，offscreen | [日志](data/visible-2026-12-15/regression-theme-offscreen.log) |
| TableVirtual、TreeVirtual、ListboxVirtual 与共享标签缓存 | 43 passed, 1 warning | 文件清理后的提交前验证，offscreen | [日志](data/visible-2026-12-15/regression-precommit.log) |
| 全部提交文件 pre-commit | 通过 | 文件清理后的提交前验证 | [日志](data/visible-2026-12-15/precommit-delivery.log) |

这些切片有重叠，每次执行的数量独立保留。Table 主题修复之后只追加相关聚焦切片，完整组件切片的执行时点见上表。警告包含默认 provider 初始化与 QMouseEvent.pos() 弃用，跳过数量随原日志记录。

原生较早两次执行分别出现 Table RTL 和 Tree 动画的像素对照失败，各有 244 项通过。对照窗口加入鼠标穿透以排除外部指针悬停后，Windows 119 项及 offscreen 245 项通过。失败日志已移到本机仓库外归档，提交保留通过回归日志。

## 外观与生命周期

Table 覆盖首中末行、RTL、DPR 1 / 2、列宽、表头显隐、尺寸、主题和复杂内容兼容路径。重叠行的 QLineEdit 身份和编辑文本保留。主题切换同步 ScrollShadow 背景，明确底色的视口及清空底色的透明属性有新增回归。

Tree 覆盖前序逻辑范围、末项导航、450 ms OutCubic 展开、400 ms InOutCubic 折叠、反向中断、数据替换及主题尺寸变化。中间帧与普通嵌套裁剪路径在 DPR 1 / 2、LTR / RTL 下对照像素。

Listbox 覆盖真实项身份、可见区与缓冲、每 64 项分组、跨组显隐、字体和动态高度、追加、选择、焦点保留、普通布局恢复、替换和销毁。中文、标点、窄列省略及双向文字在 DPR 1 / 2 下对照原绘制路径。

FlowLayout 覆盖等高、瀑布流、临界宽度、RTL、文本更新、原图比例、调用方 graphics effect、缓存回收及 update() 后即时 DPR 2 导出。Accordion 主题、变体和 DPR 外观对照 16 组一致。

## 最新 Windows 原生分布

| 场景 | 滚动 p95 / p99，ms | DPR 2 完整窗口绘制 p95，ms |
| --- | ---: | ---: |
| table-virtual | 6.353 / 8.919 | 6.396 |
| tree | 3.790 / 5.349 | 3.142 |
| flow | 3.004 / 6.390 | 5.310 |
| listbox | 3.317 / 4.962 | 3.666 |
| mixed | 6.287 / 9.417 | 31.168 |

逐轮数据和主数据同时保留。

| 场景与轮次 | 滚动 p95 / p99，ms | DPR 2 绘制 p95，ms |
| --- | ---: | ---: |
| table-virtual · 1 | 5.001 / 7.454 | 6.227 |
| table-virtual · 2 | 5.687 / 6.866 | 6.581 |
| table-virtual · 3 | 7.431 / 9.801 | 6.247 |
| tree · 1 | 3.259 / 4.605 | 2.856 |
| tree · 2 | 4.487 / 6.502 | 3.383 |
| tree · 3 | 3.163 / 4.564 | 3.062 |
| flow · 1 | 1.616 / 2.548 | 3.573 |
| flow · 2 | 1.653 / 2.492 | 6.171 |
| flow · 3 | 4.509 / 8.105 | 5.023 |
| listbox · 1 | 3.430 / 4.277 | 2.802 |
| listbox · 2 | 3.747 / 5.666 | 3.666 |
| listbox · 3 | 3.091 / 3.940 | 4.768 |
| mixed · 1 | 7.508 / 12.408 | 33.440 |
| mixed · 2 | 5.480 / 6.985 | 20.575 |
| mixed · 3 | 5.878 / 9.067 | 23.071 |

### Listbox 追加五轮

| 轮次 | 滚动 p95 / p99，ms | DPR 2 绘制 p95，ms |
| --- | ---: | ---: |
| 1 | 3.197 / 7.804 | 3.480 |
| 2 | 3.158 / 4.618 | 3.545 |
| 3 | 4.796 / 8.708 | 3.921 |
| 4 | 3.245 / 4.183 | 3.274 |
| 5 | 4.748 / 5.796 | 3.588 |

追加合并滚动 p95 3.768 / p99 6.363 ms，绘制 p95 3.569 ms，第三轮滚动 p99 8.708 ms 超预算。[追加原始数据](data/visible-2026-12-15/listbox-native-repeat.json)

## 剩余验收项

| 范围 | 最新实测或状态 | 目标或剩余工作 |
| --- | --- | --- |
| Table 原生滚动长尾 | 合并 p95 6.353 / p99 8.919 ms，第三轮 7.431 / 9.801 ms | ≤ 6.5 / 8.33 ms |
| ScrollShadow 混合原生滚动 | 合并 p95 6.287 / p99 9.417 ms，第一轮 7.508 / 12.408 ms | ≤ 6.5 / 8.33 ms |
| Listbox 追加滚动稳定性 | 合并 3.768 / 6.363 ms，第三轮 p99 8.708 ms | ≤ 6.5 / 8.33 ms |
| Accordion、Tabs 实际切换与事件处理 | 各 12 次，p95 / p99 分别 17.224 / 17.224 ms、17.655 / 17.655 ms | ≤ 6.5 / 8.33 ms，样本需补足 |
| Table 原生整窗 DPR 2 绘制 | 合并 p95 6.396 ms | ≤ 3.2 ms 的预算对照 |
| Tree 原生整窗 DPR 2 绘制稳定性 | 合并 p95 3.142 ms，第二轮 3.383 ms | ≤ 3.2 ms 的预算对照 |
| FlowLayout 原生整窗 DPR 2 绘制 | 合并 p95 5.310 ms | ≤ 3.2 ms 的预算对照 |
| Listbox 原生整窗 DPR 2 绘制 | 主复测 3.666 ms，追加 500 次 3.569 ms | ≤ 3.2 ms 的预算对照 |
| ScrollShadow 80 Text 夹具构建与首次显示 | p95 18.292 / 20.855 ms | ≤ 10 / 16.7 ms |
| Listbox 3,000 项构建 | p50 782.207 → 1033.193 ms，耗时增加 32.1% | 可见区收益之外仍有构建回退 |
| Listbox 纯数据行池 | 当前完成可见区与分组承载，仍创建 3,000 个真实项 | 纯数据分配池待实现 |
| FlowLayout 1,000 项启动 | 构建 p95 3557.590 ms，首次显示 p95 668.716 ms | 首次可用初期 300–800 ms，后续 100–200 ms |
| 120 / 240 Hz 实际呈现与跨平台 | 本机约 60 Hz，Windows 与 offscreen CPU 验证 | 高刷设备、macOS 和 Linux 待验证 |

ScrollShadow 空容器公开构造 p95 1.169 ms，80 Text 夹具包含真实文本子件。独立 profile 中阴影同步与边缘绘制约 0.21 ms/步，子件绘制和 Qt 事件处理占主要耗时。[剖析日志](data/visible-2026-12-15/scroll-profile.log)

Table 和 Tree 局部更新分别为 2.009 / 1.712 ms，Listbox 为 1.140 ms，FlowLayout 为 27.555 ms，ScrollShadow 混合页面为 24.733 ms。这些局部更新每场景只有一个样本，稳定 p95 待验证。[离屏批量数据](data/visible-2026-12-15/mass-after.json)

Accordion 和有效五标签 Tabs 的实际切换计时包含本轮 Qt 事件处理，各 12 次。p95 / p99 分别为 17.224 / 17.224 ms 与 17.655 / 17.655 ms，超过 120 Hz CPU 预算。对应的同步操作只计方法返回。UpdateRequest 间隔 p95 分别 17.485 ms、18.540 ms，记录采样平台上的更新节奏，高刷呈现待硬件验证。[单组件数据](data/visible-2026-12-15/single-after.json)

## 资源和实现选择

生产改动采用 Python / PySide6。FlowLayout 源位图引用预算逐项路径 16 MiB、合并路径 128 MiB，启用时提高进程全局 QPixmapCache.cacheLimit 至少到对应值。应用层引用与 Qt 缓存同时存在，内存受共享数据及其他缓存项影响。已有快照的 drawSource() 路径会绘制当前 QWidget 源，当前实现仍有首次快照和失效后的成本。

隐藏或离开视口的 Input 标签与 Image 加载状态直接完成，可见标签保留 200 ms 过渡，可见 Image 保留 300 ms 淡入。空 Skeleton 减少效果和动画。Pagination 按含多个按钮的复合控件 10 ms 构建预算记录。

Tabs 旧夹具向只解析 str / tuple / dict 的入口传入 TabItem，得到空 Tabs。本轮改为五个有效字典项并补测两侧基线。修正后的数据用于五标签表，旧空夹具数据保留原文件。

按用户最新要求，ScrollShadow 混合页面长尾及整窗 3.2 ms 的低收益反复试验已停止。已完成的有效改动、回归与事实记录收尾，性能未达标项如实保留。整体位图、backing-store 平移、分组效果、逐项绘制缓存、去除表格防护及局部底色填充等实验已移到本机仓库外归档，实验收益或像素结果未达到采用条件。

## 复现命令

在仓库根目录逐行执行。归档 .py.txt 可由 Python 直接执行，性能采样顺序运行。

```powershell
$env:QT_QPA_PLATFORM='offscreen'
uv run --no-sync python -B -m pytest tests/components/test_table.py tests/components/test_table_virtual.py tests/components/test_tree_virtual.py tests/components/test_listbox.py tests/components/test_listbox_batch.py tests/components/test_listbox_virtual.py tests/components/test_flow_layout.py tests/components/test_flow_layout_demo.py tests/shared/test_label_layout_cache.py -q -p no:cacheprovider --tb=short
$env:QT_QPA_PLATFORM='windows'
uv run --no-sync python -B -m pytest tests/components/test_table_virtual.py tests/components/test_tree_virtual.py tests/components/test_listbox.py tests/components/test_listbox_batch.py tests/components/test_listbox_virtual.py -q -p no:cacheprovider --tb=short
uv run --no-sync python -B docs/performance/data/visible-2026-12-15/native.py.txt D:/Code/HeroSideUI "$env:TEMP/hsui-visible-native-recheck.json"
uv run --no-sync python -B docs/performance/data/visible-2026-12-15/table-native-theme-final.py.txt D:/Code/HeroSideUI "$env:TEMP/hsui-table-native-recheck.json"
uv run --no-sync python -B docs/performance/data/visible-2026-12-15/listbox-native-repeat.py.txt D:/Code/HeroSideUI "$env:TEMP/hsui-listbox-native-recheck.json"
uv run --no-sync python -B docs/performance/data/visible-2026-12-15/empty-scrollshadow.py.txt D:/Code/HeroSideUI "$env:TEMP/hsui-empty-scrollshadow-recheck.json"
$env:QT_QPA_PLATFORM='offscreen'
uv run --no-sync python -B benchmarks/run.py --suite mass --filter listbox --repeat 3 --scroll-steps 400 --output "$env:TEMP/hsui-listbox-mass-recheck.json"
```

## 文件指纹与历史数据

### Table 桌面预览数量

`--case Table --count 1000` 走组件网格入口，创建 1,000 张独立 Table。单组件夹具每张 48 行、6 列，共 288,000 个数据单元格。构建完成后才显示窗口。预览入口已增加构建开始提示和数量含义说明。

单张表格的 1,000 行可见区使用以下命令。本轮 Windows 入口验证的夹具构建为 111 ms，窗口显示及滚动到第 1,000 行通过。单组件 `Table --count 1` 的 48 行夹具构建为 324 ms，显示和末行滚动通过。这两项各为一次入口验证。

```powershell
uv run --no-sync .\benchmarks\preview.py --case table-virtual --count 1000
uv run --no-sync .\benchmarks\preview.py --case Table --count 1
```

manifest.json 保存改前提交、改后实现与测试 SHA-256、各归档文件和两份可见区文档指纹、原始数据来源及回归执行时点。正式基线、最终数据和回归日志随提交保留。临时探针、失败方案和重复采样已移到本机临时目录 HeroSideUI-visible-unsubmitted-2026-12-15。旧装配文档经内容核对只有格式差异，备份后恢复为上一提交的格式。[数据清单](data/visible-2026-12-15/manifest.json)
