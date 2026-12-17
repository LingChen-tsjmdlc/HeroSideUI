"""解析 Markdown 并以块级控件和行内富文本显示。

主题切换复用默认文本块。API 见 docs/markdown.md。
"""

from __future__ import annotations

from collections import defaultdict, deque

from markdown_it.token import Token
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...core import ThemeProvider
from ...themes import MARKDOWN_SPACING
from ._inline import InlineOverride
from ._inline_flow import InlineWidget
from ._parser import parse
from ._renderer import BlockRenderer, MarkdownRenderer


def _token_key(token: Token) -> tuple:
    """提取与行号无关的完整渲染内容，供默认块复用。

    Args:
        token: 当前文档块的 token。

    Returns:
        包含内联子项、链接属性和插件元数据的不可变签名。
    """
    return (
        token.type,
        token.tag,
        token.nesting,
        tuple(token.attrs.items()),
        token.level,
        token.content,
        token.markup,
        token.info,
        repr(token.meta),
        token.block,
        token.hidden,
        tuple(_token_key(child) for child in token.children or ()),
    )


class Markdown(QWidget):
    """Markdown 渲染组件。

    用法::

        md = Markdown("# 标题\\n\\n正文 **粗体** 与 [链接](https://x.com)")
        md.set_markdown("...")   # 动态替换内容

    自定义渲染（类似 react-markdown 的 components）::

        # 行内样式（声明式，一次配置到处套用，全程连续框选）——推荐主入口
        md = Markdown(text, inline_styles={
            "strong": {"color": "danger"},
            "em":     {"color": "secondary"},
            "code":   {"bg": "default-100", "fg": "default-700"},
            "link":   {"color": "primary", "underline": "always"},
        })

        # 行内样式的底层入口：返回原始 HTML 片段（inline_styles 表达不了时用）
        md = Markdown(text, inline_overrides={
            "strong": lambda c: f"<span style='color:#f31260'>{c.children}</span>",
        })

        # 块级：返回你自己的 QWidget（块级元素独占整行，可整块替换，不碍行内框选）
        md = Markdown(text, block_renderers={
            "fence":      lambda c: MyCodeSnippet(c.node.content, parent=c.parent),
            "blockquote": lambda c: MyCard(c.render_children(c.parent)),
        })

    Args:
        text:             初始 Markdown 文本
        theme:            "auto" / "light" / "dark"
        inline_styles:    {type: {样式属性}} 声明式配置行内 strong/em/s/code/link 的样式，
                          编译成富文本 → 默认全程连续框选。**推荐主入口。**
        inline_overrides: {type: callable(InlineContext)->str} 覆盖行内默认 HTML（底层入口）
        block_renderers:  {type: callable(BlockContext)->QWidget} 覆盖块级默认 widget，
                          可用 key: paragraph / heading / blockquote / bullet_list /
                          ordered_list / table / hr / fence
        inline_widgets:   {type: callable(InlineWidgetContext)->QWidget} 逃生舱：把行内元素
                          渲染成独立 QWidget。**默认为空**——绝大多数需求用 inline_styles。
                          仅极少数需交互的行内角标才用，该处会打断连续选区。
    """

    def __init__(
        self,
        text: str = "",
        *,
        theme: str = "auto",
        inline_styles: dict[str, dict] | None = None,
        inline_overrides: dict[str, InlineOverride] | None = None,
        block_renderers: dict[str, BlockRenderer] | None = None,
        inline_widgets: dict[str, InlineWidget] | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._text = str(text or "")
        self._theme_mode = theme
        self._theme = self._resolve_theme(theme)
        self._inline_styles = dict(inline_styles) if inline_styles else {}
        self._inline_overrides = dict(inline_overrides) if inline_overrides else {}
        self._block_renderers = dict(block_renderers) if block_renderers else {}
        self._inline_widgets = dict(inline_widgets) if inline_widgets else {}
        self._blocks: list[tuple[tuple, QWidget]] = []
        self._rendered_theme: str | None = None
        self._root = None

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(MARKDOWN_SPACING["block_gap"])
        self._layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self._rebuild()

        if self._theme_mode == "auto":
            ThemeProvider.instance().register(self)

    # ------------------------------------------------------------
    # 工具
    # ------------------------------------------------------------
    @staticmethod
    def _resolve_theme(mode: str) -> str:
        """把主题模式解析为具体 light/dark。

        Args:
            mode: auto / light / dark。

        Returns:
            str: 解析后的实际主题；auto 回落当前 ThemeProvider 主题。
        """
        if mode in ("light", "dark"):
            return mode
        return ThemeProvider.instance().current_theme

    # ------------------------------------------------------------
    # 重建
    # ------------------------------------------------------------
    def _rebuild(self, *, reuse: bool = False) -> None:
        """解析当前文档，内容更新时保留未变化的默认块。

        Args:
            reuse: 允许复用未变化块，并同步默认文本块主题。
        """
        from ._footnote import collect_footnote_texts

        custom = bool(self._block_renderers or self._inline_overrides or self._inline_widgets)
        root = parse(self._text) if self._root is None or custom else self._root
        self._root = root
        reusable = defaultdict(deque)
        if reuse and not (self._block_renderers or self._inline_overrides or self._inline_widgets):
            for key, widget in self._blocks:
                reusable[key].append(widget)
        self.setUpdatesEnabled(False)
        renderer = MarkdownRenderer(
            self._theme,
            inline_overrides=self._inline_overrides,
            block_renderers=self._block_renderers,
            inline_widgets=self._inline_widgets,
            inline_styles=self._inline_styles,
        )
        renderer.footnote_texts = collect_footnote_texts(root)
        footnotes = tuple(sorted(renderer.footnote_texts.items()))
        blocks = []
        try:
            for node in root.children:
                key = (
                    (tuple(_token_key(token) for token in node.to_tokens()), footnotes)
                    if not custom
                    else ()
                )
                widget = reusable[key].popleft() if reusable[key] else None
                if widget is not None and self._rendered_theme != self._theme:
                    if not renderer.refresh_text(node, widget):
                        widget = None
                if widget is None:
                    widget = renderer.render_node(node, self)
                if widget is not None:
                    blocks.append((key, widget))
            retained = {widget for _, widget in blocks}
            for _, widget in self._blocks:
                if widget not in retained:
                    self._layout.removeWidget(widget)
                    widget.hide()
                    widget.deleteLater()
            for index, (_, widget) in enumerate(blocks):
                current = self._layout.itemAt(index)
                if current is None or current.widget() is not widget:
                    self._layout.insertWidget(index, widget)
                if self.isVisible():
                    widget.show()
            self._blocks = blocks
            self._rendered_theme = self._theme
        finally:
            self.setUpdatesEnabled(True)

    # ------------------------------------------------------------
    # 公共 API
    # ------------------------------------------------------------
    def set_markdown(self, text: str) -> None:
        """动态替换 Markdown 内容并重建渲染。

        Args:
            text: 新的 Markdown 文本。
        """
        text = str(text or "")
        if text == self._text and not (
            self._block_renderers or self._inline_overrides or self._inline_widgets
        ):
            return
        self._text = text
        self._root = None
        self._rebuild(reuse=True)

    def markdown(self) -> str:
        """返回当前 Markdown 源文本。

        Returns:
            str: 当前文本。
        """
        return self._text

    def set_inline_overrides(self, overrides: dict[str, InlineOverride]) -> None:
        """设置行内 HTML override（重建渲染）。

        Args:
            overrides: {type: callable(InlineContext)->str}。
        """
        self._inline_overrides = dict(overrides) if overrides else {}
        self._rebuild()

    def set_inline_styles(self, styles: dict[str, dict]) -> None:
        """设置声明的行内样式（重建渲染）。

        Args:
            styles: {type: {样式属性}}。
        """
        self._inline_styles = dict(styles) if styles else {}
        self._rebuild()

    def set_block_renderers(self, renderers: dict[str, BlockRenderer]) -> None:
        """设置块级覆盖渲染器（重建渲染）。

        Args:
            renderers: {type: callable(BlockContext)->QWidget}。
        """
        self._block_renderers = dict(renderers) if renderers else {}
        self._rebuild()

    def set_inline_widgets(self, widgets: dict[str, InlineWidget]) -> None:
        """设置行内 widget 工厂（重建渲染）。

        Args:
            widgets: {type: callable(InlineWidgetContext)->QWidget}。
        """
        self._inline_widgets = dict(widgets) if widgets else {}
        self._rebuild()

    # ------------------------------------------------------------
    # 主题
    # ------------------------------------------------------------
    def set_theme(self, theme: str) -> None:
        """设置主题（auto/light/dark），auto 时注册 ThemeProvider（重建渲染）。

        Args:
            theme: auto 跟随全局；light/dark 硬锁主题。
        """
        previous = self._theme
        if theme == "auto":
            self._theme_mode = "auto"
            self._theme = self._resolve_theme("auto")
            ThemeProvider.instance().register(self)
        else:
            if self._theme_mode == "auto":
                ThemeProvider.instance().unregister(self)
            self._theme_mode = theme
            self._theme = theme
        if previous != self._theme:
            self._rebuild(reuse=True)

    def _apply_provider_theme(self, theme: str) -> None:
        """ThemeProvider 回调：auto 模式下跟随全局主题切换并重建。"""
        if self._theme != theme:
            self._theme = theme
            self._rebuild(reuse=True)

    @property
    def theme(self) -> str:
        """当前实际主题（light/dark）。

        Returns:
            str: 当前主题。
        """
        return self._theme


__all__ = ["Markdown"]
