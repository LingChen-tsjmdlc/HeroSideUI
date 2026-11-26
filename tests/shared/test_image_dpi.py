"""高 DPI 图像必须保留逻辑尺寸、完整像素内容和模糊前后的坐标关系。"""

import pytest
from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

from hero_side_ui import Image
from hero_side_ui._shared.overlays.backdrop import Backdrop
from hero_side_ui.components.image._blurred import BlurredImage, _apply_alpha
from hero_side_ui.components.image._rounded_image import _RoundedImage

DPRS = [1, 1.25, 1.5, 1.75, 2, 2.5]


def _source(dpr: float, width: float = 80, height: float = 40) -> QPixmap:
    """创建逻辑尺寸固定、物理分辨率随 DPR 增长的图源。"""
    pixmap = QPixmap(round(width * dpr), round(height * dpr))
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(QColor(20, 80, 200))
    return pixmap


@pytest.mark.parametrize("dpr", DPRS)
def test_image_automatic_size_uses_logical_dimensions(qtbot, dpr):
    image = Image(src=_source(dpr), shadow="none", disable_animation=True)
    qtbot.addWidget(image)
    qtbot.waitUntil(lambda: image._image_status == "loaded")
    assert image.size() == QSize(80, 40)


@pytest.mark.parametrize("fit", ["none", "scale-down"])
@pytest.mark.parametrize("dpr", DPRS)
def test_unscaled_image_fits_do_not_enlarge_high_density_sources(qtbot, fit, dpr):
    layer = _RoundedImage()
    qtbot.addWidget(layer)
    layer.resize(160, 100)
    layer.set_radius("none")
    layer.set_object_fit(fit)
    layer.set_source_pixmap(_source(dpr))
    layer.fadeOpacity = 1.0
    canvas = QImage(160, 100, QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.GlobalColor.transparent)
    layer.render(canvas)
    # QWidget.render 可能先填充平台窗口底色；这里只测量蓝色图源的实际边界。
    blue = QColor(20, 80, 200)
    assert canvas.pixelColor(35, 50) != blue
    assert canvas.pixelColor(45, 50) == blue
    assert canvas.pixelColor(125, 50) != blue


def test_fractional_logical_source_keeps_its_aspect_ratio_when_contained(qtbot):
    """原图逻辑尺寸带小数时，不能先取整再计算 contain 的宽高比。"""
    source = _source(2, width=1.5, height=1)
    layer = _RoundedImage()
    qtbot.addWidget(layer)
    layer.resize(120, 100)
    layer.set_radius("none")
    layer.set_object_fit("contain")
    layer.set_source_pixmap(source)
    layer.fadeOpacity = 1.0
    canvas = QImage(120, 100, QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.GlobalColor.transparent)
    layer.render(canvas)
    # 3:2 的原图应该绘制为 120×80，竖向留白各 10。
    assert canvas.pixelColor(60, 5) != QColor(20, 80, 200)
    assert canvas.pixelColor(60, 15) == QColor(20, 80, 200)


@pytest.mark.parametrize("dpr", DPRS)
def test_alpha_processing_preserves_density_and_all_four_corners(qapp, dpr):
    source = _source(dpr)
    processed = _apply_alpha(source, 0.3)
    assert processed.size() == source.size()
    assert processed.devicePixelRatioF() == pytest.approx(dpr)
    image = processed.toImage()
    for x, y in [
        (3, 3),
        (image.width() - 4, 3),
        (3, image.height() - 4),
        (image.width() - 4, image.height() - 4),
    ]:
        color = image.pixelColor(x, y)
        assert color.alpha() == pytest.approx(76, abs=2)
        assert color.blue() > 180


@pytest.mark.parametrize("dpr", DPRS)
def test_backdrop_gaussian_blur_preserves_density_and_image_position(qapp, dpr):
    source = _source(dpr, 200, 80)
    source.fill(QColor("black"))
    painter = QPainter(source)
    painter.fillRect(QRect(40, 0, 10, 80), QColor("white"))
    painter.end()
    blurred = Backdrop._apply_gaussian_blur(source)
    assert blurred.size() == source.size()
    assert blurred.devicePixelRatioF() == pytest.approx(dpr)
    image = blurred.toImage()
    weights = [image.pixelColor(x, image.height() // 2).red() for x in range(image.width())]
    assert sum(weights) > 0
    center = sum((x + 0.5) * weight for x, weight in enumerate(weights)) / sum(weights) / dpr
    assert center == pytest.approx(45, abs=1.5)


@pytest.mark.parametrize("quality", ["gaussian", 2, 3, 4])
def test_backdrop_blur_strength_is_consistent_in_logical_pixels(qapp, quality):
    spreads = []
    for dpr in DPRS:
        source = _source(dpr, 300, 100)
        source.fill(QColor("black"))
        painter = QPainter(source)
        painter.fillRect(QRect(140, 0, 20, 100), QColor("white"))
        painter.end()
        if quality == "gaussian":
            blurred = Backdrop._apply_gaussian_blur(source)
        else:
            blurred = Backdrop._apply_pyramid_box_blur(
                source, source.width(), source.height(), quality
            )
        image = blurred.toImage()
        weights = [image.pixelColor(x, image.height() // 2).red() for x in range(image.width())]
        total = sum(weights)
        assert total > 0
        center = sum((x + 0.5) * weight for x, weight in enumerate(weights)) / total
        variance = (
            sum(((x + 0.5 - center) / dpr) ** 2 * weight for x, weight in enumerate(weights))
            / total
        )
        spreads.append(variance**0.5)
    for spread in spreads[1:]:
        assert spread == pytest.approx(spreads[0], rel=0.15), (quality, spreads)


def test_blurred_image_updates_radius_when_moving_between_dpi_screens(qtbot):
    class MovingImage(BlurredImage):
        """以可控的设备比模拟跨屏，避免操作真实显示器。"""

        def devicePixelRatioF(self):
            return getattr(self, "test_dpr", 1.0)

    layer = MovingImage()
    qtbot.addWidget(layer)
    layer.set_blur_amount(1.7)
    layer.test_dpr = 2.0
    QApplication.sendEvent(layer, QEvent(QEvent.Type.DevicePixelRatioChange))
    assert layer._blur.blurRadius() == pytest.approx(34)
