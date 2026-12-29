"""Retries in the shared OpenAI-compatible client."""

import httpx
import pytest

from services.llm import openai_compat


def _ok() -> httpx.Response:
    req = httpx.Request("POST", "https://x")
    return httpx.Response(200, json={"choices": [{"message": {"content": "hi"}}]}, request=req)


def _status(code: int) -> httpx.Response:
    return httpx.Response(code, text="busy", request=httpx.Request("POST", "https://x"))


def _call():
    return openai_compat.chat_complete("https://x", "k", "m", "s", "u", 10)


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr(openai_compat.time, "sleep", lambda s: None)


def _script(monkeypatch, outcomes):
    calls = []

    def post(*a, **kw):
        calls.append(1)
        out = outcomes.pop(0)
        if isinstance(out, Exception):
            raise out
        return out

    monkeypatch.setattr(openai_compat.httpx, "post", post)
    return calls


def test_retries_a_503_then_succeeds(monkeypatch):
    calls = _script(monkeypatch, [_status(503), _ok()])
    assert _call() == "hi" and len(calls) == 2


def test_retries_a_timeout_then_succeeds(monkeypatch):
    calls = _script(monkeypatch, [httpx.ReadTimeout("slow"), _ok()])
    assert _call() == "hi" and len(calls) == 2


def test_gives_up_after_the_last_attempt(monkeypatch):
    calls = _script(monkeypatch, [_status(503)] * openai_compat._MAX_RETRIES)
    with pytest.raises(RuntimeError, match="503"):
        _call()
    assert len(calls) == openai_compat._MAX_RETRIES


def test_does_not_retry_a_400(monkeypatch):
    calls = _script(monkeypatch, [_status(400)])
    with pytest.raises(RuntimeError, match="400"):
        _call()
    assert len(calls) == 1


def _capture(monkeypatch):
    sent = {}

    def post(url, headers=None, json=None, timeout=None):
        sent.update(url=url, json=json)
        return _ok()

    monkeypatch.setattr(openai_compat.httpx, "post", post)
    return sent


def test_token_field_defaults_to_max_tokens(monkeypatch):
    sent = _capture(monkeypatch)
    _call()
    assert sent["json"]["max_tokens"] == 10 and "max_completion_tokens" not in sent["json"]


def test_openai_provider_uses_max_completion_tokens_and_base_url(monkeypatch):
    from core.config import get_settings
    from services.llm.openai import OpenAIProvider

    monkeypatch.setenv("OPENAI_API_KEY", "k")
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.setenv("OPENAI_BASE_URL", "https://eu.api.openai.com/v1/")
    get_settings.cache_clear()
    try:
        sent = _capture(monkeypatch)
        assert OpenAIProvider().complete("s", "u") == "hi"
    finally:
        get_settings.cache_clear()
    assert sent["url"] == "https://eu.api.openai.com/v1/chat/completions"
    assert "max_completion_tokens" in sent["json"] and "max_tokens" not in sent["json"]
    assert sent["json"]["model"] == "gpt-6.3-astra"
