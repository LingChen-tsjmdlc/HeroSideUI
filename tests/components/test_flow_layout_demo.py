"""验证卡片、标签和图片图库的 FlowLayout 交互。"""

import runpy
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QImage, QPixmap

from hero_side_ui import HeroSideUIProvider, Image, ThemeProvider
from hero_side_ui._shared.images.loader import ImageLoader, _UrlRequestQueue
from tests._waits import flush, until


def _photo(width, height, color="#006FEE"):
    """生成指定比例的内存测试图。"""
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor(color))
    return image


@pytest.fixture
def build_demo(qapp, qtbot):
    """提供带独立主题初始化和窗口清理的示例工厂。"""
    path = Path(__file__).resolve().parents[2] / "examples" / "flow_layout" / "demo.py"
    demo_class = runpy.run_path(str(path), run_name="flow_layout_demo")["FlowLayoutDemo"]
    windows = []

    def build(**options):
        window = demo_class(**options)
        windows.append(window)
        qtbot.addWidget(window)
        window.show()
        flush(qtbot)
        return window

    HeroSideUIProvider.setup(qapp, theme="light", filter_libpng_warnings=False)
    try:
        yield build
    finally:
        for window in windows:
            window.close()
        HeroSideUIProvider.teardown()


@pytest.fixture
def flow_demo(build_demo):
    """让排版测试使用已知比例的图源。"""
    return build_demo(image_sources=(_photo(60, 120), _photo(120, 40), *(_photo(48, 32),) * 8))


def test_demo_reflows_cards_and_edits_tags(qtbot, flow_demo):
    """验证模式切换、分割缩放和标签的增删显隐。"""
    window = flow_demo
    cards = tuple(window.cards)
    assert window.mode.selected_key() == "uniform"
    assert len({card.x() for card in cards}) >= 3
    assert len({card.height() for card in cards}) == 1

    window.mode.set_selected_keys(["adaptive"])
    window.workspace.setSizes([610, 400])
    until(qtbot, lambda: len({card.x() for card in cards}) == 2)
    until(qtbot, lambda: window.preview.verticalScrollBar().maximum() > 0)

    adaptive = [card.geometry() for card in cards]
    window.mode.set_selected_keys(["waterfall"])
    until(qtbot, lambda: cards[2].x() == cards[1].x())
    assert cards[2].y() < adaptive[2].top()
    assert tuple(window.gallery.itemAt(index).widget() for index in range(len(cards))) == cards

    window.mode.set_selected_keys(["flow"])
    until(qtbot, lambda: cards[2].geometry() != adaptive[2])
    window.mode.set_selected_keys(["adaptive"])
    until(qtbot, lambda: cards[2].x() == cards[0].x())
    window.maximum.set_selected_keys(["220"])
    until(qtbot, lambda: max(card.width() for card in cards) <= 220)
    window.mode.set_selected_keys(["uniform"])
    until(qtbot, lambda: len({card.height() for card in cards}) == 1)
    ThemeProvider.instance().set_mode("dark")
    flush(qtbot)
    assert len({card.height() for card in cards}) == 1

    window.rtl.click()
    until(qtbot, lambda: cards[0].x() > cards[1].x())
    assert window.gallery.parentWidget().layoutDirection() == Qt.LayoutDirection.RightToLeft

    count = window.tags.count()
    window.add_tag.click()
    assert window.tags.count() == count + 1
    tag = window.tags.itemAt(0).widget()
    until(qtbot, tag.isVisible)
    tag._close_btn.click()
    assert tag.isHidden()
    window.restore_tags.click()
    until(qtbot, tag.isVisible)
    window.remove_tag.click()
    assert window.tags.count() == count


