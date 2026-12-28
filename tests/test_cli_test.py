"""Tests for the `oye test` subcommand."""

import json
import re
from pathlib import Path

from oye.cli import main
from oye.test.results import read_results


def _write(path: Path, n: int) -> Path:
    entry = {
        "text": "ey q pasta me queda xfa",
        "intent": "check_balance",
        "region": "es-ES",
        "features": ["slang", "typo"],
        "synthetic": True,
    }
    path.write_text(
        "".join(json.dumps({**entry, "id": f"oye-{9000 + i}"}) + "\n" for i in range(n)),
        encoding="utf-8",
    )
    return path


def test_creates_results_file(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 3)
    out = tmp_path / "res"
    assert main(["test", "--agent", "fake", str(f), "--results-dir", str(out)]) == 0
    files = list(out.glob("*.jsonl"))
    assert len(files) == 1
    assert re.fullmatch(r"\d{8}T\d{6}Z-fake\.jsonl", files[0].name)
    header, rows = read_results(files[0])
    assert header["agent"] == "fake" and len(rows) == 3
    captured = capsys.readouterr()
    assert str(files[0]) in captured.err
    assert captured.out.strip()


def test_default_results_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    f = _write(tmp_path / "a.jsonl", 1)
    assert main(["test", "--agent", "fake", str(f)]) == 0
    assert len(list((tmp_path / "oye-results").glob("*-fake.jsonl"))) == 1


def test_no_save(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 1)
    out = tmp_path / "res"
    assert main(["test", "--agent", "fake", str(f), "--results-dir", str(out), "--no-save"]) == 0
    assert not out.exists()
    assert "results saved" not in capsys.readouterr().err


def test_run_alias_does_not_save(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    f = _write(tmp_path / "a.jsonl", 1)
    assert main(["run", "--agent", "fake", str(f)]) == 0
    assert not (tmp_path / "oye-results").exists()


def test_fail_under_still_saves(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 2)
    out = tmp_path / "res"
    code = main(["test", "--agent", "fake", str(f), "--results-dir", str(out),
                 "--fail-under", "1.0"])
    assert code == 1
    assert len(list(out.glob("*.jsonl"))) == 1
    assert "below --fail-under 100.0%" in capsys.readouterr().err


def test_fail_under_zero_passes(tmp_path):
    f = _write(tmp_path / "a.jsonl", 2)
    assert main(["test", "--agent", "fake", str(f), "--no-save", "--fail-under", "0.0"]) == 0


def test_error_exit_code_saves_nothing(tmp_path, capsys):
    out = tmp_path / "res"
    code = main(["test", "--agent", "fake", str(tmp_path / "missing.jsonl"),
                 "--results-dir", str(out)])
    assert code == 1
    assert capsys.readouterr().err.startswith("error:")
    assert not out.exists()


def test_limit_and_seed_are_deterministic(tmp_path, capsys):
    f = tmp_path / "c.jsonl"
    src = sorted((Path(__file__).resolve().parent.parent / "corpus" / "data").glob("*.jsonl"))[0]
    f.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    outs = []
    for _ in range(2):
        assert main(["run", "--agent", "fake", str(f), "--format", "json",
                     "--limit", "3", "--seed", "7"]) == 0
        outs.append(capsys.readouterr().out)
    assert outs[0] == outs[1]
    assert '"total": 3' in outs[0]


def test_invalid_limit_exits_2(capsys):
    import pytest

    for bad in ("0", "-1", "x"):
        with pytest.raises(SystemExit) as exc:
            main(["test", "--agent", "fake", "--limit", bad])
        assert exc.value.code == 2


def test_test_format_html_stdout_and_output(tmp_path, capsys):
    f = tmp_path / "a.jsonl"
    f.write_text(json.dumps(_html_entry()) + "\n", encoding="utf-8")
    args = ["test", "--agent", "fake", str(f), "--no-save", "--format", "html"]
    assert main(args) == 0
    out = capsys.readouterr().out
    assert out.startswith("<!doctype html>")
    dest = tmp_path / "r.html"
    assert main([*args, "--output", str(dest)]) == 0
    assert capsys.readouterr().out == ""
    assert dest.read_text(encoding="utf-8") == out


def test_test_format_html_compare(tmp_path, capsys):
    f = tmp_path / "a.jsonl"
    f.write_text(json.dumps(_html_entry()) + "\n", encoding="utf-8")
    prev = tmp_path / "p.jsonl"
    prev.write_text(
        json.dumps({"agent": "fake"}) + "\n"
        + json.dumps({"id": "oye-9000", "correct": True, "fallback": False}) + "\n",
        encoding="utf-8",
    )
    assert main(["test", "--agent", "fake", str(f), "--no-save", "--format", "html",
                 "--compare", str(prev)]) == 0
    out = capsys.readouterr().out
    assert "Comparison with previous run" in out
    assert out.count("<!doctype html>") == 1


def _html_entry() -> dict:
    return {
        "id": "oye-9000", "text": "ey q pasta me queda xfa", "intent": "check_balance",
        "region": "es-ES", "features": ["slang", "typo"], "synthetic": True,
    }


def _freeze_clock(monkeypatch):
    from datetime import UTC, datetime

    class _Fixed(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC)

    monkeypatch.setattr("oye.cli.datetime", _Fixed)


def test_same_second_runs_do_not_overwrite(tmp_path, monkeypatch):
    _freeze_clock(monkeypatch)
    f = _write(tmp_path / "a.jsonl", 1)
    out = tmp_path / "res"
    for _ in range(2):
        assert main(["test", "--agent", "fake", str(f), "--results-dir", str(out)]) == 0
    assert len(list(out.glob("*.jsonl"))) == 2


def test_same_second_simulate_runs_do_not_overwrite(tmp_path, monkeypatch):
    _freeze_clock(monkeypatch)
    f = _write(tmp_path / "a.jsonl", 1)
    out = tmp_path / "res"
    for _ in range(2):
        assert main(["test", "--agent", "fake", "--simulate", str(f),
                     "--results-dir", str(out)]) == 0
    assert len(list(out.glob("*.jsonl"))) == 2
