"""轮播测试的宿主窗口、动画和合成输入辅助函数。"""

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QEnterEvent, QMouseEvent
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from tests._waits import flush


def _show(qtbot, carousel, *, trailing=None):
    """把组件装入可缩放的宿主窗口。

    Args:
        qtbot: 负责回收窗口的 pytest-qt 夹具。
        carousel: 要显示的轮播控件。
        trailing: 放在轮播下方的可选控件。

    Returns:
        已经显示并完成初次布局的宿主窗口。
    """
    host = QWidget()
    qtbot.addWidget(host)
    layout = QVBoxLayout(host)
    layout.addWidget(carousel, 1)
    if trailing is not None:
        layout.addWidget(trailing)
    host.resize(420, 280)
    host.show()
    flush(qtbot)
    return host


def _finish(qtbot, carousel):
    """直接推进当前动画到末尾。

    Args:
        qtbot: 用于处理已提交事件的 pytest-qt 夹具。
        carousel: 具有活动切页动画的轮播。
    """
    animate = carousel._motion
    assert animate is not None
    animate.setCurrentTime(animate.duration())
    flush(qtbot)


def _in_view(page, view):
    """读取页面在轮播视口内的坐标。

    Args:
        page: 待测量的页面。
        view: 作为坐标参照的视口。

    Returns:
        页面在视口坐标系中的矩形。
    """
    return QRect(page.mapTo(view, QPoint()), page.size())


def _pointer(receiver, kind, position):
    """向 Qt 派发合成指针事件。

    Args:
        receiver: 接收事件的 Qt 控件。
        kind: 鼠标按下、移动或松开的事件类型。
        position: 相对于接收控件的鼠标位置。
    """
    left = Qt.MouseButton.LeftButton
    none = Qt.MouseButton.NoButton
    event = QMouseEvent(
        kind,
        QPointF(position),
        QPointF(receiver.mapToGlobal(position)),
        none if kind == QEvent.Type.MouseMove else left,
        none if kind == QEvent.Type.MouseButtonRelease else left,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(receiver, event)


def _hover(carousel, entered):
    """合成进入或离开事件，无需移动系统指针。

    Args:
        carousel: 接收悬停事件的轮播。
        entered: 是否模拟指针进入轮播。
    """
    event = QEnterEvent(QPointF(), QPointF(), QPointF()) if entered else QEvent(QEvent.Type.Leave)
    QApplication.sendEvent(carousel, event)
