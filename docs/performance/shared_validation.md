# 共享样式与动画最终验收记录

## 2026 年 12 月 16 日交付状态

本批代码和证据覆盖 47 个公开组件。原先五项构建已通过，完整验收仍有 CardHeader 构建、ShortcutEditor 绘制、共享动画高负载和若干专项实现缺口。用户自行提交。真实 120/240 Hz 呈现按用户要求停在设备边界。四项工作、全部 ms 与百分比见 [性能变化](shared_changes.md)。

## 环境与源码

Windows 11，系统版本 10.0.26200，Python 3.11.15，Qt 6.12.0，原生 windows QPA，20 个逻辑 CPU，内存 63.43 GiB。物理显示器 HP P27q G4，2560×1440，原生 DPR 1，59.951 Hz，字体 Microsoft YaHei UI。DPR 2 的绘制缓冲及部分原生 DPI 测试单独设置。

原始组件基线为 `1a975d1a5d3d0bf1322057124015c6772cac8913`，通过 git archive 建立临时副本。可见主题基线为补完前工作区快照，来源见 `visible-theme-provenance.json`。最终组件第 10/11 轮和主题第 16/17/18 轮使用同一最终源码，91 个生产、测试和基准文件 SHA256 见 `completion-final-measurement-source.json`。共享动画第 3 轮完成后共享动画层保持同一源码，消费者热点后续改动进入最终组件测试。

用户告知运行游戏，外部负载未隔离或量化。最终性能任务与本任务回归、提交钩子串行。保留全部实际墙钟样本及早期不利结果。

## 最终性能判定

| 指标 | 结果 | 判定 |
| --- | --- | --- |
| 轻量构建 p95 ≤2 ms、复合 ≤10 ms | 46/47 通过，CardHeader 2.231 ms | 全量未通过 |
| 原先五项构建 | Textarea 9.566，ShortcutEditor 9.926，Carousel 8.840，Dialog 9.314，Progress 1.700 ms | 五项通过 |
| DPR 2 稳定态整体绘制 p95 ≤3.2 ms | 45/46 通过，ShortcutEditor 3.830 ms | 全量未通过 |
| 可见主题 p95 ≤100 ms | 300/1,000 项合并 91.539/88.125 ms | 合并通过，300 项一轮 103.427 ms |
| 首次打开 p95 ≤100 ms | 六个有打开动作的夹具均通过，Dialog 84.192 ms | 此六项通过，重开未独立测量 |
| 1,000 循环 CPU 波次 p95 ≤3.2 ms | 3.592 ms | 未通过 |
| 120 Hz 自然调度 | 1,000 循环 p95/p99 16.598/17.626 ms，1,000 Tween 18.156/18.379 ms | 未通过软件节奏 |
| 原生宿主首次显示 | 47 项 p95 均 >16.7 ms | 含原生创建，离屏目标的最终对应验证待补 |
| 120/240 Hz 真实呈现 | 当前 59.951 Hz 屏幕 | 需要高刷设备，按用户要求停止 |

实际软件节奏的不足继续保留在未通过项中。原生单次句柄同时接受共享 8 ms 校准与 Qt 原生调度，有额外成本。动画组由原生组时间驱动。现有证据未证明剩余成本已到绝对极限。

构建每组件两轮共 48 个样本，同步主题及绘制各 96 个样本。主题混合页每档三轮共 144 次。循环每档三轮，合并 3,000 个手动 CPU 波次，自然回调每轮 3 秒。最近秩从未舍入样本计算，详见 `completion-summary.json`。

## 回归记录

以下为已完成的运行，测试集合存在重叠，各行分别记录。

| 运行 | 实际结果 | 原始日志 |
| --- | --- | --- |
| 扩大组件、核心和共享回归 | 3,233 通过，2 失败，32 警告，1710.73 秒 | `completion-regression-final.log` |
| Text 菜单原生退出隔离复测 | active/cached 共 2 通过，4.97 秒 | `completion-text-shutdown-final.log` |
| 最终共享动画及 Carousel/Skeleton/Spinner/Progress/Card/Alert | 487 通过，6 警告，128.88 秒 | `completion-animation-controls-final.log` |
| 最终 DateInput/TimeInput/Toast、共享样式与可见主题 | 311 通过，3 警告，89.91 秒 | `completion-last-hotspots.log` |
| Toast 与 Card 针对性回归 | 193 通过，2 警告，104.95 秒 | `completion-toast-card-final.log` |
| 最终架构与字体契约 | 39 通过，3 失败，1 警告，38.58 秒 | `completion-architecture-final.log` |
| 提交钩子 | 修正测试辅助函数 Returns 文档及归档日志空白后，最终全项通过 | `completion-precommit-final.log` |

扩大回归的两项失败包括 Table FontProvider 契约和 Text 缓存菜单子进程 30 秒退出超时。菜单 active/cached 隔离原生复测全部通过，失败日志保留。扩大回归全量绿色尚未成立。

三项架构失败均在原始基线复现，见 `baseline-architecture.log`。

- Table 自身绘制时设置字体，缺少对应 FontProvider 登记。
- ContextMenu/Listbox 跨组件导入 Text 私有 `_elided`。
- `_shared/selection/trigger_paint.py` 运行时依赖组件层。

