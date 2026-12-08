# VideoPlayer 视频播放器

`VideoPlayer` 可以嵌入 Qt 布局，用于播放本地视频、媒体流和视频预览。它和 `AudioPlayer` 共用播放控制器、进度条、音量浮层和播放／暂停按钮。

## 安装与运行

```bash
pip install "herosideui[media]"
```

`media` 安装 PySide6-Addons，由 Qt Multimedia 提供解码。支持的格式和编解码器取决于目标平台的 Qt 后端。播放器运行时无需启动外部 `ffmpeg` 命令。

在 HeroSideUI 仓库根目录运行以下示例。示例影片包含一条内嵌字幕轨道。

```python
from pathlib import Path

from PySide6.QtWidgets import QApplication

from hero_side_ui import HeroSideUIProvider, VideoPlayer

app = QApplication([])
HeroSideUIProvider.setup(app)
player = VideoPlayer(show_subtitles=True)
player.error_occurred.connect(lambda error, message: print(error.name, message))
sample = Path("examples/video_player/assets/mountain-sunrise.mkv")
player.set_source(sample, poster=sample.with_suffix(".jpg"))
player.resize(720, 405)
player.show()
app.exec()
```

`set_source()` 请求 Qt 异步加载来源。观察首次加载时，先创建空播放器并连接 `media_status_changed`、`duration_changed` 和 `error_occurred`，再设置来源。

## 控制条与交互

默认使用**画面浮层**。进度条和整排按钮一起浮在实际视频画面的底部。浮层渐变接近画面底缘时才逐渐加深，内置按钮和时间读数使用局部衬底。窄幅画面放不下按钮时，控制条可向播放器内的左右留边延伸。左边显示播放／暂停和时间，中间留给调用方，右边默认显示音量、倍速和全屏。

右侧在所有开关开启时保持**音量、倍速、字幕、设置、画中画、软件全屏、全屏**的顺序。字幕、设置、画中画和软件全屏默认隐藏，可分别启用。

- 画面浮层下，进度轨道通过填色区分未播放与已播放部分。拖动期间更新时间预览，拖动结束后才跳转实际播放位置。`position()` 读取的是后端位置。未知总时长时右侧显示 `—`，非可定位媒体禁用进度操作。
- 点击左侧时间读数可在当前位置直接输入，也可用 Tab 聚焦后按空格进入编辑。时间固定为分秒（`01:30`）或时分秒（`1:02:30`），格式按片长决定，冒号始终保留。数字位可逐位修改，空位显示为 `_`，粘贴需使用完整格式。按 Enter 跳转，按 Esc 或移开焦点取消。总时长保留在原位，未填完或超出片长时通过 `Tooltip` 提示。
- 音量、倍速、全屏等按钮的悬浮提示使用 HeroSideUI 的 `Tooltip`，配色随播放器主题变化。
- 画面浮层把控制条后方的画面局部降采样并做高斯模糊。模糊强度从上沿平滑加深，并与浮层一起淡入淡出。暂停时复用当前帧的模糊结果。固定控制条和收起的浮层不重算模糊。对性能敏感时可将 `overlay_blur_radius` 设为 `0`。
- 点击扬声器切换静音，悬停时打开音量条。键盘聚焦扬声器后，按上下方向键可进入音量条。设定音量与静音状态分别保存。
- 倍速与同排的图标按钮统一为 32 × 32 逻辑像素。菜单固定从按钮上方展开，可选 0.5× 至 2×。通过 `set_rate()` 设置的较长速率在按钮内缩略显示，悬停提示和无障碍名称保留完整读数。
- 设置按钮打开 Popover。默认内容用下拉选择控制画面填充，用开关控制单曲循环。可以换成包含任意 QWidget 的自定义内容。
- 画面浮层默认在鼠标进入播放器时淡入，离开时淡出。暂停和播放采用同一规则。拖动进度条、操作弹层或用键盘操作播放器时，控制条会保留。启用 `controls_placement="docked"` 可让控制条固定在视频下方。
- 内置控制条按钮统一使用 `color="default"` 和 `variant="flat"`。操作图标采用 Iconify 的 Lucide 图标，初次加载期间可用简短文字辨识。
- 视频画面获得焦点时，空格切换播放，左右键前后跳转 5 秒。焦点在播放器内时，`M` 切换静音，`F` 切换系统全屏，`Esc` 优先关闭内置浮层，其次退出全屏。

