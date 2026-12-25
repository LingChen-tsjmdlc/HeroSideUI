"""列表项的描述、快捷键、图标和对勾按需创建。"""

from __future__ import annotations

from unicodedata import bidirectional

from PySide6.QtCore import QPointF, QRect, QSize, Qt
from PySide6.QtGui import QFontMetrics, QFontMetricsF, QPainter, QStaticText, QTransform
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout

from ...core import FontProvider, make_text_qfont
from ...utils.icon_utils import _SvgIconLabel
from ..text import Text
from ..text._elided import _ElidedText

_TITLE_ALIGNMENT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter


class _ItemSlotsMixin:
    """绘制纯文本标题，并按需创建带附件的行布局。"""

    @staticmethod
    def _needs_title_layout(text: str) -> bool:
        """判断标题是否需要用标签测量。

        Args:
            text: 列表项标题。

        Returns:
            包含富文本、换行或助记符相关字符时返回 True。
        """
        return any(character in text for character in "<>&\n\r\t")

    @property
    def _title_label(self) -> _ElidedText:
        """返回标题标签，首次需要子控件时创建布局。"""
        self._ensure_content_layout()
        return self._title_widget

    def _ensure_content_layout(self) -> None:
        """首次添加附件时切换到普通的 QWidget 布局。"""
        if self._h is not None:
            return
        self._h = QHBoxLayout(self)
        self._h.setContentsMargins(0, 0, 0, 0)
        self._h.setSpacing(0)
        label = _ElidedText(
            self._title,
            parent=self,
            selectable=False,
            theme=self._theme,
            color=self._cur_text,
        )
        label.setAttribute(Qt.WA_TranslucentBackground, True)
        self._h.addWidget(label, 1)
        self._title_widget = label
        if self._title_font is not None:
            FontProvider.instance().unregister(self)
            self._title_font = None
            self._inline_check_width = 0
            self._inline_paint_text = None
            if self._has_listbox_style:
                self._apply_size()
            self.update()

    def _apply_font(self) -> None:
        """在字体变化时更新行标题的显示和尺寸。"""
        if self._h is not None:
            return
        size = self._size_cfg()["title_font_size"] if self._has_listbox_style else "md"
        font = make_text_qfont(size, "normal")
        if self._title_font != font:
            self._title_font = font
            self._title_metrics = QFontMetrics(font)
            self._inline_paint_text = None
            self.updateGeometry()
            self.update()

    def _inline_content_rect(self, cfg: dict) -> QRect:
        """计算标题与对勾占用的区域。

        Args:
            cfg: 列表项尺寸配置。

        Returns:
            扣除适用内边距的内容区域。
        """
        rect = self.contentsRect()
        if not self._has_listbox_style:
            return rect
        x, y = cfg["item_padding_x"], cfg["item_padding_y"]
        return rect.adjusted(x, y, -x, -y)

    def _paint_inline_title(self, painter: QPainter, *, clip: bool = False) -> None:
        """绘制无附件布局的行内标题。

        Args:
            painter: 列表项当前的绘制器。
            clip: 是否裁剪到标题区域。
        """
        if not self._title:
            return
        if self._inline_paint_text is None:
            rect = self._inline_content_rect(self._size_cfg())
            if self.layoutDirection() == Qt.LayoutDirection.RightToLeft:
                rect.adjust(self._inline_check_width, 0, 0, 0)
            else:
                rect.adjust(0, 0, -self._inline_check_width, 0)
            text = (
                self._title_metrics.elidedText(
                    self._title, Qt.TextElideMode.ElideRight, rect.width()
                )
                if rect.isValid()
                else ""
            )
            origin = None
            if self.layoutDirection() == Qt.LayoutDirection.LeftToRight and all(
                bidirectional(char) in ("L", "EN", "WS", "ON", "CS", "ES", "ET") for char in text
            ):
                height = QFontMetricsF(self._title_font).height()
                origin = QPointF(rect.x(), rect.y() + (rect.height() - height) / 2)
            clip_required = True
            if origin is not None:
                metrics = QFontMetricsF(self._title_font)
                ink = metrics.tightBoundingRect(text).translated(
                    origin.x(), origin.y() + metrics.ascent()
                )
                clip_required = not rect.contains(ink.adjusted(-1, -1, 1, 1).toAlignedRect())
            self._inline_paint_text = (rect, text, origin, {}, clip_required)
        rect, text, origin, prepared, clip_required = self._inline_paint_text
        if not text:
            return
        scale = None
        if origin is not None and not clip:
            # 整数缩放且像素对齐时可复用文字排版，其他变换按标签路径布局。
            transform = painter.deviceTransform()
            x_scale = transform.m11()
            if (
                x_scale in (1.0, 2.0, 3.0)
                and transform.m22() == x_scale
                and transform.m12() == transform.m21() == 0
                and transform.isAffine()
                and transform.dx().is_integer()
                and transform.dy().is_integer()
            ):
                scale = x_scale
        if scale is None or (scale != 1.0 and clip_required):
            painter.setClipRect(rect, Qt.ClipOperation.IntersectClip)
        painter.setFont(self._title_font)
        painter.setPen(self._cur_text)
        if scale is None:
            painter.drawText(rect, _TITLE_ALIGNMENT, text)
            return
        static_text = prepared.get(scale)
        if static_text is None:
            static_text = QStaticText(text)
            static_text.setTextFormat(Qt.TextFormat.PlainText)
            static_text.prepare(QTransform.fromScale(scale, scale), self._title_font)
            prepared[scale] = static_text
        painter.drawStaticText(origin, static_text)

    def _ensure_desc_label(self) -> _ElidedText:
        """按需创建描述标签，追加在标题之后。

        Returns:
            描述标签（已存在则原样返回）。
        """
        if self._desc_label is None:
            self._ensure_content_layout()
            wrap = QVBoxLayout()
            wrap.setContentsMargins(0, 0, 0, 0)
            wrap.setSpacing(0)
            title = self._title_widget
            index = self._h.indexOf(title)
            self._h.removeWidget(title)
            wrap.addWidget(title)
            label = _ElidedText(self._description, parent=self, selectable=False, theme=self._theme)
            label.setAttribute(Qt.WA_TranslucentBackground, True)
            wrap.addWidget(label)
            self._h.insertLayout(index, wrap, 1)
            self._wrap_v = wrap
            self._desc_label = label
        return self._desc_label

    def _ensure_shortcut_label(self) -> Text:
        """按需创建快捷键标签，紧跟在标题容器之后。

        Returns:
            Text: 快捷键标签（已存在则原样返回）。
        """
        if self._shortcut_label is None:
            self._ensure_content_layout()
            label = Text(self._shortcut, parent=self, selectable=False, theme=self._theme)
            label.setAttribute(Qt.WA_TranslucentBackground, True)
            index = self._h.indexOf(self._title_widget)
            if self._wrap_v is not None:
                index = next(
                    index
                    for index in range(self._h.count())
                    if self._h.itemAt(index).layout() is self._wrap_v
                )
            self._h.insertWidget(index + 1, label, 0, Qt.AlignVCenter)
            self._shortcut_label = label
        return self._shortcut_label

    def _minimum_width_without_shortcut(self) -> int:
        """计算收起快捷键提示后的最小宽度。

        Returns:
            内容区至少需要的像素宽度。
        """
        width = self._h.minimumSize().width()
        label = self._shortcut_label
        if label is not None and not label.isHidden():
            width -= label.minimumSizeHint().width() + self._h.spacing()
        return width

    def _refresh_shortcut_visibility(self) -> None:
        """优先给标题留出可读空间，宽度允许时才显示快捷键提示。"""
        label = self._shortcut_label
        if label is None:
            return
        title = self._title_label
        title_width = min(title.sizeHint().width(), 2 * title.fontMetrics().height())
        required_width = (
            self._minimum_width_without_shortcut()
            + label.sizeHint().width()
            + self._h.spacing()
            + title_width
        )
        label.setVisible(bool(self._shortcut) and self.width() >= required_width)

    def _ensure_start_label(self) -> _SvgIconLabel:
        """按需创建前置图标标签，置于布局最左。

        Returns:
            _SvgIconLabel: 前置图标标签（已存在则原样返回）。
        """
        if self._start_label is None:
            label = _SvgIconLabel(self)
            label.setAttribute(Qt.WA_TranslucentBackground, True)
            label.hide()
            self._h.insertWidget(0, label, 0, Qt.AlignVCenter)
            self._start_label = label
        return self._start_label

    def _ensure_end_label(self) -> _SvgIconLabel:
        """按需创建后置图标标签，位于后置内容区、对勾槽之前。

        Returns:
            _SvgIconLabel: 后置图标标签（已存在则原样返回）。
        """
        if self._end_label is None:
            label = _SvgIconLabel(self)
            label.setAttribute(Qt.WA_TranslucentBackground, True)
            label.hide()
            self._h.addWidget(label, 0, Qt.AlignVCenter)
            self._end_label = label
        return self._end_label

    def sizeHint(self) -> QSize:
        """返回包含标题、描述和分割线的推荐尺寸。

        Returns:
            QSize: 推荐宽高。
        """
        cfg = self._size_cfg()
        if self._h is None:
            metrics = self._title_metrics
            key = (self._size, self._title, self._title_font, self._show_divider)
            if key != getattr(self, "_size_hint_key", None):
                height = metrics.height() + cfg["item_padding_y"] * 2
                if self._show_divider:
                    height += cfg["divider_margin_bot"] + cfg["divider_height"]
                width = metrics.size(Qt.TextFlag.TextSingleLine, self._title).width()
                self._size_hint_key = key
                self._size_hint = QSize(max(80, width + cfg["item_padding_x"] * 2 + 32), height)
            return QSize(self._size_hint)
        title_font = self._title_label.font()
        desc_font = (
            self._desc_label.font() if self._description and self._desc_label is not None else None
        )
        hint_key = (
            self._size,
            self._title_label.text(),
            title_font,
            self._description,
            desc_font,
            self._show_divider,
        )
        if hint_key == getattr(self, "_size_hint_key", None):
            return QSize(self._size_hint)
        # 基础高度 = title font + 上下 padding；有 description 时再加 desc 行
        title_h = QFontMetrics(title_font).height()
        h = title_h + cfg["item_padding_y"] * 2
        if desc_font is not None:
            h += QFontMetrics(desc_font).height()
        # 估算宽度（不强求精确，layout 会自己拉伸）
        w = self._title_label.sizeHint().width() + cfg["item_padding_x"] * 2 + 32
        if self._show_divider:
            h += cfg["divider_margin_bot"] + cfg["divider_height"]
        self._size_hint_key = hint_key
        self._size_hint = QSize(max(w, 80), h)
        return QSize(self._size_hint)

    def minimumSizeHint(self) -> QSize:
        """保留图标空间并允许文字压缩。

        Returns:
            保留行高与必要图标空间的最小尺寸。
        """
        if self._h is None:
            padding = self._size_cfg()["item_padding_x"] * 2 if self._has_listbox_style else 0
            return QSize(padding + self._inline_check_width, self.sizeHint().height())
        return QSize(self._minimum_width_without_shortcut(), self.sizeHint().height())
