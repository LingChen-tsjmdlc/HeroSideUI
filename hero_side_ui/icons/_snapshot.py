"""按设备像素比复用已加载图标的静态快照。"""

from hashlib import sha256

from PySide6.QtCore import QSize, QThread
from PySide6.QtGui import QIcon, QPixmapCache
from PySide6.QtWidgets import QApplication
from pyside_iconify import NoApplicationError, WrongThreadError, get_default_config, get_icon_data
from pyside_iconify import get_icon as _get_icon

from . import IconNotFoundError, resolve_icon


def static_pixmap(resolved: str, size: int, tint, *, dpr: float = 1.0):
    """按已解析资源、尺寸、颜色与默认配置复用快照。

    Args:
        resolved: 资源边界已经解析的图标名。
        size: 逻辑像素边长。
        tint: 原入口已经解析的图标颜色。
        dpr: 目标设备像素比。

    Returns:
        按目标像素比栅格化的 QPixmap。
    """
    app = QApplication.instance()
    if app is None:
        raise NoApplicationError("A QApplication must exist before creating icons")
    if QThread.currentThread() != app.thread():
        raise WrongThreadError("Icons must be created on the main thread")
    cache_key = None
    try:
        data = get_icon_data(resolved)
    except IconNotFoundError:
        pass
    else:
        signature = repr((resolved, data, size, tint, dpr, get_default_config()))
        cache_key = "HeroSideUI/static-icon/" + sha256(signature.encode("utf-8")).hexdigest()
        cached = QPixmapCache.find(cache_key)
        if cached is not None:
            return cached
    icon = _resolved_icon(resolved, size, tint)
    pixmap = icon.pixmap(QSize(size, size), dpr)
    if pixmap.devicePixelRatio() != dpr:
        pixmap.setDevicePixelRatio(dpr)
    if cache_key is not None:
        QPixmapCache.insert(cache_key, pixmap)
    return pixmap


def tinted_icon(source: str, size: int, tint, *, stroke_width=None, rotate: float = 0) -> QIcon:
    """构造固定色矢量图标。

    Args:
        source: 图标名或 SVG 路径。
        size: 逻辑像素边长。
        tint: 图标着色配置。
        stroke_width: 可选描边宽度。
        rotate: 旋转角度，单位为度。

    Returns:
        可按设备像素比绘制的图标。
    """
    resolved = resolve_icon(source, stroke_width=stroke_width)
    return _resolved_icon(resolved, size, tint, rotate=rotate)


def _resolved_icon(resolved: str, size: int, tint, *, rotate: float = 0) -> QIcon:
    """加载已解析的固定色图标。

    Args:
        resolved: 已解析的资源名。
        size: 逻辑像素边长。
        tint: 图标着色配置。
        rotate: 旋转角度，单位为度。

    Returns:
        已配置的矢量图标。
    """
    return _get_icon(
        resolved,
        size=size,
        color=tint,
        color_light_theme=tint,
        color_dark_theme=tint,
        opacity=1.0,
        rotate=rotate,
    )
