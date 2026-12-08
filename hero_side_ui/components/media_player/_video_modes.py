"""管理视频的软件全屏、系统全屏与临时窗口。"""

import sys

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QVBoxLayout, QWidget

from ..window import Window
from ._video_options import VideoIconButton

_PIP_TITLE_BAR_HEIGHT = 24


class PlaybackWindow(QWidget):
    """由播放器接管关闭和恢复的临时窗口。"""

    close_requested = Signal()

    def closeEvent(self, event):
        """把系统关闭请求交还给播放器。

        Args:
            event: Qt 关闭事件。
        """
        event.ignore()
        self.close_requested.emit()


class PictureInPictureWindow(Window):
    """复用 HeroSideUI 标题栏和系统边框的可置顶视频小窗。"""

    closed = Signal()
    return_requested = Signal()

    def __init__(self, *, theme: str, system: str | None = None):
        """创建带关闭按钮且允许调整大小的画中画。

        Args:
            theme: 窗口主题。
            system: 主窗口所在的窗口样式，None 使用当前平台样式。
        """
        super().__init__(
            system=system,
            show_minimize=False,
            show_maximize=False,
            show_close=True,
            title_bar_height=_PIP_TITLE_BAR_HEIGHT,
            width=320,
            height=180 + _PIP_TITLE_BAR_HEIGHT,
            min_width=192,
            min_height=138,
            theme=theme,
        )
        self.setWindowTitle("画中画")
        # macOS 工具窗口属于浮动面板，普通窗口类型支持恢复普通叠放。
        if sys.platform != "darwin":
            self.setWindowFlag(Qt.WindowType.Tool)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        button_style = {
            "side": 20,
            "theme": theme,
            "disable_animation": True,
            "show_tooltip": False,
        }
        self._pin = VideoIconButton("取消置顶", "lucide:pin", **button_style)
        self._return_button = VideoIconButton(
            "退出画中画并返回播放器", "tabler:picture-in-picture-off", **button_style
        )
        self._pin.setCheckable(True)
        self._pin.setChecked(True)
        self._pin.toggled.connect(self._set_pinned)
        self._return_button.clicked.connect(self.return_requested)
        actions = QWidget()
        layout = QHBoxLayout(actions)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(self._pin)
        layout.addWidget(self._return_button)
        self.set_right(actions)

    def _set_pinned(self, pinned: bool):
        """切换系统置顶并恢复当前窗口的位置与大小。

        Args:
            pinned: True 开启系统置顶，False 恢复普通窗口层级。
        """
        self._pin.set_symbol(
            "lucide:pin" if pinned else "lucide:pin-off",
            label="取消置顶" if pinned else "置顶",
        )
        bounds = self.geometry()
        visible = self.isVisible()
        # Qt 更改顶层窗口标志时会暂时隐藏窗口，需恢复先前的显示状态。
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, pinned)
        self.setGeometry(bounds)
        if visible:
            self.show()

    def closeEvent(self, event):
        """保留 Window 的关闭流程，再同步播放器状态。

        Args:
            event: Qt 关闭事件。
        """
        super().closeEvent(event)
        if event.isAccepted():
            self.closed.emit()

    def dispose(self):
        """隐藏独立窗口并释放资源，供播放会话销毁时调用。"""
        self.hide()
        self.deleteLater()


class VideoModes(QObject):
    """在切换全屏时移动同一个呈现面并保留原来的布局。"""

    changed = Signal(str)

    def __init__(self, owner: QWidget, view: QWidget):
        """记录播放器及其内嵌的呈现面。

        Args:
            owner: 播放器 QWidget。
            view: 可移入临时容器的画面和控制条。
        """
        super().__init__(owner)
        self._owner = owner
        self._view = view
        self._mode = "normal"
        self._host: QWidget | None = None
        self._container: PlaybackWindow | None = None
        owner.destroyed.connect(self._dispose)

    def mode(self) -> str:
        """读取当前全屏状态。

        Returns:
            normal、software 或 system。
        """
        return self._mode

    def set_mode(self, mode: str):
        """把现有画面切换到目标容器。

        Args:
            mode: normal、software 或 system。
        """
        if mode == self._mode:
            return
        self._restore()
        self._mode = mode
        if mode != "normal":
            host = self._owner.window()
            if mode == "software":
                if isinstance(host, Window):
                    host = host.content_widget()
                elif isinstance(host, QMainWindow) and host.centralWidget() is not None:
                    host = host.centralWidget()
                flags = Qt.WindowType.Widget
            else:
                flags = Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint
            container = PlaybackWindow(host, flags)
            container.setWindowTitle("视频全屏")
            layout = QVBoxLayout(container)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(self._view)
            self._host, self._container = host, container
            host.installEventFilter(self)
            container.close_requested.connect(self.restore)
            if mode == "software":
                container.setGeometry(host.rect())
                container.show()
                container.raise_()
            else:
                container.showFullScreen()
            self._view.show()
        self.changed.emit(mode)

    def restore(self):
        """恢复内嵌布局。"""
        self.set_mode("normal")

    def _restore(self):
        """归还画面后，再销毁临时容器。"""
        if self._container is None:
            return
        self._host.removeEventFilter(self)
        container = self._container
        self._host = self._container = None
        self._owner.layout().addWidget(self._view)
        self._view.show()
        container.hide()
        container.deleteLater()

    def _dispose(self):
        """同步销毁已挂到其他窗口上的画面容器。"""
        if self._container is not None:
            self._container.hide()
            self._container.deleteLater()
            self._container = self._host = None

    def eventFilter(self, watched, event):
        """在应用内容区大小变化或关闭时同步临时容器。

        Args:
            watched: 观察的主窗口或内容区。
            event: Qt 事件。

        Returns:
            是否拦截该事件。
        """
        if watched is self._host and self._container is not None:
            if event.type() == QEvent.Type.Resize and self._mode == "software":
                self._container.setGeometry(self._host.rect())
            elif event.type() in (QEvent.Type.Close, QEvent.Type.Hide):
                self.restore()
        return False
