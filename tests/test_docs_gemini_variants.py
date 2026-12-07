"""The Gemini variants doc must exist, list the env vars and avoid invented costs."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "gemini-variants.md"


def test_doc_exists_and_mentions_setup() -> None:
    text = DOC.read_text(encoding="utf-8")
    for needle in (
        'pip install "oye[gemini]"',
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "python -m oye.generate",
        "--per-entry",
        "synthetic: true",
        "typo",
        "https://ai.google.dev/pricing",
    ):
        assert needle in text


def test_doc_has_no_cost_figures() -> None:
    text = DOC.read_text(encoding="utf-8")
    assert not re.search(r"[$€]|\bUSD\b", text)
