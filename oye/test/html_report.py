"""Render a run `Summary` as a self-contained HTML document."""

from __future__ import annotations

from html import escape

from oye.test.compare import Comparison
from oye.test.report import Stats, Summary

_CSS = (
    "body{font-family:sans-serif;margin:2rem auto;max-width:48rem;color:#222}"
    "table{border-collapse:collapse;margin-bottom:1.5rem;width:100%}"
    "th,td{border:1px solid #ccc;padding:.3rem .6rem}"
    "th{background:#f3f3f3;text-align:left}"
    "td.n{text-align:right}"
)


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _table(title: str, rows: dict[str, Stats]) -> str:
    head = escape(title)
    out = [
        f"<h2>{head}</h2>",
        "<table>",
        f"<tr><th>{head}</th><th>Phrases</th><th>Fallback rate</th>"
        "<th>Intent accuracy</th></tr>",
    ]
    for name, s in rows.items():
        out.append(
            f"<tr><td>{escape(name)}</td><td class=\"n\">{s.total}</td>"
            f"<td class=\"n\">{_pct(s.fallback_rate)}</td>"
            f"<td class=\"n\">{_pct(s.intent_accuracy)}</td></tr>"
        )
    out.append("</table>")
    return "\n".join(out)


def _cell(value: object) -> str:
    return "" if value is None else escape(str(value))


def _failures_section(failures: list[dict]) -> str:
    out = ["<h2>Failed phrases</h2>"]
    if not failures:
        out.append("<p>No failures</p>")
        return "\n".join(out)
    out += [
        "<table>",
        "<tr><th>Id</th><th>Text</th><th>Expected intent</th>"
        "<th>Detected intent</th><th>Region</th></tr>",
    ]
    for f in sorted(failures, key=lambda r: str(r.get("id", ""))):
        out.append(
            f"<tr><td>{_cell(f.get('id'))}</td><td>{_cell(f.get('text'))}</td>"
            f"<td>{_cell(f.get('expected_intent'))}</td>"
            f"<td>{_cell(f.get('actual_intent'))}</td>"
            f"<td>{_cell(f.get('region'))}</td></tr>"
        )
    out.append("</table>")
    return "\n".join(out)


def _delta(prev: float, cur: float) -> str:
    return f"{prev * 100:.1f}% -> {cur * 100:.1f}% ({(cur - prev) * 100:+.1f} pp)"


def _comparison_section(cmp: Comparison) -> str:
    def ids(items: list[str]) -> str:
        return escape(", ".join(items) or "none")

    return "\n".join(
        [
            "<h2>Comparison with previous run</h2>",
            "<ul>",
            "<li>Intent accuracy: "
            f"{escape(_delta(cmp.previous_accuracy, cmp.current_accuracy))}</li>",
            "<li>Fallback rate: "
            f"{escape(_delta(cmp.previous_fallback_rate, cmp.current_fallback_rate))}</li>",
            f"<li>Phrases in both runs: {cmp.common}</li>",
            f"<li>Correct -&gt; incorrect ({len(cmp.regressions)}): "
            f"{ids(cmp.regressions)}</li>",
            f"<li>Incorrect -&gt; correct ({len(cmp.fixes)}): {ids(cmp.fixes)}</li>",
            "</ul>",
        ]
    )


def render_html(
    summary: Summary,
    *,
    title: str = "Oye Test results",
    failures: list[dict] | None = None,
    comparison: Comparison | None = None,
) -> str:
    """Render a `Summary` as a standalone HTML page (inline CSS, no JS).

    Contains the overall totals plus Region, Intent and Typo tables with the
    same columns as the Markdown report. If `failures` is given (records from
    `result_to_dict` with `correct` false), a "Failed phrases" section lists
    them sorted by id, or "No failures" if empty. Phrase text is escaped but
    never corrected. If `comparison` is given, a "Comparison with previous run"
    section shows accuracy and fallback deltas (formatted like
    `render_comparison`) and the regression and fix lists ("none" if empty).
    The output is deterministic.
    """
    o = summary.overall
    t = escape(title)
    parts = [
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{t}</title>",
        f"<style>{_CSS}</style>",
        "</head>",
        "<body>",
        f"<h1>{t}</h1>",
        "<ul>",
        f"<li>Phrases: {o.total}</li>",
        f"<li>Fallback rate: {_pct(o.fallback_rate)}</li>",
        f"<li>Intent accuracy: {_pct(o.intent_accuracy)}</li>",
        "</ul>",
        _table("Region", summary.by_region),
        _table("Intent", summary.by_intent),
        _table("Typo", {"with typo": summary.typo, "without typo": summary.no_typo}),
    ]
    if comparison is not None:
        parts.append(_comparison_section(comparison))
    if failures is not None:
        parts.append(_failures_section(failures))
    parts += ["</body>", "</html>", ""]
    return "\n".join(parts)
