"""Common interface for conversational agents under test."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class AgentReply:
    """What an agent answered to one user utterance."""

    text: str
    intent: str | None = None
    confidence: float = 0.0
    fallback: bool = False


@runtime_checkable
class Agent(Protocol):
    """Anything that can answer a user utterance within a session."""

    def reply(self, text: str, session_id: str) -> AgentReply:
        """Return the agent's reply to `text` in the given session."""
        ...
