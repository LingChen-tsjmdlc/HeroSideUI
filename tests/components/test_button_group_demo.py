"""验证按钮组示例的配置表单与组件组合。"""

import runpy

import pytest
from PySide6.QtCore import QRect, Qt

from hero_side_ui import Button, Select
from hero_side_ui._shared.overlays import bounds
from hero_side_ui._shared.overlays.bounds import popup_area
from tests._waits import LIMIT_MS, flush, popup_ready, until


def _show_demo(qtbot):
    """创建并显示由夹具清理的按钮组示例。

    Args:
        qtbot: pytest-qt 交互夹具。

    Returns:
        ButtonGroupDemo: 已显示并完成初始布局的示例窗口。
    """
    demo_class = runpy.run_path("examples/button_group/demo.py", run_name="button_group_demo")[
        "ButtonGroupDemo"
    ]
    window = demo_class()
    qtbot.addWidget(window)
    window.show()
    flush(qtbot)
    return window


@pytest.mark.parametrize("confines", [False, True], ids=["free-window", "confined-window"])
def test_demo_controls_and_composition_work(qtbot, recwarn, monkeypatch, confines):
    """示例组合在小屏幕与系统限制浮窗时保持可用。

    Args:
        qtbot: Qt 交互夹具。
        recwarn: 捕获组件发出的警告。
        monkeypatch: 替换屏幕边界与窗口限制规则。
        confines: 是否要求整个弹层窗口都位于屏幕内。
    """
    monkeypatch.setattr(bounds, "screen_rect", lambda widget: QRect(0, 31, 1024, 677))
    monkeypatch.setattr(bounds, "system_confines_windows", lambda: confines)
    window = _show_demo(qtbot)
    choices = window.findChildren(Select)
    assert len(choices) == 4
    assert {choice.selected_key() for choice in choices} == {"primary", "bordered", "md", "auto"}
    assert all(item.title() for choice in choices for item in choice.items())
    assert not [warning for warning in recwarn if issubclass(warning.category, RuntimeWarning)]

    operations = {button.text(): button for button in window.findChildren(Button)}
    original = len(window.dynamic.buttons())
    qtbot.mouseClick(operations["移出末项"], Qt.MouseButton.LeftButton)
    assert len(window.dynamic.buttons()) == original - 1
    detached = window._detached[-1]
    assert detached.group() is None and detached.effective_options()["color"] == "primary"
    qtbot.mouseClick(operations["放回独立按钮"], Qt.MouseButton.LeftButton)
    assert len(window.dynamic.buttons()) == original
    assert detached.group() is window.dynamic

    split = window.publish_menu.trigger_widget()
    primary, arrow = split.buttons()
    window.scroll.ensureWidgetVisible(split)
    flush(qtbot)
    qtbot.mouseClick(primary, Qt.MouseButton.LeftButton)
    assert not window.publish_menu.is_open()
    qtbot.mouseClick(arrow, Qt.MouseButton.LeftButton)
    assert window.publish_menu.is_open()
    until(qtbot, lambda: popup_ready(window.publish_menu._popover))
    assert popup_area(split).contains(window.publish_menu._popover._body_global())
    assert [item.title() for item in window.publish_menu.items()] == [
        "立即发布",
        "保存草稿",
        "提交审核",
    ]
    window.publish_menu.close()


@pytest.mark.parametrize(
    "index,name,values",
    [
        (0, "color", ("default", "primary", "secondary", "success", "warning", "danger")),
        (1, "variant", ("solid", "bordered", "flat", "light", "faded", "shadow", "ghost")),
        (2, "size", ("sm", "md", "lg", "xl")),
        (3, "radius", ("none", "sm", "md", "lg", "full", "auto")),
    ],
    ids=("color", "variant", "size", "radius"),
)
def test_preview_choices_apply_complete_single_selection_keys(qtbot, index, name, values):
    """实际选择每个选项时应传递完整键，并同步按钮组配置。"""
    window = _show_demo(qtbot)
    select = window.findChildren(Select)[index]
    received = []
    select.selection_changed.connect(received.append)
    for value in values:
        select.open()
        until(qtbot, lambda: popup_ready(select._popover))
        item = select.item_by_key(value)
        assert item is not None and item.isVisible()
        # 单选触发淡出，等关闭信号后才能开始下一次打开。
        with qtbot.waitSignal(select.closed, timeout=LIMIT_MS):
            qtbot.mouseClick(item, Qt.MouseButton.LeftButton)
        assert not select.is_open()
        assert received[-1] == value
        assert select.selected_key() == value
        expected = None if name == "radius" and value == "auto" else value
        assert window.preview.options()[name] == expected
        assert window.preview.buttons()[0].effective_options()[name] == expected
