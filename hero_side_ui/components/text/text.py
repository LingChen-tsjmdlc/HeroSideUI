"""Text 主题感知文字组件：token 解析 + 主题广播 + 共用选区调色板。
API 见 docs/text.md。
"""

from __future__ import annotations

from functools import lru_cache
from typing import ClassVar

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QFocusEvent, QFont, QMouseEvent, QPalette
from PySide6.QtGui import Qt as GuiQt
from PySide6.QtWidgets import QLabel, QWidget

from ...core import (
    ContextMenuProvider,
    FontProvider,
    ThemeProvider,
    make_text_qfont,
    resolve_text_color,
    selection_palette,
)
from ...core.style_apply import apply_font, apply_palette, apply_stylesheet
from ...core.text_style import (
    SIZE_MAP,
    WEIGHT_MAP,
    ColorInput,
    SizeInput,
    WeightInput,
    resolve_text_size,
)
from ...themes.colors import HEROUI_COLORS
from ...themes.theme_values import get_foreground


@lru_cache(maxsize=128)
def _label_font(
    family: str,
    builtin_loaded: bool,
    size_px: int,
    weight: WeightInput,
    rich: bool,
    underline: bool,
) -> QFont:
    # family 和 builtin_loaded 是 make_text_qfont 读到的 FontProvider 状态。
    """构造并缓存标签字体。

    Args:
        family: 缓存所用的字体族。
        builtin_loaded: 内置字体是否已登记。
        size_px: 字号，单位为像素。
        weight: 字体字重。
        rich: 是否采用富文本字体设置。
        underline: 是否添加下划线。

    Returns:
        配置后的标签字体。
    """
    font = make_text_qfont(size_px, weight, style_name=not rich)
    font.setUnderline(underline)
    return font


def _label_colors(
    color: QColor,
    theme: str,
    force_selection_text_color: bool,
    selection_adapts_color: bool,
    palette: QPalette,
    rich: bool = False,
) -> tuple[QPalette, str]:
    """计算标签文字样式及选区配色。

    Args:
        color: 正文颜色。
        theme: 标签的有效主题名。
        force_selection_text_color: 是否强制使用主题选区文字色。
        selection_adapts_color: 选区文字是否跟随正文颜色。
        palette: 要更新的标签调色板。
        rich: 富文本保留透明样式。

    Returns:
        更新后的调色板和标签样式表。
    """
    bg, fg = selection_palette(
        theme,
        force_selection_text_color=force_selection_text_color,
        selection_adapts_color=selection_adapts_color,
        text_color=color,
    )
    palette.setColor(QPalette.ColorRole.Highlight, bg)
    palette.setColor(QPalette.ColorRole.HighlightedText, fg)
    palette.setColor(QPalette.ColorRole.WindowText, color)
    palette.setColor(QPalette.ColorRole.Text, color)
    return palette, "" if not rich else "QLabel { background: transparent; }"


@lru_cache(maxsize=16)
def _default_label_colors(theme: str, foreground: str, primary: str) -> tuple[QPalette, str]:
    # primary 是 selection_palette 读到的当前主题色阶。
    """按主题颜色缓存默认标签配色。

    Args:
        theme: 标签的有效主题名。
        foreground: 主题当前的正文颜色。
        primary: 缓存键使用的当前主题主色。

    Returns:
        默认调色板和标签样式表。
    """
    return _label_colors(QColor(foreground), theme, True, False, QPalette())


# ============================================================
# Text 组件
# ============================================================


