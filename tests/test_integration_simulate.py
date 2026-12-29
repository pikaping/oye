"""Integration tests for `oye test --simulate` (fake simulator, fake agent, no network)."""

from __future__ import annotations

import json
from pathlib import Path

from tests.test_integration_test_flow import corpus, oye_test  # noqa: F401


def _saved(results_dir: Path) -> list[Path]:
    return sorted(results_dir.glob("*.jsonl"))


def test_simulate_saves_conversations_jsonl(tmp_path: Path, corpus: Path) -> None:  # noqa: F811
    out = tmp_path / "res"
    proc = oye_test(
        tmp_path, str(corpus), "--simulate", "--limit", "5", "--results-dir", str(out)
    )
    assert proc.returncode == 0, proc.stderr
    assert "conversations: 5" in proc.stdout
    files = _saved(out)
    assert len(files) == 1
    assert "conversations" in files[0].name
    lines = [ln for ln in files[0].read_text(encoding="utf-8").splitlines() if ln.strip()]
    records = [json.loads(ln) for ln in lines]
    assert len(records) >= 5  # header plus one record per conversation


def test_simulate_warns_about_ignored_flags(tmp_path: Path, corpus: Path) -> None:  # noqa: F811
    proc = oye_test(
        tmp_path,
        str(corpus),
        "--simulate",
        "--limit",
        "3",
        "--no-save",
        "--format",
        "json",
        "--fail-under",
        "1.0",
        "--compare",
        str(tmp_path / "missing.jsonl"),
    )
    assert proc.returncode == 0, proc.stderr
    for flag in ("--format", "--fail-under", "--compare"):
        assert f"warning: {flag} is ignored with --simulate" in proc.stderr


def test_simulator_without_simulate_warns(tmp_path: Path, corpus: Path) -> None:  # noqa: F811
    proc = oye_test(tmp_path, str(corpus), "--no-save", "--limit", "3", "--simulator", "fake")
    assert proc.returncode == 0, proc.stderr
    assert "--simulator has no effect without --simulate" in proc.stderr
