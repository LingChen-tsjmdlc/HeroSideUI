"""验证长树的可见行、滚动动画和行高逻辑。"""

import pytest

from hero_side_ui import TreeItem
from tests._waits import flush, until
from tests.components import test_tree

make_tree = test_tree.make_tree
row = test_tree.row


def test_long_simple_tree_materializes_viewport_and_preserves_navigation(make_tree, qtbot):
    """长树只装配可见行，末项定位、级联勾选和换模型仍正确。"""
    children = tuple(TreeItem(f"节点 {i}", f"node-{i}") for i in range(1000))
    tree = make_tree(
        [TreeItem("根", "root", children)],
        default_expanded_keys={"root"},
        show_checkboxes=True,
        check_behavior="cascade",
        disable_animation=True,
    )
    assert len(tree.visible_keys()) == 1001 and len(tree._views) < 60
    original = row(tree, "node-2")
    tree._scroll.verticalScrollBar().setValue(tree._virtual_step * 5)
    flush(qtbot)
    assert row(tree, "node-2") is original
    tree.set_checked_keys({"root"})
    assert "node-999" in tree.checked_keys()
    assert tree.focus_item("node-999")
    flush(qtbot)
    assert tree.focused_key() == "node-999"
    assert row(tree, "node-999").checkbox.is_selected()
    tree.collapse_all(animate=False)
    flush(qtbot)
    assert tree.visible_keys() == ("root",)
    tree.set_items([TreeItem("替换", "new")])
    flush(qtbot)
    assert tree.visible_keys() == ("new",) and set(tree._views) == {"new"}


def test_long_tree_scroll_animation_starts_at_current_position(make_tree, qtbot):
    """虚拟节点定位保留滚动过渡，并在过渡期间物化目标行。"""
    tree = make_tree([TreeItem(str(i), str(i)) for i in range(1000)])
    bar = tree._scroll.verticalScrollBar()
    initial = bar.value()
    assert tree.scroll_to_item("999", animate=True)
    tree._scroll_timer.stop()
    tree._scroll_to_pending()
    animation = tree._scroll_anim
    assert animation is not None and animation.startValue() == initial
    assert bar.value() == initial
    animation.setCurrentTime(animation.duration())
    flush(qtbot)
    assert "999" in tree._views
    assert bar.value() > initial


def test_virtual_tree_positions_match_original_row_heights(make_tree, qtbot):
    """目录与叶子高度分别计入逻辑偏移，滚到尾部不改变总高。"""
    children = tuple(TreeItem(str(i), str(i)) for i in range(350))
    tree = make_tree(
        [TreeItem("Root", "root", children)],
        default_expanded_keys={"root"},
        disable_animation=True,
    )
    gap = tree._column.spacing()
    root_height = row(tree, "root").sizeHint().height()
    leaf_height = row(tree, "0").sizeHint().height()
    assert tree._virtual_offsets[1] == root_height + gap
    assert tree._virtual_offsets[-1] == root_height + gap + 350 * (leaf_height + gap)
    bar = tree._scroll.verticalScrollBar()
    maximum = bar.maximum()
    bar.setValue(maximum)
    flush(qtbot)
    assert bar.maximum() == maximum
    tree.set_appearance(size="lg")
    flush(qtbot)
    assert tree._virtual_offsets[1] > root_height + gap


