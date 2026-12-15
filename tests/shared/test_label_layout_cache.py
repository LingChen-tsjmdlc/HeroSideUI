"""检查浮动标签相同字号与字重帧的增量更新。"""

import pytest

from hero_side_ui import Input


@pytest.mark.parametrize("required", [False, True])
def test_repeated_label_progress_preserves_geometry_and_font_calls(qtbot, monkeypatch, required):
    """重复帧保留布局结果，字号变化时同步新尺寸。"""
    item = Input(label="Label", value="Content", is_required=required)
    qtbot.addWidget(item)
    item.resize(300, 90)
    item.show()
    item._label_anim.set_state(True, animate=False)
    label = item._inside_label
    counts = {"size": 0, "weight": 0}

    def count(name, original):
        """计数并转发文字属性 setter。

        Args:
            name: 计数名称。
            original: 原始属性 setter。

        Returns:
            包装后的可调用对象。
        """

        def wrapped(value):
            """记录属性调用。

            Args:
                value: 新属性值。

            Returns:
                原始属性 setter 的结果。
            """
            counts[name] += 1
            return original(value)

        return wrapped

    monkeypatch.setattr(label, "set_size", count("size", label.set_size))
    monkeypatch.setattr(label, "set_weight", count("weight", label.set_weight))
    item._apply_label_progress(0.8)
    geometry = label.geometry()
    counts.update(size=0, weight=0)
    item._apply_label_progress(0.8)
    assert counts == {"size": 0, "weight": 0} and label.geometry() == geometry
    item._apply_label_progress(0.0)
    assert counts["size"] == counts["weight"] == 1


def test_hidden_input_updates_label_immediately_and_visible_input_animates(qtbot):
    """隐藏字段完成标签状态更新，显示后的输入保留浮动过渡。"""
    item = Input(label="Label")
    qtbot.addWidget(item)
    item.set_value("Hidden")
    assert item._label_anim.progress_value() == 1.0
    assert not item._label_anim.is_animating
    item.set_value("")
    assert item._label_anim.progress_value() == 0.0
    item.resize(300, 90)
    item.show()
    item.clearFocus()
    item.line_edit.clearFocus()
    item._label_anim.set_state(False, animate=False)
    item.set_value("Visible")
    assert item._label_anim.is_animating
    assert item._label_anim._anim.duration() == 200
    item._label_anim._anim.setCurrentTime(200)
    assert item._label_anim.progress_value() == 1.0
