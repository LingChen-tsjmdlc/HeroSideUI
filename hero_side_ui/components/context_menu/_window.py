"""管理独立菜单窗口、尺寸约束与淡入淡出。"""

from PySide6.QtCore import QPoint, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ..._shared.menus import content_height, frame_radius, height_cap, menu_min_width
from ..._shared.overlays.bounds import unregister_host
from ..._shared.overlays.hit_test import HitThroughMixin
from ..._shared.overlays.native_frame import suppress_native_frame
from ...animation import stop_tween, tween_value
from ...core.shadow_paint import layers_for, paint_inset, paint_shadow, shadow_margin
from ...themes import RADIUS
from ...themes.theme_values import get_popup_background
from ..scroll_shadow import ScrollShadow
from ._view import MenuView


def menu_size(owner, content, area, *, horizontal=False):
    """合并菜单内容尺寸与本次会话的宽高限制。

    Args:
        owner: 提供菜单配置的控制器。
        content: 菜单内容的自然尺寸。
        area: 本次会话的可用区域。
        horizontal: 是否按紧凑横排尺寸计算。

    Returns:
        应用最小宽度、最大宽度与最大高度后的主体尺寸。
    """
    cap = area.width()
    if owner._max_width is not None:
        cap = min(cap, max(1, int(owner._max_width)))
    minimum = owner._min_width or 1 if horizontal else menu_min_width(owner._size, owner._min_width)
    width = max(1, min(cap, max(content.width(), minimum)))
    height = content_height(content.height(), height_cap(area.height(), owner._max_height))
    return QSize(width, height)


