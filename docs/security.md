# Security

## The sandbox (security model)

paper2sim **executes LLM-generated code**, so [`executor.py`](../backend/services/sandbox/executor.py) runs every script under layered constraints (defence in depth):

- a **fresh, isolated working directory** per run (`/data/artifacts/<job_id>/run_<n>/`);
- **`python -I`** (isolated mode) with a **stripped environment** - only `PATH`, `HOME` (→ the run dir), `MPLBACKEND=Agg`, `MPLCONFIGDIR`, and thread caps are passed;
- POSIX **rlimits** applied in a `preexec_fn` before exec:
  - `RLIMIT_CPU` - CPU-seconds cap;
  - `RLIMIT_AS` - address-space (memory) cap (Linux only; macOS is skipped because it over-reserves virtual memory for BLAS);
  - `RLIMIT_FSIZE` - max output file size;
  - `RLIMIT_NPROC` - process/thread cap;
- a **wall-clock timeout** (`SANDBOX_TIMEOUT_SECONDS + 5`) that kills the subprocess; the run is marked `timed_out`;
- `os.setsid()` so the child gets its own process group.

The script is started through a tiny launcher that puts [`sandbox_lib`](../backend/sandbox_lib) (the `p2s` package) on `sys.path`. Only image/animation files produced in the run dir are collected as artifacts, `checks.json` is read back into `execution.checks`, and stdout/stderr are truncated before storage. v3d never runs in the sandbox; see [Solid bodies](3d-and-solids.md#solid-bodies-v3dprinter).

> [!WARNING]
> **This still runs model-authored code with the worker's OS privileges.** That is an acceptable trade-off for a **locally-run personal project**, but not for a multi-tenant deployment. See [Production hardening](#production-hardening).

## Security & secrets

- **No secrets in the repo.** Only [`.env.example`](../.env.example) is tracked, with an **empty** `ANTHROPIC_API_KEY=`. The real `.env` is gitignored.
- The API key is read **only** from environment/settings ([`config.py`](../backend/core/config.py)). It is never logged, never written to a job record, and never returned by the API - responses expose only the provider *name* (e.g. `mock`).
- Uploads are capped at 20 MB; generated code cannot write files larger than `SANDBOX_MAX_OUTPUT_MB`.
- To add your key locally: `cp .env.example .env` and edit `.env` (or export `ANTHROPIC_API_KEY` in your shell / deployment secrets manager). **Never commit it.**

## Production hardening

This project is built to run locally. Before exposing it publicly or to untrusted users, add:

- **Stronger sandboxing** - a container/microVM per job (gVisor, Firecracker, or a disposable Docker container), seccomp profiles, a read-only root filesystem, and a non-root, unprivileged user.
- **Network egress controls** - block outbound network from the sandbox so generated code can't call out.
- **Object storage** for artifacts (S3/GCS) instead of a shared local volume.
- **Auth** on the API and per-user (not just per-IP) rate limits and quotas.
- **Observability** - structured logs, metrics, and tracing around the pipeline stages.
- **Progress streaming** - replace polling with SSE/WebSockets.
