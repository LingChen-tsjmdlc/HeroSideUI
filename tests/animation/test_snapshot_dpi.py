"""浮层和 Toast 在高 DPI 动画期间不能退回单倍分辨率截图。"""

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("factor", ["1", "1.25", "1.5", "1.75", "2", "2.5"])
def test_proxy_and_toast_snapshots_keep_device_pixel_density(factor):
    environment = dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_SCALE_FACTOR=factor)
    result = subprocess.run(
        [sys.executable, "-m", "tests.animation._snapshot_dpi_probe"],
        cwd=Path(__file__).resolve().parents[2],
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    for component, report in json.loads(result.stdout).items():
        dpr = float(factor)
        assert report["widget_dpr"] == pytest.approx(dpr), component
        if component == "blurred_image":
            assert report["initial_radius"] == pytest.approx(10 * dpr)
            assert report["updated_radius"] == pytest.approx(17 * dpr)
            continue
        assert report["pixmap_dpr"] == pytest.approx(dpr), (component, report)
        assert report["pixmap_size"] == [math.ceil(side * dpr) for side in report["widget_size"]]
