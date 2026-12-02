"""检查新增或更新的 Python 定义是否使用 Google 风格文档字符串。"""

import ast
import re
import subprocess
import sys
import tokenize
from collections.abc import Iterator
from pathlib import Path

_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_DEFINITIONS = (*_FUNCTIONS, ast.ClassDef)
_CORE_SECTIONS = {"Args", "Returns", "Yields", "Raises", "Attributes"}
_ARGUMENT = re.compile(r"^ {4}\*{0,2}(\w+)(?:\s+\(.*\))?:\s*", re.MULTILINE)


def _definitions(tree: ast.Module) -> Iterator[tuple[str, ast.AST]]:
    """遍历模块和定义，保留限定名称及重复定义的顺序。

    Args:
        tree: 要检查的模块语法树。

    Yields:
        可用于比较新旧定义的键，以及对应的语法节点。
    """
    seen: dict[tuple[str, ...], int] = {}

    def visit(node: ast.AST, scope: tuple[str, ...]) -> Iterator[tuple[str, ast.AST]]:
        """在类和函数中递归记录内层定义。

        Args:
            node: 当前语法节点。
            scope: 当前定义所在的类和函数名。

        Yields:
            当前节点及其子定义的定位键和语法节点。
        """
        if isinstance(node, _DEFINITIONS):
            name = (*scope, node.name)
            repeat = seen.get(name, 0) + 1
            seen[name] = repeat
            scope = (*scope, f"{node.name}#{repeat}")
            yield ".".join(scope), node
        for child in ast.iter_child_nodes(node):
            visitable = isinstance(child, (ast.stmt, ast.ExceptHandler, ast.match_case))
            if visitable:
                yield from visit(child, scope)

    yield "", tree
    yield from visit(tree, ())


def _fingerprint(node: ast.AST) -> tuple:
    """记录文档字符串及其所描述的签名。

    Args:
        node: 模块、类或函数节点。

    Returns:
        比较历史版本时使用的文档字符串及签名信息。
    """
    doc = ast.get_docstring(node)
    if isinstance(node, _FUNCTIONS):
        return doc, ast.dump(node.args), ast.dump(node.returns) if node.returns else None
    if isinstance(node, ast.ClassDef):
        return (doc, *(ast.dump(base) for base in node.bases))
    return (doc,)


def _body_nodes(node: ast.FunctionDef | ast.AsyncFunctionDef) -> Iterator[ast.AST]:
    """遍历函数自身的语法节点。

    Args:
        node: 待检查的函数。

    Yields:
        函数体中的节点，跳过内嵌定义和匿名函数。
    """
    pending = list(node.body)
    while pending:
        child = pending.pop()
        if not isinstance(child, (*_DEFINITIONS, ast.Lambda)):
            yield child
            pending.extend(ast.iter_child_nodes(child))


def _function_sections(node: ast.FunctionDef | ast.AsyncFunctionDef, sections: dict) -> list[str]:
    """检查函数参数、返回值或产出值是否有相应小节。

    Args:
        node: 待检查的函数。
        sections: 文档中已有的 Google 小节及内容。

    Returns:
        缺失的参数、返回值或产出值说明。
    """
    problems = []
    names = {
        ast.unparse(decorator.func if isinstance(decorator, ast.Call) else decorator).split(".")[-1]
        for decorator in node.decorator_list
    }
    args = node.args
    arguments = [*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg]
    expected = {arg.arg for arg in arguments if arg is not None and arg.arg not in {"self", "cls"}}
    if not node.name.startswith("test_") and "fixture" not in names:
        missing = expected - set(_ARGUMENT.findall("\n".join(sections.get("Args", []))))
        if missing:
            problems.append(f"Args 缺少参数说明：{', '.join(sorted(missing))}")

    body = tuple(_body_nodes(node))
    if any(isinstance(child, (ast.Yield, ast.YieldFrom)) for child in body):
        if "Yields" not in sections:
            problems.append("生成器缺少 Yields 小节")
    elif not names.intersection({"property", "cached_property", "getter"}) and any(
        isinstance(child, ast.Return)
        and child.value is not None
        and not (isinstance(child.value, ast.Constant) and child.value.value is None)
        for child in body
    ):
        if "Returns" not in sections:
            problems.append("返回值缺少 Returns 小节")
    return problems


