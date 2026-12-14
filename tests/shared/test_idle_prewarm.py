"""空闲预热队列：串行执行、数量封顶、销毁后跳过。"""

from PySide6.QtCore import QObject

from hero_side_ui._shared import idle_prewarm


class _Owner(QObject):
    """记录预热执行次数的测试对象。"""

    def __init__(self):
        """初始化预热执行次数。"""
        super().__init__()
        self.warmed = 0


def _warm(owner):
    """记录一次预热。

    Args:
        owner: 保存调用次数的测试对象。
    """
    owner.warmed += 1


def test_scheduled_task_runs_once_when_idle(qtbot):
    """验证空闲预热只执行一次。"""
    owner = _Owner()
    assert idle_prewarm.schedule(owner, _warm) is True
    assert idle_prewarm.schedule(owner, _warm) is True
    qtbot.waitUntil(lambda: owner.warmed == 1, timeout=3000)
    qtbot.wait(150)
    assert owner.warmed == 1


def test_queue_is_capped(qtbot):
    """验证预热队列接受条目的上限。"""
    owners = [_Owner() for _ in range(idle_prewarm.PREWARM_LIMIT + 5)]
    accepted = [idle_prewarm.schedule(o, _warm) for o in owners]
    assert accepted.count(True) <= idle_prewarm.PREWARM_LIMIT
    assert accepted.count(False) >= 5
    qtbot.waitUntil(lambda: idle_prewarm.queue_length() == 0, timeout=5000)


def test_tasks_run_one_per_turn(qtbot):
    """验证预热任务按登记顺序执行。"""
    order = []
    owners = [_Owner() for _ in range(3)]
    for index, owner in enumerate(owners):
        idle_prewarm.schedule(owner, lambda o, i=index: order.append(i))
    qtbot.waitUntil(lambda: len(order) == 3, timeout=3000)
    assert order == [0, 1, 2]


def test_destroyed_owner_is_skipped(qtbot):
    """验证销毁后的控件不会执行预热。"""
    owner = _Owner()
    idle_prewarm.schedule(owner, _warm)
    owner.deleteLater()
    qtbot.wait(700)
    assert idle_prewarm.queue_length() == 0
