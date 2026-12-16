"""Tests for the `oye run` subcommand."""

import json
from pathlib import Path

from oye.cli import main

ROOT = Path(__file__).resolve().parent.parent


def _entry(i: int) -> dict:
    return {
        "id": f"oye-{9000 + i}",
        "text": "ey q pasta me queda xfa",
        "intent": "check_balance",
        "region": "es-ES",
        "features": ["slang", "typo"],
        "synthetic": True,
    }


def test_fake_on_tmp_jsonl(tmp_path, capsys):
    f = tmp_path / "a.jsonl"
    f.write_text("\n".join(json.dumps(_entry(i)) for i in range(3)) + "\n", encoding="utf-8")
    assert main(["run", "--agent", "fake", str(f), "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["overall"]["total"] == 3


def test_markdown_default(tmp_path, capsys):
    f = tmp_path / "a.jsonl"
    f.write_text(json.dumps(_entry(1)) + "\n", encoding="utf-8")
    assert main(["run", "--agent", "fake", str(f)]) == 0
    assert capsys.readouterr().out.strip()


def test_fake_on_real_corpus(capsys):
    assert main(["run", "--agent", "fake", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    lines = sum(
        1
        for p in (ROOT / "corpus" / "data").glob("*.jsonl")
        for line in p.read_text(encoding="utf-8").splitlines()
        if line.strip()
    )
    assert data["overall"]["total"] == lines


def test_output_file(tmp_path, capsys):
    f = tmp_path / "a.jsonl"
    f.write_text(json.dumps(_entry(1)) + "\n", encoding="utf-8")
    out = tmp_path / "r.json"
    assert main(["run", "--agent", "fake", str(f), "--format", "json", "--output", str(out)]) == 0
    assert capsys.readouterr().out == ""
    assert json.loads(out.read_text(encoding="utf-8"))["overall"]["total"] == 1


def test_invalid_path(tmp_path, capsys):
    assert main(["run", "--agent", "fake", str(tmp_path / "missing.jsonl")]) == 1
    assert capsys.readouterr().err.startswith("error:")


def test_invalid_corpus(tmp_path, capsys):
    f = tmp_path / "bad.jsonl"
    f.write_text("not json\n", encoding="utf-8")
    assert main(["run", "--agent", "fake", str(f)]) == 1
    assert "error:" in capsys.readouterr().err


def test_empty_directory(tmp_path, capsys):
    assert main(["run", "--agent", "fake", str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert f"warning: no *.jsonl files found in {tmp_path}" in captured.err
    assert "error:" in captured.err
    assert captured.out == ""


def test_mixed_directories_warn(tmp_path, capsys):
    full = tmp_path / "full"
    empty = tmp_path / "empty"
    full.mkdir()
    empty.mkdir()
    (full / "a.jsonl").write_text(json.dumps(_entry(1)) + "\n", encoding="utf-8")
    assert main(["run", "--agent", "fake", str(full), str(empty), "--format", "json"]) == 0
    captured = capsys.readouterr()
    assert f"warning: no *.jsonl files found in {empty}" in captured.err
    assert str(full) not in captured.err
    assert json.loads(captured.out)["overall"]["total"] == 1


def test_dialogflow_unconfigured(tmp_path, monkeypatch, capsys):
    for var in ("GOOGLE_CLOUD_PROJECT", "DIALOGFLOW_CX_LOCATION",
                "DIALOGFLOW_CX_AGENT_ID", "GOOGLE_APPLICATION_CREDENTIALS"):
        monkeypatch.delenv(var, raising=False)
    assert main(["run", "--agent", "dialogflow"]) == 1
    assert "error:" in capsys.readouterr().err
