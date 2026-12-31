"""Tests for the `oye run` subcommand."""

import json
from pathlib import Path

import pytest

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


def _write(path: Path, n: int) -> Path:
    path.write_text("".join(json.dumps(_entry(i)) + "\n" for i in range(n)), encoding="utf-8")
    return path


def _half_correct_agent(monkeypatch):
    """Patch FakeAgent so exactly one of two phrases gets the right intent."""
    from oye.test import fake
    from oye.test.agent import AgentReply

    class Half(fake.FakeAgent):
        def __init__(self) -> None:
            super().__init__()
            self.n = 0

        def reply(self, text, session_id):
            self.n += 1
            if self.n == 1:
                return AgentReply(text="ok", intent="check_balance", confidence=1.0, fallback=False)
            return self.fallback_reply

    monkeypatch.setattr(fake, "FakeAgent", Half)


def test_fail_under_zero_passes(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 2)
    assert main(["run", "--agent", "fake", str(f), "--fail-under", "0.0"]) == 0
    assert "fail-under" not in capsys.readouterr().err


def test_fail_under_one_fails(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 2)
    assert main(["run", "--agent", "fake", str(f), "--fail-under", "1.0"]) == 1
    captured = capsys.readouterr()
    assert "error: intent accuracy 0.0% is below --fail-under 100.0%" in captured.err
    assert captured.out.strip()


def test_fail_under_invalid_values(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 1)
    for bad in ("1.5", "-0.1", "abc", "nan"):
        try:
            main(["run", "--agent", "fake", str(f), "--fail-under", bad])
        except SystemExit as exc:
            assert exc.code == 2
        else:
            raise AssertionError(f"expected SystemExit for {bad}")
    capsys.readouterr()


def test_fail_under_json_stdout_valid(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 2)
    code = main(["run", "--agent", "fake", str(f), "--format", "json", "--fail-under", "0.8"])
    captured = capsys.readouterr()
    assert code == 1
    assert json.loads(captured.out)["overall"]["total"] == 2
    assert "error: intent accuracy 0.0% is below --fail-under 80.0%" in captured.err


def test_fail_under_with_output_file(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 2)
    out = tmp_path / "r.json"
    code = main(["run", "--agent", "fake", str(f), "--format", "json",
                 "--output", str(out), "--fail-under", "0.5"])
    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert "below --fail-under 50.0%" in captured.err
    assert json.loads(out.read_text(encoding="utf-8"))["overall"]["total"] == 2


def test_fail_under_empty_corpus(tmp_path, capsys):
    f = tmp_path / "empty.jsonl"
    f.write_text("", encoding="utf-8")
    assert main(["run", "--agent", "fake", str(f), "--fail-under", "0.0"]) == 0
    assert main(["run", "--agent", "fake", str(f), "--fail-under", "0.1"]) == 1
    assert "intent accuracy 0.0%" in capsys.readouterr().err


def test_fail_under_exact_equality(tmp_path, monkeypatch, capsys):
    f = _write(tmp_path / "a.jsonl", 2)
    _half_correct_agent(monkeypatch)
    assert main(["run", "--agent", "fake", str(f), "--fail-under", "0.5"]) == 0
    assert "fail-under" not in capsys.readouterr().err
    _half_correct_agent(monkeypatch)
    assert main(["run", "--agent", "fake", str(f), "--fail-under", "0.51"]) == 1
    assert "intent accuracy 50.0% is below --fail-under 51.0%" in capsys.readouterr().err


def test_dialogflow_api_error_prints_error_without_traceback(tmp_path, monkeypatch, capsys):
    from oye.test import dialogflow_cx

    class Failing:
        def __init__(self, **kwargs) -> None:
            pass

        def reply(self, text, session_id):
            raise dialogflow_cx.DialogflowCXError("Dialogflow CX permission denied")

    monkeypatch.setattr(dialogflow_cx, "DialogflowCXAgent", Failing)
    f = _write(tmp_path / "a.jsonl", 1)
    assert main(["run", "--agent", "dialogflow", str(f)]) == 1
    err = capsys.readouterr().err
    assert "error: Dialogflow CX permission denied" in err
    assert "Traceback" not in err


def test_fake_agent_rejects_language_and_environment(tmp_path, capsys):
    f = _write(tmp_path / "a.jsonl", 1)
    assert main(["run", "--agent", "fake", str(f), "--language", "en"]) == 1
    assert "only apply to --agent dialogflow" in capsys.readouterr().err
    assert main(["run", "--agent", "fake", str(f), "--environment", "prod"]) == 1


def test_dialogflow_passes_language_and_environment(tmp_path, monkeypatch):
    from oye.test import dialogflow_cx
    from oye.test.fake import FakeAgent

    seen = {}

    class Spy(FakeAgent):
        def __init__(self, **kwargs) -> None:
            super().__init__()
            seen.update(kwargs)

    monkeypatch.setattr(dialogflow_cx, "DialogflowCXAgent", Spy)
    f = _write(tmp_path / "a.jsonl", 1)
    main(["run", "--agent", "dialogflow", str(f), "--language", "en", "--environment", "prod"])
    assert seen == {"language_code": "en", "environment": "prod"}
    seen.clear()
    main(["run", "--agent", "dialogflow", str(f)])
    assert seen == {"language_code": "es", "environment": None}


def test_help_documents_language_and_environment(capsys):
    with pytest.raises(SystemExit):
        main(["run", "--help"])
    out = capsys.readouterr().out
    assert "--language" in out and "--environment" in out


def test_help_mentions_dialogflow(capsys):
    with pytest.raises(SystemExit):
        main(["run", "--help"])
    assert "dialogflow" in capsys.readouterr().out


def test_run_format_html(tmp_path, capsys):
    f = tmp_path / "a.jsonl"
    f.write_text(json.dumps(_entry(1)) + "\n", encoding="utf-8")
    assert main(["run", "--agent", "fake", str(f), "--format", "html"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("<!doctype html>") and "</html>" in out
