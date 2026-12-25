"""补齐七项内容专项的状态失效、真实成员和复杂块行为验收。"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap, QTextCursor, QTransform
from PySide6.QtWidgets import QApplication, QScrollArea

from hero_side_ui import Avatar, AvatarGroup, CodeBlock, CodeEditor, Icon, Image, Markdown
from hero_side_ui.components.color_picker._plane import PLANE_MODES, ColorPlane, _plane_image
from hero_side_ui.utils.icon_utils import _SvgIconLabel
from tests._waits import flush


class RasterIcon(Icon):
    """用可控设备比检查当前依赖的真实栅格缓存。"""

    def devicePixelRatioF(self) -> float:
        """返回当前测试设备比。

        Returns:
            模拟的设备像素比。
        """
        return getattr(self, "test_dpr", 1.0)


@pytest.mark.parametrize("dpr", [1.0, 1.25, 1.5, 2.0])
def test_icon_shared_raster_tracks_size_theme_color_and_source(qtbot, dpr):
    """两个实例共享有效图像，尺寸、主题、颜色、来源变化分别失效。"""
    first = RasterIcon("heroicons--check-solid", size=24, theme="dark")
    second = RasterIcon("heroicons--check-solid", size=24, theme="dark")
    for widget in (first, second):
        qtbot.addWidget(widget)
        widget.test_dpr = dpr
        QApplication.sendEvent(widget, QEvent(QEvent.Type.DevicePixelRatioChange))
    original = first._pixmap()
    assert original.cacheKey() == second._pixmap().cacheKey()
    assert original.width() == round(24 * dpr)
    assert original.devicePixelRatioF() == dpr
    for change in (
        lambda widget: widget.set_size(32),
        lambda widget: widget.set_theme("light"),
        lambda widget: widget.set_color("danger"),
        lambda widget: widget.set_icon("heroicons--eye-solid"),
    ):
        before = first._pixmap().cacheKey()
        change(first)
        changed = first._pixmap()
        assert changed.cacheKey() != before
        change(second)
        assert changed.cacheKey() == second._pixmap().cacheKey()
        assert changed.toImage() == second._pixmap().toImage()


def test_svg_label_reuses_snapshot_for_rotation_and_refreshes_for_dpr(qtbot):
    """旋转复用 SVG 快照，换屏时替换为目标设备像素比的快照。"""

    class RasterLabel(_SvgIconLabel):
        """提供可控的设备像素比。"""

        test_dpr = 1.0

        def devicePixelRatioF(self):
            """返回模拟的像素比。

            Returns:
                测试设定的像素比。
            """
            return self.test_dpr

    label = RasterLabel()
    qtbot.addWidget(label)
    label._set_svg("heroicons--chevron-right", 15, "#ff00ff")
    initial = label._svg_pixmap.cacheKey()
    label._set_svg_rotation(90)
    assert label._svg_pixmap.cacheKey() == initial
    label.test_dpr = 1.5
    QApplication.sendEvent(label, QEvent(QEvent.Type.DevicePixelRatioChange))
    assert abs(label._svg_pixmap.width() - 15 * 1.5) <= 0.5
    assert label._svg_pixmap.devicePixelRatio() == 1.5
    assert label._svg_rotation == 90
    label.clear()
    assert label._svg_pixmap is None


@pytest.mark.parametrize("grid", [False, True])
def test_avatar_group_single_member_preserves_other_members_and_count(qtbot, grid):
    """修改可见成员颜色后，其余成员、溢出计数和组尺寸保持有效。"""
    members = [Avatar(name=f"用户 {index}", theme="dark") for index in range(8)]
    group = AvatarGroup(members, max=5, is_grid=grid, disable_animation=True)
    qtbot.addWidget(group)
    for member in members[5:]:
        qtbot.addWidget(member)
    group.show()
    flush(qtbot)
    geometry = [member.geometry() for member in members[:5]]
    size = group.size()
    counter = group.count_widget()
    images = [member.grab().toImage() for member in members[:5]]
    members[2].set_color("danger")
    flush(qtbot)
    assert group.avatars() == members
    assert group.remaining_count() == 3
    assert group.count_widget() is counter
    assert group.size() == size
    assert geometry == [member.geometry() for member in members[:5]]
    assert members[2].grab().toImage() != images[2]
    for index in (0, 1, 3, 4):
        assert members[index].grab().toImage() == images[index]


@pytest.mark.parametrize("fit", ["cover", "contain", "fill", "none", "scale-down"])
def test_image_rotation_and_size_changes_match_fresh_instance(qtbot, fit):
    """公开旋转图源在连续更新后与新实例的实际绘制一致。"""
    source = QPixmap(80, 40)
    source.fill(QColor("red"))
    painter = QPainter(source)
    painter.fillRect(0, 0, 40, 20, QColor("blue"))
    painter.end()
    image = Image(src=source, width=120, height=80, object_fit=fit, disable_animation=True)
    qtbot.addWidget(image)
    image.show()
    flush(qtbot)
    for angle in (90, 180, 270, 0):
        rotated = source.transformed(QTransform().rotate(angle))
        image.set_src(rotated)
        flush(qtbot)
        reference = Image(src=rotated, width=120, height=80, object_fit=fit, disable_animation=True)
        qtbot.addWidget(reference)
        reference.show()
        flush(qtbot)
        assert image.status() == "loaded"
        assert image.pixmap().size() == rotated.size()
        assert image._img.grab().toImage() == reference._img.grab().toImage()
        reference.hide()


def test_image_exif_orientation_matches_native_loading(qtbot, tmp_path):
    """带真实 EXIF 方向的本地图像保持当前 Qt 加载契约。"""
    original = QImage(80, 40, QImage.Format.Format_RGB32)
    original.fill(QColor("red"))
    path = tmp_path / "orientation-6.jpg"
    assert original.save(str(path), "JPG")
    jpeg = path.read_bytes()
    # TIFF little-endian，IFD0 中的 Orientation=6 表示顺时针 90 度。
    tiff = bytes.fromhex("49492a0008000000010012010300010000000600000000000000")
    payload = b"Exif\x00\x00" + tiff
    path.write_bytes(
        jpeg[:2] + b"\xff\xe1" + (len(payload) + 2).to_bytes(2, "big") + payload + jpeg[2:]
    )
    image = Image(src=str(path), disable_animation=True)
    qtbot.addWidget(image)
    flush(qtbot)
    native = QPixmap(str(path))
    assert image.status() == "loaded"
    assert image.pixmap().toImage() == native.toImage()


@pytest.mark.parametrize("name", ["lab-l", "lab-a", "lab-b"])
def test_color_plane_latest_axis_survives_cache_eviction_and_keyboard(qtbot, name):
    """快速改变固定轴，末值、原始像素和键盘信号仍属于当前状态。"""
    mode = PLANE_MODES[name]
    plane = ColorPlane("dark")
    qtbot.addWidget(plane)
    plane.resize(360, 240)
    plane.show()
    _plane_image.cache_clear()
    _, low, high, _ = mode.axes[mode.axis]
    for index in range(40):
        values = [50.0, 0.0, 0.0]
        values[mode.axis] = low + (high - low) * index / 39
        plane.set_channels(mode, tuple(values))
        plane.grab()
    expected = _plane_image(mode, round(values[mode.axis], 2)).copy()
    _plane_image.cache_clear()
    assert _plane_image(mode, round(values[mode.axis], 2)) == expected
    assert plane._values == tuple(values)
    received = []
    plane.moved.connect(lambda x, y: received.append((x, y)))
    qtbot.keyClick(plane, Qt.Key.Key_Right)
    assert received
    assert _plane_image.cache_info().currsize <= 12


def test_code_editor_multiline_insert_delete_undo_matches_fresh_highlight(qtbot):
    """中间多行插删及撤销后，高亮范围与完整词法重建一致。"""
    source = "\n".join(f'value_{index} = "中文😀" + {index}' for index in range(500))
    editor = CodeEditor(source, language="python", max_lines=2000)
    qtbot.addWidget(editor)
    for replacement in ('text = """\nfirst😀\nsecond\nend"""', "# restored"):
        cursor = QTextCursor(editor._edit.document().findBlockByNumber(250))
        cursor.select(QTextCursor.SelectionType.LineUnderCursor)
        cursor.insertText(replacement)
        editor._rescan_timer.stop()
        editor._rescan_highlight()
        reference = CodeEditor(editor.value(), language="python", max_lines=2000)
        qtbot.addWidget(reference)
        assert editor._highlighter._cache == reference._highlighter._cache
    editor._edit.undo()
    editor._rescan_timer.stop()
    editor._rescan_highlight()
    reference = CodeEditor(editor.value(), language="python", max_lines=2000)
    qtbot.addWidget(reference)
    assert editor._highlighter._cache == reference._highlighter._cache


def test_markdown_complex_blocks_load_and_scroll_to_tail(qtbot, tmp_path):
    """代码、图片、表格、引用与链接同时存在时，首屏和末尾均可访问。"""
    source = QImage(80, 40, QImage.Format.Format_RGB32)
    source.fill(QColor("blue"))
    path = tmp_path / "sample.png"
    assert source.save(str(path))
    text = "\n\n".join(
        f"## 章节 {index}\n\n```python\nvalue = {index}\n```\n\n"
        f"![图片]({path.as_posix()})\n\n"
        "| A | B |\n| --- | --- |\n| 中文😀 | 123 |\n\n"
        "> 引用\n\n[链接](https://example.com)"
        for index in range(10)
    )
    widget = Markdown(
        text,
        block_renderers={
            "fence": lambda context: CodeBlock(context.node.content, parent=context.parent)
        },
    )
    area = QScrollArea()
    qtbot.addWidget(area)
    area.setWidgetResizable(True)
    area.setWidget(widget)
    area.resize(640, 440)
    area.show()
    qtbot.waitUntil(lambda: all(image.status() == "loaded" for image in widget.findChildren(Image)))
    assert len(widget.findChildren(CodeBlock)) == 10
    tail = widget.layout().itemAt(widget.layout().count() - 1).widget()
    area.ensureWidgetVisible(tail)
    flush(qtbot)
    center = tail.mapTo(area.viewport(), tail.rect().center())
    assert area.viewport().rect().contains(center)
    assert widget.markdown() == text
    widget.set_theme("light")
    flush(qtbot)
    assert widget.markdown() == text
