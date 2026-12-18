"""Oye Corpus: colloquial Spanish dataset, schema and loader."""

from corpus.loader import (
    CORPUS_VERSION,
    CorpusError,
    Entry,
    load_corpus,
    validate_entry,
)

__all__ = ["CORPUS_VERSION", "Entry", "CorpusError", "load_corpus", "validate_entry"]
