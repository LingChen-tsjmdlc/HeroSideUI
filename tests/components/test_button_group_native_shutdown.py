"""验证按钮组示例在原生窗口关闭后正常退出。"""

import os
import subprocess
import sys

import pytest


@pytest.mark.skipif(sys.platform != "win32", reason="验证 Windows 原生窗口退出")
def test_demo_native_shutdown_has_no_deleted_object_errors():
    """退出时不应访问已销毁对象或遗留原生窗口错误。"""
    result = subprocess.run(
        [sys.executable, "tests/components/_button_group_demo_probe.py"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        env={**os.environ, "QT_QPA_PLATFORM": "windows", "PYTHONIOENCODING": "utf-8"},
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "按钮组示例已正常退出" in result.stdout
    assert not any(
        message in result.stderr
        for message in (
            "already deleted",
            "WM_DESTROY",
            "Traceback",
            "RuntimeWarning",
            "lost sys.stderr",
        )
    ), result.stderr
