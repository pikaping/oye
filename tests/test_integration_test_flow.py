"""Integration tests for the `oye test` flow, run as a real subprocess (fake agent, no network)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

from oye.test.results import read_results

ROOT = Path(__file__).resolve().parent.parent
CORPUS_FILE = sorted((ROOT / "corpus" / "data").glob("*.jsonl"))[0]


def oye_test(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "oye", "test", "--agent", "fake", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        env={**_env(), "PYTHONPATH": str(ROOT)},
    )


def _env() -> dict[str, str]:
    import os

    return {k: v for k, v in os.environ.items() if "KEY" not in k and "CREDENTIALS" not in k}


@pytest.fixture
def corpus(tmp_path: Path) -> Path:
    lines = CORPUS_FILE.read_text(encoding="utf-8").splitlines()[:40]
    path = tmp_path / "mini.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _saved(results_dir: Path) -> list[Path]:
    return sorted(results_dir.glob("*.jsonl"))


def test_saves_results_jsonl(tmp_path: Path, corpus: Path) -> None:
    out = tmp_path / "res"
    proc = oye_test(tmp_path, str(corpus), "--results-dir", str(out))
    assert proc.returncode == 0, proc.stderr
    files = _saved(out)
    assert len(files) == 1
    assert re.fullmatch(r"\d{8}T\d{6}Z-fake(-\d+)?\.jsonl", files[0].name)
    header, rows = read_results(files[0])
    assert header["agent"] == "fake"
    assert len(rows) == 40


def test_two_runs_make_distinct_files(tmp_path: Path, corpus: Path) -> None:
    out = tmp_path / "res"
    for _ in range(2):
        assert oye_test(tmp_path, str(corpus), "--results-dir", str(out)).returncode == 0
    assert len(_saved(out)) == 2


def test_compare_with_first_run_prints_deltas(tmp_path: Path, corpus: Path) -> None:
    out = tmp_path / "res"
    assert oye_test(tmp_path, str(corpus), "--results-dir", str(out)).returncode == 0
    first = _saved(out)[0]
    proc = oye_test(tmp_path, str(corpus), "--results-dir", str(out), "--compare", str(first))
    assert proc.returncode == 0, proc.stderr
    assert "Comparison with previous run" in proc.stdout
    assert "Intent accuracy:" in proc.stdout
    assert "Phrases in both runs: 40" in proc.stdout
    assert len(_saved(out)) == 2


class _Checker(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.stack: list[str] = []
        self.tags: set[str] = set()
        self.errors: list[str] = []

    def handle_starttag(self, tag: str, attrs: list) -> None:
        self.tags.add(tag)
        if tag not in {"meta", "link", "br", "hr", "img", "input"}:
            self.stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if not self.stack or self.stack.pop() != tag:
            self.errors.append(tag)


def test_format_html_writes_valid_html(tmp_path: Path, corpus: Path) -> None:
    dest = tmp_path / "report.html"
    proc = oye_test(tmp_path, str(corpus), "--no-save", "--format", "html", "--output", str(dest))
    assert proc.returncode == 0, proc.stderr
    html = dest.read_text(encoding="utf-8")
    assert html.lstrip().lower().startswith("<!doctype html>")
    checker = _Checker()
    checker.feed(html)
    assert not checker.errors and not checker.stack
    assert {"html", "body"} <= checker.tags


def test_fail_under_high_fails_and_low_passes(tmp_path: Path, corpus: Path) -> None:
    high = oye_test(tmp_path, str(corpus), "--no-save", "--fail-under", "1.0")
    assert high.returncode != 0
    assert "--fail-under" in high.stderr
    low = oye_test(tmp_path, str(corpus), "--no-save", "--fail-under", "0.0")
    assert low.returncode == 0, low.stderr
