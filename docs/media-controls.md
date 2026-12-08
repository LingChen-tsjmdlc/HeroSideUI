# 共享播放控制器与控制条

这套播放逻辑供 [AudioPlayer 音频播放器](audio_player.md) 和 [VideoPlayer 视频播放器](video_player.md) 使用。共享 Demo 可以播放内置的 WAV 示例或打开本地音频，也可以单独体验弹性滑块。

```bash
uv run --extra media python examples/media_player/demo.py
```

普通 HeroSideUI 安装使用 Qt Essentials。需要播放功能时安装 `pip install "herosideui[media]"`，由这个 extra 安装 PySide6-Addons。控制器使用 Qt Multimedia 在目标平台上的默认后端。Windows、macOS 和常规桌面 Linux 的默认后端基于 FFmpeg，具体格式及编解码器支持取决于平台和 Qt 发行包。[Qt Multimedia 后端说明](https://doc.qt.io/qt-6/qtmultimedia-index.html#target-platform-and-backend-notes)

## 播放控制器

`hero_side_ui._shared.media.MediaController` 是组件库内部的 QObject，实现与界面无关。传入本地路径、HTTP(S) URL 或 `QUrl` 后，由 Qt 异步载入。

| 操作 | 方法 |
| --- | --- |
| 设置媒体源或释放文件 | `set_source(source)`，传入 `None` 释放当前媒体 |
| 播放、暂停、停止 | `play()`、`pause()`、`stop()`、`toggle_playback()` |
| 读取时间或定位 | `position()`、`duration()`、`is_seekable()`、`seek(ms)`，时间使用毫秒 |
| 调整音量和静音 | `volume()`、`set_volume(0.0–1.0)`、`is_muted()`、`set_muted(bool)` |
| 倍速与循环 | `rate()`、`set_rate(rate)`、`set_loop(bool)` |
| 接入视频表面 | `set_video_output(widget)`，可以接入 Qt Multimedia 的视频输出控件 |

加载、缓冲和结束可用 `media_status_changed`、`buffer_progress_changed`、`ended` 订阅。播放状态、源、位置、时长、定位能力、音量、静音和倍速各有对应变更信号。读取和解码错误通过 `error_occurred(error, message)` 通知。

## 播放控制条

`MediaControls(controller)` 将播放器状态绑定到控件。拖动进度条时实时预览到达时间，松手后提交定位。切换媒体源会取消尚未提交的拖动。无法定位的流将禁用进度条，未知时长显示为 `—`。

音量实时更新，切换静音会保留原来的音量。倍速菜单提供 0.5× 至 2×，外部设置的倍速也会显示在按钮上。可通过 `show_volume=False` 或 `show_rate=False` 隐藏对应控件。

播放按钮在播放三角形与暂停双竖线之间逐帧插值。默认弹簧刚度 260、阻尼 26、质量 0.9，最长过渡 400 ms，支持从当前轮廓打断并逆转。`MediaControls(disable_animation=True)` 可即时切换。

## 弹性滑块

`hero_side_ui._shared.sliders.elastic_slider.ElasticSlider` 将前端弹性滑块转换成 QWidget。它与普通滑块共享值域、步进、格式化和主题轨道颜色，可直接用在音量、时间轴及其它单值交互中。

| 用途 | 参数和默认值 |
| --- | --- |
| 初始值与值域 | `value=None`、`default_value=50`、`min_value=0`、`max_value=100` |
| 方向与吸附 | `orientation="horizontal"`（支持 `"vertical"`）、`step=0`（连续取值） |
| 数值文本 | `value_position="top"`（另有 `"bubble"`、`"inside"`、`"none"`）、`value_formatter=None` |
| 起止内容 | `start_content` 和 `end_content` 默认是两枚音量图标，可以传图标名、`QWidget` 或 `None`。 `icon_placement="outside"`，轨道内用 `"inside"` |
| 刻度与填充 | `ticks=False`（也可传 `True` 或刻度序列）、`thumb=False`、`fill_from=None`（从最小值填充） |
| 轨道外观 | `thickness=6`、`active_thickness=12`、`radius=None`（跟随厚度）、`rest_opacity=0.7` |
| 弹性反馈 | `grow_on_hover=True`、`max_stretch=50`（像素上限，受可用空间限制）、`bounce=0.5` |
| 输入方式 | `jump_to_click=True`、`enable_wheel=False`。支持方向键、Page Up/Down、Home/End |
| 配色 | `track_color`、`range_color`、`icon_color`、`content_color` 默认跟随主题，`fill_content_color` 默认按填充色定对比色，`thumb_color="#FFFFFF"`（设为 `None` 跟随主题） |
| 控件配置 | `theme="auto"`、`is_disabled=False`、`disable_animation=False`、`accessible_name="滑块"` |

轨道内图标与文本在轨道厚度超过 14 px 后逐渐显示。常驻显示可用 `thickness=24`，`active_thickness` 可设得更厚。控件内的 QWidget 用于显示内容，外侧 QWidget 可保留原有交互。

`value_changed(value)` 实时通知变化，`change_end(value)` 在松手、键盘提交或滚轮停止约 200 ms 后通知。`set_value()` 只发出数值变化信号，`set_range()` 同时更新上下限。被禁用、隐藏或被 Qt 取消指针抓取时，`interaction_cancelled` 通知调用方取消预览。
