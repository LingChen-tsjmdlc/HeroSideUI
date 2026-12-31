# SplashScreen —— 启动屏

`SplashScreen` 先显示品牌首帧，再接入启动进度与应用主窗口交接；可在 `HeroSideUIProvider` 初始化之前显示，支持自定义内容、状态进度与三种交接过渡。

## 本页内容

- [SplashScreen —— 启动屏](#splashscreen--启动屏)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [尺寸、屏幕与配色](#尺寸屏幕与配色)
    - [品牌内容与首帧](#品牌内容与首帧)
    - [入场动画与发光](#入场动画与发光)
    - [状态与进度](#状态与进度)
    - [自定义内容](#自定义内容)
    - [交接过渡](#交接过渡)
    - [主题与动画开关](#主题与动画开关)
    - [信号与失败处理](#信号与失败处理)
    - [运行期更新](#运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

使用前先创建 `QApplication`；`SplashScreen` 可在 `HeroSideUIProvider` 初始化之前显示。

```python
from hero_side_ui import SplashScreen
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QLabel
from hero_side_ui import HeroSideUIProvider, SplashScreen

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

splash = SplashScreen(title="My App", subtitle="正在启动", show_status=True)
splash.entrance_finished.connect(lambda: print("entrance done"))
splash.show()

main = QLabel("主界面")
# 初始化完成后交接给主窗口
splash.finish(main)

sys.exit(app.exec())
```

以下示例沿用 `app`、`splash`、`main` 与导入名。

## 用法

### 尺寸、屏幕与配色

`size` 默认 `(480, 280)` 是初始宽高（逻辑像素）；`screen` 默认 `None`（随父窗口或主屏幕）；`background` / `foreground` 默认 `None`，可显式覆盖窗口底色与内置文字色。

```python
from PySide6.QtGui import QColor, QGuiApplication

for size in ((400, 240), (480, 280), (640, 360)):
    SplashScreen(size=size, background="#101828", foreground=QColor("white"))
s = SplashScreen(screen=QGuiApplication.primaryScreen(), background=None,
                 foreground=None, title="指定屏幕")
```

### 品牌内容与首帧

`title` 默认 `None`（使用应用显示名），`subtitle` 默认 `""`，`logo` 接受 `QImage` / `QPixmap`；`first_frame` 是自定义画面接管前的整张品牌图，`image_fit` 取 `contain` / `cover` 决定图片适配方式。`content_mode` 取 `default` / `custom`，`content_factory` 是自定义内容工厂 `fn(splash) -> QWidget`。

```python
from PySide6.QtWidgets import QLabel

s = SplashScreen(title="HeroSideUI", subtitle="设计系统",
                 image_fit="contain", content_mode="default")
s.show()

def factory(screen):
    return QLabel("自定义启动内容")

custom = SplashScreen(content_mode="custom", content_factory=factory)
custom.show()
```

> 注意：`first_frame` 需自备透明 `QImage`/`QPixmap`；`content_factory` 返回的内容控件由 `SplashScreen` 转交 Qt 所有权。

### 入场动画与发光

`animate_logo` / `animate_text` 默认 `False`，分别控制 logo 与文字入场；`entrance_duration` 默认 250（毫秒）；`logo_glow` 默认 `True`，`logo_glow_radius` 默认 20.0 控制背光半径。

```python
for kwargs in ({"animate_logo": True, "animate_text": True},
               {"animate_logo": False, "logo_glow": False},
               {"entrance_duration": 500, "logo_glow_radius": 30.0}):
    SplashScreen(**kwargs)
```

### 状态与进度

`show_status` / `show_progress` 默认 `False`，控制内置状态行与进度控件；`set_status()` / `set_stage()` / `set_progress()` 更新，`status()` / `stage()` / `progress()` 读取，`set_progress(None)` 表示未知。

```python
s = SplashScreen(show_status=True, show_progress=True, title="My App")
s.set_stage("loading")
s.set_status("正在加载资源")
s.set_progress(0.4)
print(s.stage(), s.status(), s.progress())
s.set_progress(None)
```

### 自定义内容

`content_widget()` 返回整窗的自定义内容容器，`set_content()` 替换自定义内容并转交 Qt 所有权；`StartupContent.host()` 按需获取带零边距布局的全窗内容槽。

```python
from PySide6.QtWidgets import QVBoxLayout, QWidget

panel = QWidget()
lay = QVBoxLayout(panel)
lay.addWidget(QLabel("启动进度由应用自绘"))
splash.set_content(panel)
print(splash.content_widget())
```

### 交接过渡

`transition` 默认 `expand`，可取 `none` / `fade` / `expand`；`transition_duration` 默认 600，`transition_scale` 默认 0.9，`blur_radius` 默认 8.0，`fade_out_ms` 默认 0。`finish(main_window, transition=...)` 交接给准备好的主窗口，等待实际绘制后退出，`fail(message)` 报告启动失败并保留启动窗口供应用呈现错误。

```python
for t in ("none", "fade", "expand"):
    s = SplashScreen(transition=t, transition_duration=600,
                     transition_scale=0.9, blur_radius=8.0, fade_out_ms=0)
    s.finish(main)
```

### 主题与动画开关

`theme` 取 `auto` / `light` / `dark`，默认 `auto` 跟随应用调色板；`disable_animation` 关闭内置过渡动画。

```python
for t in ("auto", "light", "dark"):
    SplashScreen(theme=t)
SplashScreen(disable_animation=True)
```

### 信号与失败处理

`first_frame_ready()` 在首帧完成绘制且窗口暴露时发出；`entrance_finished()` 在内置品牌入场结束时发出（适合开始占用 GUI 线程的初始化）；`content_ready(QWidget)` 在自定义内容挂载后发出；`stage_changed(str)` / `status_changed(str)` / `progress_changed(object)` 汇报启动过程；`failed(str)` 在启动或交接失败时发说明文字；`handoff_started(QWidget)` 在主窗口已暴露并完成绘制时发出；`closed(str)` 参数为 `finished` / `cancelled` / `failed`。

```python
splash.first_frame_ready.connect(lambda: print("frame ready"))
splash.entrance_finished.connect(lambda: print("start init"))
splash.content_ready.connect(lambda w: print("content:", w))
splash.stage_changed.connect(lambda key: print("stage:", key))
splash.status_changed.connect(lambda text: print("status:", text))
splash.progress_changed.connect(lambda v: print("progress:", v))
splash.failed.connect(lambda msg: print("failed:", msg))
splash.handoff_started.connect(lambda w: print("handoff:", w))
splash.closed.connect(lambda reason: print("closed:", reason))
splash.fail("初始化失败")
```

### 运行期更新

阶段、状态、进度与内容都能运行期修改。

```python
splash.set_stage("init")
splash.set_status("初始化组件")
splash.set_progress(0.75)
splash.set_content(None)
```

## 状态、键盘与焦点

- `showEvent()` 触发首帧与入场流程；`closeEvent()` 在 Qt 完成关闭后通知调用方；`changeEvent()` 响应应用调色板变化；`eventFilter()` 记录主窗口真正进入绘制事件的时刻。
- `StartupContent.play_entrance()` 在首帧之后生成背光并启动共享过渡，`reset_entrance()` 恢复入场位置，`hideEvent()` 在品牌内容隐藏时停止入场，`paintEvent()` 绘制轻量品牌图、文字与可选状态行。
- `Expansion` 负责交互轮廓：`outline()` 计算绘制区内当前可见轮廓，`set_progress()` 更新轮廓及被旧轮廓覆盖的区域，`showEvent()` 关闭透明绘制区外围的系统描边。
- `theme="auto"` 时跟随应用调色板，全局亮暗切换会更新文字色与已创建的进度控件。

## 行为与边界

- 启动窗口可在 `HeroSideUIProvider` 初始化之前显示；`title=None` 时使用应用显示名。
- `content_mode="custom"` 配合 `content_factory` 挂载应用自定义内容；`set_content()` 替换时会转交 Qt 所有权。
- `transition` 非法值不接受；`finish()` 可传 `transition` 覆盖构造期的交接方式。
- `fail()` 保留启动窗口供应用呈现错误，`closed(str)` 汇报最终结果 `finished` / `cancelled` / `failed`。
- `entrance_finished()` 之后才适合开始占用 GUI 线程的初始化；`first_frame_ready()` 表示首帧已绘制且窗口已暴露。

## API

### 构造参数

| 参数                  | 类型                                        | 默认值       | 说明                           |
| --------------------- | ------------------------------------------- | ------------ | ------------------------------ |
| `size`                | `tuple[int, int]`                           | `(480, 280)` | 初始宽高（逻辑像素）           |
| `screen`              | `QScreen \| None`                           | `None`       | 指定屏幕，缺省随父窗口或主屏幕 |
| `theme`               | `Literal["auto", "light", "dark"]`          | `"auto"`     | 启动窗口主题                   |
| `background`          | `QColor \| str \| None`                     | `None`       | 显式覆盖窗口底色               |
| `foreground`          | `QColor \| str \| None`                     | `None`       | 显式覆盖内置文字色             |
| `title`               | `str \| None`                               | `None`       | 产品名称，`None` 用应用显示名  |
| `subtitle`            | `str`                                       | `""`         | 副标题                         |
| `logo`                | `QImage \| QPixmap \| None`                 | `None`       | 品牌标志                       |
| `animate_logo`        | `bool`                                      | `False`      | logo 入场动画                  |
| `animate_text`        | `bool`                                      | `False`      | 文字入场动画                   |
| `entrance_duration`   | `int`                                       | `250`        | 入场时长（毫秒）               |
| `logo_glow`           | `bool`                                      | `True`       | 品牌背光                       |
| `logo_glow_radius`    | `float`                                     | `20.0`       | 背光半径                       |
| `first_frame`         | `QImage \| QPixmap \| None`                 | `None`       | 自定义画面接管前的整张品牌图   |
| `image_fit`           | `Literal["contain", "cover"]`               | `"contain"`  | 首帧图适配方式                 |
| `content_mode`        | `Literal["default", "custom"]`              | `"default"`  | 内容模式                       |
| `content_factory`     | `Callable[[SplashScreen], QWidget] \| None` | `None`       | 自定义内容工厂                 |
| `show_status`         | `bool`                                      | `False`      | 显示内置状态行                 |
| `show_progress`       | `bool`                                      | `False`      | 显示内置进度                   |
| `transition`          | `_Transition`                               | `"expand"`   | `none` / `fade` / `expand`     |
| `transition_duration` | `int`                                       | `600`        | 交接时长（毫秒）               |
| `transition_scale`    | `float`                                     | `0.9`        | 交接缩放系数                   |
| `blur_radius`         | `float`                                     | `8.0`        | 交接模糊半径                   |
| `fade_out_ms`         | `int`                                       | `0`          | 淡出时长（毫秒）               |
| `disable_animation`   | `bool`                                      | `False`      | 关闭内置过渡动画               |
| `parent`              | `QWidget \| None`                           | `None`       | Qt 父对象                      |

全部为仅关键字参数。

### 公共方法

| 方法                                                                                                                        | 所属类           | 说明                 |
| --------------------------------------------------------------------------------------------------------------------------- | ---------------- | -------------------- |
| `content_widget()` / `set_content(widget)`                                                                                  | `SplashScreen`   | 自定义内容容器       |
| `set_stage(key)` / `stage()` / `set_status(text)` / `status()` / `set_progress(value)` / `progress()`                       | `SplashScreen`   | 启动阶段、状态与进度 |
| `finish(main_window, transition)` / `fail(message)`                                                                         | `SplashScreen`   | 交接与失败处理       |
| `showEvent(event)` / `closeEvent(event)` / `changeEvent(event)` / `eventFilter(watched, event)`                             | `SplashScreen`   | 生命周期与交接判定   |
| `host()` / `set_custom(enabled, ready)` / `set_theme(theme, foreground)` / `enable_details(...)` / `set_state(text, value)` | `StartupContent` | 内容槽与内置状态     |
| `reset_entrance()` / `play_entrance()` / `resizeEvent(event)` / `hideEvent(event)` / `paintEvent(event)`                    | `StartupContent` | 入场与绘制           |
| `outline()` / `set_progress(value)` / `showEvent(event)`                                                                    | `Expansion`      | 交接轮廓             |

### 信号

| 信号                | 载荷      | 触发时机                                                 |
| ------------------- | --------- | -------------------------------------------------------- |
| `first_frame_ready` | —         | 首帧完成绘制且窗口已暴露                                 |
| `entrance_finished` | —         | 内置品牌入场结束                                         |
| `content_ready`     | `QWidget` | 自定义内容已挂载                                         |
| `stage_changed`     | `str`     | 阶段键变化                                               |
| `status_changed`    | `str`     | 状态文本变化                                             |
| `progress_changed`  | `object`  | 进度变化，`None` 表示未知                                |
| `failed`            | `str`     | 启动或交接失败，参数为说明文字                           |
| `handoff_started`   | `QWidget` | 主窗口已暴露并完成绘制                                   |
| `closed`            | `str`     | 启动画面关闭，参数为 `finished` / `cancelled` / `failed` |

### 可选值

| 档位表         | 取值                                |
| -------------- | ----------------------------------- |
| `theme`        | `auto` / `light` / `dark`           |
| `image_fit`    | `contain` / `cover`                 |
| `content_mode` | `default` / `custom`                |
| `transition`   | `none` / `fade` / `expand`          |
| `closed` 载荷  | `finished` / `cancelled` / `failed` |

## 运行示例

- [`examples/splash_screen/demo.py`](../../examples/splash_screen/demo.py)：品牌首帧、启动进度、自定义内容与进入 HeroSideUI 组件展厅的交接。
