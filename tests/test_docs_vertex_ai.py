"""Checks that docs/vertex-ai.md documents the Vertex AI connector."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOC = (ROOT / "docs" / "vertex-ai.md").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "term",
    [
        'pip install "oye[vertex]"',
        "GOOGLE_CLOUD_PROJECT",
        "VERTEX_AI_MODEL",
        "VERTEX_AI_LOCATION",
        "VERTEX_AI_SYSTEM_PROMPT",
        "GOOGLE_APPLICATION_CREDENTIALS",
        "Application Default Credentials",
        "gcloud auth application-default login",
        "roles/aiplatform.user",
        "VertexAIError",
        "## Errors and retries",
    ],
)
def test_doc_mentions(term: str) -> None:
    assert term in DOC


def test_doc_has_no_cost_figures() -> None:
    assert not re.search(r"[$€]|\bUSD\b", DOC)


def test_doc_links_official_pricing_page() -> None:
    assert "https://cloud.google.com/vertex-ai/generative-ai/pricing" in DOC


def test_doc_in_nav_and_linked() -> None:
    assert "vertex-ai.md" in (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    for page in ("testing.md", "cli.md"):
        assert "vertex-ai.md" in (ROOT / "docs" / page).read_text(encoding="utf-8")
