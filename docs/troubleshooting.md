# Troubleshooting

| Symptom | Likely cause / fix |
|---------|--------------------|
| Job stuck in `queued` | The worker isn't running or can't reach Redis. Check `docker compose logs worker`. |
| Every run `failed` with import errors | A generated script used a library not installed in the worker image - add it to `requirements.txt`. |
| `429 Too Many Requests` | Rate limit hit; wait for `Retry-After`, or raise `RATE_LIMIT_SUBMIT`. |
| arXiv submissions error | Network egress to `export.arxiv.org` is required by the worker; check connectivity / the id format. |
| Real LLM not used | `LLM_PROVIDER=auto` falls back to `mock` when `ANTHROPIC_API_KEY` is empty. Set the key, or `LLM_PROVIDER=anthropic`. |
| A 3D solid shows `solids need the v3d binary on the worker; not installed` | The worker has no `v3d` on its `PATH`. Rebuild the image (it builds v3d), or set `V3D_BIN` to a built binary. |
| Verdict is `inconclusive` though the plots look right | Open the Checks tab: the reasons name the check that is `underpowered`, `not covered` or `borderline`, or the missing/too-loose control. |
| Artifacts 404 in the UI | Backend and worker must share the same `/data` volume (they do in `docker-compose.yml`). |
