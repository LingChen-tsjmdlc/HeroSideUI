# Carousel 轮播组件

`Carousel` 在同一个视口中切换图片、卡片或其他 Qt 控件。页面是普通的 `QWidget`，可以包含按钮、输入框和滚动内容。

```python
from hero_side_ui import Carousel, Image

carousel = Carousel(
    [
        Image("cover.jpg", width=480, height=270, object_fit="contain"),
        Image("detail.jpg", width=480, height=270, object_fit="contain"),
    ],
    loop=True,
    radius="lg",
)
carousel.index_changed.connect(lambda index: print(f"当前第 {index + 1} 张"))
carousel.set_current_index(1, animate=False)
```

## 构造参数

| 参数                    | 默认值                | 说明                                                                                                                                                                                        |
| ----------------------- | --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `slides`                | `()`                  | 按顺序传入的 `QWidget`，允许创建空轮播。                                                                                                                                                    |
| `initial_index`         | `0`                   | 初始索引，从零开始。越界时取最近的有效索引。                                                                                                                                                |
| `orientation`           | `"horizontal"`        | `"horizontal"` 水平切页，`"vertical"` 垂直切页。                                                                                                                                            |
| `loop`                  | `False`               | 首尾相接。                                                                                                                                                                                  |
| `autoplay`              | `False`               | 创建后在满足播放条件时自动切页。                                                                                                                                                            |
| `show_playback_control` | `False`               | 悬停时显示顶部的播放和暂停按钮。可用于手动开启自动播放。                                                                                                                                    |
| `interval`              | `4000`                | 每页停留时间，以毫秒计，须为正数。                                                                                                                                                          |
| `pause_on_hover`        | `True`                | 鼠标位于轮播范围内时暂停计时。                                                                                                                                                              |
| `pause_on_focus`        | `True`                | 轮播或其子控件持有键盘焦点时暂停计时。                                                                                                                                                      |
| `draggable`             | `True`                | 允许从页面内可拖动区域发起鼠标手势。                                                                                                                                                        |
| `show_controls`         | `True`                | 指针进入轮播视口时，两侧箭头以 300 ms 淡入，离开时以 300 ms 淡出。                                                                                                                          |
| `controls_position`     | `"horizontal_center"` | 前后箭头的位置，见下方布局表。                                                                                                                                                              |
| `indicator`             | `"dots"`              | 视口内底部居中。支持带弹性切换的可点击圆点 `"dots"`、页码 `"counter"` 或隐藏 `"none"`。四页以内平直，从第五页起逐渐增加弧度。十二页以内显示全部圆点，超过十二页后由滚轮卷入和卷出部分圆点。 |
| `radius`                | `"md"`                | 视口圆角，支持 `"none"`、`"sm"`、`"md"`、`"lg"` 和长名 `"no"`、`"small"`、`"medium"`、`"large"`。                                                                                           |
| `transition`            | `"slide"`             | 切页效果。支持 `"slide"`、`"blur"`、`"scale"`、`"fade"`、`"spring"` 或自定义回调。                                                                                                          |
| `transition_duration`   | `300`                 | 一次切页的总时长，以毫秒计。设为零可立即切换。                                                                                                                                              |
| `blur_radius`           | `14.0`                | `"blur"` 的最大高斯模糊半径，范围为 0 到 32 个逻辑像素。                                                                                                                                    |
| `scale_factor`          | `0.95`                | `"scale"` 在平移阶段的缩放比例，范围为大于 0 到 1。                                                                                                                                         |
| `fade_opacity`          | `0.0`                 | `"fade"` 的最小不透明度，范围为 0 到 1。                                                                                                                                                    |
| `spring_strength`       | `1.0`                 | `"spring"` 的回弹强度，范围为 0.25 到 2。                                                                                                                                                   |
| `disable_animation`     | `False`               | 立即完成切页、拖动回弹和控件动画。                                                                                                                                                          |
| `theme`                 | `"auto"`              | 导航采用 `"auto"`、`"light"` 或 `"dark"`。页面自带的主题仍由各自控件决定。                                                                                                                  |
| `parent`                | `None`                | Qt 父控件。                                                                                                                                                                                 |