class MenuWindow(HitThroughMixin, QWidget):
    """承载单层菜单并维护窗口过渡与滚动状态。"""

    def __init__(self, chain, entries, parent_item=None):
        """创建由菜单链持有的独立菜单窗口。

        Args:
            chain: 管理当前窗口的菜单链。
            entries: 当前层的菜单节点。
            parent_item: 展开当前层的父菜单项；根层为 None。
        """
        super().__init__(
            None,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        # 独立创建菜单窗口，由菜单链统一持有并释放。
        self.chain = chain
        self.parent_item = parent_item
        self.side = None
        self._theme, self._radius, self._shadow = "light", "md", "md"
        self._placing = False
        self._overflow = "scroll"
        self._disable_animation = False
        self._fade_runner = None
        self._fade_value = 0.0
        self._closing = False
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._layout = QVBoxLayout(self)
        self._layout.setSpacing(0)
        self.scroll = ScrollShadow(hide_scrollbar=True, size=48, parent=self)
        # 统一子控件背景设置，保留各层菜单的主体绘制。
        for surface in self.scroll.findChildren(QWidget):
            surface.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
            surface.setAutoFillBackground(False)
        self.view = MenuView(self)
        self.view.set_entries(entries)
        self.scroll.setWidget(self.view)
        if self.view.horizontal:
            self.scroll.set_orientation("horizontal")
            self.scroll.horizontalScrollBar().valueChanged.connect(self._scrolled)
        self.view.setAutoFillBackground(False)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._layout.addWidget(self.scroll)
        self.scroll.verticalScrollBar().valueChanged.connect(self._scrolled)
        self.hide()

    def set_passive(self, passive):
        """在窗口显示前配置是否保留宿主焦点。

        Args:
            passive: True 时窗口可接收鼠标但不会激活。
        """
        # 提示型窗口在平台层不激活，仍由菜单链接管鼠标命中。
        flag = Qt.WindowType.WindowDoesNotAcceptFocus
        flags = self.windowFlags() & ~(Qt.WindowType.WindowType_Mask | flag)
        flags |= Qt.WindowType.ToolTip | flag if passive else Qt.WindowType.Tool
        if self.windowFlags() != flags:
            self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, passive)

    def set_topmost(self, topmost):
        """在窗口显示前配置是否置顶。

        托盘会话必须置顶：系统托盘面板（任务栏隐藏图标弹窗）是置顶窗口，
        普通层级菜单即使拿到前台也会被它盖住；原生托盘菜单本身即置顶弹窗。

        Args:
            topmost: True 时加 WindowStaysOnTopHint；False 清除。
        """
        flag = Qt.WindowType.WindowStaysOnTopHint
        flags = (self.windowFlags() | flag) if topmost else (self.windowFlags() & ~flag)
        if self.windowFlags() != flags:
            self.setWindowFlags(flags)

    def configure(self, owner):
        """同步控制器的主题、圆角与动画配置。

        Args:
            owner: 提供当前菜单配置的控制器。
        """
        self._overflow = owner._overflow
        self._disable_animation = owner._disable_animation
        self._theme, self._radius, self._shadow = (
            owner._theme,
            frame_radius(owner._radius),
            owner._shadow,
        )
        self.scroll.set_theme(owner._theme)
        self.view.configure(owner._size)
        margin = shadow_margin(layers_for(self._shadow, self._theme))
        self._layout.setContentsMargins(margin, margin, margin, margin)
        self.update()

    def measured_size(self, owner, area):
        """计算当前层在可用区域内的主体尺寸。

        Args:
            owner: 提供宽高配置的控制器。
            area: 本次会话的可用区域。

        Returns:
            尚未包含阴影留白的主体尺寸。
        """
        return menu_size(owner, self.view.content_size(), area, horizontal=self.view.horizontal)

    def place(self, rect):
        """按主体矩形同步视图与窗口几何。

        Args:
            rect: 菜单主体的全局矩形，不含阴影留白。
        """
        self._placing = True
        try:
            margin = self._layout.contentsMargins().left()
            content = self.view.content_size()
            width = rect.width()
            if self.view.horizontal and self._overflow == "scroll":
                width = max(width, content.width())
            self.view.setFixedSize(width, max(1, rect.height(), content.height()))
            self.scroll.setFixedSize(rect.size())
            # 先应用当前布局的最小尺寸，再设置窗口几何。
            self._layout.activate()
            self.setGeometry(rect.adjusted(-margin, -margin, margin, margin))
            self._layout.activate()
            self.view.layout().activate()
        finally:
            self._placing = False

    def scroll_row(self, event):
        """在横排根层将滚轮输入转为隐藏滚动条的横向位移。

        Args:
            event: Qt 滚轮事件。

        Returns:
            当前层已接收滚轮时为 True。
        """
        if not self.view.horizontal or self._overflow != "scroll":
            return False
        bar = self.scroll.horizontalScrollBar()
        if bar.maximum() <= 0:
            return False
        pixels, angle = event.pixelDelta(), event.angleDelta()
        delta = (pixels.x() or pixels.y()) or (angle.x() or angle.y()) / 120 * 48
        if not delta:
            return False
        bar.setValue(bar.value() - round(delta))
        event.accept()
        return True

    def _set_opacity(self, value):
        """同步当前过渡值与原生窗口透明度。

        Args:
            value: 范围为 0 到 1 的透明度。
        """
        self._fade_value = float(value)
        self.setWindowOpacity(self._fade_value)

    def present(self):
        """显示当前层并从当前透明度淡入。"""
        if self._closing or not self.isVisible():
            for row in self.view.items():
                row._horizontal_offset = 0
                row._sync_canvas()
        self._closing = False
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)
        if not self.isVisible():
            self._set_opacity(1.0 if self._disable_animation else 0.0)
        self.show()
        if not self.chain.passive:
            self.raise_()
        tween_value(
            self,
            "_fade_runner",
            self._fade_value,
            1.0,
            self._set_opacity,
            duration=150,
            animated=not self._disable_animation,
        )

    def dismiss(self, *, instant=False):
        """结束行内交互并收起当前层。

        Args:
            instant: 是否跳过淡出并立即隐藏。
        """
        self._closing = True
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        for row in self.view.items():
            row._sync_check(animated=False)
        tween_value(
            self,
            "_fade_runner",
            self._fade_value,
            0.0,
            self._set_opacity,
            duration=120,
            animated=not (instant or self._disable_animation),
            on_finished=self._finish_hide,
        )

    def _finish_hide(self):
        """隐藏窗口并清除已结束会话的来源登记。"""
        self.hide()
        self._closing = False
        # 保留 Qt 的弱宿主关系，仅清理已结束会话的来源登记。
        unregister_host(self)

    def hide_immediately(self):
        """停止过渡并立即隐藏当前窗口。"""
        stop_tween(self, "_fade_runner")
        self._set_opacity(0.0)
        self._finish_hide()

    def _scrolled(self, value):
        """将有效滚动变化通知菜单链。

        Args:
            value: 滚动条当前值。
        """
        if not self._placing:
            self.chain.scrolled(self, resume_hover=not self.view._ensuring_focus)

    def _body_global(self):
        """读取菜单主体的全局矩形。

        Returns:
            不包含外框阴影的主体矩形。
        """
        return QRect(self.scroll.mapToGlobal(QPoint()), self.scroll.size())

    def row_rect(self, item):
        """读取父菜单项当前可见的全局矩形。

        Args:
            item: 当前窗口内的菜单项。

        Returns:
            菜单项与滚动视口相交的全局矩形。
        """
        row = QRect(item.mapToGlobal(QPoint()), item.size())
        viewport = QRect(
            self.scroll.viewport().mapToGlobal(QPoint()), self.scroll.viewport().size()
        )
        return row.intersected(viewport)

    def current_bg_color(self):
        """读取菜单当前主题的背景色。

        Returns:
            用于主体绘制的颜色。
        """
        return QColor(get_popup_background(self._theme))

    def current_corner_radius(self):
        """读取菜单外框的实际圆角半径。

        Returns:
            以像素计的圆角半径。
        """
        return float(RADIUS[self._radius].removesuffix("px"))

    def showEvent(self, event):
        """在 Qt 原生样式处理后保留每一级菜单的自绘外观。

        Args:
            event: Qt 显示事件。
        """
        suppress_native_frame(self)
        super().showEvent(event)

    def paintEvent(self, event):
        """绘制菜单主体、阴影与内描边。

        Args:
            event: Qt 绘制事件。
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.scroll.geometry())
        radius = self.current_corner_radius()
        layers = layers_for(self._shadow, self._theme)
        paint_shadow(painter, rect, radius, layers)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.current_bg_color())
        painter.drawRoundedRect(rect, radius, radius)
        paint_inset(painter, rect, radius, layers)

    def focusNextPrevChild(self, next):
        """将焦点遍历交给当前层视图。

        Args:
            next: 是否向后切换焦点。

        Returns:
            是否已处理焦点切换。
        """
        return self.view.tab(next)

    def keyPressEvent(self, event):
        """转发菜单导航键并保留未处理的事件。

        Args:
            event: Qt 键盘按下事件。
        """
        if not self.chain.handle_key(self, event):
            super().keyPressEvent(event)

    def closeEvent(self, event):
        """立即结束菜单会话并接受原生关闭事件。

        Args:
            event: Qt 窗口关闭事件。
        """
        self.chain.release(animated=False)
        event.accept()
