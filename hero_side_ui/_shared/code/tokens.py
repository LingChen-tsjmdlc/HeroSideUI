"""共享与主题无关的不可变词法结果。"""

from functools import lru_cache

_CACHE_CHAR_LIMIT = 131072


def lex_tokens(code: str, language: str, *, guess: bool = False) -> tuple:
    """获取源码词法结果，较长文档直接计算。

    Args:
        code: 待高亮源码。
        language: Pygments 语言名。
        guess: 未指定或未知语言时是否推测语言。

    Returns:
        不持有文档或组件的 token 与文本元组。
    """
    if len(code) > _CACHE_CHAR_LIMIT:
        return _lex(code, language, guess)
    return _cached_tokens(code, language, guess)


@lru_cache(maxsize=8)
def _cached_tokens(code: str, language: str, guess: bool) -> tuple:
    """缓存有限长度的八份源码。

    Args:
        code: 待高亮源码。
        language: Pygments 语言名。
        guess: 是否推测未知语言。

    Returns:
        不可变词法结果。
    """
    return _lex(code, language, guess)


def _lex(code: str, language: str, guess: bool) -> tuple:
    """使用现有 Pygments 词法器，保留未知语言的回退路径。

    Args:
        code: 待高亮源码。
        language: Pygments 语言名。
        guess: 是否推测未知语言。

    Returns:
        不可变词法结果。
    """
    from pygments import lex
    from pygments.lexers import get_lexer_by_name, guess_lexer
    from pygments.token import Token
    from pygments.util import ClassNotFound

    try:
        lexer = get_lexer_by_name(language, stripnl=False) if language else guess_lexer(code)
    except ClassNotFound:
        if not guess:
            return ((Token.Text, code),)
        try:
            lexer = guess_lexer(code)
        except ClassNotFound:
            return ((Token.Text, code),)
    return tuple(lex(code, lexer))
