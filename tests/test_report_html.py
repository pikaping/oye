"""Tests for the HTML report renderer."""

from __future__ import annotations

from corpus.loader import REGIONS
from oye.test.html_report import render_html
from oye.test.report import Stats, Summary


def _summary(by_intent: dict[str, Stats] | None = None) -> Summary:
    return Summary(
        overall=Stats(total=4, fallbacks=1, correct=2),
        by_region={r: Stats() for r in REGIONS},
        by_intent=by_intent if by_intent is not None else {"greet": Stats(4, 1, 2)},
        typo=Stats(2, 1, 1),
        no_typo=Stats(2, 0, 1),
    )


def test_document_structure_and_percentages() -> None:
    html = render_html(_summary())
    assert html.lower().startswith("<!doctype html>")
    assert "<table>" in html
    assert "<script" not in html
    assert "25.0%" in html
    assert "50.0%" in html


def test_intent_is_escaped() -> None:
    html = render_html(_summary({"<b>x</b>": Stats(1, 0, 1)}))
    assert "<b>x</b>" not in html
    assert "&lt;b&gt;x&lt;/b&gt;" in html


def test_title_is_escaped() -> None:
    assert "&lt;i&gt;" in render_html(_summary(), title="<i>")


def test_zero_phrases() -> None:
    empty = Summary(
        overall=Stats(),
        by_region={r: Stats() for r in REGIONS},
        by_intent={},
        typo=Stats(),
        no_typo=Stats(),
    )
    html = render_html(empty)
    assert "Phrases: 0" in html
    assert "0.0%" in html


def test_region_with_zeros_listed() -> None:
    html = render_html(_summary())
    region = next(iter(REGIONS))
    assert f"<td>{region}</td><td class=\"n\">0</td>" in html


def test_deterministic() -> None:
    assert render_html(_summary()) == render_html(_summary())
