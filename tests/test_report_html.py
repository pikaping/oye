"""Tests for the HTML report renderer."""

from __future__ import annotations

from html import escape

from corpus.loader import REGIONS
from oye.test.compare import Comparison, render_comparison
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


def _fail(i: str, text: str, region: str | None = "mx") -> dict:
    return {
        "id": i,
        "text": text,
        "expected_intent": "greet",
        "actual_intent": "other",
        "fallback": False,
        "correct": False,
        "region": region,
        "features": [],
    }


def test_failures_section_sorted_with_fields() -> None:
    html = render_html(_summary(), failures=[_fail("b2", "segundo"), _fail("a1", "primero")])
    assert "Failed phrases" in html
    assert "No failures" not in html
    assert html.index("a1") < html.index("b2")
    assert "<td>greet</td><td>other</td><td>mx</td>" in html


def test_no_failures_message() -> None:
    assert "No failures" in render_html(_summary(), failures=[])


def test_failures_omitted_by_default() -> None:
    assert "Failed phrases" not in render_html(_summary())


def test_failure_text_is_escaped() -> None:
    html = render_html(_summary(), failures=[_fail("x", "<b>a & b</b>")])
    assert "<b>a & b</b>" not in html
    assert "&lt;b&gt;a &amp; b&lt;/b&gt;" in html


def test_failure_text_keeps_accents_and_typos() -> None:
    text = "q onda wey, ke tal el dia d hoy? ñandú"
    html = render_html(_summary(), failures=[_fail("x", text)])
    assert text in html


def _cmp(regressions: list[str], fixes: list[str]) -> Comparison:
    return Comparison(0.5, 0.75, 0.25, 0.125, regressions, fixes, 8)


def test_comparison_omitted_by_default() -> None:
    assert "Comparison with previous run" not in render_html(_summary())


def test_comparison_section_with_lists() -> None:
    html = render_html(_summary(), comparison=_cmp(["a1", "a2"], ["b1"]))
    assert "<h2>Comparison with previous run</h2>" in html
    assert "50.0% -&gt; 75.0% (+25.0 pp)" in html
    assert "25.0% -&gt; 12.5% (-12.5 pp)" in html
    assert "Correct -&gt; incorrect (2): a1, a2" in html
    assert "Incorrect -&gt; correct (1): b1" in html


def test_comparison_empty_lists_show_none() -> None:
    html = render_html(_summary(), comparison=_cmp([], []))
    assert "Correct -&gt; incorrect (0): none" in html
    assert "Incorrect -&gt; correct (0): none" in html


def test_comparison_numbers_match_render_comparison() -> None:
    cmp = _cmp(["x"], [])
    html = render_html(_summary(), comparison=cmp)
    for line in render_comparison(cmp).splitlines():
        if line.startswith("- "):
            assert escape(line[2:]) in html


def test_comparison_ids_are_escaped() -> None:
    html = render_html(_summary(), comparison=_cmp(["<b>"], []))
    assert "&lt;b&gt;" in html
    assert "<b>" not in html
