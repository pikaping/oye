"""Common interface and a deterministic fake for variant generators."""

from __future__ import annotations

import itertools
import re
import unicodedata
from collections.abc import Callable
from typing import Protocol

from corpus.loader import Entry


class VariantGenerator(Protocol):
    """Produces colloquial variants of a corpus entry."""

    def generate(self, entry: Entry, n: int) -> list[str]:
        """Return exactly ``n`` distinct variants, none equal to ``entry.text``."""
        ...


def _strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text)
    kept = "".join(c for c in decomposed if c != "́")
    return unicodedata.normalize("NFC", kept)


def _strip_opening(text: str) -> str:
    return text.replace("¿", "").replace("¡", "")


def _xfa(text: str) -> str:
    return re.sub(r"por favor", "xfa", text, flags=re.IGNORECASE)


_LETTER_SWAPS = {"v": "b", "b": "v", "s": "z", "c": "k", "z": "s"}


def _swap_letter(text: str) -> str:
    """Change the first swappable letter (v/b, s/z, c/k), keeping its case."""
    for i, ch in enumerate(text):
        repl = _LETTER_SWAPS.get(ch.lower())
        if repl:
            return text[:i] + (repl.upper() if ch.isupper() else repl) + text[i + 1 :]
    return text


# Order matters: typo transforms (accents, letter swap, lowercase) alternate
# with non-typo ones so a batch meets the one-third typo quota without every
# variant starting in lowercase.
_TRANSFORMS: tuple[Callable[[str], str], ...] = (
    _strip_accents,
    _swap_letter,
    _strip_opening,
    _xfa,
    str.lower,
)
_SUFFIXES: tuple[str, ...] = ("", " jaja", " xd", " porfa", " jeje", " ya", " va")


class FakeVariantGenerator:
    """Deterministic generator based on simple colloquial transformations."""

    def generate(self, entry: Entry, n: int) -> list[str]:
        if n < 0:
            raise ValueError("n must be non-negative")
        if n == 0:
            return []
        seen = {entry.text}
        out: list[str] = []
        for suffix in _SUFFIXES:
            for size in range(1, len(_TRANSFORMS) + 1):
                for combo in itertools.combinations(_TRANSFORMS, size):
                    text = entry.text
                    for fn in combo:
                        text = fn(text)
                    text += suffix
                    if text not in seen:
                        seen.add(text)
                        out.append(text)
                        if len(out) == n:
                            return out
        raise ValueError(f"cannot produce {n} distinct variants for {entry.text!r}")
