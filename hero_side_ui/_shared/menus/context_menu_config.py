"""共享右键菜单选项，校验统一文本菜单的全局配置。"""

from types import MappingProxyType

from ...themes import HEROUI_COLORS, SHADOW_TIERS

CONTEXT_MENU_VARIANTS = ("solid", "bordered", "flat", "faded", "light")
CONTEXT_MENU_SIZES = ("sm", "md", "lg")
CONTEXT_MENU_RADII = ("none", "sm", "md", "lg", "full")
CONTEXT_MENU_OVERFLOWS = ("scroll", "truncate")

TEXT_MENU_DEFAULTS = MappingProxyType(
    {
        "variant": "solid",
        "color": "default",
        "size": "md",
        "radius": "md",
        "shadow": "md",
        "min_width": None,
        "max_width": None,
        "max_height": None,
        "overflow": "scroll",
        "close_on_scroll": True,
        "disable_animation": False,
    }
)


def validate_text_menu_config(enabled=True, options=None) -> dict:
    """先校验全部菜单选项，再补齐未配置的默认值。

    Args:
        enabled: 是否自动接管文本菜单，必须为 bool。
        options: 菜单外观与滚动行为字典；None 表示使用默认值。

    Returns:
        与 ContextMenu 构造参数一致的独立字典。

    Raises:
        ValueError: 存在未知字段、错误类型或非法取值。
    """
    errors = []
    if not isinstance(enabled, bool):
        errors.append("context_menu：必须是 bool")
    if options is None:
        options = {}
    if not isinstance(options, dict):
        errors.append("context_menu_options：必须是字典或 None")
        options = {}
    unknown = options.keys() - TEXT_MENU_DEFAULTS.keys()
    if unknown:
        errors.append(f"context_menu_options：未知选项 {sorted(unknown, key=repr)!r}")
    enums = {
        "variant": CONTEXT_MENU_VARIANTS,
        "color": tuple(HEROUI_COLORS),
        "size": CONTEXT_MENU_SIZES,
        "radius": CONTEXT_MENU_RADII,
        "shadow": (None, "none", *SHADOW_TIERS),
        "overflow": CONTEXT_MENU_OVERFLOWS,
    }
    for name, choices in enums.items():
        if name in options and options[name] not in choices:
            errors.append(f"context_menu_options.{name}：只能是 {choices!r}")
    for name in ("close_on_scroll", "disable_animation"):
        if name in options and not isinstance(options[name], bool):
            errors.append(f"context_menu_options.{name}：必须是 bool")
    for name in ("min_width", "max_width", "max_height"):
        value = options.get(name)
        if value is not None and (type(value) is not int or value <= 0):
            errors.append(f"context_menu_options.{name}：必须是正整数 px 或 None")
    minimum, maximum = options.get("min_width"), options.get("max_width")
    if type(minimum) is int and type(maximum) is int and minimum > maximum:
        errors.append("context_menu_options：min_width 不能大于 max_width")
    if errors:
        raise ValueError("\n".join(errors))
    return {**TEXT_MENU_DEFAULTS, **options}
