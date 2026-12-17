"""验证滚动视口外主题延后更新与可见前同步。"""

import gc
import weakref

import pytest
from PySide6.QtCore import QAbstractAnimation
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QScrollArea, QVBoxLayout, QWidget
from shiboken6 import delete

from hero_side_ui import Button, Card, Chip, Input, NumberInput, ThemeProvider


@pytest.fixture
def provider():
    """为本组测试使用独立主题管理器。

    Yields:
        初始亮色的主题管理器。
    """
    ThemeProvider._reset_for_test()
    instance = ThemeProvider.instance()
    instance.set_mode("light")
    yield instance
    ThemeProvider._reset_for_test()


def make_page(qtbot):
    """创建带顶部与底部按钮的真实滚动容器。

    Args:
        qtbot: Qt 测试工具。

    Returns:
        滚动容器、内容、顶部按钮与底部按钮。
    """
    area = QScrollArea()
    qtbot.addWidget(area)
    area.resize(360, 200)
    content = QWidget()
    content.resize(320, 2000)
    top = Button("顶部", parent=content)
    top.setGeometry(10, 10, 120, 40)
    bottom = Button("底部", parent=content)
    bottom.setGeometry(10, 1900, 120, 40)
    area.setWidget(content)
    area.show()
    return area, content, top, bottom


def test_visible_theme_is_synchronous_and_hidden_rows_are_deferred(qtbot, provider):
    """首屏当轮完成更新，视口外分批追上最新主题。"""
    _area, _content, top, bottom = make_page(qtbot)
    provider.set_mode("dark")
    assert top._theme == "dark"
    assert bottom._theme == "light"
    assert bottom in provider._deferred._pending
    qtbot.waitUntil(lambda: not provider._deferred._pending)
    assert bottom._theme == "dark"
    assert not provider._deferred._timer.isActive()
    assert not provider._deferred._watched


def test_scroll_and_resize_sync_newly_visible_rows(qtbot, provider):
    """滚动到新区域时，在事件返回与绘制前同步。"""
    area, _content, _top, bottom = make_page(qtbot)
    provider.set_mode("dark")
    area.verticalScrollBar().setValue(area.verticalScrollBar().maximum())
    assert bottom._theme == "dark"
    area.verticalScrollBar().setValue(0)
    provider.set_mode("light")
    assert bottom in provider._deferred._pending
    area.resize(360, 2100)
    assert bottom._theme == "light"


def test_rapid_toggle_and_fixed_theme_cancel_pending(qtbot, provider):
    """快速往返使用最新主题，固定主题取消排队。"""
    area, _content, top, bottom = make_page(qtbot)
    provider.set_mode("dark")
    provider.set_mode("light")
    assert bottom not in provider._deferred._pending
    provider.set_mode("dark")
    bottom.set_theme("light")
    assert bottom not in provider._deferred._pending
    area.verticalScrollBar().setValue(area.verticalScrollBar().maximum())
    assert bottom._theme == "light"
    assert top._theme == "dark"


def test_pending_widget_syncs_before_render_and_reparent(qtbot, provider):
    """公开截图与移动到新宿主立即使用有效主题。"""
    _area, content, _top, bottom = make_page(qtbot)
    provider.set_mode("dark")
    bottom.grab()
    assert bottom._theme == "dark"
    provider.set_mode("light")
    bottom.setParent(content)
    bottom.show()
    assert bottom._theme == "light"


def test_hidden_widgets_keep_synchronous_theme(qtbot, provider):
    """未显示窗口与显式隐藏组件保留同步更新。"""
    hidden = Button("隐藏")
    qtbot.addWidget(hidden)
    _area, _content, _top, bottom = make_page(qtbot)
    bottom.hide()
    provider.set_mode("dark")
    assert hidden._theme == bottom._theme == "dark"


def test_offscreen_group_updates_children_and_keeps_fixed_colors(qtbot, provider):
    """父容器与子件同步，固定色子件保持设定。"""
    area, content, _top, _bottom = make_page(qtbot)
    card = Card(parent=content)
    card.setGeometry(10, 1500, 250, 180)
    auto = Button("自动", parent=card)
    auto.move(10, 10)
    fixed = Button("固定", theme="light", parent=card)
    fixed.move(10, 60)
    card.show()
    auto.show()
    fixed.show()
    provider.set_mode("dark")
    area.verticalScrollBar().setValue(1450)
    assert card._theme == auto._theme == "dark"
    assert fixed._theme == "light"


def test_pending_queue_releases_destroyed_widgets(qtbot, provider):
    """待处理组件销毁后可回收，队列取消后停止。"""
    _area, _content, _top, bottom = make_page(qtbot)
    provider.set_mode("dark")
    reference = weakref.ref(bottom)
    delete(bottom)
    del bottom
    gc.collect()
    assert reference() is None
    provider._deferred._apply_batch()
    assert not provider._deferred._pending
    assert not provider._deferred._timer.isActive()
    assert not provider._deferred._watched


def test_theme_signal_observes_updated_visible_components(qtbot, provider):
    """主题信号发出时，可见组件已经应用对应主题。"""
    _area, _content, top, _bottom = make_page(qtbot)
    observed = []
    provider.theme_changed.connect(lambda theme: observed.append((theme, top._theme)))
    provider.set_mode("dark")
    assert observed == [("dark", "dark")]


