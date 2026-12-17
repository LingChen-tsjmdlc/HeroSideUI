# 第四批内容和原生路径验收记录

## 2026 年 12 月 17 日七项专项补验

按用户要求，七项实现缺口对应的当前路径已补测两轮离屏和一轮 Windows 原生。Icon 的现有依赖已提供共享栅格，专项双实例复用检查通过。Icon、Image 本轮专项性能通过。AvatarGroup 12 成员构建、部分 Carousel 中间帧和接管、ColorPicker 专业面板固定轴更新、CodeEditor 编辑高亮、Markdown 后续首屏目标与单块更新仍有超标。各场景原始样本、正确性和实现边界见[七项专项验收](content_acceptance.md)。本节专项夹具与下方早期组件整体夹具各有独立计时范围。

## 2026 年 12 月 17 日追加收尾状态

按用户要求收尾收益不足的优化。最终源代码保留色板共享绘制、批量棋盘格、ScreenColorPicker 一次预览和 CodeBlock 缓存，CodeEditor 焦点缓存、菜单专项及颜色渐变缓存已撤回。最新七项中，CodeBlock 首次显示通过，其他六项未通过。历史表格及来源清单继续保留原归档边界，收尾后的源码以 `followup/execution.json` 中的逐文件哈希为准。[追加性能](content-2026-12-17/followup/summary.json)

收尾三轮测量期间逐文件哈希保持一致。改前保留三轮交错运行的数据，收尾后是相同机器和夹具下的三轮独立运行，桌面负载未隔离。先前一轮与回归和源码修改同时进行的结果属于受干扰数据，已排除在追加摘要之外。中途的回归因撤回实验而主动结束，结果只作为历史运行记录。最终回归与性能串行执行，完整结果在下方补录。

收尾后 80 项像素摘要全部相同。缓存保存 Qt 真实控件、选择、键盘及辅助功能入口，分数 DPR 与自定义样式走原生绘制。CodeBlock 全局文字缓存最多三张，每张最多 4,194,304 物理像素。ColorPalette 共享底图使用 Qt 有界缓存，颜色、主题、几何、隐藏与样式变化使其失效。独立控件绘制继续完成原生色块。[像素记录](content-2026-12-17/followup/pixel-comparison.json)

### 收尾验证

相关回归完成 283 项通过、2 项跳过，耗时 383.88 秒，Windows 原生补测 12 项通过、126 项未选中，耗时 11.29 秒。两轮各有一次组件自动初始化提示。测试和全部追加性能测量期间生产、测试与基准源码哈希保持一致。原有媒体、跨平台及高刷设备验收缺口继续保留。[完整日志及 XML](content-2026-12-17/followup/regression.log) · [Windows 补测](content-2026-12-17/followup/regression-windows.log) · [执行边界](content-2026-12-17/followup/execution.json)

临时探针、候选缓存和截图 PNG 保存在系统 TEMP。仓库保留正式回归、两个可重复基准入口、逐轮 JSON、日志、XML 与像素摘要。收尾阶段的代码钩子全部通过，后续文档和证据钩子记录在追加目录中。[撤回实验](content-2026-12-17/followup/rejected-experiments.json)

## 13 时 08 分归档的历史交付和判定

本批 17 个公开组件的实现、前后数据、回归记录和待提交检查已整理。构建 p50 有 14 项下降、3 项增加。原定预算的全量通过尚未成立，完整文档首屏分批、词法后缀收敛、部分图像共享和原生专项仍有缺口。当前记录对应本次工作区，提交由用户执行。[逐组件变化](content_changes.md)

