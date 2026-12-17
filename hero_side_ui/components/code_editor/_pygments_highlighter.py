"""缓存文档块高亮，Python 长文从变化前的安全词法状态恢复扫描。"""

from __future__ import annotations

from pygments.token import _TokenType
from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat, QTextDocument

from ..._shared.code import token_color
from ..._shared.code.tokens import lex_tokens
from ...themes import CODE_EDITOR_SYNTAX
from ._python_lexer import PythonDocumentLexer

_MAX_LEX_LINES = 20000


class PygmentsHighlighter(QSyntaxHighlighter):
    """保留 Pygments 语言规则，复用文档块和长文 Python 词法前缀。

    Args:
        doc:      编辑器的 document()
        language: pygments lexer 短名（如 "python" / "json" / "sql"）；识别失败降级纯文本
        theme:    "light" / "dark"
    """

    def __init__(self, doc: QTextDocument, language: str, theme: str) -> None:
        """创建高亮器并按语言取 lexer。

        Args:
            doc: 编辑器的 QTextDocument。
            language: pygments lexer 短名（python / json / sql 等）；
                识别失败时降级为无高亮纯文本。
            theme: light / dark。
        """
        super().__init__(doc)
        self._theme = theme
        self._language = language
        self._source: str | None = None
        self._lexer = None
        self._cache: dict[int, list[tuple[int, int, _TokenType]]] = {}
        try:
            from pygments.lexers import get_lexer_by_name

            self._lexer = get_lexer_by_name(language, stripnl=False)
        except Exception:
            self._lexer = None
        self._fmt_cache: dict[str, QTextCharFormat] = {}
        self._token_formats: dict[_TokenType, QTextCharFormat] = {}
        self._python_lexer = None

    # -- 对外 --------------------------------------------------------------

    def set_theme(self, theme: str) -> None:
        """切换主题并复用现有词法结果重新着色。

        Args:
            theme: light / dark。
        """
        self._theme = theme
        self._fmt_cache.clear()
        self._token_formats.clear()
        self.rehighlight()

    def set_language(self, language: str) -> None:
        """切换语言并重建高亮缓存。

        Args:
            language: pygments lexer 短名；识别失败降级纯文本。
        """
        try:
            from pygments.lexers import get_lexer_by_name

            self._lexer = get_lexer_by_name(language, stripnl=False)
        except Exception:
            self._lexer = None
        self._language = language
        self._source = None
        self._python_lexer = None
        self.rescan()
        if self._lexer is None:
            self.rehighlight()

    def rescan(self) -> None:
        """更新词法缓存，仅对格式变化的块重新着色。

        Note:
            lexer 为空或文档块数超过 _MAX_LEX_LINES 时直接跳过，
            避免大文件重扫卡住 UI。
        """
        doc = self.document()
        if self._lexer is None or doc.blockCount() > _MAX_LEX_LINES:
            if self._cache:
                self._cache.clear()
                self._source = None
                self._python_lexer = None
                self.rehighlight()
            return
        source = doc.toPlainText()
        if source == self._source:
            self.rehighlight()
            return
        new_cache = {}
        block, position = 0, 0
        from pygments.lexers.python import PythonLexer

        if (
            type(self._lexer) is PythonLexer
            and not self._lexer.filters
            and not source.startswith("\ufeff")
            and (len(source) > 4096 or self._python_lexer is not None)
        ):
            if self._python_lexer is None:
                self._python_lexer = PythonDocumentLexer(self._lexer)
            scanned = self._python_lexer.scan(source)
            start = self._python_lexer.start
            if start:
                block = source.count("\n", 0, start)
                prefix = source[source.rfind("\n", 0, start) + 1 : start]
                position = len(prefix.encode("utf-16-le")) // 2
                new_cache = {
                    number: spans for number, spans in self._cache.items() if number <= block
                }
            tokens = (
                (token, value) for _, token, value in scanned[self._python_lexer.reused_tokens :]
            )
        else:
            self._python_lexer = None
            tokens = lex_tokens(source, self._language)
        for ttype, value in tokens:
            for index, seg in enumerate(value.split("\n")):
                if index:
                    block += 1
                    position = 0
                length = len(seg) if seg.isascii() else len(seg.encode("utf-16-le")) // 2
                if seg:
                    new_cache.setdefault(block, []).append((position, position + length, ttype))
                position += length
        previous, self._cache = self._cache, new_cache
        self._source = source
        if not previous:
            self.rehighlight()
            return
        for number in previous.keys() | new_cache.keys():
            if previous.get(number) != new_cache.get(number):
                target = doc.findBlockByNumber(number)
                if target.isValid():
                    self.rehighlightBlock(target)

    # -- 内部 --------------------------------------------------------------

    def _fmt(self, hex_color: str) -> QTextCharFormat:
        """取（或缓存构造）某个颜色对应的文本格式。

        Args:
            hex_color: 十六进制颜色字符串。

        Returns:
            已设置前景色的 QTextCharFormat，按颜色缓存复用。
        """
        fmt = self._fmt_cache.get(hex_color)
        if fmt is None:
            fmt = QTextCharFormat()
            fmt.setForeground(QColor(hex_color))
            self._fmt_cache[hex_color] = fmt
        return fmt

    # QSyntaxHighlighter 接口 ----------------------------------------------

    def highlightBlock(self, text: str) -> None:  # type: ignore[override]
        """QSyntaxHighlighter 回调：查缓存给当前 block 上色。

        Args:
            text: 当前 block 的文本（未直接使用，位置依缓存记录）。
        """
        spans = self._cache.get(self.currentBlock().blockNumber())
        if not spans:
            return
        syntax = CODE_EDITOR_SYNTAX["dark" if self._theme == "dark" else "light"]
        for start, end, token in spans:
            if end > start:
                fmt = self._token_formats.get(token)
                if fmt is None:
                    fmt = self._fmt(token_color(token, syntax))
                    self._token_formats[token] = fmt
                self.setFormat(start, end - start, fmt)


__all__ = ["PygmentsHighlighter"]
