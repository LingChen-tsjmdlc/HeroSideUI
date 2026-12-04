"""验证原生宿主关闭时缓存菜单窗口的正常销毁。"""

import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("mode", ("cached", "active", "active-horizontal"))
def test_actual_demo_native_close_without_external_window_destruction(qapp, tmp_path, mode):
    """验证真实示例原生关闭时不产生外部窗口销毁警告。"""
    if sys.platform != "win32" or qapp.platformName() != "windows":
        pytest.skip("Requires the native Windows platform close path")
    probe = Path(__file__).with_name("_context_menu_native_shutdown_probe.py")
    diagnostic = tmp_path / "qt-messages.log"
    result = subprocess.run(
        [sys.executable, str(probe), mode, str(diagnostic)],
        cwd=probe.parents[2],
        env={**os.environ, "QT_QPA_PLATFORM": "windows"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    messages = diagnostic.read_text(encoding="utf-8") if diagnostic.exists() else ""
    output = result.stdout + result.stderr + messages
    assert result.returncode == 0, output[-6000:]
    assert diagnostic.is_file()
    assert f"native-close-requested:{mode}" in output, output[-6000:]
    assert "External WM_DESTROY" not in output, output[-6000:]
    assert "already deleted" not in output, output[-6000:]
    assert "lost sys.stderr" not in output, output[-6000:]
