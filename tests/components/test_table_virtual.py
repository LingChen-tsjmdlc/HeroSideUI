"""验证虚拟表体的列宽、方向、真实内容和完整滚动范围。"""

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QImage, QPainter, QPalette
from PySide6.QtWidgets import QLineEdit

from hero_side_ui import Table
from hero_side_ui.core import FontProvider
from tests._waits import flush


def test_virtual_viewport_background_follows_table_theme(qtbot):
    """显式视口背景与表体主题同步，避免切换后露出旧背景。"""
    from hero_side_ui.components.table import _palette as palette

    table = Table(is_virtualized=True, max_height=380, theme="dark")
    qtbot.addWidget(table)
    table.set_columns([{"key": "a", "label": "Name"}])
    table.set_rows([{"key": str(index), "a": str(index)} for index in range(100)])
    table.resize(640, 404)
    table.show()
    flush(qtbot)
    for theme in ("light", "dark"):
        table.set_theme(theme)
        flush(qtbot)
        assert table._scroll.viewport().palette().color(QPalette.ColorRole.Window) == (
            palette.wrapper_bg(theme)
        )


def test_virtual_table_remeasures_rows_after_font_change(qtbot):
    """字体切换后尺寸与用新字体构建的表格一致。"""
    provider = FontProvider.instance()
    original = provider.family

    def build():
        """构建用于比较尺寸的虚拟表格。

        Returns:
            包含固定测试数据的表格。
        """
        table = Table(is_virtualized=True, is_compact=True, max_height=250, theme="light")
        qtbot.addWidget(table)
        table.set_columns([{"key": "a", "label": "Name"}])
        table.set_rows([{"key": str(i), "a": f"Asset {i:03d}"} for i in range(100)])
        table.resize(420, 280)
        table.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        table.show()
        return table

    try:
        table = build()
        flush(qtbot)
        assert provider.is_registered(table)
        provider.set_family("Courier New" if original != "Courier New" else "Arial")
        fresh = build()
        flush(qtbot)
        assert table._cells["0"]["a"].content().font().family() == provider.family
        assert table._cells["0"]["a"].minimumHeight() == fresh._cells["0"]["a"].minimumHeight()
        column_width = table._renderer._column_guides[0].sizeHint().width()
        assert column_width == fresh._renderer._column_guides[0].sizeHint().width()
        assert table._scroll.verticalScrollBar().maximum() == (
            fresh._scroll.verticalScrollBar().maximum()
        )
    finally:
        provider.set_family(original)


def test_sticky_select_all_remains_clickable_after_scroll_and_resize(qtbot):
    """吸顶全选保持可点，背板底色跟随主题。"""
    from hero_side_ui.components.table._palette import wrapper_bg

    table = Table(
        is_virtualized=True,
        is_header_sticky=True,
        selection_mode="multiple",
        max_height=320,
        disable_animation=True,
        theme="dark",
    )
    qtbot.addWidget(table)
    table.set_columns([{"key": "a", "label": "Name"}])
    table.set_rows([{"key": str(i), "a": str(i)} for i in range(100)])
    table.resize(460, 360)
    table.show()
    flush(qtbot)
    bar = table._scroll.verticalScrollBar()
    bar.setValue(330)
    table.resize(580, 380)
    flush(qtbot)
    checkbox = table._select_all_cb
    header = checkbox.parentWidget()
    assert header.y() == table._headers["a"].y() == bar.value()
    backing = table._sticky_backing
    for theme in ("dark", "light", "dark"):
        table.set_theme(theme)
        flush(qtbot)
        image = backing.grab().toImage()
        assert image.pixelColor(2, 2) == wrapper_bg(theme)
    qtbot.mouseMove(header, checkbox.geometry().center())
    qtbot.mouseClick(checkbox, Qt.MouseButton.LeftButton)
    assert len(table.selected_keys()) == 100


