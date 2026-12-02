"""验证图库和项目卡片演示的实际交互。"""

import os
import runpy
import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QEnterEvent, QPixmap
from PySide6.QtWidgets import QApplication

from hero_side_ui import Button, HeroSideUIProvider, Image
from tests._waits import flush, until


@pytest.mark.skipif(sys.platform != "win32", reason="验证 Windows 原生窗口的绘制路径")
def test_demo_native_startup_and_thumbnail_press_have_no_painter_conflict():
    """以默认动画配置启动示例，并检查窗口绘制和交互退出。"""
    result = subprocess.run(
        [sys.executable, "-m", "tests.components._carousel_paint_probe"],
        cwd=Path(__file__).resolve().parents[2],
        env={**os.environ, "QT_QPA_PLATFORM": "windows", "PYTHONIOENCODING": "utf-8"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert not any(
        text in result.stderr
        for text in ("QPainter::", "QWidgetEffectSourcePrivate", "Recursive repaint", "Traceback")
    ), result.stderr


@pytest.fixture
def carousel_demo(qapp, qtbot):
    """在独立配置中创建演示窗口，结束后释放主题和窗口。

    Args:
        qapp: pytest-qt 共享的 QApplication。
        qtbot: 用于管理演示窗口的 pytest-qt 夹具。

    Yields:
        已显示的演示窗口。
    """
    path = Path(__file__).resolve().parents[2] / "examples" / "carousel" / "demo.py"
    demo_class = runpy.run_path(str(path), run_name="carousel_demo")["CarouselDemo"]
    HeroSideUIProvider.setup(qapp, theme="light", filter_libpng_warnings=False)
    window = None
    try:
        window = demo_class(disable_animation=True)
        qtbot.addWidget(window)
        window.show()
        until(qtbot, window.gallery.isVisible)
        yield window
    finally:
        if window is not None:
            window.close()
            flush(qtbot)
        HeroSideUIProvider.teardown()


def test_demo_thumbnail_navigation_and_offline_images(qtbot, carousel_demo):
    """四张独立照片可直接读取，缩略图点击同步图名。"""
    window = carousel_demo
    assert window.gallery.count() == len(window.thumbnails) == 4
    QApplication.sendEvent(window.gallery, QEvent(QEvent.Type.Leave))
    assert window.gallery._play_button.isHidden()
    QApplication.sendEvent(window.gallery, QEnterEvent(QPointF(), QPointF(), QPointF()))
    assert window.gallery._play_button.isVisible()
    window.gallery_autoplay.set_is_selected(False)
    assert window.gallery._play_button.isVisible() and not window.gallery.is_playing()
    window.gallery_playback.set_is_selected(False)
    assert window.gallery._play_button.isHidden()
    window.gallery_autoplay.set_is_selected(True)
    assert window.gallery._play_button.isHidden()
    window.gallery_playback.set_is_selected(True)
    assert window.gallery._play_button.isVisible()
    window.gallery_arrows.set_is_selected(False)
    assert window.gallery._previous.isHidden()
    window.gallery_controls_position.set_selected_key("horizontal_top")
    window.gallery_arrows.set_is_selected(True)
    assert window.gallery._previous.y() == 12
    assert window.gallery._viewport.rect().contains(window.gallery._indicator_surface.geometry())
    images = [thumb.findChild(Image) for thumb in window.thumbnails]
    assert all(image is not None and image.status() == "loaded" for image in images)
    assert len({image.pixmap().cacheKey() for image in images}) == 4

    qtbot.mouseClick(window.thumbnails[-1], Qt.MouseButton.LeftButton)
    assert window.gallery.current_index() == 3
    assert window.photo_title.text() == "海岸断崖"
    assert window.gallery.go_next()
    assert window.photo_title.text() == "高山湖畔"


def test_demo_cards_and_navigation_options(qtbot, carousel_demo):
    """卡片的操作、增删和导航选项连接到可见组件。"""
    window = carousel_demo
    window.tabs.set_selected("cards", animate=False)
    until(qtbot, window.cards.isVisible)

    window.cards.current_widget().findChild(Button).click()
    assert window.card_status.text() == "已查看 设计评审"
    window.add_page.click()
    assert (window.cards.count(), window.cards.current_index()) == (4, 3)
    assert window.cards._counter.text() == "4 / 4"
    window.remove_page.click()
    assert (window.cards.count(), window.cards.current_index()) == (3, 2)

    window.loop.set_is_selected(True)
    assert window.cards.go_next()
    assert window.cards.current_index() == 0
    window.arrows.set_is_selected(False)
    assert window.cards._previous.isHidden() and window.cards._next.isHidden()
    window.indicator.set_selected_key("dots")
    assert list(window.cards._indicator_surface._active_buttons) == list(range(3))
    window.indicator.set_selected_key("none")
    assert window.cards._indicator_surface.isHidden()
    window.radius.set_selected_key("none")
    assert window.cards._viewport.mask().isEmpty()
    assert window.cards.current_widget()._radius == "none"

    assert not window.cards_autoplay.is_selected()
    QApplication.sendEvent(window.cards, QEnterEvent(QPointF(), QPointF(), QPointF()))
    assert window.cards._play_button.isHidden()
    window.cards_autoplay.set_is_selected(True)
    assert window.cards._play_button.isHidden()
    window.cards_playback.set_is_selected(True)
    assert window.cards._play_button.isVisible()
    assert window.cards._play_button.accessibleName() == "暂停自动播放"
    window.cards._play_button.click()
    assert window.cards._play_button.accessibleName() == "开始自动播放"
    assert not window.cards_autoplay.is_selected() and window.cards._play_button.isVisible()
    window.cards_playback.set_is_selected(False)
    assert window.cards._play_button.isHidden() and not window.cards.is_playing()

    window.show_wheel.click()
    assert window.cards.count() == 18
    assert window.cards.current_index() == 9
    assert window.indicator.selected_key() == "dots"
    marks = window.cards._indicator_surface._marks
    assert marks[0].opacity < 1 and marks[-1].opacity < 1


def test_demo_gallery_loads_once_and_removes_current_photo(qtbot, carousel_demo, monkeypatch):
    """单次异步加载同步追加页和缩略图，点击减号只删除当前图。"""
    window = carousel_demo
    calls = []
    monkeypatch.setattr(window._photo_loader, "load", calls.append)
    window.gallery_counter.set_is_selected(True)
    assert window.gallery._counter.text() == "1 / 4"
    window.add_photo.click()
    window.add_photo.click()
    assert calls == ["https://uapis.cn/api/v1/random/image?category=acg&type=pc"]
    assert not window.add_photo.isEnabled() and window.photo_status.isVisible()
    assert window.gallery.count() == 4

    photo = QPixmap(80, 60)
    photo.fill(Qt.GlobalColor.blue)
    window._photo_loader.loaded.emit(photo)
    until(qtbot, lambda: window.gallery.current_widget().status() == "loaded")
    assert window.gallery.current_index() == 4
    assert window.gallery._counter.text() == "5 / 5"
    assert len(window.thumbnails) == 5
    assert window.photo_title.text() == "随机图片 1"
    assert window.add_photo.isEnabled() and window.photo_status.isHidden()

    window.gallery.set_current_index(1, animate=False)
    removed = window.thumbnails[1]
    window.remove_photo.click()
    assert removed not in window.thumbnails
    assert window.photo_title.text() == "砂岩峡谷"
    qtbot.mouseClick(window.thumbnails[-1], Qt.MouseButton.LeftButton)
    assert window.gallery.current_index() == 3
    assert window.photo_title.text() == "随机图片 1"
    for _ in range(4):
        window.remove_photo.click()
    assert window.gallery.count() == 0 and not window.thumbnails
    assert window.photo_title.text() == "暂无图片"
    assert not window.remove_photo.isEnabled() and window.add_photo.isEnabled()


def test_demo_previews_transition_on_selected_tab(carousel_demo):
    """顶部配置同时应用到两个轮播，预览只推进当前标签页。"""
    window = carousel_demo
    window.gallery_autoplay.set_is_selected(False)
    window.transition.set_selected_key("blur")
    assert window.transition_amount.value() == 14
    window.transition_amount.set_value(22)
    assert window.gallery._transition_options.blur_radius == 22
    window.transition.set_selected_key("scale")
    assert window.transition_amount.value() == 0.95
    window.transition_amount.set_value(0.8)
    assert window.cards._transition_options.scale_factor == 0.8
    window.transition.set_selected_key("blur")
    assert window.transition_amount.value() == 22
    window.transition_duration.set_value(650)
    assert window.gallery._transition == window.cards._transition == "blur"
    assert window.gallery._transition_duration == window.cards._transition_duration == 650
    window.preview_transition.click()
    assert window.gallery.current_index() == 1 and window.cards.current_index() == 0

    window.tabs.set_selected("cards", animate=False)
    window.transition.set_selected_key("custom")
    assert callable(window.cards._transition)
    assert window.transition_amount is None
    assert all(control.isHidden() for control in window._transition_inputs.values())
    window.preview_transition.click()
    assert window.cards.current_index() == 1 and window.gallery.current_index() == 1


def test_demo_rejects_conflicting_navigation_and_restores_selection(carousel_demo):
    """选择垂直中时先处理冲突，拒绝后保留有效配置。"""
    window = carousel_demo
    window.tabs.set_selected("cards", animate=False)
    window.card_controls_position.set_selected_key("vertical_center")
    assert window.card_controls_position.selected_key() == "horizontal_center"
    assert "指示器重叠" in window.card_status.text()

    window.indicator.set_selected_key("none")
    window.card_controls_position.set_selected_key("vertical_center")
    assert window.card_controls_position.selected_key() == "vertical_center"
    window.cards_playback.set_is_selected(True)
    assert not window.cards_playback.is_selected()
    assert "播放按钮重叠" in window.card_status.text()


def test_demo_gallery_can_retry_after_failure_or_timeout(carousel_demo, monkeypatch):
    """失败和超时均提供反馈并保留已有照片。"""
    window = carousel_demo
    calls = []
    monkeypatch.setattr(window._photo_loader, "load", calls.append)
    window.add_photo.click()
    window._photo_loader.failed.emit()
    assert "失败" in window.photo_status.text()
    assert window.add_photo.isEnabled() and window.gallery.count() == 4

    window.add_photo.click()
    window._photo_timeout.timeout.emit()
    assert calls[-1] is None and "超时" in window.photo_status.text()
    assert window.add_photo.isEnabled() and window.gallery.count() == 4
