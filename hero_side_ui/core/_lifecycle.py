"""通过弱引用登记并释放组件持有的应用级设施。"""

from weakref import WeakMethod

_hooks: set[WeakMethod] = set()


def register_release(callback) -> None:
    """登记可重复执行的实例释放方法。

    Args:
        callback: 绑定到实例的幂等方法；登记不会延长实例生命周期。
    """
    _hooks.add(WeakMethod(callback))


def release_all() -> None:
    """执行仍有效的释放方法，并保留后续可复用的登记。"""
    for ref in tuple(_hooks):
        callback = ref()
        if callback is None:
            _hooks.discard(ref)
        else:
            callback()
