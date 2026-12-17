"""提供共享外观默认值与连续圆角的按钮组。"""

import weakref
from collections.abc import Iterable
from itertools import pairwise

from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtWidgets import QSizePolicy, QWidget
from shiboken6 import isValid

from ...themes import BUTTON_SIZES, HEROUI_COLORS, RADIUS
from ._config import BOOLEAN_OPTIONS
from ._layout import ButtonGroupLayout
from .button import Button


class ButtonGroup(QWidget):
    """水平拼接按钮并为未显式设置的配置提供默认值。"""

    def __init__(
        self,
        buttons: Iterable[Button] | None = None,
        *,
        color: str = "default",
        variant: str = "solid",
        size: str = "md",
        radius: str | None = None,
        full_width: bool = False,
        is_disabled: bool = False,
        icon_only: bool = False,
        disable_ripple: bool = False,
        disable_animation: bool = False,
        theme: str = "auto",
        parent: QWidget | None = None,
    ):
        """创建按钮组并接管传入按钮的 Qt 所有权。

        Args:
            buttons: 初始按钮序列；移除或替换时归还旧按钮而不销毁。
            color: 组级语义色默认值。
            variant: 组级视觉变体默认值。
            size: 组级尺寸默认值。
            radius: 组级圆角；None 跟随尺寸默认值。
            full_width: 是否撑满父布局，并为按钮提供可伸展默认值。
            is_disabled: 组级禁用默认值，允许按钮显式覆盖。
            icon_only: 组级纯图标模式默认值。
            disable_ripple: 是否默认关闭水波纹。
            disable_animation: 是否默认关闭全部按钮动画。
            theme: auto、light 或 dark。
            parent: Qt 父控件。

        Raises:
            TypeError: 序列中存在无效的 Button。
            ValueError: 配置无效、按钮重复或会形成父子循环。
        """
        super().__init__(parent)
        values = dict(
            color=color,
            variant=variant,
            size=size,
            radius=radius,
            full_width=full_width,
            is_disabled=is_disabled,
            icon_only=icon_only,
            disable_ripple=disable_ripple,
            disable_animation=disable_animation,
            theme=theme,
        )
        for name, value in values.items():
            self._validate_option(name, value)
        self._options = values
        self._buttons = []
        self._connections = {}
        self._mutating = False
        self._refreshing = False
        self._layout = ButtonGroupLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(0)
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.timeout.connect(self._refresh)
        self.setAccessibleName("按钮组")
        self.set_buttons([] if buttons is None else buttons)

    def options(self) -> dict:
        """读取组级默认配置副本。

        Returns:
            dict: 不包含按钮自身覆盖的默认配置。
        """
        return dict(self._options)

    def buttons(self) -> list[Button]:
        """按逻辑排列顺序读取按钮。

        Returns:
            list[Button]: 包含隐藏项的按钮列表副本。
        """
        return [button for button in self._buttons if isValid(button)]

    def set_buttons(self, buttons: Iterable[Button]) -> list[Button]:
        """替换或重排按钮，归还被移除的旧按钮。

        Args:
            buttons: 新的按钮序列；其他组中的按钮会先从原组移出。

        Returns:
            list[Button]: 已解除父对象、恢复独立配置并隐藏的旧按钮。

        Raises:
            TypeError: 序列中存在无效的 Button。
            ValueError: 按钮重复或会形成父子循环。
        """
        incoming = list(buttons)
        for button in incoming:
            if not isinstance(button, Button) or not isValid(button):
                raise TypeError("buttons must contain live Button instances")
            if button.isAncestorOf(self):
                raise ValueError("a button cannot contain its group")
        if len({id(button) for button in incoming}) != len(incoming):
            raise ValueError("a button cannot appear twice in one group")
        removed = [button for button in self.buttons() if button not in incoming]
        self._mutating = True
        try:
            for button in removed:
                self._detach(button)
            for button in self.buttons():
                self._layout.removeWidget(button)
            for button in incoming:
                if button not in self._buttons:
                    hidden = button.isHidden() and button.testAttribute(
                        Qt.WidgetAttribute.WA_WState_ExplicitShowHide
                    )
                    previous = button.group()
                    if previous is not None and previous is not self and isValid(previous):
                        previous.remove_button(button)
                    button.setParent(self)
                    self._connect(button)
                    button.setVisible(not hidden)
                self._layout.addWidget(button)
            self._buttons = incoming
        finally:
            self._mutating = False
        self._refresh()
        return removed

    def add_button(self, button: Button) -> Button:
        """在末尾加入按钮并接管所有权。

        Args:
            button: 要加入的 Button。

        Returns:
            Button: 已加入的按钮。
        """
        return self.insert_button(len(self._buttons), button)

    def insert_button(self, index: int, button: Button) -> Button:
        """在指定逻辑位置插入或移动按钮。

        Args:
            index: 插入位置；超出范围时限制到序列边界。
            button: 要加入或重排的 Button。

        Returns:
            Button: 已插入的按钮。
        """
        buttons = self.buttons()
        if button in buttons:
            buttons.remove(button)
        buttons.insert(max(0, min(int(index), len(buttons))), button)
        self.set_buttons(buttons)
        return button

    def remove_button(self, button: Button) -> Button:
        """归还指定按钮并恢复独立配置。

        Args:
            button: 当前组持有的按钮。

        Returns:
            Button: 已隐藏并解除 Qt 父对象的按钮，不会被销毁。

        Raises:
            ValueError: 按钮不属于当前组。
        """
        buttons = self.buttons()
        if button not in buttons:
            raise ValueError("button does not belong to this group")
        self.set_buttons([item for item in buttons if item is not button])
        return button

    def clear(self) -> list[Button]:
        """归还全部按钮并清空分组。

        Returns:
            list[Button]: 已隐藏并恢复独立配置的按钮，不会被销毁。
        """
        return self.set_buttons([])

    def _connect(self, button):
        """监听按钮配置、显隐与生命周期变化。

        Args:
            button: 新加入的按钮。
        """
        owner_ref, identity = weakref.ref(self), id(button)

        def destroyed(*_):
            """在按钮销毁后清除组内登记。"""
            owner = owner_ref()
            if owner is not None and isValid(owner):
                owner._connections.pop(identity, None)
                owner._buttons = [item for item in owner._buttons if id(item) != identity]
                owner._schedule_refresh()

        button.installEventFilter(self)
        button.configuration_changed.connect(self._schedule_refresh)
        button.destroyed.connect(destroyed)
        self._connections[id(button)] = destroyed

    def _detach(self, button):
        """断开组级监听并归还按钮。

        Args:
            button: 将移出分组的有效按钮。
        """
        self._layout.removeWidget(button)
        button.removeEventFilter(self)
        button.configuration_changed.disconnect(self._schedule_refresh)
        callback = self._connections.pop(id(button), None)
        if callback is not None:
            button.destroyed.disconnect(callback)
        button.clear_group_context()
        button.hide()
        button.setParent(None)

    def _schedule_refresh(self):
        """合并同一轮事件中的布局刷新请求。"""
        if not self._mutating and not self._refreshing:
            self._refresh_timer.start(0)

    def _refresh(self):
        """同步继承、可见项轮廓、边框与宽度分配。"""
        if self._refreshing:
            return
        self._refresh_timer.stop()
        self._refreshing = True
        try:
            buttons = self.buttons()
            for button in buttons:
                button.set_group_context(self, self._options)
            visible = [button for button in buttons if not button.isHidden()]
            positions = {button: index for index, button in enumerate(visible)}
            for button in buttons:
                position = "only"
                if button in positions and len(visible) > 1:
                    index = positions[button]
                    position = (
                        "first" if index == 0 else "last" if index == len(visible) - 1 else "middle"
                    )
                button.set_group_position(position, rtl=self.isRightToLeft())
                options = button.effective_options()
                stretch = int(options["full_width"] and not options["icon_only"])
                self._layout.setStretch(self._layout.indexOf(button), stretch)
            for first, second in pairwise(buttons):
                QWidget.setTabOrder(first, second)
            policy = (
                QSizePolicy.Policy.Expanding
                if self._options["full_width"]
                else QSizePolicy.Policy.Maximum
            )
            self.setSizePolicy(policy, QSizePolicy.Policy.Fixed)
            self._layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
            self._layout.invalidate()
            self.updateGeometry()
        finally:
            self._refreshing = False

    def eventFilter(self, obj, event):
        """在显隐、换父对象或布局变化后重算拼接位置。

        Args:
            obj: 发送事件的按钮。
            event: Qt 控件事件。

        Returns:
            bool: 始终保留按钮原有事件处理。
        """
        if (
            event.type() == QEvent.Type.ParentChange
            and obj in self._buttons
            and obj.parentWidget() is not self
            and not self._mutating
        ):
            self._mutating = True
            try:
                self._layout.removeWidget(obj)
                obj.removeEventFilter(self)
                obj.configuration_changed.disconnect(self._schedule_refresh)
                callback = self._connections.pop(id(obj), None)
                if callback is not None:
                    obj.destroyed.disconnect(callback)
                self._buttons.remove(obj)
                obj.clear_group_context()
            finally:
                self._mutating = False
        if event.type() in (
            QEvent.Type.Show,
            QEvent.Type.Hide,
            QEvent.Type.ParentChange,
            QEvent.Type.LayoutRequest,
        ):
            self._schedule_refresh()
        return False

    def changeEvent(self, event):
        """在布局方向改变后重算首尾圆角。

        Args:
            event: Qt 状态变化事件。
        """
        super().changeEvent(event)
        if hasattr(self, "_refresh_timer") and event.type() == QEvent.Type.LayoutDirectionChange:
            self._refresh()

    @staticmethod
    def _validate_option(name, value):
        """校验组级配置值。

        Args:
            name: 配置名。
            value: 配置值。

        Raises:
            ValueError: 枚举配置无效。
        """
        choices = {
            "color": HEROUI_COLORS,
            "variant": Button.VALID_VARIANTS,
            "size": BUTTON_SIZES,
            "radius": (*RADIUS, "full", None),
            "theme": ("auto", "light", "dark"),
        }
        if name in choices and value not in choices[name]:
            raise ValueError(f"invalid button group {name}: {value}")

    def _set_option(self, name, value):
        """更新组级配置并同步全部按钮。

        Args:
            name: 配置名。
            value: 新的默认值。
        """
        self._validate_option(name, value)
        self._options[name] = bool(value) if name in BOOLEAN_OPTIONS else value
        self._refresh()

    def set_color(self, color: str):
        """设置组级语义色。

        Args:
            color: 六种语义色之一。
        """
        self._set_option("color", color)

    def set_variant(self, variant: str):
        """设置组级视觉变体。

        Args:
            variant: Button 支持的变体名。
        """
        self._set_option("variant", variant)

    def set_size(self, size: str):
        """设置组级尺寸。

        Args:
            size: sm、md、lg、xl 或兼容的长名称。
        """
        self._set_option("size", size)

    def set_radius(self, radius: str | None):
        """设置组级外侧圆角。

        Args:
            radius: 圆角档位；None 跟随尺寸默认值。
        """
        self._set_option("radius", radius)

    def set_full_width(self, full_width: bool):
        """设置组和继承按钮是否占满可用宽度。

        Args:
            full_width: 是否横向伸展。
        """
        self._set_option("full_width", full_width)

    def set_is_disabled(self, disabled: bool):
        """设置允许单项覆盖的组级禁用默认值。

        Args:
            disabled: 是否默认禁用按钮。
        """
        self._set_option("is_disabled", disabled)

    def set_icon_only(self, icon_only: bool):
        """设置组级纯图标模式。

        Args:
            icon_only: 是否默认使用方形按钮。
        """
        self._set_option("icon_only", icon_only)

    def set_disable_ripple(self, disable: bool):
        """设置组级水波纹开关。

        Args:
            disable: 是否默认关闭水波纹。
        """
        self._set_option("disable_ripple", disable)

    def set_disable_animation(self, disable: bool):
        """设置组级动画开关。

        Args:
            disable: 是否默认关闭按压与水波纹动画。
        """
        self._set_option("disable_animation", disable)

    def set_theme(self, theme: str):
        """设置组级主题模式。

        Args:
            theme: auto、light 或 dark。
        """
        self._set_option("theme", theme)