提交钩子首轮发现新增 Toast 测试辅助函数缺少 Returns 文档，修正后单项原生复测通过。日志镜像按钩子清理尾部空白和额外末尾空行，系统 TEMP 原始日志保留并记录哈希。首轮钩子输出为 `completion-precommit-first.log`。

Qt 弃用 API、初始化提示及断开信号警告保留在运行日志。先前 Tree 像素对照受原生鼠标悬停影响，统一悬停和焦点后专项通过，旧失败和基线复现仍保留。

### 新增回归覆盖

- 样式实际值与 resolveMask 等值跳过，字体/调色板外部修改恢复。
- 可见主题先完成、视口外分批、滚动补齐、快速主题切换和回调中切换。
- 单次动画暂停、恢复、定位、反向、原生组、取消、重入替换、回调销毁及完成清理。
- 共享循环同宿主合并、隐藏停止、宿主销毁及零时长。
- Date 分段相同视觉配置跳过，外部段 QSS 修改后恢复。
- Carousel 计数器随真实字体变更失效，重复控制状态保持播放图标。
- Toast 内容合并、共同布局宽度、等值目标、连续队列及透明度缓存布局。
- Card 换行与尺寸变化，ScrollShadow 内容背景保留，字段与 Chip 快捷主题路径像素一致。

## 最终像素验证

| 对照 | 数量 | 结果 | 证据 |
| --- | ---: | --- | --- |
| 补完前快照与最终稳定态 | 46 个可绘制组件 × 明暗 × DPR 1/2，共 184 | 184/184 像素完全相同 | `completion-pixels-final.json` |
| Toast 原生透明度 0/0.4/1 × 明暗 × 原生 DPR 1/2 | 12 | 12/12 像素完全相同 | `completion-toast-pixels-native1.json`、`completion-toast-pixels-native2.json` |
| 第一阶段原始基线与阶段版本稳定态 | 184 | 184/184 相同 | `pixel-comparison.json` |
| Switch/Slider/Progress 局部与完整更新中间帧 | 54 | 54/54 相同 | `region-comparison.json` |

最终 184 对照使用补完前快照 `hsui-final-before-adv8fxyq`，原始 184 对照使用初始提交基线，两个比较分别保留。TimeInput 固定为 2026-12-16 09:30，循环相位固定 0，有限动画推进终态，宿主透明鼠标事件。

ToastProvider/ToastRegion 的卡片为宿主子控件，最终捕获整个真实宿主。Popover FadeScale 有未挂到 QObject 子树的句柄，最终显式结束。前期 182/184 及合成 DPR 2 Toast 差异源于捕获边界和动画状态控制，修正控制后重新对照，旧结果保留。稳定态和有限中间帧的像素一致性覆盖本次验证场景，完整交互动画外观仍依赖各组件回归。

原始 PNG、临时分析脚本和源码副本留在系统 TEMP。本仓库保存结果摘要、哈希、有效回归测试和实测原始样本。

## 复现命令

以下命令从仓库根目录逐行运行。性能命令串行执行。外部负载和高刷显示环境随运行记录。

```powershell
$env:QT_QPA_PLATFORM = 'windows'
uv run --no-sync python -B benchmarks/shared.py --components-only --repeat 24 --output "$env:TEMP/hsui-shared-components.json"
uv run --no-sync python -B benchmarks/shared.py --theme-only --repeat 48 --output "$env:TEMP/hsui-shared-theme.json"
uv run --no-sync python -B benchmarks/shared.py --clock-only --output "$env:TEMP/hsui-shared-clock.json"
uv run --no-sync pytest tests/animation -q
uv run --no-sync pytest tests/core/test_shared_style.py tests/core/test_visible_theme.py -q
uv run --no-sync pytest tests/components/test_text_context_menu_shutdown.py -q
uv run --no-sync pytest tests/components/test_toast.py tests/components/test_card.py tests/components/test_carousel_configuration.py -q
$changedFiles = @((git diff --name-only --diff-filter=ACMR), (git ls-files --others --exclude-standard)) | ForEach-Object { $_ } | Sort-Object -Unique
uv run --no-sync pre-commit run --files $changedFiles
git diff --check
```

## 历史、未完成实现与交付文件

提交目录保留最终验收和必要基线，共 35 个证据文件。首次阶段、前期复测、分析输出和重复日志共 218 个文件归档到系统 TEMP，归档清单和哈希见 `completion-final-provenance.json`。前期通过结论对应当时源码，最终验收采用第 10/11 轮组件、第 16/17/18 轮主题和第 3 轮共享动画数据。历史报告的通过结论已在本次文档中更新。

完整通用文字几何缓存、全部编辑段最小化刷新、所有容器槽区差量重排，以及 SplitView/Carousel 完整输入合并、部分弹层稳定几何和 Toast 完整队列差量处理仍有实现缺口。逐项说明见性能变化中的 16 个动画组件表。

文档交付包含 `shared_changes.md`、本文件、`optimization_plan.md` 和本批证据目录。最终源码与证据哈希另存 `completion-final-provenance.json`。已有回归使用的 `_probe.py` 是测试依赖，保留在原位置。用户负责最后提交。
