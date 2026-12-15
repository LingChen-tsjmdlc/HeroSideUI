"""验证 FlowLayout 的测量、几何落位和动态更新。"""

import pytest
from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtWidgets import QSizePolicy, QSpacerItem, QVBoxLayout, QWidget

from hero_side_ui import FlowLayout
from hero_side_ui.components.flow_layout import FlowLayout as ComponentFlowLayout
from hero_side_ui.utils import FlowLayout as UtilityFlowLayout
from hero_side_ui.utils.flow_layout import FlowLayout as LegacyFlowLayout


@pytest.mark.parametrize("scale", [1, 2])
def test_scroll_flow_plain_update_refreshes_immediate_export(qtbot, scale):
    """自绘内容更新后立即导出时读取最新像素。

    Args:
        qtbot: Qt 测试夹具。
        scale: 导出的设备像素比。
    """
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtWidgets import QScrollArea

    class ColorItem(QWidget):
        """仅通过 update 通知绘制变化的调用方控件。"""

        def __init__(self):
            """创建固定大小的红色内容。"""
            super().__init__()
            self.color = QColor("red")
            self.setFixedSize(60, 30)

        def paintEvent(self, event):
            """绘制当前内容颜色。

            Args:
                event: Qt 绘制事件。
            """
            painter = QPainter(self)
            painter.fillRect(self.rect(), self.color)
            painter.end()

    scroll = QScrollArea()
    qtbot.addWidget(scroll)
    host = QWidget()
    flow = FlowLayout(host, mode="uniform", min_item_width=60)
    items = [ColorItem() for _ in range(300)]
    for item in items:
        flow.addWidget(item)
    scroll.setWidgetResizable(True)
    scroll.setWidget(host)
    scroll.resize(430, 280)
    scroll.show()
    qtbot.waitExposed(scroll)

    def capture():
        """读取首项中心的当前像素。

        Returns:
            控件最新的绘制颜色。
        """
        image = QImage(scroll.size() * scale, QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(scale)
        image.fill(0)
        scroll.render(image)
        position = items[0].mapTo(scroll, items[0].rect().center()) * scale
        return image.pixelColor(position)

    assert host.graphicsEffect() is not None
    assert capture() == QColor("red")
    assert capture() == QColor("red")
    for color in ("blue", "green", "yellow"):
        items[0].color = QColor(color)
        items[0].update()
        assert capture() == QColor(color)


def test_long_scroll_flow_cache_updates_text_and_matches_direct_paint(qtbot):
    """静止行缓存保持像素一致，改文字和尺寸后及时失效。"""
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtWidgets import QApplication, QLabel, QScrollArea

    scroll = QScrollArea()
    qtbot.addWidget(scroll)
    host = QWidget()
    flow = FlowLayout(host, mode="uniform", min_item_width=60)
    labels = [QLabel(f"Item {i}") for i in range(300)]
    for label in labels:
        flow.addWidget(label)
    scroll.setWidgetResizable(True)
    scroll.setWidget(host)
    scroll.resize(430, 280)
    scroll.show()
    qtbot.waitExposed(scroll)

    def capture(widget, scale):
        """按指定 DPR 渲染控件。

        Args:
            widget: 绘制目标。
            scale: 位图 DPR。

        Returns:
            完整控件的图像。
        """
        image = QImage(widget.size() * scale, QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(scale)
        image.fill(0)
        painter = QPainter(image)
        widget.render(painter, QPoint())
        painter.end()
        return image

    from PySide6.QtCore import QPoint

    label = labels[0]
    effect = host.graphicsEffect() or label.graphicsEffect()
    assert effect is not None
    for scale in (1, 2):
        for text in ("Changed", "Second"):
            label.setText(text)
            QApplication.processEvents()
            cached = capture(scroll, scale)
            assert flow._snapshots
            effects = list(flow._paint_effects.values())
            for cached_effect in effects:
                cached_effect.setEnabled(False)
            QApplication.processEvents()
            direct = capture(scroll, scale)
            for cached_effect in effects:
                cached_effect.setEnabled(True)
            assert cached == direct
    flow.removeWidget(label)
    QApplication.processEvents()
    assert label.graphicsEffect() is None
    assert flow._snapshot_bytes <= flow._snapshot_limit
    replaced = labels[1]
    from PySide6.QtWidgets import QGraphicsOpacityEffect

    replacement = QGraphicsOpacityEffect(replaced)
    replaced.setGraphicsEffect(replacement)
    flow.removeWidget(replaced)
    QApplication.processEvents()
    assert replaced.graphicsEffect() is replacement


class _Item(QWidget):
    """提供和字体、主题无关的尺寸建议。"""

    def __init__(self, width: int, height: int, *, proportional: bool = False):
        """创建测试子项，并可让高度随宽度变化。"""
        super().__init__()
        self._hint = QSize(width, height)
        if proportional:
            policy = self.sizePolicy()
            policy.setHeightForWidth(True)
            self.setSizePolicy(policy)

    def sizeHint(self) -> QSize:
        """返回固定的基准建议尺寸。"""
        return self._hint

    def heightForWidth(self, width: int) -> int:
        """以 2:1 的比例计算建议高度。"""
        return width // 2


def _make_layout(qtbot, widgets=(), **options):
    """创建宿主和测试布局，并显示其中的控件。"""
    host = QWidget()
    qtbot.addWidget(host)
    host.resize(400, 250)
    layout = FlowLayout(host, **options)
    for widget in widgets:
        layout.addWidget(widget)
    host.show()
    return host, layout


def _rects(widgets):
    """按添加顺序读取子项几何。"""
    return [widget.geometry().getRect() for widget in widgets]


class TestGeometry:
    """检查排版边界、对齐和内容测量。"""

    def test_public_import_and_empty_margins(self, qtbot):
        assert FlowLayout is ComponentFlowLayout is UtilityFlowLayout is LegacyFlowLayout
        _, layout = _make_layout(qtbot)
        layout.setContentsMargins(3, 5, 7, 9)
        assert layout.sizeHint() == QSize(10, 14)
        assert layout.hasHeightForWidth()
        assert layout.heightForWidth(100) == 14

    def test_flow_wraps_only_when_the_next_item_exceeds_available_width(self, qtbot):
        widgets = [_Item(30, 12), _Item(50, 24), _Item(20, 14)]
        _, layout = _make_layout(qtbot, widgets, h_spacing=8)
        layout.setContentsMargins(3, 5, 7, 9)
        layout.setGeometry(QRect(10, 20, 98, 150))
        expected = [(13, 31, 30, 12), (51, 25, 50, 24), (13, 53, 20, 14)]
        assert _rects(widgets) == expected
        assert layout.heightForWidth(98) == 56
        assert layout.heightForWidth(97) == 54
        assert _rects(widgets) == expected
        layout.setGeometry(QRect(10, 20, 97, 150))
        assert _rects(widgets) == [(13, 25, 30, 12), (13, 41, 50, 24), (71, 46, 20, 14)]

    @pytest.mark.parametrize(
        "justify, lefts",
        [
            ("start", (0, 40)),
            ("center", (60, 100)),
            ("end", (120, 160)),
            ("space-between", (0, 160)),
        ],
    )
    def test_horizontal_alignment_and_mirror(self, qtbot, justify, lefts):
        widths = (30, 40)
        widgets = [_Item(width, 20) for width in widths]
        host, layout = _make_layout(qtbot, widgets, h_spacing=10, justify=justify)
        rect = QRect(7, 0, 200, 80)
        layout.setGeometry(rect)
        assert [widget.x() for widget in widgets] == [7 + x for x in lefts]

        host.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.setGeometry(rect)
        assert [widget.x() for widget in widgets] == [
            207 - x - width for x, width in zip(lefts, widths, strict=True)
        ]

    @pytest.mark.parametrize("align, top", [("top", 0), ("center", 10), ("bottom", 20)])
    def test_runtime_vertical_alignment(self, qtbot, align, top):
        widgets = [_Item(30, 12), _Item(40, 32)]
        _, layout = _make_layout(qtbot, widgets)
        layout.set_align_items(align)
        layout.setGeometry(QRect(0, 0, 100, 80))
        assert [widget.y() for widget in widgets] == [top, 0]

    @pytest.mark.parametrize("mode", ["flow", "adaptive", "waterfall", "uniform"])
    def test_height_uses_allocated_width_and_keeps_widget_minimum(self, qtbot, mode):
        widget = _Item(200, 100, proportional=True)
        widget.setMinimumWidth(42)
        _, layout = _make_layout(qtbot, [widget], mode=mode, min_item_width=32)
        layout.setGeometry(QRect(0, 0, 80, 150))
        assert widget.geometry().getRect() == (0, 0, 80, 40)
        assert layout.heightForWidth(80) == 40
        assert layout.minimumSize().width() == 42

        layout.setGeometry(QRect(0, 0, 20, 150))
        assert widget.width() == 42
        assert layout.heightForWidth(20) == 21

    def test_adaptive_column_breakpoint_cap_and_partial_last_row(self, qtbot):
        widgets = [_Item(50, 20) for _ in range(4)]
        _, layout = _make_layout(
            qtbot, widgets, mode="adaptive", min_item_width=100, h_spacing=10, justify="center"
        )
        layout.setGeometry(QRect(0, 0, 319, 100))
        assert [widget.width() for widget in widgets] == [155, 154, 155, 154]
        assert widgets[2].y() == 24

        layout.setGeometry(QRect(0, 0, 320, 100))
        assert [widget.width() for widget in widgets] == [100] * 4
        assert [widget.x() for widget in widgets] == [0, 110, 220, 0]
        assert [widget.y() for widget in widgets] == [0, 0, 0, 24]

        layout.set_item_widths(100, 110)
        layout.setGeometry(QRect(0, 0, 360, 100))
        assert [widget.width() for widget in widgets] == [110] * 4
        assert [widget.x() for widget in widgets] == [5, 125, 245, 5]

    def test_waterfall_fills_shortest_column_and_reflows_after_resize(self, qtbot):
        widgets = [_Item(50, height) for height in (80, 30, 55, 20, 40)]
        _, layout = _make_layout(
            qtbot,
            widgets,
            mode="waterfall",
            min_item_width=100,
            h_spacing=10,
            v_spacing=6,
            align_items="top",
        )
        layout.setGeometry(QRect(0, 0, 210, 200))
        assert _rects(widgets) == [
            (0, 0, 100, 80),
            (110, 0, 100, 30),
            (110, 36, 100, 55),
            (0, 86, 100, 20),
            (110, 97, 100, 40),
        ]
        assert layout.heightForWidth(210) == 137

        layout.setGeometry(QRect(0, 0, 320, 200))
        assert [widget.x() for widget in widgets] == [0, 110, 220, 110, 220]
        assert [widget.y() for widget in widgets] == [0, 0, 0, 36, 61]
        assert layout.heightForWidth(320) == 101

        layout.set_mode("adaptive")
        layout.setGeometry(QRect(0, 0, 210, 200))
        assert [widget.y() for widget in widgets] == [0, 0, 86, 86, 147]
        assert layout.heightForWidth(210) == 187

    def test_waterfall_keeps_columns_across_pixel_width_changes(self, qtbot):
        """用等比例子项覆盖奇偶列宽与列高取整。"""
        widgets = [_Item(50, 25, proportional=True) for _ in range(5)]
        _, layout = _make_layout(
            qtbot, widgets, mode="waterfall", min_item_width=100, h_spacing=10, v_spacing=6
        )
        widths = [*range(210, 220), 320, *range(219, 209, -1)]
        for width in widths:
            layout.setGeometry(QRect(0, 0, width, 240))
            lefts = sorted({widget.x() for widget in widgets})
            columns = [lefts.index(widget.x()) for widget in widgets]
            assert columns == ([0, 1, 2, 0, 1] if width == 320 else [0, 1, 0, 1, 0])
            assert all(widget.height() == widget.width() // 2 for widget in widgets)
            assert layout.heightForWidth(width) == max(
                widget.geometry().bottom() + 1 for widget in widgets
            )

    def test_uniform_grid_shares_height_across_rows_and_honors_maximum(self, qtbot):
        widgets = [_Item(50, height) for height in (40, 80, 32, 24, 20)]
        widgets[-1].setMaximumHeight(22)
        _, layout = _make_layout(
            qtbot,
            widgets,
            mode="uniform",
            min_item_width=100,
            h_spacing=10,
            v_spacing=6,
            align_items="bottom",
        )
        rect = QRect(0, 0, 210, 300)
        layout.setGeometry(rect)
        assert _rects(widgets) == [
            (0, 0, 100, 80),
            (110, 0, 100, 80),
            (0, 86, 100, 80),
            (110, 86, 100, 80),
            (0, 230, 100, 22),
        ]
        assert layout.heightForWidth(210) == 252

        widgets[1].hide()
        layout.setGeometry(rect)
        assert [widget.height() for widget in (widgets[0], *widgets[2:])] == [40, 40, 40, 22]
        assert widgets[-1].y() == 64
        assert layout.heightForWidth(210) == 86


class TestUpdates:
    """检查 Qt 布局入口和运行时配置。"""

    def test_layout_invalidation_on_insert_remove_hide_and_show(self, qtbot):
        first, second, inserted = (_Item(40, 20) for _ in range(3))
        host, layout = _make_layout(qtbot, [first, second], h_spacing=5)
        qtbot.waitUntil(lambda: second.x() == 45)
        layout.insertWidget(1, inserted)
        qtbot.waitUntil(lambda: inserted.isVisible() and second.x() == 90)
        assert inserted.parentWidget() is host
        assert layout.itemAt(1).widget() is inserted
        assert layout.itemAt(-1) is None

        inserted.hide()
        qtbot.waitUntil(lambda: second.x() == 45)
        policy = inserted.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        inserted.setSizePolicy(policy)
        layout.activate()
        qtbot.waitUntil(lambda: second.x() == 90)
        inserted.show()
        layout.removeWidget(inserted)
        inserted.hide()
        qtbot.waitUntil(lambda: second.x() == 45)
        assert layout.count() == 2
        assert layout.takeAt(3) is None
        assert layout.takeAt(0).widget() is first
        first.hide()
        qtbot.waitUntil(lambda: second.x() == 0)

    def test_spacing_changes_in_a_nested_layout(self, qtbot):
        host = QWidget()
        qtbot.addWidget(host)
        outer = QVBoxLayout(host)
        flow = FlowLayout()
        outer.addLayout(flow)
        first, second = _Item(40, 20), _Item(40, 20)
        flow.addWidget(first)
        flow.addItem(QSpacerItem(10, 1, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed))
        flow.insertWidget(-1, second)
        host.show()
        host.resize(240, 140)

        flow.setSpacing(5)
        assert flow.spacing() == 5
        qtbot.waitUntil(lambda: second.x() - first.x() == 60)
        flow.set_h_spacing(9)
        flow.set_v_spacing(7)
        qtbot.waitUntil(lambda: second.x() - first.x() == 68)
        assert flow.spacing() == -1
        assert flow.heightForWidth(61) == 47

    def test_changing_host_direction_repositions_existing_items(self, qtbot):
        first, second = _Item(30, 20), _Item(40, 20)
        host, layout = _make_layout(qtbot, [first, second], h_spacing=10)
        qtbot.waitUntil(lambda: second.x() == 40)
        host.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        qtbot.waitUntil(lambda: first.x() + first.width() == layout.geometry().width())
        assert second.x() + second.width() + 10 == first.x()

    @pytest.mark.parametrize(
        "options",
        [
            {"h_spacing": -1},
            {"v_spacing": -1},
            {"mode": "unknown"},
            {"justify": "unknown"},
            {"align_items": "unknown"},
            {"min_item_width": 0},
            {"min_item_width": 160, "max_item_width": 150},
        ],
    )
    def test_invalid_configuration(self, options):
        with pytest.raises(ValueError):
            FlowLayout(**options)
