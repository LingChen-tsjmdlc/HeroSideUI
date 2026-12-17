"""复用已加载图标的 DPR 1 静态快照。"""

from hashlib import sha256

from PySide6.QtCore import QSize, QThread
from PySide6.QtGui import QPixmapCache
from PySide6.QtWidgets import QApplication
from pyside_iconify import NoApplicationError, WrongThreadError, get_default_config, get_icon_data

from . import IconNotFoundError, get_icon


def static_pixmap(resolved: str, size: int, tint):
    """按已解析资源、尺寸、颜色与默认配置复用快照。

    Args:
        resolved: 资源边界已经解析的图标名。
        size: 逻辑像素边长。
        tint: 原入口已经解析的图标颜色。

    Returns:
        独立返回的 DPR 1 静态 QPixmap。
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
        signature = repr((resolved, data, size, tint, get_default_config()))
        cache_key = "HeroSideUI/static-icon/" + sha256(signature.encode("utf-8")).hexdigest()
        cached = QPixmapCache.find(cache_key)
        if cached is not None:
            return cached
    icon = get_icon(
        resolved, size=size, color=tint, color_light_theme=tint, color_dark_theme=tint, opacity=1.0
    )
    pixmap = icon.pixmap(QSize(size, size), 1.0)
    if cache_key is not None:
        QPixmapCache.insert(cache_key, pixmap)
    return pixmap
