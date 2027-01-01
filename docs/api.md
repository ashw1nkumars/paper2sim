# API reference

Base URL: `http://localhost:8000` (or same-origin `/api` behind the frontend proxy).

## `POST /api/papers`
Submit a paper. `multipart/form-data` or form-encoded. Provide **one** of:

| Field | Description |
|-------|-------------|
| `file` | A PDF upload (≤ 20 MB). |
| `arxiv` | An arXiv id or URL (e.g. `1706.03762`). |
| `text` | Pasted abstract / claim. |
| `title` | *(optional)* display title. |

```bash
# arXiv
curl -F 'arxiv=1706.03762' http://localhost:8000/api/papers
# pasted text
curl -F 'text=We claim that ...' http://localhost:8000/api/papers
# PDF
curl -F 'file=@paper.pdf' http://localhost:8000/api/papers
```
Returns `{ "job_id": "abc123..." }`. Rate-limited (429 on excess).

## `GET /api/jobs`
List recent jobs (newest first).

## `GET /api/jobs/{id}`
Full [`JobRecord`](how-it-works.md#job-lifecycle--data-model). Poll this for live progress; returns 404 if unknown.

## `GET /api/jobs/{id}/reproduction.md`
The [reproduction report](reproduction-report.md#reproduction-report) as a Markdown download (`REPRODUCTION-<id>.md`). 404 if the job is unknown, 409 if it has no analysis yet.

## `GET /api/artifacts/{job_id}/run_{n}/figure_*.png|gif`
Serves generated figures/animations (paths come from `execution.artifacts`). The same route serves the other artifacts of a run:

| Path | What |
|------|------|
| `{job_id}/method.svg` | The [method figure](method-figure.md#method-figure) (`job.figure`). |
| `{job_id}/run_{n}/solid_{k}.glb` | The meshed [solid](3d-and-solids.md#solid-bodies-v3dprinter) `k`. |
| `{job_id}/run_{n}/scene.resolved.json` | `scene.json` with each solid's `glb`, `offset`, `bounds` and `stats` filled in (`execution.scene`). |

## `GET /api/health`
`{ "status": "ok" }`.

Interactive docs (Swagger UI) are available at `http://localhost:8000/docs`.
