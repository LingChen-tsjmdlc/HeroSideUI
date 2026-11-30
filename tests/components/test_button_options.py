"""验证按钮分组配置与共用动画、阴影能力。"""

import pytest
from PySide6.QtCore import QAbstractAnimation, QPointF, Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget

from hero_side_ui import Button, ButtonGroup
from hero_side_ui.core.shadow_paint import ShadowLayer
from tests._waits import flush


def test_disabling_animation_clears_active_effects(qtbot):
    """关闭动画时应清除当前波纹并立即恢复缩放。"""
    button = Button("动画")
    qtbot.addWidget(button)
    button.show()
    qtbot.mousePress(button, Qt.MouseButton.LeftButton)
    assert button._ripple_overlay._ripples
    button._press_scale._anim.setCurrentTime(40)
    assert button._press_scale.scale_value < 1
    button.set_disable_animation(True)
    assert not button._ripple_overlay._ripples
    assert button._press_scale.scale_value == 1
    assert button._press_scale._anim.state() == QAbstractAnimation.State.Stopped
    qtbot.mouseRelease(button, Qt.MouseButton.LeftButton)
    button.set_disable_animation(False)
    qtbot.mousePress(button, Qt.MouseButton.LeftButton)
    assert button._ripple_overlay._ripples
    qtbot.mouseRelease(button, Qt.MouseButton.LeftButton)


def test_ripple_can_be_enabled_after_disabled_construction(qtbot):
    """构造时关闭波纹的按钮也应支持运行时重新启用。"""
    button = Button("波纹", disable_ripple=True)
    qtbot.addWidget(button)
    button.show()
    assert button._ripple_overlay is None
    button.set_disable_ripple(False)
    qtbot.mousePress(button, Qt.MouseButton.LeftButton)
    assert button._ripple_overlay._ripples
    button.set_disable_ripple(True)
    assert not button._ripple_overlay._ripples
    assert button._press_scale._anim.state() == QAbstractAnimation.State.Running
    qtbot.mouseRelease(button, Qt.MouseButton.LeftButton)


def test_group_animation_flags_and_explicit_false_override(qtbot):
    """显式动画开关应覆盖组级默认值。"""
    inherited = Button("继承")
    explicit = Button("覆盖", disable_animation=False, disable_ripple=False)
    group = ButtonGroup([inherited, explicit], disable_animation=True)
    qtbot.addWidget(group)
    group.show()
    assert inherited._ripple_overlay is None or not inherited._ripple_overlay._enabled
    assert explicit._ripple_overlay._enabled
    group.set_disable_animation(False)
    group.set_disable_ripple(True)
    assert not inherited._ripple_overlay._enabled and explicit._ripple_overlay._enabled


def test_ripple_clip_matches_outer_corners_in_group(qtbot):
    """波纹应在外侧裁圆角，拼接处保留完整直角。"""
    first, last = Button("一"), Button("二")
    group = ButtonGroup([first, last], radius="lg")
    qtbot.addWidget(group)
    group.show()
    flush(qtbot)
    first_path = first._ripple_overlay.clip_path()
    last_path = last._ripple_overlay.clip_path()
    assert not first_path.contains(QPointF(0.5, 0.5))
    assert first_path.contains(QPointF(first.width() - 0.5, 0.5))
    assert last_path.contains(QPointF(0.5, 0.5))
    assert not last_path.contains(QPointF(last.width() - 0.5, 0.5))


@pytest.mark.parametrize(
    "color", ["default", "primary", "secondary", "success", "warning", "danger"]
)
def test_shadow_reuses_shared_layer_without_replacing_press_effect(qtbot, color):
    """语义色阴影应复用公共阴影层并保留按压效果。"""
    host = QWidget()
    qtbot.addWidget(host)
    layout = QVBoxLayout(host)
    button = Button("阴影", variant="shadow", color=color)
    layout.addWidget(button)
    host.show()
    flush(qtbot)
    layer = button._shadow_layer
    assert isinstance(layer, ShadowLayer) and layer.isVisible()
    assert button.graphicsEffect() is button._press_scale._effect
    assert not layer.grab().toImage().isNull()
    button.set_variant("solid")
    assert not layer.isVisible()
    button.set_variant("shadow")
    assert layer.isVisible()
    button.setEnabled(False)
    assert not layer.isVisible()


def test_reset_unknown_override_raises(qtbot):
    """清除未知配置覆盖时应明确报错。"""
    button = Button()
    qtbot.addWidget(button)
    with pytest.raises(ValueError):
        button.reset_group_override("unknown")
