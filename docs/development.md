# Development

## Testing

The suite ([`backend/tests`](../backend/tests)) runs against the deterministic **mock** provider, so it needs no API key and no live Redis (Redis calls are monkeypatched):

- **`test_pipeline`** - runs `run_pipeline` end-to-end and asserts the job completes, produces a `.gif` artifact, freezes the spec, is judged `supported`, builds the reproduction report, and repairs a script that omits a check. It also asserts the gate overrides a script that claims too much. This genuinely executes the sandbox.
- **`test_spec`**, **`test_gate`** - the spec lint (non-discriminating checks, untraced quotes, the freeze hash) and every gate status, the control rules and the verdict table.
- **`test_p2s`** - the instrument library: `measure`, `control`, `decide`, `deviation`, `finish`, `mc_mean`, `fit_power_law`, `exact`.
- **`test_reproduction`** - the report statuses, default tolerances, decisions, deviations and the Markdown.
- **`test_figure`** - the figure renderer (layout, wrapping, escaping), the hard gate, and the pipeline's figure step.
- **`test_solids`** - solid meshing with v3d (see below), plus the case where the binary is missing.
- **`test_openai_compat`** - the shared LLM client retries 429, 5xx and timeouts.
- **`test_sandbox`**, **`test_api`**, **`test_ingest`**, **`test_extract`** - the sandbox limits, the HTTP routes, ingestion and parsing.

```bash
cd backend && source .venv/bin/activate
ruff check . && pytest        # or: make test  (runs inside the image)
```

Tests that need the v3d binary carry the `v3d` marker and are **skipped when it is absent**. Point `V3D_BIN` at a built binary to run them:

```bash
V3D_BIN=/path/to/v3d pytest -m v3d
```

On the author's machine, with no `V3D_BIN` the full suite ran `124 passed, 5 skipped`, and `pytest -m v3d` with `V3D_BIN` set ran `6 passed`. `ruff check .` is clean.

## Continuous integration

[`.github/workflows/ci.yml`](../.github/workflows/ci.yml) runs on every push/PR:

- **backend** - `pip install`, `ruff check`, `pytest` (with `LLM_PROVIDER=mock`);
- **solids** - builds the `v3d` CLI with `cargo install` at the pinned v3dprinter revision (cached by that revision), then runs `ruff check` and `pytest -m v3d` with `V3D_BIN` set, so the meshing tests actually run;
- **frontend** - `npm ci`, `npm run build` (type-checks with strict TS).

## Project layout

```text
paper2sim/
├── backend/
│   ├── main.py               # thin FastAPI app: mounts routers + artifacts
│   ├── worker.py             # Celery app (Redis broker + backend)
│   ├── store.py              # Redis: jobs, index, cache, rate-limit counters
│   ├── api/                  # HTTP layer, classified per purpose
│   │   ├── health.py · papers.py · jobs.py    # routers
│   │   └── deps.py           # shared dependencies (rate_limit)
│   ├── core/config.py        # pydantic-settings
│   ├── models/job.py         # JobRecord, Analysis, ExecutionResult, JobStatus
│   ├── helpers/parsing.py    # pure helpers: extract_code, parse_analysis, parse_figure, claimed_verdict
│   ├── sandbox_lib/p2s/      # the instrument library generated scripts import
│   ├── services/             # domain logic
│   │   ├── pipeline.py       # the ingest→…→summarize Celery task
│   │   ├── spec.py           # lint + sha256 freeze of the analysis spec
│   │   ├── gate.py           # preflight + judge: the verdict, from spec and measurements
│   │   ├── reproduction.py   # paper-vs-measured report + REPRODUCTION.md
│   │   ├── figure/           # render.py (deterministic SVG) · gate.py (hard checks)
│   │   ├── solids.py         # mesh scene solids with the v3d CLI
│   │   ├── ingest/           # pdf.py · arxiv.py · __init__ (dispatch)
│   │   ├── llm/              # base · anthropic · groq · cerebras · google · openrouter · openai · mock · prompts
│   │   └── sandbox/executor.py  # resource-limited code runner
│   ├── tests/                # api · pipeline · sandbox · ingest · extract · spec · gate · p2s · reproduction · figure · solids · openai_compat
│   └── Dockerfile · requirements*.txt · pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── App.tsx · main.tsx
│   │   ├── lib/              # api client · pipeline stage logic · source detection
│   │   ├── components/       # SubmitForm · PaperSheet · Pipeline · Stamp · Lab · JobList · Scene3D
│   │   └── styles/           # tokens.css · app.css
│   ├── e2e/                  # Playwright fixtures + screenshot script (API stubbed) + make_mock_run.py
│   └── Dockerfile · nginx.conf · vite.config.ts · package.json
├── docs/                     # UI screenshots (img/, img/v2/) + generated run artifacts
├── docker-compose.yml · Makefile · .env.example
└── .github/workflows/ci.yml
```

## Extending paper2sim

**Add an LLM provider:** create `services/llm/openai.py` implementing `complete(system, user) -> str` and a `name`, then wire it into [`get_provider()`](../backend/services/llm/base.py).

**Change what "proof" means:** the rules live in code, not in the prompts. Edit the status and verdict rules in [`services/gate.py`](../backend/services/gate.py) (and their tests in `test_gate.py`), or the lint in [`services/spec.py`](../backend/services/spec.py). To give scripts a new instrument, add it to [`sandbox_lib/p2s`](../backend/sandbox_lib/p2s), document it in the generate prompt in [`services/llm/prompts.py`](../backend/services/llm/prompts.py), and cover it in `test_p2s.py`. What the executor depends on is the figures plus `checks.json`.

**New figure kinds or styles:** the method figure's box styles are the `_STYLE` table in [`services/figure/render.py`](../backend/services/figure/render.py); a new `kind` also needs adding to the `FigureKind` type in [`models/job.py`](../backend/models/job.py) and the frontend.

**More solid primitives:** these are whatever v3d supports. Extend the language notes in the generate prompt; the meshing in [`services/solids.py`](../backend/services/solids.py) does not care which primitives the source uses.

**Full-text papers:** extend [`services/ingest/arxiv.py`](../backend/services/ingest/arxiv.py) to fetch and parse the PDF instead of just the abstract.

**More libraries in the sandbox:** add them to [`requirements.txt`](../backend/requirements.txt) and to the allowlist in the generate prompt.

## Roadmap

- Stream progress with SSE/WebSockets instead of polling.
- Full-PDF parsing (equations, figures) beyond the abstract.
- Container-per-job sandboxing + network egress controls.
- A public gallery of interesting paper → simulation runs.
