"""Calendar 单月网格：只读 state 渲染，cell 复用换月不重建。"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QCursor, QFont
from PySide6.QtWidgets import QButtonGroup, QWidget

from ..._shared.dates import CalendarDate
from ...core import make_text_qfont
from ._cell import _CalendarCell
from ._grid import compute_cell_state, get_weeks

_MAX_WEEKS = 6
_VERTICAL_PADDING = 8


class _MonthGrid(QWidget):
    """单个月的日期网格。cell 点击通过 date_clicked 上报（参数 CalendarDate）。"""

    date_clicked = Signal(object)
    date_hovered = Signal(object)  # 参数 CalendarDate 或 None（供范围预览）

    def __init__(
        self, state, sizes: dict, *, color: str, theme: str, col_width: int, parent=None
    ) -> None:
        """创建单月网格，日期格随月数据同步装配并复用。

        Args:
            state: 实现 _GridState 协议的状态视图。
            sizes: 尺寸 token（cell_size / grid_pad_x 等）。
            color: 语义色名。
            theme: 主题名。
            col_width: 列宽，与星期名条同源。
            parent: Qt 父对象。
        """
        super().__init__(parent)
        self._state = state
        self._sizes = sizes
        self._color = color
        self._theme = theme
        self._col_width = col_width
        self._cell_size = sizes["cell_size"]
        self._row_step = self._cell_size + sizes["cell_gap_y"] * 2
        self._pad = sizes["grid_pad_x"]
        self._month_start: CalendarDate | None = None
        self._weeks_key: tuple[CalendarDate, int] | None = None
        self._weeks: list[list[CalendarDate | None]] = []
        self._cells: list[list[_CalendarCell]] = []
        self._visible_weeks = 0
        self._day_fonts: dict[bool, QFont] = {}
        self._buttons = QButtonGroup(self)
        self._buttons.setExclusive(False)
        self._buttons.buttonClicked.connect(self._on_cell_clicked)

    def _on_cell_clicked(self, button: _CalendarCell) -> None:
        """上报实际点击或激活的日期格。

        Args:
            button: 月网格内的日期按钮。
        """
        if button.date is not None:
            self.date_clicked.emit(button.date)

    def day_font(self, selected: bool) -> QFont:
        """为同一个月内的日期格复用字体。

        Args:
            selected: 是否按选中态字重绘制。

        Returns:
            对应字重的当前全局字体。
        """
        font = self._day_fonts.get(selected)
        if font is None:
            font = make_text_qfont(self._sizes["day_font"], "medium" if selected else "normal")
            self._day_fonts[selected] = font
        return font

    def invalidate_day_fonts(self) -> None:
        """释放受全局字体配置影响的日期字体。"""
        self._day_fonts.clear()

    def full_size(self) -> QSize:
        """计算固定的日期网格视口尺寸。

        Returns:
            能容纳六周日期格的宽高。
        """
        width = self._col_width * 7 + self._pad * 2
        height = self._row_step * (_MAX_WEEKS - 1) + self._cell_size + _VERTICAL_PADDING * 2
        return QSize(width, height)

    def _column_positions(self) -> range:
        """按布局方向返回七列的左边缘。

        Returns:
            从逻辑首列到末列的左边缘坐标。
        """
        last = self._pad + 6 * self._col_width
        if self.isRightToLeft():
            return range(last, self._pad - 1, -self._col_width)
        return range(self._pad, last + 1, self._col_width)

    def changeEvent(self, event: QEvent) -> None:
        """布局方向切换时镜像日期列。

        Args:
            event: Qt 通知的控件变化事件。
        """
        super().changeEvent(event)
        if event.type() == QEvent.Type.LayoutDirectionChange:
            columns = self._column_positions()
            for row in self._cells:
                for cell, x in zip(row, columns, strict=True):
                    cell.move(x, cell.y())

    # ---- 渲染 ---------------------------------------------------------

    def render_month(self, month_start: CalendarDate) -> None:
        """渲染指定月份，复用已装配的日期格。

        Args:
            month_start: 目标月的任意一天。
        """
        self._month_start = month_start
        self._refresh_cells()

    def _refresh_cells(self) -> None:
        """重算每个 cell 的状态并按周行数控制显隐。"""
        weeks_key = (self._month_start, self._state.first_day_of_week)
        if self._weeks_key != weeks_key:
            self._weeks = get_weeks(*weeks_key)
            self._weeks_key = weeks_key
        today = CalendarDate.today(self._month_start.identifier)
        visible_weeks = len(self._weeks)
        if visible_weeks != self._visible_weeks:
            height = self._row_step * (visible_weeks - 1) + self._cell_size + _VERTICAL_PADDING * 2
            self.setFixedSize(self.full_size().width(), height)
        for row in self._cells[visible_weeks : self._visible_weeks]:
            for cb in row:
                cb.hide()

        existing_weeks = len(self._cells)
        self._visible_weeks = visible_weeks
        for cells, dates in zip(self._cells, self._weeks, strict=False):
            for cb, date in zip(cells, dates, strict=True):
                cs = compute_cell_state(date, self._month_start, self._state, today)
                cb.apply_state(cs, color=self._color, theme=self._theme)
                if cb.isHidden() != cs.is_empty:
                    cb.setVisible(not cs.is_empty)

        if visible_weeks > existing_weeks:
            cursor = QCursor(Qt.CursorShape.PointingHandCursor)
            columns = self._column_positions()
            for row_index in range(existing_weeks, visible_weeks):
                row = []
                y = _VERTICAL_PADDING + self._row_step * row_index
                for x, date in zip(columns, self._weeks[row_index], strict=True):
                    cs = compute_cell_state(date, self._month_start, self._state, today)
                    cell = _CalendarCell(
                        self._cell_size,
                        self._col_width,
                        cs,
                        color=self._color,
                        theme=self._theme,
                        cursor=cursor,
                        x=x,
                        y=y,
                        parent=self,
                    )
                    self._buttons.addButton(cell)
                    if cs.is_empty:
                        cell.hide()
                    row.append(cell)
                self._cells.append(row)
            if self.isVisible():
                for row in self._cells[existing_weeks:]:
                    for cell in row:
                        if cell.date is not None:
                            cell.show()

    # ---- 主题 / 颜色 --------------------------------------------------

    def set_theme(self, theme: str) -> None:
        """切换主题并重刷全部 cell。

        Args:
            theme: 主题名。
        """
        self._theme = theme
        if self._month_start is not None:
            self._refresh_cells()

    def set_color(self, color: str) -> None:
        """切换语义色并重刷全部 cell。

        Args:
            color: 语义色名。
        """
        self._color = color
        if self._month_start is not None:
            self._refresh_cells()
