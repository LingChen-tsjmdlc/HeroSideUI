"""绘制弹性轨道、刻度和内容。"""

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget

from ...icons import IconNotFoundError, get_icon
from ...themes.theme_values import get_foreground
from .palette import track_bg_color
from .values import clamp_value

THUMB_MAX_RADIUS = 8.0


def _position(track: QRectF, ratio: float, vertical: bool) -> QPointF:
    """计算轨道上的位置。

    Args:
        track: 轨道矩形。
        ratio: 0 到 1 的相对进度。
        vertical: 是否使用纵向布局。

    Returns:
        当前进度处的轨道中心点。
    """
    if vertical:
        return QPointF(track.center().x(), track.bottom() - track.height() * ratio)
    return QPointF(track.left() + track.width() * ratio, track.center().y())


def _bounds(slider) -> tuple[QRectF, float]:
    """按当前动画帧拉伸并调整轨道厚度。

    Args:
        slider: 弹性滑块。

    Returns:
        轨道矩形及绘制厚度。
    """
    track, capacity = slider._track_geometry()
    stretch = clamp_value(slider._stretch, -capacity, capacity)
    growth = slider._engagement if slider._grow_on_hover or slider._drag else 0
    shrink = clamp_value(stretch / max(1, slider._stretch_limit), -1, 1)
    thickness = slider._thickness + growth * (slider._active_thickness - slider._thickness)
    thickness *= 1 - 0.22 * shrink
    start = stretch if slider._stretch_side < 0 else 0
    end = stretch if slider._stretch_side > 0 else 0
    center = track.center()
    if slider._vertical:
        return QRectF(
            center.x() - thickness / 2,
            track.top() - end,
            thickness,
            max(1, track.height() + start + end),
        ), thickness
    return QRectF(
        track.left() - start,
        center.y() - thickness / 2,
        max(1, track.width() + start + end),
        thickness,
    ), thickness


def _icon(painter, slider, name: str, point: QPointF, color: QColor, size: int):
    """绘制主题着色的静态图标。

    Args:
        painter: 当前绘图上下文。
        slider: 保存图标缓存的滑块。
        name: 图标资源名。
        point: 图标中心点。
        color: 图标颜色。
        size: 图标逻辑边长。
    """
    dpr = slider.devicePixelRatioF()
    key = name, color.rgba(), size, dpr
    if key not in slider._icon_cache:
        tint = color.name()
        try:
            icon = get_icon(
                name, size=size, color=tint, color_dark_theme=tint, color_light_theme=tint
            )
            slider._icon_cache[key] = icon.pixmap(QSize(size, size), dpr)
        except (FileNotFoundError, IconNotFoundError):
            slider._icon_cache[key] = None
    pixmap = slider._icon_cache[key]
    if pixmap is not None:
        painter.drawPixmap(point - QPointF(size / 2, size / 2), pixmap)


def _inside_content(painter, slider, track, icon_color, text_color):
    """绘制可随填充区换色的轨道内内容。

    Args:
        painter: 当前绘图上下文。
        slider: 弹性滑块。
        track: 当前轨道矩形。
        icon_color: 图标颜色。
        text_color: 数值颜色。
    """
    if slider._inside:
        length = track.height() if slider._vertical else track.width()
        padding = min(21.0, length / 3) / length
        for item, ratio in zip(slider._contents, (padding, 1 - padding), strict=True):
            point = _position(track, ratio, slider._vertical)
            if isinstance(item, str):
                _icon(painter, slider, item, point, icon_color, 16)
            elif isinstance(item, QWidget):
                size = (
                    item.sizeHint()
                    .expandedTo(item.minimumSizeHint())
                    .expandedTo(item.minimumSize())
                )
                item.resize(size)
                offset = point - QPointF(item.width() / 2, item.height() / 2)
                item.render(painter, offset.toPoint())
    if slider._value_position == "inside":
        painter.setPen(text_color)
        painter.drawText(track, Qt.AlignmentFlag.AlignCenter, slider._display)


def _tick_ratios(slider, max_ticks: int):
    """生成位于当前值域内的刻度进度。

    Args:
        slider: 弹性滑块。
        max_ticks: 自动刻度绘制上限。

    Yields:
        每个有效刻度的归一化坐标。
    """
    ticks = slider._ticks
    if not ticks or slider._minimum == slider._maximum:
        return
    if ticks is True:
        span = slider._maximum - slider._minimum
        intervals = span / slider._step if slider._step else 10
        if intervals >= max_ticks:
            yield from (i / (max_ticks - 1) for i in range(max_ticks))
        else:
            for index in range(int(intervals) + 1):
                yield index / intervals if intervals else 0
            if int(intervals) != intervals:
                yield 1.0
    else:
        for value in ticks:
            if slider._minimum <= value <= slider._maximum:
                yield slider._ratio(value)


