"""Validation for Oye Corpus files. Never modifies entry text.

Library: ``find_duplicates`` and ``validate_paths`` (reports all problems).

Command line::

    python -m corpus.validate [--strict] [PATH ...]

Without paths it validates ``corpus/data/``. Paths may be files or
directories. Each problem is printed as ``file:line: code: message``, followed
by a summary. Exit code is 0 when there are no errors, 1 otherwise. Warnings
(near-duplicates, synthetic entries without features) only fail with ``--strict``.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import unicodedata
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from corpus.anonymize import find_pii
from corpus.loader import CorpusError, Entry, validate_entry

_PUNCT_RE = re.compile(r"[^\w\s]|_", re.UNICODE)
_SPACE_RE = re.compile(r"\s+")


LONG_MEDIAN_WORDS = 10
TARGET_MEDIAN_WORDS = 6


def normalize_text(text: str) -> str:
    """Return a comparison key: lowercase, no accents, no punctuation, collapsed spaces.

    The letter ñ is distinct from n ("año" and "ano" differ), so a combining
    tilde (U+0303) is kept when it follows an n. NFC and NFD spellings of ñ
    give the same key. Only used for comparison; the original text is never
    changed.
    """
    decomposed = unicodedata.normalize("NFD", text.lower())
    kept: list[str] = []
    for c in decomposed:
        if unicodedata.combining(c) and not (c == "̃" and kept and kept[-1] == "n"):
            continue
        kept.append(c)
    stripped = unicodedata.normalize("NFC", "".join(kept))
    return _SPACE_RE.sub(" ", _PUNCT_RE.sub("", stripped)).strip()


def find_duplicates(entries: Iterable[Entry]) -> tuple[list[str], list[str]]:
    """Find duplicates among entries.

    Returns ``(problems, near_duplicates)``. ``problems`` reports repeated ids
    and exactly repeated texts. ``near_duplicates`` reports groups of entries
    whose texts differ but are equal once normalized.
    """
    items = list(entries)
    by_id: dict[str, list[Entry]] = defaultdict(list)
    by_text: dict[str, list[Entry]] = defaultdict(list)
    by_norm: dict[str, list[Entry]] = defaultdict(list)
    for e in items:
        by_id[e.id].append(e)
        by_text[e.text].append(e)
        by_norm[normalize_text(e.text)].append(e)

    problems: list[str] = []
    for id_, group in by_id.items():
        if len(group) > 1:
            problems.append(f"duplicate id {id_!r} ({len(group)} entries)")
    for text, group in by_text.items():
        if len(group) > 1:
            ids = ", ".join(e.id for e in group)
            problems.append(f"duplicate text {text!r} in ids: {ids}")

    near: list[str] = []
    for group in by_norm.values():
        if len({e.text for e in group}) > 1:
            desc = "; ".join(f"{e.id}: {e.text!r}" for e in group)
            near.append(f"near-duplicate texts: {desc}")
    return problems, near


REGION_MAX_SHARE = 0.4
# Below this many entries the shares are meaningless, so no warning is emitted.
REGION_MIN_ENTRIES = 10

# Warnings with these codes are informational: ``--strict`` does not fail on them.
NON_STRICT_CODES = frozenset({"region-concentration", "long-median-length"})


def region_counts(entries: Iterable[Entry]) -> dict[str, int]:
    """Count entries per region, sorted by count (descending) then name."""
    counts: dict[str, int] = defaultdict(int)
    for e in entries:
        counts[e.region] += 1
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


def region_summary(counts: dict[str, int]) -> list[str]:
    """Format one ``region: n (pct%)`` line per region."""
    total = sum(counts.values())
    return [f"{r}: {n} ({n / total:.0%})" for r, n in counts.items()] if total else []


def region_warnings(counts: dict[str, int], max_share: float = REGION_MAX_SHARE) -> list[str]:
    """Return a warning message for each region above ``max_share`` of the total."""
    total = sum(counts.values())
    if total < REGION_MIN_ENTRIES:
        return []
    return [
        f"region {r!r} has {n} of {total} entries ({n / total:.0%}); "
        f"more than {max_share:.0%} of the corpus"
        for r, n in counts.items()
        if n / total > max_share
    ]


@dataclass(frozen=True)
class Issue:
    """One problem found in a corpus file. ``severity`` is "error" or "warning"."""

    file: str
    line: int
    code: str
    message: str
    severity: str = "error"

    def __str__(self) -> str:
        return f"{self.file}:{self.line}: {self.severity} [{self.code}] {self.message}"


def validate_paths(paths: Iterable[str | Path]) -> list[Issue]:
    """Validate JSONL files without stopping at the first error.

    Reports invalid JSON, schema violations, non-UTF-8 files, surrounding
    whitespace or line breaks in text, and duplicates across all files.
    Near-duplicates and region concentration are reported with severity
    "warning". Never modifies data.
    """
    return _scan(paths)[0]


def _scan(paths: Iterable[str | Path]) -> tuple[list[Issue], list[Entry]]:
    """Validate and return ``(issues, valid entries)``."""
    issues: list[Issue] = []
    located: list[tuple[str, int, Entry]] = []
    expanded: list[str | Path] = []
    for path in paths:
        if Path(path).is_dir():
            found = sorted(Path(path).glob("*.jsonl"))
            if not found:
                issues.append(Issue(str(path), 0, "unreadable", "directory has no .jsonl files"))
            expanded.extend(found)
        else:
            expanded.append(path)
    for path in expanded:
        name = str(path)
        try:
            raw = Path(path).read_bytes()
        except OSError as exc:
            issues.append(Issue(name, 0, "unreadable", f"cannot read file: {exc.strerror or exc}"))
            continue
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            line = raw.count(b"\n", 0, exc.start) + 1
            issues.append(Issue(name, line, "not-utf8", f"file is not valid UTF-8: {exc.reason}"))
            continue
        for lineno, line_text in enumerate(content.split("\n"), start=1):
            if not line_text.strip():
                continue
            try:
                entry = validate_entry(json.loads(line_text))
            except json.JSONDecodeError as exc:
                issues.append(Issue(name, lineno, "invalid-json", f"invalid JSON: {exc.msg}"))
                continue
            except CorpusError as exc:
                issues.append(Issue(name, lineno, "invalid-entry", str(exc)))
                continue
            located.append((name, lineno, entry))
            if entry.text != entry.text.strip():
                issues.append(
                    Issue(name, lineno, "text-whitespace", "text has leading or trailing whitespace")
                )
            if "\n" in entry.text or "\r" in entry.text:
                issues.append(Issue(name, lineno, "text-newline", "text contains a line break"))
            pii = find_pii(entry.text)
            if pii:
                kinds = ", ".join(sorted({f.kind for f in pii}))
                issues.append(
                    Issue(name, lineno, "possible-pii", f"text may contain personal data ({kinds})")
                )
            if entry.synthetic and not entry.features:
                issues.append(
                    Issue(
                        name,
                        lineno,
                        "no-colloquial-feature",
                        "synthetic entry has no colloquial feature",
                        "warning",
                    )
                )

    synth_total: dict[str, int] = defaultdict(int)
    synth_typo: dict[str, int] = defaultdict(int)
    for name, _lineno, entry in located:
        if entry.synthetic:
            synth_total[name] += 1
            if "typo" in entry.features:
                synth_typo[name] += 1
    for name, total in synth_total.items():
        typos = synth_typo[name]
        if typos * 3 < total:
            issues.append(
                Issue(
                    name,
                    0,
                    "low-typo-ratio",
                    f"only {typos} of {total} synthetic entries ({typos / total:.0%}) "
                    "have 'typo'; at least one third is expected",
                    "warning",
                )
            )

    synth_words: dict[str, list[int]] = defaultdict(list)
    for name, _lineno, entry in located:
        if entry.synthetic:
            synth_words[name].append(len(entry.text.split()))
    for name, counts in synth_words.items():
        median = statistics.median(counts)
        if median > LONG_MEDIAN_WORDS:
            issues.append(
                Issue(
                    name,
                    0,
                    "long-median-length",
                    f"median of {median:g} words in synthetic entries exceeds "
                    f"{LONG_MEDIAN_WORDS}; the target is about {TARGET_MEDIAN_WORDS}",
                    "warning",
                )
            )

    for message in region_warnings(region_counts(e for _, _, e in located)):
        issues.append(Issue("<corpus>", 0, "region-concentration", message, "warning"))

    groups: dict[tuple[str, str], list[tuple[str, int, Entry]]] = defaultdict(list)
    for item in located:
        groups[("id", item[2].id)].append(item)
        groups[("text", item[2].text)].append(item)
        groups[("norm", normalize_text(item[2].text))].append(item)
    for (group_kind, _key), group in groups.items():
        if len(group) < 2:
            continue
        problems, near = find_duplicates(e for _, _, e in group)
        # Each group only yields its own kind, so one occurrence is reported once.
        if group_kind == "id":
            msgs = [(m, "duplicate-id", "error") for m in problems if m.startswith("duplicate id")]
        elif group_kind == "text":
            msgs = [(m, "duplicate-text", "error") for m in problems if m.startswith("duplicate text")]
        else:
            msgs = [(m, "near-duplicate", "warning") for m in near]
        for msg, kind, severity in msgs:
            for file, lineno, _ in group[1:]:
                issues.append(Issue(file, lineno, kind, msg, severity))
    issues.sort(key=lambda i: (i.file, i.line, i.code))
    return issues, [e for _, _, e in located]


DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data"


def main(argv: list[str] | None = None) -> int:
    """Run the validator from the command line. Returns the process exit code."""
    parser = argparse.ArgumentParser(
        prog="python -m corpus.validate",
        description="Validate Oye Corpus JSONL files and report every problem found.",
    )
    parser.add_argument(
        "paths", nargs="*", help="JSONL files or directories (default: corpus/data/)"
    )
    parser.add_argument(
        "--strict", action="store_true", help="treat warnings (near-duplicates) as errors"
    )
    parser.add_argument(
        "--ignore",
        action="append",
        default=[],
        metavar="CODE",
        help="skip issues with this code (repeatable)",
    )
    args = parser.parse_args(argv)
    paths: list[str | Path] = list(args.paths) or [DEFAULT_DATA_DIR]
    all_issues, entries = _scan(paths)
    issues = [i for i in all_issues if i.code not in args.ignore]
    for issue in issues:
        print(f"{issue.file}:{issue.line}: {issue.code}: {issue.message}")
    summary = region_summary(region_counts(entries))
    if summary:
        print("Entries per region:")
        for line in summary:
            print(f"  {line}")
    errors = sum(1 for i in issues if i.severity == "error")
    warnings = len(issues) - errors
    print(f"{errors} error(s), {warnings} warning(s)")
    strict_warnings = sum(
        1 for i in issues if i.severity == "warning" and i.code not in NON_STRICT_CODES
    )
    failed = errors > 0 or (args.strict and strict_warnings > 0)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
