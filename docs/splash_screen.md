# SplashScreen 启动画面

`SplashScreen` 是短生命周期的顶层窗口。它可以在 `HeroSideUIProvider.setup()` 之前显示。首帧绘制品牌标题、可选 Logo 或预先准备好的整张位图。首帧完成后再挂载内置进度或开发者自己的 Qt 控件。

## 基本用法

```python
from PySide6.QtWidgets import QApplication

app = QApplication([])

from hero_side_ui import SplashScreen

splash = SplashScreen(title="我的应用", show_status=True, show_progress=True)


def open_main_window():
    from hero_side_ui import HeroSideUIProvider, Window

    HeroSideUIProvider.setup(app)
    splash.set_stage("workspace")
    splash.set_status("正在布置工作区")
    splash.set_progress(50)

    window = Window(width=980, height=680)
    window.setWindowTitle("我的应用")
    app.main_window = window
    splash.set_progress(100)
    splash.finish(window)


splash.entrance_finished.connect(open_main_window)
splash.show()
app.exec()
```

把耗时的磁盘、网络和解析任务交给后台线程，可以从 `first_frame_ready()` 开始调度。创建或修改 Qt 控件的工作留在 GUI 线程，在 `entrance_finished()` 后执行会占用 GUI 线程的初始化。后台任务可以通过 Qt 排队连接，把阶段、文字和进度传给 `set_stage()`、`set_status()` 和 `set_progress()`。

## 构造参数

| 参数                  | 默认值       | 行为                                                                                     |
| --------------------- | ------------ | ---------------------------------------------------------------------------------------- |
| `size`                | `(480, 280)` | 初始宽高，使用逻辑像素。在小屏幕上限制在工作区范围内。                                   |
| `screen`              | `None`       | 居中到指定的 `QScreen`。省略时优先用父窗口屏幕，否则用主屏幕。                           |
| `theme`               | `"auto"`     | `"auto"` 读取应用调色板，也可固定为 `"light"` 或 `"dark"`。                              |
| `background`          | `None`       | 窗口背景，接受 `QColor` 或颜色字符串。省略时使用主题内容面颜色。                         |
| `foreground`          | `None`       | 内置文字颜色，接受 `QColor` 或颜色字符串。                                               |
| `title`               | `None`       | 使用应用显示名。传空字符串隐藏标题。                                                     |
| `subtitle`            | `""`         | 默认布局的可选副标题。                                                                   |
| `logo`                | `None`       | 默认布局的品牌标志，传入已准备好的 `QImage` 或 `QPixmap`。                               |
| `animate_logo`        | `False`      | 开启后，Logo 从自身中心缩放淡入。                                                        |
| `animate_text`        | `False`      | 开启后，标题和副标题从下方同步上浮到位。                                                 |
| `entrance_duration`   | `250`        | 品牌元素入场时长，单位为毫秒。0 立即到位。                                               |
| `logo_glow`           | `True`       | 在 Logo 后绘制取自原图的彩色背光。                                                       |
| `logo_glow_radius`    | `20.0`       | 背光的模糊半径，范围为 0–64 逻辑像素。0 关闭背光。                                       |
| `first_frame`         | `None`       | 预先准备的整窗图像，可用于自定义控件接管前的占位画面。                                   |
| `image_fit`           | `"contain"`  | 整窗图像的等比适配，可用 `"cover"` 铺满。                                                |
| `content_mode`        | `"default"`  | 默认品牌布局或 `"custom"` 整窗空槽。                                                     |
| `content_factory`     | `None`       | 接受启动窗口并返回 `QWidget` 的工厂。首帧之后在 GUI 线程执行，提供时自动启用自定义模式。 |
| `show_status`         | `False`      | 在内置布局底部显示状态文字。                                                             |
| `show_progress`       | `False`      | 在内置布局底部显示进度条和百分比。                                                       |
| `transition`          | `"expand"`   | 默认放大交接，也可设置为 `"none"` 直接交接或 `"fade"` 淡出。                             |
| `transition_duration` | `600`        | 过渡时长，单位为毫秒，默认 0.6 秒。0 直接交接。                                          |
| `transition_scale`    | `0.9`        | 扩张转场的内容退场缩放比例，范围为 `(0, 1]`。                                            |
| `blur_radius`         | `8.0`        | 扩张转场的最大模糊半径，范围为 0–32 逻辑像素，0 关闭模糊。                               |
| `fade_out_ms`         | `0`          | 单独设置简单淡出时长。传正数且 `transition="none"` 时，默认使用淡出。                    |
| `disable_animation`   | `False`      | 关闭入场、交接和内置进度动画。                                                           |
| `parent`              | `None`       | 指定 Qt 所有者。启动画面仍是独立顶层窗口。                                               |

