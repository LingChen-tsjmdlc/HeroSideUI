# Accordion —— 手风琴

`Accordion` 是把若干可折叠子项纵向拼在一起的容器，`AccordionItem` 是单个子项（标题栏 + 折叠内容区）。容器负责四种外观变体、圆角、尺寸、主题与单项展开约束，子项负责点击展开、箭头旋转和内容动画。

## 本页内容

- [Accordion —— 手风琴](#accordion--手风琴)
  - [本页内容](#本页内容)
  - [安装与导入](#安装与导入)
  - [快速开始](#快速开始)
  - [用法](#用法)
    - [变体](#变体)
    - [尺寸](#尺寸)
    - [圆角](#圆角)
    - [主题](#主题)
    - [允许多项展开](#允许多项展开)
    - [分割线](#分割线)
    - [全宽](#全宽)
    - [子项标题与副标题](#子项标题与副标题)
    - [子项内容](#子项内容)
    - [初始展开状态](#初始展开状态)
    - [禁用子项](#禁用子项)
    - [子项图标](#子项图标)
    - [按压反馈](#按压反馈)
    - [展开与收起](#展开与收起)
    - [运行期更新](#运行期更新)
    - [替换内容控件](#替换内容控件)
  - [状态、键盘与焦点](#状态键盘与焦点)
  - [行为与边界](#行为与边界)
  - [API](#api)
    - [Accordion 构造参数](#accordion-构造参数)
    - [AccordionItem 构造参数](#accordionitem-构造参数)
    - [公共方法](#公共方法)
    - [信号](#信号)
    - [可选值](#可选值)
  - [运行示例](#运行示例)

## 安装与导入

`Accordion` 是容器，`AccordionItem` 是单个子项，两者一并导出。

```python
from hero_side_ui import Accordion, AccordionItem
```

## 快速开始

```python
import sys
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from hero_side_ui import Accordion, AccordionItem, HeroSideUIProvider

app = QApplication(sys.argv)
HeroSideUIProvider.setup(app, theme="light")

window = QWidget()
layout = QVBoxLayout(window)

acc = Accordion(variant="shadow", radius="md")
acc.add_item(AccordionItem(title="什么是 HeroSideUI？", content_text="基于 PySide6 的桌面组件库。"))
acc.add_item(AccordionItem(title="支持暗色模式吗？", subtitle="内置亮暗双主题",
                           content_text="theme=\"auto\" 会跟随 ThemeProvider 切换。"))
layout.addWidget(acc)

window.show()
app.exec()
```

以下示例沿用这里创建的 `app`、`window`、`layout` 与导入名。

## 用法

### 变体

`variant` 决定容器与子项的整体外观，默认 `light`。合法取值 `light` / `shadow` / `bordered` / `splitted`：`light` 透明贴合列表、`shadow` 卡片底色配浅边框、`bordered` 透明底配语义色描边、`splitted` 每项独立成卡片。

```python
for v in ("light", "shadow", "bordered", "splitted"):
    acc = Accordion(variant=v)
    acc.add_item(AccordionItem(title=v, content_text="示例内容"))
    layout.addWidget(acc)
```

> 注意：`splitted` 变体永远不画子项分割线。

### 尺寸

`size` 取 `sm` / `md` / `lg`，默认 `md`，决定标题字号、副标题与内容字号、标题栏纵向内边距和指示器尺寸。

```python
for s in ("sm", "md", "lg"):
    acc = Accordion(size=s, variant="light")
    acc.add_item(AccordionItem(title=f"Size {s}", content_text="示例内容"))
    layout.addWidget(acc)
```

| 档位 | 标题字号 | 副标题字号 | 内容字号 | 标题栏纵向内边距 | 指示器尺寸 |
| ---- | -------- | ---------- | -------- | ---------------- | ---------- |
| `sm` | 13px     | 13px       | 13px     | 6px              | 16px       |
| `md` | 16px     | 13px       | 13px     | 8px              | 18px       |
| `lg` | 19px     | 13px       | 16px     | 12px             | 20px       |

### 圆角

`radius` 取 `none` / `sm` / `md` / `lg`，默认 `md`，档位对应像素见「API → 可选值」。`light` 变体强制无圆角，`splitted` 的圆角落在每个子项上。

```python
for r in ("none", "sm", "md", "lg"):
    acc = Accordion(variant="shadow", radius=r)
    acc.add_item(AccordionItem(title=f"Radius {r}", content_text="示例内容"))
    layout.addWidget(acc)
```

### 主题

`theme` 取 `auto` / `light` / `dark`，默认 `auto`。`auto` 注册到 `ThemeProvider`，全局亮暗切换时容器与全部子项一起刷新配色；`light` / `dark` 固定外观。

```python
for t in ("auto", "light", "dark"):
    acc = Accordion(theme=t, variant="bordered")
    acc.add_item(AccordionItem(title=f"Theme {t}", content_text="示例内容"))
    layout.addWidget(acc)
```

### 允许多项展开

`allow_multiple` 默认 `False`：展开任一子项时自动收起其他已展开项。设为 `True` 后各子项独立开合。

```python
single = Accordion(allow_multiple=False)
multi = Accordion(allow_multiple=True)
for acc in (single, multi):
    acc.add_item(AccordionItem(title="第一项", content_text="内容 A"))
    acc.add_item(AccordionItem(title="第二项", content_text="内容 B"))
    layout.addWidget(acc)
```

> 注意：即使 `allow_multiple=False`，`expand_all()` 仍是逐项调用 `expand()`，互斥逻辑会把先前展开的项依次收起，最终只保留最后一项展开。

### 分割线

`show_divider` 默认 `True`，在相邻子项之间显示分隔线；最后一项与 `splitted` 变体永远隐藏分割线。

```python
for flag in (True, False):
    acc = Accordion(variant="light", show_divider=flag)
    acc.add_item(AccordionItem(title="第一项", content_text="内容 A"))
    acc.add_item(AccordionItem(title="第二项", content_text="内容 B"))
    layout.addWidget(acc)
```

### 全宽

`full_width` 默认 `True`，水平策略为 `Expanding` 撑满父布局；设为 `False` 时改为 `Maximum`，宽度恰好等于内容。

```python
layout.addWidget(Accordion(full_width=True))
layout.addWidget(Accordion(full_width=False))
```

### 子项标题与副标题

`title` 是标题栏主文字，`subtitle` 为空串时不占位；两者都自动换行。运行期可用 `set_title()` / `set_subtitle()` 更新。

```python
item = AccordionItem(title="如何安装？", subtitle="使用 uv 包管理器",
                     content_text="运行 uv sync 安装依赖。")
acc = Accordion()
acc.add_item(item)
layout.addWidget(acc)

item.set_subtitle("")   # 空串隐藏副标题
```

### 子项内容

`content_text` 提供简单文本；`content_widget` 接受任意 `QWidget`，两者都传时优先 `content_widget`。都没传时内容区放一个空 `Text` 占位。

```python
from PySide6.QtWidgets import QLabel

text_item = AccordionItem(title="文本", content_text="一段说明文字")
widget_item = AccordionItem(title="自定义", content_widget=QLabel("任意 Qt 控件"))
acc = Accordion()
acc.add_item(text_item)
acc.add_item(widget_item)
layout.addWidget(acc)
```

### 初始展开状态

`expanded` 默认 `False`。设为 `True` 时构造期即展开内容区，并把右侧箭头旋转到 90°（向下）。

```python
for flag in (False, True):
    acc = Accordion(allow_multiple=True)
    acc.add_item(AccordionItem(title=f"expanded={flag}", content_text="示例内容", expanded=flag))
    layout.addWidget(acc)
```

### 禁用子项

`is_disabled` 默认 `False`。禁用时子项整体 `setEnabled(False)`，样式追加半透明，点击标题栏不再触发展开/收起。

```python
acc = Accordion()
acc.add_item(AccordionItem(title="可点击", content_text="内容"))
acc.add_item(AccordionItem(title="已禁用", content_text="内容", is_disabled=True))
layout.addWidget(acc)
```

### 子项图标

`start_icon` 在标题左侧显示图标（内置名或 SVG 路径，不含 `.svg` 后缀）；`end_icon` 替换右侧默认的 `heroicons--chevron-right-solid` 指示器。图标颜色按当前主题与尺寸档位自动取色。

```python
acc = Accordion()
acc.add_item(AccordionItem(title="带图标", content_text="内容",
                           start_icon="heroicons--question-mark-circle-solid"))
acc.add_item(AccordionItem(title="自定义箭头", content_text="内容",
                           end_icon="heroicons--plus-solid"))
layout.addWidget(acc)
```

### 按压反馈

`disable_press_feedback` 是仅关键字参数，默认 `False`：按下标题栏时两侧图标变淡、松开恢复；设为 `True` 关闭该效果。标题与副标题颜色始终不变。

```python
for flag in (False, True):
    acc = Accordion()
    acc.add_item(AccordionItem(title=f"反馈关闭={flag}", content_text="内容",
                               disable_press_feedback=flag))
    layout.addWidget(acc)
```

### 展开与收起

`expanded_changed(bool)` 在展开或收起时携带目标状态发出；容器监听该信号实现单项展开约束。子项提供 `toggle()`、`expand()`、`collapse()`、`is_expanded()`，容器提供 `expand_all()`、`collapse_all()`。

```python
acc = Accordion(allow_multiple=True)
first = AccordionItem(title="第一项", content_text="内容 A")
second = AccordionItem(title="第二项", content_text="内容 B")
first.expanded_changed.connect(lambda expanded: print("第一项", expanded))
acc.add_item(first)
acc.add_item(second)
layout.addWidget(acc)

first.expand()
second.toggle()
print(first.is_expanded())
acc.collapse_all()
```

### 运行期更新

容器外观改完后会联动刷新全部子项，无需重建。

```python
acc = Accordion(variant="light", size="md", radius="md", theme="auto")
acc.set_variant("bordered")
acc.set_size("lg")
acc.set_radius("lg")
acc.set_theme("dark")
acc.set_full_width(False)
```

### 替换内容控件

`set_content(widget)` 清空内容区并挂上新控件；旧内容通过 `deleteLater()` 销毁，内容区默认归子项所有。替换后折叠动画会重新测量内容高度。

```python
from PySide6.QtWidgets import QLabel

item = AccordionItem(title="详情", content_text="初始内容")
acc = Accordion()
acc.add_item(item)
layout.addWidget(acc)
item.set_content(QLabel("新的内容控件"))
```

## 状态、键盘与焦点

- 交互入口是鼠标：`mousePressEvent()` 只在点击命中标题栏区域时触发 `toggle()`，禁用态直接忽略；`mouseReleaseEvent()` 恢复两侧图标透明度。组件未设置 `StrongFocus`，不提供键盘展开快捷键。
- 按下标题栏时两侧图标（起始图标与指示器）通过 `QGraphicsOpacityEffect` 一起变淡，松开恢复。
- 指示器随展开状态旋转，内容区折叠带动画。
- `expanded_changed(bool)` 在展开与收起动作开始时发出目标状态，`is_expanded()` 返回的是目标态（含动画进行中）。

## 行为与边界

- 子项的主题、变体、尺寸、分割线与圆角由父级 `Accordion` 在 `add_item()` 时通过 `_apply_styles()` 注入；之后容器调用 `set_theme()` / `set_variant()` / `set_size()` / `set_radius()` 会重新注入全部子项。
- `AccordionItem` 独立使用（不加入容器）时不会被注入样式，保持构造期默认值并退化成 `splitted` 形态。
- `add_item()` 会 `setParent(self)` 接管子项的 Qt 父子关系，并监听其 `expanded_changed` 实现互斥；分割线由容器统一重算，最后一项始终隐藏。
- `theme="auto"` 时容器注册到 `ThemeProvider`；从 `auto` 切到固定主题会先 `unregister`，避免全局广播覆盖显式设定。全局主题广播只刷新容器与子项样式，不改注册状态。
- 构造参数未做枚举校验：`variant`、`size`、`radius` 传入表外值时分别按 `RADIUS` 默认值回退或走 `light` 分支，应传本文档列出的合法档位。
- `set_content()` 会销毁旧内容控件；需要复用控件时先自行从布局取出。

## API

### Accordion 构造参数

| 参数             | 类型              | 默认值    | 说明                                                                             |
| ---------------- | ----------------- | --------- | -------------------------------------------------------------------------------- |
| `variant`        | `str`             | `"light"` | `light` / `shadow` / `bordered` / `splitted`，决定容器底色、边框、内边距与项间距 |
| `allow_multiple` | `bool`            | `False`   | 为 `False` 时展开一项会收起其他已展开项                                          |
| `size`           | `str`             | `"md"`    | `sm` / `md` / `lg`，决定字号、内边距与指示器尺寸                                 |
| `radius`         | `str`             | `"md"`    | `none` / `sm` / `md` / `lg`，`light` 变体强制无圆角                              |
| `theme`          | `str`             | `"auto"`  | `auto` 跟随 `ThemeProvider`，`light` / `dark` 固定                               |
| `show_divider`   | `bool`            | `True`    | 是否显示子项间分割线；最后一项与 `splitted` 恒隐藏                               |
| `full_width`     | `bool`            | `True`    | `Expanding` 撑满父布局；`False` 用 `Maximum` 贴合内容                            |
| `parent`         | `QWidget \| None` | `None`    | Qt 父对象                                                                        |

### AccordionItem 构造参数

| 参数                     | 类型              | 默认值  | 说明                                             |
| ------------------------ | ----------------- | ------- | ------------------------------------------------ |
| `title`                  | `str`             | `""`    | 标题栏主文字，自动换行                           |
| `subtitle`               | `str`             | `""`    | 副标题，空串时不占位                             |
| `content_widget`         | `QWidget \| None` | `None`  | 折叠区自定义控件，优先于 `content_text`          |
| `content_text`           | `str`             | `""`    | 折叠区简单文本                                   |
| `expanded`               | `bool`            | `False` | 初始是否展开，展开时指示器为 90°                 |
| `is_disabled`            | `bool`            | `False` | 禁用后整体半透明且忽略点击                       |
| `start_icon`             | `str \| None`     | `None`  | 标题左侧图标名或 SVG 路径（不含后缀）            |
| `end_icon`               | `str \| None`     | `None`  | 替换默认 `heroicons--chevron-right-solid` 指示器 |
| `parent`                 | `QWidget \| None` | `None`  | Qt 父对象                                        |
| `disable_press_feedback` | `bool`            | `False` | 仅关键字参数；关闭按下时两侧图标变淡的反馈       |

### 公共方法

| 方法                                  | 所属类             | 说明                                             |
| ------------------------------------- | ------------------ | ------------------------------------------------ |
| `add_item(item)`                      | `Accordion`        | 添加子项、接管父子关系、接入互斥逻辑并重算分割线 |
| `set_variant(variant)`                | `Accordion`        | 切换容器变体并刷新全部子项                       |
| `set_size(size)`                      | `Accordion`        | 切换尺寸档位并刷新全部子项字号与内边距           |
| `set_radius(radius)`                  | `Accordion`        | 切换圆角档位并刷新全部子项                       |
| `set_theme(theme)`                    | `Accordion`        | 切换主题并维护 `ThemeProvider` 注册状态          |
| `set_full_width(v)`                   | `Accordion`        | 切换水平尺寸策略                                 |
| `expand_all()`                        | `Accordion`        | 逐项展开；单项模式下互斥逻辑仍生效               |
| `collapse_all()`                      | `Accordion`        | 收起全部子项                                     |
| `toggle()`                            | `AccordionItem`    | 按当前状态切换展开 / 收起                        |
| `expand()`                            | `AccordionItem`    | 展开内容区，指示器转到 90°                       |
| `collapse()`                          | `AccordionItem`    | 收起内容区，指示器转回 0°                        |
| `is_expanded()`                       | `AccordionItem`    | 返回目标展开态，含动画进行中的状态               |
| `set_title(text)`                     | `AccordionItem`    | 更新标题文字                                     |
| `set_subtitle(text)`                  | `AccordionItem`    | 更新副标题，空串时隐藏                           |
| `set_content(widget)`                 | `AccordionItem`    | 替换内容控件，旧内容由 `deleteLater()` 销毁      |
| `set_start_icon(icon_name)`           | `AccordionItem`    | 更新标题左侧图标                                 |
| `set_end_icon(icon_name)`             | `AccordionItem`    | 替换右侧指示器图标                               |
| `set_disable_press_feedback(disable)` | `AccordionItem`    | 切换按压反馈并恢复图标透明度                     |
| `set_rotation(value)`                 | `_IndicatorWidget` | 直接设置指示器旋转角度                           |
| `set_color(color)`                    | `_IndicatorWidget` | 设置图标颜色并按新色重渲染                       |
| `set_icon(icon_name)`                 | `_IndicatorWidget` | 替换 SVG 图标并重渲染                            |
| `paintEvent(event)`                   | `_IndicatorWidget` | 以中心为轴旋转绘制指示器图标                     |

### 信号

| 信号               | 载荷   | 触发时机                                                   |
| ------------------ | ------ | ---------------------------------------------------------- |
| `expanded_changed` | `bool` | 子项开始展开或收起时发出目标状态；容器据此维持单项展开约束 |

### 可选值

| 档位表            | 取值                                         | 实际值                         |
| ----------------- | -------------------------------------------- | ------------------------------ |
| `RADIUS`          | `none` / `sm` / `md` / `lg`                  | 0px / 4px / 8px / 14px         |
| `ACCORDION_SIZES` | `sm` / `md` / `lg`                           | 见「尺寸」小节的字号与内边距表 |
| `variant`         | `light` / `shadow` / `bordered` / `splitted` | 见「变体」小节                 |

## 运行示例

- [`examples/accordion/demo.py`](../../examples/accordion/demo.py)：四种变体与不同圆角的 FAQ 列表，带亮暗主题切换。
