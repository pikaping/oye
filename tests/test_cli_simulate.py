"""Tests for `--simulate` in `oye test` and `oye run`."""

import json
from pathlib import Path

import pytest

from oye.cli import main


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


def test_run_simulate_fake_prints_summary(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 3)
    assert main(["run", "--agent", "fake", "--simulate", str(f)]) == 0
    out = capsys.readouterr().out
    assert "conversations: 3" in out
    assert "turns: 3" in out
    assert "fallback turns:" in out
    assert "fallback_end_rate:" in out


def test_test_simulate_saves_results(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 2)
    out_dir = tmp_path / "res"
    code = main(
        ["test", "--agent", "fake", "--simulate", "--max-turns", "2", str(f),
         "--results-dir", str(out_dir)]
    )
    assert code == 0
    files = list(out_dir.glob("*.jsonl"))
    assert len(files) == 1
    lines = [json.loads(x) for x in files[0].read_text(encoding="utf-8").splitlines()]
    assert lines[0]["conversations"] == 2
    assert len(lines) == 3
    assert lines[1]["opening"] == "ey q pasta me queda xfa"
    assert str(files[0]) in capsys.readouterr().err


def test_test_simulate_no_save(tmp_path):
    f = _write(tmp_path / "a.jsonl", 1)
    out_dir = tmp_path / "res"
    code = main(
        ["test", "--agent", "fake", "--simulate", "--no-save", str(f),
         "--results-dir", str(out_dir)]
    )
    assert code == 0
    assert not out_dir.exists()


def test_simulate_gemini_without_key_fails(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    f = _write(tmp_path / "a.jsonl", 1)
    code = main(["run", "--agent", "fake", "--simulate", "--simulator", "gemini", str(f)])
    assert code != 0
    assert "GEMINI_API_KEY" in capsys.readouterr().err


def test_max_turns_must_be_positive(tmp_path):
    f = _write(tmp_path / "a.jsonl", 1)
    with pytest.raises(SystemExit):
        main(["run", "--agent", "fake", "--simulate", "--max-turns", "0", str(f)])


def test_simulate_warns_ignored_flags(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 1)
    prev = tmp_path / "prev.jsonl"
    prev.write_text("", encoding="utf-8")
    code = main(
        ["test", "--agent", "fake", "--simulate", "--no-save", "--format", "json",
         "--fail-under", "0.5", "--compare", str(prev), str(f)]
    )
    err = capsys.readouterr().err
    assert code == 0
    assert "warning: --format is ignored with --simulate" in err
    assert "warning: --fail-under is ignored with --simulate" in err
    assert "warning: --compare is ignored with --simulate" in err


def test_simulate_markdown_format_no_warning(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 1)
    code = main(["run", "--agent", "fake", "--simulate", "--format", "markdown", str(f)])
    assert code == 0
    assert "warning" not in capsys.readouterr().err


def test_simulator_without_simulate_warns(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 1)
    code = main(["run", "--agent", "fake", "--simulator", "fake", str(f)])
    assert code == 0
    assert "warning: --simulator has no effect without --simulate" in capsys.readouterr().err


def test_normal_use_no_warnings(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 1)
    assert main(["run", "--agent", "fake", str(f)]) == 0
    assert "warning" not in capsys.readouterr().err
    assert main(["run", "--agent", "fake", "--simulate", str(f)]) == 0
    assert "warning" not in capsys.readouterr().err