class Text(QLabel):
    """主题感知的统一文字组件。API/示例见 ``docs/text.md``。"""

    def __init__(
        self,
        text: str = "",
        *,
        size: SizeInput = "md",
        weight: WeightInput = "normal",
        color: ColorInput = None,
        transparency: float = 1.0,
        selectable: bool = True,
        force_selection_text_color: bool = True,
        selection_adapts_color: bool = False,
        rich_text: bool = False,
        word_wrap: bool = False,
        theme: str = "auto",
        parent: QWidget | None = None,
    ):
        """构造主题感知文字组件并初始化字体、颜色与选区样式。

        Args:
            text: 初始文本内容。
            size: 字号 token。
            weight: 字重 token。
            color: 文字颜色输入。
            transparency: 文字透明度。
            selectable: 是否允许文本选区。
            force_selection_text_color: 是否强制选区文字色。
            selection_adapts_color: 选区色是否随文字色适配。
            rich_text: 是否按富文本渲染。
            word_wrap: 超出宽度时是否自动换行。
            theme: 明暗主题名或 auto。
            parent: Qt 父对象。

        Note:
            无论 theme 是否为 auto 都注册到 FontProvider，以跟随全局字体切换刷新。
        """
        super().__init__(text, parent)

        # ---- 状态 ----
        self._size = size
        self._weight = weight
        self._color_input: ColorInput = color
        self._transparency = self._clamp01(transparency)
        self._selectable: bool = selectable
        self._force_selection_text_color: bool = force_selection_text_color
        self._selection_adapts_color: bool = selection_adapts_color
        self._rich_text: bool = rich_text
        self._theme_mode = theme
        self._theme = self._resolve_theme(theme)

        # 超出宽度时是否自动换行（QLabel 默认截断）
        self.setWordWrap(word_wrap)

        # ---- 字体 ----
        self._apply_font()

        # QLabel 创建文本控制器时会复制当前字体和调色板。
        self._apply_color()

        # ---- QLabel 行为 ----
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._apply_selectable()

        # auto 模式注册到 ThemeProvider
        if self._theme_mode == "auto":
            ThemeProvider.instance().register(self)

        # 任何主题模式都注册到 FontProvider，这样全局字体切换时能同步刷新。
        FontProvider.instance().register(self)
        ContextMenuProvider.register(self)

    # ============================================================
    # 静态工具
    # ============================================================
    @staticmethod
    def _clamp01(v: float) -> float:
        """把数值夹到 0~1，非数值时回退为 1.0。"""
        try:
            v = float(v)
        except (TypeError, ValueError):
            return 1.0
        if v < 0.0:
            return 0.0
        if v > 1.0:
            return 1.0
        return v

    @staticmethod
    def _resolve_theme(mode: str) -> str:
        """把主题模式解析为具体的明暗主题。

        Args:
            mode: 主题模式，light / dark / auto。

        Returns:
            light 或 dark；auto 时取 ThemeProvider 的当前主题。
        """
        if mode in ("light", "dark"):
            return mode
        return ThemeProvider.instance().current_theme

    # ============================================================
    # 字体
    # ============================================================
    def _apply_font(self) -> None:
        """复用相同配置的 QFont。富文本模式不锁定 styleName。"""
        provider = FontProvider.instance()
        font_key = (
            provider.family,
            provider.builtin_loaded,
            resolve_text_size(self._size),
            self._weight,
            self._rich_text,
        )
        sig = (self._size, *font_key)
        if sig == getattr(self, "_font_sig", None):
            return
        self._applied_text_font = _label_font(*font_key, self.font().underline())
        apply_font(self, self._applied_text_font)
        self._font_sig = sig

    # ============================================================
    # 颜色 / 选区
    # ============================================================
    def _current_color(self) -> QColor:
        """返回叠加透明度后的实际文字色。"""
        color = self._color_input
        if color is None and isinstance(self, Subtitle):
            color = HEROUI_COLORS["default"][500 if self._theme == "light" else 400]
        elif color is None and isinstance(self, Caption):
            color = HEROUI_COLORS["default"][400 if self._theme == "light" else 500]
        c = resolve_text_color(color, self._theme)
        # 透明度叠加
        if self._transparency < 1.0:
            new_alpha = c.alphaF() * self._transparency
            c.setAlphaF(new_alpha)
        return c

    def _apply_color(self) -> None:
        """把当前文字色与选区色写入 QPalette 和 QSS。"""
        theme = self._theme
        rich = self.textFormat() == Qt.TextFormat.RichText or (
            self.textFormat() == Qt.TextFormat.AutoText and GuiQt.mightBeRichText(self.text())
        )
        default_colors = (
            self._color_input is None
            and self._transparency == 1.0
            and self._force_selection_text_color
            and not self._selection_adapts_color
            and theme in ("light", "dark")
            and not isinstance(self, (Subtitle, Caption))
        )
        if default_colors:
            sig = (theme, get_foreground(theme), HEROUI_COLORS["primary"][500])
        else:
            color = self._current_color()
            sig = (
                color.rgba(),
                theme,
                self._force_selection_text_color,
                self._selection_adapts_color,
            )
        sig = (*sig, rich)
        if sig == getattr(self, "_color_sig", None):
            return
        palette = QPalette(self.palette())
        if default_colors:
            selection, qss = _default_label_colors(*sig[:-1])
            palette = selection.resolve(palette)
            if rich:
                qss = "QLabel { background: transparent; }"
        else:
            palette, qss = _label_colors(
                color,
                theme,
                self._force_selection_text_color,
                self._selection_adapts_color,
                palette,
                rich,
            )
        self._applied_text_color = palette.color(QPalette.ColorRole.WindowText)
        self._applied_highlight = palette.color(QPalette.ColorRole.Highlight)
        self._applied_highlighted_text = palette.color(QPalette.ColorRole.HighlightedText)
        apply_palette(self, palette)
        apply_stylesheet(self, qss)
        self._color_sig = sig

    def setText(self, text: str) -> None:
        """更新文本并同步自动富文本模式的背景样式。

        Args:
            text: 新的文本内容。
        """
        super().setText(text)
        if hasattr(self, "_color_sig"):
            self._apply_color()

    def setTextFormat(self, format_) -> None:
        """文本格式变化后同步透明背景样式。

        Args:
            format_: Qt 文本格式。
        """
        if self.textFormat() == format_:
            return
        super().setTextFormat(format_)
        if hasattr(self, "_color_sig"):
            self._apply_color()

    def event(self, event):
        """样式抛光后恢复明确的正文与选区调色板。

        Args:
            event: Qt 事件。

        Returns:
            QLabel 的事件处理结果。
        """
        result = super().event(event)
        if event.type() == QEvent.Type.Polish and hasattr(self, "_color_sig"):
            apply_font(self, self._applied_text_font)
            self._color_sig = None
            self._apply_color()
        return result

    def changeEvent(self, event):
        """父样式与调色板改变后恢复组件明确设置的文字颜色。

        Args:
            event: Qt 状态变更事件。
        """
        super().changeEvent(event)
        if event.type() == QEvent.Type.StyleChange and hasattr(self, "_applied_text_font"):
            apply_font(self, self._applied_text_font)
        if (
            event.type() in (QEvent.Type.PaletteChange, QEvent.Type.StyleChange)
            and hasattr(self, "_color_sig")
            and not getattr(self, "_restoring_palette", False)
        ):
            palette = self.palette()
            if all(
                palette.color(role) == expected
                for role, expected in (
                    (QPalette.ColorRole.WindowText, self._applied_text_color),
                    (QPalette.ColorRole.Highlight, self._applied_highlight),
                    (QPalette.ColorRole.HighlightedText, self._applied_highlighted_text),
                )
            ):
                return
            self._restoring_palette = True
            try:
                palette, _ = _label_colors(
                    self._applied_text_color,
                    self._theme,
                    self._force_selection_text_color,
                    self._selection_adapts_color,
                    palette,
                    self.textFormat() != Qt.TextFormat.PlainText,
                )
                apply_palette(self, palette)
            finally:
                self._restoring_palette = False

    # ============================================================
    # 主题切换
    # ============================================================
    def set_theme(self, theme: str) -> None:
        """设置主题，auto 时注册到 ThemeProvider 跟随广播。"""
        if theme == "auto":
            self._theme_mode = "auto"
            self._theme = self._resolve_theme("auto")
            ThemeProvider.instance().register(self)
        else:
            if self._theme_mode == "auto":
                ThemeProvider.instance().unregister(self)
            self._theme_mode = theme
            self._theme = theme
        self._apply_color()

    def _apply_provider_theme(self, theme: str) -> None:
        """响应 ThemeProvider 的主题广播并刷新文字色。

        Note:
            ThemeProvider 广播专用入口，不重新 register/unregister。
        """
        # ThemeProvider 广播专用入口：不重新 register/unregister。
        if self._theme == theme:
            return
        self._theme = theme
        self._apply_color()

    # ============================================================
    # 选区管理
    # ============================================================

    def _clear_selection(self) -> None:
        """清空当前选区，通过置空文本再赋回实现。

        Note:
            QLabel 没有 clearSelection() API，只能置空文本再赋回，并临时关闭
            updates 避免闪烁。
        """
        # QLabel 无 clearSelection() API；重置内部 QTextControl 的唯一手段是
        # “置空文本再赋回”，顺便关 updates 避免闪烁。
        text = self.text()
        if not text:
            return
        self.setUpdatesEnabled(False)
        self.setText("")
        self.setText(text)
        self.setUpdatesEnabled(True)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """非 Shift 左键点击时先清空选区。"""
        if event.button() == Qt.MouseButton.LeftButton and not (
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        ):
            self._clear_selection()
        super().mousePressEvent(event)

    def focusOutEvent(self, event: QFocusEvent) -> None:
        """失去焦点时清空选区，菜单借用期间保留选区。"""
        if (
            event.reason() != Qt.FocusReason.PopupFocusReason
            and not ContextMenuProvider.is_menu_source(self)
        ):
            self._clear_selection()
        super().focusOutEvent(event)

    # ============================================================
    # 公共动态 setter
    # ============================================================
    def set_size(self, size: SizeInput) -> None:
        """设置字号并刷新字体。"""
        self._size = size
        self._apply_font()

    def set_weight(self, weight: WeightInput) -> None:
        """设置字重并刷新字体。"""
        self._weight = weight
        self._apply_font()

    def set_color(self, color: ColorInput) -> None:
        """设置文字色并刷新样式。"""
        self._color_input = color
        self._apply_color()

    def set_transparency(self, transparency: float) -> None:
        """设置透明度，夹到 0~1 后刷新样式。"""
        self._transparency = self._clamp01(transparency)
        self._apply_color()

    def set_force_selection_text_color(self, force: bool) -> None:
        """设置是否强制选区文字色并刷新样式。"""
        self._force_selection_text_color = bool(force)
        self._apply_color()

    def set_selection_adapts_color(self, enabled: bool) -> None:
        """设置选区色是否随文字色适配并刷新样式。"""
        self._selection_adapts_color = bool(enabled)
        self._apply_color()

    # ============================================================
    # selectable
    # ============================================================
    def _apply_selectable(self) -> None:
        """按 selectable 设置文本交互标志与焦点策略。"""
        if self._selectable:
            self.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
            self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        else:
            self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
            self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def set_selectable(self, selectable: bool) -> None:
        """设置是否允许文本选区并刷新交互标志。"""
        self._selectable = bool(selectable)
        self._apply_selectable()

    # ============================================================
    # 只读访问器
    # ============================================================
    @property
    def text_color(self) -> QColor:
        """返回已叠加 transparency 的实际渲染色。"""
        # 已叠加 transparency 的实际渲染色。
        return self._current_color()

    @property
    def theme(self) -> str:
        """返回当前生效的明暗主题名。"""
        return self._theme


