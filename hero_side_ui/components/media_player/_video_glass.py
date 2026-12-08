"""对视频底部采样并复用当前帧的局部模糊。"""

from collections.abc import Callable
from math import ceil

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap

from ..._shared.overlays.blur import gaussian_blur

_SAMPLE_WIDTH_LIMIT = 768


class VideoGlass:
    """保存模糊条带，浮层淡变时只重做合成。"""

    def __init__(self):
        """初始化尚未采样的条带。"""
        self._height = 0
        self._radius = 0.0
        self._opacity = 0.0
        self._bounds = QRect()
        self._tile = QPixmap()
        self._dirty = True

    def configure(self, height: int, radius: float, opacity: float) -> int:
        """更新条带的形状和合成透明度。

        Args:
            height: 浮层覆盖的逻辑像素数。
            radius: 逻辑像素中的模糊半径。
            opacity: 浮层淡变进度，范围 0 到 1。

        Returns:
            需要重绘的底部高度。模糊不可见且无需恢复原画面时为 0。
        """
        if (height, radius, opacity) == (self._height, self._radius, self._opacity):
            return 0
        previous = self._height if self._radius > 0 and self._opacity > 0 else 0
        if (height, radius) != (self._height, self._radius):
            self._dirty = True
        self._height, self._radius, self._opacity = height, radius, opacity
        return max(previous, height if radius > 0 and opacity > 0 else 0)

    def invalidate(self):
        """标记视频帧或封面变更，下次绘制时重新取样。"""
        self._dirty = True

    def paint(self, painter: QPainter, picture: QRect, draw_source: Callable[[QPainter], None]):
        """将带有渐变遮罩的条带叠加到已绘制的视频上。

        Args:
            painter: 视频表面的绘图上下文。
            picture: 当前实际画面范围，不含留边。
            draw_source: 使用相同坐标重新绘制当前帧或封面的函数。
        """
        if self._radius <= 0 or self._opacity <= 0 or self._height <= 0 or picture.isEmpty():
            return
        if self._dirty or picture != self._bounds:
            self._make_tile(picture, draw_source)
        if not self._tile.isNull():
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.setOpacity(self._opacity)
            painter.drawPixmap(QRectF(self._sample), self._tile, QRectF(self._tile.rect()))
            painter.restore()

    def _make_tile(self, picture: QRect, draw_source: Callable[[QPainter], None]):
        """为当前画面生成降采样条带及其非线性遮罩。

        Args:
            picture: 当前画面范围。
            draw_source: 从当前画面取样的绘制函数。
        """
        self._bounds = QRect(picture)
        self._dirty = False
        bottom = picture.bottom() + 1
        top = max(picture.top(), bottom - self._height)
        sample_top = max(picture.top(), top - ceil(2 * self._radius))
        self._sample = QRect(picture.left(), sample_top, picture.width(), bottom - sample_top)
        scale = min(0.5, _SAMPLE_WIDTH_LIMIT / picture.width())
        width = max(1, ceil(self._sample.width() * scale))
        height = max(1, ceil(self._sample.height() * scale))
        source = QPixmap(width, height)
        source.fill(Qt.GlobalColor.transparent)
        with QPainter(source) as capture:
            capture.scale(width / self._sample.width(), height / self._sample.height())
            capture.translate(-self._sample.left(), -self._sample.top())
            draw_source(capture)

        tile = gaussian_blur(source, self._radius * scale)
        mask = QLinearGradient(0, (top - sample_top) * height / self._sample.height(), 0, height)
        # 模糊在条带上沿从零开始，底部平缓达到完整强度。
        for index in range(9):
            stop = index / 8
            alpha = round(255 * stop**2 * (3 - 2 * stop))
            mask.setColorAt(stop, QColor(0, 0, 0, alpha))
        with QPainter(tile) as compositing:
            compositing.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
            compositing.fillRect(tile.rect(), mask)
        self._tile = tile
