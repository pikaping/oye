"""Tests for the JSON output of oye.test.report."""

from __future__ import annotations

import json

from corpus.loader import REGIONS, Entry
from oye.test.agent import AgentReply
from oye.test.report import render_json, summarize, summary_to_dict
from oye.test.runner import PhraseResult, RunResult

STAT_KEYS = {"total", "fallbacks", "correct", "fallback_rate", "intent_accuracy"}


def _entry(i: int, intent: str, region: str, features: tuple[str, ...] = ()) -> Entry:
    return Entry(
        id=f"t-{i:03d}", text=f"frase {i}", intent=intent, region=region, features=features
    )


def test_empty_run_json() -> None:
    data = json.loads(render_json(summarize(RunResult(results=()))))
    assert set(data) == {"overall", "by_region", "by_intent", "by_trait"}
    assert set(data["overall"]) == STAT_KEYS
    assert data["overall"]["total"] == 0
    assert data["overall"]["fallback_rate"] == 0.0
    assert data["overall"]["intent_accuracy"] == 0.0
    assert set(data["by_region"]) == set(REGIONS)
    assert all(v["total"] == 0 and v["intent_accuracy"] == 0.0 for v in data["by_region"].values())
    assert data["by_intent"] == {}
    assert set(data["by_trait"]) == {"typo", "no_typo"}


def test_round_trip_matches_dict() -> None:
    results = (
        PhraseResult(
            entry=_entry(1, "saludo", REGIONS[0], ("typo",)),
            reply=AgentReply(text="", intent="saludo", confidence=0.9),
        ),
        PhraseResult(
            entry=_entry(2, "queja", REGIONS[1]),
            reply=AgentReply(text="", intent="queja", fallback=True),
        ),
    )
    summary = summarize(RunResult(results=results))
    out = render_json(summary)
    assert json.loads(out) == summary_to_dict(summary)
    data = json.loads(out)
    assert data["overall"] == {
        "total": 2,
        "fallbacks": 1,
        "correct": 1,
        "fallback_rate": 0.5,
        "intent_accuracy": 0.5,
    }
    assert data["by_trait"]["typo"]["intent_accuracy"] == 1.0
    assert data["by_trait"]["no_typo"]["fallback_rate"] == 1.0
    assert data["by_intent"]["queja"]["correct"] == 0
    unused = [r for r in REGIONS if r not in (REGIONS[0], REGIONS[1])]
    assert all(data["by_region"][r]["total"] == 0 for r in unused)


def test_output_is_deterministic_and_sorted() -> None:
    results = tuple(
        PhraseResult(
            entry=_entry(i, intent, REGIONS[0]),
            reply=AgentReply(text="", intent=intent, confidence=0.9),
        )
        for i, intent in enumerate(["zeta", "alfa", "medio"])
    )
    out = render_json(summarize(RunResult(results=results)))
    assert out == render_json(summarize(RunResult(results=tuple(reversed(results)))))
    data = json.loads(out)
    assert list(data) == sorted(data)
    assert list(data["by_intent"]) == sorted(data["by_intent"])
    assert list(data["overall"]) == sorted(data["overall"])
