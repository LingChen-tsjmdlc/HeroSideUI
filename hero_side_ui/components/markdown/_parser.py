"""markdown-it-py 封装：CommonMark + GFM 表格/删除线 + 可选脚注/任务列表
（缺插件静默降级）。只做解析不碰 Qt。
"""

from __future__ import annotations

from copy import deepcopy
from functools import lru_cache

from markdown_it import MarkdownIt
from markdown_it.token import Token
from markdown_it.tree import SyntaxTreeNode


def _build_parser() -> MarkdownIt:
    """构造解析器：CommonMark 基础 + 表格 + 删除线 + 脚注 + 任务列表，关闭原始 html 透传。"""
    md = MarkdownIt("commonmark")
    md.enable(["table", "strikethrough"])
    try:
        from mdit_py_plugins.footnote import footnote_plugin

        md.use(footnote_plugin)
    except Exception:
        pass  # 未装 mdit_py_plugins：脚注降级为纯文本，其余不受影响
    try:
        from mdit_py_plugins.tasklists import tasklists_plugin

        md.use(tasklists_plugin)
    except Exception:
        pass  # 未装插件：任务列表降级为普通列表
    # 不渲染用户内嵌的原始 HTML —— 避免把 <script> 之类直接塞进富文本
    md.options["html"] = False
    return md


_PARSER = _build_parser()


def parse(text: str) -> SyntaxTreeNode:
    """把 Markdown 文本解析为 SyntaxTreeNode 根节点。"""
    text = text or ""
    tokens = (
        [_copy_token(token) for token in _tokens(text)]
        if len(text) <= 131072
        else _PARSER.parse(text)
    )
    return SyntaxTreeNode(tokens)


@lru_cache(maxsize=8)
def _tokens(text: str) -> list[Token]:
    """缓存有限长度文档的解析结果，调用方获得独立副本。

    Args:
        text: Markdown 源文本。

    Returns:
        仅供内部缓存的 token 序列。
    """
    return _PARSER.parse(text)


def _copy_token(token: Token) -> Token:
    """复制 token 的可变字段，使渲染回调独立于解析缓存。

    Args:
        token: 缓存中的原始 token。

    Returns:
        子 token、属性、行号和插件元数据均独立的副本。
    """
    return Token(
        token.type,
        token.tag,
        token.nesting,
        token.attrs.copy(),
        token.map.copy() if token.map is not None else None,
        token.level,
        [_copy_token(child) for child in token.children] if token.children is not None else None,
        token.content,
        token.markup,
        token.info,
        deepcopy(token.meta) if token.meta else {},
        token.block,
        token.hidden,
    )


__all__ = ["parse"]
