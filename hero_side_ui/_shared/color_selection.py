"""颜色组件共用的颜色格式与数值换算。"""

from __future__ import annotations

import re
from collections.abc import Sequence

from PySide6.QtGui import QColor

HEX_FORMATS = ("rgb", "rgba", "argb")
HEX_FORMAT_ALIASES = {"rrggbb": "rgb", "rrggbbaa": "rgba", "aarrggbb": "argb"}
COLOR_MODELS = ("hsb", "hsl", "lab", "cmyk")
_HEX_PATTERN = re.compile(r"#?([0-9a-fA-F]{6}|[0-9a-fA-F]{8})")


def parse_hex(text: str, format: str = "rgb", alpha: int = 255) -> QColor:
    """按明确的通道顺序解析 HEX。

    Args:
        text: 待解析的六位或八位 HEX。
        format: rgb、rgba 或 argb，rgb 只接受六位。
        alpha: 六位输入沿用的 Alpha，范围为 0 到 255。

    Returns:
        解析成功的颜色，或无效的 QColor。
    """
    match = _HEX_PATTERN.fullmatch(text.strip())
    if match is None:
        return QColor()
    digits = match[1]
    if len(digits) == 8:
        if format == "rgba":
            digits, alpha = digits[:6], int(digits[6:], 16)
        elif format == "argb":
            digits, alpha = digits[2:], int(digits[:2], 16)
        else:
            return QColor()
    color = QColor("#" + digits)
    color.setAlpha(alpha)
    return color


def hex_text(color: QColor, format: str = "rgb") -> str:
    """把颜色表示为选定通道顺序的 HEX。"""
    rgb = color.name().upper()
    if format == "argb":
        return color.name(QColor.NameFormat.HexArgb).upper()
    if format == "rgba":
        return f"{rgb}{color.alpha():02X}"
    return rgb


def normalize_color(
    value: QColor | str, show_alpha: bool = True, *, hex_format: str = "argb"
) -> QColor:
    """复制并验证公开 API 收到的颜色值。

    Args:
        value: QColor、ColorValue 或以指定格式解析的 HEX。
        show_alpha: 是否保留透明度。
        hex_format: HEX 字符串的通道顺序，rgb、rgba 或 argb。

    Returns:
        归一化后的 RGB 颜色。

    Raises:
        ValueError: 输入不是有效颜色。
    """
    if isinstance(value, ColorValue):
        color = value.to_qcolor()
    else:
        color = QColor(value) if isinstance(value, QColor) else parse_hex(value, hex_format)
    if not color.isValid():
        raise ValueError(f"无效的颜色值：{value!r}")
    color = color.toRgb()
    if not show_alpha:
        color.setAlpha(255)
    return color


# sRGB 与 D50 XYZ 的 Bradford 色适应矩阵，系数参照 CSS Color 4。
_RGB_TO_XYZ = (
    (0.436065743, 0.385151469, 0.143078454),
    (0.222493192, 0.716887054, 0.060619791),
    (0.013923904, 0.097081286, 0.714099358),
)
_XYZ_TO_RGB = (
    (3.134135957, -1.617386332, -0.490661946),
    (-0.978795503, 1.916254567, 0.033442731),
    (0.071955380, -0.228976826, 1.405386058),
)
_D50 = (0.3457 / 0.3585, 1.0, (1 - 0.3457 - 0.3585) / 0.3585)
_DELTA = 6 / 29


def _multiply(matrix: Sequence[Sequence[float]], vector: Sequence[float]) -> tuple[float, ...]:
    return tuple(sum(a * b for a, b in zip(row, vector, strict=True)) for row in matrix)


def _linear(value: float) -> float:
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def _gamma(value: float) -> float:
    return 12.92 * value if value <= 0.0031308 else 1.055 * value ** (1 / 2.4) - 0.055


