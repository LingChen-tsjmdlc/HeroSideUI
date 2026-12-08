# AudioPlayer 音频播放器

`AudioPlayer` 是一个可嵌入 Qt 布局的音频播放卡片，适用于语音附件、导览、音频预览和本地音频文件。单源播放用 `source`。需要上一首、下一首、自动续播或自定义选曲菜单时，用 `playlist` 和 `AudioTrack`。

- [安装与最小示例](#安装与最小示例)
- [构造参数](#构造参数)
- [播放列表](#播放列表)
- [布局与八个插槽](#布局与八个插槽)
- [时间轴、音量与倍速](#时间轴音量与倍速)
- [运行时 API](#运行时-api)
- [信号](#信号)
- [Demo](#demo)

## 安装与最小示例

```bash
pip install "herosideui[media]"
```

`media` extra 安装 `PySide6-Addons>=6.12.0`，提供播放所需的 Qt Multimedia。创建播放器前先建立 `QApplication`。Qt 在后台加载媒体并选择播放后端，支持的格式和编解码器以目标平台的 Qt 发行包为准。播放流程无需额外配置 `ffmpeg` 命令行程序。

下面的示例可以在 HeroSideUI 仓库根目录运行。`examples/audio_player/assets/guide-0.ogg` 是仓库自带的示例音频，接入应用时换成自己的路径或媒体 URL。

```python
from pathlib import Path

from PySide6.QtWidgets import QApplication

from hero_side_ui import AudioPlayer, HeroSideUIProvider

app = QApplication([])
HeroSideUIProvider.setup(app)

player = AudioPlayer(
    Path("examples/audio_player/assets/guide-0.ogg"),
    title="高山湖畔",
    description="环湖步道语音导览",
    width=480,
    volume=0.65,
    show_previous=False,
    show_next=False,
)
player.error_occurred.connect(lambda error, message: print(error.name, message))
player.show()
app.exec()
```

初始音频由 Qt 异步加载，默认由用户点击播放。需要先接好信号再观察第一次加载时，先创建空播放器，连接 `media_status_changed`、`duration_changed` 和 `error_occurred` 等信号，再调用 `set_source()` 或 `set_playlist()`。

## 构造参数

`source` 可以按位置传入，其余参数均按名称传入。宽度和封面尺寸使用 Qt 逻辑像素，播放位置和时长使用毫秒。

### 来源与显示信息

| 参数          | 类型                                                                | 默认值 | 行为                                                                                    |
| ------------- | ------------------------------------------------------------------- | ------ | --------------------------------------------------------------------------------------- |
| `source`      | `str`、`os.PathLike[str]`、`QUrl` 或 `None`                         | `None` | 单源模式的本地路径或媒体 URL。相对路径以进程的工作目录解析。`None` 创建空播放器         |
| `title`       | `str` 或 `None`                                                     | `None` | 单源模式下顶部左侧的标题。空值时标题行隐藏                                              |
| `description` | `str` 或 `None`                                                     | `None` | 单源模式下标题下方的描述。只传描述也可以显示                                            |
| `cover`       | `str`、`os.PathLike[str]`、`QImage`、`QPixmap`、`QWidget` 或 `None` | `None` | 单源模式下顶部右侧的封面。字符串可为图片路径或图片 URL。传入 `QWidget` 可自定义封面内容 |
| `cover_size`  | `int`                                                               | `64`   | 内置图片封面的正方形边长，必须为正整数。自定义封面控件由自身的尺寸约束决定              |

### 播放与导航

| 参数              | 类型                             | 默认值  | 行为                                                                                |
| ----------------- | -------------------------------- | ------- | ----------------------------------------------------------------------------------- |
| `autoplay`        | `bool`                           | `False` | 是否在初次设置来源后请求播放。也作为直接调用 `set_source()` 时的默认策略            |
| `playlist`        | `Iterable[AudioTrack]` 或 `None` | `None`  | 按播放顺序提供曲目。传入列表时，媒体来源和显示信息从曲目读取                        |
| `start_key`       | `str` 或 `None`                  | `None`  | 初始曲目的键。省略时选第一首。必须与 `playlist` 一起使用，指定键必须存在            |
| `auto_advance`    | `bool`                           | `True`  | 当前曲目自然结束时，是否由播放器启动下一首。仅在播放列表中生效                      |
| `repeat_playlist` | `bool`                           | `False` | 允许列表首尾衔接。控制手动上下首的边界，开启自动续播时也允许从末尾播回开头          |
| `loop`            | `bool`                           | `False` | 循环当前的单一媒体，在列表中也可以使用。开启后当前曲目反复播放，优先于自动续播      |
| `can_go_previous` | `bool`                           | `False` | 单源模式下由调用方指定上一首是否可用。按下可用的内置按钮会发出 `previous_requested` |
| `can_go_next`     | `bool`                           | `False` | 单源模式下由调用方指定下一首是否可用。按下可用的内置按钮会发出 `next_requested`     |
| `volume`          | `float`                          | `1.0`   | 初始音量。有限值限制在 `0.0` 到 `1.0` 之间                                          |
| `muted`           | `bool`                           | `False` | 初始静音状态。静音期间仍保留设定音量                                                |
| `rate`            | `float`                          | `1.0`   | 初始播放倍速。`1.0` 为原速，须为正的有限值，实际支持范围取决于后端                  |

构造时请在单源和列表中选择一种。传入 `playlist` 后，`source`、`title`、`description` 和 `cover` 均应为 `None`。混用会抛出 `ValueError`。指定的 `start_key` 找不到时抛出 `KeyError`。

### 布局与外观

| 参数                | 类型                | 默认值      | 行为                                                                                             |
| ------------------- | ------------------- | ----------- | ------------------------------------------------------------------------------------------------ |
| `width`             | `int` 或 `None`     | `None`      | 固定宽度。省略时由外部布局分配。若同时指定上下限，固定宽度会限制到该区间                         |
| `min_width`         | `int` 或 `None`     | `None`      | 可选最小宽度                                                                                     |
| `max_width`         | `int` 或 `None`     | `None`      | 可选最大宽度                                                                                     |
| `header_stretch`    | `Sequence[float]`   | `(1, 1, 1)` | 顶部左、中、右三个分区的宽度权重。默认各占三分之一                                               |
| `controls_stretch`  | `Sequence[float]`   | `(2, 1, 2)` | 底部左、中、右三个分区的宽度权重。默认依次为 40%、20%、40%                                       |
| `radius`            | `str`               | `"lg"`      | 卡片圆角。`"none"` 为 0 px，`"sm"` 为 4 px，`"md"` 为 8 px，`"lg"` 为 14 px。其他值回退到 `"lg"` |
| `theme`             | `str`               | `"auto"`    | `"auto"` 跟随主题提供器，`"light"` 和 `"dark"` 指定外观                                          |
| `disable_animation` | `bool`              | `False`     | 关闭播放器内置的播放图标形变、时间数字滚动及播放控件的交互过渡                                   |
| `parent`            | `QWidget` 或 `None` | `None`      | Qt 父控件。嵌入现有窗口时也可通过布局接管父子关系                                                |

宽度值必须是 Qt 范围内的非负整数，并满足 `min_width <= max_width`。两组宽度权重都要求恰好三个正的有限数。权重会按比例分配，因此 `(4, 2, 4)` 与 `(2, 1, 2)` 的含义相同。

### 插槽参数

| 参数              | 类型                | 默认值 | 插入位置                           |
| ----------------- | ------------------- | ------ | ---------------------------------- |
| `header_left`     | `QWidget` 或 `None` | `None` | 顶部左侧，在标题和描述上方         |
| `header_center`   | `QWidget` 或 `None` | `None` | 顶部中间，水平居中                 |
| `header_right`    | `QWidget` 或 `None` | `None` | 顶部右侧，在封面左边               |
| `middle_left`     | `QWidget` 或 `None` | `None` | 时间轴和时间标签左边               |
| `middle_right`    | `QWidget` 或 `None` | `None` | 时间轴和时间标签右边               |
| `controls_left`   | `QWidget` 或 `None` | `None` | 底部左侧，在内置播放按钮组之后     |
| `controls_center` | `QWidget` 或 `None` | `None` | 底部中间，水平居中                 |
| `controls_right`  | `QWidget` 或 `None` | `None` | 底部右侧，在内置音量或倍速控件左边 |

### 内置控件显隐

「运行时名称」用于 `set_control_visible(name, visible)`。每个开关只影响对应的内置控件。

| 构造参数           | 类型   | 默认值  | 运行时名称      | 行为                                                                       |
| ------------------ | ------ | ------- | --------------- | -------------------------------------------------------------------------- |
| `show_title`       | `bool` | `True`  | `"title"`       | 是否显示有内容的标题                                                       |
| `show_description` | `bool` | `True`  | `"description"` | 是否显示有内容的描述                                                       |
| `show_cover`       | `bool` | `True`  | `"cover"`       | 是否显示已设置的图片或自定义封面                                           |
| `show_play`        | `bool` | `True`  | `"play"`        | 是否显示播放／暂停按钮                                                     |
| `show_previous`    | `bool` | `True`  | `"previous"`    | 是否显示上一首按钮。能否点击由当前的导航状态决定                           |
| `show_next`        | `bool` | `True`  | `"next"`        | 是否显示下一首按钮。能否点击由当前的导航状态决定                           |
| `show_volume`      | `bool` | `True`  | `"volume"`      | 是否显示静音按钮和音量浮层                                                 |
| `show_progress`    | `bool` | `True`  | `"progress"`    | 是否显示进度轨道。可定位与否由媒体决定，部分未知时长的流会隐藏轨道         |
| `show_time`        | `bool` | `True`  | `"time"`        | 是否显示时间轴左右两侧的读数。正在加载或读取出错时，中间的状态提示仍可显示 |
| `show_rate`        | `bool` | `False` | `"rate"`        | 是否显示倍速菜单。音量可见时位于音量浮层中，音量隐藏时位于底部右侧         |

| 参数            | 类型                               | 默认值       | 行为                                                                                               |
| --------------- | ---------------------------------- | ------------ | -------------------------------------------------------------------------------------------------- |
| `end_time_mode` | `Literal["duration", "remaining"]` | `"duration"` | 时间轴右侧的读数模式。`"duration"` 显示总时长，`"remaining"` 显示剩余时间。其他值抛出 `ValueError` |

## 播放列表

### AudioTrack 曲目数据

`AudioTrack` 从 `hero_side_ui` 导入。用稳定的 `key` 标识曲目，用列表顺序决定上下首。同一个媒体文件可以在列表中出现多次，每条记录使用自己的键。

| 字段          | 类型                                                     | 默认值 | 用途                                                                               |
| ------------- | -------------------------------------------------------- | ------ | ---------------------------------------------------------------------------------- |
| `key`         | `str`                                                    | 必填   | 列表内唯一且非空的标识。移动位置、更新标题或替换来源时，可以沿用此键               |
| `source`      | `str`、`os.PathLike[str]` 或 `QUrl`                      | 必填   | 该曲目的媒体来源。本地文件是否存在、网络是否可达以及格式能否解码，由 Qt 加载时报告 |
| `title`       | `str` 或 `None`                                          | `None` | 选中此曲目后显示的标题                                                             |
| `description` | `str` 或 `None`                                          | `None` | 选中此曲目后显示的描述                                                             |
| `cover`       | `str`、`os.PathLike[str]`、`QImage`、`QPixmap` 或 `None` | `None` | 曲目自带的封面图片。为列表自定义封面控件时，可用 `header_right` 插槽并监听当前曲目 |

`AudioTrack` 字段构造后只读。更新某条记录可以用 `dataclasses.replace()` 创建新记录，再由 `set_playlist()` 提交。空键、重复键或空／无效媒体 URL 会触发 `ValueError`，曲目或字段类型错误会触发 `TypeError`。校验失败时保留原来的列表。

### 选曲、编辑和保留进度

- 构造时传 `start_key` 可以指定起始曲目。运行时调用 `set_playlist(tracks)`，会优先保留当前键；若该键已不存在，则选新列表第一首。`set_playlist(())` 清空列表并释放当前媒体。
- 当前曲目的键和媒体 URL 都相同时，重排列表、更改曲目标题或重复选择当前曲目会保留播放进度。换成不同键会从新曲目的开头播放，即使两条记录指向同一个文件。
- `remove_track(key)` 删除当前曲目时先找原位置之后的曲目。若删除的是末尾，就选前一首。删除最后一首会释放媒体并清空当前曲目。
- `set_source(path)` 退出内置播放列表，改为播放单一来源。应用自己管理队列时，可以继续通过 `set_navigation_enabled()` 和两个上下首请求信号控制切换。

### 手动切曲与自动播放

| 操作                                                     | 播放策略                                                                                                                     |
| -------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `AudioPlayer(source=...)` 或 `AudioPlayer(playlist=...)` | 遵循构造参数 `autoplay`，默认等待用户操作                                                                                    |
| `set_source(..., autoplay=None)`                         | 遵循构造时设置的 `autoplay`                                                                                                  |
| `set_playlist(..., autoplay=None)`                       | 当前没有媒体时使用构造时的 `autoplay`。已有媒体时，切曲前正在播放则新曲目继续播放，否则等待用户操作                          |
| `select_track(...)`、`previous_track()`、`next_track()`  | 默认沿用切曲前是否正在播放。可传 `autoplay=True` 立即播放，或传 `autoplay=False` 选中后等待。对当前曲目显式传 `False` 会暂停 |
| 当前曲目自然结束                                         | `auto_advance=True` 时自动播放下一首，播到最后一首是否返回开头由 `repeat_playlist` 决定                                      |

`repeat_playlist=True` 时，手动操作也能从末尾切到开头或从开头切到末尾。列表只有一首时，两个方向都不可用，同时开启自动续播可在自然结束后重播这首曲目。`loop=True` 让 Qt 循环当前曲目，手动切曲后仍沿用此设置。关闭单曲循环后，自动续播可在曲目自然结束时生效。用户暂停、停止或发生解码错误时，列表不会因此跳到下一首。

### 将播放列表接入自定义菜单

以下片段可放进最小示例，在 `player.show()` 前执行。菜单只负责展示和发出选择，列表编辑、内置上下首和自动续播都由播放器处理。先读取已有状态，再连接信号，可同时兼容构造时设置列表与稍后动态加载列表的用法。

```python
from PySide6.QtCore import QSignalBlocker

from hero_side_ui import AudioTrack, Button, Dropdown

menu = Dropdown(
    trigger=Button("播放列表", size="sm"),
    items=[],
    selection_mode="single",
    disallow_empty_selection=True,
    placement="bottom-end",
)


def sync_current_track(track):
    """同步菜单的选中曲目。"""
    with QSignalBlocker(menu):
        menu.set_selected_key(track.key if track else None)


def sync_playlist(tracks):
    """刷新可选曲目并同步当前项。"""
    with QSignalBlocker(menu):
        menu.set_items([{"key": track.key, "label": track.title or track.key} for track in tracks])
    sync_current_track(player.current_track())


def on_menu_selection(key):
    """切换到菜单选中的曲目。"""
    if key is not None:
        player.select_track(key)


player.set_slot("middle_right", menu)
player.set_control_visible("previous", True)
player.set_control_visible("next", True)
sync_playlist(player.playlist())
player.playlist_changed.connect(sync_playlist)
player.current_track_changed.connect(sync_current_track)
menu.selection_changed.connect(on_menu_selection)

assets = Path("examples/audio_player/assets")
player.set_playlist(
    [
        AudioTrack("lake", assets / "guide-0.ogg", title="高山湖畔"),
        AudioTrack("view", assets / "guide-1.ogg", title="山间观景台"),
        AudioTrack("coast", assets / "guide-2.ogg", title="海岸步道"),
    ],
    start_key="view",
)
```

## 布局与八个插槽

顶部三格占比分别由 `header_stretch` 控制，底部三格由 `controls_stretch` 控制。中间以时间轴为主体，两侧插槽按内容占宽，每侧最多用中间这一行宽度的三分之一。中间没有自定义控件时，时间轴使用这行的可用宽度。

每个插槽接收一个 `QWidget`。需要放多个操作时，把它们放进带布局的容器，再把容器传给插槽。插槽和内置控件可以同时显示。想隐藏单个内置操作时，使用对应的 `show_*` 参数，或运行时调用 `set_control_visible()`。

- 超宽内容在**指针所在的分区**内横向滚动。每格有独立视口和滚动位置。到达边界后，滚轮交给外层容器。
- 装入控件后，播放器按 Qt 父子关系管理它。调用 `set_slot(name, None)` 或替换控件时，旧控件隐藏并解除父子关系。需要以后重新挂载时，调用方应持有它的引用。
- 同一个控件只能占用一个插槽或封面位置。需要把一个控件移到别处时，先从原位置移除。播放器本身及其祖先控件也不能作为插槽内容。
- `AudioPlayer` 继承 `Card`。播放器以下列专用布局 API 管理各分区，普通卡片和 Qt 控件能力见 [Card 文档](card.md)。

```python
from hero_side_ui import Button

restart = Button("回到开头", size="sm")
restart.clicked.connect(lambda: player.seek(0))
player.set_slot("controls_left", restart)
player.set_header_stretch((2, 1, 1))
player.set_controls_stretch((2, 1, 2))
player.set_width_constraints(min_width=320, max_width=560)
```

`width=480` 可固定宽度。上例调用 `set_width_constraints(min_width=320, max_width=560)` 时省略了 `width`，因此原来的固定宽度被清除，布局可在新的上下限之间调整宽度。每次调用都完整设置这三个约束，省略的字段回到默认值。

## 时间轴、音量与倍速

### 时间轴

左侧显示已播时间，右侧默认显示总时长。达到一小时后使用时、分、秒格式。总时长未知时，右侧显示 `—`。设为 `end_time_mode="remaining"` 后，右侧显示带负号的倒数，例如 `−0:12`。剩余的零头秒向上取整，播放到末尾显示 `−0:00`。运行时可直接用 `set_end_time_mode()` 切换，拖动中也会按当前预览位置更新。

拖动进度条会立即预览时间，松手才提交定位。`position()` 和 `position_changed` 读取的是后端实际位置。只有媒体已知时长并支持定位时才可拖动。切换来源会清除上一段媒体的预览。

时间标签只滚动变化的数字。单个数字的滚动时长为 155 ms，多位进位时逐位错开 18 ms。快速拖动时，新目标会更新当前滚动，避免排队播放过时的时间。`disable_animation=True` 可以即时更新读数。

### 音量与静音

点击扬声器切换静音。悬停时优先在按钮左边打开音量浮层，两端分别显示低音量和高音量图标。拖动时，百分比提示跟随轨道的填充末端，松手后收起。键盘可以用 Tab 聚焦扬声器，再按上或下进入音量条，按 Esc 关闭浮层。

`set_volume(0.65)` 对应 65%。`set_muted(True)` 会保留设定音量，之后调用 `set_muted(False)` 恢复输出。通过 API 设置音量时静音状态独立保存。用户把浮层里的滑块调到大于 0 时，控件会自动解除静音。

### 倍速

`show_rate=True` 显示倍速菜单，提供 `0.5×`、`0.75×`、`1×`、`1.25×`、`1.5×`、`1.75×`、`2×`。隐藏倍速菜单时，仍可用 `set_rate()` 设置速度。API 接受正的有限数，后端按其支持的速率处理。

## 运行时 API

未列出返回值的方法用于更新状态，返回 `None`。播放、加载与定位以 Qt 后端的状态和信号为准。

### 来源与播放

| 方法                                                                             | 参数、返回值与行为                                                                                                          |
| -------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `set_source(source, *, title=None, description=None, cover=None, autoplay=None)` | 离开列表并设置单一来源，`None` 或空来源释放媒体。三个显示字段整体更新，省略的字段会清空。`autoplay=None` 使用构造默认值     |
| `source() -> QUrl`                                                               | 当前的媒体 URL。未设置媒体时返回空 `QUrl`。读取本地路径可以用 `source().toLocalFile()`                                      |
| `set_metadata(*, title=None, description=None, cover=None)`                      | 整体更新可见标题、描述和封面，省略的字段清空，不改变媒体或曲目记录。要持久更新列表中的显示信息，可以替换对应的 `AudioTrack` |
| `play()`                                                                         | 请求开始播放或从暂停位置继续                                                                                                |
| `pause()`                                                                        | 请求在当前位置暂停                                                                                                          |
| `stop()`                                                                         | 请求停止并将播放位置重置到开头，保留已选媒体和播放列表                                                                      |
| `toggle_playback()`                                                              | 当前正在播放时请求暂停，其余状态下请求播放                                                                                  |
| `is_playing() -> bool`                                                           | 读取后端是否处于播放状态                                                                                                    |

### 位置、时长与显示

| 方法                      | 参数、返回值与行为                                                                       |
| ------------------------- | ---------------------------------------------------------------------------------------- |
| `seek(position)`          | 按毫秒定位。当前媒体可定位时，传入负数会限制到 `0`，已知时长时超过结尾的值会限制到总时长 |
| `position() -> int`       | 后端的当前位置，单位为毫秒                                                               |
| `duration() -> int`       | 总时长，单位为毫秒。未知时返回 `0`                                                       |
| `is_seekable() -> bool`   | 读取后端当前是否允许定位                                                                 |
| `end_time_mode()`         | 返回 `"duration"` 或 `"remaining"`                                                       |
| `set_end_time_mode(mode)` | 切换右侧时间显示，支持 `"duration"` 和 `"remaining"`，无效值抛出 `ValueError`            |

### 音量、倍速与单曲循环

| 方法                 | 参数、返回值与行为                                                 |
| -------------------- | ------------------------------------------------------------------ |
| `volume() -> float`  | 读取设定音量，值在 `0.0` 到 `1.0` 之间。静音时仍返回保存的音量     |
| `set_volume(volume)` | 设置音量。有限值限制到 `0.0–1.0`，无穷大或 `NaN` 抛出 `ValueError` |
| `is_muted() -> bool` | 读取是否处于静音状态                                               |
| `set_muted(muted)`   | `True` 静音，`False` 解除静音。保留设定音量                        |
| `rate() -> float`    | 读取后端当前播放倍速                                               |
| `set_rate(rate)`     | 设置正的有限倍速。零、负数、无穷大和 `NaN` 抛出 `ValueError`       |
| `set_loop(enabled)`  | 开启或关闭当前媒体的单曲循环                                       |

### 列表查询、编辑与导航

| 方法                                                     | 参数、返回值与行为                                                                                                                |
| -------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `playlist() -> tuple[AudioTrack, ...]`                   | 返回按播放顺序排列的元组。单源模式返回空元组                                                                                      |
| `current_track()`                                        | 返回当前 `AudioTrack`。单源模式或没有曲目时返回 `None`                                                                            |
| `current_track_index()`                                  | 返回从零开始的索引。没有曲目时返回 `None`                                                                                         |
| `set_playlist(tracks, *, start_key=None, autoplay=None)` | 读取 iterable 并替换列表。可以传入元组、列表或生成器。显式指定的键找不到时抛出 `KeyError`，字段校验失败会保留旧状态               |
| `add_track(track, *, index=None)`                        | 插入曲目。省略 `index` 时追加，指定索引时有效范围为 `0` 至当前列表长度（含）。越界抛出 `IndexError`。空列表中加入第一首后会选中它 |
| `remove_track(key) -> AudioTrack`                        | 按键删除并返回被移除的记录。未知键抛出 `KeyError`                                                                                 |
| `move_track(key, index)`                                 | 将曲目移动到最终的零基索引。未知键抛出 `KeyError`，索引越界抛出 `IndexError`                                                      |
| `select_track(key, *, autoplay=None)`                    | 按键选曲。未知键抛出 `KeyError`                                                                                                   |
| `previous_track(*, autoplay=None) -> bool`               | 在列表中切到上一首，成功返回 `True`。没有相邻曲目或处于单源模式时返回 `False`                                                     |
| `next_track(*, autoplay=None) -> bool`                   | 在列表中切到下一首，成功返回 `True`。没有相邻曲目或处于单源模式时返回 `False`                                                     |
| `can_go_previous() -> bool`                              | 读取上一首是否可用。列表模式根据顺序和循环设置计算，单源模式返回调用方设定的状态                                                  |
| `can_go_next() -> bool`                                  | 读取下一首是否可用。列表模式根据顺序和循环设置计算，单源模式返回调用方设定的状态                                                  |
| `set_navigation_enabled(*, previous=None, next=None)`    | 设置单源模式的导航可用性，`None` 保留对应方向原值。使用内置列表时，实际可用性由列表计算                                           |
| `set_auto_advance(enabled)`                              | 设置是否在当前曲目自然播放结束后续播                                                                                              |
| `set_repeat_playlist(enabled)`                           | 设置列表能否从首尾衔接，并立即重新计算上下首可用性                                                                                |

单源模式下，调用 `set_navigation_enabled(next=True)` 后，点击内置按钮会发出 `next_requested`，直接调用 `next_track()` 则返回 `False`。在列表模式中，切换成功代表播放器已选中曲目并设置来源，可通过 `playback_state_changed` 确认媒体是否已经开始播放。

### 布局与显隐

| 方法                                                                   | 参数、返回值与行为                                                                                     |
| ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| `set_slot(name, widget)`                                               | 按插槽名追加、更换或移除组件，`widget=None` 移除。无效插槽、重复挂载或不允许的控件抛出 `ValueError`    |
| `set_header_stretch(weights)`                                          | 设置顶部左中右权重，要求三个正的有限数                                                                 |
| `set_controls_stretch(weights)`                                        | 设置底部左中右权重，要求三个正的有限数                                                                 |
| `set_width_constraints(*, width=None, min_width=None, max_width=None)` | 重新设置完整的宽度约束，省略的约束清除。非法值或上下限颠倒抛出 `ValueError`                            |
| `set_control_visible(name, visible)`                                   | 修改指定内置控件的显隐。运行时名称见「内置控件显隐」表，未知名称抛出 `ValueError`                      |
| `sizeHint() -> QSize`                                                  | Qt 布局使用的建议尺寸，建议宽度至少为 360 个逻辑像素。需要限制实际宽度时使用 `set_width_constraints()` |

## 信号

通过 `player.信号名.connect(回调)` 订阅。信号用于报告变化。初始化自己的界面时，可先用对应的查询方法拉取当前值。播放状态与媒体状态来自 `PySide6.QtMultimedia.QMediaPlayer`。

### 曲目与导航

| 信号                    | 回调参数                                     | 触发时机                                                                               |
| ----------------------- | -------------------------------------------- | -------------------------------------------------------------------------------------- |
| `playlist_changed`      | `tracks: tuple[AudioTrack, ...]`             | 列表内容或顺序变化。清空或退出列表时收到空元组                                         |
| `current_track_changed` | `track: AudioTrack` 或 `None`                | 当前曲目、曲目内容或当前索引变化。退出列表时收到 `None`                                |
| `navigation_changed`    | `can_go_previous: bool`、`can_go_next: bool` | 任一导航方向的可用性发生变化。可用于同步两个自定义按钮                                 |
| `previous_requested`    | 无                                           | 单源模式下，用户点击已启用的内置上一首。应用自行决定要加载的来源                       |
| `next_requested`        | 无                                           | 单源模式下，用户点击已启用的内置下一首。应用自行决定要加载的来源                       |
| `playlist_finished`     | 无                                           | 列表的最后一首自然播放结束，且本次不会自动回到第一首。手动停止、清空或加载失败不会触发 |

### 加载与播放状态

| 信号                      | 回调参数                                    | 触发时机                                                                         |
| ------------------------- | ------------------------------------------- | -------------------------------------------------------------------------------- |
| `source_changed`          | `source: QUrl`                              | 后端的媒体 URL 变化。两条曲目指向同一 URL 时，可用 `current_track_changed` 区分  |
| `playback_state_changed`  | `state: QMediaPlayer.PlaybackState`         | 播放、暂停或停止状态变化                                                         |
| `media_status_changed`    | `status: QMediaPlayer.MediaStatus`          | 媒体加载、缓冲、失效或到达文件末尾等状态变化                                     |
| `buffer_progress_changed` | `progress: float`                           | 缓冲进度变化，范围为 `0.0` 到 `1.0`                                              |
| `seekable_changed`        | `seekable: bool`                            | 后端报告的可定位能力变化                                                         |
| `position_changed`        | `position: int`                             | 实际播放位置变化，单位为毫秒。只拖动预览时以界面读数为准                         |
| `duration_changed`        | `duration: int`                             | 后端报告总时长变化，单位为毫秒                                                   |
| `ended`                   | 无                                          | 当前媒体自然到达结尾。列表自动续播会在该信号之后处理，可在回调中读取刚播完的曲目 |
| `error_occurred`          | `error: QMediaPlayer.Error`、`message: str` | 后端报告加载或播放错误。`message` 为后端提供的说明，可能为空                     |

### 音量与倍速

| 信号             | 回调参数        | 触发时机                            |
| ---------------- | --------------- | ----------------------------------- |
| `volume_changed` | `volume: float` | 设定音量变化，范围为 `0.0` 到 `1.0` |
| `muted_changed`  | `muted: bool`   | 静音状态变化                        |
| `rate_changed`   | `rate: float`   | 后端确认播放倍速发生变化            |

## Demo

在仓库根目录运行。

```bash
uv run --extra media python examples/audio_player/demo.py
```

- **语音导览**预载三个离线站点，初始选中第二首。点击「添加本地音频」可批量追加文件并同步菜单。「自动续播」「列表循环」「显示剩余时间」可以分别切换。
- **自定义插槽**默认关闭。顶部三个开关分别演示曲目序号、站点选择和封面显隐。中部两个开关分别演示小号播放按钮和播放列表菜单。底部三个开关分别演示回到开头、单曲循环和倍速菜单。
- **语音附件**使用单一来源，省略标题、描述和封面，隐藏上下首与音量按钮。适合用来对照单源和列表模式的布局。
