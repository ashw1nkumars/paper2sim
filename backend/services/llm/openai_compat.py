"""Shared client for OpenAI-compatible chat-completions APIs (Groq, Cerebras, OpenAI, ...).

Keeps provider files tiny: they just supply a base URL, key, and model. Backs off
and retries on 429, 5xx and network timeouts, and surfaces the response body in
errors (the useful rate-limit / validation detail lives there, not in the status line).
"""

from __future__ import annotations

import time

import httpx

_MAX_RETRIES = 4
_RETRY_STATUS = {429, 500, 502, 503, 504}


def chat_complete(
    base_url: str,
    api_key: str,
    model: str,
    system: str,
    user: str,
    max_tokens: int,
    timeout: float = 120.0,
    token_param: str = "max_tokens",
) -> str:
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        token_param: max_tokens,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }

    resp: httpx.Response | None = None
    for attempt in range(_MAX_RETRIES):
        last = attempt == _MAX_RETRIES - 1
        try:
            resp = httpx.post(base_url, headers=headers, json=payload, timeout=timeout)
        except (httpx.TimeoutException, httpx.TransportError):
            if last:
                raise
            time.sleep(5.0 * (attempt + 1))
            continue
        if resp.status_code in _RETRY_STATUS and not last:
            retry_after = resp.headers.get("retry-after", "")
            if retry_after.replace(".", "", 1).isdigit():
                delay = float(retry_after)
            else:
                delay = 5.0 * (attempt + 1)
            time.sleep(min(delay, 20.0))
            continue
        break

    assert resp is not None
    try:
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(f"{model} API error {resp.status_code}: {resp.text[:600]}") from exc
    return resp.json()["choices"][0]["message"]["content"]
