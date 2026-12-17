"""Turn generated variant texts into validated, synthetic corpus entries."""

from __future__ import annotations

import json
import re
import unicodedata
from collections.abc import Iterable
from pathlib import Path

from corpus.loader import FEATURES, Entry, validate_entry

_ABBREVIATIONS = re.compile(
    r"\b(xfa|xq|pq|porfa|tb|tmb|q|k|xk|msj|dnd|x)\b", re.IGNORECASE
)


def _strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text)
    kept = "".join(c for c in decomposed if unicodedata.category(c) != "Mn" or c == "̃")
    return unicodedata.normalize("NFC", kept)


def _first_letter(text: str) -> str:
    """Return the first alphabetic character, skipping leading ``¿``/``¡``."""
    stripped = text.lstrip("¿¡ ")
    return stripped[:1] if stripped[:1].isalpha() else ""


def _swapped_letters(source: str, text: str) -> bool:
    """Return True if ``text`` differs from ``source`` by one changed letter.

    Also true for two adjacent letters transposed. Case-only differences do not
    count (those are handled by the lowercase rule).
    """
    a, b = source.lower(), text.lower()
    if len(a) != len(b):
        return False
    diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    if len(diff) == 1:
        i = diff[0]
        return a[i].isalpha() and b[i].isalpha()
    if len(diff) == 2 and diff[1] == diff[0] + 1:
        i, j = diff
        return (
            a[i] == b[j] and a[j] == b[i] and all(c.isalpha() for c in (a[i], a[j]))
        )
    return False


def infer_features(source_text: str, text: str) -> tuple[str, ...]:
    """Infer coarse features of ``text`` (a variant of ``source_text``)."""
    found: list[str] = []
    def accents(t: str) -> int:
        return sum(1 for a, b in zip(_strip_accents(t), t) if a != b)

    lost_accents = accents(text) < accents(source_text) and any(
        c.isalpha() for c in text
    )
    src_first, new_first = _first_letter(source_text), _first_letter(text)
    lowercased = src_first.isupper() and new_first.islower()
    if lost_accents or lowercased or _swapped_letters(source_text, text):
        found.append("typo")
    if (("?" in text and "¿" not in text) or ("!" in text and "¡" not in text)) and (
        "¿" in source_text or "¡" in source_text
    ):
        found.append("missing-opening-mark")
    if _ABBREVIATIONS.search(text) and not _ABBREVIATIONS.search(source_text):
        found.append("abbreviation")
    return tuple(f for f in found if f in FEATURES)


def build_variant_entries(
    source: Entry, texts: Iterable[str], start_id: int
) -> list[Entry]:
    """Build synthetic entries from variant ``texts`` of ``source``.

    Ids are ``oye-NNNN`` starting at ``start_id``. Empty, source-identical and
    duplicate variants are dropped. Every entry is validated.
    """
    if start_id < 0:
        raise ValueError("start_id must be non-negative")
    seen = {source.text}
    entries: list[Entry] = []
    for text in texts:
        if not text or not text.strip() or text in seen:
            continue
        seen.add(text)
        entry = Entry(
            id=f"oye-{start_id + len(entries):04d}",
            text=text,
            intent=source.intent,
            region=source.region,
            features=infer_features(source.text, text),
            synthetic=True,
        )
        validate_entry(entry_to_dict(entry))
        entries.append(entry)
    return entries


def entry_to_dict(entry: Entry) -> dict[str, object]:
    """Return the JSON-serializable form of ``entry``."""
    return {
        "id": entry.id,
        "text": entry.text,
        "intent": entry.intent,
        "region": entry.region,
        "features": list(entry.features),
        "synthetic": entry.synthetic,
    }


def write_jsonl(entries: Iterable[Entry], path: str | Path) -> None:
    """Write ``entries`` as UTF-8 JSONL (no ASCII escaping), overwriting ``path``."""
    lines = [
        json.dumps(entry_to_dict(e), ensure_ascii=False) + "\n" for e in entries
    ]
    Path(path).write_text("".join(lines), encoding="utf-8")
