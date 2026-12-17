# 七项内容专项验收

## 2026 年 12 月 17 日测量结果

本轮验收 AvatarGroup 成员更新、Icon 多尺寸与 DPR、Image 缩放与方向、Carousel 连续过渡、ColorPicker 色域切片、CodeEditor 局部编辑和 Markdown 复杂块首屏。使用当前工作区代码，两轮 offscreen 与一轮 Windows 原生串行运行。正式测量开始于北京时间 16 时 26 分，结束于 16 时 40 分。桌面负载未隔离或量化，结果限定在本机和下述夹具。[执行清单](content-2026-12-17/acceptance/execution.json)

两轮离屏的单次路径合并 60 个样本，连续路径合并 2,000 个样本。Windows 单次路径 30 个样本，连续路径 1,000 个样本。每条路径先预热一次，p95/p99 使用最近秩。连续操作使用正常组件入口和 Qt 自然事件处理，DPR 2 完整绘制独立计时。原有预算继续使用，120 Hz CPU 为 p95 ≤6.5 ms、p99 ≤8.33 ms，DPR 2 绘制 p95 ≤3.2 ms。[完整统计](content-2026-12-17/acceptance/summary.json)

| 专项 | 两轮离屏结果 | Windows 原生结果 | 判定 |
| --- | --- | --- | --- |
| AvatarGroup 单成员颜色更新 | p95/p99 1.161/1.821 ms | 1.039/1.940 ms | 更新通过，12 成员整体构建仍超标 |
| Icon 多尺寸、DPR 与状态切换 | 连续状态更新 p95/p99 0.757/1.437 ms，32 档绘制全部通过 | 0.832/1.215 ms，32 档绘制全部通过 | 本轮专项通过 |
| Image 多尺寸、旋转图源、object-fit 与 DPR | 图源更新 p95/p99 1.001/1.654 ms，180 档绘制全部通过 | 0.640/0.969 ms，180 档绘制全部通过 | 本轮专项通过 |
| Carousel 连续切页与反向接管 | 五种效果连续帧均通过 120 Hz，部分 DPR 2 绘制与打断调整尺寸超标 | 五种效果连续帧均通过 120 Hz，部分 DPR 2 绘制与打断调整尺寸超标 | 全项未通过 |
| ColorPicker 切片与专业面板固定轴更新 | 专业面板 p95 11.710–12.966 ms | 10.547–14.125 ms | 全项未通过 |
| CodeEditor 首中末行修改与高亮 | p95 113.568/64.942/7.783 ms | 111.194/67.600/7.868 ms | 编辑路径未通过，滚动通过 |
| Markdown 复杂首屏与单块更新 | 首屏 p95 417.124/411.781 ms，单块更新 34.678 ms | 首屏 456.651/490.737 ms，单块更新 40.852 ms | 初期 800 ms 首屏通过，200 ms 首屏和单块更新未通过 |

各专项通过条件包含当前功能验证和表内性能边界。七项中的 Icon 与 Image 通过本轮专项，其他五项包含超标指标或原方案的实现缺口。真实高刷呈现仍在既定设备边界，当前屏幕约 59.951 Hz。[原始离屏第一轮](content-2026-12-17/acceptance/offscreen-1.json) · [第二轮](content-2026-12-17/acceptance/offscreen-2.json) · [Windows](content-2026-12-17/acceptance/windows-1.json)

## AvatarGroup

覆盖 3、8、12 成员，堆叠和网格各一档，最多显示 5 名及溢出计数。整体构建包含全部输入 Avatar 的创建。3 与 8 成员两平台通过 10 ms 构建预算。12 成员堆叠/网格离屏 p95 10.400/10.562 ms，Windows 10.159/10.331 ms。单成员颜色更新通过，其他成员身份、几何、像素、溢出控件及组尺寸检查通过。[专项统计](content-2026-12-17/acceptance/summary.json)

当前公开入口提供构造时的成员列表和成员访问器。组级动态成员增删、重排差量算法尚未实现。已测的单成员属性更新通过，这项实现缺口继续记录。[公开组件](../../hero_side_ui/components/avatar/avatar_group.py)

## Icon

覆盖 16、24、32、48 逻辑像素，明暗主题，以及 DPR 1、1.25、1.5、2，共 32 档。设备比通过受控子类模拟，并实际检查内部位图物理尺寸、DPR 与两个实例的 `cacheKey()`。同有效状态两个实例共享位图，尺寸、主题、颜色和来源变化后使对应状态失效。32 档绘制两平台全部通过 3.2 ms。[验收入口](../../benchmarks/content_acceptance.py) · [功能覆盖](../../tests/components/test_content_acceptance.py)

前文曾将完整图标栅格共享列为待实现项。本轮检查当前 pyside-iconify 依赖，发现其已有按图标版本、尺寸、DPR、有效色和变换参数共享的有界位图缓存，实际双实例共享检查通过。该能力已由当前依赖提供，可结束本专项优化。[组件适配](../../hero_side_ui/components/icon/icon.py)

## Image

