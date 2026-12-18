"""Tests for CORPUS_VERSION and its presence in the stats output."""

import corpus
from corpus import loader
from corpus.stats import main


def test_corpus_version_constant() -> None:
    assert loader.CORPUS_VERSION == "0.3"
    assert corpus.CORPUS_VERSION == loader.CORPUS_VERSION
    assert "CORPUS_VERSION" in corpus.__all__


def test_stats_output_includes_version(capsys) -> None:
    assert main([]) == 0
    out = capsys.readouterr().out
    assert out.splitlines()[0] == f"Oye Corpus v{loader.CORPUS_VERSION}"
    assert "synthetic:" in out and "real:" in out
