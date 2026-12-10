"""全部组件的公开入口，按名称延迟加载。

`from hero_side_ui.components import Button` 只会加载 button 包及其依赖，
未使用的组件（如日历、Markdown）及其第三方库不会被导入。
"""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .accordion import Accordion, AccordionItem
    from .alert import Alert
    from .autocomplete import Autocomplete, AutocompleteItem, AutocompleteSection
    from .avatar import Avatar, AvatarGroup
    from .badge import Badge
    from .breadcrumbs import BreadcrumbItem, Breadcrumbs
    from .button import Button, ButtonGroup
    from .calendar import Calendar, CalendarDate, RangeCalendar
    from .card import Card, CardBody, CardFooter, CardHeader
    from .carousel import Carousel, CarouselTransitionFrame
    from .checkbox import Checkbox, CheckboxGroup
    from .chip import Chip
    from .code_block import CodeBlock
    from .code_editor import CodeEditor
    from .color_palette import ColorPalette
    from .color_picker import ColorPicker, ColorValue
    from .context_menu import ContextMenu, ContextMenuItem, ContextMenuSection
    from .date_input import (
        DateInput,
        DateTimeValue,
        now,
        parse_absolute_to_local,
        parse_date,
        parse_datetime,
        parse_zoned_datetime,
        today,
    )
    from .date_picker import DatePicker, DateRangePicker
    from .dialog import Dialog
    from .divider import Divider
    from .drawer import Drawer
    from .dropdown import Dropdown, DropdownItem, DropdownSection
    from .flow_layout import FlowLayout
    from .icon import Icon
    from .image import Image
    from .input import Input
    from .input_otp import InputOtp
    from .kbd import Kbd
    from .link import Link
    from .listbox import Listbox, ListboxItem, ListboxSection
    from .markdown import Markdown
    from .media_player import AudioPlayer, AudioTrack, VideoPlayer
    from .menu_bar import MenuBar, MenuBarGroup
    from .number_input import NumberInput
    from .pagination import Pagination
    from .popover import Popover, PopoverContent
    from .progress import CircularProgress, Progress
    from .radio import Radio, RadioBase, RadioGroup
    from .screen_color_picker import ScreenColorPicker
    from .scroll_shadow import ScrollShadow
    from .select import Select, SelectItem, SelectSection
    from .shortcut_editor import ShortcutBinding, ShortcutConflict, ShortcutEditor
    from .skeleton import Skeleton
    from .slider import Slider
    from .spacer import Spacer
    from .spinner import Spinner
    from .splash_screen import SplashScreen
    from .split_view import SplitView
    from .switch import Switch
    from .system_tray import SystemTray
    from .table import Table
    from .tabs import TabItem, Tabs
    from .text import Body, Caption, Subtitle, Text, Title
    from .textarea import Textarea
    from .theme_switcher import ThemeSwitcher
    from .time_input import TimeInput
    from .toast import (
        Toast,
        ToastProvider,
        ToastRegion,
        add_toast,
        clear_toasts,
        close_toast,
        configure_toasts,
        get_toast_provider,
    )
    from .tooltip import Tooltip
    from .tree import Tree, TreeItem
    from .window import Window

