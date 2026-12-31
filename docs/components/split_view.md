# SplitView —— 分割视图

`SplitView` 继承 `QSplitter`，用带 HeroSideUI 主题的分隔条分配面板空间；支持左右/上下排列、初始尺寸、折叠策略、键盘调整与嵌套布局。

## 本页内容

- [SplitView —— 分割视图](#splitview--分割视图)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [面板与排列方向](#面板与排列方向)
    - [初始尺寸](#初始尺寸)
    - [折叠策略](#折叠策略)
    - [拖动与键盘调整](#拖动与键盘调整)
    - [主题](#主题)
    - [嵌套布局与尺寸保存](#嵌套布局与尺寸保存)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import SplitView
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QLabel
from hero_side_ui import HeroSideUIProvider, SplitView

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

split = SplitView(widgets=[QLabel("左面板"), QLabel("右面板")],
                  orientation="horizontal", initial_sizes=(240, 480))
split.show()

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app`、`split` 与导入名。

## 用法

### 面板与排列方向

`widgets` 是唯一位置参数，按顺序加入面板；也可以创建空面板后通过 Qt 原生 `addWidget()` 添加。`orientation` 默认 `horizontal`（左右排列），取 `horizontal` / `vertical`（上下排列）；非法值抛 `ValueError`。

```python
from PySide6.QtWidgets import QLabel

for o in ("horizontal", "vertical"):
    s = SplitView(widgets=[QLabel("A"), QLabel("B")], orientation=o)
    s.show()

empty = SplitView()
empty.addWidget(QLabel("后添加的面板"))
empty.addWidget(QLabel("第二个面板"))
```

> 注意：面板序列包含无效控件抛 `TypeError`，面板重复或包含父级抛 `ValueError`；传入的控件由 `QSplitter` 接管父子关系。

### 初始尺寸

`initial_sizes` 默认 `None`，按面板顺序给出非负逻辑像素数，实际分配由 Qt 调整；非法值抛 `ValueError`。运行期可用 Qt 原生 `sizes()` 读取、`setSizes()` 设置（组件覆写为停止当前折叠后立即应用）。

```python
for sizes in (None, (200, 600), (400, 400)):
    s = SplitView(widgets=[QLabel("A"), QLabel("B")], initial_sizes=sizes)
    print(s.sizes())
```

### 折叠策略

`collapsible` 默认 `False`，禁止把面板拖到零尺寸；为 `True` 时允许折叠。运行期用 Qt 原生 `setCollapsible(index, collapse)` 单独设置某个面板（组件覆写以区分显式值与全局默认值）。

```python
for flag in (False, True):
    s = SplitView(widgets=[QLabel("A"), QLabel("B")], collapsible=flag)
    s.setCollapsible(0, True)
```

### 拖动与键盘调整

`opaque_resize` 默认 `True`，拖动中实时调整尺寸，为 `False` 时松手才提交。分隔条支持方向键调整，`_SplitHandle.keyPressEvent()` 累加方向键目标并从当前几何平滑移动，`keyReleaseEvent()` 在松开最后一个调整键时恢复细线；分隔条设 `TabFocus` 并带无障碍名称「分隔条」。

```python
for flag in (True, False):
    s = SplitView(widgets=[QLabel("A"), QLabel("B")], opaque_resize=flag)
    s.show()
```

> 注意：拖动交点附近会联动嵌套的内层分隔条，`mousePressEvent()` 锁定本次要联动的轴，`mouseMoveEvent()` 同步轴向位置，`mouseReleaseEvent()` 结束各轴拖动并清理交点。

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随 `ThemeProvider`；运行期用 `set_theme()` 只改变分隔条与交互反馈主题，面板内容继续使用各自的主题配置。

```python
for t in ("auto", "light", "dark"):
    s = SplitView(widgets=[QLabel("A"), QLabel("B")], theme=t)
    s.show()
split.set_theme("dark")
```

### 嵌套布局与尺寸保存

`SplitView` 可嵌套：把一个 `SplitView` 作为另一个的面板；保存/恢复尺寸可配合 Qt 的 `saveState()` / `restoreState()`，`changeEvent()` 在布局方向改变时刷新面板位置并保留现有尺寸分配。

```python
from PySide6.QtWidgets import QWidget

inner = SplitView(widgets=[QLabel("上"), QLabel("下")], orientation="vertical")
outer = SplitView(widgets=[inner, QLabel("右侧")], orientation="horizontal")
state = outer.saveState()
outer.restoreState(state)
print(outer.sizes())
```

### 运行期更新

尺寸、折叠策略、单个面板折叠开关与分隔条主题都能运行期修改。

```python
split.setSizes((320, 400))
split.setCollapsible(0, False)
split.set_theme("auto")
print(split.sizes())
```

## 状态、键盘与焦点

- 分隔条 `_SplitHandle` 继承 `QSplitterHandle`，设 `TabFocus` 与无障碍名称/说明；`resizeEvent()` 在原生布局更新热区后重新居中细线，`_divider_orientation()` 让分隔线与面板排列轴垂直。
- `event()` 更新悬停与焦点反馈，在 `UngrabMouse` / `Hide` 时结束联动拖动；`paintEvent()` 用亚像素精度沿原分隔线绘制过渡宽度。
- `createHandle()` 创建当前排列方向对应的分隔条，`_apply_theme()` 同步细线和交互反馈主题。
- `theme="auto"` 时跟随 `ThemeProvider`，全局亮暗切换只刷新分隔条，不改面板内容主题。

## 行为与边界

- `orientation` / `theme` / `initial_sizes` 非法值抛 `ValueError`，`widgets` 类型非法抛 `TypeError`，面板重复或包含父级抛 `ValueError`。
- `collapsible=False` 时禁止把面板拖到零尺寸；`setCollapsible()` 区分显式值与全局默认值。
- `setSizes()` 会先停止当前折叠再立即应用尺寸；`changeEvent()` 在方向变化时保留现有尺寸分配。
- 折叠边界由 `_FoldBoundary` 保存 Qt 计算的边缘与吸附阈值，`target()` 决定继续折叠还是展开。
- 分隔条细线用 `Divider` 渲染并设 `WA_TransparentForMouseEvents`，点击与拖动由热区承接。

## API

### 构造参数

| 参数            | 类型                    | 默认值         | 说明                                      |
| --------------- | ----------------------- | -------------- | ----------------------------------------- |
| `widgets`       | `Iterable[QWidget]`     | `()`           | 按顺序加入的面板，唯一位置参数            |
| `orientation`   | `str`                   | `"horizontal"` | `horizontal`（左右） / `vertical`（上下） |
| `initial_sizes` | `Iterable[int] \| None` | `None`         | 非负逻辑像素数                            |
| `collapsible`   | `bool`                  | `False`        | 是否允许面板拖到零尺寸                    |
| `opaque_resize` | `bool`                  | `True`         | 拖动中实时调整尺寸                        |
| `theme`         | `str`                   | `"auto"`       | `auto` / `light` / `dark`                 |
| `parent`        | `QWidget \| None`       | `None`         | Qt 父控件                                 |

除 `widgets` 外均为仅关键字参数。其余 `sizes()` / `saveState()` / `restoreState()` / `addWidget()` 等沿用 `QSplitter` 原生 API。

### 公共方法

| 方法                                                                                                                    | 所属类          | 说明                     |
| ----------------------------------------------------------------------------------------------------------------------- | --------------- | ------------------------ |
| `createHandle()`                                                                                                        | `SplitView`     | 创建当前方向对应的分隔条 |
| `setCollapsible(index, collapse)`                                                                                       | `SplitView`     | 设置单个面板折叠选项     |
| `setSizes(sizes)`                                                                                                       | `SplitView`     | 停止折叠并立即应用尺寸   |
| `set_theme(theme)`                                                                                                      | `SplitView`     | 切换分隔条主题           |
| `changeEvent(event)`                                                                                                    | `SplitView`     | 方向变化时刷新面板位置   |
| `target(position)`                                                                                                      | `_FoldBoundary` | 按阈值决定折叠或展开     |
| `resizeEvent(event)` / `event(event)` / `mousePressEvent(event)` / `mouseMoveEvent(event)` / `mouseReleaseEvent(event)` | `_SplitHandle`  | 热区与联动拖动           |
| `paintEvent(event)` / `keyPressEvent(event)` / `keyReleaseEvent(event)`                                                 | `_SplitHandle`  | 细线绘制与键盘调整       |

### 可选值

| 档位表        | 取值                      |
| ------------- | ------------------------- |
| `orientation` | `horizontal` / `vertical` |
| `theme`       | `auto` / `light` / `dark` |

## 运行示例

- [`examples/split_view/demo.py`](../../examples/split_view/demo.py)：文件工作台的左右分割、上下分割、嵌套布局与面板尺寸联动。
