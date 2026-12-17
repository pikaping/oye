"""Style statistics for corpus entries, split by synthetic and real.

All functions are pure and operate on entry mappings as stored in the JSONL
files (see ``schema.json``). A missing ``synthetic`` field means ``False``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from statistics import median
from typing import Any, TypedDict

Entry = Mapping[str, Any]


class GroupStats(TypedDict):
    """Style statistics for one group of entries."""

    count: int
    median_words: float
    pct_lowercase_start: float
    pct_typo: float


def word_count(text: str) -> int:
    """Return the number of whitespace-separated words in ``text``."""
    return len(text.split())


def median_words(texts: Sequence[str]) -> float:
    """Median word count of ``texts``; ``0.0`` for an empty sequence."""
    if not texts:
        return 0.0
    return float(median(word_count(t) for t in texts))


def starts_lowercase(text: str) -> bool:
    """Whether the first letter of ``text`` is lowercase.

    Leading whitespace and non-letter characters such as the opening marks
    ``¿`` and ``¡`` are skipped, so ``"¿cuanto es?"`` counts as lowercase and
    ``"¿Cuanto es?"`` does not. Text without any letter is not lowercase.
    """
    for ch in text:
        if ch.isalpha():
            return ch.islower()
    return False


def pct_lowercase_start(texts: Sequence[str]) -> float:
    """Percentage (0-100) of ``texts`` starting in lowercase; ``0.0`` if empty."""
    if not texts:
        return 0.0
    return 100.0 * sum(starts_lowercase(t) for t in texts) / len(texts)


def pct_typo(entries: Sequence[Entry]) -> float:
    """Percentage (0-100) of entries with the ``typo`` feature; ``0.0`` if empty."""
    if not entries:
        return 0.0
    with_typo = sum("typo" in (e.get("features") or []) for e in entries)
    return 100.0 * with_typo / len(entries)


def group_stats(entries: Sequence[Entry]) -> GroupStats:
    """Compute all style statistics for a group of entries."""
    texts = [str(e.get("text", "")) for e in entries]
    return {
        "count": len(entries),
        "median_words": median_words(texts),
        "pct_lowercase_start": pct_lowercase_start(texts),
        "pct_typo": pct_typo(entries),
    }


def style_stats(entries: Iterable[Entry]) -> dict[str, GroupStats]:
    """Return statistics for ``synthetic`` and ``real`` entries separately."""
    items = list(entries)
    synthetic = [e for e in items if e.get("synthetic", False)]
    real = [e for e in items if not e.get("synthetic", False)]
    return {"synthetic": group_stats(synthetic), "real": group_stats(real)}
