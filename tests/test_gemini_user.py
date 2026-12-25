"""Tests for GeminiUserSimulator with the SDK mocked (no network)."""

from __future__ import annotations

import builtins
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from oye.generate.gemini import GeminiConfigError
from oye.test.gemini_user import GeminiUserSimulator, build_prompt
from oye.test.simulate import Turn, UserSimulator


def _client(text: str | None) -> MagicMock:
    client = MagicMock()
    client.models.generate_content.return_value = SimpleNamespace(text=text)
    return client


def test_build_prompt_contains_goal_style_and_history() -> None:
    prompt = build_prompt(
        "cancelar mi pedido", [Turn("user", "hola"), Turn("agent", "en que te ayudo")]
    )
    assert "cancelar mi pedido" in prompt
    assert "User: hola" in prompt
    assert "Agent: en que te ayudo" in prompt
    assert "spelling mistakes" in prompt
    assert "FIN" in prompt


def test_build_prompt_empty_history() -> None:
    assert "has not started yet" in build_prompt("x", [])


def test_build_client_without_sdk_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    real_import = builtins.__import__

    def fake_import(name: str, *args: object, **kwargs: object) -> object:
        if name == "google" or name.startswith("google."):
            raise ImportError("no google")
        return real_import(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(builtins, "__import__", fake_import)
    with pytest.raises(GeminiConfigError, match=r"oye\[gemini\]"):
        GeminiUserSimulator(env={"GEMINI_API_KEY": "k"})


def test_explicit_api_key_is_used(monkeypatch: pytest.MonkeyPatch) -> None:
    genai = SimpleNamespace(Client=MagicMock(return_value=_client("hola")))
    monkeypatch.setitem(sys.modules, "google", SimpleNamespace(genai=genai))
    monkeypatch.setitem(sys.modules, "google.genai", genai)
    GeminiUserSimulator(api_key="explicit", env={"GEMINI_API_KEY": "other"})
    genai.Client.assert_called_once_with(api_key="explicit")


def test_next_utterance_parses_and_sends_prompt() -> None:
    client = _client("  oye q onda con mi pedido  ")
    sim = GeminiUserSimulator(client=client, model="m")
    assert isinstance(sim, UserSimulator)
    assert sim.next_utterance("pedido", []) == "oye q onda con mi pedido"
    kwargs = client.models.generate_content.call_args.kwargs
    assert kwargs["model"] == "m"
    assert "pedido" in kwargs["contents"]


@pytest.mark.parametrize("text", ["FIN", " fin. ", "", "   ", None])
def test_end_or_empty_returns_none(text: str | None) -> None:
    sim = GeminiUserSimulator(client=_client(text))
    assert sim.next_utterance("g", []) is None


def test_missing_credentials_raises() -> None:
    with pytest.raises(GeminiConfigError, match="GEMINI_API_KEY"):
        GeminiUserSimulator(env={})


def test_env_key_builds_client_via_injected_builder(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = _client("hola")
    genai = SimpleNamespace(Client=MagicMock(return_value=fake_client))
    google = SimpleNamespace(genai=genai)
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.genai", genai)
    sim = GeminiUserSimulator(env={"GOOGLE_API_KEY": "k"})
    genai.Client.assert_called_once_with(api_key="k")
    assert sim.next_utterance("g", []) == "hola"