## 构造参数

`source` 可以按位置传入，其余参数按名称传入。尺寸为 Qt 逻辑像素，媒体时间和延时均用毫秒。

### 媒体与显示

| 参数            | 类型                                                     | 默认值       | 行为                                                |
| --------------- | -------------------------------------------------------- | ------------ | --------------------------------------------------- |
| `source`        | `str`、`os.PathLike[str]`、`QUrl` 或 `None`              | `None`       | 文件路径或媒体 URL，`None` 创建空播放器             |
| `poster`        | `str`、`os.PathLike[str]`、`QImage`、`QPixmap` 或 `None` | `None`       | 首个有效视频帧到达前的封面，可用本地图片或图片 URL  |
| `fit`           | `str`                                                    | `"contain"`  | `"contain"` 完整显示，`"cover"` 裁剪填满            |
| `autoplay`      | `bool`                                                   | `False`      | 设置来源后是否请求播放                              |
| `loop`          | `bool`                                                   | `False`      | 是否循环当前视频                                    |
| `volume`        | `float`                                                  | `1.0`        | 初始音量，有限值限制在 `0.0` 至 `1.0`               |
| `muted`         | `bool`                                                   | `False`      | 初始静音状态                                        |
| `rate`          | `float`                                                  | `1.0`        | 初始倍速，须为正的有限数                            |
| `end_time_mode` | `str`                                                    | `"duration"` | `"duration"` 显示总时长，`"remaining"` 显示剩余时间 |

### 布局与插槽

| 参数                  | 类型                | 默认值      | 行为                                                                                                     |
| --------------------- | ------------------- | ----------- | -------------------------------------------------------------------------------------------------------- |
| `controls_placement`  | `str`               | `"overlay"` | 内嵌控制条的位置。`"overlay"` 画面浮层，`"docked"` 画面下方固定                                          |
| `overlay_blur_radius` | `float`             | `20.0`      | 主播放器和画中画的浮层模糊半径，范围 0 至 64 逻辑像素。设 `0` 关闭模糊                                   |
| `auto_hide`           | `bool`              | `True`      | 主播放器和画中画的浮层随悬停显隐。传 `False` 可常驻显示                                                  |
| `hide_delay`          | `int`               | `0`         | 离开之后、开始淡出之前的额外等待毫秒数，必须是 Qt 定时器范围内的非负整数                                 |
| `controls_stretch`    | `Sequence[float]`   | `(2, 1, 2)` | 左、中、右三个正的有限权重，默认约为 40%、20%、40%                                                       |
| `controls_left`       | `QWidget` 或 `None` | `None`      | 追加在播放按钮和时间之后                                                                                 |
| `controls_center`     | `QWidget` 或 `None` | `None`      | 控制条中部，无内置操作                                                                                   |
| `controls_right`      | `QWidget` 或 `None` | `None`      | 追加在右侧的内置操作之前                                                                                 |
| `radius`              | `str`               | `"lg"`      | 实际视频、封面和内嵌播放器的圆角，支持 `"none"`、`"sm"`、`"md"`、`"lg"`。等比显示有留边时同样生效        |
| `theme`               | `str`               | `"auto"`    | 同时控制画面留边、字幕、浮层、固定控制条和内置菜单。可指定 `"light"` 或 `"dark"`，默认实时跟随主题提供器 |
| `disable_animation`   | `bool`              | `False`     | 关闭内置交互过渡、时间滚动和控制条淡入淡出                                                               |
| `parent`              | `QWidget` 或 `None` | `None`      | Qt 父控件                                                                                                |

