from __future__ import annotations

from oye.test.agent import AgentReply
from oye.test.fake import FakeAgent
from oye.test.simulate import (
    ScriptedUserSimulator,
    Turn,
    UserSimulator,
    run_conversation,
)

OK = AgentReply(text="vale", intent="x", confidence=0.9)


def _agent(*phrases: str) -> FakeAgent:
    return FakeAgent({p: OK for p in phrases})


def test_scripted_simulator_is_a_user_simulator() -> None:
    assert isinstance(ScriptedUserSimulator([]), UserSimulator)


def test_scripted_simulator_replays_then_ends() -> None:
    sim = ScriptedUserSimulator(["a", "b"])
    assert sim.next_utterance("g", []) == "a"
    assert sim.next_utterance("g", []) == "b"
    assert sim.next_utterance("g", []) is None


def test_stops_when_simulator_is_done() -> None:
    agent = _agent("hola", "q tal")
    conv = run_conversation(agent, ScriptedUserSimulator(["hola", "q tal"]), "saludar")
    assert conv.ended_reason == "simulator_done"
    assert conv.goal == "saludar"
    assert conv.turns == [
        Turn("user", "hola"),
        Turn("agent", "vale"),
        Turn("user", "q tal"),
        Turn("agent", "vale"),
    ]


def test_stops_at_max_turns() -> None:
    phrases = [f"f{i}" for i in range(10)]
    agent = _agent(*phrases)
    conv = run_conversation(agent, ScriptedUserSimulator(phrases), "g", max_turns=3)
    assert conv.ended_reason == "max_turns"
    assert len(conv.turns) == 6
    assert len(agent.calls) == 3


def test_stops_on_repeated_fallbacks() -> None:
    agent = FakeAgent()
    conv = run_conversation(agent, ScriptedUserSimulator(["x", "y", "z", "w"]), "g")
    assert conv.ended_reason == "repeated_fallback"
    assert len(agent.calls) == 2


def test_non_consecutive_fallbacks_do_not_stop() -> None:
    agent = _agent("ok1", "ok2")
    conv = run_conversation(
        agent, ScriptedUserSimulator(["ok1", "???", "ok2", "???"]), "g"
    )
    assert conv.ended_reason == "simulator_done"
    assert len(agent.calls) == 4


def test_session_id_is_reused_across_turns() -> None:
    agent = _agent("a", "b", "c")
    run_conversation(agent, ScriptedUserSimulator(["a", "b", "c"]), "g", session_id="s1")
    assert [sid for _, sid in agent.calls] == ["s1", "s1", "s1"]


def test_generated_session_id_is_shared_and_unique_per_run() -> None:
    agent = _agent("a", "b")
    run_conversation(agent, ScriptedUserSimulator(["a", "b"]), "g")
    run_conversation(agent, ScriptedUserSimulator(["a", "b"]), "g")
    ids = [sid for _, sid in agent.calls]
    assert ids[0] == ids[1]
    assert ids[2] == ids[3]
    assert ids[0] != ids[2]


def test_history_grows_each_turn() -> None:
    seen: list[list[Turn]] = []

    class Recording:
        def __init__(self) -> None:
            self.n = 0

        def next_utterance(self, goal: str, history: list[Turn]) -> str | None:
            seen.append(list(history))
            self.n += 1
            return "a" if self.n <= 3 else None

    run_conversation(_agent("a"), Recording(), "g")
    assert [len(h) for h in seen] == [0, 2, 4, 6]
    assert seen[1] == [Turn("user", "a"), Turn("agent", "vale")]
