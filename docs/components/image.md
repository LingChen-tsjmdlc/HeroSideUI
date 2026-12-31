# Image —— 图片

`Image` 是三层结构的图片组件：外层 wrapper 内的模糊副本、`Skeleton` 占位与圆角主图层；图源支持本地路径、Qt 资源、URL、`QPixmap` / `QImage`，阴影由公共阴影层绘制且不占布局。

## 本页内容

- [Image —— 图片](#image--图片)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [图源与备用图](#图源与备用图)
    - [宽高与自适应](#宽高与自适应)
    - [圆角](#圆角)
    - [阴影](#阴影)
    - [适配方式](#适配方式)
    - [模糊副本](#模糊副本)
    - [悬停放大](#悬停放大)
    - [加载态与骨架占位](#加载态与骨架占位)
    - [动画开关与去掉外层](#动画开关与去掉外层)
    - [加载信号与运行期更新](#加载信号与运行期更新)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [构造参数](#构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import Image
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import HeroSideUIProvider, Image

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)
img = Image(src="path/to/image.png", width=240, height=160, radius="lg")
img.loaded.connect(lambda: print("loaded"))
layout.addWidget(img)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 图源与备用图

`src` 接受本地路径、Qt 资源路径、http(s) URL、`QPixmap` / `QImage`；`fallback_src` 是加载失败时显示的备用图（同类型）。运行期用 `set_src()` 换源并重新加载。

```python
from PySide6.QtGui import QPixmap

layout.addWidget(Image(src="path/to/image.png"))
layout.addWidget(Image(src="https://example.com/photo.jpg"))
layout.addWidget(Image(src=QPixmap("photo.jpg")))
layout.addWidget(Image(src="https://invalid.example/broken.png",
                       fallback_src="path/to/backup.png"))
img.set_src("path/to/another.png")
```

> 注意：传了 `fallback_src` 时按 HeroUI 语义默认禁用 `Skeleton` 占位。

### 宽高与自适应

`width` / `height` 默认 `None`（按原图尺寸与比例展示）；只传一边时另一边按比例自适应。未传宽高且还未加载完成时使用占位尺寸。

```python
for w, h in ((120, 80), (200, 130), (240, None), (None, 160)):
    layout.addWidget(Image(src="path/to/image.png", width=w, height=h))
```

### 圆角

`radius` 取 `none` / `sm` / `md` / `lg` / `full`，默认 `lg`；`full` 按尺寸折算为胶囊/圆形。运行期用 `set_radius()`。

```python
for r in ("none", "sm", "md", "lg", "full"):
    layout.addWidget(Image(src="path/to/image.png", width=120, height=80, radius=r))
```

### 阴影

`shadow` 取 `none` / `sm` / `md` / `lg`，默认 `none`；阴影不占布局，`width` / `height` 就是图像可视尺寸。运行期用 `set_shadow()`。

```python
for s in ("none", "sm", "md", "lg"):
    layout.addWidget(Image(src="path/to/image.png", width=120, height=80, shadow=s))
```

> 注意：贴着父控件边缘的一侧阴影会被父控件裁掉，需要时给父容器留边距。

### 适配方式

`object_fit` 取 `cover` / `contain` / `fill` / `none` / `scale-down`，默认 `cover`，决定主图在可视尺寸内的缩放与裁剪。运行期用 `set_object_fit()`。

```python
for fit in ("cover", "contain", "fill", "none", "scale-down"):
    layout.addWidget(Image(src="path/to/image.png", width=160, height=100,
                           object_fit=fit))
```

### 模糊副本

`is_blurred` 默认 `False`，为 `True` 时叠加同图放大的模糊副本背景；`blur_amount` 默认 1.0 是模糊强度倍率，大于 1 加强、小于 1 减弱。运行期用 `set_is_blurred()` / `set_blur_amount()`。

```python
for amount in (0.5, 1.0, 2.0):
    layout.addWidget(Image(src="path/to/image.png", width=160, height=100,
                           is_blurred=True, blur_amount=amount))
```

### 悬停放大

`is_zoomed` 默认 `False`，开启后 hover 时放大；`zoom_factor` 默认 1.25（下限 1.0）是放大倍数。运行期用 `set_is_zoomed()` / `set_zoom_factor()`。

```python
for factor in (1.0, 1.25, 1.5):
    layout.addWidget(Image(src="path/to/image.png", width=160, height=100,
                           is_zoomed=True, zoom_factor=factor))
```

### 加载态与骨架占位

`is_loading` 默认 `False`，为 `True` 时强制显示 `Skeleton`；`disable_skeleton` 关闭骨架占位。加载完成发 `loaded()`，失败发 `failed()`；`status()` / `pixmap()` / `is_loading()` 读取状态，`set_is_loading()` / `set_disable_skeleton()` 运行期切换。

```python
img = Image(src="https://example.com/photo.jpg", width=200, height=140)
img.loaded.connect(lambda: print("loaded", img.status(), img.pixmap()))
img.failed.connect(lambda: print("failed", img.status()))
layout.addWidget(img)
layout.addWidget(Image(src="path/to/image.png", is_loading=True))
layout.addWidget(Image(src="path/to/image.png", disable_skeleton=True))
```

### 动画开关与去掉外层

`disable_animation` 关闭 zoom hover、淡入与骨架 shimmer 动画；`remove_wrapper` 默认 `False`，为 `True` 时去掉外层 wrapper，退化为单层图片（无 skeleton / zoom / blur / shadow 效果）。

```python
layout.addWidget(Image(src="path/to/image.png", width=160, height=100,
                       disable_animation=True))
layout.addWidget(Image(src="path/to/image.png", width=160, height=100,
                       remove_wrapper=True))
```

### 加载信号与运行期更新

图源、圆角、阴影、适配、模糊、放大与加载态都能运行期修改。

```python
img = Image(src="path/to/image.png")
img.set_src("path/to/another.png")
img.set_radius("full")
img.set_shadow("md")
img.set_object_fit("contain")
img.set_is_blurred(True)
img.set_blur_amount(1.5)
img.set_is_zoomed(True)
img.set_zoom_factor(1.3)
img.set_is_loading(False)
img.set_disable_skeleton(False)
print(img.is_loading(), img.status())
```

## 状态、键盘与焦点

- `loaded()` 在主图加载成功时发出，`failed()` 在加载失败时发出；`status()` 返回 `pending` / `loading` / `loaded` / `failed`，`pixmap()` 返回已加载主图。
- `enterEvent()` 在 `is_zoomed` 且已加载时播放放大补间，`leaveEvent()` 回落到原始倍数；`resizeEvent()` 按四向 margin 重新分配三层几何。
- `_RoundedImage.paintEvent()` 用圆角路径真裁剪后按 `object_fit` 与 zoom 绘制图像；`BlurredImage.event()` 在跨屏切换 DPI 后同步模糊强度。
- 组件是展示型 `QWidget`，无键盘焦点；`Skeleton` 占位在加载期间显示。

## 行为与边界

- 传了 `fallback_src` 时默认 `disable_skeleton=True`；备用图与主图走同一加载路径。
- 阴影由公共阴影层（兄弟控件）绘制，不占布局；`width` / `height` 就是图像可视尺寸，模糊副本留白另算。
- 未传宽高且未完成加载时使用占位尺寸；加载完成后按原图尺寸与比例展示。
- `zoom_factor` 下限 1.0，`blur_amount` 下限 0.0；`remove_wrapper=True` 时所有 wrapper 相关效果不可用。
- `disable_animation` 同时关闭 zoom hover、淡入与骨架 shimmer 动画。

## API

### 构造参数

| 参数                | 类型              | 默认值    | 说明                                                 |
| ------------------- | ----------------- | --------- | ---------------------------------------------------- |
| `src`               | `ImageSrc`        | `None`    | 本地路径 / Qt 资源 / URL / `QPixmap` / `QImage`      |
| `width`             | `int \| None`     | `None`    | 图像可视宽度，缺省按原图                             |
| `height`            | `int \| None`     | `None`    | 图像可视高度，缺省按原图                             |
| `radius`            | `str`             | `"lg"`    | `none` / `sm` / `md` / `lg` / `full`                 |
| `shadow`            | `str`             | `"none"`  | `none` / `sm` / `md` / `lg`                          |
| `object_fit`        | `str`             | `"cover"` | `cover` / `contain` / `fill` / `none` / `scale-down` |
| `is_blurred`        | `bool`            | `False`   | 叠加模糊副本背景                                     |
| `blur_amount`       | `float`           | `1.0`     | 模糊强度倍率，下限 0.0                               |
| `is_zoomed`         | `bool`            | `False`   | hover 时放大                                         |
| `zoom_factor`       | `float`           | `1.25`    | hover 放大倍数，下限 1.0                             |
| `is_loading`        | `bool`            | `False`   | 受控 loading，强制显示 `Skeleton`                    |
| `disable_skeleton`  | `bool`            | `False`   | 关闭 `Skeleton` 占位                                 |
| `disable_animation` | `bool`            | `False`   | 关闭 zoom / fade / shimmer 动画                      |
| `remove_wrapper`    | `bool`            | `False`   | 去掉外层 wrapper，退化为单层图片                     |
| `fallback_src`      | `ImageSrc`        | `None`    | 加载失败时的备用图                                   |
| `parent`            | `QWidget \| None` | `None`    | Qt 父对象                                            |

### 公共方法

| 方法                                                                                    | 所属类          | 说明               |
| --------------------------------------------------------------------------------------- | --------------- | ------------------ |
| `set_src(src)`                                                                          | `Image`         | 替换图源并重新加载 |
| `set_radius(r)` / `set_shadow(s)` / `set_object_fit(fit)`                               | `Image`         | 外观档位           |
| `set_is_zoomed(v)` / `set_zoom_factor(v)`                                               | `Image`         | 悬停放大配置       |
| `set_is_blurred(v)` / `set_blur_amount(amount)`                                         | `Image`         | 模糊副本配置       |
| `set_is_loading(loading)` / `is_loading()` / `set_disable_skeleton(v)`                  | `Image`         | 加载态与骨架       |
| `status()` / `pixmap()`                                                                 | `Image`         | 加载状态与主图     |
| `enterEvent(event)` / `leaveEvent(event)` / `resizeEvent(event)`                        | `Image`         | hover 与几何事件   |
| `set_source_pixmap(pm)` / `set_radius(r)` / `set_object_fit(fit)` / `paintEvent(event)` | `_RoundedImage` | 主图层绘制         |
| `set_source(pixmap)` / `set_blur_amount(amount)` / `event(event)`                       | `BlurredImage`  | 模糊副本图层       |

### 信号

| 信号     | 载荷 | 触发时机     |
| -------- | ---- | ------------ |
| `loaded` | —    | 主图加载成功 |
| `failed` | —    | 主图加载失败 |

### 可选值

| 档位表       | 取值                                                 |
| ------------ | ---------------------------------------------------- |
| `radius`     | `none` / `sm` / `md` / `lg` / `full`                 |
| `shadow`     | `none` / `sm` / `md` / `lg`                          |
| `object_fit` | `cover` / `contain` / `fill` / `none` / `scale-down` |
| `status()`   | `pending` / `loading` / `loaded` / `failed`          |

## 运行示例

- [`examples/image/demo.py`](../../examples/image/demo.py)：尺寸、圆角、阴影、hover 放大、模糊副本、适配方式、加载态、备用图与去掉外层。
