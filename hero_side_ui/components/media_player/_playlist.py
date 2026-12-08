"""音频播放列表的曲目数据与校验。"""

from collections.abc import Iterable
from dataclasses import dataclass
from os import PathLike

from PySide6.QtCore import QUrl
from PySide6.QtGui import QImage, QPixmap

from ..._shared.media.controller import _source_url


@dataclass(frozen=True, slots=True)
class AudioTrack:
    """描述播放列表中的一首曲目。

    Attributes:
        key: 在当前列表内唯一、非空的键。重排或修改显示信息时沿用原键。
        source: 本地路径、URL 字符串或 QUrl。
        title: 曲目标题。
        description: 曲目描述。
        cover: 封面路径、图片 URL、QPixmap 或 QImage。
    """

    key: str
    source: str | PathLike[str] | QUrl
    title: str | None = None
    description: str | None = None
    cover: str | PathLike[str] | QPixmap | QImage | None = None


def checked_playlist(tracks: Iterable[AudioTrack]) -> tuple[AudioTrack, ...]:
    """在修改播放状态前一次性校验曲目。

    Args:
        tracks: 按播放顺序给出的曲目。

    Returns:
        校验后的曲目元组。

    Raises:
        TypeError: 有元素不是 AudioTrack，或曲目字段类型无效。
        ValueError: 有空键、重复键或无效来源。
    """
    snapshot = tuple(tracks)
    keys: set[str] = set()
    for track in snapshot:
        if not isinstance(track, AudioTrack):
            raise TypeError("播放列表中的元素必须是 AudioTrack")
        if not isinstance(track.key, str) or not track.key.strip() or track.key in keys:
            raise ValueError(f"播放列表的曲目键为空或重复：{track.key!r}")
        if not isinstance(track.source, (str, PathLike, QUrl)):
            raise TypeError(f"曲目来源必须是路径或 URL：{track.key!r}")
        url = _source_url(track.source)
        if url.isEmpty() or not url.isValid():
            raise ValueError(f"曲目来源为空或无效：{track.key!r}")
        if any(
            value is not None and not isinstance(value, str)
            for value in (track.title, track.description)
        ):
            raise TypeError(f"曲目标题和描述必须是字符串：{track.key!r}")
        if track.cover is not None and not isinstance(
            track.cover, (str, PathLike, QPixmap, QImage)
        ):
            raise TypeError(f"曲目封面必须是图片来源：{track.key!r}")
        keys.add(track.key)
    return snapshot


def track_index(tracks: tuple[AudioTrack, ...], key: str | None) -> int | None:
    """查找稳定曲目键在给定顺序中的索引。

    Args:
        tracks: 待查询的有序曲目。
        key: 目标键，None 表示未指定。

    Returns:
        从零开始的索引，曲目不存在时返回 None。
    """
    return next((index for index, track in enumerate(tracks) if track.key == key), None)
