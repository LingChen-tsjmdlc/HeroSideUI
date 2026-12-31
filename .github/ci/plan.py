"""根据 Git 差异和项目内的导入关系选择 CI 测试，无需安装 Qt。"""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
from collections import defaultdict
from importlib.util import resolve_name
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = "hero_side_ui"
COMPONENTS = PACKAGE + ".components."
SOURCES = ("hero_side_ui", "tests", "examples")
CONTRACTS = {
    "tests/shared/test_import_boundaries.py",
    "tests/shared/test_layer_boundaries.py",
    "tests/shared/test_lazy_exports.py",
    "tests/shared/test_font_contract.py",
    "tests/animation/test_architecture.py",
}


def git(*args):
    """在仓库根目录读取 Git 数据。

    Args:
        *args: Git 子命令及参数。

    Returns:
        未经路径转义的原始输出。
    """
    return subprocess.check_output(["git", *args], cwd=ROOT)


def changed_files(base, head):
    """对比两次提交，保留重命名前后的路径，忽略自动升版和纯注释。

    Args:
        base: 推送前提交或拉取请求的目标提交。
        head: 待验证的提交。

    Returns:
        对运行行为有影响的变更路径和需要规范检查的 Python 路径。
    """
    diff = git("diff", "--name-only", "--no-renames", "-z", base, head, "--")
    paths = {os.fsdecode(p) for p in diff.split(b"\0") if p}
    lint = sorted(p for p in paths if p.endswith(".py") and (ROOT / p).is_file())
    for path in list(paths):
        if not path.endswith(".py") and path not in ("pyproject.toml", "uv.lock"):
            continue
        if not (ROOT / path).is_file():
            continue
        old = subprocess.run(
            ["git", "show", f"{base}:{path}"], cwd=ROOT, capture_output=True, check=False
        )
        if old.returncode:
            continue
        if fingerprint(path, old.stdout) == fingerprint(path, git("show", f"{head}:{path}")):
            paths.remove(path)
    return paths, lint


def fingerprint(path, content):
    """提取文件中需要触发测试的内容。

    Args:
        path: 仓库相对路径。
        content: 文件内容。

    Returns:
        去除项目补丁版本和文档字符串后的可比较内容。
    """
    if path in ("pyproject.toml", "uv.lock"):
        return re.sub(
            rb'(?m)^(name = "herosideui"\nversion = )"\d+\.\d+\.\d+"',
            rb'\1""',
            content.replace(b"\r\n", b"\n"),
        )
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return content
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if ast.get_docstring(node, clean=False) is not None:
                node.body.pop(0)
    if path == "hero_side_ui/__init__.py":
        for stmt in tree.body:
            if isinstance(stmt, ast.Assign) and ast.unparse(stmt.targets[0]) == "__version__":
                stmt.value = ast.Constant("")
    return ast.dump(tree)


def module(path):
    """把 Python 文件路径转换为模块名。

    Args:
        path: 仓库相对路径。

    Returns:
        包或模块的点分名称。
    """
    return path.removesuffix(".py").replace("/", ".").removesuffix(".__init__")


def dependencies(files):
    """按导入名称解析重导出，避免一个组件的改动波及整个包。

    Args:
        files: 仓库中的 Python 文件集合。

    Returns:
        被导入模块到使用方模块的反向依赖表。
    """
    imports = defaultdict(set)
    exports = {}
    reverse = defaultdict(set)
    for path in files:
        owner = module(path)
        package = owner if path.endswith("/__init__.py") else owner.rpartition(".")[0]
        tree = ast.parse((ROOT / path).read_bytes(), filename=path)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                source = resolve_name("." * node.level + (node.module or ""), package)
                for name in node.names:
                    imports[owner].add((source, name.name))
                    if owner == package and name.name != "*":
                        exports[owner, name.asname or name.name] = (source, name.name)
            elif isinstance(node, ast.Import):
                for name in node.names:
                    imports[owner].add((name.name, ""))
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                # 部分原生窗口测试通过子进程执行独立探针。
                probe = node.value
                if probe.endswith(".py") and owner.startswith("tests."):
                    target = probe if "/" in probe else str(Path(path).parent / probe)
                    reverse[module(Path(target).as_posix())].add(owner)

    for owner, names in imports.items():
        # 聚合入口已按名称解析，不能再将无关的重导出互相连接。
        if owner in (
            "hero_side_ui",
            "hero_side_ui.components",
            "hero_side_ui.animation",
            "hero_side_ui.core",
            "hero_side_ui.themes",
            "hero_side_ui.themes.component_presets",
            "hero_side_ui.utils",
        ):
            continue
        for source, name in names:
            seen = set()
            while (source, name) not in seen:
                seen.add((source, name))
                if source.startswith(SOURCES):
                    reverse[source].add(owner)
                    if name:
                        reverse[f"{source}.{name}"].add(owner)
                if (source, name) not in exports:
                    break
                source, name = exports[source, name]
    return reverse


