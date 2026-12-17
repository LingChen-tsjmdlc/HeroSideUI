"""绘制颜色平面并将指针和键盘位置映射到颜色通道。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..._shared.color_selection import _D50, _DELTA, _XYZ_TO_RGB, color_from_channels
from ...themes import HEROUI_COLORS, RADIUS

_AXES = {
    "hsb": (("H", 0, 360, "°"), ("S", 0, 100, "%"), ("B", 0, 100, "%")),
    "lab": (("L*", 0, 100, ""), ("a*", -128, 127, ""), ("b*", -128, 127, "")),
    "rgb": (("R", 0, 255, ""), ("G", 0, 255, ""), ("B", 0, 255, "")),
}


@dataclass(frozen=True)
class PlaneMode:
    """一个颜色模型的两个平面轴和一个滑轨轴。"""

    model: str
    x: int
    y: int
    axis: int
    title: str
    label: str

    @property
    def axes(self) -> tuple:
        return _AXES[self.model]

    def slider_colors(self, values: tuple[float, ...]) -> list[QColor]:
        """从当前平面坐标采样滑轨上的颜色。"""
        _, low, high, _ = self.axes[self.axis]
        count = 13 if self.model == "lab" or self == PLANE_MODES["hsb-h"] else 2
        sample = list(values)
        stops = []
        for index in range(count):
            sample[self.axis] = low + (high - low) * index / (count - 1)
            stops.append(color_from_channels(self.model, sample, 1)[0])
        return stops


PLANE_MODES = {
    "hsb-b": PlaneMode("hsb", 0, 1, 2, "色相与饱和度", "明度"),
    "hsb-h": PlaneMode("hsb", 1, 2, 0, "饱和度与明度", "色相"),
    "hsb-s": PlaneMode("hsb", 0, 2, 1, "色相与明度", "饱和度"),
    "lab-l": PlaneMode("lab", 1, 2, 0, "a* 与 b*", "明度 L*"),
    "lab-a": PlaneMode("lab", 2, 0, 1, "b* 与 L*", "色轴 a*"),
    "lab-b": PlaneMode("lab", 1, 0, 2, "a* 与 L*", "色轴 b*"),
    "rgb-r": PlaneMode("rgb", 2, 1, 0, "蓝与绿", "红 R"),
    "rgb-g": PlaneMode("rgb", 2, 0, 1, "蓝与红", "绿 G"),
    "rgb-b": PlaneMode("rgb", 0, 1, 2, "红与绿", "蓝 B"),
}


@lru_cache(maxsize=12)
def _plane_image(mode: PlaneMode, axis_value: float) -> QImage:
    """采样固定轴对应的平面，同一切片的指示圈移动时复用结果。"""
    width, height = 64, 48
    pixels = bytearray(width * height * 4)
    _, x_min, x_max, _ = mode.axes[mode.x]
    _, y_min, y_max, _ = mode.axes[mode.y]
    values = [0.0] * 3
    values[mode.axis] = axis_value
    xs = [x_min + (x_max - x_min) * x / (width - 1) for x in range(width)]
    ys = [y_max - (y_max - y_min) * y / (height - 1) for y in range(height)]
    if mode.model == "lab":
        return _lab_image(mode, axis_value, xs, ys)
    for y in range(height):
        values[mode.y] = ys[y]
        for x in range(width):
            values[mode.x] = xs[x]
            rgb = (
                (*map(round, values), 255)
                if mode.model == "rgb"
                else color_from_channels(mode.model, values, 1)[0].getRgb()
            )
            offset = (y * width + x) * 4
            pixels[offset : offset + 4] = bytes(rgb)
    return QImage(pixels, width, height, width * 4, QImage.Format.Format_RGBX8888).copy()


def _lab_image(mode: PlaneMode, axis_value: float, xs: list, ys: list) -> QImage:
    """复用固定轴和行列的 D50 XYZ 分量生成原精度 Lab 切片。

    Args:
        mode: Lab 平面轴定义。
        axis_value: 固定通道值。
        xs: 横轴采样值。
        ys: 纵轴采样值。

    Returns:
        保持原始 64 × 48 采样的 sRGB 图像。
    """

    def xyz(value: float, white: float) -> float:
        """换算一个 Lab 逆函数分量。

        Args:
            value: 归一化通道。
            white: D50 白点分量。

        Returns:
            XYZ 分量。
        """
        return white * (value**3 if value > _DELTA else 3 * _DELTA**2 * (value - 4 / 29))

    width, height = len(xs), len(ys)
    channels = [0.0] * 3
    channels[mode.axis] = axis_value
    pixels = bytearray(width * height * 4)
    for row, vertical in enumerate(ys):
        channels[mode.y] = vertical
        for column, horizontal in enumerate(xs):
            channels[mode.x] = horizontal
            y = (channels[0] + 16) / 116
            x = xyz(y + channels[1] / 500, _D50[0])
            z = xyz(y - channels[2] / 200, _D50[2])
            luminance = xyz(y, 1.0)
            offset = (row * width + column) * 4
            for index, (r, g, b) in enumerate(_XYZ_TO_RGB):
                value = max(0.0, min(1.0, r * x + g * luminance + b * z))
                value = 12.92 * value if value <= 0.0031308 else 1.055 * value ** (1 / 2.4) - 0.055
                pixels[offset + index] = (int(value * 65535 + 0.5) + 128) // 257
            pixels[offset + 3] = 255
    return QImage(pixels, width, height, width * 4, QImage.Format.Format_RGBX8888).copy()


class ColorPlane(QWidget):
    """显示两个颜色通道，可通过鼠标或方向键编辑。"""

    moved = Signal(float, float)

    def __init__(self, theme: str, parent: QWidget | None = None):
        super().__init__(parent)
        self._mode = PLANE_MODES["hsb-b"]
        self._values = (0.0, 0.0, 0.0)
        self._theme = theme
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.CrossCursor)

    def sizeHint(self) -> QSize:
        return QSize(360, self.heightForWidth(360))

    def heightForWidth(self, width: int) -> int:
        """按实际分配的宽度计算 3:2 画布高度。"""
        return (2 * width + 1) // 3

    def set_theme(self, theme: str) -> None:
        """同步键盘焦点描边的配色。"""
        self._theme = theme
        self.update()

    def set_channels(self, mode: PlaneMode, values: tuple[float, ...]) -> None:
        """同步通道数值和当前取色方式。"""
        if mode != self._mode or not self.accessibleName():
            self.setAccessibleName(mode.title)
            x, y = mode.axes[mode.x][0], mode.axes[mode.y][0]
            self.setAccessibleDescription(f"左右键调整 {x}，上下键调整 {y}")
        self._mode, self._values = mode, values
        self.update()

    def _ratio(self, axis: int) -> float:
        _, low, high, _ = self._mode.axes[axis]
        return max(0.0, min(1.0, (self._values[axis] - low) / (high - low)))

    def _drawing_rect(self) -> QRectF:
        """在布局分配的区域中等比容纳色域。"""
        bounds = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        width = min(bounds.width(), bounds.height() * 1.5)
        height = width / 1.5
        center = bounds.center()
        return QRectF(center.x() - width / 2, center.y() - height / 2, width, height)

    def _picker_rect(self) -> QRectF:
        return self._drawing_rect().adjusted(6.5, 6.5, -6.5, -6.5)

    def paintEvent(self, event):
        rect = self._drawing_rect()
        clip = QPainterPath()
        radius = int(RADIUS["md"].removesuffix("px"))
        clip.addRoundedRect(rect, radius, radius)
        mode = self._mode
        area = self._picker_rect()
        center = QPointF(
            area.left() + self._ratio(mode.x) * area.width(),
            area.bottom() - self._ratio(mode.y) * area.height(),
        )
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            if mode == PLANE_MODES["hsb-b"]:
                rainbow = QLinearGradient(rect.topLeft(), rect.topRight())
                for index in range(7):
                    rainbow.setColorAt(index / 6, QColor.fromHsvF((index % 6) / 6, 1, 1))
                fade = QLinearGradient(rect.topLeft(), rect.bottomLeft())
                fade.setColorAt(0, QColor(255, 255, 255, 0))
                fade.setColorAt(1, QColor(255, 255, 255))
                painter.fillPath(clip, rainbow)
                painter.fillPath(clip, fade)
            else:
                image = _plane_image(mode, round(self._values[mode.axis], 2))
                painter.save()
                painter.setClipPath(clip)
                painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                painter.drawImage(rect, image)
                painter.restore()
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for color, width in (("black", 3), ("white", 1.5)):
                painter.setPen(QPen(QColor(color), width))
                painter.drawEllipse(center, 5.5, 5.5)
            if self.hasFocus():
                focus = HEROUI_COLORS["default"][400 if self._theme == "dark" else 500]
                painter.setPen(QPen(QColor(focus), 1))
                painter.drawPath(clip)

    def _select_point(self, point: QPointF) -> None:
        area = self._picker_rect()
        values = []
        for axis, ratio in (
            (self._mode.x, (point.x() - area.left()) / max(1, area.width())),
            (self._mode.y, (area.bottom() - point.y()) / max(1, area.height())),
        ):
            _, low, high, unit = self._mode.axes[axis]
            fraction = min(359.99 / 360 if unit == "°" else 1, max(0, ratio))
            values.append(low + fraction * (high - low))
        self.moved.emit(*values)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._drawing_rect().contains(
            event.position()
        ):
            self._select_point(event.position())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._select_point(event.position())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def keyPressEvent(self, event):
        vectors = {
            Qt.Key.Key_Left: (-1, 0),
            Qt.Key.Key_Right: (1, 0),
            Qt.Key.Key_Up: (0, 1),
            Qt.Key.Key_Down: (0, -1),
        }
        if event.key() not in vectors:
            super().keyPressEvent(event)
            return
        step = 5 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1
        values = []
        for axis, direction in zip((self._mode.x, self._mode.y), vectors[event.key()], strict=True):
            _, low, high, unit = self._mode.axes[axis]
            value = self._values[axis] + direction * step
            values.append(value % 360 if unit == "°" else min(high, max(low, value)))
        self.moved.emit(*values)
        event.accept()
