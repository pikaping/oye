"""Run simulated conversations seeded from corpus entries."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from corpus.loader import Entry
from oye import __version__
from oye.test.agent import Agent, AgentReply
from oye.test.simulate import Conversation, Turn, UserSimulator, run_conversation


@dataclass(frozen=True)
class ConversationGoal:
    """What a simulated user wants and the exact phrase they open with."""

    entry_id: str
    goal: str
    opening: str
    intent: str


def goals_from_entries(entries: Iterable[Entry]) -> list[ConversationGoal]:
    """Build one goal per entry. The opening is the entry text, verbatim."""
    return [
        ConversationGoal(
            entry_id=e.id,
            goal=f"The user wants to achieve the intent '{e.intent}'.",
            opening=e.text,
            intent=e.intent,
        )
        for e in entries
    ]


class _OpeningSimulator:
    """Emits a fixed opening phrase first, then delegates to `inner`."""

    def __init__(self, opening: str, inner: UserSimulator) -> None:
        self._opening = opening
        self._inner = inner
        self._opened = False

    def next_utterance(self, goal: str, history: list[Turn]) -> str | None:
        if not self._opened:
            self._opened = True
            return self._opening
        return self._inner.next_utterance(goal, history)


@dataclass
class ConversationOutcome:
    """One finished conversation plus the goal it came from."""

    goal: ConversationGoal
    conversation: Conversation
    fallback_turns: int
    ended_in_fallback: bool


@dataclass
class ConversationRunResult:
    """All conversations of a run, with summary metrics."""

    outcomes: list[ConversationOutcome] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.outcomes)

    @property
    def total_turns(self) -> int:
        """Number of agent replies across all conversations."""
        return sum(len(o.conversation.turns) // 2 for o in self.outcomes)

    @property
    def fallback_turns(self) -> int:
        """Number of agent turns that were fallbacks."""
        return sum(o.fallback_turns for o in self.outcomes)

    @property
    def fallback_end_rate(self) -> float:
        """Share of conversations whose last agent turn was a fallback."""
        if not self.outcomes:
            return 0.0
        return sum(o.ended_in_fallback for o in self.outcomes) / len(self.outcomes)

    def summary(self) -> dict[str, Any]:
        """Summary metrics as a plain dict."""
        return {
            "conversations": len(self.outcomes),
            "turns": self.total_turns,
            "fallback_turns": self.fallback_turns,
            "fallback_end_rate": self.fallback_end_rate,
        }


class _RecordingAgent:
    """Wraps an agent and records the fallback flag of every reply."""

    def __init__(self, inner: Agent) -> None:
        self._inner = inner
        self.flags: list[bool] = []

    def reply(self, text: str, session_id: str) -> AgentReply:
        reply = self._inner.reply(text, session_id)
        self.flags.append(reply.fallback)
        return reply


def _make(simulator: UserSimulator | Callable[[], UserSimulator]) -> UserSimulator:
    if isinstance(simulator, UserSimulator):
        return simulator
    return simulator()


def run_conversations(
    agent: Agent,
    simulator: UserSimulator | Callable[[], UserSimulator],
    entries: Iterable[Entry],
    max_turns: int = 6,
) -> ConversationRunResult:
    """Run one conversation per entry, opening with the entry text verbatim.

    `simulator` may be an instance (shared by all conversations) or a factory
    called once per entry, which gives each conversation fresh simulator state.
    """
    result = ConversationRunResult()
    for goal in goals_from_entries(entries):
        recorder = _RecordingAgent(agent)
        convo = run_conversation(
            recorder,
            _OpeningSimulator(goal.opening, _make(simulator)),
            goal.goal,
            max_turns=max_turns,
        )
        result.outcomes.append(
            ConversationOutcome(
                goal=goal,
                conversation=convo,
                fallback_turns=sum(recorder.flags),
                ended_in_fallback=bool(recorder.flags) and recorder.flags[-1],
            )
        )
    return result


def outcome_to_dict(outcome: ConversationOutcome) -> dict[str, Any]:
    """Convert one outcome into a plain dict ready for JSON."""
    return {
        "id": outcome.goal.entry_id,
        "goal": outcome.goal.goal,
        "expected_intent": outcome.goal.intent,
        "opening": outcome.goal.opening,
        "ended_reason": outcome.conversation.ended_reason,
        "fallback_turns": outcome.fallback_turns,
        "ended_in_fallback": outcome.ended_in_fallback,
        "turns": [{"speaker": t.speaker, "text": t.text} for t in outcome.conversation.turns],
    }


def write_conversation_results(
    run_result: ConversationRunResult, path: str | Path, meta: Mapping[str, Any]
) -> None:
    """Write `run_result` to `path` as JSONL: a header line, then one line per conversation.

    The header has `oye_version`, `agent`, `timestamp` and the summary metrics.
    """
    header = {
        "oye_version": __version__,
        "agent": str(meta.get("agent", "")),
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        **run_result.summary(),
    }
    lines = [json.dumps(header, ensure_ascii=False)]
    lines += [json.dumps(outcome_to_dict(o), ensure_ascii=False) for o in run_result.outcomes]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
