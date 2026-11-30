"""索引树结构并计算独立或级联的勾选状态。"""

from dataclasses import replace

from .item import TreeItem


def key_set(values):
    """复制键集合，单个字符串按完整键处理。"""
    return {values} if isinstance(values, str) else set(values or ())


class TreeModel:
    """校验并保存可替换的树数据快照。"""

    def __init__(self, items):
        """构建节点索引并拒绝循环、重复身份和重复键。

        Args:
            items: 顶层 TreeItem 或字典序列。

        Raises:
            TypeError: 节点、字段或内容工厂不合法。
            ValueError: 键为空、重复，或节点形成循环。
        """
        self.nodes = {}
        self.parents = {}
        self.children = {}
        self.depths = {}
        originals = {}
        child_inputs = {}
        roots = []
        stack = [(raw, None, 0) for raw in reversed(tuple(items))]
        while stack:
            raw, parent, depth = stack.pop()
            if not isinstance(raw, (TreeItem, dict)):
                raise TypeError("树节点必须是 TreeItem 或字典")
            if id(raw) in originals:
                raise ValueError("树节点重复挂接或形成循环")
            originals[id(raw)] = raw
            node = TreeItem(**raw) if isinstance(raw, dict) else raw
            self._validate(node)
            key = node.key
            if key in self.nodes:
                raise ValueError(f"树节点键重复：{key!r}")
            self.nodes[key] = node
            self.parents[key] = parent
            self.depths[key] = depth
            self.children[key] = []
            siblings = roots if parent is None else self.children[parent]
            siblings.append(key)
            child_inputs[key] = tuple(node.children)
            stack.extend((child, key, depth + 1) for child in reversed(child_inputs[key]))

        for key in reversed(self.nodes):
            node = self.nodes[key]
            children = tuple(self.nodes[child] for child in self.children[key])
            if not isinstance(node.children, tuple) or any(
                actual is not original
                for actual, original in zip(children, child_inputs[key], strict=True)
            ):
                self.nodes[key] = replace(node, children=children)
        self.roots = tuple(roots)
        self.branches = {
            key
            for key, node in self.nodes.items()
            if node.children or node.is_branch or node.empty_item is not None
        }

    @staticmethod
    def _validate(node):
        """校验稳定标识、显示字段和内容工厂。"""
        if not isinstance(node.key, str) or not node.key.strip():
            raise ValueError("树节点 key 必须是非空字符串")
        if not isinstance(node.title, str) or not isinstance(node.description, str):
            raise TypeError("树节点标题和说明必须是字符串")
        if node.icon is not None and not isinstance(node.icon, str):
            raise TypeError("树节点图标必须是字符串或 None")
        if not isinstance(node.is_disabled, bool) or not isinstance(node.is_selectable, bool):
            raise TypeError("树节点的禁用和可选状态必须是布尔值")
        if not isinstance(node.is_branch, bool):
            raise TypeError("树节点的 is_branch 必须是布尔值")
        if (
            node.empty_item is not None
            and not isinstance(node.empty_item, str)
            and not callable(node.empty_item)
        ):
            raise TypeError("树节点的 empty_item 必须是字符串、无参控件工厂或 None")
        for factory in (node.start_content, node.end_content):
            if factory is not None and not callable(factory):
                raise TypeError("树节点自定义内容必须是无参控件工厂")

    def items(self):
        """返回顶层节点快照。"""
        return tuple(self.nodes[key] for key in self.roots)

    def visible(self, expanded):
        """按界面顺序取得当前展开路径上的节点键。"""
        result = []
        stack = list(reversed(self.roots))
        while stack:
            key = stack.pop()
            result.append(key)
            if key in expanded:
                stack.extend(reversed(self.children[key]))
        return result

    def ancestors(self, key):
        """从最近的父节点起遍历祖先。"""
        parent = self.parents.get(key)
        while parent is not None:
            yield parent
            parent = self.parents[parent]

    def replacement(self, parent, items):
        """沿祖先路径替换一组同级节点。

        Args:
            parent: 该组的父键，None 表示根节点组。
            items: 新的同级节点序列。

        Returns:
            替换后的整棵树根节点序列。
        """
        items = tuple(items)
        while parent is not None:
            node = replace(self.nodes[parent], children=items)
            grandparent = self.parents[parent]
            siblings = self.roots if grandparent is None else self.children[grandparent]
            items = tuple(node if key == parent else self.nodes[key] for key in siblings)
            parent = grandparent
        return items

    def check_targets(self, keys):
        """收集起点和可级联的后代，跳过禁用分支与重复节点。

        Args:
            keys: 用户可操作的起点键集合。

        Returns:
            本次级联可勾选的节点键集合。
        """
        targets = set()
        stack = list(keys)
        while stack:
            current = stack.pop()
            if current in targets:
                continue
            targets.add(current)
            stack.extend(
                child for child in self.children[current] if not self.nodes[child].is_disabled
            )
        return targets

    def check_state(self, keys, *, cascade, propagate=True):
        """计算完整勾选与半选集合。

        Args:
            keys: 提交的勾选键。
            cascade: 是否启用级联。
            propagate: 是否从显式勾选父节点向后代传播。

        Returns:
            完整勾选键与半选键组成的二元组。
        """
        checked = key_set(keys) & self.nodes.keys()
        mixed = set()
        if not cascade:
            return checked, mixed
        if propagate:
            for key, parent in self.parents.items():
                if parent in checked and not self.nodes[key].is_disabled:
                    checked.add(key)
        for key in reversed(self.nodes):
            eligible = [child for child in self.children[key] if not self.nodes[child].is_disabled]
            if not eligible:
                continue
            if all(child in checked for child in eligible):
                checked.add(key)
            else:
                checked.discard(key)
                if any(child in checked or child in mixed for child in eligible):
                    mixed.add(key)
        return checked, mixed
