# Configuration

All settings have working defaults ([`core/config.py`](../backend/core/config.py); see [`.env.example`](../.env.example)). Set via environment or a gitignored `.env`.

| Variable | Default | Purpose |
|----------|---------|---------|
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection (broker, backend, store, cache, limiter). |
| `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` | *(= `REDIS_URL`)* | Override broker/backend independently. |
| `LLM_PROVIDER` | `auto` | `auto` \| `anthropic` \| `groq` \| `cerebras` \| `google` \| `openrouter` \| `openai` \| `mock`. |
| `ANTHROPIC_API_KEY` | *(empty)* | Enables the Claude provider. |
| `ANTHROPIC_MODEL` | `claude-opus-5-5` | Claude model used for all stages. |
| `ANTHROPIC_EFFORT` | `high` | Effort level sent as `output_config.effort`; empty to leave it out (for models without effort). |
| `GROQ_API_KEY` | *(empty)* | Enables the Groq provider. |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Groq model used for all stages. |
| `CEREBRAS_API_KEY` | *(empty)* | Enables the Cerebras provider. |
| `CEREBRAS_MODEL` | `gpt-oss-120b` | Cerebras model used for all stages. |
| `GOOGLE_AI_STUDIO_API_KEY` | *(empty)* | Enables the Google Gemini provider. |
| `GOOGLE_MODEL` | `gemini-3.6-flash` | Gemini model used for all stages. |
| `OPENROUTER_API_KEY` | *(empty)* | Enables the OpenRouter provider. |
| `OPENROUTER_MODEL` | `deepseek/deepseek-chat` | OpenRouter model used for all stages. |
| `OPENAI_API_KEY` | *(empty)* | Enables the OpenAI provider. |
| `OPENAI_MODEL` | `gpt-6.3-astra` | OpenAI model used for all stages (sent with `max_completion_tokens`). |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Use `https://eu.api.openai.com/v1` for an EU data-residency project. |
| `LLM_MAX_TOKENS` | `8000` | Max output tokens per LLM call. |
| `MAX_REPAIR_ATTEMPTS` | `3` | Times a failing script is repaired + retried. |
| `SANDBOX_TIMEOUT_SECONDS` | `60` | CPU + wall-clock limit per script. |
| `SANDBOX_MAX_MEMORY_MB` | `2048` | Address-space cap for generated code (Linux). |
| `SANDBOX_MAX_OUTPUT_MB` | `50` | Max size of any file the script writes. |
| `SANDBOX_MAX_PROCS` | `256` | Process/thread cap for generated code. |
| `V3D_BIN` | `v3d` | Name or path of the `v3d` CLI the worker uses to mesh [solids](3d-and-solids.md#solid-bodies-v3dprinter). Absent means solids show an error and nothing else changes. |
| `UPLOADS_DIR` / `ARTIFACTS_DIR` | `/data/uploads`, `/data/artifacts` | Storage paths (shared volume). |
| `RATE_LIMIT_SUBMIT` | `20` | Submissions per window, per IP. |
| `RATE_LIMIT_WINDOW_SECONDS` | `3600` | Rate-limit window length. |
