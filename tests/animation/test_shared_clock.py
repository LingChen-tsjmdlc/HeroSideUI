"""覆盖循环时钟的合并重绘、可见性与原生过渡兼容。"""

from PySide6.QtCore import QAbstractAnimation, QObject, QParallelAnimationGroup
from PySide6.QtWidgets import QWidget
from shiboken6 import delete

from hero_side_ui.animation import LoopDriver, tween_value
from hero_side_ui.animation._clock import AnimationClock


class CountingWidget(QWidget):
    """统计共享时间源提交的更新。"""

    def update(self, *args):
        """累加更新次数并转交 Qt。

        Args:
            *args: Qt 更新区域参数。
        """
        self.updates = getattr(self, "updates", 0) + 1
        super().update(*args)


def test_loop_clock_coalesces_updates_and_stops_idle(qtbot):
    """同一宿主两个循环只提交一次更新，隐藏后时钟停止。"""
    owner = CountingWidget()
    qtbot.addWidget(owner)
    first = LoopDriver(owner, duration=200)
    second = LoopDriver(owner, duration=400)
    owner.show()
    first.start()
    second.start()
    clock = AnimationClock.instance()
    assert first.is_running() and second.is_running()
    owner.updates = 0
    first._started_at -= 0.05
    second._started_at -= 0.05
    clock._advance()
    assert owner.updates == 1
    assert first.value() > second.value() > 0
    owner.hide()
    assert not first.is_running() and not second.is_running()
    assert not clock._timer.isActive()
    owner.show()
    assert first.is_running() and first.value() == 0
    first.stop()
    second.stop()


def test_loop_survives_external_parent_owner_deletion(qtbot):
    """独立父对象中的驱动在宿主销毁时取消订阅。"""
    parent = QObject()
    owner = QWidget()
    owner.show()
    driver = LoopDriver(owner, parent=parent)
    driver.start()
    delete(owner)
    assert not driver.is_running()
    assert id(driver) not in AnimationClock.instance()._active
    delete(parent)


def test_tween_handle_retains_native_qt_state_and_group(qtbot):
    """公开过渡句柄的原生状态与 Python 状态一致，可交给动画组。"""
    owner = QObject()
    values = []
    anim = tween_value(owner, "motion", 0.0, 1.0, values.append, duration=500)
    assert QAbstractAnimation.state(anim) == anim.state() == anim.State.Running
    anim.pause()
    assert QAbstractAnimation.state(anim) == anim.State.Paused
    anim.setCurrentTime(100)
    assert values[-1] > 0
    anim.resume()
    assert QAbstractAnimation.state(anim) == anim.State.Running
    anim.stop()
    group = QParallelAnimationGroup(owner)
    group.addAnimation(anim)
    group.start()
    assert QAbstractAnimation.state(anim) == anim.State.Running
    group.stop()


def test_many_loops_share_one_visibility_filter(qtbot):
    """增加循环数量时，每个宿主保留一份可见性过滤器。"""
    from hero_side_ui.animation.loop import _LoopVisibility

    owner = QWidget()
    qtbot.addWidget(owner)
    drivers = [LoopDriver(owner) for _ in range(100)]
    assert len(owner.findChildren(_LoopVisibility)) == 1
    owner.show()
    for driver in drivers:
        driver.start()
    owner.hide()
    assert all(not driver.is_running() for driver in drivers)
    assert not AnimationClock.instance()._timer.isActive()


def test_zero_duration_loop_settles_without_timer(qtbot):
    """零时长循环应用终态并保持时间源空闲。"""
    owner = QWidget()
    qtbot.addWidget(owner)
    owner.show()
    driver = LoopDriver(owner, duration=0)
    driver.start()
    assert driver.value() == 1.0
    assert not driver.is_running()


def test_single_transition_uses_shared_time_without_native_double_advance(qtbot, monkeypatch):
    """原生推进和共享推进在同一时刻得到相同进度。"""
    from hero_side_ui.animation import _transition

    owner = QObject()
    values = []
    animation = tween_value(owner, "motion", 0.0, 1.0, values.append, duration=500)
    clock = AnimationClock.instance()
    clock._timer.stop()
    animation._started_at = 10.0
    monkeypatch.setattr(_transition, "perf_counter", lambda: 10.05)
    animation._advance(10.05)
    assert animation.currentTime() == 50
    value = values[-1]
    QAbstractAnimation.setCurrentTime(animation, 66)
    assert animation.currentTime() == 50
    assert values[-1] == value
    animation.setCurrentTime(120)
    animation._advance(10.06)
    assert animation.currentTime() == 130
    animation.stop()


