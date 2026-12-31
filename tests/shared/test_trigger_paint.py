"""验证滚动容器内选择字段的绘制缓存和箭头动画。"""

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QImage

from hero_side_ui import Autocomplete, ScrollShadow, Select


@pytest.mark.parametrize("factory", [Select, Autocomplete])
def test_rotation_draws_live_field_and_restores_cache(qtbot, factory):
    """验证旋转中字段保持显示，反向旋转和立即结束都能恢复缓存。

    Args:
        qtbot: Qt 控件管理及事件循环夹具。
        factory: 使用共享触发器的选择控件类型。
    """
    panel = ScrollShadow()
    qtbot.addWidget(panel)
    # 窗口激活时可能先聚焦输入框，避免自动展开提前把箭头转到终点。
    options = {"menu_trigger": "manual"} if factory is Autocomplete else {}
    field = factory(label="Assignee", label_placement="outside-top", theme="dark", **options)
    panel.add_widget(field)
    panel.resize(320, 130)
    panel.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    panel.show()
    panel.setFocus()
    qtbot.waitExposed(panel)
    assert field.isVisible()
    effect = field._input.graphicsEffect()
    button = field._end.selector_btn
    # 首次显示时的悬浮或焦点过渡也会暂停缓存，等它恢复后再单独验证箭头旋转。
    qtbot.waitUntil(effect.isEnabled)
    assert not field.is_open()
    assert button.angle() == 0
    button.set_angle(180, animated=True, duration=150)
    assert not effect.isEnabled()
    canvas = QImage(480, 250, QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.GlobalColor.transparent)
    panel.render(canvas, QPoint(60, 50))
    origin = field.mapTo(panel, QPoint()) + QPoint(60, 50)
    center = origin + QPoint(field.width() // 2, field.height() - 16)
    assert canvas.pixelColor(center).alpha() == 255
    qtbot.waitUntil(effect.isEnabled)
    assert button.angle() == 180
    button.set_angle(0, animated=True)
    assert not effect.isEnabled()
    field.set_disable_selector_icon_rotation(True)
    assert effect.isEnabled()
    assert button.angle() == 0


@pytest.mark.parametrize("factory", [Select, Autocomplete])
def test_background_and_rotation_finish_independently(qtbot, factory):
    """背景与箭头反向交叠时，最后一个动画结束才恢复缓存。

    Args:
        qtbot: Qt 控件夹具。
        factory: 使用选择触发器的组件。
    """
    from PySide6.QtGui import QColor

    panel = ScrollShadow()
    qtbot.addWidget(panel)
    options = {"menu_trigger": "manual"} if factory is Autocomplete else {}
    field = factory(label="Assignee", theme="dark", **options)
    panel.add_widget(field)
    panel.resize(320, 130)
    panel.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    panel.show()
    panel.setFocus()
    qtbot.waitExposed(panel)
    effect = field._input.graphicsEffect()
    qtbot.waitUntil(effect.isEnabled)
    wrapper = field._input._wrapper
    button = field._end.selector_btn
    assert button.angle() == 0
    wrapper.set_bg_color(QColor("#4580b5"))
    anim = wrapper._bg_anim
    assert not effect.isEnabled()
    button.set_angle(180, animated=True)
    button.set_angle(0, animated=False)
    assert not effect.isEnabled()

    for scale in (1, 2):
        canvas = QImage(panel.size() * scale, QImage.Format.Format_ARGB32_Premultiplied)
        canvas.setDevicePixelRatio(scale)
        center = wrapper.mapTo(panel, wrapper.rect().center()) * scale
        for step in range(1, 6):
            anim.setCurrentTime((scale - 1) * 60 + step * 10)
            canvas.fill(Qt.GlobalColor.transparent)
            panel.render(canvas)
            assert canvas.pixelColor(center).name() == wrapper.bg_color.name()
    anim.setCurrentTime(anim.duration())
    assert effect.isEnabled()


@pytest.mark.parametrize("individual", [False, True])
def test_scroll_flow_only_pauses_affected_cache(qtbot, individual):
    """长布局内过渡和循环并发时，静止区域仍然可以复用缓存。

    Args:
        qtbot: Qt 控件夹具。
        individual: 是否通过已有图形效果触发逐项缓存。
    """
    from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget

    from hero_side_ui import Button, FlowLayout, Spinner, Switch

    scroll = QScrollArea()
    qtbot.addWidget(scroll)
    host = QWidget()
    layout = FlowLayout(host, mode="uniform", min_item_width=125)
    group = QWidget()
    box = QVBoxLayout(group)
    toggle = Switch("Action")
    busy = Spinner()
    box.addWidget(toggle)
    box.addWidget(busy)
    busy.hide()
    layout.addWidget(group)
    other = QLabel("Static")
    layout.addWidget(other)
    if individual:
        layout.addWidget(Button("Button"))
    for i in range(300 - layout.count()):
        layout.addWidget(QLabel(str(i)))
    scroll.setWidgetResizable(True)
    scroll.setWidget(host)
    scroll.resize(440, 310)
    scroll.show()
    qtbot.waitExposed(scroll)
    effect = (group if individual else host).graphicsEffect()
    assert effect.isEnabled()
    toggle.set_is_selected(True)
    assert not effect.isEnabled()
    busy.show()
    qtbot.waitUntil(busy._driver_a.is_running)
    toggle.set_is_selected(False)
    if individual:
        assert other.graphicsEffect().isEnabled()
    busy.hide()
    qtbot.waitUntil(effect.isEnabled)
    busy.show()
    assert not effect.isEnabled()
    busy.deleteLater()
    qtbot.waitUntil(effect.isEnabled)