每个插槽可挂载一个 QWidget。多个操作可先组合进带布局的容器。各分区独立横向滚动，鼠标在超宽的分区上滚轮即可查看更多。`set_slot(name, None)` 会隐藏旧控件并解除父子关系。打算重新挂载时，请保留它的引用。同一个控件只能挂载到一个分区。

控制条优先为内置按钮留出空间。右侧内置按钮在窄画面中按原有顺序换行。右侧自定义内容独立横向滚动，内置按钮固定在右端。

```python
from hero_side_ui import Button

restart = Button("回到开头", size="sm")
restart.clicked.connect(lambda: player.seek(0))
player.set_slot("controls_center", restart)
player.set_controls_stretch((2, 1, 3))
```

### 内置控件显隐

这些参数都是 `bool`。运行时用表中的名称调用 `set_control_visible(name, visible)`。

| 参数                       | 默认值  | 运行时名称              | 作用                                 |
| -------------------------- | ------- | ----------------------- | ------------------------------------ |
| `show_play`                | `True`  | `"play"`                | 播放／暂停                           |
| `show_time`                | `True`  | `"time"`                | 已播时间及总时长／剩余时间           |
| `show_progress`            | `True`  | `"progress"`            | 可拖动的进度轨道                     |
| `show_volume`              | `True`  | `"volume"`              | 音量按钮和对应浮层                   |
| `show_rate`                | `True`  | `"rate"`                | 独立倍速按钮和菜单                   |
| `show_subtitles`           | `False` | `"subtitles"`           | 字幕入口。媒体没有内嵌字幕轨道时禁用 |
| `show_settings`            | `False` | `"settings"`            | 可填入任意控件的设置 Popover 入口    |
| `show_picture_in_picture`  | `False` | `"picture_in_picture"`  | 画中画按钮                           |
| `show_software_fullscreen` | `False` | `"software_fullscreen"` | 软件全屏按钮                         |
| `show_fullscreen`          | `True`  | `"fullscreen"`          | 系统全屏按钮                         |

显隐开关控制入口。调用方仍可直接使用这些功能的 API，或从自定义插槽调用。

### 设置内容

| 参数               | 类型                | 默认值 | 行为                                                                                  |
| ------------------ | ------------------- | ------ | ------------------------------------------------------------------------------------- |
| `settings_content` | `QWidget` 或 `None` | `None` | 填入设置 Popover 的自定义根控件。默认内容由画面填充 `Select` 和循环播放 `Switch` 组成 |

`contain` 保留完整画面并按比例留边，`cover` 按比例填满画面并裁去超出的部分。需要增加其他操作时，可以把开关、下拉菜单、输入框等组合进 `PopoverContent`。

```python
from hero_side_ui import Button, Dropdown, PopoverContent, Switch

content = PopoverContent()
muted = Switch("静音", color="default", is_selected=player.is_muted())
muted.toggled.connect(player.set_muted)

fit_menu = Dropdown(
    trigger=Button("画面填充", variant="flat", color="default", size="sm"),
    items=[("contain", "完整显示"), ("cover", "裁剪填满")],
)
fit_menu.action.connect(player.set_fit)
content.layout().addWidget(muted)
content.layout().addWidget(fit_menu)
player.set_settings_content(content)
player.set_control_visible("settings", True)
```

设置 Popover 接管该 QWidget。替换内容时沿用 Popover 的销毁规则，旧内容会被释放。调用 `set_settings_content(None)` 重新构建默认内容，并读取播放器当前的画面填充和循环状态。

## 字幕、全屏与画中画

### 内嵌字幕

字幕默认关闭。打开字幕按钮的显示开关后，点击按钮可在第一条可用轨道和关闭之间切换。多语言轨道可以通过 `subtitle_tracks_changed` 更新自己的菜单，用 `set_subtitle_track(index)` 选择，`-1` 关闭。

