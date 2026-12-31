"""Checks that mkdocs.yml and the docs/ directory stay in sync."""

from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent
CONFIG = yaml.safe_load((ROOT / "mkdocs.yml").read_text(encoding="utf-8"))


def _nav_files(items: object) -> list[str]:
    files: list[str] = []
    if isinstance(items, str):
        files.append(items)
    elif isinstance(items, list):
        for item in items:
            files.extend(_nav_files(item))
    elif isinstance(items, dict):
        for value in items.values():
            files.extend(_nav_files(value))
    return files


def test_quickstart_is_first() -> None:
    assert _nav_files(CONFIG["nav"])[0] == "quickstart.md"


def test_every_doc_is_in_nav() -> None:
    on_disk = {p.name for p in (ROOT / "docs").glob("*.md")}
    assert on_disk - set(_nav_files(CONFIG["nav"])) == set()


def test_every_nav_entry_exists() -> None:
    for entry in _nav_files(CONFIG["nav"]):
        assert (ROOT / "docs" / entry).is_file(), entry


def test_docs_extra_declared() -> None:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "mkdocs-material" in text
