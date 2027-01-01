"""Tests for the Vertex AI agent: no network, no credentials, SDK mocked."""

import builtins
import json
import sys
import types

import pytest

from oye.cli import main
from oye.test.agent import Agent, AgentReply
from oye.test.vertex_ai import VertexAIAgent, VertexAIConfigError, VertexAIError

ENV = {"GOOGLE_CLOUD_PROJECT": "p", "VERTEX_AI_MODEL": "gemini-x"}


class _APIError(Exception):
    def __init__(self, code: int) -> None:
        super().__init__(f"error {code}")
        self.code = code


class _Models:
    def __init__(self, outcomes) -> None:
        self.outcomes = list(outcomes)
        self.calls: list[dict] = []

    def generate_content(self, model, contents, config=None):
        self.calls.append({"model": model, "contents": list(contents), "config": config})
        out = self.outcomes.pop(0) if self.outcomes else "ok"
        if isinstance(out, Exception):
            raise out
        return types.SimpleNamespace(text=out)


def _agent(outcomes=(), **kw):
    models = _Models(outcomes)
    client = types.SimpleNamespace(models=models)
    kw.setdefault("env", ENV)
    kw.setdefault("sleep", lambda s: None)
    return VertexAIAgent(client=client, **kw), models


def test_implements_agent_and_maps_reply():
    agent, _ = _agent(["hola"])
    assert isinstance(agent, Agent)
    assert agent.reply("ey", "s1") == AgentReply(text="hola", fallback=False)


def test_default_location_and_system_prompt():
    agent, models = _agent(env={**ENV, "VERTEX_AI_SYSTEM_PROMPT": "sé breve"})
    assert agent.location == "us-central1"
    agent.reply("ey", "s")
    assert models.calls[0]["config"] == {"system_instruction": "sé breve"}
    assert models.calls[0]["model"] == "gemini-x"


def test_missing_config_lists_variables():
    with pytest.raises(VertexAIConfigError) as exc:
        VertexAIAgent(client=object(), env={})
    assert "GOOGLE_CLOUD_PROJECT" in str(exc.value)
    assert "VERTEX_AI_MODEL" in str(exc.value)


def test_missing_sdk_explains_extra(monkeypatch):
    real_import = builtins.__import__

    def fake_import(name, *a, **k):
        if name == "google" or name.startswith("google."):
            raise ImportError(name)
        return real_import(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    monkeypatch.delitem(sys.modules, "google", raising=False)
    with pytest.raises(VertexAIConfigError, match=r"oye\[vertex\]"):
        VertexAIAgent(env=ENV)


def test_history_is_kept_per_session():
    agent, models = _agent(["a1", "b1", "a2"])
    agent.reply("uno", "A")
    agent.reply("otro", "B")
    agent.reply("dos", "A")
    assert len(models.calls[0]["contents"]) == 1
    assert len(models.calls[1]["contents"]) == 1
    third = models.calls[2]["contents"]
    assert [c["role"] for c in third] == ["user", "model", "user"]
    assert third[1]["parts"][0]["text"] == "a1"
    assert third[2]["parts"][0]["text"] == "dos"


def test_retries_transient_then_succeeds():
    sleeps: list[float] = []
    agent, models = _agent([_APIError(503), _APIError(429), "ok"], sleep=sleeps.append)
    assert agent.reply("x", "s").text == "ok"
    assert len(models.calls) == 3
    assert sleeps == [1.0, 2.0]
    # The retried turn is not duplicated in the history.
    agent.reply("y", "s")
    assert len(models.calls[3]["contents"]) == 3


def test_retries_exhausted_and_history_untouched():
    agent, models = _agent([_APIError(503)] * 3 + ["ok"])
    with pytest.raises(VertexAIError, match="3 attempts"):
        agent.reply("x", "s")
    agent.reply("y", "s")
    assert len(models.calls[-1]["contents"]) == 1


def test_permanent_error_not_retried():
    agent, models = _agent([_APIError(403)])
    with pytest.raises(VertexAIError, match="permission denied"):
        agent.reply("x", "s")
    assert len(models.calls) == 1
    agent, models = _agent([_APIError(400)])
    with pytest.raises(VertexAIError, match="failed"):
        agent.reply("x", "s")
    assert len(models.calls) == 1


def test_real_client_built_in_vertex_mode(monkeypatch):
    seen: dict = {}

    class _Client:
        def __init__(self, **kw) -> None:
            seen.update(kw)

    genai = types.ModuleType("google.genai")
    genai.Client = _Client
    google = types.ModuleType("google")
    google.genai = genai
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.genai", genai)
    VertexAIAgent(env={**ENV, "GOOGLE_APPLICATION_CREDENTIALS": "/k.json"})
    assert seen == {"vertexai": True, "project": "p", "location": "us-central1"}


def _corpus(tmp_path):
    entry = {
        "id": "oye-9000",
        "text": "ey q pasta me queda xfa",
        "intent": "check_balance",
        "region": "es-ES",
        "features": ["slang", "typo"],
        "synthetic": True,
    }
    f = tmp_path / "a.jsonl"
    f.write_text(json.dumps(entry) + "\n", encoding="utf-8")
    return f


def test_cli_vertex_missing_config(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    monkeypatch.delenv("VERTEX_AI_MODEL", raising=False)
    assert main(["run", "--agent", "vertex", str(_corpus(tmp_path))]) == 1
    err = capsys.readouterr().err
    assert "VERTEX_AI_MODEL" in err
    assert "Traceback" not in err


@pytest.mark.parametrize(
    "flags", [["--url", "http://x"], ["--timeout", "5"], ["--language", "en"], ["--environment", "e"]]
)
def test_cli_vertex_rejects_foreign_flags(tmp_path, capsys, flags):
    assert main(["run", "--agent", "vertex", str(_corpus(tmp_path)), *flags]) == 1
    assert "only apply to --agent" in capsys.readouterr().err
