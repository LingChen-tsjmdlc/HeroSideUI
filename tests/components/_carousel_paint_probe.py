"""在 Windows 真实事件循环中绘制 Carousel 和可按压缩略图。"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from hero_side_ui import HeroSideUIProvider


def main() -> int:
    """启动默认配置的示例，按压缩略图并等待切页完成。

    Returns:
        Qt 事件循环的进程退出码。
    """
    app = QApplication([])
    HeroSideUIProvider.setup(app)
    path = Path(__file__).resolve().parents[2] / "examples" / "carousel" / "demo.py"
    demo_class = runpy.run_path(str(path), run_name="carousel_demo")["CarouselDemo"]
    window = demo_class()
    thumbnail = window.thumbnails[-1]
    pressed = QTimer(window, interval=16)
    transitions = iter(("blur", "scale", "fade", "spring", "custom"))
    window.gallery_autoplay.set_is_selected(False)

    def finish(_index: int) -> None:
        """验证原生视口可以连贯绘制所有模式，最后关闭窗口。

        Args:
            _index: 已经完成切页的页索引。
        """
        if name := next(transitions, None):
            window.transition.set_selected_key(name)
            QTimer.singleShot(0, window, window.preview_transition.click)
        else:
            window.close()
            app.quit()

    def release_when_scaled() -> None:
        """保留真实的按压绘制，确认已经缩小后再释放。"""
        if thumbnail._press_scale.scale_value < 0.995:
            pressed.stop()
            QTest.mouseRelease(thumbnail, Qt.MouseButton.LeftButton)

    def press_thumbnail() -> None:
        """只向缩略图发送 Qt 事件，不移动系统指针。"""
        QTest.mousePress(thumbnail, Qt.MouseButton.LeftButton)
        pressed.start()

    pressed.timeout.connect(release_when_scaled)
    window.gallery.transition_finished.connect(finish)
    try:
        window.show()
        QTimer.singleShot(0, window, press_thumbnail)
        QTimer.singleShot(8000, window, lambda: app.exit(2))
        return app.exec()
    finally:
        window.close()
        HeroSideUIProvider.teardown()


if __name__ == "__main__":
    sys.exit(main())
