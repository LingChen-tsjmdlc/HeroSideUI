"""通过单个过滤器分派 Qt 应用事件。"""

from collections.abc import Callable, Iterable

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QApplication

_Handler = Callable[[QObject, QEvent], bool]


class _AppEventFilter(QObject):
    """按事件类型调用库内处理器。"""

    def __init__(self, app: QApplication) -> None:
        """创建归应用所有的过滤器。

        Args:
            app: 接收全局事件的 Qt 应用。
        """
        super().__init__(app)
        self.handlers: dict[QEvent.Type, _Handler] = {}

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """将匹配的事件转交给已注册的处理器。

        Args:
            watched: 事件接收对象。
            event: 应用过滤器收到的事件。

        Returns:
            处理器是否消费了该事件。
        """
        handler = self.handlers.get(event.type())
        return handler(watched, event) if handler is not None else False


def register_app_events(
    app: QApplication, event_types: Iterable[QEvent.Type], handler: _Handler
) -> None:
    """注册指定事件类型的处理器。

    Args:
        app: 安装过滤器的 Qt 应用。
        event_types: 由该处理器接收的事件类型。
        handler: 处理器，返回事件是否已消费。
    """
    router = getattr(app, "_hero_side_ui_event_filter", None)
    if router is None:
        router = _AppEventFilter(app)
        app._hero_side_ui_event_filter = router
        app.installEventFilter(router)
    for event_type in event_types:
        router.handlers[event_type] = handler


def unregister_app_events(app: QApplication, event_types: Iterable[QEvent.Type]) -> None:
    """注销处理器并在空闲时卸载应用过滤器。

    Args:
        app: 安装过滤器的 Qt 应用。
        event_types: 要注销的事件类型。
    """
    router = getattr(app, "_hero_side_ui_event_filter", None)
    if router is None:
        return
    for event_type in event_types:
        router.handlers.pop(event_type, None)
    if not router.handlers:
        app.removeEventFilter(router)
        del app._hero_side_ui_event_filter
        router.deleteLater()
