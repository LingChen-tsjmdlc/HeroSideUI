"""从示例目录加载组件展厅的索引。"""

import json
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QThread


@dataclass(frozen=True, slots=True)
class ComponentEntry:
    """组件名称、分类及对应的独立演示入口。"""

    name: str
    label: str
    category: str
    demo: Path


class CatalogLoader(QThread):
    """在后台读取目录并检查独立示例是否存在。"""

    def __init__(self, path: Path, parent=None) -> None:
        """准备一次索引读取。

        Args:
            path: 与启动 Demo 同目录的 JSON 索引文件。
            parent: 管理加载线程生命周期的 Qt 对象。
        """
        super().__init__(parent)
        self._path = path
        self.entries: tuple[ComponentEntry, ...] = ()
        self.error: str | None = None

    def run(self) -> None:
        """读取索引，并保留结果供 GUI 线程在 finished 后接收。"""
        try:
            self.entries = read_catalog(self._path)
        except (OSError, ValueError) as error:
            self.error = str(error)


def read_catalog(path: Path) -> tuple[ComponentEntry, ...]:
    """读取组件目录并解析本机示例路径。

    Args:
        path: 与启动 Demo 同目录的 JSON 索引文件。

    Returns:
        按分类和展示顺序排列的组件条目。

    Raises:
        OSError: 索引无法读取或对应演示文件缺失。
        ValueError: 目录格式无效或组件名称重复。
    """
    groups = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(groups, dict) or not groups:
        raise ValueError("组件目录为空或格式无效")
    examples = path.parent.parent
    entries = []
    names = set()
    for category, rows in groups.items():
        if not category or not isinstance(rows, list) or not rows:
            raise ValueError(f"组件分类格式无效：{category}")
        for row in rows:
            if (
                not isinstance(row, list)
                or len(row) != 3
                or any(not isinstance(field, str) or not field.strip() for field in row)
            ):
                raise ValueError(f"组件条目格式无效：{category}")
            name, label, folder = row
            if name.casefold() in names or not folder.isidentifier():
                raise ValueError(f"组件名称重复或示例目录无效：{name}")
            demo = examples / folder / "demo.py"
            if not demo.is_file():
                raise FileNotFoundError(f"找不到 {name} 的示例：{demo}")
            names.add(name.casefold())
            entries.append(ComponentEntry(name, label, category, demo))
    return tuple(entries)
