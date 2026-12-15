"""验证长列表的可见行、公开身份和动态兼容路径。"""

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QImage, QPainter

from hero_side_ui import Listbox, ScrollShadow
from tests._waits import flush, until


def build(qtbot):
    """构建含 350 项的滚动列表。

    Args:
        qtbot: Qt 测试夹具。

    Returns:
        滚动容器和真实列表项容器。
    """
    scroll = ScrollShadow(theme="dark")
    qtbot.addWidget(scroll)
    box = Listbox(selection_mode="single", disable_animation=True, theme="dark")
    for index in range(350):
        box.add_item(f"Item {index}", key=str(index))
    scroll.add_widget(box)
    scroll.resize(430, 280)
    scroll.show()
    flush(qtbot)
    return scroll, box


def test_virtual_list_keeps_items_and_materializes_keyboard_target(qtbot):
    """公开项身份、末项焦点和反向滚动保持完整。"""
    scroll, box = build(qtbot)
    original = box.item_by_key("2")
    assert box._virtual.active and len(box._virtual.mounted) < 30
    assert len(box.items()) == 350
    box.set_focus_index(349)
    flush(qtbot)
    assert box.items()[349].hasFocus() and box.items()[349].isVisible()
    assert scroll.verticalScrollBar().value() > 0
    box.activate_focused()
    assert box.selected_keys() == {"349"}
    maximum = scroll.verticalScrollBar().maximum()
    scroll.verticalScrollBar().setValue(0)
    flush(qtbot)
    assert box.item_by_key("2") is original and original.isVisible()
    assert scroll.verticalScrollBar().maximum() == maximum
    box.add_item("Extra", key="350")
    flush(qtbot)
    assert not box.item_by_key("350").isVisible()
    until(qtbot, lambda: scroll.verticalScrollBar().maximum() > maximum)


def test_virtual_list_updates_hidden_items_and_restores_custom_layout(qtbot):
    """隐藏项、动态描述、分组与替换实例安全切换布局路径。"""
    scroll, box = build(qtbot)
    item = box.item_by_key("2")
    maximum = scroll.verticalScrollBar().maximum()
    item.hide()
    flush(qtbot)
    assert item in box._virtual.hidden and scroll.verticalScrollBar().maximum() < maximum
    item.show()
    flush(qtbot)
    until(qtbot, lambda: scroll.verticalScrollBar().maximum() == maximum)
    item.set_description("Description")
    flush(qtbot)
    assert not box._virtual.active and item._desc_label.isVisible()
    assert len(box.items()) == 350
    box.replace_items([item])
    flush(qtbot)
    assert box.items() == [item] and item.isVisible()
    box.clear()
    flush(qtbot)
    assert not box.items() and box._empty_widget.isVisible()


def test_virtual_list_measures_changed_height_and_preserves_focus(qtbot):
    """固定行高和滚动出视口的焦点项保留逻辑状态。"""
    scroll, box = build(qtbot)
    item = box.item_by_key("2")
    original = box._virtual.offsets[-1]
    item.setFixedHeight(70)
    flush(qtbot)
    assert box._virtual.heights[2] == 70
    assert box._virtual.offsets[-1] > original
    box.set_focus_index(2)
    scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())
    flush(qtbot)
    assert item.hasFocus() and item in box._virtual.mounted
    expected = sum(box._virtual.heights) + (len(box.items()) - 1) * box._list_v.spacing()
    margins = box._outer.contentsMargins()
    assert box.visible_content_height() == expected + margins.top() + margins.bottom()


