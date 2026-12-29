"""Anthropic Claude provider."""

from __future__ import annotations

from core.config import get_settings

# Current Claude models always think, and thinking counts toward max_tokens.
_MIN_MAX_TOKENS = 16000


class AnthropicProvider:
    name = "anthropic"

    def __init__(self) -> None:
        from anthropic import Anthropic  # imported lazily so the mock path needs no SDK

        settings = get_settings()
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set.")
        self._client = Anthropic(api_key=settings.anthropic_api_key)
        self._model = settings.anthropic_model
        self._max_tokens = max(settings.llm_max_tokens, _MIN_MAX_TOKENS)
        self._effort = settings.anthropic_effort.strip()

    def complete(self, system: str, user: str) -> str:
        # The pinned SDK predates output_config, so effort goes through extra_body.
        extra = {"output_config": {"effort": self._effort}} if self._effort else None
        message = self._client.messages.create(
            model=self._model,
            max_tokens=self._max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            extra_body=extra,
        )
        if message.stop_reason == "refusal":
            raise RuntimeError(f"{self._model} declined the request (stop_reason refusal)")
        # Thinking blocks come first on current models; only text blocks are the answer.
        return "".join(block.text for block in message.content if block.type == "text")
