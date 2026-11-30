# ButtonGroup 按钮组

按 HeroUI v2 的 ButtonGroup 设计水平拼接多个 Button，共享外观默认值，并自动处理可见项的首尾圆角与相邻描边。按钮的颜色、图标、字体、主题、水波纹和按压动画复用现有 Button。

## 导入与基本用法

```python
from hero_side_ui import Button, ButtonGroup

group = ButtonGroup(
    [Button("保存"), Button("复制"), Button("删除", color="danger")],
    color="primary",
    variant="bordered",
    radius="md",
)
```

前两项继承 `primary`；“删除”保留自己显式设置的 `danger`。把 `group` 放入 Qt 布局即可。

## 构造参数

| 参数                | 类型                       | 默认值      | 说明                                                                  |
| ------------------- | -------------------------- | ----------- | --------------------------------------------------------------------- |
| `buttons`           | `Iterable[Button] \| None` | `None`      | 初始按钮序列，只接收有效的 Button                                     |
| `color`             | `str`                      | `"default"` | `default / primary / secondary / success / warning / danger`          |
| `variant`           | `str`                      | `"solid"`   | `solid / bordered / light / flat / faded / shadow / ghost`            |
| `size`              | `str`                      | `"md"`      | 沿用桌面 Button 的 `sm / md / lg / xl`，兼容 `small / medium / large` |
| `radius`            | `str \| None`              | `None`      | `none / sm / md / lg / full`；None 跟随尺寸默认圆角                   |
| `full_width`        | `bool`                     | `False`     | 组占满可用宽度，并为按钮提供伸展默认值                                |
| `is_disabled`       | `bool`                     | `False`     | 默认禁用组内按钮，允许单项显式覆盖                                    |
| `icon_only`         | `bool`                     | `False`     | 默认使用方形纯图标按钮                                                |
| `disable_ripple`    | `bool`                     | `False`     | 默认关闭水波纹，保留按压缩放                                          |
| `disable_animation` | `bool`                     | `False`     | 默认关闭按压缩放与水波纹                                              |
| `theme`             | `str`                      | `"auto"`    | `auto / light / dark`                                                 |
| `parent`            | `QWidget \| None`          | `None`      | Qt 父控件                                                             |

枚举参数无效时抛出 `ValueError`；按钮类型无效或 C++ 对象已销毁时抛出 `TypeError`。重复按钮与父子循环会抛出 `ValueError`。整体替换会先校验完整序列，校验失败时保留原有成员。

## 配置继承与单项覆盖

优先级是：**按钮显式配置 > 组级默认值 > 独立 Button 的默认值**。

构造时省略参数才能继承；显式写出的默认值同样是覆盖。例如 `Button(color="primary")` 始终保留 primary，`Button(is_disabled=False)` 可以覆盖组级禁用默认值，`Button(theme="auto")` 始终跟随全局主题。

```python
first = Button("跟随分组")
second = Button("始终为主色", color="primary")
group = ButtonGroup([first, second], color="success")

group.set_color("secondary")
second.set_color("danger")
second.reset_group_override("color")
```

最后一步清除 second 的单项颜色覆盖，使它重新继承 secondary。`reset_group_override(name)` 支持构造参数中的十项可继承配置；未知配置名抛出 `ValueError`。`button.effective_options()` 返回有效配置副本，`group.options()` 返回组级配置副本。

独立 `Button()` 仍默认 primary、solid、md、自动主题与启用动画。内部使用 `UNSET` 区分“未传入”和“显式设置”，调用方直接省略参数即可，无需导入该标记。

调用 `button.setEnabled()`、`setDisabled()` 或 `set_is_disabled()` 会记录按钮自身的禁用覆盖。`group.set_is_disabled(True)` 通过继承提供禁用默认值；`group.setEnabled(False)` 使用 Qt 容器整体禁用语义，所有后代都会禁用，单项覆盖不会绕过它。

## 拼接、宽度与键盘

