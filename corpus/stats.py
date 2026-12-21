"""Style statistics for corpus entries, split by synthetic and real.

All functions are pure and operate on entry mappings as stored in the JSONL
files (see ``schema.json``). A missing ``synthetic`` field means ``False``.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterable, Mapping, Sequence
from statistics import median
from pathlib import Path
from typing import Any, TypedDict

from corpus.loader import CORPUS_VERSION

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


DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data"


def _read_entries(paths: Sequence[Path]) -> list[Entry]:
    """Read raw entry mappings from JSONL files or directories of them."""
    files: list[Path] = []
    for path in paths:
        files.extend(sorted(path.glob("*.jsonl")) if path.is_dir() else [path])
    entries: list[Entry] = []
    for file in files:
        with file.open(encoding="utf-8") as fh:
            entries.extend(json.loads(line) for line in fh if line.strip())
    return entries


def format_stats(stats: Mapping[str, GroupStats]) -> str:
    """Render style statistics as text, headed by the corpus version."""
    lines = [f"Oye Corpus v{CORPUS_VERSION}"]
    for name, g in stats.items():
        lines.append(
            f"{name}: count={g['count']} median_words={g['median_words']:.1f} "
            f"lowercase_start={g['pct_lowercase_start']:.1f}% typo={g['pct_typo']:.1f}%"
        )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    """Print style statistics for the given paths (default: corpus/data/)."""
    args = list(sys.argv[1:] if argv is None else argv)
    paths = [Path(a) for a in args] or [DEFAULT_DATA_DIR]
    missing = [p for p in paths if not p.exists()]
    if missing:
        print(f"error: path not found: {', '.join(str(p) for p in missing)}", file=sys.stderr)
        return 1
    print(format_stats(style_stats(_read_entries(paths))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
