"""在静态位图覆盖的控件树中协调动画与直接绘制。"""

from typing import ClassVar
from weakref import WeakSet, ref

from PySide6.QtCore import QCoreApplication, QObject, QPropertyAnimation
from PySide6.QtWidgets import QGraphicsEffect, QWidget
from shiboken6 import isValid


class StaticPaintCache(QGraphicsEffect):
    """仅在整个绘制源空闲时启用的图形效果。"""

    _installed: ClassVar[WeakSet] = WeakSet()

    def __init__(self, widget: QWidget):
        """为已开始播放的子件同步初始状态。

        Args:
            widget: 将要安装缓存的源控件。
        """
        super().__init__(widget)
        self._installed.add(self)
        self._playing = set()
        # 首次显示、重新挂载或替换禁用态效果时，动画可能早于缓存启动。
        clock = getattr(QCoreApplication.instance(), "_hs_animation_clock", None)
        if clock is not None and clock._active:
            for child in widget.findChildren(QObject):
                if id(child) in clock._active:
                    self._pause_for(child)

    @classmethod
    def animation_started(cls, driver: QObject) -> None:
        """仅在动画开始时定位覆盖目标的缓存，不在逐帧回调中遍历。

        Args:
            driver: 共享时钟登记的单次过渡或循环驱动。
        """
        if not cls._installed:
            return
        if isinstance(driver, QPropertyAnimation):
            node = driver.targetObject()
        elif hasattr(driver, "_owner_ref"):
            node = driver._owner_ref()
        else:
            node = driver.parent()
        while node is not None and isValid(node):
            if isinstance(node, QWidget):
                effect = node.graphicsEffect()
                if isinstance(effect, cls):
                    effect._pause_for(driver)
                if node.isWindow():
                    break
            node = node.parent()

    def _pause_for(self, driver: QObject) -> None:
        """为每个并行动画保留独立标记，销毁或停止时释放。

        Args:
            driver: 影响当前绘制源的动画。
        """
        key = id(driver)
        if key in self._playing:
            return
        if not self._playing and not self.isEnabled():
            return
        self._playing.add(key)
        self.setEnabled(False)
        cache = ref(self)

        def resume():
            """移除本次播放标记，最后一个动画结束时恢复缓存。"""
            effect = cache()
            if effect is not None and isValid(effect):
                effect._playing.discard(key)
                if not effect._playing:
                    effect.setEnabled(True)

        handles = getattr(driver, "_paint_cache_handles", None)
        if handles is None:
            handles = driver._paint_cache_handles = []
        handles.append((driver.destroyed.connect(resume), resume))

    @staticmethod
    def animation_stopped(driver: QObject) -> None:
        """最后一个动画停止后才允许缓存重新取样。

        Args:
            driver: 已停止、暂停或被替换的动画。
        """
        handles = getattr(driver, "_paint_cache_handles", None)
        if handles:
            driver._paint_cache_handles = []
            for connection, resume in handles:
                if isValid(driver):
                    QObject.disconnect(connection)
                resume()
