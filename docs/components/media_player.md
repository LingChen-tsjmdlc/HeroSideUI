# AudioPlayer —— 音视频播放器

`AudioPlayer` 与 `VideoPlayer` 是嵌入 Qt 布局的媒体播放组件，共用 `PlaybackApi` 播放接口与 `MediaController`；`AudioTrack` 描述播放列表曲目。音视频功能依赖可选 extra。

## 本页内容

- [安装与导入](#安装与导入)
- [快速开始](#快速开始)
- [用法](#用法)
  - [媒体来源与显示信息](#媒体来源与显示信息)
  - [播放控制](#播放控制)
  - [进度与定位](#进度与定位)
  - [音量、静音与倍速](#音量静音与倍速)
  - [播放列表](#播放列表)
  - [列表导航与续播](#列表导航与续播)
  - [内置控件显隐](#内置控件显隐)
  - [内容插槽与权重](#内容插槽与权重)
  - [时间显示模式](#时间显示模式)
  - [宽度、圆角与主题](#宽度圆角与主题)
  - [视频画面与封面](#视频画面与封面)
  - [视频控制条与浮层](#视频控制条与浮层)
  - [字幕、全屏与画中画](#字幕全屏与画中画)
  - [信号与错误处理](#信号与错误处理)
  - [运行期更新](#运行期更新)
- [状态、键盘与焦点](#状态键盘与焦点)
- [行为与边界](#行为与边界)
- [API](#api)
- [运行示例](#运行示例)

## 安装与导入

音视频组件需要可选依赖，且使用前先创建 `QApplication`；全局主题由 `HeroSideUIProvider` 提供。

```bash
pip install "herosideui[media]"
```

```python
from hero_side_ui import AudioPlayer, AudioTrack, VideoPlayer
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import AudioPlayer, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
player = AudioPlayer("examples/audio_player/assets/guide-0.ogg",
                     title="高山湖畔", description="环湖步道语音导览",
                     width=480, volume=0.65)
player.error_occurred.connect(lambda error, message: print(error.name, message))
layout.addWidget(player)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 媒体来源与显示信息

`source` 是唯一位置参数，接受本地路径、URL、`QUrl` 或 `None`（空播放器）；`title` / `description` / `cover` 是单源模式的显示信息，`cover_size` 默认 64 是内置封面边长，`cover` 也可传自定义 `QWidget`。运行期用 `set_source()` / `set_metadata()` 更新。

```python
from PySide6.QtGui import QPixmap

layout.addWidget(AudioPlayer("examples/audio_player/assets/guide-0.ogg", title="导览"))
layout.addWidget(AudioPlayer("https://example.com/audio.mp3", description="远程音频"))
layout.addWidget(AudioPlayer(cover=QPixmap("cover.jpg"), cover_size=80))
player.set_source("examples/audio_player/assets/guide-1.ogg", title="第二站")
player.set_metadata("新标题", "新描述", None)
```

> 注意：传入 `playlist` 后，`source` / `title` / `description` / `cover` 必须为 `None`，混用抛 `ValueError`。

### 播放控制

`autoplay` 默认 `False`，`loop` 默认 `False`；`play()` / `pause()` / `stop()` / `toggle_playback()` / `is_playing()` 是共用播放接口，`set_source()` 时 `autoplay` 决定切源后是否请求播放。

```python
player.play()
print(player.is_playing(), player.source())
player.pause()
player.toggle_playback()
player.stop()
player.set_loop(True)
```

### 进度与定位

`position()` / `duration()` 以毫秒计，`seek()` 在 `is_seekable()` 为真时跳到指定位置；`show_progress` / `show_time` 控制进度条与时间读数显隐，`end_time_mode` 决定右侧显示总时长或剩余时间。

```python
player.position_changed.connect(lambda ms: print("position:", ms))
if player.is_seekable():
    player.seek(player.duration() // 2)
print(player.position(), player.duration())
```

### 音量、静音与倍速

`volume` 默认 1.0（0~1），`muted` 默认 `False`，`rate` 默认 1.0（正有限值，实际范围取决于后端）；`show_volume` / `show_rate` 控制对应按钮显隐。运行期用 `set_volume()` / `set_muted()` / `set_rate()`，静音期间保留设定音量。

```python
player.set_volume(0.5)
player.set_muted(True)
player.set_rate(1.5)
print(player.volume(), player.is_muted(), player.rate())
player.set_muted(False)
```

### 播放列表

`playlist` 接受 `AudioTrack` 序列，`start_key` 指定初始曲目（须与 `playlist` 同用）；`AudioTrack` 描述曲目来源与显示信息。运行期用 `set_playlist()` / `add_track()` / `remove_track()` / `move_track()` / `select_track()`，`playlist()` / `current_track()` / `current_track_index()` 查询。

```python
tracks = [
    AudioTrack(key="a", source="examples/audio_player/assets/guide-0.ogg",
               title="高山湖畔", description="环湖步道语音导览"),
    AudioTrack(key="b", source="examples/audio_player/assets/guide-1.ogg",
               title="山间观景台"),
]
p = AudioPlayer(playlist=tracks, start_key="a", autoplay=False)
p.current_track_changed.connect(lambda t: print("track:", t))
layout.addWidget(p)
print(p.playlist(), p.current_track(), p.current_track_index())
p.add_track(AudioTrack(key="c", source="examples/audio_player/assets/guide-2.ogg"), index=1)
p.select_track("c")
p.move_track("c", 0)
p.remove_track("b")
```

### 列表导航与续播

`auto_advance` 默认 `True`（自然结束后播放下一首），`repeat_playlist` 默认 `False`（允许列表首尾衔接），`can_go_previous` / `can_go_next` 默认 `False`（单源模式下由调用方提供上下首）。运行期用 `previous_track()` / `next_track()` / `set_auto_advance()` / `set_repeat_playlist()` / `set_navigation_enabled()`。

```python
p.previous_requested.connect(lambda: print("previous"))
p.next_requested.connect(lambda: print("next"))
p.set_auto_advance(True)
p.set_repeat_playlist(True)
p.previous_track()
p.next_track(autoplay=False)
print(p.can_go_previous(), p.can_go_next())
```

### 内置控件显隐

`show_title` / `show_description` / `show_cover` / `show_play` / `show_previous` / `show_next` / `show_volume` / `show_progress` / `show_time` / `show_rate` 控制内置元素；运行期用 `set_control_visible(name, visible)` 独立切换，名称对应这些 `show_*` 参数去掉前缀。

```python
p = AudioPlayer(show_previous=False, show_next=False, show_rate=True)
p.set_control_visible("volume", False)
p.set_control_visible("cover", True)
layout.addWidget(p)
```

视频播放器另有 `show_subtitles` / `show_settings` / `show_picture_in_picture` / `show_fullscreen` / `show_software_fullscreen` 与 `pip_show_*` 系列，用 `set_control_visible()` / `set_pip_control_visible()` 切换。

### 内容插槽与权重

音频播放器有八个追加插槽：`header_left` / `header_center` / `header_right` / `middle_left` / `middle_right` / `controls_left` / `controls_center` / `controls_right`；`header_stretch` 默认 `(1, 1, 1)`、`controls_stretch` 默认 `(2, 1, 2)` 是三分区权重。运行期用 `set_slot(name, widget)` / `set_header_stretch()` / `set_controls_stretch()`。

```python
from PySide6.QtWidgets import QLabel

p = AudioPlayer(header_stretch=(2, 1, 1), controls_stretch=(2, 1, 2),
                header_left=QLabel("额外信息"), controls_right=QLabel("标签"))
p.set_slot("controls_right", QLabel("新标签"))
p.set_header_stretch((1, 2, 1))
layout.addWidget(p)
```

> 注意：权重按三个正有限数比例分配，因此 `(4, 2, 4)` 与 `(2, 1, 2)` 含义相同。

### 时间显示模式

`end_time_mode` 默认 `duration`（总时长），可取 `remaining`（剩余时间）；非法值抛 `ValueError`。运行期用 `set_end_time_mode()` / `end_time_mode()`。

```python
for mode in ("duration", "remaining"):
    layout.addWidget(AudioPlayer(end_time_mode=mode))
p.set_end_time_mode("remaining")
print(p.end_time_mode())
```

### 宽度、圆角与主题

`width` / `min_width` / `max_width` 控制宽度，`radius` 默认 `lg`，`theme` 取 `auto` / `light` / `dark`，`disable_animation` 关闭控件动画。运行期用 `set_width_constraints()` / `set_radius()` / `set_theme()`。

```python
layout.addWidget(AudioPlayer(width=480, radius="md"))
layout.addWidget(AudioPlayer(min_width=320, max_width=640, theme="dark"))
p.set_width_constraints(400, 320, 640)
```

> 注意：宽度值需满足 `min_width <= max_width`；`cover_size` 必须是正整数。

### 视频画面与封面

`VideoPlayer` 的 `poster` 是首帧之前的图片（路径 / URL / `QImage` / `QPixmap`），`fit` 取 `contain`（完整显示）或 `cover`（裁剪填满）；运行期用 `set_poster()` / `set_fit()` / `fit()`。

```python
for f in ("contain", "cover"):
    layout.addWidget(VideoPlayer("path/to/video.mp4", fit=f, poster="cover.jpg"))
v = VideoPlayer("path/to/video.mp4")
v.set_fit("cover")
print(v.fit())
```

### 视频控制条与浮层

`controls_placement` 取 `overlay`（画面浮层）或 `docked`（下方固定），`overlay_blur_radius` 默认 20.0（0~64），`auto_hide` 默认 `True`，`hide_delay` 默认 0，`controls_stretch` 默认 `(2, 1, 2)`。运行期用 `set_controls_placement()` / `set_overlay_blur_radius()` / `set_auto_hide()` / `set_controls_stretch()` / `reveal_controls()`。

```python
for placement in ("overlay", "docked"):
    layout.addWidget(VideoPlayer("path/to/video.mp4",
                                controls_placement=placement,
                                overlay_blur_radius=20.0, auto_hide=True))
v.set_auto_hide(True, delay=1000)
v.reveal_controls()
print(v.controls_placement(), v.overlay_blur_radius(), v.controls_visible())
```

### 字幕、全屏与画中画

`show_subtitles` 开启字幕按钮，`set_subtitle_track(index)` 选择内嵌字幕轨道（`-1` 关闭）；`set_fullscreen()` / `set_software_fullscreen()` 切换全屏，`set_picture_in_picture()` 打开或关闭可置顶小窗，`set_pip_slot()` / `set_pip_control_visible()` 定制画中画控制条。

```python
v = VideoPlayer("path/to/video.mp4", show_subtitles=True,
                show_picture_in_picture=True, show_fullscreen=True)
print(v.subtitle_tracks(), v.subtitle_track())
v.set_subtitle_track(0)
v.set_fullscreen(True)
v.set_picture_in_picture(True)
print(v.fullscreen_mode(), v.is_picture_in_picture())
```

### 信号与错误处理

播放状态、位置、时长、缓冲、音量、倍速、字幕、全屏与画中画都有对应信号；`error_occurred(object, str)` 携带 Qt 错误枚举与说明，`ended()` 在当前媒体结束时发出。

```python
player.playback_state_changed.connect(lambda state: print("state:", state))
player.media_status_changed.connect(lambda status: print("status:", status))
player.duration_changed.connect(lambda ms: print("duration:", ms))
player.buffer_progress_changed.connect(lambda p: print("buffer:", p))
player.error_occurred.connect(lambda error, message: print(error.name, message))
player.ended.connect(lambda: print("ended"))
```

> 注意：初始媒体由 Qt 异步加载，需要先连接信号再观察第一次加载结果；可以先创建空播放器、接好信号再 `set_source()`。

### 运行期更新

来源、播放状态、列表、控件、插槽与画面配置都能运行期修改。

```python
p.set_source("examples/audio_player/assets/guide-0.ogg", title="导览")
p.set_volume(0.8)
p.set_muted(False)
p.set_rate(1.25)
p.set_loop(False)
p.set_control_visible("progress", True)
p.set_end_time_mode("duration")
p.set_navigation_enabled(previous=True, next=True)
p.set_auto_advance(True)
p.set_repeat_playlist(False)
v.set_source("path/to/video.mp4")
v.set_controls_placement("docked")
v.set_settings_content(None)
v.set_end_time_mode("remaining")
v.set_loop(False)
v.set_picture_in_picture(False)
```

## 状态、键盘与焦点

- 共用 `PlaybackApi` 的播放/暂停/停止/定位与音量、静音、倍速读写；`is_seekable()` 决定能否 `seek()`。
- `position_changed` / `duration_changed` 以毫秒计，`buffer_progress_changed` 为 0~1，`volume_changed` 为 0~1。
- `playlist_changed(object)` 发新的有序曲目元组，`current_track_changed(object)` 发当前曲目（退出列表时为 `None`）；`navigation_changed(bool, bool)` 汇报上下首可用状态。
- 视频的 `controls_visible_changed(bool)` / `fit_changed(str)` / `loop_changed(bool)` / `fullscreen_changed(str)` / `picture_in_picture_changed(bool)` 汇报展示状态变化。
- `theme="auto"` 时跟随 `ThemeProvider`，全局亮暗切换会同步控制条、卡片与画面配色。

## 行为与边界

- 缺少可选依赖抛 `ImportError`；支持的格式与编解码器以目标平台的 Qt 发行包为准，播放流程无需额外 `ffmpeg` 命令行程序。
- `playlist` 与单源的 `source` / `title` / `description` / `cover` 互斥；`start_key` 必须与 `playlist` 同用，找不到时抛 `KeyError`。
- `volume` 限制在 0~1，`rate` 须为正有限值（实际支持范围取决于后端），`cover_size` 必须是正整数；权重须为三个正有限数。
- `auto_advance` 只在播放列表中生效；`repeat_playlist` 允许首尾衔接，`loop` 循环当前媒体且优先于自动续播。
- `playlist_finished()` 在最后一首自然播放结束且不会自动回到列表开头时发出。
- `end_time_mode` 非法值抛 `ValueError`；`overlay_blur_radius` 范围 0~64。
- `set_source()` 会退出播放列表并切换单一来源；`set_playlist()` 替换列表时可选 `start_key` / `autoplay`。
- `set_control_visible()` / `set_slot()` 的名称对应去掉 `show_` 前缀的内置控件与插槽参数。

## API

### AudioPlayer 构造参数

| 参数                                                   | 类型                           | 默认值                     | 说明                                                     |
| ------------------------------------------------------ | ------------------------------ | -------------------------- | -------------------------------------------------------- |
| `source`                                               | `MediaSource`                  | `None`                     | 本地路径 / URL / `QUrl`，唯一位置参数                    |
| `title` / `description`                                | `str \| None`                  | `None`                     | 单源模式的标题与描述                                     |
| `cover`                                                | `Cover`                        | `None`                     | 图片路径 / URL / `QImage` / `QPixmap` / 自定义 `QWidget` |
| `cover_size`                                           | `int`                          | `64`                       | 内置封面边长，须为正整数                                 |
| `width` / `min_width` / `max_width`                    | `int \| None`                  | `None`                     | 固定宽度与可选上下限                                     |
| `header_stretch`                                       | `Sequence[float]`              | `(1, 1, 1)`                | 顶部三分区权重                                           |
| `controls_stretch`                                     | `Sequence[float]`              | `(2, 1, 2)`                | 底部三分区权重                                           |
| `header_left` / `header_center` / `header_right`       | `QWidget \| None`              | `None`                     | 顶部三个追加插槽                                         |
| `middle_left` / `middle_right`                         | `QWidget \| None`              | `None`                     | 时间轴两侧追加插槽                                       |
| `controls_left` / `controls_center` / `controls_right` | `QWidget \| None`              | `None`                     | 控制区三个追加插槽                                       |
| `show_title` / `show_description` / `show_cover`       | `bool`                         | `True`                     | 标题、描述、封面显隐                                     |
| `show_play` / `show_previous` / `show_next`            | `bool`                         | `True`                     | 播放、上一首、下一首按钮                                 |
| `show_volume` / `show_progress` / `show_time`          | `bool`                         | `True`                     | 音量、进度条、时间读数                                   |
| `show_rate`                                            | `bool`                         | `False`                    | 倍速选项                                                 |
| `can_go_previous` / `can_go_next`                      | `bool`                         | `False`                    | 单源模式下调用方提供的上下首                             |
| `end_time_mode`                                        | `EndTimeMode`                  | `"duration"`               | `duration` / `remaining`                                 |
| `autoplay`                                             | `bool`                         | `False`                    | 切源时请求播放                                           |
| `playlist`                                             | `Iterable[AudioTrack] \| None` | `None`                     | 曲目序列                                                 |
| `start_key`                                            | `str \| None`                  | `None`                     | 初始曲目键                                               |
| `auto_advance` / `repeat_playlist` / `loop`            | `bool`                         | `True` / `False` / `False` | 自动续播、列表循环、单曲循环                             |
| `volume` / `rate`                                      | `float`                        | `1.0`                      | 初始音量与倍速                                           |
| `muted`                                                | `bool`                         | `False`                    | 初始静音                                                 |
| `radius`                                               | `str`                          | `"lg"`                     | 卡片圆角档位                                             |
| `theme`                                                | `str`                          | `"auto"`                   | `auto` / `light` / `dark`                                |
| `disable_animation`                                    | `bool`                         | `False`                    | 关闭控件动画                                             |
| `parent`                                               | `QWidget \| None`              | `None`                     | Qt 父控件                                                |

除 `source` 外均为仅关键字参数。

### VideoPlayer 差异参数

| 参数                                                                        | 类型              | 默认值           | 说明                   |
| --------------------------------------------------------------------------- | ----------------- | ---------------- | ---------------------- |
| `poster`                                                                    | `Poster`          | `None`           | 首帧之前的封面         |
| `fit`                                                                       | `str`             | `"contain"`      | `contain` / `cover`    |
| `controls_placement`                                                        | `str`             | `"overlay"`      | `overlay` / `docked`   |
| `overlay_blur_radius`                                                       | `float`           | `20.0`           | 浮层高斯模糊半径，0~64 |
| `auto_hide` / `hide_delay`                                                  | `bool` / `int`    | `True` / `0`     | 浮层自动隐藏与延迟毫秒 |
| `controls_left` / `controls_center` / `controls_right`                      | `QWidget \| None` | `None`           | 控制区追加插槽         |
| `show_play` / `show_time` / `show_progress` / `show_volume` / `show_rate`   | `bool`            | `True`           | 内置控制按钮           |
| `show_subtitles` / `show_settings`                                          | `bool`            | `False`          | 字幕与设置菜单         |
| `settings_content`                                                          | `QWidget \| None` | `None`           | 自定义设置内容         |
| `show_picture_in_picture`                                                   | `bool`            | `False`          | 画中画入口             |
| `pip_show_play` / `pip_show_time` / `pip_show_progress` / `pip_show_volume` | `bool`            | `True`           | 画中画内置控件         |
| `pip_controls_left` / `pip_controls_center` / `pip_controls_right`          | `QWidget \| None` | `None`           | 画中画追加插槽         |
| `show_software_fullscreen` / `show_fullscreen`                              | `bool`            | `False` / `True` | 软件全屏与系统全屏入口 |

其余 `end_time_mode` / `autoplay` / `loop` / `volume` / `muted` / `rate` / `radius` / `theme` / `disable_animation` / `parent` 与 `AudioPlayer` 同名同义。

### 公共方法（共用播放接口）

| 方法                                                                                                                                                                            | 所属类                        | 说明                 |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- | -------------------- |
| `source()` / `play()` / `pause()` / `stop()` / `toggle_playback()` / `is_playing()`                                                                                             | `PlaybackApi`                 | 媒体源与播放控制     |
| `is_seekable()` / `position()` / `duration()` / `seek(position)`                                                                                                                | `PlaybackApi`                 | 定位与毫秒读数       |
| `volume()` / `set_volume(volume)` / `is_muted()` / `set_muted(muted)` / `rate()` / `set_rate(rate)`                                                                             | `PlaybackApi`                 | 音量、静音与倍速     |
| `set_source(...)` / `set_metadata(...)` / `set_loop(enabled)`                                                                                                                   | `AudioPlayer`                 | 切源、显示信息与循环 |
| `playlist()` / `current_track()` / `current_track_index()` / `set_playlist(...)` / `add_track(...)` / `remove_track(key)` / `move_track(key, index)` / `select_track(key, ...)` | `AudioPlayer`                 | 播放列表管理         |
| `previous_track(...)` / `next_track(...)` / `can_go_previous()` / `can_go_next()` / `set_navigation_enabled(...)`                                                               | `AudioPlayer`                 | 列表导航             |
| `set_auto_advance(enabled)` / `set_repeat_playlist(enabled)`                                                                                                                    | `AudioPlayer`                 | 续播与列表循环       |
| `set_control_visible(name, visible)` / `set_slot(name, widget)` / `set_end_time_mode(mode)` / `end_time_mode()`                                                                 | `AudioPlayer`                 | 控件、插槽与时间显示 |
| `set_header_stretch(weights)` / `set_controls_stretch(weights)` / `set_width_constraints(...)`                                                                                  | `AudioPlayer`                 | 权重与宽度           |
| `set_poster(poster)` / `set_fit(fit)` / `fit()` / `set_controls_placement(placement)` / `set_overlay_blur_radius(radius)` / `set_auto_hide(...)` / `reveal_controls()`          | `VideoPlayer`                 | 画面与控制条         |
| `set_control_visible(name, visible)` / `set_controls_stretch(weights)` / `set_settings_content(widget)` / `set_end_time_mode(mode)`                                             | `VideoPlayer`                 | 视频控件与设置       |
| `subtitle_tracks()` / `subtitle_track()` / `set_subtitle_track(index)`                                                                                                          | `VideoPlayer`                 | 内嵌字幕轨道         |
| `fullscreen_mode()` / `set_fullscreen(enabled)` / `set_software_fullscreen(enabled)` / `is_picture_in_picture()` / `set_picture_in_picture(enabled)`                            | `VideoPlayer`                 | 全屏与画中画         |
| `set_pip_control_visible(name, visible)` / `set_pip_slot(name, widget)`                                                                                                         | `VideoPlayer`                 | 画中画控件与插槽     |
| `set_radius(radius)` / `set_theme(theme)`                                                                                                                                       | `AudioPlayer` / `VideoPlayer` | 圆角与主题           |

### 信号

| 信号                                                                                                              | 载荷                                     | 触发时机                                |
| ----------------------------------------------------------------------------------------------------------------- | ---------------------------------------- | --------------------------------------- |
| `previous_requested` / `next_requested`                                                                           | —                                        | 单源模式下请求上下首                    |
| `playlist_changed`                                                                                                | `object`                                 | 播放列表变化，发新曲目元组              |
| `current_track_changed`                                                                                           | `object`                                 | 当前曲目或索引变化，退出列表时为 `None` |
| `playlist_finished`                                                                                               | —                                        | 最后一首自然播放结束且不回到列表开头    |
| `navigation_changed`                                                                                              | `bool`, `bool`                           | 上下首可用状态变化                      |
| `source_changed`                                                                                                  | `QUrl`                                   | 媒体源切换                              |
| `playback_state_changed` / `media_status_changed`                                                                 | `object`                                 | Qt 播放/媒体状态变化                    |
| `position_changed` / `duration_changed`                                                                           | `qlonglong`                              | 位置与时长（毫秒）                      |
| `seekable_changed` / `buffer_progress_changed`                                                                    | `bool` / `float`                         | 定位能力与缓冲进度                      |
| `volume_changed` / `muted_changed` / `rate_changed`                                                               | `float` / `bool` / `float`               | 音量、静音与倍速                        |
| `ended`                                                                                                           | —                                        | 当前媒体播放结束                        |
| `error_occurred`                                                                                                  | `object`, `str`                          | Qt 错误枚举与说明                       |
| `subtitle_tracks_changed` / `subtitle_track_changed`                                                              | `object` / `int`                         | 视频字幕轨道变化                        |
| `fullscreen_changed` / `picture_in_picture_changed` / `controls_visible_changed` / `fit_changed` / `loop_changed` | `str` / `bool` / `bool` / `str` / `bool` | 视频展示状态变化                        |

### 相关类型与可选值

| 项                       | 取值 / 说明                                                        |
| ------------------------ | ------------------------------------------------------------------ |
| `AudioTrack`             | 曲目数据类型，含 `key` / `source` / `title` / `description` 等字段 |
| `end_time_mode`          | `duration` / `remaining`                                           |
| `fit`                    | `contain` / `cover`                                                |
| `controls_placement`     | `overlay` / `docked`                                               |
| `radius` / `theme`       | 圆角档位；`auto` / `light` / `dark`                                |
| `playback_state_changed` | Qt 播放状态枚举                                                    |

## 运行示例

- [`examples/audio_player/demo.py`](../../examples/audio_player/demo.py)：语音导览、播放列表、追加插槽与语音附件。
- [`examples/video_player/demo.py`](../../examples/video_player/demo.py)：视频画面、控制条、字幕、全屏与画中画。
- [`examples/media_player/demo.py`](../../examples/media_player/demo.py)：共享播放控制条与弹性滑块。
