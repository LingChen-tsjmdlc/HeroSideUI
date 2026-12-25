# SystemTray 系统托盘

本文定义 SystemTray 新组件的需求与接口约定。

HeroUI v2 没有对应组件，这是桌面端专属组件，与 Window、Dialog 同级定位。目标：一行代码把应用挂进系统托盘，右键弹出与 ContextMenu 完全同款的菜单，并给开发者完整的点击行为自定义能力。

> 状态：已实现（v0.28.3+）。**Windows 10 优先**，本机为 Windows 10；离屏单测 60 项全绿；真机自动化验证 8/8 通过（程序化驱动：菜单激活、点应用外部关闭、菜单项点击、双击去重）。双击判别手感等主观项仍待日常使用确认；**macOS 原生菜单适配（v0.29+）**：mac 默认走 AppKit 原生 NSMenu（Docker 风格），HeroUI 自绘风格可用 `menu_style="custom"` 强制开启；**Linux 原生菜单适配（开发中）**：auto 语义扩展到 StatusNotifier 协议路径，右键菜单由面板代理（须挂 QMenu 才有菜单可请求），左/中键触发器照常；Win11 后续补验证。

## 它是什么

系统托盘的本体由操作系统绘制：图标、悬浮提示、点击行为全部是 Shell 的地盘。组件库只做两件事：

| 层       | 内容                                          | 来源                     |
| -------- | --------------------------------------------- | ------------------------ |
| 托盘壳   | QSystemTrayIcon 包装：图标、tooltip、点击信号 | 新写（薄壳）             |
| 右键菜单 | 弹出、外观、勾选、子菜单                      | **整层复用 ContextMenu** |

所以 SystemTray 是 ContextMenu 的"瘦子"：菜单能力不缩水（子菜单、勾选、禁用、快捷键全保留），砍掉的只是文本场景专属的触发机制（划选、目标控件接管、横排工具条、宿主滚动避让）。托盘菜单惯例上保持浅层结构，但组件不限制深度。

## 快速开始

### 开箱即用

```python
from hero_side_ui import SystemTray

tray = SystemTray(
    icon="mdi:application-brackets-outline",
    tooltip="我的应用",
    items=[
        {"key": "open", "content": "打开主窗口", "icon": "mdi:window-open"},
        {"key": "settings", "content": "设置", "icon": "mdi:cog-outline"},
        {"key": "quit", "content": "退出", "icon": "mdi:logout", "color": "danger"},
    ],
)
tray.show()
tray.menu().action.connect(lambda key: ...)
```

默认行为：右键弹菜单，左键、中键、双击未绑定。

**macOS 上**：同一份代码默认改走系统原生菜单（AppKit NSMenu）——点击图标弹菜单、快捷键显示 ⌘⌃⌥⇧ 符号、勾选与子菜单全为系统样式（形如 Docker）。菜单项动作走 `triggered` 信号（携带 `"menu:<key>"`）或 `bind("menu:<key>", ...)`：

```python
tray = SystemTray(icon="mdi:application-brackets-outline", items=[...])
tray.triggered.connect(lambda t: handle(t) if t.startswith("menu:") else ...)
# 或给单项绑回调：
tray.bind("menu:quit", app.quit)
# 想在 mac 上用 HeroUI 自绘菜单（右键弹、可定制外观）：
tray = SystemTray(..., menu_style="custom")
```

> **Linux 注意**：托盘右键被桌面面板（StatusNotifier 协议）代理消费——**自绘菜单
> `custom` 在 Linux 上右键弹不出，Linux 只能用原生菜单**（auto/native）。左键、
> 中键、修饰键触发器照常可用。详见「平台差异 → Linux」。

### 自定义点击方案

```python
tray = SystemTray(icon="mdi:application-brackets-outline", menu_on="right")

tray.bind("left", self.show_main_window)      # 左键单击打开主窗口
tray.bind("left@double", "open_menu")         # 左键双击弹菜单
tray.bind("ctrl+right", self.show_settings)   # Ctrl+右键直接进设置
tray.bind("middle", "none")                   # 中键吞掉，什么都不做
tray.triggered.connect(on_unbound_click)      # 其余触发器走信号兜底
```

`bind()` 永远覆盖 `menu_on` 的默认绑定。想完全接管就构造时传 `menu_on=None` 再逐个 `bind`。

## 触发器

### 语法

```
[修饰键+]按键[@双击]
```

