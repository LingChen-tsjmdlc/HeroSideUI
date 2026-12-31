"""验证右键菜单外观、尺寸和定位规则。"""

import pytest
from PySide6.QtCore import QPoint, QRect, QSize, Qt

from hero_side_ui import ContextMenu, Text, ThemeProvider
from hero_side_ui._shared.overlays import bounds
from hero_side_ui.components.context_menu._geometry import child_rect, root_rect
from tests._waits import flush
from tests.components._context_menu_fixtures import host as host
from tests.components._context_menu_fixtures import make_menu as make_menu
from tests.components._context_menu_fixtures import show_menu


class TestAppearanceAndGeometry:
    """验证菜单外观、尺寸和定位规则。"""

    @pytest.mark.parametrize("size", ("sm", "md", "lg"))
    @pytest.mark.parametrize(
        "theme,color", [("light", "primary"), ("dark", "danger"), ("light", "default")]
    )
    def test_description_uses_the_title_color_and_a_smaller_font(
        self, make_menu, host, theme, color, size
    ):
        """验证描述与标题同色且字号较小。"""
        menu = make_menu(
            items=[dict(key="row", content="Title", description="Description")],
            color=color,
            theme=theme,
            size=size,
            selection_mode="multiple",
            close_on_select=False,
        )
        show_menu(menu, host)
        row = menu.item_by_key("row")
        title, description = row._regions["content"].findChildren(Text)
        for highlighted, disabled in [(False, False), (True, False), (True, True)]:
            row.set_highlighted(highlighted)
            row.set_is_disabled(disabled)
            assert title.palette().color(title.foregroundRole()) == description.palette().color(
                description.foregroundRole()
            )
            assert description.font().pixelSize() < title.font().pixelSize()

    def test_live_content_and_width_shrink_the_native_window(self, make_menu, host):
        """验证更新内容与最小宽度后窗口可收缩。"""
        menu = make_menu(items=[str(index) for index in range(10)], min_width=500)
        window = show_menu(menu, host)
        menu.set_items(["A"])
        menu.set_min_width(200)
        margin = window.layout().contentsMargins().left()
        assert window.width() == window.scroll.width() + 2 * margin
        assert window.height() == window.scroll.height() + 2 * margin

    def test_child_surfaces_preserve_the_painted_window_background(self, make_menu, host):
        """验证子控件保留窗口自绘的背景。"""
        menu = make_menu(items=["A"])
        window = show_menu(menu, host)
        assert window.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        assert not window.scroll.viewport().testAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )
        assert not window.view.autoFillBackground()

    def test_font_change_remeasures_visible_menu(self, make_menu, host, qtbot):
        """验证字体修改后重新测量可见菜单。"""
        from hero_side_ui.core import FontProvider

        provider = FontProvider.instance()
        previous = provider.family
        menu = make_menu(
            items=[dict(content="A reasonably long caption", shortcut=["command", "S"])]
        )
        root = show_menu(menu, host)
        try:
            provider.set_family("Arial")
            flush(qtbot)
            text = menu.item_by_key("A reasonably long caption")._regions["content"].findChild(Text)
            assert text.font().family() == "Arial"
            assert root._body_global().height() >= text.sizeHint().height()
        finally:
            provider.set_family(previous)

    @pytest.mark.parametrize("variant", ContextMenu.VALID_VARIANTS)
    @pytest.mark.parametrize("color", ("default", "primary", "danger"))
    @pytest.mark.parametrize("size", ContextMenu.VALID_SIZES)
    def test_style_combinations(self, make_menu, host, variant, color, size):
        """验证变体、配色与尺寸可组合。"""
        menu = make_menu(items=["A"], variant=variant, color=color, size=size)
        window = show_menu(menu, host)
        assert window._body_global().width() >= 200
        assert menu.item_by_key("A")._color == color

    def test_setters_live_and_submenu_preference_is_next_session_only(self, make_menu, host):
        """验证样式设置即时生效且子菜单方向下次生效。"""
        menu = make_menu(items=[dict(content="More", children=["Child"])])
        root = show_menu(menu, host)
        menu._chain.open_child(menu.item_by_key("More"))
        side = menu._chain.stack[-1].side
        menu.set_submenu_side("left")
        assert menu._chain.stack[-1].side == side
        menu.set_variant("bordered")
        menu.set_color("danger")
        menu.set_size("lg")
        menu.set_radius("full")
        menu.set_shadow("none")
        menu.set_min_width(280)
        menu.set_max_height(120)
        assert root._radius == "lg" and root._shadow == "none"
        assert root._body_global().width() >= 280
        assert root._body_global().height() <= 120
        assert menu.item_by_key("Child")._color == "danger"

    def test_root_corners_and_repeated_submenu_reversal(self):
        """验证贴边定位和反复切换子菜单方向。"""
        area = QRect(0, 0, 600, 400)
        assert root_rect(QPoint(580, 380), QSize(200, 150), area) == QRect(380, 230, 200, 150)
        row = QRect(450, 100, 100, 30)
        rect, side = child_rect(row, QSize(200, 150), area, "right")
        assert side == "left" and area.contains(rect)
        rect, side = child_rect(QRect(10, 100, 100, 30), QSize(200, 150), area, side)
        assert side == "right" and rect.left() == 110 and area.contains(rect)
        rect, side = child_rect(QRect(480, 100, 100, 30), QSize(200, 150), area, side)
        assert side == "left" and rect.right() == 479 and area.contains(rect)

    def test_submenu_clamps_only_when_neither_side_fits(self):
        """验证两侧都摆不下时才限制子菜单位置。"""
        area = QRect(0, 0, 600, 400)
        rect, side = child_rect(QRect(250, 100, 100, 30), QSize(500, 150), area, "right")
        assert side == "right" and area.contains(rect)
        assert rect.intersects(QRect(250, 100, 100, 30))

    def test_oversized_menu_uses_full_available_screen(self, make_menu, host, qtbot, monkeypatch):
        """大菜单可以宽于、高于宿主，超出屏幕可用区域的内容仍能滚动。"""
        host.resize(260, 160)
        # 模拟区域须落在真实可用区内，否则系统菜单栏会把顶层菜单向下推。
        available = host.screen().availableGeometry()
        screen = QRect(available.topLeft(), QSize(640, 400).boundedTo(available.size()))
        host.move(screen.topLeft() + QPoint(40, 40))
        monkeypatch.setattr(bounds, "screen_rect_at", lambda pos, fallback: screen)
        menu = make_menu(
            items=[dict(key=str(i), content="Long label " * 30) for i in range(30)],
            min_width=5000,
            shadow="none",
        )
        window = show_menu(menu, host, QPoint(240, 140))
        flush(qtbot)
        assert window._body_global() == screen
        assert window.mask().isEmpty()
        assert window.scroll.verticalScrollBar().maximum() > 0
        assert menu.item_by_key("0").horizontal_maximum() > 0
        assert not window.scroll.horizontalScrollBar().isVisible()

    def test_theme_updates_rows_and_windows(self, make_menu, host):
        """验证主题更新同时应用到菜单行与窗口。"""
        menu = make_menu(items=["A"])
        window = show_menu(menu, host)
        menu.set_theme("dark")
        assert menu.item_by_key("A")._theme == window._theme == "dark"
        menu.set_theme("auto")
        assert menu._theme == ThemeProvider.instance().current_theme