def test_large_tree_keeps_virtual_rows_during_branch_animation(make_tree, qtbot):
    """长分支过渡及反向接管持续使用少量真实行。"""
    children = tuple(TreeItem(str(i), str(i)) for i in range(1000))
    tree = make_tree([TreeItem("Root", "root", children), TreeItem("Tail", "tail")])
    tree.set_item_expanded("root", True)
    transition = tree._virtual_transition
    assert transition is not None and tree._virtual_tree
    animation = transition["animation"]
    animation.pause()
    animation.setCurrentTime(200)
    flush(qtbot)
    height = transition["groups"]["root"]["height"]
    assert 0 < height < transition["groups"]["root"]["natural"]
    assert len(tree._views) < 60 and len(tree.visible_keys()) == 1002
    tree.set_item_expanded("root", False)
    assert tree._virtual_transition["groups"]["root"]["start"] == height
    assert tree.visible_keys() == ("root", "tail")
    tree._virtual_transition["animation"].setCurrentTime(400)
    flush(qtbot)
    assert tree._virtual_transition is None and tree._virtual_tree
    assert set(tree._views) == {"root", "tail"}
    tree.set_item_expanded("root", True)
    tree._virtual_transition["animation"].setCurrentTime(450)
    flush(qtbot)
    assert len(tree._views) < 60 and tree.focus_item("999")
    flush(qtbot)
    tree.set_item_expanded("root", False)
    until(qtbot, lambda: tree._virtual_transition is None)
    assert tree.focused_key() == "root"
    assert tree._scroll.verticalScrollBar().value() == 0


def test_virtual_branch_animation_survives_data_and_appearance_changes(make_tree, qtbot):
    """动画中禁用动效或替换模型时释放裁剪容器和定时回调。"""
    children = tuple(TreeItem(str(i), str(i)) for i in range(350))
    tree = make_tree([TreeItem("Root", "root", children)])
    tree.expand_all()
    tree.set_appearance(disable_animation=True)
    flush(qtbot)
    assert tree._virtual_transition is None and len(tree._views) < 60
    tree.set_appearance(disable_animation=False)
    tree.collapse_all(animate=False)
    tree.expand_all()
    tree.set_appearance(size="lg")
    flush(qtbot)
    assert tree._virtual_transition is None and tree._virtual_tree
    tree.collapse_all()
    tree.set_items([TreeItem("New", "new")])
    flush(qtbot)
    assert tree._virtual_transition is None and tree.visible_keys() == ("new",)


@pytest.mark.parametrize("scale", [1, 2])
@pytest.mark.parametrize("rtl", [False, True])
@pytest.mark.parametrize("expanded", [False, True])
def test_virtual_branch_animation_matches_original_clip(
    make_tree, qtbot, monkeypatch, scale, rtl, expanded
):
    """展开中间帧保持嵌套路径的行位置和裁剪像素。"""
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QImage, QPainter

    from hero_side_ui import Tree

    children = tuple(TreeItem(str(i), str(i)) for i in range(350))
    items = [TreeItem("Root", "root", children), TreeItem("Tail", "tail")]
    initial = () if expanded else {"root"}
    virtual = make_tree(items, default_expanded_keys=initial)
    with monkeypatch.context() as patch:
        patch.setattr(Tree, "_use_virtual", lambda self, model: False)
        original = make_tree(items, default_expanded_keys=initial)
    original._use_virtual = lambda model: False
    for tree in (virtual, original):
        tree.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        if rtl:
            tree.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        tree.set_item_expanded("root", expanded)
        row(tree, "root").disclosure.set_angle(
            90 if expanded else (180 if rtl else 0), animated=False
        )
        tree.window().clearFocus()
        tree._scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    virtual_animation = virtual._virtual_transition["animation"]
    original_animation = original._views["root"].effect._height_anim
    virtual_animation.pause()
    original_animation.pause()

    def capture(tree):
        """按当前 DPR 绘制树视口。

        Args:
            tree: 当前对照树。

        Returns:
            视口完整像素。
        """
        # 两个原生窗口位置相同，实际鼠标只会给最上层的行留下悬停态。
        # 本用例对照分支几何，因此在捕获前同步行的指针和焦点视觉状态。
        for branch in tree._views.values():
            branch.row._is_hover = False
            branch.row._is_focused = False
            branch.row._refresh_palette(animated=False)
        viewport = tree._scroll.viewport()
        image = QImage(viewport.size() * scale, QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(scale)
        image.fill(0)
        painter = QPainter(image)
        viewport.render(painter, QPoint())
        painter.end()
        return image

    for elapsed in (5, 10, 200, 399):
        virtual_animation.setCurrentTime(elapsed)
        original_animation.setCurrentTime(elapsed)
        flush(qtbot)
        assert capture(virtual) == capture(original)
