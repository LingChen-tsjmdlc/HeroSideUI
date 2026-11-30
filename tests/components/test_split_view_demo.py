"""验证文件工作台的文件切换和分割控制。"""

import runpy
from pathlib import Path

from PySide6.QtCore import QPoint, Qt

from hero_side_ui import HeroSideUIProvider, ThemeProvider
from tests._waits import flush, until


def test_demo_switches_source_preview_and_layout_controls(qapp, qtbot):
    """展示真实窗口，验证内容、主题以及两个嵌套分割条。"""
    path = Path(__file__).resolve().parents[2] / "examples" / "split_view" / "demo.py"
    demo_class = runpy.run_path(str(path), run_name="split_view_demo")["SplitViewDemo"]
    HeroSideUIProvider.setup(qapp, theme="light", filter_libpng_warnings=False)
    try:
        window = demo_class()
        qtbot.addWidget(window)
        window.show()
        window.activateWindow()
        flush(qtbot)
        assert window.document.handle(1).isVisible()
        assert window.editor.text() == window.preview.markdown()
        original_sizes = window.workspace.sizes()
        original_heights = window.document.sizes()

        outer = window.workspace.handle(1)
        inner = window.document.handle(1)
        # 把按键发给窗口，让 Qt 按当前焦点分发。
        assert window.files.focus_item("readme")
        until(qtbot, lambda: window.files.focused_key() == "readme")
        qtbot.keyClick(window.windowHandle(), Qt.Key.Key_Down)
        assert window.files.focused_key() == "main"
        assert window.document.sizes() == original_heights

        qtbot.mouseClick(outer, Qt.MouseButton.LeftButton)
        until(qtbot, outer.hasFocus)
        qtbot.keyPress(window.windowHandle(), Qt.Key.Key_Right)
        until(qtbot, lambda: window.workspace.sizes()[0] > original_sizes[0])
        until(qtbot, lambda: outer._line_width == 3.0)
        qtbot.keyRelease(window.windowHandle(), Qt.Key.Key_Right)
        until(qtbot, lambda: outer._line_width == 1.0)
        assert outer.hasFocus()
        qtbot.keyClick(window.windowHandle(), Qt.Key.Key_Left)
        until(qtbot, lambda: window.workspace.sizes() == original_sizes)

        qtbot.mouseClick(inner, Qt.MouseButton.LeftButton)
        until(qtbot, inner.hasFocus)
        qtbot.keyClick(window.windowHandle(), Qt.Key.Key_Down)
        until(qtbot, lambda: window.document.sizes()[0] == original_heights[0] + 8)
        qtbot.keyClick(window.windowHandle(), Qt.Key.Key_Up)
        until(qtbot, lambda: window.document.sizes() == original_heights)

        # 使用示例里的真实面板验证交点拖动，确保内容尺寸约束不会卡住纵向调整。
        start = outer.mapFromGlobal(inner.mapToGlobal(inner.rect().center()))
        start.setX(outer.rect().center().x())
        target = outer.mapToGlobal(start) + QPoint(32, 32)
        qtbot.mousePress(outer, Qt.MouseButton.LeftButton, pos=start)
        qtbot.mouseMove(outer, outer.mapFromGlobal(target))
        until(qtbot, lambda: outer._line_width == inner._line_width == 3.0)
        qtbot.mouseRelease(outer, Qt.MouseButton.LeftButton, pos=outer.mapFromGlobal(target))
        assert window.workspace.sizes()[0] > original_sizes[0]
        assert window.document.sizes()[0] > original_heights[0]
        until(qtbot, lambda: outer._line_width == inner._line_width == 1.0)
        assert outer.hasFocus()

        assert window.files.focus_item("main")
        qtbot.keyClick(window.files.focusWidget(), Qt.Key.Key_Space)
        assert "def greet" in window.editor.text()
        assert not window.preview.isVisible()
        until(qtbot, window.document.handle(1).isHidden)
        assert window.files.focus_item("readme")
        qtbot.keyClick(window.files.focusWidget(), Qt.Key.Key_Space)
        assert window.preview.isVisible()
        until(qtbot, window.document.handle(1).isVisible)
        assert window.editor.text() == window.preview.markdown()

        qtbot.mouseClick(window.live_resize, Qt.MouseButton.LeftButton)
        assert not window.workspace.opaqueResize()
        assert not window.document.opaqueResize()
        qtbot.mouseClick(window.allow_collapse, Qt.MouseButton.LeftButton)
        assert window.workspace.isCollapsible(0)
        assert not window.workspace.childrenCollapsible()
        window.workspace.setSizes([600, 0])
        assert window.workspace.sizes()[1] > 0
        window.workspace.setSizes([0, 600])
        assert window.workspace.sizes()[0] == 0
        qtbot.mouseClick(window.reset_sizes, Qt.MouseButton.LeftButton)
        assert window.workspace.sizes() == original_sizes

        qtbot.mouseClick(window.theme_switcher, Qt.MouseButton.LeftButton)
        until(qtbot, lambda: ThemeProvider.instance().current_theme == "dark")
    finally:
        HeroSideUIProvider.teardown()