def _paint_value(painter, slider, track, fill, ink, text):
    """在轨道外绘制常驻数值或跟随指针的气泡。

    Args:
        painter: 当前绘图上下文。
        slider: 弹性滑块。
        track: 当前轨道矩形。
        fill: 轨道填充色。
        ink: 与填充色形成对比的文本颜色。
        text: 普通文字颜色。
    """
    bubble = slider._value_position == "bubble"
    if slider._value_position != "top" and not (bubble and slider._engagement > 0):
        return
    metrics = painter.fontMetrics()
    width = min(slider.width(), metrics.horizontalAdvance(slider._display) + 14)
    height = metrics.height() + 4
    point = _position(track, slider._progress, slider._vertical)
    if slider._vertical:
        x = track.right() + 5
        y = point.y() - height / 2 if bubble else track.center().y() - height / 2
        width = min(width, slider.width() - x)
    else:
        x = point.x() - width / 2 if bubble else track.center().x() - width / 2
        y = slider._track_area.y()
    if width <= 0:
        return
    rect = QRectF(
        clamp_value(x, 0, slider.width() - width),
        clamp_value(y, 0, max(0, slider.height() - height)),
        width,
        height,
    )
    if bubble:
        painter.setOpacity(painter.opacity() * slider._engagement)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill)
        painter.drawRoundedRect(rect, 6, 6)
    painter.setPen(ink if bubble else text)
    label = metrics.elidedText(slider._display, Qt.TextElideMode.ElideRight, int(width))
    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)


def paint_slider(painter: QPainter, slider, max_ticks: int):
    """按真实轨道形状裁剪填充、刻度、图标和数值。

    Args:
        painter: 绑定到滑块的绘图上下文。
        slider: 弹性滑块。
        max_ticks: 自动刻度绘制上限。
    """
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setOpacity(1.0 if slider.isEnabled() else 0.45)
    foreground = get_foreground(slider._theme)
    track_color, range_color, icon_color, content_color, fill_content_color, thumb_color = (
        slider._colors
    )
    background = QColor(track_color) if track_color is not None else track_bg_color(slider._theme)
    fill = QColor(range_color) if range_color is not None else QColor(foreground)
    icon = QColor(icon_color) if icon_color is not None else QColor(foreground)
    text = QColor(content_color) if content_color is not None else QColor(foreground)
    luminance = fill.redF() * 0.2126 + fill.greenF() * 0.7152 + fill.blueF() * 0.0722
    ink = QColor(fill_content_color or ("#18181B" if luminance > 0.56 else "#FAFAFA"))

    track, thickness = _bounds(slider)
    radius = thickness / 2 if slider._radius is None else slider._radius
    radius = min(radius, track.width() / 2, track.height() / 2)
    outline = QPainterPath()
    outline.addRoundedRect(track, radius, radius)
    origin = 0 if slider._fill_from is None else slider._ratio(slider._fill_from)
    vertical = slider._vertical
    progress = clamp_value(slider._progress, 0, 1)
    first, last = sorted((origin, progress))
    a, b = _position(track, first, vertical), _position(track, last, vertical)
    span = (
        QRectF(track.left(), b.y(), track.width(), a.y() - b.y())
        if vertical
        else QRectF(a.x(), track.top(), b.x() - a.x(), track.height())
    )
    filled = QPainterPath()
    if not span.isEmpty():
        # 短填充段按自身尺寸缩小圆角，避免两个圆头相交。
        fill_radius = min(radius, span.width() / 2, span.height() / 2)
        filled.addRoundedRect(span, fill_radius, fill_radius)

    painter.save()
    painter.setOpacity(
        painter.opacity() * (slider._rest_opacity + (1 - slider._rest_opacity) * slider._engagement)
    )
    painter.fillPath(outline, background)
    painter.setClipPath(outline)
    painter.fillPath(filled, fill)
    painter.setPen(Qt.PenStyle.NoPen)
    for ratio in _tick_ratios(slider, max_ticks):
        painter.setBrush(ink if first <= ratio <= last else icon)
        painter.drawEllipse(_position(track, ratio, vertical), 1, 1)
    if thickness > 14 and (slider._inside or slider._value_position == "inside"):
        painter.setOpacity(painter.opacity() * clamp_value((thickness - 14) / 10, 0, 1))
        painter.save()
        painter.setClipPath(outline.subtracted(filled), Qt.ClipOperation.IntersectClip)
        _inside_content(painter, slider, track, icon, text)
        painter.restore()
        painter.setClipPath(filled, Qt.ClipOperation.IntersectClip)
        _inside_content(painter, slider, track, ink, ink)
    painter.restore()

    if slider._thumb:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(foreground if thumb_color is None else thumb_color))
        handle = max(4.0, min(THUMB_MAX_RADIUS, thickness / 2 + 2))
        painter.drawEllipse(_position(track, progress, vertical), handle, handle)
    for index, slot in enumerate(slider._icon_slots):
        if slot is not None:
            _icon(
                painter,
                slider,
                slider._contents[index],
                QPointF(slot.geometry().center()),
                icon,
                20,
            )
    _paint_value(painter, slider, track, fill, ink, text)
