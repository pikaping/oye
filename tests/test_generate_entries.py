"""Tests for oye.generate.entries."""

from pathlib import Path

from corpus.loader import FEATURES, Entry, load_corpus
from oye.generate.entries import build_variant_entries, write_jsonl

SRC = Entry(
    id="oye-0001",
    text="¿Me puedes ayudar, por favor? Qué lío",
    intent="help",
    region="es-MX",
    features=("slang",),
    synthetic=False,
)


def test_inherits_and_synthetic() -> None:
    out = build_variant_entries(SRC, ["me puedes ayudar xfa? que lio"], 50)
    assert len(out) == 1
    e = out[0]
    assert e.id == "oye-0050" and e.synthetic is True
    assert (e.intent, e.region) == ("help", "es-MX")
    assert {"typo", "missing-opening-mark", "abbreviation"} <= set(e.features)
    assert set(e.features) <= FEATURES


def test_drops_empty_identical_duplicates() -> None:
    texts = ["", "   ", SRC.text, "ayuda xfa", "ayuda xfa", "otra"]
    out = build_variant_entries(SRC, texts, 7)
    assert [e.text for e in out] == ["ayuda xfa", "otra"]
    assert [e.id for e in out] == ["oye-0007", "oye-0008"]


def test_roundtrip_validates(tmp_path: Path) -> None:
    out = build_variant_entries(SRC, ["¿Me ayudas? Qué lío jaja", "me ayudas? que lio"], 100)
    path = tmp_path / "v.jsonl"
    write_jsonl(out, path)
    assert "ó" not in path.read_text(encoding="utf-8") or "\\u" not in path.read_text(
        encoding="utf-8"
    )
    assert load_corpus(path) == out


def test_write_keeps_non_ascii(tmp_path: Path) -> None:
    out = build_variant_entries(SRC, ["¿Qué onda, güey?"], 1)
    path = tmp_path / "v.jsonl"
    write_jsonl(out, path)
    assert "¿Qué onda, güey?" in path.read_text(encoding="utf-8")
