# FlowLayout —— 流式布局

`FlowLayout` 继承 `QLayout`，按当前可用宽度排布子控件并向 Qt 报告所需高度；提供自然换行、等宽自适应、瀑布流与等高网格四种模式。

## 本页内容

- [FlowLayout —— 流式布局](#flowlayout--流式布局)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [安装到宿主](#安装到宿主)
    - [排布模式](#排布模式)
    - [水平对齐](#水平对齐)
    - [同行垂直对齐](#同行垂直对齐)
    - [列宽约束](#列宽约束)
    - [横向与纵向间距](#横向与纵向间距)
    - [增删与重排](#增删与重排)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

`FlowLayout` 是布局而非控件，需要宿主 `QWidget` 或安装到已有 Qt 布局；原有的 `from hero_side_ui.utils import FlowLayout` 同样可用。

```python
from hero_side_ui import FlowLayout
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QWidget
from hero_side_ui import Chip, FlowLayout, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

panel = QWidget()
layout = FlowLayout(panel, h_spacing=8, v_spacing=6)
for name in ("未完成", "负责人：Jerry", "本周更新", "高优先级"):
    layout.addWidget(Chip(name, variant="flat"))

panel.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`panel`、`layout` 与导入名。

## 用法

### 安装到宿主

`parent` 是可选的宿主 `QWidget`；也可先创建布局，再用宿主的 `setLayout()` 安装。

```python
from PySide6.QtWidgets import QWidget

panel = QWidget()
flow = FlowLayout(panel, h_spacing=8, v_spacing=6)
other = QWidget()
other.setLayout(FlowLayout(mode="adaptive"))
```

### 排布模式

`mode` 取 `flow` / `adaptive` / `waterfall` / `uniform`，默认 `flow`：`flow` 按各项建议宽度排列、放不下时换行；`adaptive` 自动决定列数并分配等宽列；`waterfall` 按统一参考宽度比较列高、依次放入最短列；`uniform` 自动决定列数并统一所有行高。非法值抛 `ValueError`。

```python
for m in ("flow", "adaptive", "waterfall", "uniform"):
    host = QWidget()
    flow = FlowLayout(host, mode=m)
    for name in ("A", "B", "C", "D"):
        flow.addWidget(Chip(name))
    layout.addWidget(host)
```

运行期用 `set_mode()` 切换并请求 Qt 重排：

```python
layout.set_item_widths(150, 220)
layout.set_mode("adaptive")
layout.set_mode("waterfall")
```

### 水平对齐

`justify` 取 `start` / `center` / `end` / `space-between`，默认 `start`；只有一项或一列时 `space-between` 按起始侧对齐。运行期用 `set_justify()`。

```python
for j in ("start", "center", "end", "space-between"):
    host = QWidget()
    flow = FlowLayout(host, mode="adaptive", justify=j, max_item_width=180)
    for name in ("A", "B", "C"):
        flow.addWidget(Chip(name))
    layout.addWidget(host)
```

### 同行垂直对齐

`align_items` 取 `top` / `center` / `bottom`，默认 `center`，用于自然换行、等宽网格和等高网格；等高网格中达到最大高度的控件在单元格内按此对齐。运行期用 `set_align_items()`。

```python
for a in ("top", "center", "bottom"):
    host = QWidget()
    flow = FlowLayout(host, mode="uniform", align_items=a)
    for name in ("A", "B", "C"):
        flow.addWidget(Chip(name))
    layout.addWidget(host)
```

### 列宽约束

`min_item_width` 默认 150、`max_item_width` 默认 `None`，用于等宽模式的最小/最大列宽；须为正数且最大不小于最小。启用最大列宽时，剩余空间由 `justify` 分配。运行期用 `set_item_widths()`。

```python
for min_w, max_w in ((150, None), (150, 220), (200, 400)):
    host = QWidget()
    flow = FlowLayout(host, mode="adaptive",
                      min_item_width=min_w, max_item_width=max_w)
    for name in ("A", "B", "C"):
        flow.addWidget(Chip(name))
    layout.addWidget(host)
```

### 横向与纵向间距

`h_spacing` 默认 0、`v_spacing` 默认 4，均为非负逻辑像素；内容边距默认四边为零，可用 Qt 的 `setContentsMargins(left, top, right, bottom)` 调整。运行期用 `set_h_spacing()` / `set_v_spacing()`，`setSpacing()` 同时设置两个方向，`spacing()` 读取两方向共用的间距。

```python
for h, v in ((0, 4), (8, 6), (16, 12)):
    host = QWidget()
    flow = FlowLayout(host, h_spacing=h, v_spacing=v)
    flow.addWidget(Chip("A"))
    flow.addWidget(Chip("B"))
    layout.addWidget(host)
layout.setContentsMargins(8, 8, 8, 8)
layout.setSpacing(10)
print(layout.spacing())
```

### 增删与重排

`addWidget()` 追加，`insertWidget(index, widget)` 按位置插入（负数或越界追加到末尾），`removeWidget(widget)` 或 `takeAt(index)` 移出；`count()` / `itemAt()` 查询布局项，`invalidate()` 清除测量与排布缓存。

```python
flow = FlowLayout(h_spacing=8, v_spacing=6)
flow.addWidget(Chip("A"))
flow.insertWidget(0, Chip("B"))
flow.insertWidget(99, Chip("C"))
print(flow.count(), flow.itemAt(0))
flow.removeWidget(flow.itemAt(0).widget())
flow.takeAt(0)
flow.invalidate()
```

### 运行期更新

排布配置、间距与列宽都能运行期修改，无需重建布局。

```python
layout.set_mode("uniform")
layout.set_justify("center")
layout.set_align_items("top")
layout.set_item_widths(160, 240)
layout.set_h_spacing(12)
layout.set_v_spacing(8)
```

## 状态、键盘与焦点

- 布局本身没有交互与键盘焦点，子控件自行处理鼠标与键盘。
- `hasHeightForWidth()` 为 `True`，布局高度依赖宽度；`heightForWidth()` 通过试排测量给定宽度所需高度，`sizeHint()` / `minimumSize()` 向 Qt 提供建议与最小尺寸。
- 隐藏的子控件通常释放位置；设置 `retainSizeWhenHidden` 的控件会保留位置，重新显示其他控件时按原添加顺序排布。
- 从右到左布局会镜像水平落位，`start` 与 `end` 随宿主的布局方向切换。

## 行为与边界

- `mode` / `justify` / `align_items` 非法值、负间距、无效列宽构造时抛 `ValueError`。
- 等宽模式根据可用宽度、最小列宽和水平间距决定列数，最多为当前参与排版的子项数量；空间不足一列时保留一列并保留最小宽度约束。
- 子项高度采用实际分配宽度下的建议高度，瀑布流总高度取最高一列；等高网格随列宽变化重新计算统一高度，控件自身最小/最大尺寸仍然生效。
- 自然换行模式下过宽的单项可收缩到其最小宽度；整数像素余数按列分配。
- 放入 `SplitView` 时，把装有布局的宿主控件作为面板；需要滚动时用 `ScrollShadow.add_widget(panel)`，布局会向 Qt 报告当前宽度所需高度。
- 需要顶对齐时在滚动容器末尾调用 `add_stretch()`，让布局获得所需高度并把余下空间留在内容下方。

## API

### 构造参数

| 参数             | 类型              | 默认值     | 说明                                          |
| ---------------- | ----------------- | ---------- | --------------------------------------------- |
| `parent`         | `QWidget \| None` | `None`     | 可选宿主控件，也可后用 `setLayout()` 安装     |
| `h_spacing`      | `int`             | `0`        | 非负横向间距                                  |
| `v_spacing`      | `int`             | `4`        | 非负纵向间距                                  |
| `mode`           | `str`             | `"flow"`   | `flow` / `adaptive` / `waterfall` / `uniform` |
| `justify`        | `str`             | `"start"`  | `start` / `center` / `end` / `space-between`  |
| `align_items`    | `str`             | `"center"` | `top` / `center` / `bottom`                   |
| `min_item_width` | `int`             | `150`      | 等宽模式最小列宽，须为正                      |
| `max_item_width` | `int \| None`     | `None`     | 等宽模式可选最大列宽                          |

`mode` 及之后的参数均为仅关键字参数。

### 公共方法

| 方法                                                                                      | 所属类       | 说明                   |
| ----------------------------------------------------------------------------------------- | ------------ | ---------------------- |
| `set_mode(mode)`                                                                          | `FlowLayout` | 切换排布方式并请求重排 |
| `set_justify(justify)`                                                                    | `FlowLayout` | 更新水平对齐           |
| `set_align_items(align_items)`                                                            | `FlowLayout` | 更新同行垂直对齐       |
| `set_item_widths(minimum, maximum)`                                                       | `FlowLayout` | 更新等宽模式列宽约束   |
| `set_h_spacing(spacing)` / `set_v_spacing(spacing)` / `setSpacing(spacing)` / `spacing()` | `FlowLayout` | 间距读写               |
| `addWidget(widget)` / `insertWidget(index, widget)` / `removeWidget(widget)`              | `FlowLayout` | 子控件增删             |
| `addItem(item)` / `count()` / `itemAt(index)` / `takeAt(index)`                           | `FlowLayout` | 布局项管理             |
| `invalidate()`                                                                            | `FlowLayout` | 清除测量与排布缓存     |
| `expandingDirections()`                                                                   | `FlowLayout` | 向 Qt 声明可扩展方向   |
| `hasHeightForWidth()` / `heightForWidth(width)`                                           | `FlowLayout` | 高度依赖宽度与试排测量 |
| `setGeometry(rect)` / `sizeHint()` / `minimumSize()`                                      | `FlowLayout` | Qt 布局几何接口        |

### 可选值

| 档位表        | 取值                                          |
| ------------- | --------------------------------------------- |
| `mode`        | `flow` / `adaptive` / `waterfall` / `uniform` |
| `justify`     | `start` / `center` / `end` / `space-between`  |
| `align_items` | `top` / `center` / `bottom`                   |

## 运行示例

- [`examples/flow_layout/demo.py`](../../examples/flow_layout/demo.py)：四种排布模式、卡片与标签页、图片图库的图片适配，以及随宽度变化的列数与高度。