`subtitle_tracks()` 返回 Qt 提供的 `QMediaMetaData` 元组。可以读取 `QMediaMetaData.Key.Title` 或 `QMediaMetaData.Key.Language`。字幕在画面中的位置会随浮层显隐调整。当前支持随媒体提供的内嵌字幕。

### 软件全屏与系统全屏

**软件全屏**在当前应用内容区扩大视频。HeroSideUI 的 `Window` 保留标题栏，`QMainWindow` 使用中央控件区。**系统全屏**使用独立的 Qt 全屏窗口。两种模式可以互相切换，退出后画面回到播放器原本的位置。全屏期间使用画面浮层控制条，并保留当前解码会话及播放位置。

### 画中画

画中画使用独立的 HeroSideUI `Window`。主窗口最小化或隐藏时，小窗继续显示并可操作，正在播放的视频继续播放。标题栏高 24 个逻辑像素，小窗可以移动和缩放。默认开启系统置顶，点击标题栏右侧的图钉可取消或重新开启。

图钉右侧的「退出画中画并返回播放器」会恢复原播放器所在的窗口、请求将它激活并关闭小窗。原窗口已最小化或隐藏时会重新显示，保留播放进度和播放／暂停状态。标题栏的关闭按钮用于单独关闭小窗。

进度条、播放／暂停、时间、音量和自定义插槽都浮在小窗画面的底部。内置图标按钮采用 24 个逻辑像素的边长，时间字号、轨道和边距也为小窗缩小。鼠标进入画面时控制条淡入，离开时淡出。拖动进度条、编辑时间或使用音量浮层时，控制条继续显示。画中画使用浮层布局，并共用 `auto_hide`、`hide_delay` 和 `overlay_blur_radius` 设置。

进度条位于按钮上方，播放／暂停和可编辑的时间在左，音量在右。悬停音量按钮打开音量条，点击按钮切换静音。两个画面共用解码器和播放会话，播放、定位、字幕和音量随同一状态更新。关闭小窗会保留当前播放会话。关闭或销毁播放器、调用 `set_source(None)` 或退出应用时，会释放小窗。

| 构造参数              | 默认值 | 用途                                              |
| --------------------- | ------ | ------------------------------------------------- |
| `pip_show_play`       | `True` | 显示左侧播放／暂停按钮                            |
| `pip_show_time`       | `True` | 显示左侧时间，末尾时间格式由 `end_time_mode` 决定 |
| `pip_show_progress`   | `True` | 显示按钮行上方的进度条                            |
| `pip_show_volume`     | `True` | 显示右侧音量和静音入口                            |
| `pip_controls_left`   | `None` | 在左侧内置操作之后追加自定义 `QWidget`            |
| `pip_controls_center` | `None` | 在中间追加自定义 `QWidget`                        |
| `pip_controls_right`  | `None` | 在右侧音量键之前追加自定义 `QWidget`              |

`show_picture_in_picture=True` 会在主控制条上显示小窗入口。也可以直接调用 `set_picture_in_picture(True)`。调用 `set_pip_control_visible()` 或 `set_pip_slot()` 可即时更新小窗，也可在打开前配置。插槽支持组合任意控件，请为主窗口和画中画分别创建 QWidget 实例。小窗关闭后会保留已配置的插槽，重新打开时自动挂回。

```python
from hero_side_ui import Button, VideoPlayer

restart = Button("回到开头", size="sm", variant="flat", color="default")
player = VideoPlayer(
    "clip.mp4",
    show_picture_in_picture=True,
    pip_controls_left=restart,
    pip_show_time=False,
)
restart.clicked.connect(lambda: player.seek(0))
player.set_pip_control_visible("time", True)
```

## 运行时 API

### 播放与定位