覆盖同源 80×60、160×100、320×200 三尺寸，五种 object-fit，0/90/180/270 度预旋转 QPixmap，DPR 1、1.25、2，共 180 档绘制。全部通过 3.2 ms。图源及适配连续变化通过，尺寸更新离屏 p95/p99 0.809/1.245 ms，Windows 0.644/0.958 ms。[专项统计](content-2026-12-17/acceptance/summary.json)

新功能验证将非对称旋转图源的实际像素与新实例对照。带真实 EXIF Orientation=6 的 JPEG 验证当前 Image 与 Qt 原生 QPixmap 加载结果相同。此处保留当前 Qt 加载契约，EXIF 自动转向的功能要求尚未新增。完整共享缩放和方向结果缓存仍未实施，当前专项性能已经通过，可结束该项优化。[功能覆盖](../../tests/components/test_content_acceptance.py)

## Carousel

覆盖 slide、fade、spring、scale、blur，四个真实 Image 页面，连续前进和反向，在当前帧接管以及改变宿主尺寸。通过暂停动画并手动推进时间取得可重复中间状态，连续帧 CPU 包含公开切页动作、动画提交与自然事件处理。物理呈现间隔留待高刷设备验收。

| 场景 | 离屏 p95 ms | Windows p95 ms | 预算 ms |
| --- | ---: | ---: | ---: |
| slide 连续帧 | 1.759 | 2.077 | 6.5 |
| fade 连续帧 | 2.558 | 2.933 | 6.5 |
| spring 连续帧 | 2.294 | 1.755 | 6.5 |
| scale 连续帧 | 2.723 | 2.314 | 6.5 |
| blur 连续帧 | 5.039 | 5.064 | 6.5 |
| fade DPR 2 中间帧绘制 | 5.133 | 5.808 | 3.2 |
| scale DPR 2 中间帧绘制 | 5.325 | 5.246 | 3.2 |
| blur DPR 2 中间帧绘制 | 6.462 | 7.656 | 3.2 |
| slide 接管及调整尺寸 | 通过 | 7.091 | 6.5 |
| scale 接管及调整尺寸 | 通过 | 9.984 | 6.5 |
| blur 接管及调整尺寸 | 6.839 | 9.350 | 6.5 |

连续帧五种效果的 p99 两平台均通过 8.33 ms。slide 与 spring 的 DPR 2 中间帧绘制通过。所有效果最终落位检查通过。连续过渡间的完整快照复用仍未实现。[原始帧和接管样本](content-2026-12-17/acceptance/summary.json)

## ColorPicker

单独测 64×48 原精度 Lab 切片，三个固定轴各 30 次新切片。Lab L/a/b 离屏合并 p95 9.304/6.517/5.483 ms，Windows 10.939/7.373/5.241 ms。L/a 超过首轮 6 ms 目标。三个轴的平面固定轴变化包含自然重绘，离屏 p95 8.438/8.969/9.724 ms，Windows 7.453/6.505/6.311 ms。[切片样本](content-2026-12-17/acceptance/summary.json)

专业 Popover 打开后，通过真实 Slider 的 `set_value()` 更新 Lab 固定轴，计时包含颜色转换、其余字段同步和自然重绘。每次验证当前活动模型、滑块有效值与平面轴一致。Lab L/a/b 离屏 p95 12.602/11.710/12.966 ms，Windows 10.547/13.586/14.125 ms，均超标。缓存最多 12 张，快速轴变化、淘汰后重算及键盘信号验证通过。当前仍使用同步切片，后台版本调度尚未实施。[功能覆盖](../../tests/components/test_content_acceptance.py)

本轮结论更新了此前仅凭历史单轴 4.703 ms 判定可收尾的范围。完整三个轴与专业面板尚未通过。本轮负载未隔离，源码变化造成的贡献尚未独立量化。

## CodeEditor

使用含中文与非 BMP 字符的 1,000 行 Python。首、中、末行分别连续修改 1,000 次，通过真实 QTextCursor 选中行内文本。每次检查文档仍为 1,000 行，修改后完成防抖计时器对应的高亮动作与自然事件处理。正常入口另外有 150 ms 防抖等待，CPU 数值仅记录实际工作。

| 场景 | 离屏 p95/p99 ms | Windows p95/p99 ms | 判定 |
| --- | --- | --- | --- |
| 首行编辑与高亮 | 113.568/136.411 | 111.194/132.644 | 超标 |
| 中间行编辑与高亮 | 64.942/76.820 | 67.600/78.893 | 超标 |
| 末行编辑与高亮 | 7.783/9.180 | 7.868/10.143 | 超标 |
| 连续滚动 | 3.144/3.833 | 4.126/4.863 | 通过 |
| DPR 2 绘制 | p95 4.199 | p95 5.803 | 超过 3.2 ms |

各位置末次高亮、多行字符串开闭、插入删除及撤销与独立新实例完整高亮对照通过。当前安全前缀复用继续保留，状态收敛后复用词法后缀尚未实施。[专项统计](content-2026-12-17/acceptance/summary.json) · [功能覆盖](../../tests/components/test_content_acceptance.py)

