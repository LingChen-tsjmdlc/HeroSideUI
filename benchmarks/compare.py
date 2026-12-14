"""对比两份基准结果，用于 A/A 稳定性检查和每批改动的回归对照。

A/A 的用法是同一版本连跑两遍，看同一指标的自然波动有多大。波动幅度定下来
之后，后续每一批改动前后都用同一个阈值判断「真的变快了」还是「只是噪声」。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load(path: Path) -> dict:
    """读取一份基准结果。

    Args:
        path: 结果 JSON 路径。

    Returns:
        解析后的字典。
    """
    return json.loads(path.read_text(encoding="utf-8"))


def _env(data: dict) -> dict:
    """取结果里的环境描述。

    汇总文件把环境放在顶层；旧的结果文件每个场景各存一份，取第一个可用的。

    Args:
        data: 一份基准结果。

    Returns:
        环境字典，缺失时为空。
    """
    env = data.get("environment")
    if isinstance(env, dict) and env:
        return env
    for case in data.get("cases", {}).values():
        if isinstance(case, dict) and isinstance(case.get("environment"), dict):
            return case["environment"]
    return {}


def environment_diff(base: dict, current: dict) -> list[str]:
    """比较两份结果的环境描述。

    Args:
        base: 基线结果。
        current: 当前结果。

    Returns:
        不一致项的说明列表，一致时为空。
    """
    left = _env(base)
    right = _env(current)
    problems = []
    for field in (
        "platform",
        "os_version",
        "cpu",
        "cpu_count",
        "memory_gib",
        "qt",
        "qpa",
        "python",
        "library",
        "theme",
    ):
        if field not in left or field not in right:
            continue
        if left.get(field) != right.get(field):
            problems.append(f"{field}: {left.get(field)!r} → {right.get(field)!r}")
    left_screen = left.get("screen", {})
    right_screen = right.get("screen", {})
    for field in ("geometry", "dpr", "refresh_hz"):
        if field not in left_screen or field not in right_screen:
            continue
        if left_screen.get(field) != right_screen.get(field):
            problems.append(
                f"screen.{field}: {left_screen.get(field)!r} → {right_screen.get(field)!r}"
            )
    return problems


def _change(left: float | None, right: float | None) -> tuple[float | None, float | None]:
    """计算绝对差与相对变化。

    Args:
        left: 基线值。
        right: 当前值。

    Returns:
        （绝对差, 百分比）。任一缺失时为 (None, None)。
    """
    if left is None or right is None:
        return None, None
    delta = right - left
    percent = (delta / left * 100) if left else None
    return round(delta, 3), (round(percent, 2) if percent is not None else None)


def compare_rows(base: dict, current: dict, threshold: float) -> list[dict]:
    """逐场景逐指标比较 p50 与 p95。

    Args:
        base: 基线结果。
        current: 当前结果。
        threshold: 视为稳定波动的百分比上限。

    Returns:
        对比行列表，按变化幅度从大到小排序。
    """
    rows = []
    base_cases = base.get("cases", {})
    current_cases = current.get("cases", {})
    for key in sorted(set(base_cases) | set(current_cases)):
        left = base_cases.get(key, {})
        right = current_cases.get(key, {})
        if "error" in left or "error" in right or not left or not right:
            rows.append({"case": key, "metric": "-", "state": "incomparable"})
            continue
        left_stats = left.get("stats", {})
        right_stats = right.get("stats", {})
        for metric in sorted(set(left_stats) | set(right_stats)):
            a = left_stats.get(metric) or {}
            b = right_stats.get(metric) or {}
            for field in ("p50", "p95"):
                delta, percent = _change(a.get(field), b.get(field))
                if percent is None:
                    continue
                state = "stable" if abs(percent) <= threshold else "drift"
                rows.append(
                    {
                        "case": key,
                        "metric": metric,
                        "field": field,
                        "base": a.get(field),
                        "current": b.get(field),
                        "delta": delta,
                        "percent": percent,
                        "state": state,
                    }
                )
    rows.sort(key=lambda row: abs(row.get("percent") or 0), reverse=True)
    return rows


def render(rows: list[dict], threshold: float, show_all: bool) -> str:
    """把对比行渲染为纯文本报告。

    Args:
        rows: 对比行。
        threshold: 稳定波动上限，用于表头说明。
        show_all: 是否连稳定行一起打印。

    Returns:
        报告文本。
    """
    lines = [f"稳定阈值：±{threshold}%"]
    drifted = [row for row in rows if row.get("state") == "drift"]
    broken = [row for row in rows if row.get("state") == "incomparable"]
    lines.append(f"超出阈值 {len(drifted)} 项，不可比 {len(broken)} 个场景")
    if broken:
        lines.append("")
        lines.append("不可比场景：")
        lines.extend(f"  {row['case']}" for row in broken)
    shown = rows if show_all else drifted
    if shown:
        lines.append("")
        lines.append(
            f"{'场景':28} {'指标':18} {'字段':4} {'基线':>10} {'当前':>10} {'变化':>9} {'幅度':>8}"
        )
        for row in shown:
            if row.get("state") == "incomparable":
                continue
            lines.append(
                f"{row['case'][:28]:28} {row['metric'][:18]:18} {row['field']:4} "
                f"{row['base']:>10.3f} {row['current']:>10.3f} "
                f"{row['delta']:>+9.3f} {row['percent']:>+7.2f}%"
            )
    else:
        lines.append("")
        lines.append("全部指标在阈值内。")
    return "\n".join(lines)


def main() -> None:
    """解析参数并输出对比报告。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True, help="基线结果 JSON")
    parser.add_argument("--current", type=Path, required=True, help="当前结果 JSON")
    parser.add_argument("--threshold", type=float, default=5.0, help="稳定波动上限，百分比")
    parser.add_argument("--all", action="store_true", help="连稳定项一起打印")
    parser.add_argument("--markdown", type=Path, default=None, help="同时写出 Markdown 报告")
    args = parser.parse_args()

    base = load(args.base)
    current = load(args.current)
    problems = environment_diff(base, current)
    if problems:
        print("环境不一致，结果可能不可比：")
        for problem in problems:
            print(f"  {problem}")
        print()
    rows = compare_rows(base, current, args.threshold)
    text = render(rows, args.threshold, args.all)
    print(text)
    if args.markdown is not None:
        args.markdown.write_text(f"```\n{text}\n```\n", encoding="utf-8")


if __name__ == "__main__":
    main()
