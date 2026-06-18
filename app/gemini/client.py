"""Thin wrapper around the google-genai SDK with retry/backoff and JSON mode."""

from __future__ import annotations

import json
import time
from typing import Any

from google import genai
from google.genai import types

from app.config import FALLBACK_MODELS

# Transient errors worth retrying (rate limits / server hiccups).
_RETRY_STATUS = ("429", "500", "502", "503", "504")
_MAX_RETRIES = 4


class GeminiError(RuntimeError):
    """Raised when a Gemini call fails after exhausting retries."""


class GeminiClient:
    def __init__(self, api_key: str, model: str):
        if not api_key:
            raise GeminiError("A Gemini API key is required.")
        self._client = genai.Client(api_key=api_key)
        self.model = model

    # --- core call with retry ------------------------------------------------
    def _generate(self, contents: str, config: types.GenerateContentConfig) -> str:
        last_exc: Exception | None = None
        for attempt in range(_MAX_RETRIES):
            try:
                resp = self._client.models.generate_content(
                    model=self.model, contents=contents, config=config
                )
                return resp.text or ""
            except Exception as exc:  # noqa: BLE001 - SDK raises varied types
                last_exc = exc
                message = str(exc)
                if not any(code in message for code in _RETRY_STATUS):
                    break
                time.sleep(2 ** attempt)  # 1, 2, 4, 8s
        raise GeminiError(f"Gemini request failed: {last_exc}") from last_exc

    def generate_text(
        self, prompt: str, system_instruction: str | None = None, temperature: float = 0.7
    ) -> str:
        config = types.GenerateContentConfig(
            system_instruction=system_instruction, temperature=temperature
        )
        return self._generate(prompt, config).strip()

    def generate_json(
        self,
        prompt: str,
        schema: dict[str, Any] | None = None,
        system_instruction: str | None = None,
        temperature: float = 0.4,
    ) -> Any:
        """Call the model in JSON mode and parse the result."""
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
            response_mime_type="application/json",
            response_schema=schema,
        )
        raw = self._generate(prompt, config)
        return _parse_json(raw)


def _parse_json(raw: str) -> Any:
    raw = raw.strip()
    if raw.startswith("```"):
        # Strip a ```json ... ``` fence if the model added one.
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise GeminiError(f"Could not parse JSON from model output: {exc}\n---\n{raw[:500]}")


def list_models(api_key: str) -> list[str]:
    """Return generateContent-capable Gemini model ids, newest-ish first.

    Falls back to a static list if the API call fails (e.g. offline).
    """
    try:
        client = genai.Client(api_key=api_key)
        names: list[str] = []
        for model in client.models.list():
            name = (model.name or "").removeprefix("models/")
            actions = getattr(model, "supported_actions", None) or []
            if "gemini" in name and (not actions or "generateContent" in actions):
                names.append(name)
        # Prefer stable, higher-tier models near the top.
        names.sort(key=lambda n: ("flash-lite" in n, "flash" not in n, n), reverse=False)
        return names or FALLBACK_MODELS
    except Exception:  # noqa: BLE001
        return FALLBACK_MODELS
