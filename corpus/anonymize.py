"""PII detection and anonymization for Oye Corpus phrases.

``find_pii`` locates personal data (emails, phones, IBANs, DNI/NIE, cards and
simple street addresses); ``anonymize`` replaces each finding with a
placeholder such as ``<EMAIL>``. Everything else in the text (typos, accents,
capitalization) is preserved exactly. Proper names are only detected when the
caller passes them in ``names``; there is no name heuristic.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

PLACEHOLDERS: dict[str, str] = {
    "EMAIL": "<EMAIL>",
    "IBAN": "<IBAN>",
    "TARJETA": "<TARJETA>",
    "DNI": "<DNI>",
    "TELEFONO": "<TELEFONO>",
    "DIRECCION": "<DIRECCION>",
    "NOMBRE": "<NOMBRE>",
}

_WORD = r"[^\W\d_]+"

# Order is priority: earlier kinds win when matches overlap.
_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    (
        "IBAN",
        re.compile(
            r"(?<![\w])[A-Za-z]{2}\d{2}(?: ?[A-Za-z0-9]{4}){2}(?: ?\d{4}){1,5}(?: ?\d{1,4})?(?![\w])"
        ),
    ),
    ("TARJETA", re.compile(r"(?<!\d)(?:\d{4}([ -]?)){3}\d{4}(?!\d)")),
    (
        "DNI",
        re.compile(
            r"(?<![\w])(?:\d{8}-?[A-Za-z]|[XYZxyz]-?\d{7}-?[A-Za-z])(?![\w])"
        ),
    ),
    (
        "TELEFONO",
        re.compile(
            r"(?<![\w+])(?:(?:\+|00)34[ -]?)?[6-9]\d{2}(?:([ -]?)\d{3}\1\d{3}|([ -]?)\d{2}\2\d{2}\2\d{2})(?!\d)"
        ),
    ),
    (
        "DIRECCION",
        re.compile(
            r"(?<![\w/])(?:calle|c/|avenida|avda\.?|av\.|plaza|paseo|camino)\s*"
            rf"(?:{_WORD}(?:\s+{_WORD}){{0,3}}?)\s*,?\s*(?:n[ºo°.]{{0,2}}\s*)?\d{{1,4}}(?!\d)",
            re.IGNORECASE,
        ),
    ),
]


@dataclass(frozen=True)
class Finding:
    """A piece of PII found in a text.

    ``start``/``end`` are character offsets (end exclusive) and ``text`` is
    the matched substring.
    """

    kind: str
    start: int
    end: int
    text: str


def find_pii(text: str, names: Iterable[str] = ()) -> list[Finding]:
    """Return non-overlapping PII findings in ``text``, sorted by position.

    ``names`` is an optional list of proper names to flag as ``NOMBRE``
    (case-insensitive, whole words).
    """
    candidates: list[Finding] = []
    for kind, pattern in _PATTERNS:
        for m in pattern.finditer(text):
            candidates.append(Finding(kind, m.start(), m.end(), m.group(0)))
    for name in names:
        name = name.strip()
        if not name:
            continue
        pat = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.IGNORECASE)
        for m in pat.finditer(text):
            candidates.append(Finding("NOMBRE", m.start(), m.end(), m.group(0)))

    priority = {kind: i for i, kind in enumerate(PLACEHOLDERS)}
    candidates.sort(key=lambda f: (priority[f.kind], f.start))
    accepted: list[Finding] = []
    for cand in candidates:
        if all(cand.end <= a.start or cand.start >= a.end for a in accepted):
            accepted.append(cand)
    return sorted(accepted, key=lambda f: f.start)


def anonymize(text: str, names: Iterable[str] = ()) -> str:
    """Replace every PII finding with its placeholder, keeping the rest intact."""
    out: list[str] = []
    pos = 0
    for f in find_pii(text, names):
        out.append(text[pos : f.start])
        out.append(PLACEHOLDERS[f.kind])
        pos = f.end
    out.append(text[pos:])
    return "".join(out)


def _mask(value: str) -> str:
    """Hide a finding: keep at most its first character."""
    return value[:1] + "*" * (len(value) - 1) if len(value) > 1 else "*"


def _process_lines(
    lines: list[str], suffix: str, names: list[str]
) -> tuple[list[str], list[tuple[int, Finding]]]:
    """Anonymize file lines; return new lines and (line number, finding) pairs."""
    import json

    out: list[str] = []
    found: list[tuple[int, Finding]] = []
    for n, line in enumerate(lines, 1):
        body = line.rstrip("\r\n")
        ending = line[len(body):]
        if not body.strip() or (suffix == ".txt" and body.lstrip().startswith("#")):
            out.append(line)
            continue
        if suffix == ".jsonl":
            try:
                obj = json.loads(body)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {n}: invalid JSON ({exc.msg})") from exc
            text = obj.get("text") if isinstance(obj, dict) else None
            if not isinstance(text, str):
                raise ValueError(f"line {n}: missing string field 'text'")
            findings = find_pii(text, names)
            found.extend((n, f) for f in findings)
            if findings:
                obj["text"] = anonymize(text, names)
                body = json.dumps(obj, ensure_ascii=False)
        else:
            findings = find_pii(body, names)
            found.extend((n, f) for f in findings)
            if findings:
                body = anonymize(body, names)
        out.append(body + ending)
    return out, found


def main(argv: list[str] | None = None) -> int:
    """Run ``oye anonymize``. Returns 1 on --check with PII, 2 on errors, else 0."""
    import argparse
    import sys
    from pathlib import Path

    parser = argparse.ArgumentParser(
        prog="oye anonymize",
        description="Replace PII in a .txt (one phrase per line) or .jsonl corpus file.",
    )
    parser.add_argument("file", metavar="FILE", help=".txt or .jsonl file")
    parser.add_argument("--output", metavar="FILE", help="write result to FILE (default: stdout)")
    parser.add_argument(
        "--check", action="store_true", help="write nothing; exit 1 if PII is found"
    )
    parser.add_argument("--names", default="", help="comma-separated proper names to flag")
    args = parser.parse_args(argv)

    path = Path(args.file)
    if path.suffix not in (".txt", ".jsonl"):
        print(f"error: unsupported file type {path.suffix!r} (use .txt or .jsonl)", file=sys.stderr)
        return 2
    names = [n.strip() for n in args.names.split(",") if n.strip()]
    try:
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        out, found = _process_lines(lines, path.suffix, names)
        for n, f in found:
            print(f"{path}:{n}: {f.kind} {_mask(f.text)}", file=sys.stderr)
        if args.check:
            return 1 if found else 0
        result = "".join(out)
        if args.output:
            Path(args.output).write_text(result, encoding="utf-8")
        else:
            sys.stdout.write(result)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0
