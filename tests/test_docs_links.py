"""Docs must not use relative links that leave docs/."""

from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"


def test_docs_have_no_links_leaving_docs() -> None:
    offenders = [
        str(p.relative_to(DOCS))
        for p in DOCS.rglob("*.md")
        if "](../" in p.read_text(encoding="utf-8")
    ]
    assert not offenders, f"Use absolute GitHub URLs instead of '](../': {offenders}"
