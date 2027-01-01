"""Generic HTTP implementation of the `Agent` interface.

`HTTPAgent` talks to any agent exposed over HTTP. It uses only the standard
library, so no extra is needed.

Request: ``POST <OYE_HTTP_URL>`` with a JSON body
``{"text": "...", "session_id": "..."}``.

Response: a JSON object with ``text`` (or ``reply``) and optionally
``intent``, ``confidence`` and ``fallback``.

Configuration is read from the environment:

- ``OYE_HTTP_URL``: endpoint URL (required).
- ``OYE_HTTP_TOKEN`` (optional): sent as ``Authorization: Bearer <token>``.
- ``OYE_HTTP_HEADERS`` (optional): JSON object with extra headers.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from typing import Any

from oye.test.agent import AgentReply

ENV_URL = "OYE_HTTP_URL"
ENV_TOKEN = "OYE_HTTP_TOKEN"
ENV_HEADERS = "OYE_HTTP_HEADERS"

# A transport takes (url, payload, headers, timeout) and returns (status, body).
# It raises TimeoutError or OSError on network failures.
Transport = Callable[[str, dict[str, Any], dict[str, str], float], tuple[int, str]]


class HTTPAgentConfigError(RuntimeError):
    """Raised when the HTTP agent configuration is missing or invalid."""


class HTTPAgentError(RuntimeError):
    """Raised when a request to the HTTP agent fails."""


def _urllib_transport(
    url: str, payload: dict[str, Any], headers: dict[str, str], timeout: float
) -> tuple[int, str]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            return response.status, response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, TimeoutError):
            raise exc.reason from exc
        raise


class HTTPAgent:
    """Agent backed by a plain HTTP endpoint.

    Pass `client` (a `Transport`) to skip the network, which is what the tests
    do. 429, 5xx, timeouts and connection errors are retried; other 4xx fail
    immediately.
    """

    def __init__(
        self,
        url: str | None = None,
        token: str | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float = 30.0,
        client: Transport | None = None,
        env: Mapping[str, str] | None = None,
        retries: int = 2,
        sleep: Callable[[float], None] = time.sleep,
        backoff: float = 1.0,
    ) -> None:
        environ = os.environ if env is None else env
        self.url = url or environ.get(ENV_URL, "")
        if not self.url:
            raise HTTPAgentConfigError(
                f"The HTTP agent is not configured. Set {ENV_URL} to the agent "
                f"endpoint URL (optionally {ENV_TOKEN} for a Bearer token and "
                f"{ENV_HEADERS} for extra headers as a JSON object)."
            )
        self.timeout = timeout
        self.retries = max(0, retries)
        self.backoff = backoff
        self._sleep = sleep
        self._client: Transport = client if client is not None else _urllib_transport

        self.headers: dict[str, str] = {"Content-Type": "application/json"}
        self.headers.update(self._parse_headers(environ.get(ENV_HEADERS, "")))
        if headers:
            self.headers.update(headers)
        token = token or environ.get(ENV_TOKEN, "")
        if token:
            self.headers["Authorization"] = f"Bearer {token}"

    @staticmethod
    def _parse_headers(raw: str) -> dict[str, str]:
        if not raw.strip():
            return {}
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise HTTPAgentConfigError(
                f'{ENV_HEADERS} must be a JSON object, for example {{"X-Key": "value"}}.'
            ) from exc
        if not isinstance(parsed, dict):
            raise HTTPAgentConfigError(
                f'{ENV_HEADERS} must be a JSON object, for example {{"X-Key": "value"}}.'
            )
        return {str(k): str(v) for k, v in parsed.items()}

    def reply(self, text: str, session_id: str) -> AgentReply:
        """POST `text` to the endpoint and map the answer to an `AgentReply`."""
        payload = {"text": text, "session_id": session_id}
        attempt = 0
        while True:
            try:
                status, body = self._client(
                    self.url, payload, dict(self.headers), self.timeout
                )
            except (TimeoutError, OSError) as exc:
                failure = f"{type(exc).__name__}: {exc}"
            else:
                if 200 <= status < 300:
                    return _to_reply(body)
                if status != 429 and status < 500:
                    raise HTTPAgentError(
                        f"HTTP agent rejected the request with status {status}: "
                        f"{body[:200]}"
                    )
                failure = f"status {status}"
            if attempt >= self.retries:
                raise HTTPAgentError(
                    f"HTTP agent failed after {attempt + 1} attempts ({failure})."
                )
            attempt += 1
            self._sleep(self.backoff * attempt)


def _to_reply(body: str) -> AgentReply:
    try:
        data = json.loads(body)
    except json.JSONDecodeError as exc:
        raise HTTPAgentError("HTTP agent returned a response that is not JSON.") from exc
    if not isinstance(data, dict):
        raise HTTPAgentError("HTTP agent response must be a JSON object.")
    text = data.get("text", data.get("reply"))
    if not isinstance(text, str):
        raise HTTPAgentError(
            'HTTP agent response must include a string "text" (or "reply") field.'
        )
    intent = data.get("intent")
    try:
        confidence = float(data.get("confidence") or 0.0)
    except (TypeError, ValueError) as exc:
        raise HTTPAgentError("HTTP agent returned a non-numeric confidence.") from exc
    return AgentReply(
        text=text,
        intent=str(intent) if intent else None,
        confidence=confidence,
        fallback=bool(data.get("fallback", False)),
    )
