"""Checks that docs/dialogflow-cx.md documents the connector's configuration."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOC = (ROOT / "docs" / "dialogflow-cx.md").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "term",
    [
        "GOOGLE_CLOUD_PROJECT",
        "DIALOGFLOW_CX_LOCATION",
        "DIALOGFLOW_CX_AGENT_ID",
        "DIALOGFLOW_CX_ENVIRONMENT",
        "GOOGLE_APPLICATION_CREDENTIALS",
        "--language",
        "--environment",
        "Application Default Credentials",
        "## Errors and retries",
        "DialogflowCXError",
        "ServiceUnavailable",
        "DeadlineExceeded",
        "ResourceExhausted",
        "NotFound",
        "PermissionDenied",
        "retries",
        "backoff",
    ],
)
def test_doc_mentions(term: str) -> None:
    assert term in DOC


def test_doc_has_no_cost_figures() -> None:
    assert not re.search(r"[$€]|\bUSD\b", DOC)


def test_corpus_readme_links_notebook_and_doc() -> None:
    text = (ROOT / "corpus" / "README.md").read_text(encoding="utf-8")
    assert "oye_corpus_dialogflow_cx.ipynb" in text
    assert "docs/dialogflow-cx.md" in text


def test_doc_links_official_pricing_page() -> None:
    assert "https://cloud.google.com/dialogflow/pricing" in DOC
