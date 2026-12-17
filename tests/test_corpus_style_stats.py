from corpus.stats import (
    median_words,
    pct_lowercase_start,
    pct_typo,
    starts_lowercase,
    style_stats,
)


def _e(text: str, synthetic: bool | None = True, features: list[str] | None = None) -> dict:
    entry: dict = {"text": text, "features": features or []}
    if synthetic is not None:
        entry["synthetic"] = synthetic
    return entry


def test_empty_inputs() -> None:
    assert median_words([]) == 0.0
    assert pct_lowercase_start([]) == 0.0
    assert pct_typo([]) == 0.0
    stats = style_stats([])
    assert stats["synthetic"]["count"] == 0
    assert stats["real"]["median_words"] == 0.0


def test_median_odd_and_even() -> None:
    assert median_words(["a", "a b", "a b c"]) == 2.0
    assert median_words(["a", "a b", "a b c", "a b c d"]) == 2.5


def test_opening_marks_are_skipped() -> None:
    assert starts_lowercase("¿cuanto es?")
    assert starts_lowercase("¡hola!")
    assert not starts_lowercase("¿Cuanto es?")
    assert not starts_lowercase("¡Hola!")
    assert not starts_lowercase("123 ¿")
    assert not starts_lowercase("")


def test_percentages() -> None:
    assert pct_lowercase_start(["hola", "Hola", "¿que?", "¡Ey!"]) == 50.0
    entries = [_e("a", features=["typo"]), _e("b"), _e("c"), _e("d", features=["typo", "slang"])]
    assert pct_typo(entries) == 50.0


def test_split_synthetic_and_real() -> None:
    entries = [
        _e("hola que tal", True, ["typo"]),
        _e("Hola", False),
        _e("¿Que pasa ahi?", None, ["typo"]),
    ]
    stats = style_stats(entries)
    assert stats["synthetic"]["count"] == 1
    assert stats["synthetic"]["pct_lowercase_start"] == 100.0
    assert stats["synthetic"]["pct_typo"] == 100.0
    assert stats["synthetic"]["median_words"] == 3.0
    assert stats["real"]["count"] == 2  # missing flag counts as real
    assert stats["real"]["pct_lowercase_start"] == 0.0
    assert stats["real"]["pct_typo"] == 50.0
    assert stats["real"]["median_words"] == 2.0


def test_features_none_or_missing_and_missing_text() -> None:
    from corpus.stats import group_stats

    entries = [{"text": "q pasa wey", "features": None}, {"text": "ola"}, {}]
    stats = group_stats(entries)
    assert stats["count"] == 3
    assert stats["pct_typo"] == 0.0
    assert stats["median_words"] == 1.0  # 3, 1, 0 words
    assert stats["pct_lowercase_start"] == 200.0 / 3


def test_word_count_ignores_extra_whitespace() -> None:
    from corpus.stats import word_count

    assert word_count("  xq   no  me  llega   el   paquete ") == 6
    assert word_count("") == 0


def test_style_stats_accepts_generator_and_leading_space() -> None:
    gen = (e for e in [_e("  ey q tal toy sin saldo", True, ["typo"]), _e("Wenas", False)])
    stats = style_stats(gen)
    assert stats["synthetic"]["pct_lowercase_start"] == 100.0
    assert stats["real"]["pct_lowercase_start"] == 0.0
    assert stats["synthetic"]["median_words"] == 6.0