| 组成部分 | 可选值                      | 说明                             |
| -------- | --------------------------- | -------------------------------- |
| 按键     | `left` / `right` / `middle` | 必填                             |
| 修饰键   | `ctrl` / `shift` / `alt`    | 可选，可组合，`+` 连接，顺序任意 |
| 点击次数 | 省略 / `@double`            | 省略为单击；`@double` 为双击     |

- 输入大小写不敏感，内部规范化（如 `CTRL+Right@Double` → `ctrl+right@double`）。
- 同一按键的单击与双击可以绑不同动作（如上例的 `left` 与 `left@double`）。
- 语法错误抛 `ValueError`，报错信息列出合法取值。

### 动作

| 动作值         | 行为                                         |
| -------------- | -------------------------------------------- |
| `"open_menu"`  | 弹出托盘菜单（内置动作，任意触发器可绑）     |
| `"none"`       | 显式吞掉该触发器：不弹菜单、不发 `triggered` |
| 任意可调用对象 | 调用之；托盘不可用等异常由调用方自理         |
| 未绑定         | 发 `triggered` 信号，携带规范化触发器描述符  |

### 单双击判别

- QSystemTrayIcon 在 Windows 上双击会先触发一次单击，必须判别。
- **延迟只加在绑定了 `@double` 的那个按键上**；没绑双击的按键单击零延迟，不为少数人的双击配置牺牲所有人的响应速度。
- 判别窗口取 `QApplication.doubleClickInterval()`（跟随系统双击速度设置），不做硬编码。
- 窗口内同按键、同修饰键的第二次点击 → 双击生效、单击吞掉；超时 → 单击生效。
- 第二次点击修饰键不同（如单击后 Ctrl+单击）→ 前一次按单击立即生效，不合并。

### 菜单入口守卫

用户定下的产品约束，做成硬校验而非文档自觉：

**菜单非空时，最终解析结果中必须存在一个按键为 `left` 或 `right` 的触发器绑定到 `"open_menu"`。**

校验时机：构造、`set_items()`、 `bind()` / `unbind()` 时立即执行，违反抛 `ValueError`，报错给出修复建议（清空 items / 设置 menu_on / 手动绑一个 open_menu）。中键或纯双击入口不满足守卫——菜单必须在左键或右键的常规路径上可达。纯图标型托盘（items 为空）不受此约束，可以完全不绑菜单。

## 与 ContextMenu 的关系

### 直接复用（零新写）

| 能力                                               | 复用来源                                 |
| -------------------------------------------------- | ---------------------------------------- |
| 菜单项、分组、勾选、禁用、快捷键文案、五个内容区域 | `ContextMenuItem` / `ContextMenuSection` |
| 无边框圆角窗口、阴影、淡入淡出、超长滚动           | `MenuWindow` / `MenuView`                |
| 子菜单多级展开、边缘折返                           | `MenuChain`                              |
| 点击应用外部自动关闭                               | 现有 `ApplicationDeactivate` 处理        |
| 主题、字体、动画                                   | Provider 体系自动生效                    |

菜单弹出锚点：优先 `QSystemTrayIcon.geometry()` 的托盘图标矩形，拿不到（部分平台返回无效矩形）退回激活瞬间的鼠标坐标；展开方向贴任务栏一侧，边缘避让逻辑沿用 ContextMenu 现成的。

### 砍掉不用（托盘场景不存在）

- 划选触发 `trigger_on_selection`、选区矩形跟踪
- `trigger_on_context_menu` 的目标控件接管（托盘自己就是触发点）
- 横排工具条模式
- `attach` / `detach` 与宿主滚动关闭
- `popup_near` 避让宿主窗口

### 菜单从哪来

两条路：

1. **传 `items`**（常用）：托盘内部自建并持有一个默认样式的 ContextMenu，`set_items()` 更新内容，`menu()` 拿引用做勾选、禁用等精细控制。
2. **传 `menu=` 一个现成 `ContextMenu` 实例**（高级）：完全自定义外观（variant / size / radius / shadow / max_width 等 15+ 参数想怎么调怎么调），托盘只负责"在正确的时机弹它"。托盘不复制、不接管该实例的生命周期，引用由调用方持有。

两参数都传时以 `menu` 为准并告警。

### 托盘悬停预览

鼠标悬停在托盘图标上约 0.4 秒后，在图标上方弹出预览气泡（浮层直接复用 Popover 组件：`arrow=True` 气泡箭头指向图标、sm 阴影、置顶显示避免被托盘溢出面板压住、禁翻转防横向漂移），内容可以是文字或任意控件。移开鼠标、打开菜单、托盘隐藏时自动关闭。

