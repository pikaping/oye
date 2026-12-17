"""Tests for oye.generate.entries."""

from pathlib import Path

import pytest

from corpus.loader import FEATURES, Entry, load_corpus
from oye.generate.base import FakeVariantGenerator
from oye.generate.entries import build_variant_entries, infer_features, write_jsonl

SRC = Entry(
    id="oye-0001",
    text="¿Me puedes ayudar, por favor? Qué lío",
    intent="help",
    region="es-MX",
    features=("slang",),
    synthetic=False,
)


@pytest.mark.parametrize(
    ("source", "variant", "expect_typo"),
    [
        ("¿Cuánto tengo?", "cuanto tengo?", True),
        ("¿Cuánto tengo?", "¿cuánto tengo?", True),
        ("¿Cuánto tengo?", "¿Cuánto tengo?!", False),
        ("Cuánto tengo", "Cuánto tengo ya", False),
        ("Hola qué tal", "hola qué tal", True),
        ("hola qué tal", "Hola qué tal", False),
        ("Qué lío con la tarjeta", "Qué lio con la tarjeta", True),
        ("Dime cuánto tengo", "Dime cuanto tengo", True),
        ("Dime el saldo, wey", "Dime el zaldo, wey", True),
        ("Dime el saldo, wey", "Dime el slado, wey", True),
        ("Dime el saldo, wey", "Dime el SALDO, wey", False),
        ("Dime el saldo, wey", "Dime el saldo, wey jaja", False),
        ("Ola, kiero ver mi saldo", "ola, kiero ver mi saldo", True),
        ("Xfa, ¿cuánto me queda?", "xfa, cuanto me queda?", True),
        ("Mi tarjeta no va", "Mi tarjeta no ba", True),
    ],
)
def test_infer_features_typo_ignores_opening_marks(
    source: str, variant: str, expect_typo: bool
) -> None:
    assert ("typo" in infer_features(source, variant)) is expect_typo


def test_fake_generator_on_entry_starting_with_question_mark() -> None:
    src = Entry(
        id="oye-0002",
        text="¿Cuánto tengo?",
        intent="balance",
        region="es-MX",
        features=("slang",),
        synthetic=False,
    )
    texts = FakeVariantGenerator().generate(src, 5)
    out = build_variant_entries(src, texts, 10)
    assert len(out) == 5
    assert any(e.text[:1] == "c" or e.text[:2] == "¿c" for e in out)
    for e in out:
        if e.text.lstrip("¿¡")[:1].islower():
            assert "typo" in e.features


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
