"""End-to-end tests for the `oye` CLI, run as a real subprocess (fake agent, no network)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS = str(ROOT / "corpus" / "data")


def oye(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "oye", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )


def test_validate_corpus_ok() -> None:
    assert oye("validate", CORPUS).returncode == 0


def test_run_fake_json_breakdowns() -> None:
    proc = oye("run", "--agent", "fake", CORPUS, "--format", "json")
    assert proc.returncode == 0, proc.stderr
    report = json.loads(proc.stdout)
    for key in ("overall", "by_region", "by_intent", "by_trait"):
        assert key in report
    assert report["overall"]["total"] > 0
    assert report["by_region"]
    assert report["by_intent"]
    assert set(report["by_trait"]) == {"typo", "no_typo"}


def test_run_fail_under_above_one_fails() -> None:
    proc = oye("run", "--agent", "fake", CORPUS, "--fail-under", "1.01")
    assert proc.returncode != 0


def test_version_flag() -> None:
    proc = oye("--version")
    assert proc.returncode == 0
    assert "oye" in (proc.stdout + proc.stderr).lower()


def test_stats_ok() -> None:
    assert oye("stats").returncode == 0


def test_unknown_subcommand_exits_2() -> None:
    assert oye("nonexistent").returncode == 2


def test_anonymize_temp_file(tmp_path: Path) -> None:
    src = tmp_path / "frases.txt"
    out = tmp_path / "limpio.txt"
    src.write_text("escribeme a fulanito@ejemplo.com porfa\n", encoding="utf-8")
    proc = oye("anonymize", str(src), "--output", str(out))
    assert proc.returncode == 0, proc.stderr
    result = out.read_text(encoding="utf-8")
    assert "<EMAIL>" in result
    assert "fulanito@ejemplo.com" not in result
    assert "porfa" in result
