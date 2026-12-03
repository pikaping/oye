"""Region statistics and the region-concentration warning."""

import json
from pathlib import Path

import pytest

from corpus.validate import main, region_counts, region_summary, region_warnings, validate_paths


def _write(path: Path, regions: list[str]) -> Path:
    rows = [
        {
            "id": f"oye-{i + 1:04d}",
            "text": f"frase numero {i} pa probar",
            "intent": "greeting",
            "region": r,
            "features": ["slang"],
            "synthetic": False,
        }
        for i, r in enumerate(regions)
    ]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return path


def test_counts_and_summary() -> None:
    counts = {"es-ES": 9, "es-MX": 3}
    assert region_summary(counts) == ["es-ES: 9 (75%)", "es-MX: 3 (25%)"]
    assert len(region_warnings(counts)) == 1
    assert "'es-ES'" in region_warnings(counts)[0]


def test_no_warning_for_tiny_corpus() -> None:
    assert region_warnings({"es-ES": 3, "es-MX": 1}) == []


def test_no_warning_at_or_below_limit() -> None:
    assert region_warnings({"es-ES": 4, "es-MX": 4, "es-AR": 2}) == []
    assert region_warnings({"es-ES": 4, "es-MX": 3, "es-AR": 3}) == []


def test_validate_paths_emits_warning_not_error(tmp_path: Path) -> None:
    f = _write(tmp_path / "a.jsonl", ["es-ES"] * 6 + ["es-MX"] * 4)
    issues = [i for i in validate_paths([f]) if i.code == "region-concentration"]
    assert len(issues) == 1
    assert issues[0].severity == "warning"


def test_cli_prints_summary_and_keeps_success(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = _write(tmp_path / "a.jsonl", ["es-ES"] * 6 + ["es-MX"] * 4)
    assert main([str(f)]) == 0
    assert main(["--strict", str(f)]) == 0
    out = capsys.readouterr().out
    assert "Entries per region:" in out
    assert "es-ES: 6 (60%)" in out
    assert "region-concentration" in out
    assert "0 error(s), 1 warning(s)" in out


def test_region_counts_empty() -> None:
    assert region_counts([]) == {}
    assert region_summary({}) == []


def test_exactly_forty_percent_does_not_warn(tmp_path: Path) -> None:
    f = _write(tmp_path / "a.jsonl", ["es-ES"] * 4 + ["es-MX"] * 3 + ["es-AR"] * 3)
    assert [i for i in validate_paths([f]) if i.code == "region-concentration"] == []


def test_minimum_entries_boundary() -> None:
    assert region_warnings({"es-ES": 9}) == []
    assert len(region_warnings({"es-ES": 10})) == 1


def test_multiple_regions_over_limit_warn_each() -> None:
    assert len(region_warnings({"es-ES": 45, "es-MX": 45, "es-AR": 10})) == 2


def test_strict_ignores_region_concentration(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = _write(tmp_path / "a.jsonl", ["es-ES"] * 10)
    assert main(["--strict", str(f)]) == 0
    assert "1 warning(s)" in capsys.readouterr().out


def test_cli_no_warning_output_when_balanced(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    f = _write(tmp_path / "a.jsonl", ["es-ES"] * 4 + ["es-MX"] * 3 + ["es-AR"] * 3)
    assert main([str(f)]) == 0
    out = capsys.readouterr().out
    assert "es-ES: 4 (40%)" in out
    assert "region-concentration" not in out
    assert "0 warning(s)" in out
