# Accordion 手风琴

基于 [HeroUI v2](https://heroui.com/) 设计风格的手风琴折叠面板组件。

由 `Accordion`（容器）和 `AccordionItem`（子项）组合使用，支持展开/收起动画、箭头指示器旋转、亮暗主题。

## 导入

```python
from hero_side_ui import Accordion, AccordionItem
```

## 基本用法

```python
accordion = Accordion()

accordion.add_item(AccordionItem(
    title="第一项",
    content_text="这里是折叠的内容",
))

accordion.add_item(AccordionItem(
    title="第二项",
    subtitle="带副标题",
    content_text="更多内容...",
))
```

---

## Accordion（容器）参数

| 参数             | 类型              | 默认值    | 说明                                                                                 |
| ---------------- | ----------------- | --------- | ------------------------------------------------------------------------------------ |
| `variant`        | `str`             | `"light"` | 外观变体，见 [variant 可选值](#variant-可选值)。                                     |
| `allow_multiple` | `bool`            | `False`   | 是否允许多项同时展开。单项模式会在子项发出展开信号时收起其他项。                     |
| `size`           | `str`             | `"md"`    | 尺寸档位，可选 `sm`、`md`、`lg`。                                                    |
| `radius`         | `str`             | `"md"`    | 圆角档位，可选 `none`、`sm`、`md`、`lg`。适用于 `shadow`、`bordered` 和 `splitted`。 |
| `theme`          | `str`             | `"auto"`  | `auto` 跟随 `ThemeProvider`，`light` 和 `dark` 分别固定为亮色和暗色。                |
| `show_divider`   | `bool`            | `True`    | 是否显示子项分割线。添加子项时会隐藏最后一项的分割线。`splitted` 通过间距分隔。      |
| `full_width`     | `bool`            | `True`    | `True` 时横向撑满可用宽度，`False` 时按内容宽度布局。                                |
| `parent`         | `QWidget \| None` | `None`    | Qt 父控件。                                                                          |

## AccordionItem（子项）参数

| 参数                     | 类型              | 默认值  | 说明                                                                                                  |
| ------------------------ | ----------------- | ------- | ----------------------------------------------------------------------------------------------------- |
| `title`                  | `str`             | `""`    | 标题文字。                                                                                            |
| `subtitle`               | `str`             | `""`    | 显示在标题下方，空字符串时隐藏。                                                                      |
| `content_widget`         | `QWidget \| None` | `None`  | 折叠区的自定义控件。与 `content_text` 同时传入时，优先使用控件。                                      |
| `content_text`           | `str`             | `""`    | 未传 `content_widget` 时，作为折叠区的纯文本内容。                                                    |
| `expanded`               | `bool`            | `False` | 初始是否展开。                                                                                        |
| `is_disabled`            | `bool`            | `False` | 是否以禁用状态创建子项。禁用时点击标题栏无法切换展开状态。                                            |
| `start_icon`             | `str \| None`     | `None`  | 标题左侧图标，可传内置图标名或 SVG 文件路径。                                                         |
| `end_icon`               | `str \| None`     | `None`  | 右侧指示器图标，可传内置图标名或 SVG 文件路径。`None` 使用默认箭头 `heroicons--chevron-right-solid`。 |
| `parent`                 | `QWidget \| None` | `None`  | Qt 父控件。通过 `Accordion.add_item()` 添加时，由容器接管。                                           |
| `disable_press_feedback` | `bool`            | `False` | 仅限关键字传入。`True` 关闭标题栏图标按下时的变淡效果。                                               |

---

## variant 可选值

| 值         | 说明         | 容器外观                   | 子项之间                                 |
| ---------- | ------------ | -------------------------- | ---------------------------------------- |
| `light`    | 极简（默认） | 透明，无边框无圆角         | 分割线分隔                               |
| `shadow`   | 卡片外观     | 主题内容底色、细边框、圆角 | 分割线分隔                               |
| `bordered` | 边框         | 透明背景 + 边框 + 圆角     | 分割线分隔                               |
| `splitted` | 独立卡片     | 透明容器                   | 每项使用主题内容底色和圆角，通过间距分隔 |

---

## 圆角

通过 `radius` 参数控制，仅 `shadow`/`bordered`/`splitted` 变体生效，`light` 始终无圆角。

| 值     | 像素        |
| ------ | ----------- |
| `none` | 0px         |
| `sm`   | 4px         |
| `md`   | 8px（默认） |
| `lg`   | 14px        |

也支持兼容写法 `no`、`small`、`medium`、`large`，分别对应表中的四档。

---

## 尺寸

| 值   | 标题字号 | 副标题字号 | 纯文本内容字号 | 指示器尺寸 |
| ---- | -------- | ---------- | -------------- | ---------- |
| `sm` | 13px     | 13px       | 13px           | 16px       |
| `md` | 16px     | 13px       | 13px           | 18px       |
| `lg` | 19px     | 13px       | 16px           | 20px       |

---

## 图标

`start_icon` 显示在标题左侧。`end_icon` 替换右侧默认箭头，替换后的图标也随展开和收起旋转。

可以使用内置图标名或 SVG 文件路径。

```python
# 内置图标名（从库的 resources/icons/ 加载）
AccordionItem(title="设置", start_icon="heroicons--chevron-right")

# 任意 SVG 文件路径
AccordionItem(title="收藏", start_icon="C:/project/icons/star.svg")

# 替换默认箭头为自定义图标
AccordionItem(title="自定义箭头", end_icon="C:/project/icons/plus.svg")
```

---

## 动画

动画封装在 `animation/collapse.py` 中，独立于组件可复用。

- **内容区展开**同时过渡高度（450ms，`OutCubic`）和透明度（350ms，`OutQuad`）。
- **内容区收起**同时过渡高度（400ms，`InOutCubic`）和透明度（250ms，`InQuad`）。
- **箭头旋转**使用 400ms 的 `OutCubic` 过渡，展开时顺时针旋转 90°。
- **标题栏默认按压反馈**会将两侧图标的透明度降至 0.7，松开时恢复。标题和副标题保持原色。

### 关闭按压反馈

`disable_press_feedback=True` 只关闭图标变淡。点击仍可切换状态，内容区和指示器照常播放动画。

```python
item = AccordionItem(
    title="素材",
    content_text="图片、模型和视频",
    disable_press_feedback=True,
)

item.set_disable_press_feedback(False)  # 恢复图标按压反馈
```

---

## 信号

| 信号                             | 参数   | 说明                                                                        |
| -------------------------------- | ------ | --------------------------------------------------------------------------- |
| `AccordionItem.expanded_changed` | `bool` | 调用展开或收起并启动过渡时发出目标状态，`True` 表示展开，`False` 表示收起。 |

---

## 动态方法

### Accordion

| 方法                            | 返回   | 说明                                                                   |
| ------------------------------- | ------ | ---------------------------------------------------------------------- |
| `add_item(item: AccordionItem)` | `None` | 追加子项，为它应用容器样式，并接入展开互斥逻辑。                       |
| `set_theme(theme: str)`         | `None` | 设置容器和已有子项的主题，可选 `auto`、`light`、`dark`。               |
| `set_variant(variant: str)`     | `None` | 切换容器和已有子项的外观变体。                                         |
| `set_size(size: str)`           | `None` | 修改已有子项的尺寸档位，并应用于之后添加的项。                         |
| `set_radius(radius: str)`       | `None` | 切换圆角档位，作用于当前变体的容器或独立卡片。                         |
| `set_full_width(v: bool)`       | `None` | `True` 时横向撑满，`False` 时按内容宽度布局。                          |
| `expand_all()`                  | `None` | 逐项请求展开。要保持所有子项同时展开，构造时设 `allow_multiple=True`。 |
| `collapse_all()`                | `None` | 收起所有子项。                                                         |

### AccordionItem

| 方法                                        | 返回   | 说明                                                                    |
| ------------------------------------------- | ------ | ----------------------------------------------------------------------- |
| `toggle()`                                  | `None` | 根据当前展开状态切换。                                                  |
| `expand()`                                  | `None` | 展开内容区，指示器转到 90°。                                            |
| `collapse()`                                | `None` | 收起内容区，指示器转回 0°。                                             |
| `is_expanded()`                             | `bool` | 返回展开状态。动画期间立即返回目标状态。                                |
| `set_title(text: str)`                      | `None` | 更新标题。                                                              |
| `set_subtitle(text: str)`                   | `None` | 更新副标题，传入空字符串时隐藏。                                        |
| `set_content(widget: QWidget)`              | `None` | 替换内容控件。子项接管新控件，并通过 Qt 的 `deleteLater()` 销毁原控件。 |
| `set_start_icon(icon_name: str)`            | `None` | 更新标题左侧图标，可传内置图标名或 SVG 文件路径。                       |
| `set_end_icon(icon_name: str)`              | `None` | 更新右侧指示器图标，可传内置图标名或 SVG 文件路径。                     |
| `set_disable_press_feedback(disable: bool)` | `None` | `True` 关闭图标按压反馈并立即恢复透明度，`False` 恢复反馈。             |

---

## 自定义内容

除了简单文本，可以放任何 QWidget 作为折叠内容：

```python
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget
from hero_side_ui import Button

content = QWidget()
content_layout = QVBoxLayout(content)
content_layout.addWidget(QLabel("这是自定义内容"))
content_layout.addWidget(Button("操作按钮", color="primary", size="sm"))

item = AccordionItem(
    title="带自定义内容的项",
    content_widget=content,
)
```

---

## 完整示例

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Accordion, AccordionItem

app = QApplication(sys.argv)

window = QWidget()
layout = QVBoxLayout(window)

accordion = Accordion(variant="bordered", radius="lg", theme="light")

accordion.add_item(AccordionItem(
    title="什么是 HeroSideUI？",
    content_text="PySide6 组件库，复刻 HeroUI v2 设计系统。",
))

accordion.add_item(AccordionItem(
    title="如何安装？",
    subtitle="使用 uv 包管理器",
    content_text="运行 uv sync 即可。",
))

accordion.add_item(AccordionItem(
    title="禁用项",
    content_text="这项被禁用了。",
    is_disabled=True,
))

layout.addWidget(accordion)
window.show()
sys.exit(app.exec())
```

---

## 示例文件

[examples/accordion/demo.py](../examples/accordion/demo.py) 展示四种变体和不同圆角，支持亮暗主题切换。