@pytest.mark.parametrize("rtl", [False, True])
@pytest.mark.parametrize("full_width", [False, True])
def test_virtual_body_matches_grid_at_all_scroll_positions(qtbot, rtl, full_width):
    """简单表格的顶部、中部和末行像素与完整网格一致。"""
    tables = []
    for virtual in (False, True):
        table = Table(
            is_virtualized=virtual,
            max_height=380,
            selection_mode="multiple",
            full_width=full_width,
            is_striped=True,
            disable_animation=True,
            theme="dark",
        )
        qtbot.addWidget(table)
        table.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        table.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        # 只比表格内容；滚动条位置与范围仍参与断言。
        table._scroll.set_hide_scrollbar(True)
        table.set_columns(
            [
                {"key": "a", "label": "First column", "width": 180},
                {"key": "b", "label": "Second column"},
            ]
        )
        table.set_rows(
            [
                {"key": str(i), "a": f"素材 {i:03d} · 0", "b": f"Value {i:03d} + 1"}
                for i in range(100)
            ]
        )
        table.set_selected_keys({"1", "50", "99"})
        if rtl:
            table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        table.resize(640, 404)
        table.show()
        tables.append(table)
    flush(qtbot)

    def capture(table, scale):
        """按当前设备像素比绘制表格。

        Args:
            table: 表格实例。
            scale: 位图设备像素比。

        Returns:
            完整表格图像。
        """
        image = QImage(table.size() * scale, QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(scale)
        image.fill(0)
        painter = QPainter(image)
        table.render(painter, QPoint())
        painter.end()
        return image

    def assert_equal_at(scale, context):
        """比较两张表格图像并报告首个差异像素。

        Args:
            scale: 图像设备像素比。
            context: 失败时报告的滚动位置或操作。
        """
        grid, virtual = (capture(table, scale) for table in tables)
        assert grid.size() == virtual.size(), (context, scale)
        if grid != virtual:
            pixels = zip(grid.constBits(), virtual.constBits(), strict=True)
            offset = next((index for index, (a, b) in enumerate(pixels) if a != b), None)
            assert offset is not None, (context, scale, "different image metadata")
            y, x = divmod(offset, grid.bytesPerLine())
            x //= 4
            pytest.fail(
                f"{context}, DPR {scale}, pixel ({x}, {y}): "
                f"grid={grid.pixelColor(x, y).getRgb()}, virtual={virtual.pixelColor(x, y).getRgb()}"
            )

    for width in (640, 720):
        for table in tables:
            table.resize(width, 404)
        flush(qtbot)
        maximum = tables[0]._scroll.verticalScrollBar().maximum()
        assert tables[1]._scroll.verticalScrollBar().maximum() == maximum
        for position in (0, maximum // 2, maximum):
            for table in tables:
                table._scroll.verticalScrollBar().setValue(position)
            flush(qtbot)
            for scale in (1, 2):
                assert_equal_at(scale, (width, position))
        assert "99" in tables[1]._cells
        assert len(tables[1]._cells) < 25

    if not full_width:
        return
    for name, operation in (
        ("hide", lambda table: table.set_hide_header(True)),
        ("show", lambda table: table.set_hide_header(False)),
        ("compact", lambda table: table.set_is_compact(True)),
        ("lg", lambda table: table.set_size("lg")),
        ("light", lambda table: table.set_theme("light")),
        ("normal", lambda table: table.set_is_compact(False)),
    ):
        for table in tables:
            operation(table)
            table._scroll.verticalScrollBar().setValue(0)
        flush(qtbot)
        assert (
            tables[0]._scroll.verticalScrollBar().maximum()
            == tables[1]._scroll.verticalScrollBar().maximum()
        )
        for scale in (1, 2):
            assert_equal_at(scale, name)


def test_virtual_body_preserves_tall_custom_cells_and_returns_to_simple_content(qtbot):
    """自定义内容使用原网格行高，换回简单数据重新建立表体。"""
    table = Table(is_virtualized=True, max_height=380, theme="dark")
    qtbot.addWidget(table)
    table.set_columns([{"key": "a", "label": "Name"}])
    table.set_rows([{"key": str(i), "a": f"Row {i}"} for i in range(100)])
    table.resize(640, 404)
    table.show()
    flush(qtbot)
    assert table._renderer._body is not None
    editor = QLineEdit("Tall editor")
    editor.setFixedHeight(90)
    table.set_rows([{"key": "0", "a": editor}, {"key": "1", "a": "Next"}])
    flush(qtbot)
    assert table._renderer._body is None
    assert table._cells["0"]["a"].content() is editor
    assert table._cells["0"]["a"].height() >= editor.height()
    table.set_rows([{"key": str(i), "a": f"Changed {i}"} for i in range(100)])
    flush(qtbot)
    assert table._renderer._body is not None
    table.set_rows([{"key": "0", "a": "First\nSecond"}, {"key": "1", "a": "<b>Rich</b>"}])
    flush(qtbot)
    assert table._renderer._body is None
    table.clear()
    flush(qtbot)
    assert not table._cells and table._empty_widget.isVisible()
