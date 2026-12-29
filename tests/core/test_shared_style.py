"""覆盖共享样式幂等、字体副本和组合主题回归。"""

import pytest
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QWidget

from hero_side_ui import Caption, Kbd, ShortcutEditor, Subtitle, ThemeProvider
from hero_side_ui.core import make_qfont
from hero_side_ui.core.style_apply import apply_font, apply_palette, apply_stylesheet
from hero_side_ui.themes import HEROUI_COLORS


def test_alert_constructs_close_button_as_child(qtbot):
    """可关闭提示条在构造期间保持关闭按钮的子控件归属。"""
    from hero_side_ui import Alert

    alert = Alert("操作完成", is_closable=True)
    qtbot.addWidget(alert)
    assert alert._close_btn.parentWidget() is alert
    assert not alert.isVisible()
    alert.show()
    assert alert._close_btn.isVisible()


def test_shortcut_materializes_groups_and_reuses_keycaps(qtbot):
    """快捷键段按实际内容创建，后续缩短与扩展复用已有键帽。"""
    editor = ShortcutEditor()
    qtbot.addWidget(editor)
    assert editor._keycaps._groups == []
    editor.set_value("Ctrl+S")
    assert len(editor._keycaps._groups) == 1
    first = editor._keycaps._groups[0][1][0]
    editor.set_value("Ctrl+S, Ctrl+P, Ctrl+O, Ctrl+N")
    assert len(editor._keycaps._groups) == 4
    editor.set_value("Ctrl+P")
    assert editor._keycaps._groups[0][1][0] is first
    assert all(group.isHidden() for group, _, _ in editor._keycaps._groups[1:])


def test_stylesheet_uses_actual_widget_value(qtbot):
    """外部修改样式后，下一次应用仍可恢复组件样式。"""
    widget = QWidget()
    qtbot.addWidget(widget)
    assert apply_stylesheet(widget, "color: red;")
    assert not apply_stylesheet(widget, "color: red;")
    widget.setStyleSheet("color: blue;")
    assert apply_stylesheet(widget, "color: red;")


def test_font_and_palette_preserve_explicit_masks(qtbot):
    """继承值相同也正确建立显式字体与颜色所有权。"""
    widget = QWidget()
    qtbot.addWidget(widget)
    font = QFont(widget.font())
    font.setFamily(font.family())
    apply_font(widget, font)
    assert widget.font().resolveMask() == font.resolveMask()
    assert not apply_font(widget, font)
    palette = QPalette(widget.palette())
    palette.setColor(QPalette.ColorRole.Text, palette.color(QPalette.ColorRole.Text))
    apply_palette(widget, palette)
    assert widget.palette().resolveMask() == palette.resolveMask()
    assert not apply_palette(widget, palette)


def test_font_factory_returns_independent_copies(qtbot):
    """调用方修改字体副本不会污染后续同配置请求。"""
    first = make_qfont(size_px=17, weight=500)
    expected = QFont(first)
    first.setPixelSize(42)
    first.setItalic(True)
    assert make_qfont(size_px=17, weight=500) == expected


@pytest.mark.parametrize("factory,light,dark", [(Subtitle, 500, 400), (Caption, 400, 500)])
def test_default_secondary_text_follows_theme(qtbot, factory, light, dark):
    """副标题和说明文字按有效主题切换默认灰色。"""
    widget = factory("说明", theme="light")
    qtbot.addWidget(widget)
    assert widget._current_color() == QColor(HEROUI_COLORS["default"][light])
    widget.set_theme("dark")
    assert widget._current_color() == QColor(HEROUI_COLORS["default"][dark])
    widget.set_color("#123456")
    widget.set_theme("light")
    assert widget._current_color() == QColor("#123456")


def test_shortcut_keycaps_keep_auto_subscription(qtbot):
    """全局切换后新增键帽仍跟随主题，固定主题后保持锁定。"""
    provider = ThemeProvider.instance()
    provider.set_mode("light")
    widget = ShortcutEditor(value="Ctrl+S", theme="auto")
    qtbot.addWidget(widget)
    for theme in ("dark", "light", "dark"):
        provider.set_mode(theme)
        assert widget._theme == theme
        assert all(cap._theme == theme for cap in widget.findChildren(Kbd))
    widget.set_value("Ctrl+Shift+Alt+P")
    provider.set_mode("light")
    assert all(cap._theme == "light" for cap in widget.findChildren(Kbd))
    widget.set_theme("dark")
    provider.set_mode("dark")
    provider.set_mode("light")
    assert widget._theme == "dark"
    assert all(cap._theme == "dark" for cap in widget.findChildren(Kbd))
    widget.set_theme("auto")
    assert widget._theme == "light"
    assert all(cap._theme == "light" for cap in widget.findChildren(Kbd))


