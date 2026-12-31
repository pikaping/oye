"""Docs index and English-only checks for docs/*.md."""

import re
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"

# Spanish function words used to spot Spanish prose. Words that are also common
# English words ("no", "a", "me", "son", "es"...) are deliberately left out.
STOPWORDS = {
    "el", "la", "los", "las", "de", "del", "que", "y", "en", "un", "una",
    "por", "con", "para", "se", "su", "sus", "al", "lo", "como", "cómo",
    "pero", "esto", "este", "esta", "estos", "está", "muy", "también", "qué",
    "le", "si", "más", "entre", "sobre", "cada", "donde", "ha", "desde",
}
MIN_WORDS = 6  # shorter lines are too ambiguous to judge
MIN_STOPWORDS = 3
MIN_DENSITY = 0.25


def _doc_files() -> list[Path]:
    return sorted(p for p in DOCS.glob("*.md") if p.name != "README.md")


def test_index_links_every_doc() -> None:
    index = (DOCS / "README.md").read_text(encoding="utf-8")
    for doc in _doc_files():
        assert f"({doc.name})" in index, f"{doc.name} not linked from docs/README.md"
    assert "/blob/main/corpus/SCHEMA.md)" in index


def test_index_links_resolve() -> None:
    index = (DOCS / "README.md").read_text(encoding="utf-8")
    for target in re.findall(r"\]\(([^)#]+)\)", index):
        if target.startswith("http"):
            continue
        assert (DOCS / target).exists(), target


def _prose(text: str) -> list[str]:
    """Return the non-empty prose lines of a Markdown text.

    Fenced code blocks, inline code and quoted text ("..." or “...”) are removed,
    so quoted Spanish examples are exempt from the English-only check.
    """
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"`[^`]*`", "", text)
    text = re.sub(r"\"[^\"]*\"|“[^”]*”", "", text)
    return [line for line in text.splitlines() if line.strip()]


def _looks_spanish(line: str) -> bool:
    """Heuristic: 6+ words, at least 3 Spanish stopwords and over 25% density."""
    words = re.findall(r"[^\W\d_]+", line.lower())
    if len(words) < MIN_WORDS:
        return False
    hits = sum(w in STOPWORDS for w in words)
    return hits >= MIN_STOPWORDS and hits / len(words) > MIN_DENSITY


def test_looks_spanish_detects_spanish() -> None:
    for line in (
        "Este documento explica cómo configurar el agente para probar frases",
        "Los datos de la prueba se guardan en el archivo del corpus",
        "Aquí se describe la configuración del probador de agentes",
        "Esto es lo que no se puede hacer",
    ):
        assert _looks_spanish(line), line


def test_looks_spanish_accepts_english() -> None:
    for line in (
        "This document explains how to configure the agent to test phrases",
        "Run the tests with pytest and check that no file is missing",
        "The corpus is a JSONL file with one phrase per line",
        "Set the variable to a valid value before you run it",
        "No",
    ):
        assert not _looks_spanish(line), line


def test_docs_are_english() -> None:
    for doc in _doc_files() + [DOCS / "README.md"]:
        for line in _prose(doc.read_text(encoding="utf-8")):
            assert not _looks_spanish(line), f"{doc.name}: Spanish-looking text: {line!r}"