| 方法                                                | 行为                                                                                     |
| --------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| `set_source(source, *, poster=None, autoplay=None)` | 异步载入视频，省略封面时清空之前的封面。传 `None` 释放媒体。`autoplay=None` 使用构造选项 |
| `source()`                                          | 返回当前的 `QUrl`，无源时返回空 URL                                                      |
| `play()`                                            | 请求开始或继续播放                                                                       |
| `pause()`                                           | 请求暂停并保留位置                                                                       |
| `stop()`                                            | 停止并将位置重置到开头                                                                   |
| `toggle_playback()`                                 | 根据实际状态请求播放或暂停                                                               |
| `is_playing()`                                      | 返回后端是否正在播放                                                                     |
| `seek(position)`                                    | 按毫秒定位。可定位时会限制到时间范围内                                                   |
| `position()`                                        | 返回实际位置，单位为毫秒                                                                 |
| `duration()`                                        | 返回总时长，单位为毫秒，未知时为 `0`                                                     |
| `is_seekable()`                                     | 返回后端是否允许定位                                                                     |
| `volume()`                                          | 返回设定音量，范围为 `0.0` 至 `1.0`                                                      |
| `set_volume(volume)`                                | 更新音量，有限值限制到 `0.0` 至 `1.0`。非有限值抛出 `ValueError`                         |
| `is_muted()`                                        | 返回静音状态                                                                             |
| `set_muted(muted)`                                  | 更新静音状态并保存设定音量                                                               |
| `rate()`                                            | 返回后端当前倍速                                                                         |
| `set_rate(rate)`                                    | 请求正的有限倍速。其他值抛出 `ValueError`                                                |
| `set_loop(enabled)`                                 | 更新单曲循环，并同步设置菜单                                                             |

### 界面与窗口

| 方法                                     | 行为                                                                                                                                      |
| ---------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `set_poster(poster)`                     | 设置首帧之前的图片，或传 `None` 清空                                                                                                      |
| `fit()`                                  | 返回 `"contain"` 或 `"cover"`                                                                                                             |
| `set_fit(fit)`                           | 设置填充方式。未知值抛出 `ValueError`                                                                                                     |
| `controls_placement()`                   | 返回内嵌模式下的控制条位置                                                                                                                |
| `set_controls_placement(placement)`      | 切换 `"overlay"` 或 `"docked"`。未知值抛出 `ValueError`                                                                                   |
| `overlay_blur_radius()`                  | 返回浮层模糊半径，单位为逻辑像素                                                                                                          |
| `set_overlay_blur_radius(radius)`        | 调整主播放器和画中画浮层的高斯模糊，取值 0 至 64。传入 `0` 关闭，非法值抛出 `ValueError`                                                  |
| `radius()` / `set_radius(radius)`        | 读取或立即更新内嵌圆角档位，两种全屏模式使用直角，退出时恢复配置                                                                          |
| `set_auto_hide(enabled, *, delay=None)`  | 设置主播放器和画中画浮层是否自动隐藏。省略 `delay` 时保留原来的延时                                                                       |
| `reveal_controls()`                      | 主动提示控制条。鼠标和焦点在外时短暂显示，然后淡出                                                                                        |
| `controls_visible()`                     | 返回控制条是否处于可交互显示状态                                                                                                          |
| `set_control_visible(name, visible)`     | 更新单个内置控件的显隐。未知名称抛出 `ValueError`                                                                                         |
| `set_slot(name, widget)`                 | 追加、替换或摘出指定插槽的控件                                                                                                            |
| `set_controls_stretch(weights)`          | 设置主播放器和画中画的三段宽度权重                                                                                                        |
| `settings_content()`                     | 返回设置 Popover 的当前 QWidget                                                                                                           |
| `set_settings_content(widget)`           | 替换设置内容，传 `None` 恢复默认                                                                                                          |
| `end_time_mode()`                        | 返回右端时间显示的模式                                                                                                                    |
| `set_end_time_mode(mode)`                | 在主播放器和画中画切换总时长或剩余时间。未知值抛出 `ValueError`                                                                           |
| `subtitle_tracks()`                      | 返回当前媒体的内嵌字幕轨道元组                                                                                                            |
| `subtitle_track()`                       | 返回当前字幕索引，关闭时为 `-1`                                                                                                           |
| `set_subtitle_track(index)`              | 切换字幕轨道，`-1` 关闭。索引无效时抛出 `IndexError`                                                                                      |
| `fullscreen_mode()`                      | 返回 `"normal"`、`"software"` 或 `"system"`                                                                                               |
| `set_software_fullscreen(enabled)`       | 进入或退出软件全屏                                                                                                                        |
| `set_fullscreen(enabled)`                | 进入或退出系统全屏                                                                                                                        |
| `is_picture_in_picture()`                | 返回画中画是否已打开                                                                                                                      |
| `set_picture_in_picture(enabled)`        | 打开或关闭置顶小窗                                                                                                                        |
| `set_pip_control_visible(name, visible)` | 设置小窗内的 `"play"`、`"time"`、`"progress"` 或 `"volume"`。未知值抛出 `ValueError`                                                      |
| `set_pip_slot(name, widget)`             | 给小窗的 `"controls_left"`、`"controls_center"` 或 `"controls_right"` 追加控件，传 `None` 摘出。未知名称或控件重复挂载时抛出 `ValueError` |
| `sizeHint()`                             | 返回建议尺寸，默认建议宽度为 640 个逻辑像素                                                                                               |
| `heightForWidth(width)`                  | 返回给定宽度的建议高度，画面按 16:9 估算。下方固定模式另计控制条高度                                                                      |

