"""独立离屏进程中检查浮层和 Toast 快照是否保留宿主的实际分辨率。"""

from __future__ import annotations

import json

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

from hero_side_ui import HeroSideUIProvider, Toast
from hero_side_ui.animation import PixmapScaleProxy
from hero_side_ui.components.image._blurred import BlurredImage


def _describe(widget, pixmap) -> dict:
    """同时记录逻辑尺寸、物理尺寸与 DPR，避免只检查截图不为空。"""
    return {
        "widget_size": [widget.width(), widget.height()],
        "widget_dpr": widget.devicePixelRatioF(),
        "pixmap_size": [pixmap.width(), pixmap.height()],
        "pixmap_dpr": pixmap.devicePixelRatioF(),
    }


def render_snapshots(app: QApplication) -> dict:
    """抓取共享缩放代理及 Toast 的真实快照，不弹出原生桌面窗口。"""
    owner = QWidget()
    owner.resize(137, 83)
    layout = QVBoxLayout(owner)
    label = QLabel("Snapshot", owner)
    layout.addWidget(label)
    owner.show()
    app.processEvents()
    proxy = PixmapScaleProxy(owner, lambda: label, lambda: 0.9)
    proxy.begin()
    proxy_report = _describe(owner, proxy.pixmap())
    proxy.end()
    toast = Toast(title="Snapshot", shadow="none", timeout=0, disable_animation=True)
    toast.resize(333, 91)
    toast.show()
    app.processEvents()
    toast.set_opacity(0.5)
    toast_report = _describe(toast, toast._fade_pixmap)
    toast.set_opacity(1.0)
    toast.close()
    blurred = BlurredImage()
    initial_radius = blurred._blur.blurRadius()
    blurred.set_blur_amount(1.7)
    blur_report = {
        "widget_dpr": blurred.devicePixelRatioF(),
        "initial_radius": initial_radius,
        "updated_radius": blurred._blur.blurRadius(),
    }
    blurred.close()
    owner.close()
    return {"proxy": proxy_report, "toast": toast_report, "blurred_image": blur_report}


if __name__ == "__main__":
    application = QApplication([])
    HeroSideUIProvider.setup(application, theme="light")
    print(json.dumps(render_snapshots(application)))