| 验收项 | 最终结果 | 判定 |
| --- | --- | --- |
| 轻量构建 p95 ≤2 ms，常见复合 ≤10 ms | 常规预算适用 14 项，其中 13 项通过，ScreenColorPicker 2.860 ms | 常规全量未通过，媒体及托盘另测 |
| 闭合色彩触发器 2 ms 参考 | ColorPicker 2.027 ms，ColorPalette 2.531 ms | 此参考未通过，完整复合预算通过 |
| DPR 2 整体绘制 p95 ≤3.2 ms | 16 个可绘制组件中 11 个通过 | 五项超标 |
| 已构建宿主首次显示 p95 ≤16.7 ms | 16 个可绘制组件中 15 个通过，CodeBlock 22.860 ms | 全量未通过 |
| 弹层首开 p95 ≤100 ms、重开 ≤50 ms | 主入口五项及 ColorPicker 四种模式最终一轮通过 | 历史超标轮次保留，长期稳定性尚待验证 |
| Lab 同精度唯一切片 3–6 ms 首轮目标 | p95 4.703 ms | 首轮目标通过 |
| CodeEditor 连续滚动 120 Hz CPU 预算 | 1,000 次，p95/p99 2.294/3.461 ms | 此夹具通过 |
| 文档连续编辑及主题 120 Hz CPU 预算 | 编辑器末行 10.338 ms，Markdown 单块 29.340 ms、主题 8.732 ms | 这些路径超标 |
| 真实原生视频帧 CPU 绘制 | 1280×720 帧到 640×360 表面，DPR 2 p95 0.348 ms | 此绘制路径通过 |
| 真实媒体解码、PiP 和完整控件验收 | 当前和原始基线各 15 项失败，Windows 补测 12 项失败 | 全量未通过 |
| 实时桌面原生采样 120 Hz CPU 预算 | p95/p99 19.160/19.467 ms | 超标 |
| 120/240 Hz 真实呈现 | 当前显示器 59.951 Hz | 按用户要求停在设备边界 |
| macOS/Linux 原生路径 | 本次 Windows 工作区 | 尚待实机验收 |

### 五项 DPR 2 超标

| 组件 | 改前 p95 ms | 最终 p95 ms | 原预算 ms |
| --- | ---: | ---: | ---: |
| ColorPicker | 6.699 | 6.509 | 3.2 |
| ColorPalette | 10.581 | 12.806 | 3.2 |
| CodeBlock | 4.818 | 4.989 | 3.2 |
| CodeEditor | 4.022 | 4.041 | 3.2 |
| MenuBar | 6.502 | 4.414 | 3.2 |

绘制计完整组件/实际弹层。ColorPicker 包含专业编辑器，ColorPalette 包含完整色板，CodeBlock 包含 Qt 富文本。Qt QWidget 分发、原生文字排版、棋盘格、路径填充及大量色块绘制均进入成本。正式判定使用独立计时样本，临时剖析输出已在提交准备时清理。[正式绘制样本](content-2026-12-17/components-after.json)

## 基线、环境和计时边界

基线提交 `7c3fe7194102f4af32d22fcba12e3d88139c6de7` 通过 `git archive` 解压到系统 TEMP。`HSUI_SOURCE_ROOT` 切换生产代码来源，保持本批同一测量脚本、夹具和指标。基线、当前版本及本任务回归串行运行。用户桌面负载未隔离或量化，百分比中的源码贡献尚未独立量化。

| 环境 | 实际记录 |
| --- | --- |
| Windows | 10.0.26200，平台标识 Windows-10-10.0.26200-SP0 |
| Python / Qt | 3.11.15 / 6.12.0 |
| CPU / 内存 | Intel64 Family 6 Model 198 Stepping 2，20 个逻辑处理器，63.43 GiB |
| 主组件和内容专项 | offscreen，Sans Serif 9 pt，96 DPI，宿主 880×600 |
| 原生桌面专项 | windows，Microsoft YaHei UI 9 pt，两屏 |
| 主原生显示器 | HP P27q G4 (2)，2560×1440，DPR 1，59.951 Hz，96 DPI |
| DPR 2 绘制 | 将组件按双倍物理像素绘制到 QPixmap，CPU 计时 |

主入口每组件 30 次独立热构建，预热一次并剔除，首开和重开各 30 次，主题和整体绘制各 60 次。内容专项除滚动 1,000 次和长文首次创建 1 次以外，每项 30 次。p50 使用中位数，p95/p99 使用最近秩，从原始样本计算。初始长文单次结果尚缺首屏 p95 验收。

`first_show` 从已构建宿主 `show()` 到 Qt 事件处理完成。媒体 VideoPlayer 设置首开从实际打开动作至内容准备完成，重开指标包含关闭。原生视频帧专项测注入真实 QVideoFrame 后的原生绘制，真实解码和设备呈现分别验收。

归档时保存 45 个生产、测试及基准源码 SHA256。这个快照用于复查最终工作区，测量执行当时的逐文件快照尚缺。原始性能文件保留样本与环境，镜像只规范 UTF-8 BOM、换行、行尾空白和额外末尾空行，来源与镜像哈希均记录。[来源清单](content-2026-12-17/provenance.json)