托盘图标不是 QWidget，组件内部用一个永不显示的隐形垫片控件钉在图标矩形上，作为 Popover 的几何锚点（定位、越界翻转、裁剪全部走 Popover 现成逻辑）。

```python
tray = SystemTray(icon=..., tooltip="我的应用", preview="后台同步运行中\n右键打开菜单")
```

实现要点与边界：

| 事项     | 口径                                                                                                                     |
| -------- | ------------------------------------------------------------------------------------------------------------------------ |
| 悬停检测 | `QSystemTrayIcon` 没有悬停事件，组件以 120ms 轮询鼠标位置比对图标矩形；图标处于 `^` 溢出折叠区时矩形无效，自然跳过不误弹 |
| 稳定延迟 | 400ms——鼠标扫过任务栏其他图标不弹，只有停稳才弹                                                                          |
| 位置     | 优先图标上方，顶部任务栏场景落到下方，越界时夹回屏幕可视区                                                               |
| 平台     | 悬停检测仅 Windows 实现（轮询方案跨平台行为差异待补实测）；`preview` 传值本身跨平台生效，只是非 Windows 上不会自动触发   |
| 原生提示 | 传 preview 会清空原生 tooltip（两套提示叠加会打架）；`set_preview(None)` 恢复常规行为，但不还原构造前设置的 tooltip 文案 |
| 菜单互斥 | 菜单打开期间不弹预览；预览显示中打开菜单会先关闭预览                                                                     |

## API

### 构造参数

| 参数                   | 类型                        | 默认      | 说明                                                                                                                                                                                             |
| ---------------------- | --------------------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `icon`                 | `IconSource \| None`        | `None`    | 托盘图标；Iconify 名（`mdi:home`）、内置名、文件路径均可。None 用 HeroSideUI 品牌标志（蓝色圆角方块 + 白色双竖条，与 SplashScreen 品牌标志同源），明暗任务栏都可读，不随主题切换                 |
| `tooltip`              | `str \| None`               | `None`    | 悬浮提示；None 时不设置                                                                                                                                                                          |
| `items`                | `Iterable \| None`          | `None`    | 菜单项初始序列，格式与 ContextMenu 完全一致（dict 或 ContextMenuItem 实例）                                                                                                                      |
| `menu`                 | `ContextMenu \| None`       | `None`    | 传入自建菜单实例；与 items 二选一，见上文                                                                                                                                                        |
| `menu_on`              | `str \| None`               | `"right"` | 快捷菜单绑定：`left` / `right` / `both` / `None`。None 表示不自动绑，交给 `bind()` 全权接管                                                                                                      |
| `binds`                | `dict[str, action] \| None` | `None`    | 触发器到动作的初始绑定表，等价于逐个 bind()                                                                                                                                                      |
| `menu_size`            | `str`                       | `"sm"`    | 自建菜单的尺寸档位；仅 items 路径生效                                                                                                                                                            |
| `menu_shortcut_labels` | `bool`                      | `False`   | 自建菜单的数组快捷键是否用可读文字名渲染；仅 items 路径生效；mac 原生菜单恒为符号形态                                                                                                            |
| `menu_style`           | `str`                       | `"auto"`  | 菜单风格：`auto`（mac/Linux 原生 / Windows HeroUI 自绘）、`native`（仅 mac/Linux，Windows 上告警回退 auto）、`custom`（恒用 HeroUI 自绘；**Linux 上右键弹不出，勿在 Linux 用**，见「平台差异」） |
| `preview`              | `str \| QWidget \| None`    | `None`    | 悬停托盘图标约 0.4 秒后弹出的预览浮层内容（见下文「托盘悬停预览」）；传值后会清空原生 tooltip 避免双重提示，None 恢复常规行为                                                                    |
| `parent`               | `QObject \| None`           | `None`    | 生命周期所有者                                                                                                                                                                                   |

### 公共方法

