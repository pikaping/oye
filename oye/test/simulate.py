"""Multi-turn conversation simulation against an agent under test."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from oye.test.agent import Agent


@dataclass(frozen=True)
class Turn:
    """One message in a conversation. `speaker` is "user" or "agent"."""

    speaker: str
    text: str


@dataclass
class Conversation:
    """A finished simulated conversation and why it stopped."""

    goal: str
    turns: list[Turn] = field(default_factory=list)
    ended_reason: str = ""


@runtime_checkable
class UserSimulator(Protocol):
    """Produces the next user utterance for a goal, given the history so far."""

    def next_utterance(self, goal: str, history: list[Turn]) -> str | None:
        """Return the next user phrase, or None when the user is done."""
        ...


class ScriptedUserSimulator:
    """Simulator that replays a fixed list of phrases, ignoring the history."""

    def __init__(self, utterances: Sequence[str]) -> None:
        self.utterances: list[str] = list(utterances)
        self._index = 0

    def next_utterance(self, goal: str, history: list[Turn]) -> str | None:
        """Return the next scripted phrase, or None once the script is exhausted."""
        if self._index >= len(self.utterances):
            return None
        text = self.utterances[self._index]
        self._index += 1
        return text


def run_conversation(
    agent: Agent,
    simulator: UserSimulator,
    goal: str,
    max_turns: int = 6,
    session_id: str | None = None,
    max_consecutive_fallbacks: int = 2,
) -> Conversation:
    """Alternate user and agent turns until a stop condition is met.

    One exchange (user phrase plus agent reply) counts as one turn. The same
    `session_id` is used for every call to the agent; a fresh one is generated
    when none is given. `ended_reason` is one of:

    - "simulator_done": the simulator returned None.
    - "max_turns": `max_turns` exchanges were completed.
    - "repeated_fallback": the agent fell back `max_consecutive_fallbacks`
      times in a row.
    """
    sid = session_id or f"sim-{uuid.uuid4().hex}"
    conversation = Conversation(goal=goal)
    consecutive_fallbacks = 0

    for _ in range(max_turns):
        utterance = simulator.next_utterance(goal, list(conversation.turns))
        if utterance is None:
            conversation.ended_reason = "simulator_done"
            return conversation
        conversation.turns.append(Turn("user", utterance))
        reply = agent.reply(utterance, sid)
        conversation.turns.append(Turn("agent", reply.text))
        consecutive_fallbacks = consecutive_fallbacks + 1 if reply.fallback else 0
        if consecutive_fallbacks >= max_consecutive_fallbacks:
            conversation.ended_reason = "repeated_fallback"
            return conversation

    conversation.ended_reason = "max_turns"
    return conversation