## 整窗自定义

`content_widget()` 返回稳定的全窗 `QWidget`，自带零边距、零间距的纵向布局。设置 `content_mode="custom"` 后，可以通过 `content_widget().layout().addWidget(...)` 组装内容，也可以用 `set_content(widget)` 挂一个包含完整布局的根控件。调用 `set_content(None)` 会清空槽并保留自定义模式。替换的旧控件由 Qt 延迟销毁。

```python
def make_brand_view(splash):
    view = BrandStartupView()
    view.set_status(splash.status())
    view.set_progress(splash.progress())
    splash.status_changed.connect(view.set_status)
    splash.progress_changed.connect(view.set_progress)
    splash.failed.connect(view.show_error)
    return view


splash = SplashScreen(
    content_mode="custom",
    content_factory=make_brand_view,
    first_frame=prepared_brand_image,
)
```

自定义控件在首帧之后可见，占位图随之让出客户区。已有的状态可以在创建控件时通过读取方法同步，再订阅后续更新。接管整窗后，状态和进度仍通过同一组接口传递。

## 方法和信号

| 方法                                   | 行为                                                                                   |
| -------------------------------------- | -------------------------------------------------------------------------------------- |
| `show()`                               | 显示启动画面，让 Qt 事件循环完成第一帧。                                               |
| `set_stage(key)` / `stage()`           | 更新或读取应用定义的阶段键。                                                           |
| `set_status(text)` / `status()`        | 更新或读取可显示的状态文字。                                                           |
| `set_progress(value)` / `progress()`   | 更新或读取百分比。有限数值限制在 0–100，`None` 表示进度未知。                          |
| `finish(main_window, transition=None)` | 接受已准备好的顶层主窗口。重复调用复用正在进行的交接。单次可覆盖构造参数中的转场类型。 |
| `fail(message)`                        | 结束当前交接并报告失败。保留启动窗口，便于应用展示错误或重试。                         |
| `close()`                              | 关闭启动画面。                                                                         |

| 信号                           | 时机                                                                                                         |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------ |
| `first_frame_ready()`          | 启动画面完成绘制且 Qt 报告窗口已暴露。                                                                       |
| `entrance_finished()`          | 内置品牌入场结束并已绘制终态。自定义布局和关闭入场时在内容挂载后触发。提前调用 `finish()` 可以立即开始交接。 |
| `content_ready(widget)`        | 自定义控件挂载完成。通过预先布置的容器添加内容时，传入该容器。                                               |
| `stage_changed(key)`           | 实际阶段键变化。                                                                                             |
| `status_changed(text)`         | 实际状态文字变化。                                                                                           |
| `progress_changed(value)`      | 实际进度变化，参数为浮点数或 `None`。                                                                        |
| `failed(message)`              | 应用报告错误，或延迟内容、主窗口交接失败。                                                                   |
| `handoff_started(main_window)` | 真实主窗口已显示并完成绘制，启动画面即将退出。                                                               |
| `closed(reason)`               | 启动画面已关闭。原因是 `"finished"`、`"cancelled"` 或 `"failed"`。                                           |

## 品牌入场与 Logo 背光

默认关闭 Logo 和文字的入场动画，首帧直接绘制最终大小、位置和不透明度。可以用 `animate_logo=True` 单独开启 Logo 缩放淡入，用 `animate_text=True` 单独开启标题与副标题上浮。启用后从首帧就绪开始播放，默认时长为 **250 ms**。

