"""Tests for `oye test --compare`."""

import json
from pathlib import Path

from oye.cli import main
from oye.test.compare import compare_runs, format_delta, render_comparison


def test_format_delta_up_down_equal() -> None:
    assert format_delta(0.5, 0.75) == "50.0% -> 75.0% (+25.0 pp)"
    assert format_delta(0.75, 0.5) == "75.0% -> 50.0% (-25.0 pp)"
    assert format_delta(0.5, 0.5) == "50.0% -> 50.0% (+0.0 pp)"


def _corpus(path: Path) -> Path:
    entry = {
        "text": "ey q pasta me queda xfa",
        "intent": "check_balance",
        "region": "es-ES",
        "features": ["slang", "typo"],
        "synthetic": True,
    }
    path.write_text(
        "".join(json.dumps({**entry, "id": f"oye-{9000 + i}"}) + "\n" for i in range(3)),
        encoding="utf-8",
    )
    return path


def _prev(path: Path, flags: dict[str, bool]) -> Path:
    lines = [json.dumps({"oye_version": "0", "agent": "fake", "phrases": len(flags)})]
    for i, c in flags.items():
        lines.append(json.dumps({"id": i, "correct": c, "fallback": not c}))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_compare_runs_flips():
    prev = [{"id": "a", "correct": True, "fallback": False},
            {"id": "b", "correct": False, "fallback": True}]
    cur = [{"id": "a", "correct": False, "fallback": True},
           {"id": "b", "correct": True, "fallback": False},
           {"id": "c", "correct": True, "fallback": False}]
    cmp = compare_runs(prev, cur)
    assert cmp.regressions == ["a"] and cmp.fixes == ["b"] and cmp.common == 2
    text = render_comparison(cmp)
    assert "50.0% -> 66.7%" in text and "a" in text


def test_cli_compare_prints_flips(tmp_path, capsys):
    corpus = _corpus(tmp_path / "c.jsonl")
    prev = _prev(tmp_path / "p.jsonl", {"oye-9000": True, "oye-9001": False, "oye-9002": False})
    code = main(["test", "--agent", "fake", str(corpus), "--no-save", "--compare", str(prev)])
    assert code == 0
    out = capsys.readouterr().out
    assert "Comparison with previous run" in out
    assert "Intent accuracy" in out and "Fallback rate" in out


def test_cli_compare_missing_file(tmp_path, capsys):
    corpus = _corpus(tmp_path / "c.jsonl")
    code = main(["test", "--agent", "fake", str(corpus), "--no-save",
                 "--compare", str(tmp_path / "nope.jsonl")])
    assert code == 2
    assert "error:" in capsys.readouterr().err


def test_cli_compare_invalid_file(tmp_path, capsys):
    corpus = _corpus(tmp_path / "c.jsonl")
    bad = tmp_path / "bad.jsonl"
    bad.write_text("not json\n", encoding="utf-8")
    assert main(["test", "--agent", "fake", str(corpus), "--no-save", "--compare", str(bad)]) == 2
    nofields = tmp_path / "nf.jsonl"
    nofields.write_text('{"a": 1}\n{"id": "x"}\n', encoding="utf-8")
    assert main(["test", "--agent", "fake", str(corpus), "--no-save",
                 "--compare", str(nofields)]) == 2
    assert "error:" in capsys.readouterr().err


def test_cli_compare_json_keeps_stdout_valid(tmp_path, capsys):
    corpus = _corpus(tmp_path / "c.jsonl")
    prev = _prev(tmp_path / "p.jsonl", {"oye-9000": True})
    assert main(["test", "--agent", "fake", str(corpus), "--no-save", "--format", "json",
                 "--compare", str(prev)]) == 0
    captured = capsys.readouterr()
    json.loads(captured.out)
    assert "Comparison" in captured.err
