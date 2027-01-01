# Getting started

## Quickstart

**Requirements:** Docker + Docker Compose.

```bash
git clone https://github.com/ashw1nkumars/paper2sim.git
cd paper2sim
docker compose up --build
```

Open **http://localhost:5173**, click **Paste text → Use a sample claim → Prove it**, and watch the stages light up. The API is at **http://localhost:8000** (`GET /api/health` to check).

To use a real LLM instead of the mock, add a key (see [Security & secrets](security.md#security--secrets)):

```bash
cp .env.example .env
echo "ANTHROPIC_API_KEY=sk-ant-..." >> .env   # .env is gitignored
docker compose up --build
```

## Local development

**Full stack (Docker):**

```bash
docker compose up --build       # http://localhost:5173  (API on :8000)
```

**Backend only:**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
# API (needs a Redis running):
uvicorn main:app --reload
# Worker:
celery -A worker:celery_app worker --loglevel=info
```

**Frontend only:**

```bash
cd frontend
npm install
npm run dev                     # proxies /api to http://localhost:8000
```

**Regenerate the UI screenshots (no running backend needed):** [`frontend/e2e`](../frontend/e2e) stubs every `/api` call with fixture jobs built from the recorded runs, the mock provider's real pipeline output and a few sample states. `make_mock_run.py` runs the real `run_pipeline` on the mock provider (it needs the backend dependencies, and `V3D_BIN` for the solid) and rebuilds `mock-run/`:

```bash
cd frontend/e2e && V3D_BIN=/path/to/v3d ../../backend/.venv/bin/python make_mock_run.py
```

```bash
cd frontend && npm run dev &    # note the port Vite prints
npm i --no-save playwright-core && npx playwright-core install chromium
node e2e/shots.mjs docs/img/v2 http://localhost:5173
```

The script also asserts the stamp word, the pipeline states, the tabs and that nothing scrolls horizontally at 390 px and 1440 px.

A [`Makefile`](../Makefile) wraps the common tasks: `make up`, `make down`, `make logs`, `make test`, `make lint`, `make fmt`, `make clean`.
