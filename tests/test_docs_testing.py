"""The testing doc must exist, be linked, and explain the no-credentials guarantee."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "testing.md"


def test_doc_covers_fakes_mocks_and_no_credentials() -> None:
    text = DOC.read_text(encoding="utf-8").lower()
    for needle in ("fake", "mocks", "credentials", "network", "pendiente del autor"):
        assert needle in text


def test_doc_lists_every_integration_suite() -> None:
    text = DOC.read_text(encoding="utf-8")
    for path in [*(ROOT / "tests").glob("test_integration_*.py"), ROOT / "tests" / "test_cli_e2e.py"]:
        assert path.name in text


def test_doc_linked_from_index() -> None:
    assert "testing.md" in (ROOT / "docs" / "README.md").read_text(encoding="utf-8")