# ============================================================
# 向后兼容：Title / Subtitle / Caption / Body
# ============================================================


class Title(Text):
    """主标题 — level=1/2/3 → 2xl/xl/lg Bold。"""

    _LEVEL_SIZE: ClassVar[dict[int, str]] = {1: "2xl", 2: "xl", 3: "lg"}

    def __init__(
        self,
        text: str = "",
        level: int = 1,
        *,
        color: ColorInput = None,
        theme: str = "auto",
        selectable: bool = True,
        parent: QWidget | None = None,
        **kwargs,
    ):
        """按 level 映射 2xl/xl/lg 字号，以 Bold 字重创建主标题。"""
        size = self._LEVEL_SIZE.get(level, "2xl")
        super().__init__(
            text,
            size=size,
            weight="bold",
            color=color,
            selectable=selectable,
            theme=theme,
            parent=parent,
            **kwargs,
        )


class Subtitle(Text):
    """副标题 — sm + 主题感知灰色。"""

    def __init__(
        self,
        text: str = "",
        *,
        color: ColorInput = None,
        theme: str = "auto",
        selectable: bool = True,
        parent: QWidget | None = None,
        **kwargs,
    ):
        """以 sm 字号创建副标题，未指定颜色时按主题取灰色。"""
        super().__init__(
            text,
            size="sm",  # 14px
            weight="normal",
            color=color,
            selectable=selectable,
            theme=theme,
            parent=parent,
            **kwargs,
        )


