# 性能测试

在仓库根目录执行。

```powershell
uv run --no-sync python benchmarks/preview.py --list-cases
uv run --no-sync python benchmarks/preview.py --case table-virtual --count 1000
uv run --no-sync python benchmarks/run.py --suite single --filter '^Select:' --repeat 30 --output "$env:TEMP/hsui-select.json"
```

`table-virtual --count 1000` 预览一张 1,000 行表格。`Table --count 1000` 创建 1,000 个独立表格实例。

## 测量记录

| 范围 | 前后耗时 | 测试条件与复现命令 |
| --- | --- | --- |
| 批量装配 | [变化](assembly_changes.md) | [验收](assembly_validation.md) |
| 可见区更新 | [变化](visible_changes.md) | [验收](visible_validation.md) |
| 共享样式与动画 | [变化](shared_changes.md) | [验收](shared_validation.md) |
| 内容与原生路径 | [变化](content_changes.md) | [验收](content_validation.md) · [七项专项验收](content_acceptance.md) |

比较数据时保持内容量、窗口尺寸、DPR、Qt 平台和计时范围一致。DPR 2 表示每个逻辑方向使用两倍物理像素。p95 表示 95% 的样本耗时不超过该值。

实体屏幕的呈现帧率需要设备实测。各项结果和验证范围以对应验收记录为准。

[预算与实施方案](optimization_plan.md) · [初始审计](performance_audit.md) · [HTML 报告](performance_audit.html)
