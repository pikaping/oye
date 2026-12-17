"""Tests for oye.generate base interface and the fake generator."""

import pytest

from corpus.loader import Entry
from oye.generate import FakeVariantGenerator, VariantGenerator


def _entry(text: str = "¿Me puedes ayudar, por favor? Qué lío") -> Entry:
    return Entry(id="x-1", text=text, intent="help", region="es-ES", features=())


def test_fake_satisfies_protocol() -> None:
    gen: VariantGenerator = FakeVariantGenerator()
    assert gen.generate(_entry(), 1)


@pytest.mark.parametrize("n", [0, 1, 3, 10])
def test_exact_count_unique_and_not_original(n: int) -> None:
    entry = _entry()
    out = FakeVariantGenerator().generate(entry, n)
    assert len(out) == n
    assert len(set(out)) == n
    assert entry.text not in out


def test_deterministic() -> None:
    gen = FakeVariantGenerator()
    assert gen.generate(_entry(), 5) == gen.generate(_entry(), 5)


def test_transformations_applied() -> None:
    out = FakeVariantGenerator().generate(_entry(), 15)
    assert any("xfa" in v for v in out)
    assert any("¿" not in v for v in out)
    assert any("é" not in v and "í" not in v for v in out)
    assert any(v == v.lower() for v in out)


def test_typo_quota_without_all_lowercase() -> None:
    from oye.generate.entries import infer_features

    entry = _entry("Qué lío con la tarjeta, wey")
    out = FakeVariantGenerator().generate(entry, 6)
    typos = [v for v in out if "typo" in infer_features(entry.text, v)]
    assert len(typos) * 3 >= len(out)
    assert any(v[:1].isupper() for v in typos)
    assert any(v[:1].islower() for v in typos)


def test_already_plain_text_still_gives_variants() -> None:
    out = FakeVariantGenerator().generate(_entry("hola"), 4)
    assert len(set(out)) == 4 and "hola" not in out


def test_negative_n_rejected() -> None:
    with pytest.raises(ValueError):
        FakeVariantGenerator().generate(_entry(), -1)
