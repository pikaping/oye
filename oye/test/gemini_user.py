"""Gemini-backed `UserSimulator` for multi-turn conversations.

Requires the optional extra: ``pip install "oye[gemini]"``.

Configuration is read from the environment: ``GEMINI_API_KEY`` or, as a
fallback, ``GOOGLE_API_KEY``.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Any

from oye.generate.gemini import (
    DEFAULT_MODEL,
    ENV_API_KEY,
    ENV_API_KEY_FALLBACK,
    GeminiConfigError,
)
from oye.test.simulate import Turn

END_TOKEN = "FIN"


def build_prompt(goal: str, history: list[Turn]) -> str:
    """Build the prompt asking Gemini for the next user message."""
    if history:
        lines = [
            f"{'User' if t.speaker == 'user' else 'Agent'}: {t.text}" for t in history
        ]
        transcript = "\n".join(lines)
    else:
        transcript = "(the conversation has not started yet)"
    return (
        "You play a real person chatting with a customer-service agent. "
        f"Your goal: {goal}\n"
        "Write like real people do in Spanish: colloquial, with spelling "
        "mistakes (missing accents, swapped letters, no capitals, no opening "
        "question marks). Never sound like a textbook or a customer-service "
        "script, and do not include personal data.\n"
        "Conversation so far:\n"
        f"{transcript}\n"
        "Write only your next message, short, as that user. If your goal is "
        f"already achieved or you give up, answer exactly {END_TOKEN}."
    )


class GeminiUserSimulator:
    """User simulator backed by Gemini.

    Pass `client` (anything with ``models.generate_content(model=, contents=)``
    returning an object with a ``text`` attribute) to skip the SDK and the key.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str = DEFAULT_MODEL,
        client: Any | None = None,
        env: Mapping[str, str] | None = None,
    ) -> None:
        environ = os.environ if env is None else env
        self.model = model
        self.api_key = (
            api_key or environ.get(ENV_API_KEY) or environ.get(ENV_API_KEY_FALLBACK) or ""
        )
        if client is None and not self.api_key:
            raise GeminiConfigError(
                f"Gemini is not configured. Set {ENV_API_KEY} (or {ENV_API_KEY_FALLBACK}) "
                "to an API key from Google AI Studio."
            )
        self._client = client if client is not None else self._build_client()

    def _build_client(self) -> Any:
        try:
            from google import genai
        except ImportError as exc:
            raise GeminiConfigError(
                "The Gemini SDK is not installed. "
                'Install it with: pip install "oye[gemini]"'
            ) from exc
        return genai.Client(api_key=self.api_key)

    def next_utterance(self, goal: str, history: list[Turn]) -> str | None:
        """Return the next user phrase, or None on empty answer or ``FIN``."""
        response = self._client.models.generate_content(
            model=self.model, contents=build_prompt(goal, history)
        )
        text = (getattr(response, "text", None) or "").strip()
        if not text or text.strip(" .!\"'*").upper() == END_TOKEN:
            return None
        return text
