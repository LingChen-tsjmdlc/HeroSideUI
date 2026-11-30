"""验证自动文本菜单与实际 demo 的退出清理。"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests._waits import until


@pytest.mark.parametrize("mode", ["active", "cached"])
def test_text_menu_demo_closes_without_deleted_objects(mode, qtbot, tmp_path):
    """活动菜单和缓存菜单均能随示例安全退出。

    Args:
        mode: 保留活动菜单或只保留关闭缓存。
        qtbot: 等待期间继续处理宿主的 Qt 事件。
        tmp_path: 子进程诊断输出目录。
    """
    probe = Path(__file__).with_name("_text_context_menu_shutdown_probe.py")
    log = tmp_path / "shutdown.log"
    with log.open("w", encoding="utf-8") as stream:
        process = subprocess.Popen(
            [sys.executable, str(probe), mode],
            cwd=probe.parents[2],
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            stdout=stream,
            stderr=subprocess.STDOUT,
        )
        try:
            until(qtbot, lambda: process.poll() is not None, timeout=30000)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)
    output = log.read_text(encoding="utf-8", errors="replace")
    assert process.returncode == 0, output[-6000:]
    assert "text-menu-demo-exercised" in output
    for message in ("External WM_DESTROY", "already deleted", "lost sys.stderr", "Traceback"):
        assert message not in output, output[-6000:]
