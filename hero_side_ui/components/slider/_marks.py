"""解析由普通滑块显示的刻度标签。"""

from __future__ import annotations

from collections.abc import Sequence

from ..._shared.sliders.values import clamp_value, fmt_num, format_value

MarkT = float | tuple[float, str] | dict

__all__ = ["fmt_num", "format_value", "parse_marks"]


def parse_marks(
    marks: Sequence[MarkT],
    vmin: float,
    vmax: float,
) -> list[tuple[float, str]]:
    """统一三种输入格式 → [(value, label), ...]，并 clamp 到 [vmin, vmax]。"""
    out: list[tuple[float, str]] = []
    for m in marks:
        if isinstance(m, dict):
            v = float(m.get("value", 0))
            lbl = str(m.get("label", ""))
        elif isinstance(m, tuple):
            v = float(m[0])
            lbl = str(m[1]) if len(m) > 1 else ""
        else:
            v = float(m)
            lbl = str(m)
        v = clamp_value(v, vmin, vmax)
        out.append((v, lbl))
    return out