def _check_docstring(node: ast.AST) -> list[str]:
    """检查单个模块、类或函数的文档字符串。

    Args:
        node: 待检查的语法节点。

    Returns:
        文档字符串的检查结果，空列表表示合规。
    """
    doc = ast.get_docstring(node)
    if not doc:
        return ["缺少 Google 风格文档字符串"]
    summary, *body = doc.splitlines()
    problems = []
    if not summary.endswith(("。", "！", "？", ".", "!", "?")):
        problems.append("摘要应以句末标点结束")
    if len(summary) > 40:
        problems.append("摘要超过 40 个字符")
    if isinstance(node, ast.Module) and len(body) >= 15:
        problems.append("模块说明超过 15 行")
    if body and body[0]:
        problems.append("摘要和后续说明之间应有空行")

    sections: dict[str, list[str]] = {}
    section = None
    for line in body:
        if re.fullmatch(r"[A-Za-z][A-Za-z ]*:", line):
            section = line[:-1]
            if section in sections:
                problems.append(f"重复的小节：{section}")
            sections[section] = []
        elif section is not None and line:
            sections[section].append(line)
    for section in sorted(sections.keys() & _CORE_SECTIONS):
        lines = sections[section]
        if not lines or not all(line.startswith("    ") for line in lines):
            problems.append(f"{section} 小节应有内容，并至少缩进四格")
    if isinstance(node, _FUNCTIONS):
        problems.extend(_function_sections(node, sections))
    return problems


def _check_source(source: str, baseline: str | bytes | None) -> Iterator[tuple[int, str]]:
    """检查新增定义及其签名或文档字符串发生变化的定义。

    Args:
        source: 待提交的 Python 源文本。
        baseline: HEAD 中对应文件的 Python 源文本，新文件传 None。

    Yields:
        有问题的定义行号和诊断。
    """
    previous = (
        {key: _fingerprint(node) for key, node in _definitions(ast.parse(baseline))}
        if baseline is not None
        else {}
    )
    for key, node in _definitions(ast.parse(source)):
        fingerprint = _fingerprint(node)
        if previous.get(key) == fingerprint:
            continue
        if (
            isinstance(node, ast.Module)
            and not fingerprint[0]
            and not any(isinstance(statement, _DEFINITIONS) for statement in node.body)
        ):
            continue
        # 重载声明及保持继承契约的覆盖方法可以沿用实现方的文档。
        if (
            not fingerprint[0]
            and isinstance(node, _FUNCTIONS)
            and any(
                ast.unparse(decorator).split(".")[-1]
                in {"overload", "override", "setter", "deleter"}
                for decorator in node.decorator_list
            )
        ):
            continue
        for message in _check_docstring(node):
            yield getattr(node, "lineno", 1), message


def main(paths: list[str]) -> int:
    """检查提交钩子传入的文件并报告问题。

    Args:
        paths: Git 工作区内待检查的文件路径。

    Returns:
        检查通过时返回 0，有问题时返回 1。
    """
    if not paths:
        return 0
    root = Path(
        subprocess.check_output(["git", "rev-parse", "--show-toplevel"], encoding="utf-8").strip()
    ).resolve()
    failed = False
    for name in paths:
        path = Path(name)
        if path.suffix not in {".py", ".pyi"} or not path.is_file():
            continue
        relative = path.resolve().relative_to(root).as_posix()
        result = subprocess.run(
            ["git", "show", f"HEAD:{relative}"], cwd=root, capture_output=True, check=False
        )
        with tokenize.open(path) as source:
            try:
                baseline = result.stdout if result.returncode == 0 else None
                messages = list(_check_source(source.read(), baseline))
            except (SyntaxError, UnicodeDecodeError) as error:
                messages = [(getattr(error, "lineno", None) or 1, str(error))]
        for line, message in messages:
            print(f"{relative}:{line}: {message}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
