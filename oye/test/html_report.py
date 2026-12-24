"""Render a run `Summary` as a self-contained HTML document."""

from __future__ import annotations

from html import escape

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


def render_html(summary: Summary, *, title: str = "Oye Test results") -> str:
    """Render a `Summary` as a standalone HTML page (inline CSS, no JS).

    Contains the overall totals plus Region, Intent and Typo tables with the
    same columns as the Markdown report. All text is HTML-escaped and the
    output is deterministic.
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
        "</body>",
        "</html>",
        "",
    ]
    return "\n".join(parts)
