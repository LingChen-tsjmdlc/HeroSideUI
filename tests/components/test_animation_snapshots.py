"""检查快照与动画并行时的实际画面和控件可见性。"""

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QImage, QRegion
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from hero_side_ui import Button, Popover, Spinner, Toast, Tooltip


@pytest.fixture(params=[Tooltip, Popover])
def popup(qtbot, request):
    """创建带静态文本的浮层。

    Args:
        qtbot: Qt 控件夹具。
        request: 当前浮层类型的测试参数。

    Returns:
        以手动方式打开的浮层。
    """
    host = QWidget()
    qtbot.addWidget(host)
    host.resize(420, 280)
    anchor = QLabel("Open", host)
    anchor.move(160, 140)
    widget = request.param(parent=host, theme="light")
    widget.set_content(QLabel("Persistent text"))
    if isinstance(widget, Popover):
        widget.attach(anchor, event="manual")
    else:
        widget.attach(anchor)
    host.show()
    widget.open()
    return widget


def test_reverse_keeps_text_through_exit(popup):
    """快速关闭时沿用含文字的完整快照，反向重开后恢复真实内容。

    Args:
        popup: 入场中的浮层。
    """
    proxy = popup._scale_proxy
    animation = popup._fade._anim
    animation.setCurrentTime(animation.duration() // 2)
    before = proxy.pixmap().toImage()
    assert popup._content.isHidden()
    popup.close()
    assert proxy.pixmap().toImage() == before
    animation.setCurrentTime(animation.duration() // 2)
    popup.open()
    animation.setCurrentTime(animation.duration())
    assert not proxy.is_active()
    assert popup._content.isVisible()


def test_replace_during_fade_keeps_nested_spinner_live(popup):
    """切换主题时更新文字快照，替换为嵌套动画后继续实时绘制。

    Args:
        popup: 入场中的浮层。
    """
    proxy = popup._scale_proxy
    initial = proxy.pixmap().toImage()
    popup.set_theme("dark")
    assert proxy.pixmap().toImage() != initial
    panel = QWidget()
    nested = QVBoxLayout()
    QVBoxLayout(panel).addLayout(nested)
    spinner = Spinner()
    nested.addWidget(spinner)
    popup.set_content(panel)
    assert not proxy.is_active()
    popup.close()
    popup.open()
    assert spinner.isVisible()
    assert spinner._driver_a.is_running()
    assert not proxy.is_active()


def _frame(widget: QWidget) -> QImage:
    """采集不带窗口背景的控件画面。

    Args:
        widget: 需要采样的控件。

    Returns:
        保留透明度的合成结果。
    """
    image = QImage(widget.rect().size(), QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    widget.render(image, QPoint(), QRegion(), QWidget.RenderFlag.DrawChildren)
    return image


def test_toast_loading_animates_inside_static_fade(qtbot):
    """固定卡片透明度，只推进加载动画，检查静态快照复用和图标变化。

    Args:
        qtbot: Qt 控件夹具。
    """
    card = Toast(title="Saving", is_loading=True, timeout=0)
    qtbot.addWidget(card)
    card.show()
    card.set_opacity(0)
    card.set_opacity(0.55)
    spinner = card._spinner
    assert spinner.isVisible() and spinner._driver_a.is_running()
    assert card._content_rect().contains(spinner.geometry().center())
    key = card._fade_pixmap.cacheKey()
    before = _frame(card).copy(spinner.geometry())
    spinner._driver_a.phase = 0.4
    spinner._driver_b.phase = 0.4
    assert _frame(card).copy(spinner.geometry()) != before
    assert card._fade_pixmap.cacheKey() == key
    card.set_title("Saved")
    assert card._fade_pixmap.cacheKey() != key
    card.set_loading(False)
    assert card._icon_label.isHidden()
    card.set_opacity(1)
    assert card._icon_label.isVisible() and spinner.isHidden()
    card.set_loading(True)
    assert not spinner.graphicsEffect().isEnabled()


def test_toast_slot_replacement_during_fade(qtbot):
    """换掉正在淡出的插槽后，不恢复已销毁控件，也不覆盖新按钮的效果。

    Args:
        qtbot: Qt 控件夹具。
    """
    button = Button("Undo")
    effect = button.graphicsEffect()
    old = QLabel("Old")
    card = Toast(title="Undo", end_content=old, timeout=0)
    qtbot.addWidget(card)
    card.show()
    card.set_opacity(0.45)
    with qtbot.waitSignal(old.destroyed):
        card.set_end_content(button)
    assert button.graphicsEffect() is effect
    assert button.isVisible()
    card.set_opacity(1)
    assert button.isVisible() and button.graphicsEffect() is effect