def color_channels(color: QColor, model: str, hue: float) -> tuple[float, ...]:
    """读取专业模式的通道数值，沿用无彩色的编辑色相。"""
    if model == "hsb":
        return hue * 360, color.hsvSaturationF() * 100, color.valueF() * 100
    if model == "hsl":
        return hue * 360, color.hslSaturationF() * 100, color.lightnessF() * 100
    rgb = color.getRgbF()[:3]
    if model == "cmyk":
        peak = max(rgb)
        if peak == 0:
            return 0, 0, 0, 100
        return (*(100 * (1 - channel / peak) for channel in rgb), (1 - peak) * 100)
    xyz = _multiply(_RGB_TO_XYZ, tuple(map(_linear, rgb)))
    ratios = (value / white for value, white in zip(xyz, _D50, strict=True))
    x, y, z = (
        value ** (1 / 3) if value > _DELTA**3 else value / (3 * _DELTA**2) + 4 / 29
        for value in ratios
    )
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def color_from_channels(model: str, values: Sequence[float], alpha: float) -> tuple[QColor, bool]:
    """把专业通道转成 sRGB，并报告 Lab 输入是否超出色域。

    Args:
        model: rgb、hsb、hsl、lab 或 cmyk。
        values: 对应模型的通道，色相用度数，百分量用 0 到 100。
        alpha: 0 到 1 的透明度通道。

    Returns:
        显示颜色与是否发生通道裁切。CMYK 使用近似油墨模型。
    """
    if model == "rgb":
        return QColor(*(round(value) for value in values), round(alpha * 255)), False
    if model in ("hsb", "hsl"):
        h, s, light = values
        factory = QColor.fromHsvF if model == "hsb" else QColor.fromHslF
        return factory(h % 360 / 360, s / 100, light / 100, alpha).toRgb(), False
    if model == "cmyk":
        c, m, y, k = (value / 100 for value in values)
        return QColor.fromRgbF(
            (1 - c) * (1 - k), (1 - m) * (1 - k), (1 - y) * (1 - k), alpha
        ), False
    light, a, b = values
    y = (light + 16) / 116
    xyz = tuple(
        white * (value**3 if value > _DELTA else 3 * _DELTA**2 * (value - 4 / 29))
        for value, white in zip((y + a / 500, y, y - b / 200), _D50, strict=True)
    )
    linear = _multiply(_XYZ_TO_RGB, xyz)
    clipped = any(value < -1e-6 or value > 1 + 1e-6 for value in linear)
    rgb = (_gamma(max(0.0, min(1.0, value))) for value in linear)
    return QColor.fromRgbF(*rgb, alpha), clipped


class ColorValue(str):
    """颜色信号的返回值，可直接用作大写的 #AARRGGBB 字符串。"""

    __slots__ = ("_color",)

    def __new__(cls, value: QColor | str) -> ColorValue:
        """从颜色或 HEX 创建信号可传递的颜色值。

        Args:
            value: QColor、ColorValue、#RRGGBB 或 #AARRGGBB 字符串。

        Returns:
            保留原始颜色精度的 ColorValue。
        """
        color = normalize_color(value)
        result = super().__new__(cls, hex_text(color, "argb"))
        result._color = color
        return result

    def get_HEX(self, format: str = "argb") -> str:
        """返回指定通道顺序的大写 HEX 字符串。

        Args:
            format: argb、rgba 或 rgb，也可写为 AARRGGBB、RRGGBBAA 或 RRGGBB。

        Returns:
            带井号前缀的颜色文本。

        Raises:
            ValueError: HEX 格式无效。
        """
        key = format.lower().removeprefix("#")
        key = HEX_FORMAT_ALIASES.get(key, key)
        if key not in HEX_FORMATS:
            raise ValueError(f"不支持的 HEX 格式：{format!r}")
        return hex_text(self._color, key)

    def get_RGB(self) -> tuple[int, int, int]:
        """返回 0 到 255 的红、绿、蓝通道。"""
        return self._color.getRgb()[:3]

    def get_RGBA(self) -> tuple[int, int, int, int]:
        """返回 0 到 255 的红、绿、蓝、不透明度通道。"""
        return self._color.getRgb()

    def get_alpha(self) -> int:
        """返回 0 到 255 的 Alpha，0 为全透明，255 为完全不透明。"""
        return self._color.alpha()

    def get_HSL(self) -> tuple[float, float, float]:
        """返回色相角度、饱和度百分比和亮度百分比。"""
        h, s, lightness = color_channels(self._color, "hsl", max(0.0, self._color.hslHueF()))
        return h, s, lightness

    def get_HSB(self) -> tuple[float, float, float]:
        """返回色相角度、饱和度百分比和明度百分比。"""
        h, s, brightness = color_channels(self._color, "hsb", max(0.0, self._color.hsvHueF()))
        return h, s, brightness

    def get_CMYK(self) -> tuple[float, float, float, float]:
        """返回由 RGB 近似换算的青、品红、黄、黑百分比。"""
        c, m, y, k = color_channels(self._color, "cmyk", 0.0)
        return c, m, y, k

    def get_LAB(self) -> tuple[float, float, float]:
        """返回由 RGB 换算的 D50 Lab 通道。"""
        lightness, a, b = color_channels(self._color, "lab", 0.0)
        return lightness, a, b

    def to_qcolor(self) -> QColor:
        """返回保留完整精度的 QColor 副本。"""
        return QColor(self._color)
