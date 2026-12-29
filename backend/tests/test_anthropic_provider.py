"""The Anthropic provider on current models: thinking blocks, effort, refusals."""

from types import SimpleNamespace

import anthropic
import pytest

from core.config import get_settings


class _FakeMessages:
    def __init__(self, message):
        self.message, self.kwargs = message, None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return self.message


def _provider(monkeypatch, message, **env):
    from services.llm.anthropic import AnthropicProvider

    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    monkeypatch.delenv("ANTHROPIC_EFFORT", raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    fake = _FakeMessages(message)
    monkeypatch.setattr(anthropic, "Anthropic", lambda **kw: SimpleNamespace(messages=fake))
    get_settings.cache_clear()
    try:
        return AnthropicProvider(), fake
    finally:
        get_settings.cache_clear()


def _msg(*blocks, stop="end_turn"):
    return SimpleNamespace(content=list(blocks), stop_reason=stop)


THINKING = SimpleNamespace(type="thinking", thinking="")
TEXT = SimpleNamespace(type="text", text="```python\nprint(1)\n```")


def test_skips_thinking_blocks_and_sends_effort_and_room(monkeypatch):
    provider, fake = _provider(monkeypatch, _msg(THINKING, TEXT))
    assert provider.complete("s", "u") == TEXT.text
    assert fake.kwargs["model"] == "claude-opus-5-5"
    assert fake.kwargs["max_tokens"] >= 16000
    assert fake.kwargs["extra_body"] == {"output_config": {"effort": "high"}}


def test_empty_effort_is_left_out(monkeypatch):
    provider, fake = _provider(monkeypatch, _msg(TEXT), ANTHROPIC_EFFORT="")
    provider.complete("s", "u")
    assert fake.kwargs["extra_body"] is None


def test_refusal_raises(monkeypatch):
    provider, _ = _provider(monkeypatch, _msg(stop="refusal"))
    with pytest.raises(RuntimeError, match="declined"):
        provider.complete("s", "u")