- 仅可见的首项保留起始侧圆角，末项保留结束侧圆角，中间项为直角。单项四角完整，空组允许后续动态加入按钮。
- 隐藏项保留成员身份与配置继承，显示、隐藏、增删和重排后自动重新计算可见轮廓。
- 带描边的相邻项共用一条边框；不同语义色仍保留各自配色。水波纹按每项实际的四角轮廓裁剪。
- `full_width=False` 时组宽随内容；True 时组占满布局可用宽度，可伸展文字按钮分配剩余空间。显式 `full_width=False` 的按钮按内容显示，图标按钮始终保持正方形。
- `setLayoutDirection(Qt.LayoutDirection.RightToLeft)` 可切换 RTL，排列、外侧圆角和共享边框同步反转。
- Tab / Shift+Tab 按成员顺序切换并跳过隐藏与禁用项；空格与回车激活聚焦按钮。每个按钮继续使用自身 `clicked`、`pressed`、`released`、`toggled` 等 Qt 信号，勾选状态由 Button 的原有 API 管理。

## 动态成员与所有权

| 方法                           | 返回值         | 行为                                      |
| ------------------------------ | -------------- | ----------------------------------------- |
| `buttons()`                    | `list[Button]` | 返回逻辑顺序的成员副本，包含隐藏项        |
| `set_buttons(buttons)`         | `list[Button]` | 替换或重排，返回不再使用的旧按钮          |
| `add_button(button)`           | `Button`       | 加到末尾，接管其 Qt 父对象                |
| `insert_button(index, button)` | `Button`       | 插入新按钮或移动已有按钮，索引限制到边界  |
| `remove_button(button)`        | `Button`       | 移除并归还指定成员；非成员抛出 ValueError |
| `clear()`                      | `list[Button]` | 清空并归还全部按钮                        |

加入后按钮的 Qt 父控件为该组，组销毁时仍在组内的按钮随之销毁。移除或替换时**不会销毁旧按钮**：解除组级配置，恢复独立配置、四角圆角与尺寸策略，再隐藏并 `setParent(None)`，由调用方保留返回值并重新放入布局。按钮原有的文字、图标、点击连接和勾选状态保留。

```python
button = group.remove_button(group.buttons()[0])
other_layout.addWidget(button)
button.show()

another_group.add_button(button)
```

把另一组的成员加入本组，会自动从原组移除，再应用新的组级默认值。直接销毁成员或给成员换父控件，也会解除原组登记。

## 运行时配置

提供 `set_color()`、`set_variant()`、`set_size()`、`set_radius()`、`set_full_width()`、`set_is_disabled()`、`set_icon_only()`、`set_disable_ripple()`、`set_disable_animation()`、`set_theme()`。

组级 setter 只影响继续继承该参数的按钮。按钮自己的 setter 会建立单项覆盖；清除覆盖可调用 `reset_group_override()`。

关闭全部动画会立即清除正在播放的波纹并恢复缩放；单独关闭波纹时保留按压缩放。`shadow` 使用语义色阴影，并复用公共阴影层与缓存，不会替换按钮已有的按压图形效果。默认主题与字体继续响应全局 Provider。

## 图标与分裂按钮

```python
primary = Button("发布")
arrow = Button(icon="heroicons--chevron-down", icon_only=True)
arrow.setAccessibleName("选择发布方式")
split = ButtonGroup([primary, arrow], color="primary")

from hero_side_ui import Dropdown

dropdown = Dropdown(
    trigger=split,
    items=[{"key": "now", "label": "立即发布"}, {"key": "draft", "label": "保存草稿"}],
    placement="bottom-end",
)
primary.clicked.connect(publish)
arrow.clicked.connect(dropdown.toggle)
```

将 dropdown 放入布局；ButtonGroup 作为完整触发区域由 Dropdown 持有，主按钮执行原操作，箭头控制菜单。内置图标继续通过 Button 的 `icon` 参数使用，资源和自动配色规则见 [Button 文档](button.md)。

## 示例与相关测试

```powershell
uv run python .\examples\button_group\demo.py
uv run python -m pytest tests/components/test_button_group.py tests/components/test_button_options.py -q
```

demo 包含实时配置、七种变体、六种语义色、四种尺寸、全部圆角、宽度分配、禁用覆盖、图标、动画开关、动态增删、跨组移动、RTL、主题与 Dropdown 组合。窗口、滚动区、文字及交互控件均使用 HeroSideUI 组件，Qt 仅提供应用、布局和纯容器。
