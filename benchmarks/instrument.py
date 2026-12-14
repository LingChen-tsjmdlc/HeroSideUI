"""统计基准场景的工作量，与耗时放在一起记录。

耗时单独看会掩盖原因：同样是 60 ms，可能是创建了 900 个控件，也可能是
只创建了 3 个但把样式下发了 900 次。这里把两类证据一起收。

分两种手段：

* :class:`Meter` 靠 Qt 事件过滤器统计布局、样式、绘制和更新的请求量。
  只能看到已存在的控件，因此用于显示、滚动、重绘和交互阶段。
* :class:`ClassHooks` 临时包装组件的类方法，统计样式下发、空态重建和行
  绑定等调用次数。类级包装对构造期新产生的实例同样生效，因此构建阶段用
  它，构造结束后立即还原。
"""

from __future__ import annotations

import functools
import weakref
from collections import Counter
from typing import Any

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QWidget


class Meter(QObject):
    """按 Qt 事件统计一段操作期间的布局、样式与绘制工作量。"""

    def __init__(self) -> None:
        """创建空计数器，尚未挂到任何控件。"""
        super().__init__()
        self.counts: Counter[str] = Counter()
        self._watched: weakref.WeakSet = weakref.WeakSet()

    def watch(self, root) -> int:
        """给控件及其当前全部子件增量安装观察器。

        Args:
            root: 需要观察的控件子树根。

        Returns:
            本次新增观察的控件数量。
        """
        targets = [root]
        if isinstance(root, QWidget):
            targets.extend(root.findChildren(QWidget))
        added = 0
        for widget in targets:
            try:
                if widget in self._watched:
                    continue
                self._watched.add(widget)
            except TypeError:
                continue
            widget.installEventFilter(self)
            added += 1
        return added

    def eventFilter(self, watched, event) -> bool:
        """累计事件，不拦截。

        Args:
            watched: 事件目标。
            event: Qt 事件。

        Returns:
            False，事件继续交给控件本身。
        """
        kind = event.type()
        if kind == QEvent.Type.LayoutRequest:
            self.counts["layout_requests"] += 1
        elif kind == QEvent.Type.StyleChange:
            self.counts["style_changes"] += 1
        elif kind == QEvent.Type.UpdateRequest:
            self.counts["update_requests"] += 1
        elif kind == QEvent.Type.Paint:
            rect = event.rect()
            self.counts["paint_events"] += 1
            self.counts["paint_pixels"] += max(0, rect.width()) * max(0, rect.height())
        return False

    def reset(self) -> None:
        """清空计数，保留已安装的观察器。"""
        self.counts.clear()

    def snapshot(self) -> dict[str, int]:
        """返回当前计数的浅拷贝。

        Returns:
            指标名到计数的映射。
        """
        return dict(self.counts)


# 构建期需要计数的类方法。键是指标名，值是「类名, 方法名, 模块路径」。
# 模块路径为 None 表示从 ``hero_side_ui`` 公开导出里取类；
# 表格的行绑定在内部渲染器上，公开导出里没有，只能按模块路径定位。
PROBES: dict[str, tuple[str, str, str | None]] = {
    "style_propagate": ("Listbox", "_propagate_style", None),
    "style_apply_item": ("ListboxItem", "apply_style", None),
    "style_apply_section": ("ListboxSection", "_apply_style", None),
    "empty_rebuild": ("Listbox", "_rebuild_empty_widget", None),
    "row_bind": ("_RowRenderer", "_fill_slot", "hero_side_ui.components.table._engine"),
    "virtual_render": ("Table", "_render_virtual", None),
    "table_rebuild": ("Table", "_rebuild_inner", None),
    "select_resync": ("Select", "set_items", None),
}


class ClassHooks:
    """临时包装组件的类方法以统计调用次数。"""

    def __init__(self, module: Any) -> None:
        """按公开导出解析探针，缺少的类或方法会被跳过。

        Args:
            module: 提供组件的 ``hero_side_ui`` 模块。
        """
        self.counts: Counter[str] = Counter()
        self._module = module
        self._saved: list[tuple[type, str, Any]] = []

    def install(self, keys: tuple[str, ...] | None = None) -> list[str]:
        """安装探针。

        Args:
            keys: 需要安装的指标名；None 表示全部。

        Returns:
            实际安装成功的指标名列表。
        """
        installed = []
        for key, (class_name, method_name, module_path) in PROBES.items():
            if keys is not None and key not in keys:
                continue
            cls = self._resolve(class_name, module_path)
            original = getattr(cls, method_name, None) if cls is not None else None
            if not callable(original):
                continue
            self._wrap(cls, method_name, key, original)
            installed.append(key)
        return installed

    def _resolve(self, class_name: str, module_path: str | None) -> type | None:
        """定位待包装的类。

        Args:
            class_name: 类名。
            module_path: 模块路径；None 表示从公开导出里取。

        Returns:
            类对象，找不到时为 None。
        """
        if module_path is None:
            return getattr(self._module, class_name, None)
        import importlib

        try:
            return getattr(importlib.import_module(module_path), class_name, None)
        except ImportError:
            return None

    def _wrap(self, cls: type, method_name: str, key: str, original) -> None:
        """把类方法替换为带计数的包装。

        Args:
            cls: 目标类。
            method_name: 方法名。
            key: 计数指标名。
            original: 原方法。
        """
        counts = self.counts

        @functools.wraps(original)
        def wrapper(self, *args, **kwargs):
            """转发调用并累计探针命中次数。

            Args:
                *args: 原方法的位置参数。
                **kwargs: 原方法的关键字参数。

            Returns:
                原方法的返回值。
            """
            counts[key] += 1
            return original(self, *args, **kwargs)

        setattr(cls, method_name, wrapper)
        self._saved.append((cls, method_name, original))

    def restore(self) -> None:
        """按逆序还原全部被替换的方法。"""
        for cls, method_name, original in reversed(self._saved):
            setattr(cls, method_name, original)
        self._saved.clear()

    def snapshot(self) -> dict[str, int]:
        """返回当前计数的浅拷贝。

        Returns:
            指标名到计数的映射。
        """
        return dict(self.counts)

    def __enter__(self) -> ClassHooks:
        """进入上下文时安装全部探针。

        Returns:
            自身。
        """
        self.install()
        return self

    def __exit__(self, *_exc) -> bool:
        """退出上下文时还原。

        Args:
            *_exc: 上下文退出时传入的异常信息。

        Returns:
            False，不吞异常。
        """
        self.restore()
        return False
