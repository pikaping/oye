"""Summarize a corpus run: fallback rate and intent accuracy by slice."""

from __future__ import annotations

import json
from dataclasses import dataclass

from corpus.loader import REGIONS
from oye.test.runner import PhraseResult, RunResult

TYPO = "typo"


@dataclass(frozen=True)
class Stats:
    """Counts for one slice of a run."""

    total: int = 0
    fallbacks: int = 0
    correct: int = 0

    @property
    def fallback_rate(self) -> float:
        """Fraction of phrases that fell back (0.0 when the slice is empty)."""
        return self.fallbacks / self.total if self.total else 0.0

    @property
    def intent_accuracy(self) -> float:
        """Fraction of phrases whose detected intent equals the expected one."""
        return self.correct / self.total if self.total else 0.0


@dataclass(frozen=True)
class Summary:
    """Overall stats plus breakdowns by region, intent and typo presence."""

    overall: Stats
    by_region: dict[str, Stats]
    by_intent: dict[str, Stats]
    typo: Stats
    no_typo: Stats


def _is_correct(result: PhraseResult) -> bool:
    return not result.reply.fallback and result.reply.intent == result.entry.intent


def _stats(results: list[PhraseResult]) -> Stats:
    return Stats(
        total=len(results),
        fallbacks=sum(1 for r in results if r.reply.fallback),
        correct=sum(1 for r in results if _is_correct(r)),
    )


def summarize(run_result: RunResult) -> Summary:
    """Compute fallback rate and intent accuracy overall and per slice.

    Every known region appears in `by_region`, with zero counts when it has no
    phrases. A fallback reply never counts as a correct intent.
    """
    results = list(run_result.results)
    regions: dict[str, list[PhraseResult]] = {r: [] for r in REGIONS}
    intents: dict[str, list[PhraseResult]] = {}
    with_typo: list[PhraseResult] = []
    without_typo: list[PhraseResult] = []
    for r in results:
        regions.setdefault(r.entry.region, []).append(r)
        intents.setdefault(r.entry.intent, []).append(r)
        (with_typo if TYPO in r.entry.features else without_typo).append(r)
    return Summary(
        overall=_stats(results),
        by_region={k: _stats(v) for k, v in regions.items()},
        by_intent={k: _stats(v) for k, v in sorted(intents.items())},
        typo=_stats(with_typo),
        no_typo=_stats(without_typo),
    )


def _stats_dict(s: Stats) -> dict[str, int | float]:
    return {
        "total": s.total,
        "fallbacks": s.fallbacks,
        "correct": s.correct,
        "fallback_rate": s.fallback_rate,
        "intent_accuracy": s.intent_accuracy,
    }


def summary_to_dict(summary: Summary) -> dict[str, dict[str, object]]:
    """Convert a `Summary` into plain dicts ready for JSON serialization.

    Blocks: `overall`, `by_region`, `by_intent` and `by_trait` (which holds
    `typo` and `no_typo`). Each stats entry has `total`, `fallbacks`, `correct`,
    `fallback_rate` and `intent_accuracy`.
    """
    return {
        "overall": dict(_stats_dict(summary.overall)),
        "by_region": {k: _stats_dict(v) for k, v in summary.by_region.items()},
        "by_intent": {k: _stats_dict(v) for k, v in summary.by_intent.items()},
        "by_trait": {
            "typo": _stats_dict(summary.typo),
            "no_typo": _stats_dict(summary.no_typo),
        },
    }


def render_json(summary: Summary) -> str:
    """Render a `Summary` as deterministic JSON (sorted keys, 2-space indent)."""
    return json.dumps(summary_to_dict(summary), indent=2, sort_keys=True, ensure_ascii=False)


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _table(title: str, rows: dict[str, Stats]) -> list[str]:
    lines = [
        f"### {title}",
        "",
        f"| {title} | Phrases | Fallback rate | Intent accuracy |",
        "|---|---:|---:|---:|",
    ]
    for name, s in rows.items():
        lines.append(
            f"| {name} | {s.total} | {_pct(s.fallback_rate)} | {_pct(s.intent_accuracy)} |"
        )
    lines.append("")
    return lines


def render_markdown(summary: Summary) -> str:
    """Render a `Summary` as Markdown tables."""
    o = summary.overall
    lines = [
        "## Oye Test results",
        "",
        f"- Phrases: {o.total}",
        f"- Fallback rate: {_pct(o.fallback_rate)}",
        f"- Intent accuracy: {_pct(o.intent_accuracy)}",
        "",
    ]
    lines += _table("Region", summary.by_region)
    lines += _table("Intent", summary.by_intent)
    lines += _table("Typo", {"with typo": summary.typo, "without typo": summary.no_typo})
    return "\n".join(lines)
