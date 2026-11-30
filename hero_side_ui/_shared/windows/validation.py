"""校验窗口类组件共用的可选布尔值与尺寸。"""

QWIDGETSIZE_MAX = 16777215


def check_int(name: str, value, *, minimum: int = 1):
    """校验可选尺寸，保留窗口类既有的数字规则。

    Args:
        name: 用于错误提示的参数名。
        value: None 或可转换为整数的数字；不接受 bool。
        minimum: 转换后的整数下限。

    Raises:
        ValueError: 类型无效或小于下限。
    """
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)) or int(value) < minimum:
        raise ValueError(f"{name} must be a number >= {minimum} or None, got {value!r}")


def check_bool(name: str, value):
    """校验允许省略的布尔参数。

    Args:
        name: 用于错误提示的参数名。
        value: None 或 bool。

    Raises:
        ValueError: 参数既不是 None，也不是 bool。
    """
    if value is not None and not isinstance(value, bool):
        raise ValueError(f"{name} must be bool or None, got {value!r}")