def test_scrollbar_theme_updates_are_local(qtbot):
    """主题切换保持应用样式表稳定，并刷新已有及新建滚动条。"""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication, QScrollBar

    from hero_side_ui import ScrollStyle

    provider = ThemeProvider.instance()
    provider.set_mode("light")
    style = ScrollStyle.instance()
    # 其他组件测试会重置 ThemeProvider，恢复本用例的信号连接。
    try:
        provider.theme_changed.disconnect(style._on_theme_changed)
    except RuntimeError:
        pass
    provider.theme_changed.connect(style._on_theme_changed)
    host = QWidget()
    qtbot.addWidget(host)
    host.resize(300, 200)
    bar = QScrollBar(Qt.Orientation.Vertical, host)
    bar.setGeometry(10, 10, 8, 150)
    host.show()
    qtbot.mouseMove(host, pos=host.rect().bottomRight() / 2)
    style._reset_bar_to_normal(bar, animate=False)
    initial = QApplication.instance().styleSheet()
    provider.set_mode("dark")
    assert QApplication.instance().styleSheet() == initial
    assert HEROUI_COLORS["default"][700] in bar.styleSheet()
    fresh = QScrollBar(Qt.Orientation.Vertical, host)
    fresh.setGeometry(30, 10, 8, 150)
    fresh.show()
    assert HEROUI_COLORS["default"][700] in (fresh.styleSheet() or initial)
    style.set_bar_color(fresh, "primary")
    provider.set_mode("light")
    assert HEROUI_COLORS["primary"][300] in fresh.styleSheet()
    assert HEROUI_COLORS["default"][300] in bar.styleSheet()


def test_scrollbar_remove_restores_owned_local_style(qtbot):
    """卸载时归还滚动条原有局部样式，并保留用户后续修改。"""
    from PySide6.QtWidgets import QScrollBar

    from hero_side_ui import ScrollStyle

    style = ScrollStyle.instance()
    first, second = QScrollBar(), QScrollBar()
    qtbot.addWidget(first)
    qtbot.addWidget(second)
    first.setStyleSheet("border: none;")
    style._reapply_bar_style(first, 0.0)
    style._reapply_bar_style(second, 0.0)
    second.setStyleSheet("background: red;")
    style.remove_global()
    assert first.styleSheet() == "border: none;"
    assert second.styleSheet() == "background: red;"
    style.apply_global()


@pytest.mark.parametrize("host_stylesheet", ["", "QLabel#custom { color: #a34c27; }"])
def test_theme_switcher_repaints_demo_scroll_background(qtbot, qapp, host_stylesheet):
    """重新初始化后，首帧和亮暗切换均应用主题调色板。"""
    from examples._base import DemoBase
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel

    from hero_side_ui import HeroSideUIProvider, ThemeSwitcher
    from hero_side_ui.themes.theme_values import get_background, get_foreground

    class PaletteDemo(DemoBase):
        """在示例滚动区中呈现继承窗口调色板的文字。"""

        def build_content(self, layout, labels_bag):
            """在内容区添加原生文字。

            Args:
                layout: 示例页面的内容布局。
                labels_bag: 示例基类的旧标签列表。
            """
            layout.addWidget(QLabel("自动配色"))
            fixed = QLabel("自定义文字色")
            palette = QPalette()
            palette.setColor(QPalette.ColorRole.WindowText, QColor("#a34c27"))
            fixed.setPalette(palette)
            layout.addWidget(fixed)

    HeroSideUIProvider.teardown()
    original_stylesheet = qapp.styleSheet()
    try:
        qapp.setStyleSheet(host_stylesheet)
        HeroSideUIProvider.setup(
            qapp, theme="light", scroll_style=False, filter_libpng_warnings=False
        )
        provider = ThemeProvider.instance()
        demo = PaletteDemo()
        qtbot.addWidget(demo)
        demo.resize(460, 320)
        demo.show()
        qapp.processEvents()
        switcher = demo.findChild(ThemeSwitcher)
        scroll = demo.centralWidget()
        labels = {label.text(): label for label in scroll.findChildren(QLabel)}

        for clicks, expected in enumerate(("light", "dark", "light")):
            if clicks:
                qtbot.mouseClick(switcher, Qt.MouseButton.LeftButton)
                qapp.processEvents()
            assert provider.current_theme == expected
            background = QColor(get_background(expected))
            role = QPalette.ColorRole.Window
            assert qapp.palette().color(role) == background, (expected, "application palette")
            assert scroll.widget().palette().color(role) == background, (
                expected,
                "content palette",
            )
            assert scroll.viewport().grab().toImage().pixelColor(2, 2) == background, expected
            assert labels["自动配色"].palette().color(QPalette.ColorRole.WindowText) == QColor(
                get_foreground(expected)
            )
            assert labels["自定义文字色"].palette().color(QPalette.ColorRole.WindowText) == QColor(
                "#a34c27"
            )
            assert qapp.styleSheet() == host_stylesheet
    finally:
        HeroSideUIProvider.teardown()
        qapp.setStyleSheet(original_stylesheet)


