# LLM providers

Everything the pipeline needs from an LLM is one method:

```python
class LLMProvider(Protocol):
    name: str
    def complete(self, system: str, user: str) -> str: ...
```

[`get_provider()`](../backend/services/llm/base.py) selects the implementation based on `LLM_PROVIDER`:

- `auto` (default) → first configured of **Anthropic** → **Groq** → **Cerebras** → **Google** → **OpenRouter** → **OpenAI**, else the **mock**;
- `anthropic` → [`AnthropicProvider`](../backend/services/llm/anthropic.py) (official `anthropic` SDK, `ANTHROPIC_MODEL`, `ANTHROPIC_EFFORT`; at least 16,000 output tokens, since current Claude models always think and thinking counts toward the limit);
- `groq` → [`GroqProvider`](../backend/services/llm/groq.py) (fast open models, `GROQ_MODEL`);
- `cerebras` → [`CerebrasProvider`](../backend/services/llm/cerebras.py) (fast open models, `CEREBRAS_MODEL`);
- `google` → [`GoogleProvider`](../backend/services/llm/google.py) (Gemini via its OpenAI-compatible endpoint, `GOOGLE_MODEL`);
- `openrouter` → [`OpenRouterProvider`](../backend/services/llm/openrouter.py) (many models via one API, `OPENROUTER_MODEL`);
- `openai` → [`OpenAIProvider`](../backend/services/llm/openai.py) (`OPENAI_MODEL`, at least 32,000 completion tokens since reasoning counts toward them; set `OPENAI_BASE_URL` to `https://eu.api.openai.com/v1` for a project with EU data residency);
- `mock` → [`MockProvider`](../backend/services/llm/mock.py).

Groq, Cerebras, Google, OpenRouter and OpenAI all share one tiny [OpenAI-compatible client](../backend/services/llm/openai_compat.py) (base URL + key + model; it retries up to 4 attempts on 429, 5xx and network timeouts, honouring `Retry-After`), so adding another such provider is a few lines.

The **mock** provider keys off a `TASK:` line embedded at the top of each system prompt and returns a fixed, mutually-consistent set of responses (analysis with its frozen spec, a method figure spec, a guaranteed-to-run simulation that records through `p2s`, and a summary) built around Monte Carlo π. Real models ignore that line. This makes the app runnable offline and makes the pipeline tests fully deterministic.

Adding a provider is a ~20-line file - see [Extending paper2sim](development.md#extending-paper2sim).
