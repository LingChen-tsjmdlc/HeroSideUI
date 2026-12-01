# FlowLayout 流式布局

`FlowLayout` 是能根据宽度重新排布子控件的 Qt 布局。将它安装到宿主控件，或加入已有的 Qt 布局。四种排法都由 `mode` 控制。

```python
from PySide6.QtWidgets import QWidget

from hero_side_ui import Chip, FlowLayout

panel = QWidget()
layout = FlowLayout(panel, h_spacing=8, v_spacing=6)
for name in ("未完成", "负责人：Jerry", "本周更新", "高优先级"):
    layout.addWidget(Chip(name, variant="flat"))
```

组件包位于 [`hero_side_ui/components/flow_layout/`](../hero_side_ui/components/flow_layout)。原有的 `from hero_side_ui.utils import FlowLayout` 同样可用。

## 排布模式

| `mode`        | 排布规则                                                                               | 示例                           |
| ------------- | -------------------------------------------------------------------------------------- | ------------------------------ |
| `"flow"`      | 按各项的建议宽度排列，放不下时换行。                                                   | 筛选标签、一组宽度不同的按钮   |
| `"adaptive"`  | 自动决定列数并分配等宽列。每一行按照最高的子项计算行高，最后一行沿用同一组列的位置。   | 功能入口、项目卡片网格         |
| `"waterfall"` | 使用同一套等宽列。按统一参考宽度比较列高，每个子项依次放入最短列，同高时优先选起始侧。 | 不同高度的预览卡片、图片画廊   |
| `"uniform"`   | 自动决定列数，以当前列宽下最高的子项来统一所有行的高度。                               | 尺寸一致的图片缩略图、卡片矩阵 |

```python
layout.set_item_widths(150, 220)
layout.set_mode("adaptive")
# 同一批控件可切换为瀑布流。
layout.set_mode("waterfall")
```

等宽模式根据可用宽度、最小列宽和水平间距决定列数，最多为当前参与排版的子项数量。列宽尽量填满可用宽度，整数像素余数按列分配。启用最大列宽时，剩余空间由 `justify` 分配。若控件声明的最小宽度更大，以控件的最小宽度为准。空间不足一列时保留一列，并保留最小宽度约束。

子项的高度采用其在实际分配宽度下的高度建议，瀑布流的总高度取最高一列。等高网格会随列宽变化重新计算统一高度。控件自己的最小和最大尺寸仍然生效。等高网格中的控件达到最大高度时，按 `align_items` 在单元格内对齐。自然换行模式下，过宽的单项可收缩到其最小宽度。

瀑布流按最小列宽统一测量子项并确定分列。列数相同时，微调容器宽度会改变图片的实际宽度和高度，保留原来的列位置。

## 构造参数

| 参数             | 默认值     | 说明                                                                                                                 |
| ---------------- | ---------- | -------------------------------------------------------------------------------------------------------------------- |
| `parent`         | `None`     | 可选的宿主 `QWidget`。也可先创建布局，再用 `setLayout()` 安装。                                                      |
| `h_spacing`      | `0`        | 非负的横向间距，以逻辑像素计。                                                                                       |
| `v_spacing`      | `4`        | 非负的纵向间距，以逻辑像素计。                                                                                       |
| `mode`           | `"flow"`   | `"flow"`、`"adaptive"`、`"waterfall"` 或 `"uniform"`。                                                               |
| `justify`        | `"start"`  | 水平对齐，可选 `"start"`、`"center"`、`"end"`、`"space-between"`。只有一项或一列时，`"space-between"` 按起始侧对齐。 |
| `align_items`    | `"center"` | 同行垂直对齐，可选 `"top"`、`"center"`、`"bottom"`。用于自然换行、等宽网格和等高网格。                               |
| `min_item_width` | `150`      | 等宽模式的最小列宽，须为正数。                                                                                       |
| `max_item_width` | `None`     | 等宽模式的可选最大列宽，须大于或等于最小列宽。                                                                       |

内容边距默认四边为零，通过 Qt 的 `setContentsMargins(left, top, right, bottom)` 调整。从右到左布局会镜像水平落位，`start` 与 `end` 随宿主的布局方向切换。

## 动态更新

- 用 `addWidget(widget)` 追加，`insertWidget(index, widget)` 按位置插入。负数或超出范围的索引会追加到末尾。
- 用 `removeWidget(widget)` 或 `takeAt(index)` 移出布局。移除布局项后，应用可以隐藏、转移或销毁控件。
- 用 `set_mode()`、`set_justify()`、`set_align_items()`、`set_h_spacing()`、`set_v_spacing()` 和 `set_item_widths()` 更新布局配置。Qt 的 `setSpacing()` 可同时设置两个方向的间距。
- 隐藏的子控件通常释放位置。设置了 `retainSizeWhenHidden` 的控件会保留位置，重新显示其他控件时会按原添加顺序排布。

放入 `SplitView` 时，将装有布局的宿主控件作为面板。需要滚动时，可用 `ScrollShadow.add_widget(panel)` 添加宿主控件，布局会向 Qt 报告当前宽度所需的高度。需要顶对齐时，在滚动容器末尾调用 `add_stretch()`，让布局获得所需高度并把余下的空间留在内容下方。

## 运行示例

```powershell
uv run .\examples\flow_layout\demo.py
```

示例默认使用等高网格。拖动分隔线调整预览宽度，在「卡片与标签」和「图片图库」两个标签页中比较四种模式。瀑布流会以当前列宽和原图宽高比计算图片高度，完整显示图片。其他模式可通过「图片适配」选择完整显示、裁剪铺满、拉伸铺满、仅缩小或原始尺寸。

图库有 10 个位置。首次打开时，使用 `Image` 的远程节流队列加载 UAPI 随机图和一张 Bing 每日图，请求发起间隔约 1–1.5 秒。重复图会跳过，随机图加载失败或重复时最多重新排队两次，仍未取得图片的位置会显示状态提示。
