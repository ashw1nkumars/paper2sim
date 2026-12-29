"""OpenAI provider (chat completions; set OPENAI_BASE_URL for EU data residency)."""

from __future__ import annotations

from core.config import get_settings

from .openai_compat import chat_complete


class OpenAIProvider:
    name = "openai"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not set.")
        self._key = settings.openai_api_key
        self._model = settings.openai_model
        self._url = settings.openai_base_url.rstrip("/") + "/chat/completions"
        self._max_tokens = settings.llm_max_tokens

    def complete(self, system: str, user: str) -> str:
        # Current OpenAI models take max_completion_tokens and reject max_tokens.
        return chat_complete(
            self._url,
            self._key,
            self._model,
            system,
            user,
            self._max_tokens,
            token_param="max_completion_tokens",
        )
