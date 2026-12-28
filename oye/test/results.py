"""Persist corpus run results as JSONL and read them back."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from oye import __version__
from oye.test.report import _is_correct
from oye.test.runner import PhraseResult, RunResult


def result_to_dict(result: PhraseResult) -> dict[str, Any]:
    """Convert one phrase result into a plain dict ready for JSON."""
    return {
        "id": result.entry.id,
        "text": result.entry.text,
        "expected_intent": result.entry.intent,
        "actual_intent": result.reply.intent,
        "fallback": result.reply.fallback,
        "correct": _is_correct(result),
        "region": result.entry.region,
        "features": list(result.entry.features),
    }


def unique_results_path(
    directory: str | Path, stamp: str, agent: str, suffix: str = ""
) -> Path:
    """Return a results path that does not exist yet.

    The base name is `<stamp>-<agent><suffix>.jsonl`. If it exists, `-2`, `-3`...
    is appended to the name (before `.jsonl`) until a free one is found.
    """
    base = Path(directory)
    path = base / f"{stamp}-{agent}{suffix}.jsonl"
    n = 2
    while path.exists():
        path = base / f"{stamp}-{agent}{suffix}-{n}.jsonl"
        n += 1
    return path


def write_results(
    run_result: RunResult, path: str | Path, meta: Mapping[str, Any]
) -> None:
    """Write `run_result` to `path` as JSONL.

    The first line is a header with `oye_version`, `agent` (from `meta["agent"]`,
    empty string if missing), `timestamp` (UTC, ISO 8601) and `phrases`. Each
    following line is one `result_to_dict` record, in run order.
    """
    header = {
        "oye_version": __version__,
        "agent": str(meta.get("agent", "")),
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "phrases": len(run_result),
    }
    lines = [json.dumps(header, ensure_ascii=False)]
    lines += [json.dumps(result_to_dict(r), ensure_ascii=False) for r in run_result.results]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_results(path: str | Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Read a results file and return `(header, records)`.

    Raises `ValueError` if the file is empty or a line is not a JSON object.
    """
    rows: list[dict[str, Any]] = []
    with Path(path).open(encoding="utf-8") as fh:
        for n, line in enumerate(fh, start=1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{n}: invalid JSON: {exc.msg}") from None
            if not isinstance(obj, dict):
                raise ValueError(f"{path}:{n}: expected a JSON object")
            rows.append(obj)
    if not rows:
        raise ValueError(f"{path}: empty results file")
    return rows[0], rows[1:]
