"""共享滑块的值域映射、步进与数值格式化。"""

import math
from collections.abc import Callable

Value = float | tuple[float, float]


def clamp_value(value: float, minimum: float, maximum: float) -> float:
    """截断超出值域的数值。

    Args:
        value: 要截断的数值。
        minimum: 下限。
        maximum: 上限。

    Returns:
        值域内的数值。
    """
    return max(minimum, min(maximum, value))


def ratio_of(value: float, minimum: float, maximum: float) -> float:
    """将绝对值线性映射到 0 到 1。

    Args:
        value: 要映射的数值。
        minimum: 下限。
        maximum: 上限。

    Returns:
        截断后的相对进度，空值域返回 0。
    """
    if maximum <= minimum:
        return 0.0
    return clamp_value((value - minimum) / (maximum - minimum), 0.0, 1.0)


def value_at_ratio(ratio: float, minimum: float, maximum: float) -> float:
    """从相对进度插值得到绝对值。

    Args:
        ratio: 相对进度，自动截断到 0 到 1。
        minimum: 下限。
        maximum: 上限。

    Returns:
        对应的绝对值。
    """
    return minimum + clamp_value(ratio, 0.0, 1.0) * (maximum - minimum)


def snap_value(value: float, minimum: float, maximum: float, step: float) -> float:
    """从下限开始按步长吸附。

    Args:
        value: 要吸附的数值。
        minimum: 下限。
        maximum: 上限。
        step: 0 或负数时只执行截断。

    Returns:
        对齐步长且位于值域内的数值。
    """
    if step <= 0:
        return clamp_value(value, minimum, maximum)
    snapped = minimum + round((value - minimum) / step) * step
    return clamp_value(round(snapped, 10), minimum, maximum)


def fmt_num(value: float, step: float) -> str:
    """按步长决定数值的小数位数。

    Args:
        value: 要显示的数值。
        step: 滑块步长。

    Returns:
        格式化后的数值文本。
    """
    if step >= 1 and abs(value - round(value)) < 1e-9:
        return str(round(value))
    digits = max(0, -math.floor(math.log10(step))) if step < 1 else 0
    return f"{value:.{digits}f}"


def format_value(
    value: Value, is_range: bool, step: float, formatter: Callable[[Value], str] | None = None
) -> str:
    """用自定义格式或默认精度显示单值和区间。

    Args:
        value: 单值或区间。
        is_range: 是否显示区间。
        step: 默认格式使用的步长。
        formatter: 可选的自定义格式化函数。

    Returns:
        显示文本。自定义函数失败时使用默认格式。
    """
    if formatter is not None:
        try:
            return str(formatter(value))
        except Exception:
            pass
    if is_range:
        lo, hi = value
        return f"{fmt_num(lo, step)} – {fmt_num(hi, step)}"
    return fmt_num(value, step)