背光取自 Logo 本身，先做一次高斯模糊，再提高饱和度，保留原图亮暗和透明度的过渡。清晰的 Logo 叠在背光之上。启用入场时，第一帧运动绘制完成后才生成背光，背光随后渐显并缓存。关闭入场时，可仍然显示静态背光。需要占用 GUI 线程的初始化可以接到 `entrance_finished()`，关闭入场时在内容挂载后即触发该信号。

这些配置作用于内置品牌布局。`first_frame` 图像和整窗自定义内容由调用方设计并绘制。

品牌首帧使用 Qt 当前字体。内置布局挂载后，品牌文字和状态行跟随 HeroSideUI 全局字体设置。

## 放大转场

普通 Qt Widgets 主窗口可以使用 `"expand"`。独立的转场窗口先在固定大小的透明绘制区画出同一帧，再接管可见画面。启动内容只捕获一次，随后逐渐缩小、模糊和淡出。主窗口预先按最终尺寸布局，动画中逐步揭开其快照。真实主窗口完成首绘之后才撤掉转场窗口。Windows 交接时暂时关闭主窗口的系统显窗动画，并在关闭转场窗口前等待桌面合成器接收主窗口的绘制更新。

想控制最终位置时，在调用 `finish()` 前为主窗口设置尺寸和位置。尚未移动过的窗口默认在启动画面所在屏幕居中。已经显示、最大化或全屏的主窗口直接交接。Wayland 下由桌面合成器决定窗口位置，放大转场会回退到直接交接。原生视频或其他 Qt 无法捕获的子窗口适用 `"none"` 或 `"fade"`。

## 演示与首帧检测

```powershell
uv run python examples/splash_screen/demo.py
uv run python examples/splash_screen/demo.py --success
uv run python examples/splash_screen/demo.py --success --custom --duration-ms 900
uv run python examples/splash_screen/demo.py --failure
uv run python examples/splash_screen/demo.py --success --no-animation
uv run python examples/splash_screen/demo.py --success --logo-entrance --text-entrance
uv run python examples/splash_screen/demo.py --success --no-logo-glow
uv run python examples/splash_screen/demo.py --measure-first-frame
```

直接运行会先显示启动画面，再交接到组件展厅。首帧之后，Demo 在后台读取本地的 `catalog.json` 并检查独立示例入口。进度条用 **5 秒** 演示从 0% 到 100%，真实加载可以同时进行。进度播完且主窗口已创建后，Demo 才调用 `finish(window)` 开始转场。如果加载超过 5 秒，进度会停在 95% 等待主窗口就绪。这段时长仅用于演示。

「组件目录」包含 README 中所有已完成的组件，可按分类和中英文名称搜索。目录按页创建卡片并缓存已浏览的内容。点「打开示例」会用当前 Python 环境启动对应的独立 Demo。部分组件共用一个示例，例如颜色选择器、预设色板和屏幕取色器。「交互总览」在展厅内展示已有的可操作样例，首次进入该标签时才加载。

`--failure` 会打开自定义失败画面，点击「返回展厅」即可进入主窗口。「启动演示」可重播默认、自定义或失败流程，并复用已经加载的展厅，保留浏览状态。`--duration-ms` 设置首次及重播时使用的转场时长，省略时使用组件的 **600 ms**。`--no-animation` 会让展厅的转场开关从关闭状态开始。

`--logo-entrance` 和 `--text-entrance` 分别开启 Logo 和文字的入场动画。`--no-logo-entrance` 和 `--no-text-entrance` 可显式关闭对应的动画。

首帧检测从 `QApplication` 就绪、即将导入 `SplashScreen` 时计时，到 `first_frame_ready()` 为止。它包含组件导入、初始化、初次绘制和 Qt 的窗口暴露通知，目标为 **100 ms**。测量超出预算时示例以退出码 2 结束，未收到首帧信号时以退出码 1 结束。可用多个独立进程在实际桌面样式下重复测量。操作系统调度、Python 和 Qt 运行时的启动成本需要用应用级启动指标单独测量。
