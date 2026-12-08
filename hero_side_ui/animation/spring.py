"""计算静止起步的阻尼弹簧位移。"""

import math


def spring_displacement(time: float, frequency: float, damping_ratio: float) -> float:
    """返回弹簧距离终点的相对位移。

    Args:
        time: 自开始以来的秒数。
        frequency: 自然角频率，即 sqrt(stiffness / mass)。
        damping_ratio: 阻尼比，即 damping / (2 * mass * frequency)。

    Returns:
        初始时为 1，回弹过终点时可能小于 0。
    """
    phase = time * frequency
    if math.isclose(damping_ratio, 1.0):
        return math.exp(-phase) * (1 + phase)
    if damping_ratio < 1:
        rate = math.sqrt(1 - damping_ratio**2)
        angle = phase * rate
        return math.exp(-damping_ratio * phase) * (
            math.cos(angle) + damping_ratio / rate * math.sin(angle)
        )
    rate = math.sqrt(damping_ratio**2 - 1)
    slow = -1 / (damping_ratio + rate)
    fast = -(damping_ratio + rate)
    return (fast * math.exp(slow * phase) - slow * math.exp(fast * phase)) / (fast - slow)
