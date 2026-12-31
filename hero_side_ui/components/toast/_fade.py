"""Toast 淡入淡出时缓存静态外观，动态子件独立绘制。"""

from PySide6.QtCore import QPoint
from PySide6.QtGui import QRegion
from PySide6.QtWidgets import QGraphicsOpacityEffect, QWidget

from ..._shared.pixmaps import transparent_pixmap


class ToastFadeMixin:
    """管理静态快照与动态子件的透明度。"""

    def _set_live_opacity(self, value: float) -> None:
        """同步加载动画与自定义插槽，保留插槽控件原有的图形效果。

        Args:
            value: 当前卡片不透明度。
        """
        for layer in (self._spinner, self._end_layer):
            if layer is None or (value < 0.999 and layer.isHidden()):
                continue
            effect = layer.graphicsEffect()
            if value >= 0.999:
                if effect is not None:
                    effect.setEnabled(False)
            else:
                if effect is None:
                    effect = QGraphicsOpacityEffect(layer)
                    layer.setGraphicsEffect(effect)
                effect.setOpacity(value)
                effect.setEnabled(True)

    def _take_fade_snapshot(self) -> None:
        """只采样静态子件，保留动态子件的布局位置和循环进度。"""
        if self._fade_pixmap is not None or self.width() <= 0 or self.height() <= 0:
            return
        self._end_fade_snapshot()
        self._relayout()
        self._root.activate()
        self._set_live_opacity(0.0)
        pm = transparent_pixmap(self.size(), self.devicePixelRatioF())
        opacity = self._paint_opacity
        self._paint_opacity = 1.0
        try:
            # 不绘制窗口底色，阴影留白必须保持透明。
            self.render(pm, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)
        finally:
            self._paint_opacity = opacity
        self._fade_pixmap = pm
        self._hide_static_children()

    def _hide_static_children(self) -> None:
        """临时隐藏已由快照接管的内容，防止布局挤走仍在播放的子件。"""
        self._root.setEnabled(False)
        self._snapshot_visible = [w for w in self._content_children if not w.isHidden()]
        for widget in self._snapshot_visible:
            widget.hide()

    def _apply_child_visible(self, widget: QWidget, visible: bool) -> None:
        """快照接管期间只记录静态子件的目标可见性。

        Args:
            widget: 静态子件。
            visible: 快照结束后是否可见。
        """
        if self._fade_pixmap is not None or self._fade_pending:
            if visible and widget not in self._snapshot_visible:
                self._snapshot_visible.append(widget)
            elif not visible and widget in self._snapshot_visible:
                self._snapshot_visible.remove(widget)
            return
        widget.setVisible(visible)

    def _end_fade_snapshot(self) -> None:
        """释放快照，按最新内容恢复静态子件并重新布局。"""
        if self._fade_pixmap is None and not self._fade_pending:
            return
        self._fade_pixmap = None
        self._fade_pending = False
        for widget in self._snapshot_visible:
            widget.show()
        self._snapshot_visible = []
        self._root.setEnabled(True)
        self._relayout()
        self.update()

    def _refresh_fade_snapshot(self) -> None:
        """内容或几何变化时立即替换旧快照，完全透明时仍延迟采样。"""
        if self._fade_pixmap is not None:
            self._end_fade_snapshot()
            if self._paint_opacity > 0.001:
                self._take_fade_snapshot()
            else:
                self._fade_pending = True
                self._hide_static_children()
        if self._fade_pixmap is not None or self._fade_pending:
            self._set_live_opacity(self._paint_opacity)
            self.update()
