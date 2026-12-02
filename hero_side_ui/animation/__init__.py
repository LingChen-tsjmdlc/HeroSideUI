"""公共动画驱动、语义效果和绘制工具。"""

from importlib import import_module
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .backdrop_fade import BackdropFade
    from .check_draw import CheckDrawAnimation, paint_animated_check
    from .collapse import CollapseAnimation
    from .cursor_slide import start_cursor_slide
    from .fade_scale import FadeScaleAnimation
    from .indeterminate import IndeterminateBarAnimation, SpinAnimation
    from .label_float import LabelFloatAnimation
    from .loop import LoopDriver
    from .padding_squeeze import PaddingSqueezeAnimation
    from .pixmap_scale_proxy import PixmapScaleProxy
    from .press_scale import PressScaleEffect
    from .ripple import RippleOverlay
    from .skeleton_shimmer import SkeletonShimmerAnimation
    from .spinner_loops import PhaseDriver
    from .stripe_flow import StripeFlowAnimation
    from .tween import stop_tween, tween_geometry, tween_property, tween_value
    from .underline_expand import UnderlineBar

__all__ = [
    "BackdropFade",
    "CheckDrawAnimation",
    "CollapseAnimation",
    "FadeScaleAnimation",
    "IndeterminateBarAnimation",
    "LabelFloatAnimation",
    "LoopDriver",
    "PaddingSqueezeAnimation",
    "PhaseDriver",
    "PixmapScaleProxy",
    "PressScaleEffect",
    "RippleOverlay",
    "SkeletonShimmerAnimation",
    "SpinAnimation",
    "StripeFlowAnimation",
    "UnderlineBar",
    "paint_animated_check",
    "start_cursor_slide",
    "stop_tween",
    "tween_geometry",
    "tween_property",
    "tween_value",
]

_MODULES = {
    "BackdropFade": ".backdrop_fade",
    "CheckDrawAnimation": ".check_draw",
    "CollapseAnimation": ".collapse",
    "FadeScaleAnimation": ".fade_scale",
    "IndeterminateBarAnimation": ".indeterminate",
    "LabelFloatAnimation": ".label_float",
    "LoopDriver": ".loop",
    "PaddingSqueezeAnimation": ".padding_squeeze",
    "PhaseDriver": ".spinner_loops",
    "PixmapScaleProxy": ".pixmap_scale_proxy",
    "PressScaleEffect": ".press_scale",
    "RippleOverlay": ".ripple",
    "SkeletonShimmerAnimation": ".skeleton_shimmer",
    "SpinAnimation": ".indeterminate",
    "StripeFlowAnimation": ".stripe_flow",
    "UnderlineBar": ".underline_expand",
    "paint_animated_check": ".check_draw",
    "start_cursor_slide": ".cursor_slide",
    "stop_tween": ".tween",
    "tween_geometry": ".tween",
    "tween_property": ".tween",
    "tween_value": ".tween",
}


def __getattr__(name: str):
    """根据公开名称按需加载动画模块。

    Args:
        name: 请求的导出名称。

    Returns:
        公开动画工具或驱动类。

    Raises:
        AttributeError: 名称没有公开导出。
    """
    module = _MODULES.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module, __name__), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """列出当前模块及惰性公开名称。

    Returns:
        模块属性和公开名称的合并列表。
    """
    return sorted(set(globals()) | set(__all__))
