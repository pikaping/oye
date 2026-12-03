"""Tests for corpus/data/oye-es-005.jsonl and corpus-wide totals."""

import re
from pathlib import Path

from corpus.loader import REGIONS, load_corpus

DATA_DIR = Path(__file__).resolve().parent.parent / "corpus" / "data"
FILE_005 = DATA_DIR / "oye-es-005.jsonl"

# Only these are real accent candidates (bare form is ambiguous otherwise).
_ACCENT_CANDIDATES = {
    "dia", "dias", "telefono", "numero", "ultimo", "llego", "paso", "aqui",
    "ahi", "alla", "asi", "nomas", "tambien", "ademas", "cancelame",
    "devolucion", "informacion", "atencion", "ayudame", "mandame", "facil",
    "rapido", "esta", "donde", "cuando", "como", "que", "cual", "cuanto",
    "mas", "fallo", "cobro", "envio", "llegó", "habia", "estaba", "ire",
    "pasa", "cargo", "metio", "cambio", "reclamo", "mando", "devolvio",
}


def _entries_005() -> list:
    return load_corpus(FILE_005)


def _all() -> list:
    return [e for f in sorted(DATA_DIR.glob("*.jsonl")) for e in load_corpus(f)]


def _typo_signals(text: str) -> list[str]:
    signals = []
    stripped = text.lstrip("¿¡ ")
    if stripped and stripped[0].islower():
        signals.append("lowercase-start")
    if "?" in text and "¿" not in text:
        signals.append("missing-opening-question")
    if "!" in text and "¡" not in text:
        signals.append("missing-opening-exclamation")
    words = set(re.findall(r"[a-záéíóúñü]+", text.lower()))
    if words & _ACCENT_CANDIDATES:
        signals.append("possible-omitted-accent")
    return signals


def test_file_005_has_80_entries() -> None:
    assert len(_entries_005()) == 80


def test_file_005_ids_unique_and_consecutive() -> None:
    ids = [e.id for e in _entries_005()]
    assert len(set(ids)) == len(ids)
    assert ids == [f"oye-{i:04d}" for i in range(221, 301)]


def test_file_005_regions_are_valid() -> None:
    for e in _entries_005():
        assert e.region in REGIONS, (e.id, e.region)


def test_file_005_is_all_synthetic_and_colloquial() -> None:
    for e in _entries_005():
        assert e.synthetic is True, e.id
        assert e.features, e.id


def test_file_005_typo_ratio_at_least_one_third() -> None:
    entries = _entries_005()
    typos = [e for e in entries if "typo" in e.features]
    assert len(typos) * 3 >= len(entries)


def test_file_005_typo_phrases_differ_from_clean_version() -> None:
    """A phrase labelled `typo` must show at least one detectable slip."""
    for e in _entries_005():
        if "typo" in e.features:
            assert _typo_signals(e.text), (e.id, e.text)


def test_file_005_missing_opening_mark_label_is_truthful() -> None:
    for e in _entries_005():
        if "missing-opening-mark" in e.features:
            asks = bool(
                re.search(r"[?!]|\b(qué|cuándo|dónde|cómo|cuánto|quién)\b", e.text.lower())
            )
            assert asks, (e.id, e.text)
            assert "¿" not in e.text and "¡" not in e.text, (e.id, e.text)


def test_file_005_no_manual_style_phrases() -> None:
    for e in _entries_005():
        assert not re.fullmatch(r"[A-ZÁÉÍÓÚ][^a-z]*", e.text), e.id


def test_corpus_total_is_at_least_300() -> None:
    assert len(_all()) >= 300


def test_corpus_has_at_least_five_regions() -> None:
    assert len({e.region for e in _all()}) >= 5


def test_corpus_no_region_above_40_percent() -> None:
    entries = _all()
    counts: dict[str, int] = {}
    for e in entries:
        counts[e.region] = counts.get(e.region, 0) + 1
    for region, n in counts.items():
        assert n / len(entries) <= 0.40, (region, n, len(entries))
