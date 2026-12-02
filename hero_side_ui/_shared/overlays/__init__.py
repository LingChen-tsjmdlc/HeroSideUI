"""浮层家族共享能力：全屏遮罩。"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .backdrop import Backdrop

__all__ = ["Backdrop"]


def __getattr__(name: str):
    """访问遮罩时加载其动画和主题依赖。

    Args:
        name: 请求的包属性。

    Returns:
        公开的遮罩控件。

    Raises:
        AttributeError: 属性不是公开的遮罩控件。
    """
    if name == "Backdrop":
        from .backdrop import Backdrop

        globals()[name] = Backdrop
        return Backdrop
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
