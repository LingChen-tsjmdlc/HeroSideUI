"""验证统一菜单配置的校验、默认值与参数复用。"""

import inspect

import pytest

from hero_side_ui import ContextMenu
from hero_side_ui._shared.menus.context_menu_config import (
    CONTEXT_MENU_OVERFLOWS,
    CONTEXT_MENU_RADII,
    CONTEXT_MENU_SIZES,
    CONTEXT_MENU_VARIANTS,
    TEXT_MENU_DEFAULTS,
    validate_text_menu_config,
)


@pytest.mark.parametrize(
    "options",
    [
        {"variant": "unknown"},
        {"color": "unknown"},
        {"size": "large"},
        {"radius": "invalid"},
        {"shadow": "xl"},
        {"overflow": "auto"},
        {"min_width": 0},
        {"max_width": -1},
        {"max_height": True},
        {"max_width": 12.5},
        {"close_on_scroll": 1},
        {"disable_animation": "false"},
        {"min_width": 300, "max_width": 200},
        {"items": []},
        {"parent": None},
        [],
        False,
    ],
)
def test_invalid_menu_config_fails_early(options):
    """拒绝未知字段、错误类型与非法宽度关系。

    Args:
        options: 待拒绝的全局配置。
    """
    with pytest.raises(ValueError, match="context_menu_options"):
        validate_text_menu_config(options=options)


def test_menu_config_reports_all_errors():
    """一次报告菜单开关与多个选项的错误。"""
    with pytest.raises(ValueError) as error:
        validate_text_menu_config("enabled", {"variant": "unknown", "max_width": 0, "unknown": 1})
    for field in ("context_menu", "variant", "max_width", "unknown"):
        assert field in str(error.value)


@pytest.mark.parametrize("shadow", [None, "none", "sm", "md", "lg"])
def test_menu_config_allows_shadow_tiers_and_disabling(shadow):
    """外框阴影可选档位，也可以关闭。

    Args:
        shadow: 允许的阴影配置。
    """
    assert validate_text_menu_config(options={"shadow": shadow})["shadow"] == shadow


def test_menu_config_does_not_mutate_input_or_defaults():
    """补齐配置不修改调用方字典或全局默认表。"""
    options = {"size": "sm"}
    config = validate_text_menu_config(options=options)
    assert options == {"size": "sm"}
    assert config["size"] == "sm" and config["variant"] == "solid"
    config["variant"] = "flat"
    assert validate_text_menu_config()["variant"] == "solid"


def test_menu_config_reuses_component_values_and_defaults():
    """全局配置与手动菜单共用枚举，默认参数保持一致。"""
    assert ContextMenu.VALID_VARIANTS is CONTEXT_MENU_VARIANTS
    assert ContextMenu.VALID_SIZES is CONTEXT_MENU_SIZES
    assert ContextMenu.VALID_RADII is CONTEXT_MENU_RADII
    assert ContextMenu.VALID_OVERFLOWS is CONTEXT_MENU_OVERFLOWS
    parameters = inspect.signature(ContextMenu).parameters
    assert dict(TEXT_MENU_DEFAULTS) == {key: parameters[key].default for key in TEXT_MENU_DEFAULTS}
