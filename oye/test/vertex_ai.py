"""Vertex AI (Gemini) implementation of the `Agent` interface.

`VertexAIAgent` sends each utterance to a Gemini model on Vertex AI and keeps
the conversation history per session id. From the CLI it is selected with
``oye run --agent vertex`` (or ``oye test --agent vertex``).

Requires the optional extra: ``pip install "oye[vertex]"`` (the ``google-genai``
SDK, used in Vertex mode).

Configuration is read from the environment:

- ``GOOGLE_CLOUD_PROJECT``: Google Cloud project id.
- ``VERTEX_AI_MODEL``: model name (for example ``gemini-2.0-flash``).
- ``VERTEX_AI_LOCATION`` (optional): region, default ``us-central1``.
- ``VERTEX_AI_SYSTEM_PROMPT`` (optional): system instruction for the agent.
- Credentials: Application Default Credentials
  (``gcloud auth application-default login``) or
  ``GOOGLE_APPLICATION_CREDENTIALS`` pointing to a service account key file.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Mapping
from typing import Any

from oye.test.agent import AgentReply

ENV_PROJECT = "GOOGLE_CLOUD_PROJECT"
ENV_LOCATION = "VERTEX_AI_LOCATION"
ENV_MODEL = "VERTEX_AI_MODEL"
ENV_SYSTEM_PROMPT = "VERTEX_AI_SYSTEM_PROMPT"
ENV_CREDENTIALS = "GOOGLE_APPLICATION_CREDENTIALS"

DEFAULT_LOCATION = "us-central1"

_TRANSIENT_CODES = {429, 500, 503, 504}
_TRANSIENT_NAMES = {"ServiceUnavailable", "DeadlineExceeded", "ResourceExhausted", "TimeoutError"}


class VertexAIConfigError(RuntimeError):
    """Raised when the Vertex AI configuration, credentials or SDK is missing."""


class VertexAIError(RuntimeError):
    """Raised when a Vertex AI call fails."""


class VertexAIAgent:
    """Agent backed by a Gemini model on Vertex AI.

    Pass `client` (anything with ``models.generate_content``) to skip the SDK
    and the credentials, which is what the tests do. The history of each
    `session_id` is sent with every request; a failed request leaves it
    unchanged.
    """

    def __init__(
        self,
        project: str | None = None,
        location: str | None = None,
        model: str | None = None,
        system_prompt: str | None = None,
        client: Any | None = None,
        env: Mapping[str, str] | None = None,
        retries: int = 2,
        sleep: Callable[[float], None] = time.sleep,
        backoff: float = 1.0,
    ) -> None:
        environ = os.environ if env is None else env
        self.project = project or environ.get(ENV_PROJECT, "")
        self.location = location or environ.get(ENV_LOCATION, "") or DEFAULT_LOCATION
        self.model = model or environ.get(ENV_MODEL, "")
        self.system_prompt = system_prompt or environ.get(ENV_SYSTEM_PROMPT, "")
        self.retries = max(0, retries)
        self.backoff = backoff
        self._sleep = sleep
        self._environ = environ
        self._history: dict[str, list[dict[str, Any]]] = {}

        missing = [
            name
            for name, value in ((ENV_PROJECT, self.project), (ENV_MODEL, self.model))
            if not value
        ]
        if missing:
            raise VertexAIConfigError(
                "Vertex AI is not configured. Set these environment variables: "
                + ", ".join(missing)
                + f". Optional: {ENV_LOCATION} (default {DEFAULT_LOCATION}), "
                f"{ENV_SYSTEM_PROMPT}."
            )
        self._client = client if client is not None else self._build_client()

    def _build_client(self) -> Any:
        try:
            from google import genai
        except ImportError as exc:
            raise VertexAIConfigError(
                'The Vertex AI SDK is not installed. Install it with: pip install "oye[vertex]"'
            ) from exc
        if not self._environ.get(ENV_CREDENTIALS):
            self._check_application_default_credentials()
        return genai.Client(vertexai=True, project=self.project, location=self.location)

    @staticmethod
    def _check_application_default_credentials() -> None:
        try:
            import google.auth
            from google.auth.exceptions import DefaultCredentialsError
        except ImportError as exc:
            raise VertexAIConfigError(
                'The Google auth library is not installed. Install it with: pip install "oye[vertex]"'
            ) from exc
        try:
            google.auth.default()
        except DefaultCredentialsError as exc:
            raise VertexAIConfigError(
                "No Google credentials found. Either set "
                f"{ENV_CREDENTIALS} to a service account key file, or run "
                "`gcloud auth application-default login` to use "
                "Application Default Credentials."
            ) from exc

    def reply(self, text: str, session_id: str) -> AgentReply:
        """Send `text` in the session's conversation and return the model's answer."""
        history = self._history.setdefault(session_id, [])
        contents = [*history, {"role": "user", "parts": [{"text": text}]}]
        config: dict[str, Any] = {}
        if self.system_prompt:
            config["system_instruction"] = self.system_prompt
        attempt = 0
        while True:
            try:
                response = self._client.models.generate_content(
                    model=self.model, contents=contents, config=config or None
                )
                break
            except Exception as exc:
                name = type(exc).__name__
                code = getattr(exc, "code", None)
                if code in _TRANSIENT_CODES or name in _TRANSIENT_NAMES:
                    if attempt < self.retries:
                        attempt += 1
                        self._sleep(self.backoff * attempt)
                        continue
                    raise VertexAIError(
                        f"Vertex AI {name} after {attempt + 1} attempts: {exc}"
                    ) from exc
                if code in (401, 403) or name == "PermissionDenied":
                    raise VertexAIError(
                        f"Vertex AI permission denied ({name}); check the credentials "
                        f"and IAM roles: {exc}"
                    ) from exc
                raise VertexAIError(f"Vertex AI request failed ({name}): {exc}") from exc
        answer = getattr(response, "text", None)
        answer = answer if isinstance(answer, str) else ""
        history.append(contents[-1])
        history.append({"role": "model", "parts": [{"text": answer}]})
        return AgentReply(text=answer, fallback=False)
