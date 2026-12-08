"""复用 Button 样式并在播放与暂停轮廓间做弹簧形变。"""

import math

from PySide6.QtCore import QEasingCurve
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QWidget

from ..._shared.media.play_pause_glyph import play_pause_icon
from ...animation import tween_value
from ...animation.spring import spring_displacement
from ..button import Button


class PlayPauseButton(Button):
    """用两个四边形绘制可打断的播放和暂停图标。"""

    def __init__(
        self,
        *,
        icon_size: int = 18,
        stroke_width: float = 1.5,
        playing: bool = False,
        stiffness: float = 260,
        damping: float = 26,
        mass: float = 0.9,
        duration_ms: int = 400,
        show_tooltip: bool = True,
        disable_animation: bool = False,
        theme: str = "auto",
        parent: QWidget | None = None,
    ):
        """创建可按弹簧参数定制的按钮。

        Args:
            icon_size: 图标边长，单位为逻辑像素。
            stroke_width: 24 × 24 图标坐标系中的描边宽度。
            playing: 当前是否正在播放，决定按钮展示的下一步操作。
            stiffness: 弹簧刚度。
            damping: 阻尼系数。
            mass: 弹簧质量。
            duration_ms: 最长过渡时间，0 表示立即更新。
            show_tooltip: 是否显示悬浮动作提示。
            disable_animation: 是否关闭图标及 Button 按压动画。
            theme: auto、light 或 dark。
            parent: Qt 父控件。

        Raises:
            ValueError: 弹簧或图标配置无效。
        """
        if not all(math.isfinite(value) and value > 0 for value in (stiffness, mass)):
            raise ValueError("弹簧刚度和质量必须是正的有限数")
        if not all(math.isfinite(value) and value >= 0 for value in (damping, stroke_width)):
            raise ValueError("阻尼与描边宽度必须是非负有限数")
        if duration_ms < 0 or icon_size < 1:
            raise ValueError("图标尺寸和动画时长无效")
        self._pause_fraction = float(playing)
        self._playing = playing
        self._frequency = math.sqrt(stiffness / mass)
        self._damping_ratio = damping / (2 * math.sqrt(stiffness * mass))
        self._duration_ms = duration_ms
        self._stroke_width = stroke_width
        self._show_tooltip = show_tooltip
        self._animate_morph = not disable_animation
        super().__init__(
            color="default",
            variant="flat",
            icon_only=True,
            icon="herosideui--play",
            icon_size=icon_size,
            disable_animation=disable_animation,
            theme=theme,
            parent=parent,
        )
        self._update_action()

    def set_playing(self, playing: bool, *, animated: bool = True):
        """根据播放器状态变形，从当前轮廓开始过渡。

        Args:
            playing: 当前是否正在播放。
            animated: 是否播放形变。
        """
        if self._playing == playing:
            return
        self._playing = playing
        self._update_action()
        initial = self._pause_fraction
        target = float(playing)

        def frame(progress: float):
            """绘制两组对应顶点之间的插值。

            Args:
                progress: 当前动画进度。
            """
            distance = spring_displacement(
                progress * self._duration_ms / 1000, self._frequency, self._damping_ratio
            )
            self._pause_fraction = target + (initial - target) * distance * (1 - progress**6)
            self._refresh_icon()

        tween_value(
            self,
            "_icon_morph",
            0.0,
            1.0,
            frame,
            duration=self._duration_ms,
            easing=QEasingCurve.Type.Linear,
            animated=self._animate_morph and animated and self.isVisible(),
        )

    def _update_action(self):
        """同步提示和屏幕阅读器名称。"""
        action = "暂停" if self._playing else "播放"
        self.setAccessibleName(action)
        if self._show_tooltip:
            self.setToolTip(action)

    def _render_icon(self, size: int, color: str) -> QIcon:
        """根据当前帧绘制抗锯齿图标，并沿用 Button 的状态色。

        Args:
            size: 图标逻辑边长。
            color: Button 当前状态对应的前景色。

        Returns:
            保留设备像素比的原生 QIcon。
        """
        return play_pause_icon(
            size, self.devicePixelRatioF(), color, self._stroke_width, self._pause_fraction
        )
