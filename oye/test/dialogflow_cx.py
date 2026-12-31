"""Dialogflow CX implementation of the `Agent` interface.

`DialogflowCXAgent` is a reusable agent connector: it implements the same
`Agent` interface (``oye.test.agent``) as the offline fake agent, so any code
that accepts an `Agent` (the runner, the conversation simulator, your own
scripts) can talk to a real Dialogflow CX agent. From the CLI it is selected
with ``oye run --agent dialogflow`` (or ``oye test --agent dialogflow``).
Setup and pricing links: ``docs/dialogflow-cx.md``.

Requires the optional extra: ``pip install "oye[dialogflow]"``.

Configuration is read from the environment:

- ``GOOGLE_CLOUD_PROJECT``: Google Cloud project id.
- ``DIALOGFLOW_CX_LOCATION``: agent location (for example ``global`` or ``europe-west1``).
- ``DIALOGFLOW_CX_AGENT_ID``: the Dialogflow CX agent id.
- ``DIALOGFLOW_CX_ENVIRONMENT`` (optional): environment id; without it the
  default (draft) environment is used.
- ``GOOGLE_APPLICATION_CREDENTIALS`` (optional): path to a service account key
  file. If unset, Application Default Credentials are used
  (``gcloud auth application-default login``).
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Mapping
from typing import Any

from oye.test.agent import AgentReply

ENV_PROJECT = "GOOGLE_CLOUD_PROJECT"
ENV_LOCATION = "DIALOGFLOW_CX_LOCATION"
ENV_AGENT_ID = "DIALOGFLOW_CX_AGENT_ID"
ENV_ENVIRONMENT = "DIALOGFLOW_CX_ENVIRONMENT"
ENV_CREDENTIALS = "GOOGLE_APPLICATION_CREDENTIALS"

_FALLBACK_MATCH_TYPES = {"NO_MATCH", "NO_INPUT"}


class DialogflowCXConfigError(RuntimeError):
    """Raised when the Dialogflow CX configuration or SDK is missing."""


class DialogflowCXError(RuntimeError):
    """Raised when a Dialogflow CX API call fails."""


# Matched by class name so the module never imports `google` at import time.
_TRANSIENT_ERRORS = {"ServiceUnavailable", "DeadlineExceeded", "ResourceExhausted"}
_PERMANENT_ERRORS = {
    "NotFound": "agent or session not found; check project, location and agent id",
    "PermissionDenied": "permission denied; check the credentials and IAM roles",
}


class DialogflowCXAgent:
    """Agent backed by a Dialogflow CX agent.

    Pass `client` (anything with `session_path` and `detect_intent`) to skip
    the SDK and the credentials, which is what the tests do.
    """

    def __init__(
        self,
        project: str | None = None,
        location: str | None = None,
        agent_id: str | None = None,
        language_code: str = "es",
        client: Any | None = None,
        env: Mapping[str, str] | None = None,
        retries: int = 2,
        sleep: Callable[[float], None] = time.sleep,
        backoff: float = 1.0,
        environment: str | None = None,
    ) -> None:
        self.retries = max(0, retries)
        self._sleep = sleep
        self.backoff = backoff
        environ = os.environ if env is None else env
        self.project = project or environ.get(ENV_PROJECT, "")
        self.location = location or environ.get(ENV_LOCATION, "")
        self.agent_id = agent_id or environ.get(ENV_AGENT_ID, "")
        self.language_code = language_code
        self.environment = environment or environ.get(ENV_ENVIRONMENT, "")

        missing = [
            name
            for name, value in (
                (ENV_PROJECT, self.project),
                (ENV_LOCATION, self.location),
                (ENV_AGENT_ID, self.agent_id),
            )
            if not value
        ]
        if missing:
            raise DialogflowCXConfigError(
                "Dialogflow CX is not configured. Set these environment variables: "
                + ", ".join(missing)
                + "."
            )
        self._environ = environ

        self._client = client if client is not None else self._build_client()

    def _build_client(self) -> Any:
        try:
            from google.cloud import dialogflowcx_v3
        except ImportError as exc:
            raise DialogflowCXConfigError(
                "The Dialogflow CX SDK is not installed. "
                'Install it with: pip install "oye[dialogflow]"'
            ) from exc
        options: dict[str, str] = {}
        if self.location != "global":
            options["api_endpoint"] = f"{self.location}-dialogflow.googleapis.com"
        kwargs: dict[str, Any] = {"client_options": options}
        if not self._environ.get(ENV_CREDENTIALS):
            kwargs["credentials"] = self._application_default_credentials()
        return dialogflowcx_v3.SessionsClient(**kwargs)

    @staticmethod
    def _application_default_credentials() -> Any:
        try:
            import google.auth
            from google.auth.exceptions import DefaultCredentialsError
        except ImportError as exc:
            raise DialogflowCXConfigError(
                "The Google auth library is not installed. "
                'Install it with: pip install "oye[dialogflow]"'
            ) from exc
        try:
            credentials, _ = google.auth.default()
        except DefaultCredentialsError as exc:
            raise DialogflowCXConfigError(
                "No Google credentials found. Either set "
                f"{ENV_CREDENTIALS} to a service account key file, or run "
                "`gcloud auth application-default login` to use "
                "Application Default Credentials."
            ) from exc
        return credentials

    def reply(self, text: str, session_id: str) -> AgentReply:
        """Send `text` to Dialogflow CX and map the answer to an `AgentReply`."""
        session = self._client.session_path(
            self.project, self.location, self.agent_id, session_id
        )
        if self.environment:
            # Insert the environment: .../agents/<a>/environments/<env>/sessions/<id>
            prefix, sep, tail = session.rpartition("/sessions/")
            if sep:
                session = f"{prefix}/environments/{self.environment}/sessions/{tail}"
        request = {
            "session": session,
            "query_input": {
                "text": {"text": text},
                "language_code": self.language_code,
            },
        }
        attempt = 0
        while True:
            try:
                response = self._client.detect_intent(request=request)
                break
            except Exception as exc:
                name = _error_name(exc)
                if name in _TRANSIENT_ERRORS:
                    if attempt < self.retries:
                        attempt += 1
                        self._sleep(self.backoff * attempt)
                        continue
                    raise DialogflowCXError(
                        f"Dialogflow CX {name} after {attempt + 1} attempts: {exc}"
                    ) from exc
                if name in _PERMANENT_ERRORS:
                    raise DialogflowCXError(
                        f"Dialogflow CX {_PERMANENT_ERRORS[name]} ({name}): {exc}"
                    ) from exc
                raise DialogflowCXError(
                    f"Dialogflow CX request failed ({name}): {exc}"
                ) from exc
        return _to_reply(response.query_result)


def _error_name(exc: BaseException) -> str:
    return type(exc).__name__


def _to_reply(result: Any) -> AgentReply:
    texts: list[str] = []
    for message in getattr(result, "response_messages", None) or []:
        msg_text = getattr(message, "text", None)
        if msg_text is not None:
            texts.extend(str(t) for t in (getattr(msg_text, "text", None) or []))

    match = getattr(result, "match", None)
    match_type = getattr(match, "match_type", None)
    type_name = getattr(match_type, "name", None) or str(match_type or "")
    fallback = match is None or type_name.upper() in _FALLBACK_MATCH_TYPES

    intent = getattr(getattr(match, "intent", None), "display_name", None) or None
    confidence = float(getattr(match, "confidence", 0.0) or 0.0)
    if fallback:
        intent = None
    return AgentReply(
        text=" ".join(texts),
        intent=intent,
        confidence=confidence,
        fallback=fallback,
    )
