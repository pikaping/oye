"""Tests for the Agent interface, FakeAgent and run_corpus."""

from __future__ import annotations

from pathlib import Path

from oye.test.agent import Agent, AgentReply
from oye.test.fake import FakeAgent
from oye.test.runner import RunResult, load_phrases, run_corpus

DATA = sorted((Path(__file__).resolve().parent.parent / "corpus" / "data").glob("*.jsonl"))


def test_one_result_per_corpus_phrase() -> None:
    phrases = load_phrases(*DATA)
    assert phrases
    agent = FakeAgent()
    result = run_corpus(agent, phrases)
    assert len(result) == len(phrases)
    assert [r.entry for r in result.results] == phrases
    assert len(agent.calls) == len(phrases)
    # each phrase gets its own session
    assert len({sid for _, sid in agent.calls}) == len(phrases)


def test_fallback_rate_hit_vs_miss() -> None:
    phrases = load_phrases(*DATA)[:10]
    hit = AgentReply(text="vale", intent="x", confidence=0.9)
    # table knows every phrase -> no fallback
    known = FakeAgent({p.text: hit for p in phrases})
    assert run_corpus(known, phrases).fallback_rate == 0.0
    # empty table -> everything falls back
    unknown = FakeAgent()
    r = run_corpus(unknown, phrases)
    assert r.fallback_count == len(phrases)
    assert r.fallback_rate == 1.0


def test_fallback_rate_partial() -> None:
    phrases = load_phrases(*DATA)[:4]
    hit = AgentReply(text="ok", intent="x", confidence=1.0)
    agent = FakeAgent({p.text: hit for p in phrases[:3]})
    assert run_corpus(agent, phrases).fallback_rate == 0.25


def test_empty_list_rate_is_zero() -> None:
    result = run_corpus(FakeAgent(), [])
    assert len(result) == 0
    assert result.fallback_rate == 0.0
    assert RunResult(results=()).fallback_rate == 0.0


def test_fake_agent_default_fallback() -> None:
    agent = FakeAgent()
    reply = agent.reply("ola k ase", "s1")
    assert reply.fallback is True
    assert reply.intent is None
    assert reply.confidence == 0.0
    assert isinstance(agent, Agent)


def test_fake_agent_exact_match_only() -> None:
    hit = AgentReply(text="ok", intent="saludo", confidence=0.8)
    agent = FakeAgent({"ola k tal": hit})
    assert agent.reply("ola k tal", "s").fallback is False
    assert agent.reply("Ola k tal", "s").fallback is True


def test_select_phrases_limit_and_seed() -> None:
    from oye.test.runner import select_phrases

    phrases = load_phrases(*DATA)
    assert select_phrases(phrases) == phrases
    assert select_phrases(phrases, 5) == phrases[:5]
    assert select_phrases(phrases, len(phrases) + 10) == phrases
    a = select_phrases(phrases, 5, seed=1)
    assert a == select_phrases(phrases, 5, seed=1)
    assert len(a) == 5 and a != phrases[:5]
    assert a != select_phrases(phrases, 5, seed=2)
    assert [phrases.index(e) for e in a] == sorted(phrases.index(e) for e in a)


def test_select_phrases_invalid_limit() -> None:
    import pytest

    from oye.test.runner import select_phrases

    with pytest.raises(ValueError):
        select_phrases([], 0)
