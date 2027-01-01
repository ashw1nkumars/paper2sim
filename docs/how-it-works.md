# How it works

## What it does

Papers make claims. paper2sim tries to **empirically back one up** by building the experiment the paper describes and actually running it. Give it a source, and it will:

1. **Ingest** the paper (arXiv id/URL, uploaded PDF, or pasted text).
2. **Analyze** it with an LLM to extract the single most important *testable* claim, a plan for testing it, and a **frozen spec** of numeric checks with their tolerances. The spec is linted and hashed before any simulation exists, and the same step drafts a **method figure**.
3. **Generate** a self-contained Python simulation that records what it measures through a small `p2s` helper library.
4. **Execute** the code in a resource-limited sandbox that produces figures / animations and a `checks.json` of measurements - repairing and retrying if the code crashes or leaves a check unmeasured.
5. **Summarize** the outcome in plain language. The **backend judges the verdict** from the frozen spec and the measurements, a **reproduction report** puts the paper's numbers next to the measured ones, and any 3D **solids** in the scene are meshed on the worker.

The script never grades itself. It only claims a verdict; the verdict you see is computed by plain code in [`services/gate.py`](../backend/services/gate.py) (see [How a verdict is judged](verdict-gate.md#how-a-verdict-is-judged)). Each finished run also carries a [reproduction report](reproduction-report.md#reproduction-report) with a downloadable `REPRODUCTION.md`, a [method figure](method-figure.md#method-figure) drawn as an editable SVG, and, when the simulation describes apparatus, [solid bodies](3d-and-solids.md#solid-bodies-v3dprinter) meshed by the author's own modelling engine.

It works across **mathematics, computer science, and physics**, and picks an approach that fits the field: Monte Carlo / convergence studies and `sympy` for math, algorithm implementations with measured complexity for CS, and numerical integration of equations of motion (`scipy.integrate`), dynamical / statistical / quantum systems, and conservation-law checks for physics.

Here is an animation the pipeline generated and ran, entirely on its own - a Monte Carlo estimate of π converging at the theoretical O(1/√N) rate:

![Monte Carlo convergence to pi](sample_convergence.gif)

> **No API key? It still works.** With no key configured, paper2sim falls back to a deterministic **mock provider** that runs the full pipeline on a classic example (Monte Carlo π + the law of large numbers), so `docker compose up` gives you a real, rendered result out of the box. This is also what powers the CI tests.

## The pipeline

The heavy lifting runs in a single Celery task, [`run_pipeline`](../backend/services/pipeline.py), off the request path. Each stage writes its result back to the Redis job record so the UI can follow along live.

| # | Stage | Status | What happens | Code |
|---|-------|--------|--------------|------|
| 1 | **Ingest** | `ingesting` | Turn the submission into plain text. PDFs are parsed with `pypdf`; arXiv ids/URLs are resolved to *title + abstract* via the arXiv API (cached in Redis); pasted text is used as-is. Output is trimmed to 24k chars. | [`services/ingest/`](../backend/services/ingest) |
| 2 | **Analyze** | `analyzing` | The LLM returns JSON: `claim`, `why_it_matters`, `simulation_plan`, plus the spec: `checks`, a `control_hint`, `reported_numbers` and `open_choices`. Parsed defensively (first JSON object wins; falls back to raw text as the claim). The spec is **linted** ([`services/spec.py`](../backend/services/spec.py)), re-asked **once** if the lint finds errors, then **frozen** with a sha256 hash. A second LLM call then drafts the [method figure](method-figure.md#method-figure); it never fails the job. | [`prompts.ANALYZE_SYSTEM`](../backend/services/llm/prompts.py), [`services/spec.py`](../backend/services/spec.py), [`services/figure/`](../backend/services/figure) |
| 3 | **Generate** | `generating` | The LLM writes one self-contained Python script constrained to an allowlisted scientific stack. It must record its measurements through [`p2s`](verdict-gate.md#how-a-verdict-is-judged). The code block is extracted from the response. | [`prompts.GENERATE_SYSTEM`](../backend/services/llm/prompts.py) |
| 4 | **Execute (+ repair)** | `executing` / `repairing` | The script runs in the [sandbox](security.md#the-sandbox-security-model). The loop repairs and retries - up to `MAX_REPAIR_ATTEMPTS` times - when the script exits non-zero (`stderr` goes back to the LLM), saves no figure, **or fails the gate preflight**: a spec quantity or reported number not measured, an open choice not decided, no control recorded, or `p2s.finish` never called. The preflight message names what is missing. Afterwards the worker meshes any [solids](3d-and-solids.md#solid-bodies-v3dprinter). | [`services/sandbox/executor.py`](../backend/services/sandbox/executor.py), [`gate.preflight`](../backend/services/gate.py), [`services/solids.py`](../backend/services/solids.py) |
| 5 | **Summarize** | `summarizing` | **Judge:** [`gate.judge`](../backend/services/gate.py) computes the verdict from the frozen spec and `checks.json`, and the job keeps the script's own claim beside it. **Reproduction:** [`reproduction.build`](../backend/services/reproduction.py) fills the paper-vs-measured report. The LLM then writes a plain-language conclusion of the judged result. | [`prompts.SUMMARIZE_SYSTEM`](../backend/services/llm/prompts.py), [`services/gate.py`](../backend/services/gate.py), [`services/reproduction.py`](../backend/services/reproduction.py) |

The job ends as `completed` (script exited 0) or `failed`.

Generated scripts are still prompted to use only the standard library plus `numpy`, `scipy`, `sympy`, `mpmath`, `networkx`, `pandas`, `matplotlib`, `pillow`, `imageio`, to set matplotlib to the **Agg** backend, to **seed** all randomness, and to save every figure to the working directory as `figure_1.png`, `figure_2.png`, ... (animations as `figure_N.gif`). What changed is how a run reports and who decides.

## Job lifecycle & data model

A submission becomes a `JobRecord` ([`models/job.py`](../backend/models/job.py)) stored as JSON in Redis. Statuses progress:

```text
queued → ingesting → analyzing → generating → executing ⇄ repairing → summarizing → completed
                                                                                    ↘ failed
```

`JobRecord` fields:

| Field | Type | Description |
|-------|------|-------------|
| `id` | str | 12-char job id. |
| `status` | enum | One of the statuses above. |
| `source_kind` / `source_ref` | str | `pdf`\|`arxiv`\|`text` and the filename / arXiv id. |
| `title` | str | Display title. |
| `created_at` / `updated_at` | ISO str | Timestamps. |
| `llm_provider` | str | The provider's name, e.g. `anthropic`, `google` or `mock`. |
| `paper_excerpt` | str | First 4k chars of the ingested text. |
| `analysis` | obj | `{ claim, why_it_matters, simulation_plan, checks[], control_hint, reported_numbers[], open_choices[] }`. Frozen once `spec_hash` is set. |
| `spec_hash` / `spec_frozen_at` / `spec_issues` | str / ISO str / list | sha256 of the frozen analysis, when it was frozen, and the lint's errors and warnings. |
| `code` | str | The generated Python. |
| `execution` | obj | `{ returncode, stdout, stderr, duration_seconds, artifacts[], scene, result_json, checks, attempt, timed_out }`. `checks` is the parsed `checks.json`; `scene` points at `scene.resolved.json` when the scene has solids. |
| `verdict` | str | The **judged** verdict: `supported` \| `refuted` \| `inconclusive` \| `error`. |
| `verdict_claimed` | str | What the script itself said in `p2s.finish`. Never used for the verdict. |
| `judgement` | obj | `{ verdict, reasons[], rows[], controls[] }`: one row per check with its status, plus the controls. |
| `reproduction` | obj | `{ headline, rows[], choices[], extra_decisions[], deviations[] }`. |
| `figure_spec` / `figure` / `figure_issues` | obj / str / list | The method figure spec, the path of `method.svg` (null if it failed the gate), and the gate's messages. |
| `summary` | str | Plain-language conclusion. |
| `error` | str \| null | Set if the pipeline threw. |
