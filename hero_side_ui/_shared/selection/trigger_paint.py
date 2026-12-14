"""滚动容器中选择字段的绘制缓存。"""

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QGraphicsEffect, QGraphicsOpacityEffect, QWidget


class ScrollTriggerPaintMixin:
    """显示时为内置选择字段配置绘制缓存。"""

    def showEvent(self, event) -> None:
        """显示时根据最终父级启用触发器的绘制缓存。

        Args:
            event: Qt 发送的显示事件。
        """
        super().showEvent(event)
        self._sync_trigger_paint()

    def _sync_trigger_paint(self) -> None:
        """将缓存限制在 ScrollShadow 中使用内置内容的触发器。"""
        field = self._input
        effect = field.graphicsEffect()
        if effect is not None and not isinstance(
            effect, (_TriggerPaintCache, QGraphicsOpacityEffect)
        ):
            return

        from ...components.scroll_shadow import ScrollShadow

        parent = self.parentWidget()
        while parent is not None:
            if isinstance(parent, ScrollShadow):
                break
            parent = parent.parentWidget()
        if parent is not None and field._start_content is None:
            field._cache_trigger_paint = True
            if effect is None:
                field.setGraphicsEffect(_TriggerPaintCache(field))
        elif getattr(field, "_cache_trigger_paint", False):
            field._cache_trigger_paint = False
            if isinstance(effect, _TriggerPaintCache):
                field.setGraphicsEffect(None)


class _TriggerPaintCache(QGraphicsEffect):
    """由 Qt 缓存静止字段的绘制结果。"""

    def __init__(self, field: QWidget) -> None:
        """以字段为绘制源，监听直接绘制和缩放变化。

        Args:
            field: 内部输入控件，也是缓存效果的所有者。
        """
        super().__init__(field)
        self._needs_snapshot = True
        field.installEventFilter(self)

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        """记录是否需要重新生成位图，并保留原事件处理。

        Args:
            obj: 收到事件的输入控件。
            event: Qt 派发的事件。

        Returns:
            False，事件由输入控件继续处理。
        """
        # If Qt discarded its pixmap, drawSource paints the input itself. A
        # subsequent draw can make a new snapshot once the field settles.
        if event.type() in (QEvent.Type.Paint, QEvent.Type.DevicePixelRatioChange):
            self._needs_snapshot = True
        return False

    def draw(self, painter: QPainter) -> None:
        """用 Qt 管理的位图复用静止字段的绘制结果。

        Args:
            painter: Qt 当前用于绘制字段的画笔。
        """
        if not self._needs_snapshot:
            self.drawSource(painter)
            return

        field = self.parent()
        scale = painter.device().devicePixelRatioF()
        if (
            field._is_focused
            or field._is_hover
            or field._is_disabled
            or not scale.is_integer()
            or not painter.worldTransform().isTranslating()
        ):
            self.drawSource(painter)
            return

        # The pixmap is in local coordinates with NoPad, so its origin is (0, 0).
        # Qt discards it on updates from the input or any child.
        pixmap = self.sourcePixmap(
            Qt.CoordinateSystem.LogicalCoordinates, mode=self.PixmapPadMode.NoPad
        )
        self._needs_snapshot = False
        if pixmap.isNull():
            self.drawSource(painter)
        else:
            painter.drawPixmap(0, 0, pixmap)