第一版新增基准使用 `BlockUnderCursor`，该选择范围包含行分隔符，连续替换改变了文档结构。那次第一轮和中断第二轮数据已移至系统 TEMP，正式交付仅包含改用 `LineUnderCursor` 并逐次检查行数后的三轮。前文中的试运行首行、中间行、末行数据不用于本轮判定。

## Markdown

20 个章节包含标题、中文、非 BMP 字符、链接、代码、本地图片、表格、引用和列表。默认复杂块与自定义 CodeBlock 各独立构建 30 次。首屏从创建 Markdown 开始，到实际滚动宿主首轮布局、绘制及本地图片交付完成。图片解码使用热路径，原始块数另存。窗口为 640×440，离屏尺寸用于模拟首屏可用状态。

默认/自定义代码块首屏离屏 p95 417.124/411.781 ms，Windows 456.651/490.737 ms，通过初期 800 ms 门槛，超过后续 200 ms 目标。末尾单块变化离屏 p95/p99 34.678/51.972 ms，Windows 40.852/57.907 ms。所有原有默认块身份保留。滚动两平台通过，Windows 可见区 DPR 2 绘制 p95 4.747 ms 超标。[专项统计](content-2026-12-17/acceptance/summary.json)

功能覆盖验证复杂块同时加载、真实滚动到末尾、自定义代码块数量、主题更新后的原文保留。现有 Markdown 回归覆盖链接渲染、连续富文本结构及自定义入口。完整复杂块首屏分阶段物化尚未实施。

## 功能回归与交付边界

新增 17 个功能案例全部通过。扩大离屏回归完成 376 项通过、1 项失败，耗时 415.98 秒。失败为 ColorPicker 专业面板在 800 像素可用宽度、预留阴影时的两列断言，实测一列。该六档布局单独复测全部通过，耗时 3.67 秒。相关内容缓存与颜色选择两份测试联合复测 88 项通过，耗时 77.91 秒。失败与复测记录都保留，跨套件状态影响的原因尚未确认。[扩大回归](content-2026-12-17/acceptance/regression-offscreen.log) · [六档布局复测](content-2026-12-17/acceptance/regression-color-layout.log) · [联合复测](content-2026-12-17/acceptance/regression-color-recheck.log)

Windows 原生功能补测 26 项通过，耗时 18.49 秒。扩大离屏回归含自动 Provider 初始化及三次 Qt 废弃接口提示，其余三次复测各有一次初始化提示。各次集合有重叠，按运行分别记录。[Windows 回归](content-2026-12-17/acceptance/regression-windows.log)

性能三轮全部执行成功，生产、测试与基准在记录的执行期间哈希一致。正式三轮原始样本全部保留，JSON 紧凑化只移除重复源码清单并规范格式。本轮生产源码继续保持之前收尾版本，新增变动是验收基准、功能覆盖、文档及证据。原有高刷、媒体和跨平台验收边界继续保留。

交付核对通过，检查 672 个生产、测试和基准源码哈希、786 条原始指标、合并统计和判定，以及本批三个文档的 62 个本地链接。42 个此前收尾生产源码哈希与当前一致。每个证据文件低于 500 KiB，新增 Python 文件符合 1,000 行限制。全项 pre-commit 通过。[交付核对](content-2026-12-17/acceptance/delivery-check.json) · [提交钩子](content-2026-12-17/acceptance/precommit.log)

本轮新增可重复专项基准、必要功能覆盖、验收文档及原始证据。依据用户要求，当前工作围绕验收展开。软件指标、原方案实现缺口和设备边界分别保留，可据本表决定收尾范围。

## 复现

从仓库根目录逐行运行。两轮离屏先执行完成，再执行 Windows，性能与 pytest 串行运行。

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$env:PYTHONIOENCODING = 'utf-8'
uv run --no-sync python -B benchmarks/content_acceptance.py --repeats 30 --frames 1000 --output "$env:TEMP/hsui-seven-offscreen-1.json"
uv run --no-sync python -B benchmarks/content_acceptance.py --repeats 30 --frames 1000 --output "$env:TEMP/hsui-seven-offscreen-2.json"
$env:QT_QPA_PLATFORM = 'windows'
uv run --no-sync python -B benchmarks/content_acceptance.py --repeats 30 --frames 1000 --output "$env:TEMP/hsui-seven-windows.json"
uv run --no-sync pytest tests/components/test_content_acceptance.py tests/components/test_carousel_interruptions.py -q -p no:cacheprovider
$env:QT_QPA_PLATFORM = 'offscreen'
uv run --no-sync pytest tests/components/test_content_acceptance.py tests/components/test_icon.py tests/components/test_image.py tests/shared/test_image_dpi.py tests/components/test_avatar.py tests/components/test_carousel.py tests/components/test_carousel_interruptions.py tests/components/test_carousel_configuration.py tests/components/test_carousel_demo.py tests/components/test_content_native_caches.py tests/components/test_color_selection.py tests/test_markdown.py -q -p no:cacheprovider
```
