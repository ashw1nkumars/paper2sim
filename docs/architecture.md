# Architecture

```mermaid
flowchart LR
    U[React SPA<br/>Vite + TS] -->|POST /api/papers| A[FastAPI<br/>rate-limited]
    A -->|enqueue task| Q[(Redis)]
    A -.->|poll GET /api/jobs/:id| U
    Q -->|deliver task| W[Celery worker]
    subgraph Pipeline [run_pipeline]
      W --> I[Ingest<br/>PDF / arXiv / text]
      I --> AN[Analyze claim + spec<br/>LLM, lint, freeze]
      AN --> FG[Method figure<br/>LLM spec, SVG renderer, gate]
      AN --> G[Generate Python<br/>LLM, uses p2s]
      G --> S[Sandbox exec<br/>rlimits + timeout]
      S -->|non-zero exit or preflight fails| R[Repair<br/>LLM]
      R --> S
      S --> SO[Solids<br/>v3d meshing]
      SO --> J[Judge + reproduction<br/>plain code]
      J --> SU[Summarize<br/>LLM]
    end
    W -->|write job state| Q
    S -->|figures / GIFs / checks.json| V[(Artifacts volume)]
    SO -->|GLB + scene.resolved.json| V
    FG -->|method.svg| V
    V -->|GET /api/artifacts| U
```

**Services** (see [`docker-compose.yml`](../docker-compose.yml)):

| Service | Image / build | Role |
|---------|---------------|------|
| `redis` | `redis:7-alpine` | Broker, result backend, job store, cache, rate limiter. |
| `backend` | `./backend` | FastAPI (uvicorn). Accepts submissions, enqueues work, serves job state + artifacts. |
| `worker` | `./backend` (same image, `celery` command) | Runs the pipeline and executes generated code. |
| `frontend` | `./frontend` | React build served by nginx, which reverse-proxies `/api` to the backend. |

The backend and worker **share one image and a `/data` volume** (uploads + artifacts), so the API can serve exactly what the worker produced. Keeping the pipeline in a worker means long LLM + simulation work never blocks the API.

**Why this split**

- **FastAPI** stays thin and fast - it never runs an LLM call or a simulation inline.
- **Celery + Redis** decouple submission from processing and give retries, time limits, and horizontal scaling (`--concurrency`, more worker replicas) for free.
- **The sandbox** is isolated to the worker, so untrusted generated code never touches the API process.

## How Redis is used

Redis is the backbone; it plays **four** roles ([`store.py`](../backend/store.py), [`worker.py`](../backend/worker.py)):

| Role | Keys | Notes |
|------|------|-------|
| **Celery broker + result backend** | Celery-managed | Task delivery and results. |
| **Job store** (source of truth) | `paper2sim:job:{id}`, `paper2sim:jobs` (sorted set by created-at) | The API and worker are separate processes; Redis keeps job state in sync. |
| **Cache** | `paper2sim:cache:arxiv:{id}` | arXiv fetches are cached for 24h. |
| **Rate limiter** | `paper2sim:rl:{key}` | Fixed-window counters (see below). |

## Rate limiting

`POST /api/papers` is the expensive endpoint (it triggers LLM calls + code execution), so it is rate-limited per client IP via a Redis **fixed-window counter** ([`check_rate_limit`](../backend/store.py)): the first request in a window `INCR`s the key and sets its TTL, so the counter self-expires. Exceeding the limit returns **HTTP 429** with a `Retry-After` header. Defaults: **20 submissions / hour** (`RATE_LIMIT_SUBMIT`, `RATE_LIMIT_WINDOW_SECONDS`).

Behind nginx, uvicorn runs with `--proxy-headers --forwarded-allow-ips=*` so the real client IP (from `X-Forwarded-For`) is used for the limit.
