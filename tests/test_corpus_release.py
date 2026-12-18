"""Release-readiness checks for the corpus: strict validation, version and changelog consistency."""

import json
import re
from pathlib import Path

from corpus import load_corpus
from corpus.validate import NON_STRICT_CODES, validate_paths

CORPUS = Path(__file__).resolve().parent.parent / "corpus"


def test_full_corpus_passes_strict_validation() -> None:
    issues = validate_paths([CORPUS / "data"])
    blocking = [i for i in issues if i.severity == "error" or i.code not in NON_STRICT_CODES]
    assert blocking == [], "\n".join(str(i) for i in blocking)


def test_docs_cite_schema_version() -> None:
    version = json.loads((CORPUS / "schema.json").read_text(encoding="utf-8"))["version"]
    for name in ("README.md", "SCHEMA.md"):
        text = (CORPUS / name).read_text(encoding="utf-8")
        assert f"**{version}**" in text, f"{name} does not cite schema version {version}"


def test_changelog_count_matches_data() -> None:
    total = sum(len(load_corpus(str(p))) for p in sorted((CORPUS / "data").glob("*.jsonl")))
    counts = re.findall(r"(\d+) phrases", (CORPUS / "CHANGELOG.md").read_text(encoding="utf-8"))
    assert counts and int(counts[0]) == total
