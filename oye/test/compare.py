"""Compare two saved runs: accuracy and fallback deltas plus per-id flips."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from oye.test.results import read_results


@dataclass(frozen=True)
class Comparison:
    """Differences between a previous run and the current one."""

    previous_accuracy: float
    current_accuracy: float
    previous_fallback_rate: float
    current_fallback_rate: float
    regressions: list[str]
    fixes: list[str]
    common: int


def load_previous(path: str | Path) -> list[dict[str, Any]]:
    """Read and validate a previous results file; raise `ValueError` if unusable."""
    try:
        _, records = read_results(path)
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"cannot read results file {path}: {exc}") from None
    for n, rec in enumerate(records, start=1):
        if not isinstance(rec.get("id"), str) or not isinstance(rec.get("correct"), bool):
            raise ValueError(f"{path}: record {n} lacks a valid 'id' or 'correct'")
        if not isinstance(rec.get("fallback"), bool):
            raise ValueError(f"{path}: record {n} lacks a valid 'fallback'")
    if not records:
        raise ValueError(f"{path}: results file has no phrase records")
    return records


def _rates(records: list[dict[str, Any]]) -> tuple[float, float]:
    total = len(records)
    return (
        sum(1 for r in records if r["correct"]) / total,
        sum(1 for r in records if r["fallback"]) / total,
    )


def compare_runs(
    previous: list[dict[str, Any]], current: list[dict[str, Any]]
) -> Comparison:
    """Compare two lists of result records (as in `result_to_dict`)."""
    prev_acc, prev_fb = _rates(previous) if previous else (0.0, 0.0)
    cur_acc, cur_fb = _rates(current) if current else (0.0, 0.0)
    before = {r["id"]: r["correct"] for r in previous}
    regressions: list[str] = []
    fixes: list[str] = []
    common = 0
    for rec in current:
        if rec["id"] not in before:
            continue
        common += 1
        if before[rec["id"]] and not rec["correct"]:
            regressions.append(rec["id"])
        elif not before[rec["id"]] and rec["correct"]:
            fixes.append(rec["id"])
    return Comparison(prev_acc, cur_acc, prev_fb, cur_fb, regressions, fixes, common)


def format_delta(prev: float, cur: float) -> str:
    """Format a rate change as `P% -> C% (+D pp)`; rates are fractions in 0..1."""
    return f"{prev * 100:.1f}% -> {cur * 100:.1f}% ({(cur - prev) * 100:+.1f} pp)"


def render_comparison(cmp: Comparison) -> str:
    """Render a comparison as plain text."""
    delta = format_delta

    lines = [
        "## Comparison with previous run",
        "",
        f"- Intent accuracy: {delta(cmp.previous_accuracy, cmp.current_accuracy)}",
        f"- Fallback rate: {delta(cmp.previous_fallback_rate, cmp.current_fallback_rate)}",
        f"- Phrases in both runs: {cmp.common}",
        f"- Correct -> incorrect ({len(cmp.regressions)}): "
        + (", ".join(cmp.regressions) or "none"),
        f"- Incorrect -> correct ({len(cmp.fixes)}): " + (", ".join(cmp.fixes) or "none"),
    ]
    return "\n".join(lines) + "\n"
