# Toast —— 轻提示

`Toast` 是带图标、标题、描述与关闭按钮的轻提示卡片；全局入口 `add_toast()` 按宿主窗口懒建 `ToastProvider` 与 `ToastRegion`，由堆叠区管理方位、配额、折叠、倒计时与进出场动画。

## 本页内容

- [Toast —— 轻提示](#toast--轻提示)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [标题与描述](#标题与描述)
    - [语义级别与图标](#语义级别与图标)
    - [颜色](#颜色)
    - [变体圆角与阴影](#变体圆角与阴影)
    - [关闭按钮与附加内容](#关闭按钮与附加内容)
    - [超时与进度](#超时与进度)
    - [弹出方位](#弹出方位)
    - [堆叠配额与偏移](#堆叠配额与偏移)
    - [全局入口与队列管理](#全局入口与队列管理)
    - [动画与主题](#动画与主题)
    - [运行期更新卡片](#运行期更新卡片)
    - [直接使用卡片与堆叠区](#直接使用卡片与堆叠区)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [全局函数](#全局函数)
    - [add\_toast 与 Toast 构造参数](#add_toast-与-toast-构造参数)
    - [ToastProvider 与 ToastRegion 构造参数](#toastprovider-与-toastregion-构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

```python
from hero_side_ui import (
    Toast, ToastProvider, ToastRegion,
    add_toast, clear_toasts, close_toast, configure_toasts, get_toast_provider,
)
```

`Toast` 是单条卡片；`ToastProvider` 把堆叠区挂到某个顶层窗口并提供增删接口；`ToastRegion` 管理堆叠与折叠；`add_toast()` / `close_toast()` / `clear_toasts()` 是全局快捷函数，`configure_toasts()` 修改后续新建 provider 的默认配置，`get_toast_provider()` 取指定窗口的 provider。

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QWidget
from hero_side_ui import HeroSideUIProvider, add_toast

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
window.show()

key = add_toast(title="已保存", description="草稿已写入本地",
                severity="success", color="success", parent=window)

sys.exit(app.exec())
```

以下示例沿用这里创建的 `app`、`window` 与 `key`，并默认已导入本章列出的全部名称。

## 用法

### 标题与描述

`title` 与 `description` 默认为空字符串；标题单行省略，描述自动换行并让卡片高度随内容增长。`on_close` 是关闭时触发的回调。运行期可用 `set_title()` / `set_description()` 更新并请求外层重排。

```python
for title, desc in (("已保存", ""), ("上传完成", "文件已同步到云端"),
                    ("很长的标题会被截断处理", "描述区会自动换行，堆叠区会跟着重排")):
    add_toast(title=title, description=desc, parent=window)

add_toast(title="带回调", on_close=lambda: print("closed"), parent=window)
```

### 语义级别与图标

`severity` 取 `default` / `primary` / `secondary` / `success` / `warning` / `danger`，用于选取内置图标；`icon` 显式指定图标名时优先于内置图标；`hide_icon` 默认 `False` 隐藏图标；`is_loading` 默认 `False`，为 `True` 时以 `Spinner` 代替图标且不启动倒计时。运行期对应 `set_loading()` / `set_hide_icon()`。

```python
for s in ("default", "primary", "secondary", "success", "warning", "danger"):
    add_toast(title=f"severity={s}", severity=s, parent=window)

add_toast(title="自定义图标", icon="lucide--bell", parent=window)
add_toast(title="隐藏图标", hide_icon=True, parent=window)
add_toast(title="正在上传…", is_loading=True, timeout=0, parent=window)
```

### 颜色

`color` 默认 `"default"`，取 `default` / `foreground` / `primary` / `secondary` / `success` / `warning` / `danger`，决定卡片、图标与关闭按钮的配色。运行期用卡片的 `set_color()` 修改。

```python
for c in ("default", "foreground", "primary", "secondary", "success", "warning", "danger"):
    add_toast(title=c, color=c, parent=window)
```

### 变体圆角与阴影

`variant` 默认 `"flat"`，取 `flat` / `solid` / `bordered`；`radius` 默认 `"md"`，取 `none` / `sm` / `md` / `lg` / `full`；`shadow` 默认 `"sm"`，取 `none` / `sm` / `md` / `lg`。运行期用卡片的 `set_variant()` / `set_radius()` / `set_shadow()` 修改。

```python
for v in ("flat", "solid", "bordered"):
    add_toast(title=v, variant=v, parent=window)
for r in ("none", "sm", "md", "lg", "full"):
    add_toast(title=r, radius=r, parent=window)
for s in ("none", "sm", "md", "lg"):
    add_toast(title=s, shadow=s, parent=window)
```

### 关闭按钮与附加内容

`hide_close_button` 默认 `False`，为 `True` 时不显示关闭按钮，只能等超时、拖拽或程序化关闭；`end_content` 接收追加到卡片右侧的控件。运行期对应 `set_hide_close_button()` / `set_end_content()`。

```python
from PySide6.QtWidgets import QLabel
from hero_side_ui import Button

add_toast(title="没有关闭按钮", hide_close_button=True, timeout=3000, parent=window)
add_toast(title="附加文本", end_content=QLabel("刚刚"), parent=window)
undo = Button("撤销", size="sm", variant="flat")
add_toast(title="已删除 1 个文件", end_content=undo, timeout=0, parent=window)
```

### 超时与进度

`timeout` 默认 `None`（取预设值），单位是毫秒，非正数表示不自动关闭；`should_show_timeout_progress` 默认 `False`，为 `True` 时绘制倒计时进度覆层。运行期用 `start_countdown()` / `set_paused()` / `stop_countdown()` / `set_show_timeout_progress()` 控制倒计时。

```python
for ms in (None, 2000, 8000, 0):
    add_toast(title=f"timeout={ms}", timeout=ms,
              should_show_timeout_progress=True, parent=window)

card = get_toast_provider(window).card(key)
if card is not None:
    card.set_paused(True)
    card.set_paused(False)
    card.set_show_timeout_progress(True)
    card.stop_countdown()
    card.start_countdown()
```

### 弹出方位

`placement` 默认 `"bottom-right"`，取 `top-left` / `top-center` / `top-right` / `bottom-left` / `bottom-center` / `bottom-right`；`add_toast()` 传入合法方位会同步切换该 provider 的堆叠区方位。运行期用 provider 或 region 的 `set_placement()` 修改并重排。

```python
for p in ("top-left", "top-center", "top-right",
          "bottom-left", "bottom-center", "bottom-right"):
    add_toast(title=p, placement=p, color="primary", parent=window)

get_toast_provider(window).set_placement("bottom-right")
get_toast_provider(window).region.set_placement("top-right")
```

### 堆叠配额与偏移

`configure_toasts()` 修改后续新建 provider 的默认 `placement`、`max_visible_toasts`、`toast_offset` 与 `disable_animation`，不影响已存在的 provider；已存在的 provider 可用 `set_max_visible_toasts()` / `set_toast_offset()` 直接调整。超出可见配额的旧卡只是隐藏，鼠标移入堆叠区会展开全部。

```python
configure_toasts(placement="top-center", max_visible_toasts=5,
                 toast_offset=24, disable_animation=False)

provider = get_toast_provider(window)
provider.set_max_visible_toasts(3)
provider.set_toast_offset(0)
provider.set_placement("bottom-right")
for i in range(5):
    add_toast(title=f"第 {i + 1} 条", timeout=10000, parent=window)
print(provider.region.keys())
```

### 全局入口与队列管理

`add_toast()` 返回该条 toast 的 key；`close_toast(key)` 按 key 走退出动画关闭；`clear_toasts(window)` 关闭指定窗口（默认当前活动窗口）上的全部 toast；`get_toast_provider(window)` 取或创建 provider，其 `card(key)` 可取回卡片。

```python
k = add_toast(title="可关闭", timeout=0, parent=window)
close_toast(k)

provider = get_toast_provider(window)
provider.card(k)
provider.close(k)
provider.clear()
clear_toasts(window)
```

### 动画与主题

`disable_animation` 默认 `False`，关闭卡片进出场与位移动画；`theme` 默认 `"auto"`，取 `auto` / `light` / `dark`，`auto` 跟随全局 `ThemeProvider`。运行期用卡片的 `set_theme()` 与堆叠区的 `set_disable_animation()` 修改。

```python
for flag in (False, True):
    add_toast(title=f"disable_animation={flag}", disable_animation=flag, parent=window)

region = get_toast_provider(window).region
region.set_disable_animation(True)
region.set_disable_animation(False)
```

### 运行期更新卡片

取得卡片引用后，可改文案、结束加载、切换配色与外观，改动会触发卡片重排与堆叠区重算。

```python
card = get_toast_provider(window).card(key)
if card is not None:
    card.set_loading(False)
    card.set_title("上传完成")
    card.set_description("耗时已记录")
    card.set_color("success")
    card.set_variant("flat")
    card.set_radius("md")
    card.set_shadow("sm")
    card.set_hide_icon(False)
    card.set_hide_close_button(False)
    card.set_show_timeout_progress(True)
    card.set_theme("auto")
```

### 直接使用卡片与堆叠区

一般不自行构造，但可直接创建 `Toast`、`ToastRegion` 或 `ToastProvider`：`ToastProvider` 接收宿主窗口并挂上堆叠区，`ToastRegion.add(card)` 返回 key，`ToastProvider.add(**props)` 则直接从属性字典创建卡片并入队。

```python
provider = ToastProvider(window, placement="top-right", max_visible_toasts=3,
                         toast_offset=0, disable_animation=False,
                         toast_props={"color": "primary"})
k = provider.add(title="自建 provider", description="通过属性字典创建")
print(provider.placement, provider.region.keys(), provider.card(k))
provider.close(k)

region = ToastRegion(parent=window, placement="bottom-left")
card = Toast(title="自建卡片", description="交给 region 挂载", parent=window)
region.add(card)
```

## 状态、键盘与焦点

- 卡片标题与描述不可选，鼠标按下会进入拖拽闭环：按下、移动、释放分别发出 `drag_started`、`drag_moved`、`drag_finished`，超过阈值的甩出动作会请求关闭。
- 鼠标进入或离开卡片发出 `hover_changed`；悬停堆叠区会展开折叠的卡片并暂停倒计时，离开后延迟折叠。
- `timeout_reached` 在倒计时结束时请求外层走退出动画，`closed` 在点击关闭按钮时发出，两者都由堆叠区接住后移除卡片。
- `content_changed` 在文案或内容变化时请求堆叠区重排；折叠态只有最新一张卡片显示关闭按钮。
- `theme="auto"` 时卡片向 `ThemeProvider` 注册并响应全局亮暗广播。

## 行为与边界

- `add_toast()` 需要先有 `QApplication` 与可解析的宿主窗口：`parent` 显式指定优先，否则回退到活动窗口或第一个可见顶层窗口，找不到时 `get_toast_provider()` 抛 `RuntimeError`。
- 每个宿主窗口懒建一个 provider，随窗口销毁自动回收；卡片挂在宿主窗口上而非堆叠区子树内，保证关闭按钮与拖拽能收到真实鼠标事件。
- 超出 `max_visible_toasts` 的旧卡只隐藏、不销毁，隐藏的卡片照样倒计时；配额经整数转换并钳制为至少 `1`。
- `timeout` 非正数或处于加载态时不启动倒计时；`set_loading(False)` 后需自行决定何时恢复计时。
- `severity` 决定内置图标，`icon` 优先于它；`hide_icon` 隐藏图标，`is_loading` 用 `Spinner` 替换图标。
- `placement` 传入合法方位时同步切换堆叠区方位；`configure_toasts()` 只影响后续新建的 provider。
- `close_toast()` 通过 key 反查归属 provider，key 已失效时静默返回；`clear_toasts()` 对未创建 provider 的窗口不做任何事。
- `color="foreground"` 对卡片内的 `Button` 与 `Spinner` 回落到 `default`；卡片没有 `size` 属性。

## API

### 全局函数

| 函数                                                                               | 说明                             |
| ---------------------------------------------------------------------------------- | -------------------------------- |
| `add_toast(title, description, **props)`                                           | 弹一条 toast，返回 key           |
| `close_toast(key)`                                                                 | 按 key 关闭单条 toast            |
| `clear_toasts(window)`                                                             | 关闭指定窗口上的全部 toast       |
| `get_toast_provider(window)`                                                       | 取或创建指定窗口的 provider      |
| `configure_toasts(placement, max_visible_toasts, toast_offset, disable_animation)` | 修改后续新建 provider 的默认配置 |

### add_toast 与 Toast 构造参数

| 参数                           | 类型               | 默认值      | 说明                                    |
| ------------------------------ | ------------------ | ----------- | --------------------------------------- |
| `title`                        | `str`              | `""`        | 标题文本                                |
| `description`                  | `str`              | `""`        | 描述文本                                |
| `color`                        | `str`              | `"default"` | 语义色                                  |
| `variant`                      | `str`              | `"flat"`    | 外观变体                                |
| `radius`                       | `str`              | `"md"`      | 圆角档位                                |
| `shadow`                       | `str`              | `"sm"`      | 阴影档位                                |
| `severity`                     | `str \| None`      | `None`      | 语义级别，用于选取默认图标              |
| `icon`                         | `str \| None`      | `None`      | 自定义图标名，优先于 `severity`         |
| `hide_icon`                    | `bool`             | `False`     | 是否隐藏图标                            |
| `hide_close_button`            | `bool`             | `False`     | 是否隐藏关闭按钮                        |
| `end_content`                  | `QWidget \| None`  | `None`      | 卡片右侧附加控件                        |
| `timeout`                      | `int \| None`      | `None`      | 自动关闭毫秒数，非正数表示不自动关闭    |
| `should_show_timeout_progress` | `bool`             | `False`     | 是否绘制倒计时进度覆层                  |
| `is_loading`                   | `bool`             | `False`     | 是否以 `Spinner` 代替图标               |
| `on_close`                     | `Callable \| None` | `None`      | 关闭回调（仅 `Toast`）                  |
| `disable_animation`            | `bool`             | `False`     | 关闭进出场动画                          |
| `placement`                    | `str \| None`      | `None`      | 弹出方位，`Toast` 默认 `"bottom-right"` |
| `theme`                        | `str`              | `"auto"`    | `auto` / `light` / `dark`（仅 `Toast`） |
| `parent`                       | `QWidget \| None`  | `None`      | 宿主窗口                                |

`title` 与 `description` 为位置参数，其余为仅关键字参数。

### ToastProvider 与 ToastRegion 构造参数

| 类              | 参数                                                                   | 默认值             | 说明                                |
| --------------- | ---------------------------------------------------------------------- | ------------------ | ----------------------------------- |
| `ToastProvider` | `window`                                                               | 必填               | 承载堆叠区的顶层窗口                |
| `ToastProvider` | `placement`、`max_visible_toasts`、`toast_offset`、`disable_animation` | 同全局默认配置     | 堆叠区初始配置                      |
| `ToastProvider` | `toast_props`                                                          | `None`             | 追加到每条 toast 的默认属性字典     |
| `ToastRegion`   | `parent`                                                               | `None`             | 宿主窗口，`None` 时作为独立顶层窗口 |
| `ToastRegion`   | `placement`、`max_visible_toasts`、`toast_offset`、`disable_animation` | 同 `ToastProvider` | 堆叠与动画配置                      |

### 公共方法

| 方法                                                                                                                        | 所属类          | 说明                     |
| --------------------------------------------------------------------------------------------------------------------------- | --------------- | ------------------------ |
| `add(**props)` / `card(key)` / `close(key)` / `clear()`                                                                     | `ToastProvider` | 队列增删与卡片读取       |
| `set_placement(p)` / `set_max_visible_toasts(count)` / `set_toast_offset(offset)`                                           | `ToastProvider` | 堆叠配置                 |
| `region` / `placement`                                                                                                      | `ToastProvider` | 堆叠区与当前方位（属性） |
| `add(card, key)` / `dismiss(key)` / `clear()` / `keys()` / `card(key)`                                                      | `ToastRegion`   | 卡片挂载、移除与查询     |
| `set_placement(p)` / `set_max_visible_toasts(count)` / `set_toast_offset(offset)` / `set_disable_animation(disable)`        | `ToastRegion`   | 堆叠与动画配置           |
| `placement` / `showEvent(event)` / `eventFilter(obj, event)`                                                                | `ToastRegion`   | 方位属性与宿主事件       |
| `set_title(s)` / `set_description(s)` / `set_end_content(w)` / `set_loading(loading)`                                       | `Toast`         | 内容与加载态             |
| `set_color(c)` / `set_variant(v)` / `set_radius(r)` / `set_shadow(s)` / `set_theme(t)`                                      | `Toast`         | 外观档位与主题           |
| `set_hide_icon(hide)` / `set_hide_close_button(hide)` / `set_show_timeout_progress(show)` / `set_folded(folded)`            | `Toast`         | 显隐与进度开关           |
| `start_countdown()` / `set_paused(paused)` / `stop_countdown()`                                                             | `Toast`         | 倒计时控制               |
| `set_opacity(value)` / `set_width_inset(inset)` / `animate_width_inset(target)` / `sync_height()` / `set_placement(p)`      | `Toast`         | 进出场与折叠几何         |
| `set_pad_override(pad)` / `own_pad()` / `pad_top()` / `pad_bottom()` / `pad_left()` / `content_height()`                    | `Toast`         | 阴影留白与内容高度       |
| `sizeHint()` / `resizeEvent(event)` / `paintEvent(event)`                                                                   | `Toast`         | 尺寸建议与自绘           |
| `enterEvent(event)` / `leaveEvent(event)` / `mousePressEvent(event)` / `mouseMoveEvent(event)` / `mouseReleaseEvent(event)` | `Toast`         | 悬停与拖拽事件           |

### 信号

| 信号              | 载荷                 | 触发时机                           |
| ----------------- | -------------------- | ---------------------------------- |
| `closed`          | —                    | 点击关闭按钮时                     |
| `timeout_reached` | —                    | 倒计时结束时，请求外层走退出动画   |
| `hover_changed`   | `bool`               | 鼠标进入或离开卡片时               |
| `drag_started`    | —                    | 拖拽开始时                         |
| `drag_moved`      | `int`, `int`         | 拖拽移动时，载荷为位移             |
| `drag_finished`   | `int`, `int`, `bool` | 拖拽结束时，载荷为位移与是否应关闭 |
| `content_changed` | —                    | 文案或内容变化时，请求堆叠区重排   |

### 可选值

| 档位表      | 取值                                                                                       |
| ----------- | ------------------------------------------------------------------------------------------ |
| `color`     | `default` / `foreground` / `primary` / `secondary` / `success` / `warning` / `danger`      |
| `variant`   | `flat` / `solid` / `bordered`                                                              |
| `radius`    | `none` / `sm` / `md` / `lg` / `full`                                                       |
| `shadow`    | `none` / `sm` / `md` / `lg`                                                                |
| `severity`  | `default` / `primary` / `secondary` / `success` / `warning` / `danger`                     |
| `placement` | `top-left` / `top-center` / `top-right` / `bottom-left` / `bottom-center` / `bottom-right` |
| `theme`     | `auto` / `light` / `dark`                                                                  |

## 运行示例

- [`examples/toast/demo.py`](../../examples/toast/demo.py)：语义级别、颜色与变体、圆角阴影、方位、超时进度、加载态、自定义图标、附加内容与堆叠折叠。
