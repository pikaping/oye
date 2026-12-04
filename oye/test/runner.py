"""Run corpus phrases through an agent and collect results."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from corpus.loader import Entry, load_corpus
from oye.test.agent import Agent, AgentReply


@dataclass(frozen=True)
class PhraseResult:
    """The agent's reply to one corpus entry."""

    entry: Entry
    reply: AgentReply


@dataclass(frozen=True)
class RunResult:
    """Results of a corpus run, one per phrase, in input order."""

    results: tuple[PhraseResult, ...]

    def __len__(self) -> int:
        return len(self.results)

    @property
    def fallback_count(self) -> int:
        """Number of phrases that triggered a fallback."""
        return sum(1 for r in self.results if r.reply.fallback)

    @property
    def fallback_rate(self) -> float:
        """Fraction of phrases that triggered a fallback (0.0 when empty)."""
        return self.fallback_count / len(self.results) if self.results else 0.0


def load_phrases(*paths: str | Path) -> list[Entry]:
    """Load and concatenate entries from one or more corpus JSONL files."""
    entries: list[Entry] = []
    for path in paths:
        entries.extend(load_corpus(path))
    return entries


def run_corpus(agent: Agent, phrases: Iterable[Entry]) -> RunResult:
    """Send each phrase to `agent` in its own session and collect the replies."""
    results = [
        PhraseResult(entry=e, reply=agent.reply(e.text, f"oye-{e.id}")) for e in phrases
    ]
    return RunResult(results=tuple(results))