| 方法                                                       | 说明                                                                                             |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| `show()` / `hide()` / `is_visible()`                       | 托盘显隐。`show()` 前自查系统托盘可用性，不可用发 Python warning 不崩溃                          |
| `set_icon(icon)`                                           | 更新托盘图标                                                                                     |
| `set_tooltip(text)`                                        | 更新悬浮提示；传 None 清除                                                                       |
| `set_items(items)`                                         | 重建菜单内容（仅 items 路径；menu= 路径下抛 RuntimeError）                                       |
| `menu()`                                                   | 返回托盘正在使用的 ContextMenu 引用                                                              |
| `bind(trigger, action)` / `unbind(trigger)` / `bindings()` | 触发器绑定管理；bind 覆盖 menu_on 与既有绑定；mac 原生风格额外支持 `menu:<key>` 键绑定菜单项动作 |
| `menu_style()`                                             | 读取生效菜单风格：native 或 custom                                                               |
| `native_menu()`                                            | mac 原生风格下返回 QMenu 引用（menu() 为 None 时用它）                                           |
| `set_preview(value)`                                       | 更新悬停预览内容；传 None 恢复常规行为（不还原构造前的原生 tooltip 文案）                        |
| `close_preview()`                                          | 立即关闭当前预览浮层（若在显示）                                                                 |
| `preview_visible()`                                        | 预览浮层是否正在显示                                                                             |
| `is_available()` (staticmethod)                            | 系统托盘可用性预检，对应 `QSystemTrayIcon.isSystemTrayAvailable()`                               |

### 信号

| 信号        | 携带  | 说明                                                                                                    |
| ----------- | ----- | ------------------------------------------------------------------------------------------------------- |
| `triggered` | `str` | 未绑定触发器统一出口，参数为规范化触发器（如 `"ctrl+middle"`）。信号-槽风格的开发者用它，不碰 bind 回调 |

菜单自身的 `action` / `opened` / `closed` 等信号经 `menu()` 直连，不做转发复制。

## 平台差异

### Windows 10（首发目标）

| 事项                                        | 口径                                                                                                               |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| 新装应用托盘图标默认进任务栏 `^` 溢出折叠区 | 系统行为，需用户在任务栏设置里手动固定常驻；demo 首跑须知                                                          |
| 托盘图标尺寸                                | 系统决定（16 / 20 / 24 px），SVG 按目标尺寸渲染保证高分屏清晰                                                      |
| 修饰键快照                                  | 激活信号不带修饰键信息，槽内用 `QGuiApplication.queryKeyboardModifiers()` 现场快照（待实测托盘激活时点上的可靠性） |
| 菜单风格                                    | 恒为 HeroUI 自绘（`menu_style` 传 `"native"` 会告警回退）                                                          |

### macOS（原生菜单，v0.29+）

mac 上 `menu_style="auto"`（默认）路由到 **AppKit 原生菜单**：`QSystemTrayIcon.setContextMenu(QMenu)` 在 cocoa 平台被 Qt 转成 NSMenu 挂到 NSStatusItem（Qt 6.4+ 官方路径），行高、圆角、阴影、勾选、子菜单、快捷键符号（⌘ ⌃ ⌥ ⇧）全部系统绘制——形如 Docker 的原生观感，与本库 HeroUI 风格完全解耦、外观不可定制（这正是设计意图）。

| 事项             | 口径                                                                                                                                                                           |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 图标形态         | 模板图标（`QIcon.setIsMask(True)`）：单色图案、系统按状态栏明暗自动反色；品牌图标以纯图案形态渲染                                                                              |
| 快捷键显示       | 恒为符号形态（`menu_shortcut_labels` 无效）；语义交换：HeroUI `ctrl` → ⌃（Control）、`command`/`cmd` → ⌘、`alt`/`option` → ⌥，与 HeroUI Kbd token 语义一致                     |
| 菜单结构         | 图标、文案（description 以 `—` 拼合）、勾选（`is_checked`）、禁用、分割线（`show_divider`）、多级子菜单全保留；自定义控件区域（start/end_widget、preview）原生菜单不支持，忽略 |
| 菜单弹出行为     | AppKit 标准：左键或右键点击图标弹菜单（无 Context 激活）；若 `bind` 了 `left`/`right` 触发器，组件自动卸载原生菜单把点击还给触发器（`unbind` 后重新挂载）                      |
| 菜单项动作       | 绑定 `menu:<key>` 触发器接住单项回调；未绑定的项发 `triggered` 信号携带 `"menu:<key>"`                                                                                         |
| `menu=` 实例     | 原生风格下忽略并告警（原生菜单由 items 树转换而来）                                                                                                                            |
| `menu()`         | 返回 None；改用 `native_menu()` 拿 QMenu 引用                                                                                                                                  |
| 守卫             | 左/右键入口守卫在原生风格下不适用（原生行为固定，菜单入口恒可达）                                                                                                              |
| 强制 HeroUI 风格 | `menu_style="custom"`：与 Windows 完全同款的自绘菜单（含快捷键文字形态开关等全部能力）                                                                                         |

