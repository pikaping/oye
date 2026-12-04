"""The Dialogflow CX doc must exist, list the env vars and avoid invented costs."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "dialogflow-cx.md"


def test_doc_exists_and_mentions_env_vars() -> None:
    text = DOC.read_text(encoding="utf-8")
    for name in (
        "GOOGLE_CLOUD_PROJECT",
        "DIALOGFLOW_CX_LOCATION",
        "DIALOGFLOW_CX_AGENT_ID",
        "GOOGLE_APPLICATION_CREDENTIALS",
    ):
        assert name in text
    assert "https://cloud.google.com/dialogflow/pricing" in text


def test_doc_has_no_cost_figures() -> None:
    text = DOC.read_text(encoding="utf-8")
    assert not re.search(r"[$€]|\bUSD\b", text)


def test_corpus_readme_links_notebook_and_doc() -> None:
    text = (ROOT / "corpus" / "README.md").read_text(encoding="utf-8")
    assert "oye_corpus_dialogflow_cx.ipynb" in text
    assert "docs/dialogflow-cx.md" in text
