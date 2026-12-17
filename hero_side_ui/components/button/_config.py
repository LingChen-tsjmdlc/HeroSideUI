"""解析按钮自身配置与按钮组默认值。"""

import weakref

from PySide6.QtWidgets import QPushButton

from ...animation import RippleOverlay
from ...core import ThemeProvider


class _Unset:
    """标识调用方未显式提供的配置。"""

    def __repr__(self):
        """返回便于查看构造签名的标记。"""
        return "UNSET"


UNSET = _Unset()
DEFAULTS = {
    "color": "primary",
    "variant": "solid",
    "size": "md",
    "radius": None,
    "is_disabled": False,
    "full_width": False,
    "icon_only": False,
    "disable_ripple": False,
    "disable_animation": False,
    "theme": "auto",
}
BOOLEAN_OPTIONS = {"is_disabled", "full_width", "icon_only", "disable_ripple", "disable_animation"}


class ButtonConfigMixin:
    """合并可恢复的组级配置并同步按钮状态。"""

    def _init_options(self, options):
        """登记自身配置并准备组级状态。

        Args:
            options: 构造时传入的配置，未提供的值为 UNSET。
        """
        self._local_options = {key: value for key, value in options.items() if value is not UNSET}
        self._group_defaults = {}
        self._group_ref = None
        self._group_position = "only"
        self._group_rtl = False
        self._effective_options = DEFAULTS | self._local_options
        self._options_ready = False
        self._applying_options = False
        self._geometry_change = False
        self._shadow_layer = None
        self._focus_visible = False
        for key, value in self._effective_options.items():
            setattr(self, "_theme_mode" if key == "theme" else f"_{key}", value)

    def group(self):
        """读取当前按钮组。

        Returns:
            ButtonGroup | None: 当前按钮组；独立使用时为 None。
        """
        return self._group_ref() if self._group_ref is not None else None

    def effective_options(self) -> dict:
        """读取合并后的按钮配置副本。

        Returns:
            dict: 包含组级继承与自身覆盖的配置。
        """
        return dict(self._effective_options)

    def set_group_context(self, group, defaults):
        """接入按钮组提供的默认配置。

        Args:
            group: 持有按钮的 ButtonGroup；调用方负责布局与所有权。
            defaults: 组级默认配置字典。
        """
        if self.group() is group and self._group_defaults == defaults:
            return
        self._group_ref = weakref.ref(group)
        self._group_defaults = dict(defaults)
        self._apply_options()

    def clear_group_context(self):
        """解除组级配置并恢复独立按钮的实际状态。"""
        self._group_ref = None
        self._group_defaults = {}
        self._group_position = "only"
        self._group_rtl = False
        self._apply_options(force_style=True)

    def reset_group_override(self, name: str):
        """清除单项覆盖，重新继承组级默认值。

        Args:
            name: effective_options 中的配置名。

        Raises:
            ValueError: 配置名不受支持。
        """
        if name not in DEFAULTS:
            raise ValueError(f"unknown button option: {name}")
        self._local_options.pop(name, None)
        self._apply_options()

    def _set_option(self, name, value):
        """记录自身覆盖并刷新实际配置。

        Args:
            name: 配置名。
            value: 调用方显式提供的值。
        """
        self._local_options[name] = bool(value) if name in BOOLEAN_OPTIONS else value
        self._apply_options()

    def _apply_options(self, *, force_style=False):
        """按变化范围同步外观、几何、主题与动画。

        Args:
            force_style: 是否在有效值未变时仍刷新分组轮廓。
        """
        effective = DEFAULTS | self._group_defaults | self._local_options
        changed = {key for key, value in effective.items() if self._effective_options[key] != value}
        if not changed and not force_style:
            return
        previous = self._effective_options
        self._effective_options = effective
        theme_only = changed == {"theme"} and not force_style
        self._applying_options = True
        try:
            for key, value in effective.items():
                setattr(self, "_theme_mode" if key == "theme" else f"_{key}", value)
            if "theme" in changed:
                if self._theme_mode == "auto":
                    ThemeProvider.instance().register(self)
                else:
                    ThemeProvider.instance().unregister(self)
                self._theme = self._resolve_theme(self._theme_mode)
            geometry = bool(changed & {"size", "icon_only", "full_width"})
            self._geometry_change = geometry
            if previous["icon_only"] and not self._icon_only:
                self.setMinimumSize(0, 0)
                self.setMaximumSize(16777215, 16777215)
            if force_style or changed & {
                "color",
                "variant",
                "size",
                "radius",
                "icon_only",
                "theme",
            }:
                self._apply_styles(theme_only=theme_only)
                self._update_ripple_color()
                self._refresh_icon()
            if geometry:
                self._apply_geometry()
            if "is_disabled" in changed:
                QPushButton.setEnabled(self, not self._is_disabled)
            if self._options_ready and not theme_only:
                self._sync_animations()
                self._sync_shadow()
        finally:
            self._applying_options = False
            self._geometry_change = False
        if not theme_only:
            self.updateGeometry()
        self.configuration_changed.emit()

    def _sync_animations(self):
        """同步动画开关并在关闭时立即清理过渡。"""
        enabled = not self._disable_animation and self.isEnabled()
        self._press_scale.set_enabled(enabled)
        ripple_enabled = enabled and not self._disable_ripple
        if self._ripple_overlay is None and ripple_enabled:
            self._ripple_overlay = RippleOverlay(self, self._get_ripple_color())
            self._ripple_overlay.set_clip_path_provider(self._ripple_path)
            self._ripple_overlay.show()
        if self._ripple_overlay is not None:
            self._ripple_overlay.set_enabled(ripple_enabled)
            if not ripple_enabled:
                self._ripple_overlay.clear()

    def setEnabled(self, enabled: bool):
        """设置自身启用状态并保留为单项覆盖。

        Args:
            enabled: 是否启用按钮。
        """
        if not getattr(self, "_options_ready", False) or self._applying_options:
            QPushButton.setEnabled(self, enabled)
        else:
            self._set_option("is_disabled", not enabled)

    def setDisabled(self, disabled: bool):
        """设置自身禁用状态。

        Args:
            disabled: 是否禁用按钮。
        """
        self.setEnabled(not disabled)

    def set_is_disabled(self, disabled: bool):
        """设置禁用状态并覆盖组级默认值。

        Args:
            disabled: 是否禁用按钮。
        """
        self.setEnabled(not disabled)

    def set_full_width(self, full_width: bool):
        """设置是否参与横向空间分配。

        Args:
            full_width: 是否占用可用宽度。
        """
        self._set_option("full_width", full_width)

    def set_disable_ripple(self, disable: bool):
        """设置水波纹开关。

        Args:
            disable: 是否关闭并清除水波纹。
        """
        self._set_option("disable_ripple", disable)

    def set_disable_animation(self, disable: bool):
        """设置按压与水波纹动画开关。

        Args:
            disable: 是否关闭全部按钮动画。
        """
        self._set_option("disable_animation", disable)
