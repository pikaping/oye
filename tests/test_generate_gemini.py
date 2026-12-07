"""Tests for oye.generate.gemini (mock client only)."""

import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock

import pytest

from corpus.loader import Entry
from oye.generate.base import VariantGenerator
from oye.generate.gemini import (
    GeminiConfigError,
    GeminiResponseError,
    GeminiVariantGenerator,
)

SRC = Entry("oye-0001", "¿Me ayudas, porfa?", "help", "es-AR", ("slang",), False)


def _client(text: str) -> MagicMock:
    client = MagicMock()
    client.models.generate_content.return_value = SimpleNamespace(text=text)
    return client


def test_missing_key_raises() -> None:
    with pytest.raises(GeminiConfigError, match="GEMINI_API_KEY"):
        GeminiVariantGenerator(env={})


def _fake_google(monkeypatch: pytest.MonkeyPatch, genai: object) -> None:
    """Make ``from google import genai`` resolve to ``genai`` (None = not installed)."""
    if genai is None:
        # A None entry makes the import raise ImportError; ``from google import
        # genai`` would otherwise bind None if a real ``google`` package exists.
        monkeypatch.setitem(sys.modules, "google", None)  # type: ignore[arg-type]
    else:
        google = ModuleType("google")
        google.genai = genai  # type: ignore[attr-defined]
        monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.genai", genai)  # type: ignore[arg-type]


def test_real_path_without_sdk_points_to_extra(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_google(monkeypatch, None)
    with pytest.raises(GeminiConfigError, match=r"oye\[gemini\]"):
        GeminiVariantGenerator(env={"GEMINI_API_KEY": "k"})


def test_real_path_builds_client_with_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    genai = MagicMock()
    _fake_google(monkeypatch, genai)
    gen = GeminiVariantGenerator(env={"GEMINI_API_KEY": "secret"})
    genai.Client.assert_called_once_with(api_key="secret")
    assert gen._client is genai.Client.return_value


def test_falls_back_to_google_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    genai = MagicMock()
    _fake_google(monkeypatch, genai)
    GeminiVariantGenerator(env={"GOOGLE_API_KEY": "fallback"})
    genai.Client.assert_called_once_with(api_key="fallback")


def test_injected_client_needs_no_key_and_fits_protocol() -> None:
    gen: VariantGenerator = GeminiVariantGenerator(client=_client("[]"), env={})
    assert gen.generate(SRC, 0) == []


def test_happy_path_filters_and_limits() -> None:
    client = _client(
        "```json\n"
        '["me ayudas xfa", "¿Me ayudas, porfa?", "me ayudas xfa", "ayuda che", "otra"]\n'
        "```"
    )
    gen = GeminiVariantGenerator(client=client, model="m")
    assert gen.generate(SRC, 2) == ["me ayudas xfa", "ayuda che"]
    assert client.models.generate_content.call_args.kwargs["model"] == "m"


def test_malformed_json_raises() -> None:
    gen = GeminiVariantGenerator(client=_client("no es json"))
    with pytest.raises(GeminiResponseError, match="valid JSON"):
        gen.generate(SRC, 2)


def test_wrong_shape_and_too_few_raise() -> None:
    with pytest.raises(GeminiResponseError):
        GeminiVariantGenerator(client=_client('{"a": 1}')).generate(SRC, 1)
    with pytest.raises(GeminiResponseError, match="expected 3"):
        GeminiVariantGenerator(client=_client('["uno"]')).generate(SRC, 3)


def test_prompt_has_region_and_intent() -> None:
    client = _client('["a b", "c d"]')
    GeminiVariantGenerator(client=client).generate(SRC, 2)
    prompt = client.models.generate_content.call_args.kwargs["contents"]
    assert "es-AR" in prompt and "help" in prompt and SRC.text in prompt
