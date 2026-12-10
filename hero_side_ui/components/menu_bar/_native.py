"""把窗口菜单交给 macOS 的原生菜单栏。"""

from functools import partial

from PySide6.QtCore import QObject, QPoint, QTimer
from PySide6.QtWidgets import QMenu, QMenuBar, QWidget

from ..context_menu._native import NativeMenuBuilder


class NativeMenuBar(QObject):
    """管理一个窗口所属的原生 QMenuBar 和菜单状态。"""

    def __init__(self, owner):
        """创建延迟更新器。

        Args:
            owner: 提供分类和菜单模型的 MenuBar。
        """
        super().__init__(owner)
        self._owner = owner
        self._bar = None
        self._open_key = None
        self._menus = {}
        self._dirty = set()
        self._update = QTimer(self, singleShot=True, interval=0)
        self._update.timeout.connect(self._sync)
        self._close = QTimer(self, singleShot=True, interval=0)
        self._close.timeout.connect(lambda: self._owner._set_active(None))

    def attach(self):
        """把桥接栏挂到当前宿主窗口，避免注册进程级菜单。"""
        if self._bar is not None or self._owner.isWindow():
            return
        # 若应用禁用了 Qt 默认原生菜单，显式开启后用重新挂载触发窗口绑定。
        staging = QWidget(self._owner)
        bar = QMenuBar(staging)
        bar.setNativeMenuBar(True)
        bar.setParent(self._owner)
        bar.hide()
        staging.deleteLater()
        self._bar = bar
        self._dirty.update(self._owner._groups)
        self._sync()

    def detach(self):
        """移除宿主窗口上的菜单并停止已排队的更新。"""
        self._update.stop()
        self._close.stop()
        self._open_key = None
        self._dirty.clear()
        if self._bar is not None:
            bar, self._bar = self._bar, None
            self._menus.clear()
            # 立即解除窗口绑定，避免延迟析构覆盖同一窗口的新菜单栏。
            bar.setNativeMenuBar(False)
            bar.hide()
            bar.deleteLater()
        self._owner._set_active(None)

    def refresh(self, key=None):
        """将同轮事件循环的多次数据变更合成一次原生更新。

        Args:
            key: 变化的分类键，None 表示更新整条菜单栏。
        """
        if self._bar is not None:
            self._dirty.update(self._owner._groups if key is None else (key,))
            self._update.start()

    def _sync(self):
        """同步已关闭的菜单，保留 AppKit 正在跟踪的动作。"""
        if self._bar is None or self._open_key is not None:
            return
        if list(self._menus) != list(self._owner._groups):
            for key, native in self._menus.items():
                self._bar.removeAction(native.menuAction())
                if key not in self._owner._groups:
                    native.deleteLater()
            self._menus = {
                key: self._menus.get(key) or self._new_menu(key) for key in self._owner._groups
            }
            for native in self._menus.values():
                self._bar.addMenu(native)
        for key, group in self._owner._groups.items():
            native = self._menus[key]
            native.setTitle(group.label.replace("&", "&&"))
            native.setEnabled(self._owner._group_available(key))
            if key in self._dirty:
                self._sync_items(key, native)
        self._dirty.intersection_update(self._owner._groups)

    def _new_menu(self, key):
        """创建能随窗口长期复用的分类菜单。

        Args:
            key: 分类键。

        Returns:
            新的 Qt 分类菜单。
        """
        native = QMenu(self._owner._groups[key].label.replace("&", "&&"), self._bar)
        native.aboutToShow.connect(partial(self._opening, key, native))
        native.aboutToHide.connect(partial(self._closing, key, native))
        return native

    def _sync_items(self, key, native):
        """同步分类动作，并保留调用方对勾选的最终决定。

        Args:
            key: 项目所属分类。
            native: Qt 分类菜单。
        """
        self._dirty.discard(key)
        menu = self._owner.menu(key)
        self._fill(native, menu, on_action=partial(self._dispatch, key, menu))

    def _dispatch(self, key, menu, item):
        """将原生激活投递给仍由该分类持有的模型。

        Args:
            key: 分类键。
            menu: 创建 QAction 时对应的菜单模型。
            item: 被激活的命令键。
        """
        if self._owner._menus.get(key) is menu and self._owner._group_available(key):
            menu._activate(item)
            self.refresh(key)

    def _opening(self, key, native):
        """同步打开前回调对即将显示的菜单所做的变更。

        Args:
            key: 展开的分类键。
            native: 对应的 Qt 菜单。
        """
        if self._menus.get(key) is not native or key not in self._owner._groups:
            return
        self._open_key = key
        self._close.stop()
        menu = self._owner.menu(key)
        menu.about_to_show.emit(QPoint())
        if self._menus.get(key) is native and key in self._owner._groups:
            if key in self._dirty:
                self._sync_items(key, native)
            self._owner._set_active(key)

    def _closing(self, key, native):
        """在本次原生跟踪结束后恢复空闲状态。

        Args:
            key: 即将关闭的分类键。
            native: 发出关闭信号的 Qt 菜单。
        """
        if self._open_key == key and self._menus.get(key) is native:
            self._open_key = None
            # AppKit 可能马上打开相邻分类，也可能随后才派发当前动作。
            self._close.start()
            if self._dirty:
                self._update.start()

    @staticmethod
    def _fill(native, menu, *, on_action=None):
        """把 ContextMenu 模型投影成原生动作。

        Args:
            native: 目标原生菜单。
            menu: 提供节点、选择状态和动作处理的控制器。
            on_action: 可选的原生动作回调，默认由菜单处理。
        """
        old_submenus = [action.menu() for action in native.actions() if action.menu() is not None]
        native.clear()
        for submenu in old_submenus:
            submenu.deleteLater()
        NativeMenuBuilder(on_action or menu._activate, menu_bar=True).populate(
            native, menu._entries, checkable=menu._selection_mode != "none"
        )