def test_demo_images_keep_original_aspect_ratios_and_expose_grid_fit(qtbot, flow_demo):
    """验证瀑布流按原图比例落位，其他模式允许切换适配方式。"""
    window = flow_demo
    images = window.images
    assert len(images) == 10
    assert all(isinstance(image, Image) for image in images)
    assert all(image._image_status == "loaded" for image in images)

    window.previews.set_selected("images", animate=False)
    until(qtbot, window.image_preview.isVisible)
    until(qtbot, lambda: len({image.height() for image in images}) == 1)
    window.mode.set_selected_keys(["adaptive"])
    window.workspace.setSizes([610, 400])
    until(qtbot, lambda: len({image.x() for image in images}) == 2)
    assert window.image_fit.isVisible()
    assert all(image._object_fit == "contain" for image in images)
    window.image_fit.set_selected_keys(["cover"])
    assert all(image._object_fit == "cover" for image in images)
    assert all(image.height() == image.heightForWidth(image.width()) for image in images)
    adaptive_y = images[2].y()

    window.mode.set_selected_keys(["waterfall"])
    until(qtbot, lambda: images[2].y() < adaptive_y)
    assert images[2].x() == images[1].x()
    assert not window.image_fit.isVisible()
    assert window.image_fit_hint.isVisible()
    assert all(image._object_fit == "contain" for image in images)
    for image, ratio in zip(images, (2, 1 / 3, *((2 / 3,) * 8)), strict=True):
        assert image.height() == round(image.width() * ratio)

    window.mode.set_selected_keys(["uniform"])
    until(qtbot, lambda: len({image.height() for image in images}) == 1)
    assert window.image_fit.isVisible()
    assert all(image._object_fit == "cover" for image in images)
    assert images[0].y() == images[1].y()
    assert images[2].y() == images[3].y() > images[1].y()
    assert images[0].height() == max(image.heightForWidth(image.width()) for image in images)
    for fit in ("fill", "scale-down", "none", "contain"):
        window.image_fit.set_selected_keys([fit])
        assert all(image._object_fit == fit for image in images)


def test_demo_waterfall_keeps_last_image_visible_after_narrowing(qtbot, flow_demo):
    """缩成一列后仍能滚动到最后一张图的下沿。"""
    window = flow_demo
    window.previews.set_selected("images", animate=False)
    window.mode.set_selected_keys(["waterfall"])
    window.workspace.setSizes([610, 400])
    until(qtbot, lambda: len({image.x() for image in window.images}) == 2)

    scroll = window.image_preview
    bar = scroll.verticalScrollBar()
    bar.setValue(bar.maximum() // 2)
    window.workspace.setSizes([730, 280])
    until(qtbot, lambda: len({image.x() for image in window.images}) == 1)
    flush(qtbot)
    host = window.image_gallery.parentWidget()
    assert host.height() >= window.image_gallery.heightForWidth(host.width())
    assert all(host.rect().contains(image.geometry()) for image in window.images)
    assert bar.maximum() > 0

    bar.setValue(bar.maximum())
    flush(qtbot)
    last = window.images[-1]
    bottom = last.mapTo(scroll.viewport(), QPoint(last.width() // 2, last.height() - 1))
    assert scroll.viewport().rect().contains(bottom)


def test_demo_uapi_loads_on_demand_and_requeues_duplicates(qtbot, build_demo, monkeypatch):
    """验证请求节流、重复图拒绝和失败重试均走 Image 的加载入口。"""
    queue = _UrlRequestQueue()
    monkeypatch.setattr(_UrlRequestQueue, "_instance", queue)
    requests = []
    monkeypatch.setattr(
        ImageLoader, "_do_load_url", lambda loader, url: requests.append((loader, url))
    )

    def next_loader():
        queue._on_tick()
        assert 1000 <= queue._timer.interval() <= 1500
        queue._timer.stop()
        return requests[-1][0]

    window = build_demo()
    assert not requests
    window.previews.set_selected("images", animate=False)
    assert len(requests) == 1
    assert queue._timer.isActive()
    assert 1000 <= queue._timer.interval() <= 1500
    queue._timer.stop()

    first = QPixmap.fromImage(_photo(60, 40))
    requests[0][0].loaded.emit(first)
    duplicate = next_loader()
    duplicate.loaded.emit(first)
    assert duplicate.parent()._loaded_pixmap is None
    failed = next_loader()
    failed.failed.emit()
    flush(qtbot)

    for _ in range(7):
        next_loader()
    assert len(requests) == 10
    assert sum(url.endswith("bing-daily") for _, url in requests) == 1

    assert next_loader() is duplicate
    duplicate.loaded.emit(first)
    assert next_loader() is failed
    failed.loaded.emit(QPixmap.fromImage(_photo(60, 40, "#17C964")))
    assert failed.parent()._image_status == "loaded"
    flush(qtbot)

    assert next_loader() is duplicate
    duplicate.loaded.emit(first)
    assert duplicate.parent()._image_status == "failed"
    assert duplicate.parent()._loaded_pixmap is None
    assert not queue._queue
