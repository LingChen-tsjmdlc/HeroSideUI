"""验证应用级释放钩子不会延长上层对象的生命周期。"""

import gc
import weakref

from hero_side_ui.core import HeroSideUIProvider
from hero_side_ui.core._lifecycle import register_release, release_all


class Listener:
    """记录释放调用次数的测试对象。"""

    def __init__(self):
        """初始化释放调用计数。"""
        self.calls = 0

    def release(self):
        """记录一次应用级释放调用。"""
        self.calls += 1


def test_duplicate_registration_does_not_duplicate_release():
    listener = Listener()
    register_release(listener.release)
    register_release(listener.release)
    release_all()
    assert listener.calls == 1


def test_release_registration_does_not_keep_owner_alive():
    listener = Listener()
    register_release(listener.release)
    reference = weakref.ref(listener)
    del listener
    gc.collect()
    assert reference() is None
    release_all()


def test_provider_teardown_releases_registered_facilities(qapp):
    listener = Listener()
    register_release(listener.release)
    HeroSideUIProvider.teardown()
    HeroSideUIProvider.teardown()
    assert listener.calls == 2