## 信号

| 信号                         | 参数                         | 触发时机                             |
| ---------------------------- | ---------------------------- | ------------------------------------ |
| `source_changed`             | `QUrl`                       | 媒体来源变化                         |
| `playback_state_changed`     | `QMediaPlayer.PlaybackState` | 后端切换播放、暂停或停止             |
| `media_status_changed`       | `QMediaPlayer.MediaStatus`   | 媒体加载、缓冲、结束或失效等状态变化 |
| `position_changed`           | `int` 毫秒                   | 后端实际位置变化                     |
| `duration_changed`           | `int` 毫秒                   | 后端给出新的总时长                   |
| `seekable_changed`           | `bool`                       | 后端改变可定位性                     |
| `buffer_progress_changed`    | `float`                      | Qt 缓冲进度变化，范围为 0 到 1       |
| `volume_changed`             | `float`                      | 设定音量变化                         |
| `muted_changed`              | `bool`                       | 静音状态变化                         |
| `rate_changed`               | `float`                      | 后端报告新的倍速                     |
| `ended`                      | 无                           | 视频自然结束                         |
| `error_occurred`             | `QMediaPlayer.Error`、`str`  | 加载或播放发生错误                   |
| `subtitle_tracks_changed`    | `tuple[QMediaMetaData, ...]` | 后端报告可用字幕轨道变化             |
| `subtitle_track_changed`     | `int`                        | 当前字幕索引变化，`-1` 表示关闭      |
| `fullscreen_changed`         | `str`                        | 切换内嵌、软件全屏或系统全屏         |
| `picture_in_picture_changed` | `bool`                       | 打开或关闭小窗                       |
| `controls_visible_changed`   | `bool`                       | 浮层变为可交互显示或进入淡出状态     |
| `fit_changed`                | `str`                        | 在完整显示和裁剪填满之间切换         |
| `loop_changed`               | `bool`                       | 循环开关变化                         |

## Demo

```bash
uv run --extra media python examples/video_player/demo.py
```

默认载入「山间日出」。打开四个可选按钮开关，并把鼠标移到画面上，可以看到完整顺序。开启「设置」后，可切换「自定义设置内容」，查看带静音开关和时间显示菜单的 Popover。也能单独切换固定控制条、悬停显隐和倒数时间。三个插槽分别演示回到开头、章节跳转和循环操作，可通过「打开本地视频」测试自己的媒体文件。

在「画中画」一节打开小窗并点「最小化主窗口」。把鼠标移入小窗画面，就可以继续播放和定位。点图钉右侧的返回按钮可恢复主窗口，再分别切换小窗的四个内置控件，或打开「左中右自定义插槽」查看三个追加操作。
