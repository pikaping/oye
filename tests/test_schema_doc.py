"""SCHEMA.md must stay in sync with schema.json."""
import json
import re
from pathlib import Path

from corpus.loader import validate_entry

CORPUS = Path(__file__).resolve().parent.parent / "corpus"
DOC = (CORPUS / "SCHEMA.md").read_text(encoding="utf-8")
SCHEMA = json.loads((CORPUS / "schema.json").read_text(encoding="utf-8"))


def test_mentions_every_property() -> None:
    for prop in SCHEMA["properties"]:
        assert f"`{prop}`" in DOC


def test_mentions_version_and_sections() -> None:
    assert SCHEMA["version"] in DOC
    assert "## Schema version" in DOC
    assert "### Changes from v0.1" in DOC
    assert "not validated against `synthetic`" in DOC


def test_json_examples_validate() -> None:
    blocks = re.findall(r"```json\n(.*?)```", DOC, re.S)
    assert len(blocks) >= 2
    for block in blocks:
        for line in block.strip().splitlines():
            validate_entry(json.loads(line))


def test_style_calibration_section() -> None:
    assert "## Style calibration" in DOC
    assert "`low-typo-ratio`" in DOC
    assert "`long-median-length`" in DOC
    assert "median" in DOC and "6 words" in DOC and "10 words" in DOC
    assert "does not require a lowercase initial" in DOC or "lowercase initial is not required" in DOC


def test_v02_example_uses_new_fields() -> None:
    assert '"source"' in DOC and '"notes"' in DOC