class Caption(Text):
    """辅助提示 — xs + 最低对比度灰色。"""

    def __init__(
        self,
        text: str = "",
        *,
        color: ColorInput = None,
        theme: str = "auto",
        selectable: bool = True,
        parent: QWidget | None = None,
        **kwargs,
    ):
        """以 xs 字号创建辅助提示，未指定颜色时按主题取灰色。"""
        super().__init__(
            text,
            size="xs",  # 12px
            weight="normal",
            color=color,
            selectable=selectable,
            theme=theme,
            parent=parent,
            **kwargs,
        )


class Body(Text):
    """正文 — 语义化 alias，等价 ``Text(size='md')``；段落默认自动换行。"""

    def __init__(
        self,
        text: str = "",
        *,
        color: ColorInput = None,
        theme: str = "auto",
        selectable: bool = True,
        word_wrap: bool = True,
        parent: QWidget | None = None,
        **kwargs,
    ):
        """以 md 字号创建正文，默认开启自动换行。"""
        super().__init__(
            text,
            size="md",
            weight="normal",
            color=color,
            selectable=selectable,
            word_wrap=word_wrap,
            theme=theme,
            parent=parent,
            **kwargs,
        )


__all__ = [
    "SIZE_MAP",
    "WEIGHT_MAP",
    "Body",
    "Caption",
    "Subtitle",
    "Text",
    "Title",
]
