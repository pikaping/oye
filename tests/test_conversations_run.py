from __future__ import annotations

import json
from pathlib import Path

from corpus.loader import Entry
from oye.test.agent import AgentReply
from oye.test.conversations import (
    goals_from_entries,
    run_conversations,
    write_conversation_results,
)
from oye.test.fake import FakeAgent
from oye.test.simulate import ScriptedUserSimulator

OK = AgentReply(text="vale", intent="x", confidence=0.9)


def _entry(id: str, text: str, intent: str = "saludo") -> Entry:
    return Entry(id=id, text=text, intent=intent, region="es-ES", features=("typo",))


def test_goals_keep_exact_text_and_use_intent() -> None:
    goals = goals_from_entries([_entry("a", "ola q tal", "saludo")])
    assert goals[0].opening == "ola q tal"
    assert "saludo" in goals[0].goal
    assert goals[0].entry_id == "a"


def test_run_opens_with_entry_text_and_counts_fallbacks() -> None:
    agent = FakeAgent({"ola": OK})  # "xx" falls back
    entries = [_entry("a", "ola"), _entry("b", "xx")]
    result = run_conversations(agent, ScriptedUserSimulator([]), entries, max_turns=3)
    assert [o.conversation.turns[0].text for o in result.outcomes] == ["ola", "xx"]
    assert result.fallback_turns == 1
    assert result.fallback_end_rate == 0.5
    assert result.summary()["conversations"] == 2


def test_followups_come_from_simulator() -> None:
    agent = FakeAgent({"ola": OK, "gracias": OK})
    result = run_conversations(
        agent, ScriptedUserSimulator(["gracias"]), [_entry("a", "ola")], max_turns=5
    )
    convo = result.outcomes[0].conversation
    assert [t.text for t in convo.turns if t.speaker == "user"] == ["ola", "gracias"]
    assert convo.ended_reason == "simulator_done"
    assert not result.outcomes[0].ended_in_fallback


def test_empty_entries() -> None:
    result = run_conversations(FakeAgent(), ScriptedUserSimulator([]), [])
    assert result.fallback_end_rate == 0.0
    assert len(result) == 0


def test_write_json(tmp_path: Path) -> None:
    result = run_conversations(FakeAgent(), ScriptedUserSimulator([]), [_entry("a", "xx")])
    path = tmp_path / "c.jsonl"
    write_conversation_results(result, path, {"agent": "fake"})
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    assert lines[0]["agent"] == "fake"
    assert lines[0]["fallback_turns"] == 1
    assert lines[1]["id"] == "a"
    assert lines[1]["ended_in_fallback"] is True
    assert lines[1]["turns"][0] == {"speaker": "user", "text": "xx"}


def test_factory_gives_each_entry_a_fresh_simulator() -> None:
    agent = FakeAgent({"ola": OK, "hey": OK, "gracias": OK})
    result = run_conversations(
        agent,
        lambda: ScriptedUserSimulator(["gracias"]),
        [_entry("a", "ola"), _entry("b", "hey")],
        max_turns=5,
    )
    for o in result.outcomes:
        users = [t.text for t in o.conversation.turns if t.speaker == "user"]
        assert users[1] == "gracias"
