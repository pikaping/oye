"""Tests for oye.test.report."""

from __future__ import annotations

from corpus.loader import REGIONS, Entry
from oye.test.agent import AgentReply
from oye.test.fake import FakeAgent
from oye.test.report import render_markdown, summarize
from oye.test.runner import PhraseResult, RunResult, run_corpus


def _entry(i: int, intent: str, region: str, features: tuple[str, ...] = ()) -> Entry:
    return Entry(
        id=f"t-{i:03d}", text=f"frase {i}", intent=intent, region=region, features=features
    )


def test_empty_run() -> None:
    s = summarize(RunResult(results=()))
    assert s.overall.total == 0
    assert s.overall.fallback_rate == 0.0
    assert s.overall.intent_accuracy == 0.0
    assert set(s.by_region) == set(REGIONS)
    assert all(v.total == 0 and v.intent_accuracy == 0.0 for v in s.by_region.values())
    assert s.by_intent == {}
    assert s.typo.total == 0 and s.no_typo.total == 0
    assert "Phrases: 0" in render_markdown(s)


def test_breakdowns() -> None:
    r0, r1 = REGIONS[0], REGIONS[1]
    entries = [
        _entry(1, "saludo", r0, ("typo",)),
        _entry(2, "saludo", r0),
        _entry(3, "queja", r1, ("typo",)),
        _entry(4, "queja", r1),
    ]
    agent = FakeAgent(
        {
            "frase 1": AgentReply(text="", intent="saludo", confidence=0.9),
            "frase 2": AgentReply(text="", intent="otra", confidence=0.9),
            "frase 3": AgentReply(text="", intent="queja", confidence=0.9),
        }
    )
    s = summarize(run_corpus(agent, entries))
    assert s.overall.total == 4
    assert s.overall.fallbacks == 1
    assert s.overall.correct == 2
    assert s.by_region[r0].intent_accuracy == 0.5
    assert s.by_region[r0].fallback_rate == 0.0
    assert s.by_region[r1].fallback_rate == 0.5
    assert s.by_intent["saludo"].correct == 1
    assert s.by_intent["queja"].fallbacks == 1
    assert s.typo.total == 2 and s.typo.intent_accuracy == 1.0
    assert s.no_typo.total == 2 and s.no_typo.intent_accuracy == 0.0
    assert s.no_typo.fallback_rate == 0.5
    unused = [r for r in REGIONS if r not in (r0, r1)]
    assert all(s.by_region[r].total == 0 for r in unused)


def test_fallback_with_matching_intent_is_not_correct() -> None:
    e = _entry(1, "saludo", REGIONS[0])
    reply = AgentReply(text="", intent="saludo", fallback=True)
    s = summarize(RunResult(results=(PhraseResult(entry=e, reply=reply),)))
    assert s.overall.correct == 0
    assert s.overall.fallback_rate == 1.0


def test_render_markdown_tables() -> None:
    e = _entry(1, "saludo", REGIONS[0], ("typo",))
    agent = FakeAgent({"frase 1": AgentReply(text="", intent="saludo", confidence=1.0)})
    out = render_markdown(summarize(run_corpus(agent, [e])))
    assert "| Region | Phrases | Fallback rate | Intent accuracy |" in out
    assert "| saludo | 1 | 0.0% | 100.0% |" in out
    assert "| with typo | 1 | 0.0% | 100.0% |" in out
    assert "| without typo | 0 | 0.0% | 0.0% |" in out


def _real_corpus() -> list[Entry]:
    from pathlib import Path

    from corpus.loader import load_corpus

    data = Path(__file__).resolve().parent.parent / "corpus" / "data"
    return [e for f in sorted(data.glob("*.jsonl")) for e in load_corpus(f)]


def test_real_corpus_with_fake_agent() -> None:
    entries = _real_corpus()
    assert entries
    # Answer the right intent for even positions, a wrong one for every 3rd
    # of the rest, and let the others fall back.
    responses: dict[str, AgentReply] = {}
    for i, e in enumerate(entries):
        if i % 2 == 0:
            responses[e.text] = AgentReply(text="", intent=e.intent, confidence=0.9)
        elif i % 3 == 0:
            responses[e.text] = AgentReply(text="", intent="zzz_otra", confidence=0.9)
    s = summarize(run_corpus(FakeAgent(responses), entries))
    assert s.overall.total == len(entries)
    assert sum(v.total for v in s.by_region.values()) == s.overall.total
    assert sum(v.fallbacks for v in s.by_region.values()) == s.overall.fallbacks
    assert sum(v.correct for v in s.by_region.values()) == s.overall.correct
    assert sum(v.total for v in s.by_intent.values()) == s.overall.total
    assert s.typo.total + s.no_typo.total == s.overall.total
    assert s.typo.total > 0
    assert 0 < s.overall.correct < s.overall.total
    assert 0 < s.overall.fallbacks < s.overall.total


def test_real_corpus_all_fallback() -> None:
    entries = _real_corpus()
    s = summarize(run_corpus(FakeAgent(), entries))
    assert s.overall.fallback_rate == 1.0
    assert s.overall.correct == 0


def test_markdown_has_three_tables_and_all_regions() -> None:
    out = render_markdown(summarize(run_corpus(FakeAgent(), _real_corpus())))
    for title in ("Region", "Intent", "Typo"):
        assert f"### {title}" in out
        assert f"| {title} | Phrases | Fallback rate | Intent accuracy |" in out
    assert out.count("|---|---:|---:|---:|") == 3
    for r in REGIONS:
        assert f"| {r} |" in out


def test_markdown_empty_run_has_three_tables() -> None:
    out = render_markdown(summarize(RunResult(results=())))
    assert out.count("|---|---:|---:|---:|") == 3
    assert "Fallback rate: 0.0%" in out
