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
    assert (
        main(
            [
                "--strict",
                "--ignore",
                "no-colloquial-feature",
                "--ignore",
                "low-typo-ratio",
                str(f),
            ]
        )
        == 0
    )


def _write_many(path: Path, rows: list[tuple[bool, list[str]]]) -> Path:
    first = sorted(Path("corpus/data").glob("*.jsonl"))[0]
    base = json.loads(first.read_text(encoding="utf-8").splitlines()[0])
    lines = []
    for n, (synthetic, features) in enumerate(rows):
        data = dict(base, id=f"oye-{9100 + n}", text=f"frase de prueba {chr(97 + n)}")
        data.update(features=features, synthetic=synthetic)
        lines.append(json.dumps(data, ensure_ascii=False))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _ratio_issues(path: Path) -> list[str]:
    return [i.message for i in validate_paths([path]) if i.code == "low-typo-ratio"]


def test_typo_ratio_exactly_one_third_does_not_warn(tmp_path: Path) -> None:
    f = _write_many(
        tmp_path / "a.jsonl",
        [(True, ["typo"]), (True, ["slang"]), (True, ["slang"])],
    )
    assert _ratio_issues(f) == []


def test_typo_ratio_below_one_third_warns_with_proportion(tmp_path: Path) -> None:
    f = _write_many(
        tmp_path / "a.jsonl",
        [(True, ["typo"]), (True, ["slang"]), (True, ["slang"]), (True, ["slang"])],
    )
    msgs = _ratio_issues(f)
    assert len(msgs) == 1
    assert "1 of 4" in msgs[0]
    issue = next(i for i in validate_paths([f]) if i.code == "low-typo-ratio")
    assert issue.severity == "warning"


def test_typo_ratio_ignores_real_entries(tmp_path: Path) -> None:
    f = _write_many(
        tmp_path / "a.jsonl",
        [(True, ["typo"]), (False, []), (False, []), (False, [])],
    )
    assert _ratio_issues(f) == []


def test_typo_ratio_without_synthetic_entries_does_not_warn(tmp_path: Path) -> None:
    f = _write_many(tmp_path / "a.jsonl", [(False, []), (False, [])])
    assert _ratio_issues(f) == []


def test_missing_opening_question_mark_is_not_a_rule(tmp_path: Path) -> None:
    f = _write_many(tmp_path / "a.jsonl", [(True, ["typo"])])
    raw = json.loads(f.read_text(encoding="utf-8"))
    raw["text"] = "que tal estas?"
    f.write_text(json.dumps(raw, ensure_ascii=False) + "\n", encoding="utf-8")
    assert validate_paths([f]) == []


def _write_region(path: Path, region: str) -> Path:
    first = sorted(Path("corpus/data").glob("*.jsonl"))[0]
    data = json.loads(first.read_text(encoding="utf-8").splitlines()[0])
    data.update(id="oye-9002", text="frase de region", region=region, synthetic=False)
    path.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


@pytest.mark.parametrize(
    "region",
    ["es-ES", "es-MX", "es-AR", "es-CO", "es-CL", "es-PE", "es-VE", "es-UY", "neutral"],
)
def test_known_region_is_accepted(tmp_path: Path, region: str) -> None:
    assert _codes(_write_region(tmp_path / "a.jsonl", region)) == []


@pytest.mark.parametrize("region", ["es-BO", "es-mx", "ES", "spanish"])
def test_unknown_region_is_an_error(tmp_path: Path, region: str) -> None:
    issues = validate_paths([_write_region(tmp_path / "a.jsonl", region)])
    assert len(issues) == 1
    assert issues[0].severity == "error"
    assert "unknown region" in issues[0].message
    assert repr(region) in issues[0].message
