"""同步按钮拼接轮廓、语义色阴影与键盘焦点。"""

from PySide6.QtCore import QEvent, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QTransform
from PySide6.QtWidgets import QStyle, QStyleOptionButton, QStylePainter
from shiboken6 import isValid

from ...core.shadow_paint import ShadowLayer, clip_root
from ...themes import BUTTON_SIZES, HEROUI_COLORS
from ...themes.component_presets.button import BUTTON_FOCUS_WIDTH, BUTTON_SHADOW
from ...themes.shadow import Layer
from ...utils.rounded_rect import rounded_rect_path


class ButtonVisualMixin:
    """为独立按钮与组内按钮共用绘制和事件处理。"""

    def set_group_position(self, position, *, rtl=False):
        """设置按钮在可见拼接序列中的位置。

        Args:
            position: only、first、middle 或 last。
            rtl: 是否从右向左排列。

        Raises:
            ValueError: 位置名称无效。
        """
        if position not in ("only", "first", "middle", "last"):
            raise ValueError(f"unknown group position: {position}")
        values = position, bool(rtl)
        if values == (self._group_position, self._group_rtl):
            return
        self._group_position, self._group_rtl = values
        self._apply_styles()

    def corner_radii(self) -> tuple:
        """读取实际生效的四角半径。

        Returns:
            tuple[float, float, float, float]: 左上起顺时针的半径。
        """
        config = BUTTON_SIZES.get(self._size, BUTTON_SIZES["md"])
        radius = float(self._resolve_radius(config).removesuffix("px"))
        start = radius if self._group_position in ("only", "first") else 0.0
        end = radius if self._group_position in ("only", "last") else 0.0
        left, right = (end, start) if self._group_rtl else (start, end)
        return left, right, right, left

    def border_width(self) -> int:
        """读取当前变体的标准描边宽度。"""
        return int(self._variant in ("bordered", "ghost", "faded"))

    def _corner_qss(self):
        """生成与实际拼接位置一致的四角样式。"""
        return " ".join(
            f"border-{corner}-radius: {radius}px;"
            for corner, radius in zip(
                ("top-left", "top-right", "bottom-right", "bottom-left"),
                self.corner_radii(),
                strict=True,
            )
        )

    def _ripple_path(self):
        """返回与当前按钮轮廓一致的水波纹裁剪路径。"""
        path = rounded_rect_path(QRectF(self.rect()), self.corner_radii())
        scale, _ = self._press_scale._widget_paint_state()
        return self._press_transform(scale).map(path) if scale != 1.0 else path

    def _press_transform(self, scale: float) -> QTransform:
        """围绕按钮中心计算按压缩放的变换。

        Args:
            scale: 当前按压动画的缩放比例。

        Returns:
            以按钮中心为固定点的坐标变换。
        """
        center = QRectF(self.rect()).center()
        transform = QTransform.fromTranslate(center.x(), center.y())
        transform.scale(scale, scale)
        transform.translate(-center.x(), -center.y())
        return transform

    def _sync_shadow(self):
        """复用公共阴影层同步语义色阴影。"""
        layer = self._shadow_layer
        if layer is not None and not isValid(layer):
            self._shadow_layer = layer = None
        layers = ()
        if self._variant == "shadow" and self.isEnabled():
            color = HEROUI_COLORS.get(self._color, HEROUI_COLORS["primary"])[500]
            layers = tuple(Layer(y, blur, color, opacity) for y, blur, opacity in BUTTON_SHADOW)
        corners = self.corner_radii()
        radius = corners[0] if len(set(corners)) == 1 else corners
        if layer is not None:
            layer.set_style(radius, layers)
        elif layers and clip_root(self) is not None:
            self._shadow_layer = ShadowLayer(self, radius, layers)

    def paintEvent(self, event):
        """绘制按钮并在键盘聚焦时补充内部焦点环。

        Args:
            event: Qt 绘制事件。
        """
        press_scale = getattr(self, "_press_scale", None)
        scale, opacity = press_scale._widget_paint_state() if press_scale else (1.0, 1.0)
        focus_visible = self.hasFocus() and self._focus_visible
        if scale != 1.0 or opacity != 1.0:
            # Qt 代理中的子控件启用 QGraphicsEffect 时可能被画成空白。
            option = QStyleOptionButton()
            self.initStyleOption(option)
            painter = QStylePainter(self)
            painter.setWorldTransform(self._press_transform(scale), combine=True)
            painter.setOpacity(opacity)
            painter.drawControl(QStyle.ControlElement.CE_PushButton, option)
        else:
            super().paintEvent(event)
            if not focus_visible:
                return
            painter = QPainter(self)
        if focus_visible:
            self._paint_focus_ring(painter)
        painter.end()

    def _paint_focus_ring(self, painter: QPainter) -> None:
        """使用当前按钮画笔绘制键盘焦点环。

        Args:
            painter: 已开启且带有当前按钮绘制变换的画笔。
        """
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = HEROUI_COLORS.get(self._color, HEROUI_COLORS["primary"])[500]
        painter.setPen(QPen(QColor(color), BUTTON_FOCUS_WIDTH))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        inset = BUTTON_FOCUS_WIDTH / 2
        rect = QRectF(self.rect()).adjusted(inset, inset, -inset, -inset)
        painter.drawPath(
            rounded_rect_path(rect, tuple(max(0, r - inset) for r in self.corner_radii()))
        )

    def focusInEvent(self, event):
        """同步键盘焦点提示并提升当前按钮层级。

        Args:
            event: Qt 焦点进入事件。
        """
        self._focus_visible = event.reason() in (
            Qt.FocusReason.TabFocusReason,
            Qt.FocusReason.BacktabFocusReason,
            Qt.FocusReason.ShortcutFocusReason,
        )
        self.raise_()
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event):
        """离焦后清除按下状态与焦点提示。

        Args:
            event: Qt 焦点离开事件。
        """
        self._focus_visible = False
        self._press_scale.reset()
        super().focusOutEvent(event)
        self.update()

    def changeEvent(self, event):
        """响应祖先禁用状态变化并同步图标与动画。

        Args:
            event: Qt 状态变更事件。
        """
        super().changeEvent(event)
        if getattr(self, "_options_ready", False) and event.type() == QEvent.Type.EnabledChange:
            self._refresh_icon()
            self._sync_animations()
            self._sync_shadow()

    def event(self, event):
        """在换父控件或显示时重新挂接阴影。

        Args:
            event: Qt 控件事件。

        Returns:
            bool: 事件是否已处理。
        """
        result = super().event(event)
        if getattr(self, "_options_ready", False) and event.type() in (
            QEvent.Type.ParentChange,
            QEvent.Type.Show,
        ):
            self._press_scale._sync_paint_target()
            self._sync_shadow()
        return result

    def keyPressEvent(self, event):
        """为键盘激活复用按钮动画。

        Args:
            event: Qt 键盘按下事件。
        """
        if self.isEnabled() and event.key() in (
            Qt.Key.Key_Space,
            Qt.Key.Key_Return,
            Qt.Key.Key_Enter,
        ):
            if not event.isAutoRepeat():
                if self._ripple_overlay is not None:
                    self._ripple_overlay.add_ripple(self.rect().center())
                self._press_scale.press()
                if event.key() != Qt.Key.Key_Space:
                    self.click()
            if event.key() != Qt.Key.Key_Space:
                event.accept()
                return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        """结束键盘激活对应的按压动画。

        Args:
            event: Qt 键盘释放事件。
        """
        if event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._press_scale.release()
            if event.key() != Qt.Key.Key_Space:
                event.accept()
                return
        super().keyReleaseEvent(event)
