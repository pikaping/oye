"""Tests for docs/anonymization.md."""

import re
from pathlib import Path

from corpus.anonymize import PLACEHOLDERS

ROOT = Path(__file__).resolve().parent.parent
GUIDE = ROOT / "docs" / "anonymization.md"


def test_guide_exists_and_mentions_markers_and_command() -> None:
    text = GUIDE.read_text(encoding="utf-8")
    for marker in PLACEHOLDERS.values():
        assert marker in text
    assert "oye anonymize" in text
    assert "possible-pii" in text


def test_links_exist() -> None:
    for doc in (GUIDE, ROOT / "corpus" / "README.md", ROOT / "docs" / "cli.md"):
        for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", doc.read_text(encoding="utf-8")):
            if "://" in target:
                continue
            assert (doc.parent / target).exists(), f"{doc.name}: {target}"


def test_linked_from_readme_and_cli() -> None:
    assert "anonymization.md" in (ROOT / "corpus" / "README.md").read_text(encoding="utf-8")
    assert "anonymization.md" in (ROOT / "docs" / "cli.md").read_text(encoding="utf-8")
