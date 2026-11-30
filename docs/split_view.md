# SplitView 分割面板

SplitView 在多个 Qt 子控件之间分配空间。拖动和尺寸约束沿用 `QSplitter`，分隔线复用 `Divider`。可以把任意 HeroSideUI 组件放入面板，也可以嵌套 SplitView。

## 基本用法

```python
from hero_side_ui import CodeEditor, SplitView, Tree, TreeItem

files = Tree([TreeItem("main.py", "main")])
files.setMinimumWidth(160)
editor = CodeEditor('print("Hello, HeroSideUI!")')

workspace = SplitView([files, editor], initial_sizes=(240, 680))
```

将 `workspace` 添加到现有布局，或用 `Window.set_content(workspace)` 作为窗口内容。`horizontal` 将面板左右排列，`vertical` 将面板上下排列。分隔线始终垂直于排列方向。

## 构造参数

| 参数            | 默认值         | 说明                                                                                                 |
| --------------- | -------------- | ---------------------------------------------------------------------------------------------------- |
| `widgets`       | `()`           | 按顺序加入的 `QWidget` 序列。可以创建空面板后调用 `addWidget()`。                                    |
| `orientation`   | `"horizontal"` | `"horizontal"` 左右排列或 `"vertical"` 上下排列。                                                    |
| `initial_sizes` | `None`         | 每个面板的初始逻辑像素数，数量须与 `widgets` 一致。Qt 根据可用空间和子控件的最小、最大尺寸调整分配。 |
| `collapsible`   | `False`        | 是否允许拖动到零尺寸。可用 `setCollapsible(index, enabled)` 单独配置面板。                           |
| `opaque_resize` | `True`         | 为 `True` 时实时调整。为 `False` 时普通拖动显示位置指示线，松手后应用尺寸。                          |
| `theme`         | `"auto"`       | `"auto"`、`"light"` 或 `"dark"`。只控制分隔条，内容沿用各自的主题。                                  |
| `parent`        | `None`         | Qt 父控件。                                                                                          |

不传 `initial_sizes` 时，Qt 根据子控件的尺寸建议分配。运行时可调用 `set_theme()` 切换分隔条主题，或调用 `setOpaqueResize()` 切换拖动模式。

## 拖动和键盘操作

- 分隔线默认宽 1 个逻辑像素，悬停或聚焦时平滑过渡到 3 个逻辑像素。拖动结束或最后一次键盘移动完成后，分隔线恢复到原宽度，焦点保留。指针再次进入时会重新变粗。
- 按住左键拖动可调整相邻面板，Qt 会根据整组面板的尺寸约束分配空间。
- 把不同方向的 `SplitView` 直接嵌套时，指针移到分隔线交点会变成四向光标，可同时改变宽度和高度。两侧分隔线对齐时，会一起移动。
- 点击分隔线，或用 Tab / Shift+Tab 将焦点移到分隔线。竖直分隔线用 ← / → 平滑移动，水平分隔线用 ↑ / ↓ 平滑移动。连续按键会累加移动距离。在从右到左的布局中，方向键仍对应屏幕上的移动方向。
- 允许折叠时，拖到零尺寸的折叠位置就会启动弹簧动画。面板收拢、轻微回弹，再停在零尺寸。从边缘拖回时也会弹簧展开。两种拖动模式下，折叠和展开都在拖动中触发，反向拖动时从当前尺寸继续过渡。
- 若面板必须保持可用宽度或高度，可禁用折叠并设置对应的 `minimumWidth` 或 `minimumHeight`。
- 面板尺寸变化可通过 Qt 的 `splitterMoved(position, index)` 监听用户拖动和键盘移动。

## 保存尺寸

在保存配置时记录 `sizes()` 返回的列表。下次用相同顺序创建面板后，将列表传给 `initial_sizes` 或 `setSizes()`。

```python
from PySide6.QtCore import QSettings

settings = QSettings("MyApp", "Workspace")

# 退出前保存当前尺寸。
settings.setValue("layout/workspace_sizes", workspace.sizes())

# 下次启动后恢复尺寸，Qt 会根据新窗口大小调整。
saved_sizes = settings.value("layout/workspace_sizes", [], type=list)
if len(saved_sizes) == workspace.count():
    workspace.setSizes([int(size) for size in saved_sizes])
```

## 运行示例

```powershell
uv run .\examples\split_view\demo.py
```

打开 `README.md`，右侧会显示上下排列的源码和预览。拖动中间的交点可同时调整两个方向。打开 `main.py` 可查看单编辑器布局。顶部可切换主题、实时拖动、目录折叠，也可重置分割尺寸。