def test_virtual_groups_rebind_hidden_and_appended_rows(qtbot):
    """跨承载组改变显隐和追加时保留行身份、焦点与逻辑位置。"""
    _scroll, box = build(qtbot)
    virtual = box._virtual
    original = box.items()[64]
    box.items()[0].hide()
    flush(qtbot)
    assert virtual.indices[original] == 63
    box.set_focus_index(64)
    flush(qtbot)
    assert original.hasFocus() and original.isVisible()
    assert original.parentWidget() is virtual.groups[0]
    assert original.y() == virtual.offsets[63]
    box.items()[0].show()
    flush(qtbot)
    assert original.hasFocus() and original.parentWidget() is virtual.groups[1]
    appended = box.add_item("Appended", key="350")
    box.set_focus_index(350)
    flush(qtbot)
    assert appended.hasFocus() and appended.isVisible()
    assert appended.parentWidget() in virtual.groups
    appended.set_description("Description")
    flush(qtbot)
    assert not virtual.active and appended.hasFocus()
    assert appended.parentWidget() is box._list
    box.clear()
    flush(qtbot)
    assert not virtual.groups and not box.items()


def test_virtual_rows_match_container_width_on_first_display(qtbot):
    """首轮显示与尺寸调整立即同步行宽，避免短暂的标题截断。"""
    scroll = ScrollShadow(theme="dark")
    qtbot.addWidget(scroll)
    box = Listbox(disable_animation=True, theme="dark")
    for index in range(350):
        box.add_item(f"素材 {index:04d}", key=str(index))
    scroll.add_widget(box)
    scroll.resize(1280, 760)
    scroll.show()
    qtbot.waitExposed(scroll)
    assert box._virtual.active
    assert all(item.width() == box._list.width() for item in box._virtual.mounted)
    scroll.resize(430, 280)
    assert all(item.width() == box._list.width() for item in box._virtual.mounted)


@pytest.mark.parametrize("scale", [1, 2])
@pytest.mark.parametrize("width", [90, 330])
@pytest.mark.parametrize("title", ["素材 0123456789", "A (B), -1.23 $45 / 67", "abc שלום"])
def test_inline_static_title_matches_text_layout(qtbot, monkeypatch, scale, width, title):
    """省略号、标点和双向标题在缓存与原文字绘制路径中像素一致。"""
    import hero_side_ui.components.listbox._item_slots as slots

    box = Listbox(selection_mode="single", disable_animation=True, theme="dark")
    qtbot.addWidget(box)
    item = box.add_item(title, key="a")
    box.resize(width, 70)
    box.show()
    flush(qtbot)

    def capture():
        """绘制当前行。

        Returns:
            指定 DPR 下的行图像。
        """
        image = QImage(item.size() * scale, QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(scale)
        image.fill(0)
        painter = QPainter(image)
        item.render(painter, QPoint())
        painter.end()
        return image

    cached = capture()
    item._inline_paint_text = None
    monkeypatch.setattr(slots, "bidirectional", lambda _character: "R")
    assert capture() == cached


@pytest.mark.parametrize("scale", [1, 2])
@pytest.mark.parametrize("rtl", [False, True])
def test_virtual_list_matches_full_layout_pixels(qtbot, monkeypatch, scale, rtl):
    """顶部、中部和尾部的图像及总滚动高度保持一致。"""
    scroll, box = build(qtbot)
    if rtl:
        box.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    box.set_selected_keys({"4"})
    flush(qtbot)
    bar = scroll.verticalScrollBar()
    maximum = bar.maximum()

    def capture():
        """绘制完整滚动容器。

        Returns:
            当前 DPR 下的图像。
        """
        image = QImage(scroll.size() * scale, QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(scale)
        image.fill(0)
        painter = QPainter(image)
        scroll.render(painter, QPoint())
        painter.end()
        return image

    for position in (0, maximum // 2, maximum):
        bar.setValue(position)
        flush(qtbot)
        virtual = capture()
        with monkeypatch.context() as patch:
            patch.setattr(box._virtual, "sync", lambda *args: None)
            box._virtual.restore()
            box._virtual.timer.stop()
            flush(qtbot)
            assert bar.maximum() == maximum
            assert capture() == virtual
        box._virtual.sync()
        flush(qtbot)
