"""Tests for the no-colloquial-feature quality warning."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from corpus.validate import main, validate_paths


def _write(path: Path, *, synthetic: bool, features: list[str]) -> Path:
    first = sorted(Path("corpus/data").glob("*.jsonl"))[0]
    data = json.loads(first.read_text(encoding="utf-8").splitlines()[0])
    data.update(id="oye-9001", text="frase de prueba", features=features, synthetic=synthetic)
    path.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def _codes(path: Path) -> list[str]:
    return [i.code for i in validate_paths([path])]


def test_synthetic_with_feature_does_not_warn(tmp_path: Path) -> None:
    f = _write(tmp_path / "a.jsonl", synthetic=True, features=["typo"])
    assert "no-colloquial-feature" not in _codes(f)


def test_synthetic_without_feature_warns(tmp_path: Path) -> None:
    f = _write(tmp_path / "a.jsonl", synthetic=True, features=[])
    issues = [i for i in validate_paths([f]) if i.code == "no-colloquial-feature"]
    assert len(issues) == 1
    assert issues[0].severity == "warning"
    assert issues[0].line == 1


def test_real_entry_without_feature_is_exempt(tmp_path: Path) -> None:
    f = _write(tmp_path / "a.jsonl", synthetic=False, features=[])
    assert "no-colloquial-feature" not in _codes(f)


def test_cli_output_and_strict(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    f = _write(tmp_path / "a.jsonl", synthetic=True, features=[])
    assert main([str(f)]) == 0
    assert f"{f}:1: no-colloquial-feature:" in capsys.readouterr().out
    assert main(["--strict", str(f)]) == 1
    assert main(["--strict", "--ignore", "no-colloquial-feature", str(f)]) == 0
