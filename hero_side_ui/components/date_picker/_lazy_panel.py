"""日期选择器共用的日历面板按需构建逻辑。

闭合时只持有输入框与触发按钮；日历与 Popover 在第一次打开、第一次访问
``calendar_widget`` 或控件显示后的空闲预热时才创建，之后复用。
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import QWidget

from ..._shared import idle_prewarm


class LazyCalendarPanelMixin:
    """日历面板按需物化 mixin。

    子类在构造时设置 ``_make_calendar``（返回日历控件的闭包）与
    ``_popover_kwargs``，并实现 :meth:`_sync_calendar_from_input`
    把当前输入值同步进刚创建的日历。
    """

    _make_calendar: Callable[[], QWidget] | None = None
    _popover_kwargs: dict | None = None
    _panel_parts: tuple | None = None

    @property
    def _panel_built(self) -> bool:
        """日历面板是否已创建。"""
        return self._panel_parts is not None

    @property
    def _calendar(self):
        """日历控件；首次访问时物化。"""
        return self._ensure_panel()[0]

    @property
    def _popover(self):
        """日历弹层；首次访问时物化。"""
        return self._ensure_panel()[1]

    def _ensure_panel(self) -> tuple:
        """幂等创建日历与弹层并接好信号。

        Returns:
            (calendar, popover)。
        """
        if self._panel_parts is None:
            from ..popover import Popover

            calendar = self._make_calendar()
            popover = Popover(parent=self, **self._popover_kwargs)
            popover.set_content(calendar)
            popover.attach(self._selector_btn, event="manual")
            # 先登记再同步，避免同步过程中再次进入物化
            self._panel_parts = (calendar, popover)
            self._sync_calendar_from_input()
            calendar.change.connect(self._on_calendar_change)
        return self._panel_parts

    def showEvent(self, event) -> None:
        """首次显示后安排一次空闲预热。

        Args:
            event: Qt 显示事件。
        """
        super().showEvent(event)
        if self._panel_parts is None and not getattr(self, "_prewarm_scheduled", False):
            self._prewarm_scheduled = idle_prewarm.schedule(self, LazyCalendarPanelMixin._prewarm)

    def _prewarm(self) -> None:
        """空闲时预建面板；控件已隐藏或已建好则跳过。"""
        self._prewarm_scheduled = False
        if self._panel_parts is None and self.isVisible():
            self._ensure_panel()

    def _sync_calendar_from_input(self) -> None:  # pragma: no cover - 子类实现
        """把输入框当前值同步进刚创建的日历。"""
        raise NotImplementedError
