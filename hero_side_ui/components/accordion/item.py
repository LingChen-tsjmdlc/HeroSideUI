"""AccordionItem 手风琴子项：可点击标题栏 + 折叠内容区；独立使用退化 splitted。"""

from PySide6.QtCore import (
    Qt,
    Signal,
)
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)

from ...animation import CollapseAnimation, tween_property
from ...themes import ACCORDION_SIZES, HEROUI_COLORS, RADIUS
from ...themes.theme_values import get_content_background
from ...utils.icon_utils import _SvgIconLabel
from ..text import Text
from ._indicator import _IndicatorWidget


class AccordionItem(QWidget):
    """手风琴子项。

    Args:
        title: 标题文字。
        subtitle: 副标题（可选）。
        content_widget: 折叠内容控件，优先于 content_text。
        content_text: 简单文本内容。
        expanded: 初始是否展开。
        is_disabled: 禁用。
        start_icon: 标题左图标（内置名或 SVG 路径）。
        end_icon: 替换默认指示器箭头。
        parent: Qt 父对象。
        disable_press_feedback: 是否关闭标题栏图标的按压变淡效果。

    Attributes:
        expanded_changed: 开始展开或收起时发出目标状态的信号。
    """

    # 展开/收起状态变化信号
    expanded_changed = Signal(bool)

    def __init__(
        self,
        title: str = "",
        subtitle: str = "",
        content_widget: QWidget | None = None,
        content_text: str = "",
        expanded: bool = False,
        is_disabled: bool = False,
        start_icon: str | None = None,
        end_icon: str | None = None,
        parent: QWidget | None = None,
        *,
        disable_press_feedback: bool = False,
    ):
        """创建手风琴子项并构建标题栏与折叠内容区。

        Args:
            title: 标题文字。
            subtitle: 副标题，空串时不占位。
            content_widget: 折叠内容控件，与 content_text 二选一，优先前者。
            content_text: 简单文本内容。
            expanded: 初始是否展开。
            is_disabled: 是否禁用。
            start_icon: 标题左图标（内置名或 SVG 路径）。
            end_icon: 替换默认指示器箭头。
            parent: Qt 父对象。
            disable_press_feedback: 是否关闭标题栏图标的按压变淡效果。

        Note:
            主题 / 变体 / 尺寸等样式配置由父级 Accordion 在 add_item 时
            经 _apply_styles 注入，独立使用时保持默认值退化成 splitted 形态。
        """
        super().__init__(parent)
        self._title_text = title
        self._subtitle_text = subtitle
        self._expanded = expanded
        self._is_disabled = is_disabled
        self._disable_press_feedback = bool(disable_press_feedback)
        self._start_icon_name = start_icon
        self._end_icon_name = end_icon
        self._indicator_rotation = 90.0 if expanded else 0.0
        self._content_height = 0
        self._animating = False

        # 从父级 Accordion 获取配置（后续由 Accordion 注入）
        self._theme = "light"
        self._variant = "light"
        self._size = "md"
        self._show_divider = True

        self._setup_ui(content_widget, content_text)
        self._render_start_icon()

    def _setup_ui(self, content_widget: QWidget | None, content_text: str):
        """构建标题栏、折叠内容区与分割线的 UI 结构。

        Args:
            content_widget: 自定义内容控件，优先于 content_text。
            content_text: 文本内容，两者都为空时放一个空 Text 占位。

        Note:
            内容区套 _clip_wrapper 负责 overflow 裁剪，折叠动画由
            CollapseAnimation 统一管理；箭头旋转动画独立驱动。
        """
        self.setObjectName("heroAccordionItem")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ---- Trigger (标题栏) ----
        self._trigger = QWidget(self)
        self._trigger.setCursor(Qt.CursorShape.PointingHandCursor)
        trigger_layout = QHBoxLayout(self._trigger)
        trigger_layout.setContentsMargins(0, 8, 0, 8)
        trigger_layout.setSpacing(8)

        # start_icon（标题左侧图标）
        self._start_icon_label = _SvgIconLabel(self._trigger)
        self._start_icon_label.setFixedSize(20, 20)
        if self._start_icon_name:
            self._start_icon_label.show()
        else:
            self._start_icon_label.hide()
        trigger_layout.addWidget(self._start_icon_label)

        # 标题区域
        title_wrapper = QVBoxLayout()
        title_wrapper.setSpacing(2)

        self._title_label = Text(
            self._title_text,
            weight="medium",
            selectable=False,
            parent=self._trigger,
        )
        self._title_label.setWordWrap(True)
        title_wrapper.addWidget(self._title_label)

        self._subtitle_label = Text(
            self._subtitle_text,
            weight="normal",
            selectable=False,
            parent=self._trigger,
        )
        self._subtitle_label.setWordWrap(True)
        if not self._subtitle_text:
            self._subtitle_label.hide()
        title_wrapper.addWidget(self._subtitle_label)

        trigger_layout.addLayout(title_wrapper, 1)

        # 指示器（默认 heroicons--chevron-right-solid 箭头，可通过 end_icon 替换）
        self._indicator = _IndicatorWidget(
            icon_name=self._end_icon_name or "heroicons--chevron-right-solid",
            parent=self._trigger,
        )
        self._indicator.setFixedSize(18, 18)
        if self._expanded:
            self._indicator.set_rotation(90.0)
        trigger_layout.addWidget(self._indicator)

        layout.addWidget(self._trigger)

        # ---- Content (内容区) ----
        # clip_wrapper 负责 overflow 裁剪，内容区在里面
        self._clip_wrapper = QWidget(self)
        self._clip_wrapper.setAutoFillBackground(False)

        self._content_container = QWidget(self._clip_wrapper)
        content_layout = QVBoxLayout(self._content_container)
        content_layout.setContentsMargins(0, 0, 0, 4)
        content_layout.setSpacing(0)

        if content_widget:
            content_layout.addWidget(content_widget)
        elif content_text:
            self._content_label = Text(
                content_text,
                weight="normal",
                selectable=False,
                parent=self._content_container,
            )
            self._content_label.setWordWrap(True)
            content_layout.addWidget(self._content_label)
        else:
            self._content_label = Text(
                "",
                weight="normal",
                selectable=False,
                parent=self._content_container,
            )
            self._content_label.setWordWrap(True)
            content_layout.addWidget(self._content_label)

        clip_layout = QVBoxLayout(self._clip_wrapper)
        clip_layout.setContentsMargins(0, 0, 0, 0)
        clip_layout.setSpacing(0)
        clip_layout.addWidget(self._content_container)

        layout.addWidget(self._clip_wrapper)

        # ---- 分割线（在条目最底部，各条目之间分隔） ----
        self._divider = QFrame(self)
        self._divider.setFrameShape(QFrame.Shape.HLine)
        self._divider.setFrameShadow(QFrame.Shadow.Plain)
        self._divider.setFixedHeight(1)
        layout.addWidget(self._divider)

        # ---- 折叠动画（由 animation/collapse.py 统一管理） ----
        self._collapse_anim = CollapseAnimation(
            content=self._content_container,
            wrapper=self._clip_wrapper,
            expanded=self._expanded,
        )

        # 箭头旋转动画（独立管理）
        self._rotation_anim = None

        # 按压反馈只作用于两侧图标，标题和副标题保持原色。
        self._trigger_opacity = QGraphicsOpacityEffect(self._indicator)
        self._indicator.setGraphicsEffect(self._trigger_opacity)
        start_icon_opacity = QGraphicsOpacityEffect(self._start_icon_label)
        self._start_icon_label.setGraphicsEffect(start_icon_opacity)
        start_icon_opacity.setOpacity(1.0)
        self._trigger_opacity.opacityChanged.connect(start_icon_opacity.setOpacity)
        self._trigger_opacity.setOpacity(1.0)

        # 禁用状态
        if self._is_disabled:
            self.setEnabled(False)

    # ---- 样式应用（由 Accordion 调用） ----

    def _apply_styles(
        self,
        theme: str,
        variant: str,
        size: str,
        show_divider: bool,
        radius: str = "md",
    ):
        """应用父级 Accordion 注入的样式配置。

        Args:
            theme: 主题名，作为取色依据。
            variant: light / shadow / bordered / splitted，决定子项 QSS。
            size: 尺寸档位，决定字号与图标尺寸。
            show_divider: 是否显示底部分割线。
            radius: splitted 变体的卡片圆角。

        Note:
            本方法由父级 Accordion 在 add_item / set_* 时调用，独立使用时
            不会被触发；_content_label 的 Text 仍是 auto 主题，改色即可。
        """
        self._theme = theme
        self._variant = variant
        self._size = size
        self._show_divider = show_divider
        self._radius = radius
        updates_enabled = self.updatesEnabled()
        self.setUpdatesEnabled(False)

        is_dark = theme == "dark"
        dc = HEROUI_COLORS["default"]
        size_config = ACCORDION_SIZES.get(size, ACCORDION_SIZES["md"])

        # 标题字体
        title_color = dc[100] if is_dark else dc[900]
        subtitle_color = dc[400] if is_dark else dc[500]
        content_color = dc[300] if is_dark else dc[600]
        divider_color = dc[700] if is_dark else dc[200]
        indicator_color = dc[400]

        # 字号：ACCORDION_SIZES 里存的是 "14px" 形式的 CSS 字符串，Text 只接受 int 像素。
        def _px(s: str) -> int:
            return int(str(s).rstrip("px").strip())

        self._title_label.set_size(_px(size_config["title_font_size"]))
        self._title_label.set_color(title_color)

        self._subtitle_label.set_size(_px(size_config["subtitle_font_size"]))
        self._subtitle_label.set_color(subtitle_color)

        if hasattr(self, "_content_label"):
            self._content_label.set_size(_px(size_config["content_font_size"]))
            self._content_label.set_color(content_color)
            # _content_label 是 Text（theme=auto），set_color 后依然按 ThemeProvider 运作，
            # 改完颜色不必再锁主题；Accordion 传进来的 theme 只是取色依据。

        # 分割线: light/shadow/bordered 有分割线，splitted 无
        if show_divider and variant != "splitted":
            self._divider.setStyleSheet(f"background-color: {divider_color}; border: none;")
            self._divider.show()
        else:
            self._divider.hide()

        self._render_start_icon()

        # 指示器颜色（如果有自定义 end_icon 也会跟随着色）
        self._indicator.set_color(QColor(indicator_color))
        self._indicator.setFixedSize(size_config["indicator_size"], size_config["indicator_size"])

        # Trigger / Content padding
        py = size_config["trigger_padding_y"]
        cy = size_config["content_padding_y"]

        # ---- 各变体子项样式 ----
        if variant == "splitted":
            # splitted: 每项独立 Card — 白底 + 圆角
            bg = get_content_background(self._theme)
            border_hint = f"border: 1px solid {dc[800] if is_dark else dc[100]};"
            r = RADIUS.get(radius, RADIUS["md"])
            self.setStyleSheet(f"""
                #heroAccordionItem {{
                    background-color: {bg};
                    {border_hint}
                    border-radius: {r};
                }}
            """)
            self._trigger.layout().setContentsMargins(16, py, 16, py)
            self._content_container.layout().setContentsMargins(16, cy, 16, cy)

        elif variant == "shadow" or variant == "bordered":
            # shadow/bordered: 子项无独立样式，Card 样式在容器上
            self.setStyleSheet(
                "#heroAccordionItem { background: transparent; border: none; border-radius: 0px; }"
            )
            self._trigger.layout().setContentsMargins(0, py, 0, py)
            self._content_container.layout().setContentsMargins(0, cy, 0, cy)

        else:
            # light: 最简洁，无独立样式，无圆角
            self.setStyleSheet(
                "#heroAccordionItem { background: transparent; border: none; border-radius: 0px; }"
            )
            self._trigger.layout().setContentsMargins(0, py, 0, py)
            self._content_container.layout().setContentsMargins(0, cy, 0, cy)

        # 禁用态
        if self._is_disabled:
            self.setStyleSheet(self.styleSheet() + "QWidget { opacity: 0.5; }")
        self.setUpdatesEnabled(updates_enabled)

    # ---- 交互 ----

    def mousePressEvent(self, event):
        """点击标题栏切换展开状态，并按配置显示图标按压反馈。

        Args:
            event: Qt 鼠标按下事件。

        Note:
            仅当点击命中标题栏区域才触发 toggle；禁用态直接忽略。
        """
        if not self._is_disabled and self._trigger.geometry().contains(event.pos()):
            if not self._disable_press_feedback:
                self._trigger_opacity.setOpacity(0.7)
            self.toggle()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        """松开时恢复两侧图标的透明度。

        Args:
            event: Qt 鼠标释放事件。
        """
        self._trigger_opacity.setOpacity(1.0)
        super().mouseReleaseEvent(event)

    def toggle(self):
        """按当前状态切换展开 / 收起。"""
        if self._expanded:
            self.collapse()
        else:
            self.expand()

    def expand(self):
        """展开内容区并旋转指示器到 90°。

        Note:
            已展开且无动画进行时直接返回；展开后 emit expanded_changed(True)。
        """
        if self._expanded and not self._collapse_anim.is_animating:
            return
        self._expanded = True
        self._collapse_anim.expand()
        tween_property(
            self._indicator, "_rotation_anim", b"rotation", 90.0, owner=self, duration=400
        )
        self.expanded_changed.emit(True)

    def collapse(self):
        """收起内容区并把指示器转回 0°。

        Note:
            已收起且无动画进行时直接返回；收起后 emit expanded_changed(False)。
        """
        if not self._expanded and not self._collapse_anim.is_animating:
            return
        self._expanded = False
        self._collapse_anim.collapse()
        tween_property(
            self._indicator, "_rotation_anim", b"rotation", 0.0, owner=self, duration=400
        )
        self.expanded_changed.emit(False)

    # ---- 公共 API ----

    def set_disable_press_feedback(self, disable: bool) -> None:
        """设置是否关闭标题栏图标的按压变淡效果。

        Args:
            disable: True 关闭反馈并立即恢复图标透明度，False 恢复反馈。
        """
        self._disable_press_feedback = bool(disable)
        if self._disable_press_feedback:
            self._trigger_opacity.setOpacity(1.0)

    def set_title(self, text: str):
        """更新标题文字。

        Args:
            text: 新标题。
        """
        self._title_text = text
        self._title_label.setText(text)

    def set_subtitle(self, text: str):
        """更新副标题，空串时隐藏。

        Args:
            text: 新副标题；空串时不占位。
        """
        self._subtitle_text = text
        self._subtitle_label.setText(text)
        self._subtitle_label.setVisible(bool(text))

    def set_content(self, widget: QWidget):
        """替换内容区控件。

        Args:
            widget: 新的内容控件。

        Note:
            旧内容通过 deleteLater 销毁，与 Badge 的不销毁策略不同——
            内容区默认归 item 所有。
        """
        content_layout = self._content_container.layout()
        # 清除旧内容
        while content_layout.count():
            item = content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        content_layout.addWidget(widget)
        self._collapse_anim._measured_width = None
        if hasattr(self, "_content_label"):
            del self._content_label

    def is_expanded(self) -> bool:
        """返回当前展开状态。

        Returns:
            True 表示已展开（含动画进行中的目标态）。
        """
        return self._expanded

    def set_start_icon(self, icon_name: str):
        """设置标题左侧图标。

        Args:
            icon_name: SVG 文件名（不含 .svg 后缀）或内置图标名。
        """
        self._start_icon_name = icon_name
        self._render_start_icon()

    def _render_start_icon(self):
        """按当前主题与尺寸档位刷新左侧图标。"""
        if not self._start_icon_name:
            self._start_icon_label.clear()
            self._start_icon_label.hide()
            return
        is_dark = self._theme == "dark"
        dc = HEROUI_COLORS["default"]
        size = ACCORDION_SIZES.get(self._size, ACCORDION_SIZES["md"])["indicator_size"]
        color = QColor(dc[400] if is_dark else dc[500])
        self._start_icon_label.setFixedSize(size, size)
        self._start_icon_label._set_svg(self._start_icon_name, size, color)
        self._start_icon_label.show()

    def set_end_icon(self, icon_name: str):
        """替换右侧指示器图标。

        Args:
            icon_name: 内置图标名或 SVG 路径；默认 heroicons--chevron-right-solid。
        """
        self._end_icon_name = icon_name
        self._indicator.set_icon(icon_name)
