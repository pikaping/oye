"""Deterministic fake agent for tests and offline runs."""

from __future__ import annotations

from collections.abc import Mapping

from oye.test.agent import AgentReply


class FakeAgent:
    """Agent that answers from a fixed table keyed by exact utterance text.

    Unknown utterances produce `fallback_reply` (a fallback reply by default).
    """

    def __init__(
        self,
        responses: Mapping[str, AgentReply] | None = None,
        fallback_reply: AgentReply | None = None,
    ) -> None:
        self.responses: dict[str, AgentReply] = dict(responses or {})
        self.fallback_reply = fallback_reply or AgentReply(
            text="Lo siento, no te he entendido.",
            intent=None,
            confidence=0.0,
            fallback=True,
        )
        self.calls: list[tuple[str, str]] = []

    def reply(self, text: str, session_id: str) -> AgentReply:
        """Return the tabled reply for `text`, or the fallback reply."""
        self.calls.append((text, session_id))
        return self.responses.get(text, self.fallback_reply)
