"""OpenAI provider (chat completions; set OPENAI_BASE_URL for EU data residency)."""

from __future__ import annotations

from core.config import get_settings

from .openai_compat import chat_complete

# Reasoning tokens count toward max_completion_tokens; at 8,000 a long script can come back empty.
_MIN_MAX_TOKENS = 32000


class OpenAIProvider:
    name = "openai"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not set.")
        self._key = settings.openai_api_key
        self._model = settings.openai_model
        self._url = settings.openai_base_url.rstrip("/") + "/chat/completions"
        self._max_tokens = max(settings.llm_max_tokens, _MIN_MAX_TOKENS)

    def complete(self, system: str, user: str) -> str:
        # Current OpenAI models take max_completion_tokens and reject max_tokens.
        return chat_complete(
            self._url,
            self._key,
            self._model,
            system,
            user,
            self._max_tokens,
            timeout=600.0,
            token_param="max_completion_tokens",
        )
