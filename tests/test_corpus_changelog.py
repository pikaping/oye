"""Tests for corpus/CHANGELOG.md."""

import re
from pathlib import Path

from corpus import load_corpus

ROOT = Path(__file__).resolve().parent.parent
CHANGELOG = ROOT / "corpus" / "CHANGELOG.md"


def test_changelog_exists_and_mentions_version() -> None:
    assert CHANGELOG.is_file()
    assert "0.3" in CHANGELOG.read_text(encoding="utf-8")


def test_changelog_count_matches_corpus() -> None:
    total = sum(len(load_corpus(str(p))) for p in sorted((ROOT / "corpus" / "data").glob("*.jsonl")))
    match = re.search(r"(\d+) phrases", CHANGELOG.read_text(encoding="utf-8"))
    assert match is not None
    assert int(match.group(1)) == total


def test_readme_links_changelog() -> None:
    assert "(CHANGELOG.md)" in (ROOT / "corpus" / "README.md").read_text(encoding="utf-8")