> 版本注意：Qt 6.11.0 在 macOS 14+ 上有托盘菜单打开崩溃（`-[NSEvent clickCount]` 断言），6.11.3 修复；本库依赖已升至 PySide6 6.12.1（含修复）。真机 NSStatusItem 挂载、geometry 有效性、模板图标明暗适配已在 macOS 26.2 实测通过。

### Linux（原生菜单，v0.29+）

> **一句话结论：Linux 只能用原生菜单（auto/native）。** `menu_style="custom"` 的右键入口在 Linux 不存在——右键被面板代理消费，自绘菜单没有触发路径。

Linux 桌面的系统托盘走 **AppIndicator / StatusNotifierItem 协议**：托盘图标由桌面面板（GNOME 等）代管，右键时是**面板主动向应用请求菜单**——应用必须先 `setContextMenu()` 挂上 QMenu，面板才有菜单可取。不给菜单时右键表现为无响应且指针转圈（探针实测：GNOME 45 / X11，右键 Context 信号不到达，伴随 `XAyatanaSecondaryActivate` 警告）。因此 Linux 上 `menu_style="auto"`（默认）与 mac 同样路由到原生菜单，`"native"` 也是合法取值。

`NativeMenuBuilder` 产的是纯 Qt QMenu（无 AppKit 专有代码），Qt 在 xcb 平台自动经 StatusNotifier 协议把菜单递给面板按系统样式渲染。

| 事项             | 口径                                                                                                                                                 |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| 菜单弹出行为     | 与 mac **不同**：挂菜单只拦右键（面板右键时请求菜单），左键/中键照常发 activated 触发器信号——`left`、`middle`、修饰键、双击绑定全部照常生效          |
| `right` 绑定     | 原生风格下**收不到**（右键被面板代理消费用于弹菜单，没有其他投递路径）。`left`/`middle`/修饰键/双击绑定不受影响                                      |
| 菜单挂载         | 有菜单数据恒挂载，绑定不参与判定（mac 规则会因 left/right 绑定卸载菜单，Linux 不能照搬——卸载后右键就是死键）                                         |
| 快捷键显示       | 无 mac 符号交换：`ctrl` 直通 Qt Ctrl（面板按桌面主题渲染，通常显示文字如 "Ctrl+O"）                                                                  |
| 菜单结构         | 图标、文案、勾选、禁用、分割线、子菜单全保留（QMenu 纯 Qt 结构，与 mac 同一份转换代码）                                                              |
| 子菜单展开       | **点击展开**，悬停无效（GNOME Shell 渲染菜单，交互策略随面板；实测 Ubuntu 24.04 / GNOME 45）。mac/Windows 原生菜单为悬停展开，属平台习惯差异         |
| 悬停预览         | `tray.geometry()` 在部分环境返回无效矩形（图标收在溢出区等），预览自然不弹；X11 + GNOME 实测无效                                                     |
| 菜单关闭         | QMenu 有正常 `aboutToHide` 信号，会话复位走信号（mac 的 80ms 鼠标轮询不启用）                                                                        |
| 菜单项动作       | 与 mac 一致：`menu:<key>` 绑定回调优先，未绑定项发 `triggered` 携带 `"menu:<key>"`                                                                   |
| 强制 HeroUI 风格 | **`menu_style="custom"` 在 Linux 不可用**：自绘菜单可程序化弹出，但右键触发路径被面板拦截——用户右键无任何菜单入口。Linux 恒用原生菜单（auto/native） |

### Windows 11（待验证）

桌面三大平台仅剩 Win11 未实测（Win10 已全量验收，同为 HeroUI 自绘菜单路径）。待核验项：菜单弹出方向、图标模板色。接口跨平台不变。

## 技术路线