## 页面管理和信号

| 方法                                                                    | 行为                                                                       |
| ----------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| `count()`                                                               | 返回页面数量。                                                             |
| `current_index()`                                                       | 返回当前索引，空轮播返回 `-1`。                                            |
| `current_widget()`                                                      | 返回当前页面控件，空轮播返回 `None`。                                      |
| `set_current_index(index, *, animate=True)`                             | 选择页面。切换成功返回 `True`，越界或已处于该页时返回 `False`。            |
| `go_next()`、`go_previous()`                                            | 按逻辑顺序前后切换，并返回是否发生变化。                                   |
| `add_slide(widget)`                                                     | 在末尾加入页面。                                                           |
| `insert_slide(index, widget)`                                           | 插入页面。越界的索引会追加到末尾。                                         |
| `take_slide(index)`                                                     | 取出并隐藏页面，同时解除 Qt 父对象。越界返回 `None`。                      |
| `set_loop(loop)`、`set_indicator(indicator)`、`set_show_controls(show)` | 运行时修改导航选项。                                                       |
| `set_controls_position(position)`、`set_show_playback_control(show)`    | 调整箭头位置与播放按钮的可见性。                                           |
| `set_radius(radius)`                                                    | 运行时更新视口圆角，页面随视口裁切。                                       |
| `set_transition(transition)`、`set_transition_duration(duration)`       | 运行时设置下一次切页的效果和时长。                                         |
| `set_transition_options(...)`                                           | 按关键字修改指定动画参数，省略的参数保留原值。更新应用于下一次切页或手势。 |

Carousel 接管加入的页面。每个控件在同一个 Carousel 中只能出现一次。要在图库和轮播中同时显示同一张图，可以用同一个图源分别创建两个 `Image` 实例。取出页面后，调用方可以将它加入其他布局、重新显示或者释放。

增删其他页面时保留当前控件。移除当前页后优先选择后面的页面，移除末页时选择前一页。当前页或其索引改变时发出 `index_changed(index)`，清空时发送 `-1`。显式切页先发出 `index_changed(index)`，新页面落位时发出 `transition_finished(index)`。立即切换时，两个信号在同一次调用内发出。中途被其他操作替代的过渡不会发出完成信号。

## 导航按钮位置

`show_controls` 控制前进和后退箭头，`show_playback_control` 控制播放和暂停按钮。播放按钮固定在顶部居中，指示器固定在底部居中。

| `controls_position`   | 布局                               | 支持的轮播方向 |
| --------------------- | ---------------------------------- | -------------- |
| `"horizontal_top"`    | 两个箭头分居左上和右上             | 水平、垂直     |
| `"horizontal_center"` | 两个箭头分居左侧和右侧的中部，默认 | 水平、垂直     |
| `"horizontal_bottom"` | 两个箭头分居左下和右下             | 水平、垂直     |
| `"vertical_left"`     | 两个箭头在左侧上下排列             | 垂直           |
| `"vertical_right"`    | 两个箭头在右侧上下排列             | 垂直           |
| `"vertical_center"`   | 两个箭头在中间上下排列             | 垂直           |

启用垂直中箭头时，须同时设置 `indicator="none"` 和 `show_playback_control=False`。构造时传入冲突组合，或运行时通过 setter 产生冲突，都会直接抛出 `ValueError`。运行时校验通过后才修改控件。其他可共用同一排的组合会通过最小视口尺寸预留间距。垂直轮播使用上、下箭头。水平轮播在从右到左的界面中镜像。

## 切页动画

所有切页效果默认使用 300 ms，水平和垂直轮播都支持。`transition_duration` 只控制页面过渡，导航按钮和指示器有自己的动画时长。

