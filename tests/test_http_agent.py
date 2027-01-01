"""Tests for the generic HTTP agent (no network)."""

from __future__ import annotations

import json
from typing import Any

import pytest

from oye.test.agent import Agent, AgentReply
from oye.test.http_agent import HTTPAgent, HTTPAgentConfigError, HTTPAgentError


class FakeTransport:
    def __init__(self, *results: Any) -> None:
        self.results = list(results)
        self.calls: list[tuple[str, dict[str, Any], dict[str, str], float]] = []

    def __call__(
        self, url: str, payload: dict[str, Any], headers: dict[str, str], timeout: float
    ) -> tuple[int, str]:
        self.calls.append((url, payload, headers, timeout))
        result = self.results.pop(0)
        if isinstance(result, BaseException):
            raise result
        return result


def make(transport: FakeTransport, **kwargs: Any) -> tuple[HTTPAgent, list[float]]:
    sleeps: list[float] = []
    kwargs.setdefault("env", {"OYE_HTTP_URL": "http://agent.test/chat"})
    agent = HTTPAgent(client=transport, sleep=sleeps.append, **kwargs)
    return agent, sleeps


def test_missing_url_explains_what_to_configure() -> None:
    with pytest.raises(HTTPAgentConfigError, match="OYE_HTTP_URL"):
        HTTPAgent(env={})


def test_invalid_headers_json() -> None:
    env = {"OYE_HTTP_URL": "http://x", "OYE_HTTP_HEADERS": "not json"}
    with pytest.raises(HTTPAgentConfigError, match="OYE_HTTP_HEADERS"):
        HTTPAgent(env=env)


def test_request_and_full_mapping() -> None:
    body = json.dumps(
        {"text": "hola", "intent": "saludo", "confidence": 0.9, "fallback": False}
    )
    transport = FakeTransport((200, body))
    env = {
        "OYE_HTTP_URL": "http://agent.test/chat",
        "OYE_HTTP_TOKEN": "secret",
        "OYE_HTTP_HEADERS": '{"X-Key": "v"}',
    }
    agent, _ = make(transport, env=env)
    reply = agent.reply("ola", "s1")
    assert reply == AgentReply("hola", "saludo", 0.9, False)
    url, payload, headers, _ = transport.calls[0]
    assert url == "http://agent.test/chat"
    assert payload == {"text": "ola", "session_id": "s1"}
    assert headers["Authorization"] == "Bearer secret"
    assert headers["X-Key"] == "v"


def test_reply_key_and_defaults() -> None:
    agent, _ = make(FakeTransport((200, '{"reply": "vale"}')))
    assert agent.reply("x", "s") == AgentReply("vale", None, 0.0, False)


def test_fallback_flag() -> None:
    agent, _ = make(FakeTransport((200, '{"text": "?", "fallback": true}')))
    assert agent.reply("x", "s").fallback is True


def test_bad_body_raises() -> None:
    agent, _ = make(FakeTransport((200, "nope")))
    with pytest.raises(HTTPAgentError):
        agent.reply("x", "s")
    agent, _ = make(FakeTransport((200, "{}")))
    with pytest.raises(HTTPAgentError, match="text"):
        agent.reply("x", "s")


def test_retries_on_429_5xx_and_timeout() -> None:
    transport = FakeTransport((429, ""), (503, ""), TimeoutError("slow"), (200, '{"text":"ok"}'))
    agent, sleeps = make(transport, retries=3)
    assert agent.reply("x", "s").text == "ok"
    assert len(transport.calls) == 4
    assert len(sleeps) == 3


def test_retries_exhausted() -> None:
    transport = FakeTransport((500, ""), (500, ""), (500, ""))
    agent, sleeps = make(transport, retries=2)
    with pytest.raises(HTTPAgentError, match="3 attempts"):
        agent.reply("x", "s")
    assert len(sleeps) == 2


def test_4xx_fails_immediately() -> None:
    transport = FakeTransport((401, "unauthorized"), (200, '{"text":"no"}'))
    agent, sleeps = make(transport)
    with pytest.raises(HTTPAgentError, match="401"):
        agent.reply("x", "s")
    assert len(transport.calls) == 1
    assert sleeps == []


def test_satisfies_agent_protocol() -> None:
    agent, _ = make(FakeTransport())
    assert isinstance(agent, Agent)
