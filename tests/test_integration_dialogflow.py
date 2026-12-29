"""End-to-end tests: `oye run --agent dialogflow` with a fake SDK (no network, no credentials)."""

import json
import sys
import types
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from oye.cli import main

ENV = {
    "GOOGLE_CLOUD_PROJECT": "proj",
    "DIALOGFLOW_CX_LOCATION": "global",
    "DIALOGFLOW_CX_AGENT_ID": "agent-1",
    "GOOGLE_APPLICATION_CREDENTIALS": "/tmp/fake-key.json",
}


def _entry(i: int) -> dict:
    return {
        "id": f"oye-{9500 + i}",
        "text": "ey q pasta me queda xfa",
        "intent": "check_balance",
        "region": "es-ES",
        "features": ["slang", "typo"],
        "synthetic": True,
    }


def _corpus(tmp_path: Path, n: int = 2) -> Path:
    path = tmp_path / "a.jsonl"
    path.write_text("".join(json.dumps(_entry(i)) + "\n" for i in range(n)), encoding="utf-8")
    return path


def _install_sdk(monkeypatch, behavior):
    """Install a fake `google.cloud.dialogflowcx_v3`; `behavior(request)` returns or raises."""
    calls: list[dict] = []

    class SessionsClient:
        def __init__(self, **kwargs):
            pass

        def session_path(self, project, location, agent, session):
            return f"projects/{project}/locations/{location}/agents/{agent}/sessions/{session}"

        def detect_intent(self, request):
            calls.append(request)
            return behavior(request)

    mod = types.ModuleType("google.cloud.dialogflowcx_v3")
    mod.SessionsClient = SessionsClient
    google = types.ModuleType("google")
    cloud = types.ModuleType("google.cloud")
    cloud.dialogflowcx_v3 = mod
    google.cloud = cloud
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.cloud", cloud)
    monkeypatch.setitem(sys.modules, "google.cloud.dialogflowcx_v3", mod)
    return calls


def _set_env(monkeypatch):
    for key, value in ENV.items():
        monkeypatch.setenv(key, value)


def _ok(request):
    return NS(
        query_result=NS(
            response_messages=[NS(text=NS(text=["tienes 10 euros"]))],
            match=NS(
                match_type="INTENT",
                intent=NS(display_name="check_balance"),
                confidence=0.9,
            ),
        )
    )


def test_report_with_fake_sdk(tmp_path, monkeypatch, capsys):
    _set_env(monkeypatch)
    calls = _install_sdk(monkeypatch, _ok)
    f = _corpus(tmp_path, 3)
    assert main(["run", "--agent", "dialogflow", str(f), "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["overall"]["total"] == 3
    assert data["overall"]["intent_accuracy"] == 1.0
    assert len(calls) == 3
    assert calls[0]["query_input"]["text"]["text"] == "ey q pasta me queda xfa"
    assert calls[0]["query_input"]["language_code"] == "es"
    assert calls[0]["session"].startswith("projects/proj/locations/global/agents/agent-1/sessions/")


def test_markdown_report_and_output_file(tmp_path, monkeypatch, capsys):
    _set_env(monkeypatch)
    _install_sdk(monkeypatch, _ok)
    f = _corpus(tmp_path)
    out = tmp_path / "report.md"
    assert main(["run", "--agent", "dialogflow", str(f), "--output", str(out)]) == 0
    assert out.read_text(encoding="utf-8").strip()


def test_language_and_environment_reach_the_request(tmp_path, monkeypatch):
    _set_env(monkeypatch)
    calls = _install_sdk(monkeypatch, _ok)
    f = _corpus(tmp_path, 1)
    args = ["run", "--agent", "dialogflow", str(f), "--language", "en", "--environment", "prod"]
    assert main(args) == 0
    assert calls[0]["query_input"]["language_code"] == "en"
    assert "/environments/prod/sessions/" in calls[0]["session"]


def test_fallback_replies_lower_accuracy(tmp_path, monkeypatch, capsys):
    _set_env(monkeypatch)

    def no_match(request):
        return NS(
            query_result=NS(response_messages=[], match=NS(match_type=NS(name="NO_MATCH")))
        )

    _install_sdk(monkeypatch, no_match)
    f = _corpus(tmp_path, 2)
    assert main(["run", "--agent", "dialogflow", str(f), "--format", "json",
                 "--fail-under", "0.5"]) == 1
    captured = capsys.readouterr()
    assert json.loads(captured.out)["overall"]["intent_accuracy"] == 0.0
    assert "below --fail-under" in captured.err


def test_missing_env_explains_what_to_configure(tmp_path, monkeypatch, capsys):
    for key in ENV:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.delenv("DIALOGFLOW_CX_ENVIRONMENT", raising=False)
    calls = _install_sdk(monkeypatch, _ok)
    f = _corpus(tmp_path, 1)
    assert main(["run", "--agent", "dialogflow", str(f)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    for name in ("GOOGLE_CLOUD_PROJECT", "DIALOGFLOW_CX_LOCATION", "DIALOGFLOW_CX_AGENT_ID"):
        assert name in captured.err
    assert "Traceback" not in captured.err
    assert calls == []


@pytest.mark.parametrize(
    "name,hint",
    [("PermissionDenied", "permission denied"), ("NotFound", "not found"), ("Weird", "Weird")],
)
def test_sdk_error_is_reported_as_dialogflow_error(tmp_path, monkeypatch, capsys, name, hint):
    _set_env(monkeypatch)

    def boom(request):
        raise type(name, (Exception,), {})("sdk exploded")

    _install_sdk(monkeypatch, boom)
    f = _corpus(tmp_path, 1)
    assert main(["run", "--agent", "dialogflow", str(f)]) == 1
    err = capsys.readouterr().err
    assert "error: Dialogflow CX" in err
    assert hint in err
    assert "Traceback" not in err


def test_sdk_error_is_a_dialogflow_cx_error(monkeypatch):
    from oye.test.dialogflow_cx import DialogflowCXAgent, DialogflowCXError

    def boom(request):
        raise type("PermissionDenied", (Exception,), {})("nope")

    _install_sdk(monkeypatch, boom)
    agent = DialogflowCXAgent(env=ENV)
    with pytest.raises(DialogflowCXError):
        agent.reply("hola", "s1")