| `transition` | 效果                                                                                                                                                              |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `"slide"`    | 默认沿轮播方向平移，结束前逐渐减速。                                                                                                                              |
| `"blur"`     | 离开页从清晰过渡到 `blur_radius` 并稍微淡出，进入页逐渐恢复清晰并稍微淡入。                                                                                       |
| `"scale"`    | 用前 25% 的时长将两页缩至 `scale_factor`，中间 50% 维持比例并平移，最后 25% 将进入页放回原尺寸。默认缩至 95%，300 ms 时分别为 75、150、75 ms。页面保留 `radius`。 |
| `"fade"`     | 保留默认平移，离开页从不透明渐变到 `fade_opacity`，进入页从该值渐变到完全不透明。                                                                                 |
| `"spring"`   | 目标页有轻微过冲并回弹，`spring_strength` 越大，回弹幅度越明显。                                                                                                  |

鼠标拖动时页面跟手移动，模糊、透明度和缩放随拖动进度实时变化。松手后从当前画面过渡到目标页，短拖动回到原页。选择 `"spring"` 时，松手后才播放弹簧回弹。自定义回调也会收到拖动进度，此时位移跟随鼠标，回调控制视觉效果。

连续点击、按方向键或在拖动松手后立即切页时，最新目标会接管当前画面。内置效果会承接当前运动，反向时先减速再转向。缩放过渡中途改目标时直接接上平移，目标已居中时直接恢复原尺寸。

也可以把函数传给 `transition`。函数接收归一化时间 `t`（0 到 1），返回 `CarouselTransitionFrame`。`position` 是位移进度，允许超过 1 以表现过冲。`scale` 同时作用于两页，范围为大于 0 到 1。`outgoing_opacity` 和 `incoming_opacity` 的范围为 0 到 1，两页各自的 `outgoing_blur` 和 `incoming_blur` 可取 0 到 32 个逻辑像素。除 `position` 外，属性都有静止状态的默认值。要自然落位，请让 `position` 从 0 到 1，让进入页最终恢复全尺寸、完全不透明和清晰。

```python
from hero_side_ui import Carousel, CarouselTransitionFrame


def soft_slide(t: float) -> CarouselTransitionFrame:
    return CarouselTransitionFrame(
        position=t * t * (3 - 2 * t),
        scale=1 - 0.32 * t * (1 - t),
        outgoing_opacity=1 - 0.45 * t,
        incoming_opacity=0.55 + 0.45 * t,
    )


carousel = Carousel(slides, transition=soft_slide, transition_duration=450)
```

## 拖动、键盘与尺寸

- 鼠标移动达到 Qt 的拖动起点阈值后，页面跟随指针。拖过视口切页轴的四分之一时松手可切页，短拖动会回到当前页。非循环首尾提供拖动阻尼。
- 页面上的按钮、可编辑控件、可选择文本和滚动区域保留各自的输入行为。可以在图片或卡片的空白区域发起拖动。
- Carousel 本身取得焦点时，水平模式用左右方向键，垂直模式用上下方向键。按 `Home` 或 `End` 可到达首尾。水平轮播在从右到左的界面中镜像。
- 切换中调整窗口大小时，按当前动画进度重新计算位置。页面遵循自身的最小和最大尺寸。超出视口的部分由视口裁剪。图片本身可以通过 `Image.object_fit` 调整适配方式。[Image 文档](image.md)
- 切页时，当前页胶囊先沿着指示带伸向目标圆点，随后收拢并轻微回弹。连续切页时从当前的位置和速度继续。五到十二页时，圆点随页数增加逐渐排成更明显的弧形，两端逐步缩小、变淡并保留完整的点击区域。
- 胶囊沿弧线切线转动，并按当前位置同步缩放和调整透明度。拖拽和回弹的每一帧均使用同一条弧线。
- 滚轮沿中心标记所在的弧线移动。离中心越远，圆点越小、越淡。关闭循环时，滚轮在首尾只展示实际存在的页面。开启循环时，圆点从另一端连续滚入。
- 手动拖动时，圆点指示器实时反映页面移动的比例，包括中途反向。松手后，指示器从当前进度过渡到实际落定的页面。
- 圆点在暗色主题下用深色玻璃，在亮色主题下用浅色玻璃。圆点、页码和悬停按钮都会随页面重绘更新背后的局部高斯模糊，按钮使用透明的 `flat`、`default` 变体。
- 页码模式下，变化的数字按位竖向滚动。前进向上滚，后退向下滚，保持分隔符及未变化的数字静止。关闭动画时立即显示目标页码。
- 视口通过 `radius` 裁切外轮廓。希望页面完全跟随视口圆角时，将页面本身的圆角设为 `"none"`。Demo 的图片和卡片均采用这一方式。

