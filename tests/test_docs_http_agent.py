"""Checks that docs/http-agent.md documents the HTTP connector."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOC = (ROOT / "docs" / "http-agent.md").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "term",
    [
        "OYE_HTTP_URL",
        "OYE_HTTP_TOKEN",
        "OYE_HTTP_HEADERS",
        "session_id",
        "confidence",
        "fallback",
        "intent",
        "curl",
        "HTTPServer",
        "--url",
        "--timeout",
        "HTTPAgentError",
        "## Errors and retries",
    ],
)
def test_doc_mentions(term: str) -> None:
    assert term in DOC


def test_doc_has_no_cost_figures() -> None:
    assert not re.search(r"[$€]|\bUSD\b", DOC)


def test_doc_in_nav_and_linked() -> None:
    assert "http-agent.md" in (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    for page in ("testing.md", "cli.md"):
        assert "http-agent.md" in (ROOT / "docs" / page).read_text(encoding="utf-8")
