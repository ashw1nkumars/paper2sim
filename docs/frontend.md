# Frontend

A single-page React + Vite + TypeScript app ([`frontend/src`](../frontend/src)). The design idea is a paper going in and an experiment coming out: a light **paper sheet** on the left, a dark **lab** on the right, joined by a four-stage pipeline.

![Start screen: a command-style input on the paper sheet and the runs ledger in the lab](img/v2/start-desktop.png)

- **Start screen** - the paper sheet is a single command-style input (`arXiv id, URL, or paste the text`, with a paperclip for PDFs, three example chips and a `Simulate` button). The lab shows the runs ledger (status, paper, verdict, duration).
- **Paper sheet** - the title, the extracted claim in quotation rules, source / model / start time, and a rubber-stamp verdict (`SUPPORTED`, `REFUTED` or `INCONCLUSIVE`) that lands when the run finishes. It shows the **judged** verdict, with a `script claimed: ...` line when the script said something different.
- **Pipeline** - `extract claim`, `write simulation`, `run in sandbox`, `verdict`. The active stage shows a canvas "thinking orb"; a failed stage shows the reason and a `Try again` button.
- **Lab tabs** - `Result` (figures with captions and the conclusion), `Method` (the [method figure](method-figure.md#method-figure) and its components), `Checks` (judged verdict with reasons, the check and control tables, the spec hash), `Reproduction` (the [report](reproduction-report.md#reproduction-report) and its download), `3D` (the three.js viewer, with [solids](3d-and-solids.md#solid-bodies-v3dprinter)), `Code` (line numbers and a copy button), `Log` (sandbox output). A tab is enabled only when the job has what it shows, so runs recorded before these features simply lack the new tabs.
- **Mobile** - under 900 px the sheet stacks above the lab, the pipeline becomes a vertical list and the 3D viewer gets a 4:3 box.

| Running | Failed |
|---------|--------|
| ![A run in progress at the sandbox stage](img/v2/running-desktop.png) | ![A run that failed at write simulation](img/v2/failed-desktop.png) |

Source map:

- [`App.tsx`](../frontend/src/App.tsx) - hash routing (`#/` and `#/job/<id>`), polling, the offline banner.
- [`SubmitForm`](../frontend/src/components/SubmitForm.tsx) - the command input; it detects arXiv id vs pasted text vs PDF.
- [`PaperSheet`](../frontend/src/components/PaperSheet.tsx), [`Stamp`](../frontend/src/components/Stamp.tsx), [`Pipeline`](../frontend/src/components/Pipeline.tsx), [`ThinkingOrb`](../frontend/src/components/ThinkingOrb.tsx), [`Lab`](../frontend/src/components/Lab.tsx), [`JobList`](../frontend/src/components/JobList.tsx) (the ledger), [`Scene3D`](../frontend/src/components/Scene3D.tsx).
- [`api.ts`](../frontend/src/lib/api.ts) - a typed client using same-origin `/api` URLs; [`pipeline.ts`](../frontend/src/lib/pipeline.ts) maps a job record to stage states.
- [`tokens.css`](../frontend/src/styles/tokens.css) - every color, space, radius and type size. Fonts are Geist and Geist Mono, self-hosted from the `geist` package.

The `start` ledger rows, `result-supported` and `result-inconclusive` show recorded runs (real figures; the claim text comes from the recorded run screenshots). `method`, `checks`, `reproduction` and `3d` are the real output of the backend pipeline on the offline mock provider. `checks-claimed-vs-judged` is a **constructed** example (the mock run with two measurements edited and judged by the real gate). `running`, `failed` and the other states are sample data with placeholder titles; fields the record lacks, such as start time and duration, show a dash.

The backend does not record which stage failed, so the UI infers it from what the worker saved (no claim: extract, no code: write, no clean run: sandbox).

State is kept simple: `App` **polls** `GET /api/jobs` every 3s and the selected job every 1.5s until it reaches a terminal status. In production, nginx ([`nginx.conf`](../frontend/nginx.conf)) serves the static build and proxies `/api` to the backend, so there is no CORS in the deployed setup; during `npm run dev`, Vite proxies `/api` to `:8000`.