## 回归记录

各次运行的测试集合存在重叠，结果逐行记录。早期失败和中断保留，修正后复测见后续运行。

| 运行 | 实际结果 | 日志 |
| --- | --- | --- |
| 最终新增缓存、长 Python 编辑及 Markdown 顺序 | 42 通过，1 警告，27.79 秒 | `regression-caches-final.log` |
| 最终 Windows 原生色板、取色及新增缓存 | 108 通过，1 警告，122.51 秒 | `regression-native-final.log` 和 XML |
| 最终 Input、NumberInput、SmoothScroll、Markdown 及缓存 | 157 通过，1 警告，125.35 秒 | `regression-fields-scroll-markdown.log` 和 XML |
| 图标、图片、头像及 DPI | 188 通过，2 跳过，1 警告，101.55 秒 | `regression-images.log` |
| 缓存、Markdown 和色板 | 111 通过，1 警告，104.38 秒 | `regression-markdown-palette.log` |
| 颜色、缓存及字体契约 | 166 通过，1 失败，2 跳过，217.12 秒 | `regression-colors-font.log` 和 XML |
| 较早扩大原生组件回归 | 410 通过，1 失败，14 跳过，429.15 秒 | `regression-native-earlier.log` |
| 原生过渡相关专项 | 55 通过，4 警告，30.35 秒 | `regression-transitions.log` |
| 较早扩大回归 | 185 通过，3 失败 | `regression-earlier-failures.log` |
| 原始基线媒体回归 | 36 通过，15 失败，106.19 秒 | `regression-media-before.log` |
| 当前媒体回归 | 36 通过，15 失败，104.32 秒 | `regression-media-after.log` |
| Windows 媒体补测 | 39 通过，12 失败，87.12 秒 | `regression-media-windows.log` |
| 最终源码、文档及证据提交钩子 | 全项通过 | `precommit-final.log` |

较早原生回归失败来自 Markdown 像素测试的几何条件不一致，修正测试条件后最终原生 108 项通过。较早颜色编辑器字体契约失败已补登记、延后首次字体重排并通过对应复测。最后颜色/字体运行的失败为 Table 缺少 FontProvider 登记，原始批次基线已有对应证据。

当前架构仍包含 ContextMenu/Listbox 跨组件导入 Text 私有 `_elided`，以及 `_shared/selection/trigger_paint.py` 的运行时组件依赖。相关原始基线失败记录沿用前一批。[原始基线架构记录](shared-2026-12-16/baseline-architecture.log)

媒体当前与原始基线的失败测试名称集合一致，共 15 项。Windows 补测仍有真实解码、播放速度、自然结束、PiP、提示和控件适配失败，完整媒体 UI 验收仍有缺口。独立 PySide6 QMediaPlayer 播放 4 秒 WAV，在 Loading/Playing 和可 seek 状态后转为 InvalidMedia，报告 `ResourceError` / `Unable to play.`，最终 playbackRate 为 1.0。此探针仅创建 Qt 对象。媒体后端问题已复现，全部 UI 失败的归因尚待逐项完成。[独立 Qt 探针](content-2026-12-17/media-backend-probe.log)

### 新增确定性覆盖

- 异步图源快速替换只交付当前结果，文件和 QImage 变更使缓存失效，回调中切源保持新的请求。
- Markdown 未变块身份、排序删除、脚注引用、自定义回调新鲜节点及主题像素对照。
- 原生 CodeLabel 几何在字体、样式、祖先动态属性和设备度量变化时失效。
- CodeEditor 非 BMP UTF16 格式、语言切换、跨行字符串、长 Python 局部编辑及可见行号。
- 颜色面板闭合属性、重复物化、失败重试、字体变化、专业模式、全轴采样与真实背景混合。
- 实际 QVideoFrame 裁切、表面尺寸变化、无效帧清理和默认设置可替换内容。
- SmoothScroll 无阶段像素输入累积和原生触控板接管。

## 像素与未采纳实验

| 对照 | 数量 | 结果 |
| --- | ---: | --- |
| 原始基线与最终组件截图 | 80 | 全部相同 |
| 色域全部轴、最小/中间/最大通道值 | 27 | 全部相同 |
| 模糊及启动背光摘要 | 2 | 全部相同 |
| 原生视频帧摘要 | 1 | 相同 |