## 自动播放

`autoplay=True` 或 `set_autoplay(True)` 启用自动播放，`set_autoplay(False)` 停止播放。设置 `show_playback_control=True` 后，悬停时可用顶部按钮手动播放或暂停。指针离开后按钮淡出，开始和暂停图标在 200 ms 内交叉淡入淡出。`autoplay_changed(enabled)` 在自动播放开关状态改变时发出，可用它同步外部开关。

`play()` 开启或继续播放，`pause()` 暂停当前播放并保留继续播放的入口。`set_interval(ms)` 修改每页停留时间，`is_playing()` 查询自动切页计时器是否正在运行。

拖动、切页过渡、组件隐藏或禁用时会暂停计时。按构造参数，也可以在悬停或轮播内有焦点时暂停。条件恢复后重新开始一整轮计时。手动暂停后，通过 `play()` 恢复。两页起才提供切页和播放控件。非循环模式到达末页时停止计时，手动回到前面的页面后可继续播放。

自动轮播触发的切页会使用当前的 `transition`、`transition_duration` 和对应的效果参数。`interval` 是每页落位后的停留时间。下例会在每页停留 2.5 秒，再用 400 ms 淡入淡出切到下一页。

```python
carousel = Carousel(
    slides,
    loop=True,
    autoplay=True,
    show_playback_control=True,
    interval=2500,
    transition="fade",
    transition_duration=400,
    fade_opacity=0.25,
)
```

## 示例

```powershell
uv run .\examples\carousel\demo.py
```

- 「图片浏览」从本地图库读取四张照片，支持缩略图跳转、拖动、方向键和循环。「页码」开关可切换圆点与数字指示器。点击「+」从 Uapi 异步加载一张随机桌面壁纸，成功后追加并选中。加载失败可重新点击。点击「−」移除当前图片及其缩略图。
- 「项目卡片」演示垂直切页、卡片内部按钮、运行时增删页、自动播放和手动暂停。可以切换页码与圆点，或修改圆角档位。点击「查看轮盘」可立刻试用超过十二页的指示器。
- 两个示例页可以分别控制自动播放、播放按钮、箭头开关和箭头位置。项目卡片页可试用垂直排布和位置冲突提示。
- 顶部「切换动画」「时长 (ms)」和当前效果的数值输入作用于两个示例页。点击「预览切换」可在当前页对比五种预设和自定义回调。

[gallery.jpg](../examples/carousel/gallery.jpg) 使用内置 imagegen 生成并保存为 JPEG。生成提示词如下。

> Photorealistic contact sheet for an offline desktop photo-gallery demo. Four independent photographs in a precise 2-by-2 grid of equal rectangles, each panel a distinct widescreen landscape. Top left: turquoise alpine lake and a pine ridge. Top right: fog across a mountain forest at dawn. Bottom left: red sandstone desert at late afternoon. Bottom right: dark coastal cliffs with pale ocean surf. Crisp editorial travel photography and distinct natural color palettes. The dividing lines run exactly through the center, with hard edge-to-edge cuts, no frame, no gutters, no text, no logos, no watermark. Overall image aspect ratio 16:9.

</details>
