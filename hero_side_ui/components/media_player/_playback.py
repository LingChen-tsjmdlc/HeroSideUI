"""共享播放器的公开播放、定位和音量 API。"""

from PySide6.QtCore import QUrl

from ..._shared.media import MediaController


class PlaybackApi:
    """把 QWidget 播放器的常用操作委托给共享控制器。"""

    _controller: MediaController

    def source(self) -> QUrl:
        """读取当前媒体源。

        Returns:
            当前媒体的 QUrl，未加载时为空。
        """
        return self._controller.source()

    def play(self):
        """开始播放或在当前位置继续。"""
        self._controller.play()

    def pause(self):
        """暂停播放。"""
        self._controller.pause()

    def stop(self):
        """停止并重置播放位置。"""
        self._controller.stop()

    def toggle_playback(self):
        """按当前状态切换播放或暂停。"""
        self._controller.toggle_playback()

    def is_playing(self) -> bool:
        """读取播放状态。

        Returns:
            正在播放时为 True。
        """
        return self._controller.is_playing()

    def is_seekable(self) -> bool:
        """读取当前媒体的定位能力。

        Returns:
            支持定位时为 True。
        """
        return self._controller.is_seekable()

    def position(self) -> int:
        """读取当前位置。

        Returns:
            已播毫秒数。
        """
        return self._controller.position()

    def duration(self) -> int:
        """读取媒体时长。

        Returns:
            总毫秒数，未知时为 0。
        """
        return self._controller.duration()

    def seek(self, position: int):
        """在支持定位时跳到指定位置。

        Args:
            position: 从媒体开始计的毫秒数。
        """
        self._controller.seek(position)

    def volume(self) -> float:
        """读取当前设定音量。

        Returns:
            0 到 1 的音量。
        """
        return self._controller.volume()

    def set_volume(self, volume: float):
        """改变设定音量。

        Args:
            volume: 0 到 1 的音量。
        """
        self._controller.set_volume(volume)

    def is_muted(self) -> bool:
        """读取静音状态。

        Returns:
            静音时为 True。
        """
        return self._controller.is_muted()

    def set_muted(self, muted: bool):
        """设置静音并保留设定音量。

        Args:
            muted: 是否静音。
        """
        self._controller.set_muted(muted)

    def rate(self) -> float:
        """读取当前播放速度。

        Returns:
            播放倍速，1 为原速。
        """
        return self._controller.rate()

    def set_rate(self, rate: float):
        """改变播放速度。

        Args:
            rate: 正的有限倍速。
        """
        self._controller.set_rate(rate)