def test_nested_viewports_sync_at_scroll(qtbot, provider):
    """嵌套滚动视口仍在显示前完成主题。"""
    outer, content, _top, _bottom = make_page(qtbot)
    inner = QScrollArea(content)
    inner.setGeometry(10, 1100, 280, 180)
    carrier = QWidget()
    layout = QVBoxLayout(carrier)
    buttons = [Button(str(index)) for index in range(20)]
    for button in buttons:
        layout.addWidget(button)
    inner.setWidget(carrier)
    inner.show()
    provider.set_mode("dark")
    outer.verticalScrollBar().setValue(1100)
    assert buttons[0]._theme == "dark"
    inner.verticalScrollBar().setValue(inner.verticalScrollBar().maximum())
    assert buttons[-1]._theme == "dark"


def test_pending_widget_can_unregister_during_theme_callback(qtbot, provider, monkeypatch):
    """后台回调内注销组件时清空监听并保持队列可继续推进。"""
    _area, _content, _top, bottom = make_page(qtbot)
    provider.set_mode("dark")
    original = bottom._apply_provider_theme

    def apply(theme):
        """应用主题并注销自身。

        Args:
            theme: 当前有效主题。
        """
        original(theme)
        provider.unregister(bottom)

    monkeypatch.setattr(bottom, "_apply_provider_theme", apply)
    provider._deferred._apply_batch()
    assert bottom._theme == "dark"
    assert not provider.is_registered(bottom)
    assert not provider._deferred._pending
    assert not provider._deferred._watched


def test_pending_theme_failure_keeps_registry_error_handling(qtbot, provider, monkeypatch):
    """后台异常沿用告警机制，后续主题仍可重试。"""
    area, _content, _top, bottom = make_page(qtbot)
    provider.set_mode("dark")
    original = bottom._apply_provider_theme

    def fail(theme):
        """模拟样式应用错误。

        Args:
            theme: 当前有效主题。
        """
        raise ValueError("theme test failure")

    monkeypatch.setattr(bottom, "_apply_provider_theme", fail)
    with pytest.warns(RuntimeWarning, match="theme test failure"):
        provider._deferred._apply_batch()
    assert provider.is_registered(bottom)
    assert not provider._deferred._pending
    monkeypatch.setattr(bottom, "_apply_provider_theme", original)
    provider.set_mode("light")
    provider.set_mode("dark")
    area.verticalScrollBar().setValue(area.verticalScrollBar().maximum())
    assert bottom._theme == "dark"


@pytest.mark.parametrize("component", [Input, NumberInput])
@pytest.mark.parametrize("placement", ["inside", "outside", "outside-left", "outside-top"])
@pytest.mark.parametrize("invalid", [False, True])
def test_field_theme_update_matches_full_style(qtbot, provider, component, placement, invalid):
    """主题快捷路径与完整样式保持字体、布局、可用性及终态像素一致。"""
    field = component(
        label="必填",
        is_required=True,
        description="说明",
        error_message="错误",
        is_invalid=invalid,
        label_placement=placement,
        start_content="heroicons--x-mark-16-solid",
        is_clearable=True,
    )
    qtbot.addWidget(field)
    field.resize(320, 100)
    field.show()
    before_font = field.line_edit.font()
    original_slot = field._start_slot_layout.itemAt(0).widget()
    provider.set_mode("dark")
    assert field._start_slot_layout.itemAt(0).widget() is original_slot
    for animation in field.findChildren(QAbstractAnimation):
        if animation.loopCount() != -1:
            animation.setCurrentTime(animation.totalDuration())
    quick = field.grab().toImage()
    palette = field.line_edit.palette()
    geometry = field._wrapper.geometry()
    field._apply_styles()
    assert field.line_edit.font() == before_font
    assert field.line_edit.palette().color(QPalette.ColorRole.Text) == palette.color(
        QPalette.ColorRole.Text
    )
    assert field._wrapper.geometry() == geometry
    assert field.grab().toImage() == quick


@pytest.mark.parametrize(
    "variant", ["solid", "bordered", "flat", "faded", "light", "dot", "shadow"]
)
def test_chip_theme_update_matches_full_style(qtbot, provider, variant):
    """标签主题快捷路径保持组合内容与完整重建的终态一致。"""
    chip = Chip("内容", variant=variant, is_closable=True)
    qtbot.addWidget(chip)
    chip.show()
    provider.set_mode("dark")
    quick = chip.grab().toImage()
    chip._apply_styles()
    assert chip.grab().toImage() == quick


def test_theme_callback_can_switch_to_latest_theme(qtbot, provider, monkeypatch):
    """组件回调中的新切换优先，外层广播与后台队列保持最新主题。"""
    _area, _content, top, bottom = make_page(qtbot)
    original = top._apply_provider_theme

    def apply(theme):
        """应用主题并在深色回调中切回亮色。

        Args:
            theme: 当前主题。
        """
        original(theme)
        if theme == "dark":
            provider.set_mode("light")

    monkeypatch.setattr(top, "_apply_provider_theme", apply)
    observed = []
    provider.theme_changed.connect(observed.append)
    provider.set_mode("dark")
    assert provider.current_theme == top._theme == "light"
    assert observed == ["light"]
    qtbot.waitUntil(lambda: not provider._deferred._pending)
    assert bottom._theme == "light"
    assert not provider._deferred._broadcasting
    assert not provider._deferred._watched
