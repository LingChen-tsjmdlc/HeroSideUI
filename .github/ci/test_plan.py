"""用仓库的实际依赖关系验证增量测试选择。"""

import unittest
from pathlib import Path
from unittest.mock import patch

import plan


class TestPlan(unittest.TestCase):
    """检查只修改文档、测试和不同层级源码的行为。"""

    @classmethod
    def setUpClass(cls):
        """只解析一次仓库中的 Python 文件。"""
        cls.files = {
            p
            for p in plan.git("ls-files", "--", *plan.SOURCES).decode().splitlines()
            if p.endswith(".py")
        }
        cls.graph = plan.dependencies(cls.files)

    def select(self, *paths):
        """模拟一笔提交选中的文件。

        Args:
            *paths: 修改或删除的路径。

        Returns:
            需要执行的 pytest 文件集合。
        """
        with patch.object(plan, "dependencies", return_value=self.graph):
            return plan.select_tests(set(paths), self.files)

    def test_docs_and_version(self):
        """纯文档及自动升版不启动桌面测试。"""
        self.assertFalse(self.select("README.md", "docs/components/button.md", "tests/README.md"))
        for path, template in (
            ("hero_side_ui/__init__.py", b'__version__ = "%s"'),
            ("pyproject.toml", b'[project]\nname = "herosideui"\nversion = "%s"'),
            ("uv.lock", b'[[package]]\nname = "herosideui"\nversion = "%s"'),
        ):
            before = template % b"0.1.0"
            after = template % b"0.1.1"
            self.assertEqual(plan.fingerprint(path, before), plan.fingerprint(path, after))
            self.assertNotEqual(
                plan.fingerprint(path, before), plan.fingerprint(path, after + b"\nextra = 1")
            )
        self.assertNotEqual(
            plan.fingerprint("uv.lock", b'version = "1.2.3"'),
            plan.fingerprint("uv.lock", b'version = "1.2.4"'),
        )

    def test_only_test(self):
        """单个测试改动不扩大到所在目录，删除的文件不传给 pytest。"""
        path = "tests/shared/test_trigger_paint.py"
        self.assertEqual(self.select(path, "tests/components/test_removed.py"), {path})
        self.assertEqual(self.select(path), {path})

    def test_multiple_changes(self):
        """多个组件同时修改时合并去重，兼顾改名和单独新增的测试。"""
        first = "hero_side_ui/components/table/_virtual.py"
        second = "hero_side_ui/components/accordion/accordion.py"
        test = "tests/shared/test_trigger_paint.py"
        self.assertEqual(
            self.select(first, second, test, "README.md"),
            self.select(first) | self.select(second) | {test},
        )

    def test_all_component_packages_have_consumers(self):
        """每个现有组件包都应找到实际使用方的测试。"""
        for path in sorted(self.files):
            if Path(path).match("hero_side_ui/components/*/__init__.py"):
                with self.subTest(path=path):
                    self.assertTrue(self.select(path) - plan.CONTRACTS)

    def test_component(self):
        """通过顶层导入选择组件测试，并覆盖同组件拆分的测试文件。"""
        selected = self.select("hero_side_ui/components/accordion/accordion.py")
        self.assertIn("tests/components/test_accordion.py", selected)
        self.assertNotIn("tests/components/test_slider.py", selected)
        table = self.select("hero_side_ui/components/table/_virtual.py")
        self.assertIn("tests/components/test_table_virtual.py", table)
        self.assertIn("tests/components/test_table.py", table)

    def test_shared(self):
        """选择共享触发器的两个使用方和跨组件回归测试。"""
        selected = self.select("hero_side_ui/_shared/selection/trigger_paint.py")
        self.assertTrue(
            {
                "tests/components/test_autocomplete.py",
                "tests/components/test_select.py",
                "tests/shared/test_trigger_paint.py",
            }
            <= selected
        )
        self.assertNotIn("tests/components/test_accordion.py", selected)

    def test_indirect(self):
        """覆盖探针、演示、主题预设和非组件目录下的测试。"""
        for source, expected in (
            (
                "tests/components/_button_group_demo_probe.py",
                "tests/components/test_button_group_native_shutdown.py",
            ),
            ("examples/tree/demo.py", "tests/components/test_tree_demo.py"),
            (
                "hero_side_ui/themes/component_presets/accordion.py",
                "tests/components/test_accordion.py",
            ),
            ("hero_side_ui/components/markdown/markdown.py", "tests/test_markdown.py"),
            ("hero_side_ui/animation/paint_cache.py", "tests/shared/test_trigger_paint.py"),
        ):
            with self.subTest(source=source):
                self.assertIn(expected, self.select(source))

    def test_batches(self):
        """在单台机器上顺序执行时，每个文件只运行一次。"""
        tests = plan.select_tests(set(), self.files, full=True)
        self.assertEqual(self.select("tests/conftest.py"), tests)
        self.assertEqual(plan.batches(set()), [])
        self.assertEqual(plan.batches({"one.py"}), [["one.py"]])
        groups = plan.batches(tests)
        self.assertTrue(all(0 < len(group) <= 20 for group in groups))
        self.assertEqual([p for group in groups for p in group], sorted(tests))