def select_tests(paths, files, *, full=False):
    """选出修改的测试及受源码、共享夹具和示例影响的测试。

    Args:
        paths: 包含新增、修改和删除的路径集合。
        files: 当前版本中的 Python 文件集合。
        full: 是否由维护者手动要求全量测试。

    Returns:
        当前仍存在的测试文件集合。
    """
    tests = {p for p in files if p.startswith("tests/") and Path(p).match("test_*.py")}
    if full or "tests/conftest.py" in paths:
        return tests
    selected = tests & paths
    if "benchmarks/fixtures.py" in paths:
        selected.add("tests/components/test_tabs.py")
    if ".hooks/check_docstrings.py" in paths:
        selected.add("tests/shared/test_docstring_hook.py")
    sources = {
        p
        for p in paths
        if p.startswith(("hero_side_ui/", "tests/", "examples/"))
        and (p.endswith(".py") or p.startswith(("hero_side_ui/resources/", "examples/")))
    }
    if not sources - selected:
        return selected & tests

    reverse = dependencies(files)
    affected = {module(p) for p in sources}
    if any(p.startswith("hero_side_ui/") and p.endswith(".py") for p in sources):
        selected.update(CONTRACTS)
    if "hero_side_ui/animation/paint_cache.py" in sources:
        selected.add("tests/shared/test_trigger_paint.py")
    for path in sources:
        if path.endswith("/conftest.py"):
            selected.update(t for t in tests if t.startswith(path.removesuffix("conftest.py")))
        if path.startswith("hero_side_ui/resources/icons/"):
            selected.update({"tests/utils/test_icon_resources.py", "tests/components/test_icon.py"})
        if path.startswith("hero_side_ui/resources/fonts/"):
            selected.update(
                {"tests/core/test_font_provider.py", "tests/shared/test_font_contract.py"}
            )
        if path.startswith("hero_side_ui/themes/component_presets/"):
            affected.add(COMPONENTS + Path(path).stem)
        if path.startswith("examples/"):
            folder = path.split("/")[1]
            if len(path.split("/")) > 2:
                affected.add(f"examples.{folder}.demo")
                selected.update(
                    t for t in tests if Path(t).stem in {f"test_{folder}_demo", f"test_{folder}"}
                )

    changed_components = {".".join(m.split(".")[:3]) for m in affected if m.startswith(COMPONENTS)}
    pending = list(affected)
    while pending:
        current = pending.pop()
        consumers = set(reverse[current])
        if current.startswith(COMPONENTS):
            # 同一组件的内部实现和公开入口由同一批测试覆盖。
            family = ".".join(current.split(".")[:3])
            # 覆盖本组件和直接使用它的组件，不经全局 Provider 扩展到整个应用。
            allowed = ("tests.", "examples.")
            if family in changed_components:
                allowed += (COMPONENTS, "hero_side_ui._text_context_menu")
            consumers = {m for m in consumers if m.startswith(allowed)}
            consumers.add(family)
        if current.startswith(("tests.", "examples.", "hero_side_ui._text_context_menu")):
            consumers = {m for m in consumers if m.startswith(("tests.", "examples."))}
        for consumer in consumers - affected:
            affected.add(consumer)
            pending.append(consumer)
    selected.update(p for p in tests if module(p) in affected)
    return selected & tests


def batches(tests):
    """将测试分批交给同一台 macOS 运行器顺序执行。

    Args:
        tests: 选中的测试文件集合。

    Returns:
        每批最多包含 20 个文件，未选中测试时返回空列表。
    """
    files = sorted(tests)
    size = 20
    return [files[i : i + size] for i in range(0, len(files), size)]


def main():
    """生成测试批次、变更文件列表和工作流摘要。"""
    full = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
    files = {
        p for p in git("ls-files", "-z", "--", *SOURCES).decode().split("\0") if p.endswith(".py")
    }
    if full:
        paths, lint = set(), sorted(files)
    else:
        base = os.environ["BASE_SHA"]
        if not base.strip("0"):
            # 新分支没有 before，按与主分支的分叉点计算。
            base = git("merge-base", "origin/main", "HEAD").decode().strip()
        elif subprocess.run(["git", "cat-file", "-e", base], cwd=ROOT, check=False).returncode:
            # 强推可能让旧提交脱离当前历史，不能因此默默跳过测试。
            git("fetch", "--no-tags", "--depth=1", "origin", base)
        paths, lint = changed_files(base, "HEAD")
    tests = select_tests(paths, files, full=full)
    package = (
        full
        or any(p.startswith("hero_side_ui/") for p in paths)
        or bool(paths & {"pyproject.toml", "uv.lock", ".python-version"})
    )
    if "ruff.toml" in paths:
        lint = sorted(files)
    results = {
        "batches": batches(tests),
        "has_tests": bool(tests),
        "package": package,
        "lint": lint,
        "verify": full
        or any(p.startswith(".github/ci/") or p == ".github/workflows/ci.yml" for p in paths),
    }
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf8") as out:
        for key, value in results.items():
            print(f"{key}={json.dumps(value, separators=(',', ':'))}", file=out)
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf8") as out:
        print(f"### 本次选择 {len(tests)} 个测试文件，检查 {len(lint)} 个 Python 文件", file=out)
        for path in sorted(tests):
            print(f"- `{path}`", file=out)


if __name__ == "__main__":
    main()
