"""Tests for oye.generate.batch and the generate CLI."""

import pytest

from corpus.loader import Entry, load_corpus
from corpus.validate import normalize_text, validate_paths
from oye.generate.__main__ import main
from oye.generate.batch import BatchQualityError, generate_batch
from oye.generate.entries import write_jsonl

SRC = [
    Entry("oye-0007", "Me puedes decir mi saldo, por favor", "balance", "es-MX", ("slang",)),
    Entry("oye-0003", "Qué lío con la tarjeta", "card", "es-ES", ("slang",)),
]


class Fixed:
    def __init__(self, texts: list[str]) -> None:
        self.texts = texts

    def generate(self, entry: Entry, n: int) -> list[str]:
        return self.texts[:n]


def test_batch_quality_and_ids(tmp_path) -> None:
    out = generate_batch(SRC, __import__("oye.generate", fromlist=["x"]).FakeVariantGenerator(), 4)
    assert out
    assert all(e.synthetic and e.features for e in out)
    assert sum("typo" in e.features for e in out) * 3 >= len(out)
    assert [e.id for e in out] == [f"oye-{8 + i:04d}" for i in range(len(out))]
    existing = {normalize_text(e.text) for e in SRC}
    norms = [normalize_text(e.text) for e in out]
    assert not existing & set(norms) and len(set(norms)) == len(norms)
    path = tmp_path / "out.jsonl"
    write_jsonl(out, path)
    assert not [i for i in validate_paths([path]) if i.severity == "error"]


def test_drops_featureless_and_duplicates() -> None:
    gen = Fixed(["me puedes decir mi saldo xfa", "Otra frase normal", "me puedes decir mi saldo xfa."])
    out = generate_batch(SRC[:1], gen, 3)
    assert [e.text for e in out] == ["me puedes decir mi saldo xfa"]


def test_typo_quota_drops_plain_and_errors() -> None:
    gen = Fixed(["Me puedes decir mi saldo xfa", "Me puedes decir mi saldo xfa jaja", "Dime el saldo xfa"])
    with pytest.raises(BatchQualityError):
        generate_batch(SRC[:1], gen, 3)


def test_main_fake(tmp_path, capsys) -> None:
    inp, out = tmp_path / "in.jsonl", tmp_path / "out.jsonl"
    write_jsonl(SRC, inp)
    assert main(["--input", str(inp), "--output", str(out), "--per-entry", "4"]) == 0
    entries = load_corpus(out)
    assert entries and all(e.synthetic for e in entries)
    assert entries[0].id == "oye-0008"


def test_main_gemini_without_key(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    inp = tmp_path / "in.jsonl"
    write_jsonl(SRC, inp)
    rc = main(["--generator", "gemini", "--input", str(inp), "--output", str(tmp_path / "o.jsonl")])
    assert rc == 1
    assert "not configured" in capsys.readouterr().err


def test_enye_is_not_a_duplicate_of_n() -> None:
    # Variants carry "xfa" (abbreviation) so only duplicate detection can drop them.
    src = [Entry("oye-0001", "Mi año de cuenta", "balance", "es-ES", ("typo",))]
    out = generate_batch(src, Fixed(["mi ano de cuenta xfa"]), 1)
    assert [e.text for e in out] == ["mi ano de cuenta xfa"]

    src = [Entry("oye-0001", "Mi ano de cuenta", "balance", "es-ES", ("typo",))]
    out = generate_batch(src, Fixed(["mi año de cuenta xfa"]), 1)
    assert [e.text for e in out] == ["mi año de cuenta xfa"]


def test_case_variant_of_enye_is_a_duplicate() -> None:
    # Variant differs only in case and lost opening mark, so it has a feature
    # but the same normalized key: only duplicate detection can drop it.
    src = [Entry("oye-0001", "año nuevo ¿ya?", "balance", "es-ES", ("slang",))]
    assert generate_batch(src, Fixed(["Año nuevo ya?"]), 1) == []