def test_shared_transition_reverse_pause_and_completion(qtbot, monkeypatch):
    """反向接管、暂停恢复与完成保留原生状态和通道清理。"""
    from hero_side_ui.animation import _transition

    owner = QObject()
    values, finished = [], []
    animation = tween_value(
        owner,
        "motion",
        0.0,
        1.0,
        values.append,
        duration=500,
        on_finished=lambda: finished.append(True),
    )
    clock = AnimationClock.instance()
    clock._timer.stop()
    monkeypatch.setattr(_transition, "perf_counter", lambda: 10.0)
    animation.setCurrentTime(200)
    animation.setDirection(animation.Direction.Backward)
    animation._advance(10.05)
    assert animation.currentTime() == 150
    animation.pause()
    assert id(animation) not in clock._active
    monkeypatch.setattr(_transition, "perf_counter", lambda: 11.0)
    animation.resume()
    animation._advance(11.15)
    assert values[-1] == 0.0
    assert owner.motion is None
    assert finished == [True]
    assert id(animation) not in clock._active


def test_shared_transition_group_uses_group_time(qtbot):
    """动画交给原生组后取消独立共享推进。"""
    owner = QObject()
    animation = tween_value(owner, "motion", 0.0, 1.0, lambda value: None, duration=500)
    animation.stop()
    group = QParallelAnimationGroup(owner)
    group.addAnimation(animation)
    group.start()
    group.pause()
    group.setCurrentTime(120)
    assert animation.currentTime() == 120
    assert id(animation) not in AnimationClock.instance()._active
    group.stop()


def test_shared_transition_owner_deletion_removes_subscription(qtbot):
    """宿主销毁后共享时钟不再持有过渡。"""
    owner = QObject()
    animation = tween_value(owner, "motion", 0.0, 1.0, lambda value: None, duration=500)
    clock = AnimationClock.instance()
    delete(owner)
    clock._advance()
    assert id(animation) not in clock._active


def test_shared_transition_reentrant_replacement_keeps_new_channel(qtbot):
    """共享帧回调中发出新动画时，旧动画退出且保留新通道。"""
    owner = QObject()
    values = []
    replacement = []

    def step(value):
        """在首次非零进度接管动画通道。

        Args:
            value: 旧动画本帧的插值进度。
        """
        values.append(value)
        if value > 0 and not replacement:
            replacement.append(
                tween_value(owner, "motion", value, 0.0, lambda value: None, duration=500)
            )

    animation = tween_value(owner, "motion", 0.0, 1.0, step, duration=500)
    clock = AnimationClock.instance()
    clock._timer.stop()
    animation._advance(animation._started_at + 0.1)
    assert owner.motion is replacement[0]
    assert id(animation) not in clock._active
    assert id(replacement[0]) in clock._active
    replacement[0].stop()
    delete(owner)


def test_shared_transition_callback_can_delete_owner(qtbot):
    """共享推进中的值回调销毁宿主后安全撤销订阅。"""
    owner = QObject()

    def step(value):
        """在首次非零进度销毁宿主。

        Args:
            value: 动画本帧的插值进度。
        """
        if value > 0:
            delete(owner)

    animation = tween_value(owner, "motion", 0.0, 1.0, step, duration=500)
    clock = AnimationClock.instance()
    clock._timer.stop()
    animation._advance(animation._started_at + 0.1)
    clock._advance()
    assert id(animation) not in clock._active


def test_instant_label_state_keeps_animation_unallocated(qtbot):
    """初始标签状态保留回调，播放时才分配共享动画。"""
    from hero_side_ui.animation import LabelFloatAnimation

    values = []
    driver = LabelFloatAnimation(values.append, duration=100)
    driver.set_state(True, animate=False)
    assert values == [1.0]
    assert not driver.is_animating
    assert driver._animation is None
    driver.fall_down()
    assert driver.is_animating
    assert driver._animation.duration() == 100
    driver.set_state(False, animate=False)
    assert values[-1] == 0.0
    assert not driver.is_animating
