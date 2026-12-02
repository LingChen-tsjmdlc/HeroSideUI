"""验证提交钩子对新增或更新的 Python 定义执行文档检查。"""

import runpy
from pathlib import Path
from textwrap import dedent

import pytest

_HOOK = Path(__file__).resolve().parents[2] / ".hooks" / "check_docstrings.py"
_check_source = runpy.run_path(str(_HOOK))["_check_source"]

_EXAMPLE = dedent('''\
    """演示文档字符串检查。"""

    def next_page(index):
        """读取下一页的索引。

        Args:
            index: 当前页索引。

        Returns:
            下一页的索引。
        """
        return index + 1
    ''')


def test_hook_accepts_chinese_google_docstrings():
    """接受中文摘要与标准参数和返回值小节。"""
    assert list(_check_source(_EXAMPLE, None)) == []


def test_hook_accepts_english_google_docstrings():
    """英文文档字符串也使用同样的 Google 小节。"""
    source = (
        _EXAMPLE.replace("演示文档字符串检查。", "Show how to look up page indexes.")
        .replace("读取下一页的索引。", "Return the next page index.")
        .replace("当前页索引。", "Current page index.")
        .replace("下一页的索引。", "The next page index.")
    )
    assert list(_check_source(source, None)) == []


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("def next_page(index)", "def next_page(index, step=1)", "Args 缺少参数说明：step"),
        ("读取下一页的索引。", "Return the next page", "摘要应以句末标点结束"),
        ("    Returns:\n        下一页的索引。\n", "", "返回值缺少 Returns"),
    ],
)
def test_hook_reports_docstring_or_signature_changes(old, new, message):
    """报告新签名漏写参数以及摘要和返回值说明错误。"""
    diagnostics = list(_check_source(_EXAMPLE.replace(old, new), _EXAMPLE))
    assert any(line == 3 and message in diagnostic for line, diagnostic in diagnostics)


def test_hook_skips_historical_definitions_without_documentation_changes():
    """已有定义只改实现时，历史文档问题不会阻塞提交。"""
    original = "def old(value):\n    return value\n"
    assert list(_check_source(original.replace("return value", "return value + 1"), original)) == []
    changed = original + "\ndef new():\n    pass\n"
    assert list(_check_source(changed, original)) == [(4, "缺少 Google 风格文档字符串")]


def test_hook_accepts_an_inherited_override():
    """显式沿用继承契约的方法可以使用基类文档。"""
    source = dedent('''\
        """演示继承文档的覆盖方法。"""

        @override
        def next_page(index):
            return index + 1
        ''')
    assert list(_check_source(source, None)) == []


def test_hook_requires_yields_for_generators():
    """检查生成器的产出值小节。"""
    source = dedent('''\
        """演示生成器的文档字符串。"""

        def pages():
            """依次生成页码。"""
            yield 1
        ''')
    assert list(_check_source(source, None)) == [(3, "生成器缺少 Yields 小节")]
