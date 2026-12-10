"""每种缩放启动独立离屏进程，验证按压时的实际像素而非 scale 属性。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.animation._press_scale_probe import validate_probe

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("factor", ["1", "1.25", "1.5", "1.75", "2", "2.5"])
def test_press_render_preserves_logical_size_and_center_at_every_dpi(factor):
    """按下后外框和内部标记都应居中缩小，松开后完整恢复。"""
    environment = dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_SCALE_FACTOR=factor)
    result = subprocess.run(
        [sys.executable, "-m", "tests.animation._press_scale_probe"],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["device_pixel_ratio"] == pytest.approx(float(factor))
    validate_probe(report)
    for proxy in report["proxy_buttons"]:
        before, pressed = proxy["before"], proxy["pressed"]
        assert proxy["clicked"] == 1
        assert before == proxy["restored"]
        for axis in range(2):
            full = before[axis + 2] - before[axis]
            scaled = pressed[axis + 2] - pressed[axis]
            assert scaled < full
            assert scaled == pytest.approx(full * 0.97, abs=2)
            assert pressed[axis] + pressed[axis + 2] == pytest.approx(
                before[axis] + before[axis + 2], abs=2
            )
