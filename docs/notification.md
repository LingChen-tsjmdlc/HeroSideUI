# Notification 系统通知

设计稿。`Notification` 尚未实现，下文 API 为拟定接口。

操作系统级通知（Windows 10：右下角 toast 弹条 + 操作中心）。HeroUI v2 没有对应组件——Web 没有 OS 通知能力——这是桌面端专属组件。

## 它是什么

系统通知是操作系统提供的独立服务：外观、停留时长、折叠归档全部由系统绘制和管理，应用只负责"提交一条通知"。本组件是这条提交通道的薄封装：校验参数、转交系统、把点击事件路由回应用。

## 和 Toast 的区别

两个组件都叫"通知"，但服务的场景不同：

|          | Toast（库内已有）         | Notification（本文）              |
|----------|---------------------------|-----------------------------------|
| 归属     | 应用内 UI，HeroUI v2 复刻 | 操作系统通知平台                  |
| 外观     | 库自绘，跟主题走          | 系统绘制，跟系统设置走            |
| 何时可见 | 仅应用窗口激活时          | 任何时候，包括应用最小化 / 无窗口 |
| 存活     | 超时即消失                | 进操作中心留档，用户可回看        |
| 点击     | 应用内回调                | 系统路由回应用                    |
| 依赖     | 必须挂 ToastProvider      | 零 UI 依赖，无窗口的脚本也能用    |

选择口径：提示"应用内发生了什么"用 Toast；告知"下载完成 / 新消息"这类离开窗口也该知道的事用 Notification。两者可同时用，互不干扰。

## 快速开始

```python
from hero_side_ui import Notification

notify = Notification()
notify.show(
    "下载完成",
    "新版本 v1.2.0 已就绪",
    icon_kind="info",
    on_click=self.show_release_notes,
)
```

`QApplication` 建议提前设置 `setApplicationName("我的应用")` 和 `setWindowIcon(...)`：toast 上的应用名与图标取自进程属性，不设置时显示 Python 解释器名。

## API

### 构造参数

| 参数 | 类型 | 默认 | 说明 |
| --- | --- | --- | --- |
| `parent` | `QObject \| None` | `None` | 生命周期所有者 |

实例无外观配置可调——外观归系统管，组件不装作可控。

### 公共方法

| 方法 | 说明 |
| --- | --- |
| `show(title, body, *, icon_kind="info", timeout_ms=None, on_click=None)` | 提交一条系统通知 |
| `is_available()` (staticmethod) | 通知通道可用性预检 |

### `show()` 参数

| 参数 | 类型 | 默认 | 说明 |
| --- | --- | --- | --- |
| `title` | `str` | 必填 | 标题；空字符串抛 `ValueError` |
| `body` | `str` | 必填 | 正文；空字符串抛 `ValueError` |
| `icon_kind` | `str` | `"info"` | `info` / `warning` / `critical` / `none`。系统只有这四档（QSystemTrayIcon.MessageIcon 的硬约束），没有 success 档，不做假档位 |
| `timeout_ms` | `int \| None` | `None` | 停留时长。**Windows 上不生效**（系统控制），参数保留给 macOS / Linux；None 走系统默认 |
| `on_click` | `Callable \| None` | `None` | 用户点击该条通知时回调。等价于连接 `clicked` 信号 |

### 信号

| 信号 | 携带 | 说明 |
| --- | --- | --- |
| `clicked` | — | 本实例最近一次 `show()` 的通知被点击 |

### 多实例与点击归属

系统不告知"哪一条通知"被点击，只给一次点击事件。组件的归因规则：**路由给最近一次调用 `show()` 的实例**。因此多个实例共享一条通道时，只有最后发言的实例能收到点击。单实例场景（绝大多数应用）无此问题。这是系统接口的硬约束，不是组件偷懒。

## 平台差异

### Windows 10（首发目标）

| 事项 | 口径 |
| --- | --- |
| 形态 | 右下角 toast 弹条 + 进操作中心 |
| 停留时长 | 系统控制，`timeout_ms` 无效 |
| 免打扰 / 专注助手 | 系统策略，toast 可能被静默，操作中心仍有记录 |
| 通知权限 | Win10 无应用级通知开关（Win11 才有设置入口），首次 toast 即送达 |

### 其他平台

macOS / Linux / Win11 的形态差异（通知中心样式、横幅时长、权限申请）实现后补实测记录。接口跨平台不变。

## 技术路线

- 落位 `components/notification/`：`notification.py`（参数校验与实例路由）、`_channel.py`（进程级共享通道）。预计新代码 150 行左右。
- 通道内部持有 QSystemTrayIcon 作为传输载体（Qt 唯一的跨平台通知入口），**从不 `show()`**：本机已验证隐藏状态下 `showMessage()` 照常送达，任务栏无可见痕迹。
- 通道为进程级单例：多个 Notification 实例共用，不为每个实例单独开通道。
- demo：`examples/notification/demo.py`——四档 icon_kind、点击回调。
- 测试：`tests/components/test_notification.py`——参数校验、实例路由、信号派发可离屏单测；真实 toast 送达与点击本机手动验证后记录。

## 已知限制与实测清单

实现阶段在本机（Windows 10）逐项打钩：

- [ ] 真实 toast 送达与外观（应用名 / 图标取自 QApplication 属性）
- [ ] `clicked` 在 Win10 toast 上的触发可靠性（含"从操作中心点开"是否也触发）
- [ ] 隐藏通道确认不在任务栏托盘设置里留下可见条目
- [ ] 专注助手开启时的表现

## 确定不做的

- **自绘 toast**：外观归通知平台，自绘既浪费又与系统行为打架。
- **操作中心内消息的增删查**：归系统管，无跨平台接口。
- **应用内通知（Toast 已覆盖）**：两个场景、两个组件，不合并、不互转。
- **横幅声音 / 紧急级别**：系统设置的地盘，组件不越权。