- 落位 `components/system_tray/`：`system_tray.py`（壳与触发器）、`_trigger.py`（触发器解析与判别器）。预计新代码 300~400 行，不动任何现有文件结构。
- 双击判别器：`QTimer` 单次定时 + 待定点击队列，只对绑了 `@double` 的按键生效（规则见上）。
- 修饰键快照：activated 槽内第一时间读取，早于任何异步派发。
- 锚点：`geometry()` 有效矩形优先，无效则 `QCursor.pos()`；菜单展开方向按任务栏方位（下/上/左/右）选边，复用 ContextMenu 现成边缘避让。
- demo：`examples/system_tray/demo.py`——默认托盘、换图标、全套 bind 三块。
- 测试：`tests/components/test_system_tray.py`——触发器解析/规范化/守卫校验/绑定优先级全部可离屏单测；真实托盘交互（点击、判别）本机手动验证后记录。

## 已知限制与实测清单

本机（Windows 10）逐项核验：

- [x] 点击桌面（应用外）关闭托盘菜单——真机自动化验证通过（popup_tray 激活模式 + ApplicationDeactivate 链路）
- [x] 菜单窗口真实激活成为前台（托盘协议前台授权，AttachThreadInput 程序化验证）
- [x] 菜单项点击触发 action 信号（真实窗口系统下 MouseEvent 派发）
- [x] 双击完整时序只执行一次（Trigger,Trigger,DoubleClick 去重）
- [x] `isSystemTrayAvailable()` / `supportsMessages()` 本机均可用
- [ ] 双击判别在真实系统双击间隔下的手感（连续快速单击不误判）
- [ ] 修饰键快照在托盘激活时点的可靠性（日常使用确认）
- [x] 默认品牌图标在 Win10 暗色任务栏上真实可见（像素级验证：溢出面板截图命中品牌蓝与白色图案特征窗口）
- [ ] `geometry()` 在本机返回有效矩形的比例（当前退回鼠标位置的兜底已验证可用）

> Win10 注意：新应用的托盘图标默认收在任务栏 `^` 溢出区，且前几次点击可能需要展开溢出面板。溢出面板关闭不影响菜单会话（菜单为独立激活窗口，失活即关）。

本机（macOS 26.2 / Qt 6.12.1）逐项核验：

- [x] NSStatusItem 真实挂载（`geometry()` 返回有效矩形，图标在状态栏可见）
- [x] 原生菜单结构转换：图标、文案、⌘⌃⌥⇧ 快捷键符号、勾选、禁用、分割线、多级子菜单
- [x] 快捷键语义交换：`ctrl`→⌃、`command`→⌘（与 HeroUI Kbd token 一致）
- [x] 模板图标（isMask）适配状态栏明暗
- [x] 菜单挂载策略：绑定 left/right 后卸载、unbind 后恢复
- [x] 菜单项动作回发（`menu:<key>` 绑定回调与 triggered 兜底）
- [x] `set_items()` 原生菜单重建
- [x] offscreen 单测 84 项全绿（含 12 项 mac 原生专项）
- [ ] 原生菜单打开/关闭的交互手感与 macOS 14+ 崩溃修复回归（需日常使用确认）

虚拟机（Ubuntu 24.04 / GNOME 45 / X11 / VMware）逐项核验：

- [x] 探针定位右键失灵根因：面板请求菜单但应用未挂 `setContextMenu`（Left/Middle 激活正常到达）
- [x] 右键弹出原生菜单（面板代理渲染），指针不再转圈，`XAyatanaSecondaryActivate` 警告消失
- [x] 菜单项点击回发 `menu:<key>` 动作；触发器绑定、悬停预览、窗口按钮均正常
- [x] danger 项视觉信号：Linux 下退出项图标染 danger 红（文案无法逐项上色的降级路径）
- [x] 子菜单**点击展开**，悬停无效——面板 AppIndicator 扩展的交互策略（菜单由 GNOME Shell 渲染，
      悬停/点击行为应用侧不可控；同系统其他 AppIndicator 托盘应用行为一致）。与 mac（悬停展开）、
      Windows（悬停展开）属平台原生习惯差异，非缺陷
- [ ] 托盘图标在顶栏的摆放位置由面板按注册顺序决定（应用侧不可控，非缺陷，无验收项）

## 确定不做的

- **托盘图标上的进度条覆盖**：属 Windows 任务栏按钮领域（QWinTaskbarProgress 一套），与托盘组件无关，不掺和。
- **图标闪烁 / 注意力动画**：QSystemTrayIcon 无跨平台 API，不做平台分叉。
- **托盘内嵌 Rich 内容**（头像、滑块等塞进菜单）：技术上 ContextMenu 的 start_widget / end_widget 做得到，但不鼓励——托盘保持轻，是产品定位不是能力边界。
- **系统通知**：与托盘是两个独立的系统能力，不属于本组件。