_EXPORTS = {
    "Accordion": ".accordion",
    "AccordionItem": ".accordion",
    "Alert": ".alert",
    "AudioPlayer": ".media_player",
    "AudioTrack": ".media_player",
    "VideoPlayer": ".media_player",
    "Autocomplete": ".autocomplete",
    "AutocompleteItem": ".autocomplete",
    "AutocompleteSection": ".autocomplete",
    "Avatar": ".avatar",
    "AvatarGroup": ".avatar",
    "Badge": ".badge",
    "Body": ".text",
    "BreadcrumbItem": ".breadcrumbs",
    "Breadcrumbs": ".breadcrumbs",
    "Button": ".button",
    "ButtonGroup": ".button",
    "Calendar": ".calendar",
    "CalendarDate": ".calendar",
    "Caption": ".text",
    "Card": ".card",
    "CardBody": ".card",
    "CardFooter": ".card",
    "CardHeader": ".card",
    "Carousel": ".carousel",
    "CarouselTransitionFrame": ".carousel",
    "Checkbox": ".checkbox",
    "CheckboxGroup": ".checkbox",
    "Chip": ".chip",
    "CircularProgress": ".progress",
    "CodeBlock": ".code_block",
    "CodeEditor": ".code_editor",
    "ColorPalette": ".color_palette",
    "ColorPicker": ".color_picker",
    "ColorValue": ".color_picker",
    "ContextMenu": ".context_menu",
    "ContextMenuItem": ".context_menu",
    "ContextMenuSection": ".context_menu",
    "DateInput": ".date_input",
    "DatePicker": ".date_picker",
    "DateRangePicker": ".date_picker",
    "DateTimeValue": ".date_input",
    "Dialog": ".dialog",
    "Divider": ".divider",
    "Drawer": ".drawer",
    "Dropdown": ".dropdown",
    "DropdownItem": ".dropdown",
    "DropdownSection": ".dropdown",
    "FlowLayout": ".flow_layout",
    "Icon": ".icon",
    "Image": ".image",
    "Input": ".input",
    "InputOtp": ".input_otp",
    "Kbd": ".kbd",
    "Link": ".link",
    "Listbox": ".listbox",
    "ListboxItem": ".listbox",
    "ListboxSection": ".listbox",
    "Markdown": ".markdown",
    "MenuBar": ".menu_bar",
    "MenuBarGroup": ".menu_bar",
    "NumberInput": ".number_input",
    "Pagination": ".pagination",
    "Popover": ".popover",
    "PopoverContent": ".popover",
    "Progress": ".progress",
    "Radio": ".radio",
    "RadioBase": ".radio",
    "RadioGroup": ".radio",
    "RangeCalendar": ".calendar",
    "ScreenColorPicker": ".screen_color_picker",
    "ScrollShadow": ".scroll_shadow",
    "Select": ".select",
    "SelectItem": ".select",
    "SelectSection": ".select",
    "ShortcutBinding": ".shortcut_editor",
    "ShortcutConflict": ".shortcut_editor",
    "ShortcutEditor": ".shortcut_editor",
    "Skeleton": ".skeleton",
    "Slider": ".slider",
    "Spacer": ".spacer",
    "Spinner": ".spinner",
    "SplashScreen": ".splash_screen",
    "SplitView": ".split_view",
    "Subtitle": ".text",
    "Switch": ".switch",
    "SystemTray": ".system_tray",
    "TabItem": ".tabs",
    "Table": ".table",
    "Tabs": ".tabs",
    "Text": ".text",
    "Textarea": ".textarea",
    "ThemeSwitcher": ".theme_switcher",
    "Tree": ".tree",
    "TreeItem": ".tree",
    "TimeInput": ".time_input",
    "Title": ".text",
    "Toast": ".toast",
    "ToastProvider": ".toast",
    "ToastRegion": ".toast",
    "Tooltip": ".tooltip",
    "Window": ".window",
    "add_toast": ".toast",
    "clear_toasts": ".toast",
    "close_toast": ".toast",
    "configure_toasts": ".toast",
    "get_toast_provider": ".toast",
    "now": ".date_input",
    "parse_absolute_to_local": ".date_input",
    "parse_date": ".date_input",
    "parse_datetime": ".date_input",
    "parse_zoned_datetime": ".date_input",
    "today": ".date_input",
}

__all__ = [
    "Accordion",
    "AccordionItem",
    "Alert",
    "AudioPlayer",
    "AudioTrack",
    "Autocomplete",
    "AutocompleteItem",
    "AutocompleteSection",
    "Avatar",
    "AvatarGroup",
    "Badge",
    "Body",
    "BreadcrumbItem",
    "Breadcrumbs",
    "Button",
    "ButtonGroup",
    "Calendar",
    "CalendarDate",
    "Caption",
    "Card",
    "CardBody",
    "CardFooter",
    "CardHeader",
    "Carousel",
    "CarouselTransitionFrame",
    "Checkbox",
    "CheckboxGroup",
    "Chip",
    "CircularProgress",
    "CodeBlock",
    "CodeEditor",
    "ColorPalette",
    "ColorPicker",
    "ColorValue",
    "ContextMenu",
    "ContextMenuItem",
    "ContextMenuSection",
    "DateInput",
    "DatePicker",
    "DateRangePicker",
    "DateTimeValue",
    "Dialog",
    "Divider",
    "Drawer",
    "Dropdown",
    "DropdownItem",
    "DropdownSection",
    "FlowLayout",
    "Icon",
    "Image",
    "Input",
    "InputOtp",
    "Kbd",
    "Link",
    "Listbox",
    "ListboxItem",
    "ListboxSection",
    "Markdown",
    "MenuBar",
    "MenuBarGroup",
    "NumberInput",
    "Pagination",
    "Popover",
    "PopoverContent",
    "Progress",
    "Radio",
    "RadioBase",
    "RadioGroup",
    "RangeCalendar",
    "ScreenColorPicker",
    "ScrollShadow",
    "Select",
    "SelectItem",
    "SelectSection",
    "ShortcutBinding",
    "ShortcutConflict",
    "ShortcutEditor",
    "Skeleton",
    "Slider",
    "Spacer",
    "Spinner",
    "SplashScreen",
    "SplitView",
    "Subtitle",
    "Switch",
    "SystemTray",
    "TabItem",
    "Table",
    "Tabs",
    "Text",
    "Textarea",
    "ThemeSwitcher",
    "TimeInput",
    "Title",
    "Toast",
    "ToastProvider",
    "ToastRegion",
    "Tooltip",
    "Tree",
    "TreeItem",
    "VideoPlayer",
    "Window",
    "add_toast",
    "clear_toasts",
    "close_toast",
    "configure_toasts",
    "get_toast_provider",
    "now",
    "parse_absolute_to_local",
    "parse_date",
    "parse_datetime",
    "parse_zoned_datetime",
    "today",
]


def __getattr__(name: str):
    """首次访问公开名称时加载所属组件包，并缓存到模块。

    Args:
        name: 公开名称。

    Returns:
        对应的类或函数。

    Raises:
        AttributeError: 名称不是公开导出。
    """
    module = _EXPORTS.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module, __name__), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """补全时同时列出尚未加载的公开名称。"""
    return sorted({*globals(), *__all__})