截图包含 15 个组件的明暗主题/DPR 1/2 对照以及有限 Carousel 中间帧，最终摘要逐对保留。色板另测 DPR 1/1.25/1.5/2、明暗主题、透明和实际深色背景。PNG 和临时源码留在系统 TEMP，仓库保存摘要和原始样本。[像素对照](content-2026-12-17/pixel-comparison.json)

CodeBlock/CodeEditor 外壳位图和颜色块位图候选在边缘抗锯齿或真实背景混合中出现像素差异，最终撤回候选，保留原生绘制。CodeLabel 的临时实验读取 Qt 内部动态属性值导致访问违例，已移除该读取，固定探针正常创建，后续最终缓存与原生回归通过。失败探针日志及中断回归留存，日志只记录崩溃前输出。[失败探针](content-2026-12-17/experiment-label-failed.log) · [修正探针](content-2026-12-17/experiment-label-fixed.log) · [中断记录](content-2026-12-17/experiment-interrupted-regression.log)

## 待提交内容和复现

交付包含生产改动、三个可复用基准脚本、新增回归、三份文档和必要证据。临时探针、截图、基线源码副本和一次性分析脚本均在系统 TEMP。现有 `_probe.py` 及测试夹具继续作为仓库测试依赖。最终全文件提交钩子另归档 `precommit-final.log`，最终源码和证据检查另存 `delivery-check.json`。

13 时 08 分归档的历史交付检查通过，核对 45 个源码哈希、38 份来源与镜像哈希、六份主数据统计、18 个 JSON 和 58 个本地文档链接。提交准备时清理了临时剖析输出和重复提交钩子日志，该层现保留 40 个文件、36 份来源与镜像记录，后续收尾和专项验收分别保存在子目录。证据文件全部低于 500 KiB，目录保存 JSON、日志与回归 XML。[历史交付及清理记录](content-2026-12-17/delivery-check.json)

以下命令从仓库根目录逐行运行，性能测量串行执行。

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
uv run --no-sync python -B benchmarks/content_native.py --repeats 30 --output "$env:TEMP/hsui-content-components.json"
uv run --no-sync python -B benchmarks/content_paths.py --repeats 30 --filter planes,documents,resources,native_frame,picker_modes,snapshots --output "$env:TEMP/hsui-content-paths.json"
uv run --no-sync pytest tests/components/test_content_native_caches.py tests/test_markdown.py tests/components/test_input.py tests/components/test_number_input.py tests/core/test_smooth_scroll.py -q
$env:QT_QPA_PLATFORM = 'windows'
$env:HERO_TEST_DESKTOP = '1'
uv run --no-sync python -B benchmarks/content_paths.py --repeats 30 --filter desktop --output "$env:TEMP/hsui-content-desktop.json"
uv run --no-sync pytest tests/components/test_content_native_caches.py tests/components/test_color_palette.py tests/components/test_screen_color_picker.py -q
uv run --no-sync pytest tests/components/test_media_controls.py tests/components/test_audio_player.py tests/components/test_video_player.py -q
Remove-Item Env:HERO_TEST_DESKTOP -ErrorAction SilentlyContinue
$changedFiles = @((git diff --name-only --diff-filter=ACMR), (git ls-files --others --exclude-standard)) | ForEach-Object { $_ } | Sort-Object -Unique
uv run --no-sync pre-commit run --files $changedFiles
git diff --check
```

改前复现先用 `git archive` 建立上述基线副本，设置 `$env:HSUI_SOURCE_ROOT` 为副本绝对路径，再运行同一个本批基准脚本。结束后移除该环境变量。完整媒体复现会保留当前环境下的失败结果。

## 实现和设备缺口

Python 已实现安全词法前缀复用，变化接近文档开头时继续扫描后面文本，状态收敛后复用后缀尚未实现。Markdown 复用默认未变块和普通文字主题，复杂块、自定义回调及初始完整文档同步装配继续保留。完整长文首屏分批物化、后台颜色切片调度、所有尺寸和方向的共享图像结果、Carousel 连续快照复用仍有缺口。

真实媒体解码、画中画、窗口首帧与交接、原生菜单点击响应、跨平台多屏权限还需对应环境验收。当前高刷实机验收依照用户要求停止。现有软件预算差距和未实现项继续记录在本批交付范围中。