def test_disabled_date_field_reuses_opacity_effect_on_theme_change(qtbot):
    """日期字段切换主题时复用禁用透明度效果，启用后释放。"""
    from PySide6.QtWidgets import QGraphicsOpacityEffect

    from hero_side_ui import DateInput

    field = DateInput(is_disabled=True, theme="light")
    qtbot.addWidget(field)
    effect = field.graphicsEffect()
    assert isinstance(effect, QGraphicsOpacityEffect)
    field.set_theme("dark")
    assert field.graphicsEffect() is effect
    assert effect.opacity() == 0.5
    field.set_is_disabled(False)
    assert field.graphicsEffect() is None


def test_date_segment_visual_cache_restores_external_style(qtbot):
    """未变化段复用配色，外部样式改写后仍恢复当前字段视觉。"""
    from hero_side_ui import DateInput

    field = DateInput(theme="light")
    qtbot.addWidget(field)
    field._apply_styles()
    segment = field._segment_widgets[0]
    style = segment.styleSheet()
    signature = segment._visual_signature
    field._apply_styles()
    assert segment._visual_signature == signature
    assert segment.styleSheet() == style
    segment.setStyleSheet("color: red;")
    field._apply_styles()
    assert segment.styleSheet() == style


def test_smooth_scroll_reuses_handles_and_pixel_input_preempts(qtbot):
    """重复滚轮复用句柄，触控板像素输入同步落地。"""
    from PySide6.QtCore import QPoint, QPointF, QPropertyAnimation, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import QScrollArea, QWidget

    from hero_side_ui import SmoothScroll
    from hero_side_ui.animation._clock import AnimationClock

    area = QScrollArea()
    qtbot.addWidget(area)
    content = QWidget()
    content.resize(1200, 1200)
    area.setWidget(content)
    area.resize(200, 200)
    area.show()
    driver = SmoothScroll.attach(area, duration=200)
    bar = area.verticalScrollBar()
    for _ in range(20):
        driver._scroll_to(bar, axis="v", delta=10)
    assert len(driver.findChildren(QPropertyAnimation)) == 1
    handle = driver._v_anim
    assert id(handle) in AnimationClock.instance()._active
    handle.setCurrentTime(100)
    previous = bar.value()
    event = QWheelEvent(
        QPointF(20, 20),
        QPointF(20, 20),
        QPoint(0, -7),
        QPoint(0, -120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.ScrollUpdate,
        False,
    )
    assert driver._handle_wheel(event)
    assert bar.value() == previous + 7
    assert handle.state() == handle.State.Stopped
    assert id(handle) not in AnimationClock.instance()._active
    driver.set_duration(0)
    driver._scroll_to(bar, axis="v", delta=5)
    driver.set_duration(100)
    driver._scroll_to(bar, axis="v", delta=5)
    assert driver._v_anim is handle
    SmoothScroll.detach(area)
    assert handle.state() == handle.State.Stopped
