"""Gemini implementation of the `VariantGenerator` interface.

Requires the optional extra: ``pip install "oye[gemini]"``.

Configuration is read from the environment: ``GEMINI_API_KEY`` or, as a
fallback, ``GOOGLE_API_KEY``.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from typing import Any

from corpus.loader import Entry

ENV_API_KEY = "GEMINI_API_KEY"
ENV_API_KEY_FALLBACK = "GOOGLE_API_KEY"
DEFAULT_MODEL = "gemini-2.0-flash"


class GeminiConfigError(RuntimeError):
    """Raised when the Gemini API key or SDK is missing."""


class GeminiResponseError(ValueError):
    """Raised when Gemini returns something that is not a usable JSON list."""


class GeminiVariantGenerator:
    """Variant generator backed by Gemini.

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

    def generate(self, entry: Entry, n: int) -> list[str]:
        """Return exactly ``n`` distinct variants, none equal to ``entry.text``."""
        if n < 0:
            raise ValueError("n must be non-negative")
        if n == 0:
            return []
        response = self._client.models.generate_content(
            model=self.model, contents=build_prompt(entry, n)
        )
        variants = parse_variants(getattr(response, "text", None))
        seen = {entry.text}
        out: list[str] = []
        for text in variants:
            if text not in seen:
                seen.add(text)
                out.append(text)
        if len(out) < n:
            raise GeminiResponseError(
                f"Gemini returned {len(out)} usable variants, expected {n}"
            )
        return out[:n]


def build_prompt(entry: Entry, n: int) -> str:
    """Build the prompt asking for ``n`` colloquial variants of ``entry``."""
    return (
        f"Write {n} different variants of the following Spanish phrase, as real "
        f"people write it in the region {entry.region}. Use colloquial Spanish "
        "of that region, with spelling mistakes (missing accents, swapped "
        "letters, no capitals, no opening question marks). Keep the same "
        f"intent: {entry.intent}. Do not write textbook-correct phrases and do "
        "not include personal data.\n"
        f"Phrase: {entry.text}\n"
        f"Answer only with a JSON list of {n} strings."
    )


def parse_variants(raw: str | None) -> list[str]:
    """Parse a model answer into a list of strings, defensively."""
    if not raw or not raw.strip():
        raise GeminiResponseError("Gemini returned an empty response")
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise GeminiResponseError(f"Gemini did not return valid JSON: {exc}") from exc
    if not isinstance(data, list) or not all(isinstance(x, str) for x in data):
        raise GeminiResponseError("Gemini response must be a JSON list of strings")
    return [x.strip() for x in data if x.strip()]
