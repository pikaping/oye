"""Tests for the `oye stats` subcommand."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from corpus import stats as corpus_stats
from corpus.loader import CORPUS_VERSION
from oye.cli import main


def _write(path: Path) -> None:
    rows = [
        {"text": "oye q onda, me ayudas?", "synthetic": True, "features": ["typo"]},
        {"text": "Wey no me llega el paquete", "synthetic": False, "features": []},
    ]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def test_stats_on_tmp_dir(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path / "a.jsonl")
    assert main(["stats", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert out.startswith(f"Oye Corpus v{CORPUS_VERSION}")
    assert "synthetic: count=1" in out
    assert "real: count=1" in out


def test_stats_without_args(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["stats"]) == 0
    assert capsys.readouterr().out.startswith(f"Oye Corpus v{CORPUS_VERSION}")


def test_stats_missing_path(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["stats", str(tmp_path / "nope.jsonl")]) != 0
    captured = capsys.readouterr()
    assert "not found" in captured.err
    assert captured.out == ""


def test_stats_matches_module(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write(tmp_path / "a.jsonl")
    main(["stats", str(tmp_path)])
    via_cli = capsys.readouterr().out
    corpus_stats.main([str(tmp_path)])
    assert via_cli == capsys.readouterr().out
