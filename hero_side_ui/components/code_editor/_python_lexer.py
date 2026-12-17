"""沿用 Pygments Python 规则，从安全的词法状态恢复编辑扫描。"""

from bisect import bisect_right

from pygments.lexer import ExtendedRegexLexer, LexerContext
from pygments.lexers.python import PythonLexer
from pygments.token import Text, Whitespace


class PythonDocumentLexer:
    """保留根状态检查点，局部编辑复用此前的词法结果。"""

    def __init__(self, lexer: PythonLexer):
        """使用组件已选定的 Python 词法规则。

        Args:
            lexer: 未安装过滤器的原生 PythonLexer。
        """
        self._lexer = lexer
        self._source = ""
        self._tokens = []
        self._checkpoints = []
        self.start = 0
        self.reused_tokens = 0

    def scan(self, source: str) -> list:
        """从变化前的完整语句边界扫描，保留跨行字符串状态。

        Args:
            source: QTextDocument 当前完整源码。

        Returns:
            与原生词法器一致的偏移、类型和文本列表。
        """
        text = self._lexer._preprocess_lexer_input(source)
        common = 0
        for old, new in zip(self._source, text, strict=False):
            if old != new:
                break
            common += 1
        # 上一非空行保留整行前瞻，缩进空行可能属于后面的文档字符串。
        boundary = text.rfind("\n", 0, common)
        boundary = text.rfind("\n", 0, max(0, boundary)) + 1
        while boundary and not text[boundary : text.find("\n", boundary)].strip():
            boundary = text.rfind("\n", 0, boundary - 1) + 1
        checkpoint = bisect_right(self._checkpoints, (boundary, len(self._tokens))) - 1
        start, count = self._checkpoints[checkpoint] if checkpoint >= 0 else (0, 0)
        self.start = start
        self.reused_tokens = count
        tokens = self._tokens[:count]
        checkpoints = self._checkpoints[: max(0, checkpoint)]
        context = LexerContext(text, start)
        for position, token, value in ExtendedRegexLexer.get_tokens_unprocessed(
            self._lexer, context=context
        ):
            if (
                context.pos == position
                and context.stack == ["root"]
                and (position == 0 or (token is Whitespace and value == "\n"))
            ):
                checkpoints.append((position, len(tokens)))
            # RegexLexer 的错误换行使用 Whitespace，扩展实现使用 Text。
            if token is Text and value == "\n":
                token = Whitespace
            tokens.append((position, token, value))
        self._source = text
        self._tokens = tokens
        self._checkpoints = checkpoints
        return tokens
