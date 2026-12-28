"""Run the real backend pipeline on the offline mock provider and keep what it produced.

Everything in mock-run/ comes from the app's own code paths, with no hand-typed results:
  * run.json        the finished job record (analysis, spec hash, judgement, reproduction,
                    figure spec) plus the script, its stdout and the summary
  * figure_*.png/gif, checks.json, scene.json, scene.resolved.json, solid_0.glb
  * method.svg      drawn by backend/services/figure
  * REPRODUCTION.md rendered by backend/services/reproduction
  * refuted.json    a CONSTRUCTED example: the same run with two measurements edited so
                    the script's claim ("supported") disagrees with what gate.judge decides

Needs the backend dependencies and the v3d binary for the solid:
  V3D_BIN=/path/to/v3d /path/to/backend/.venv/bin/python make_mock_run.py
Run from frontend/e2e.
"""

import copy
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
BACKEND = HERE.parents[1] / "backend"
OUT = HERE / "mock-run"
JOB_ID = "mock-run"

# Settings are read at import time, so point them at a scratch tree first.
WORK = Path(tempfile.mkdtemp(prefix="paper2sim-mock-run-"))
os.environ["ARTIFACTS_DIR"] = str(WORK / "artifacts")
os.environ["UPLOADS_DIR"] = str(WORK / "uploads")
os.environ["LLM_PROVIDER"] = "mock"
os.environ.setdefault("SANDBOX_TIMEOUT_SECONDS", "120")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")  # never contacted
sys.path[:0] = [str(BACKEND), str(BACKEND / "sandbox_lib")]

import store  # noqa: E402
from models.job import JobRecord, JobStatus  # noqa: E402
from services import gate, pipeline, reproduction  # noqa: E402

PAPER = (
    "We claim that estimating pi by sampling random points in the unit square and "
    "counting those inside the quarter circle converges to the true value, with the "
    "absolute error shrinking at a rate proportional to 1/sqrt(N)."
)

jobs: dict[str, JobRecord] = {}
store.get_job = lambda jid: jobs.get(jid)
store.save_job = lambda job: jobs.__setitem__(job.id, job)
store.set_status = lambda job, status: (setattr(job, "status", status), jobs.__setitem__(job.id, job))[0]

Path(os.environ["UPLOADS_DIR"]).mkdir(parents=True)
Path(os.environ["UPLOADS_DIR"], "pasted.txt").write_text(PAPER)
now = store.now_iso()
jobs[JOB_ID] = JobRecord(
    id=JOB_ID,
    status=JobStatus.queued,
    source_kind="text",
    source_ref="pasted.txt",
    title="Pasted text",
    created_at=now,
    updated_at=now,
)

outcome = pipeline.run_pipeline.apply(args=[JOB_ID]).get()
job = jobs[JOB_ID]
assert outcome == "completed", f"pipeline ended {outcome}: {job.error}"
assert job.execution and job.execution.scene and job.execution.scene.endswith("scene.resolved.json")
scene = json.loads(Path(os.environ["ARTIFACTS_DIR"], job.execution.scene).read_text())
solid = next(o for o in scene["objects"] if o["kind"] == "solid")
assert solid.get("glb") and not solid.get("error"), f"the solid was not meshed: {solid.get('error')}"

# --- Copy the real artifacts -------------------------------------------------
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir()
run_dir = Path(os.environ["ARTIFACTS_DIR"], JOB_ID, "run_1")
for f in sorted(run_dir.iterdir()):
    if f.suffix in (".png", ".gif", ".glb", ".json"):
        shutil.copy(f, OUT / f.name)
shutil.copy(Path(os.environ["ARTIFACTS_DIR"], JOB_ID, "method.svg"), OUT / "method.svg")
(OUT / "REPRODUCTION.md").write_text(reproduction.render_markdown(job), encoding="utf-8")

record = job.model_dump(mode="json")
record["execution"]["scene"] = f"{JOB_ID}/run_1/scene.resolved.json"
record["execution"]["artifacts"] = [f"{JOB_ID}/run_1/{Path(a).name}" for a in job.execution.artifacts]

# --- A constructed example: the script claims "supported", the gate disagrees ---
# Same spec, same run; only two measurements are edited (a flat error curve with a
# tight bar), then judged by the real gate.judge.
edited = copy.deepcopy(job.execution.checks)
for m in edited["measurements"]:
    if m["name"] == "error_decay_exponent":
        m["value"], m["stderr"] = -0.02, 0.01
    if m["name"] == "pi_estimate":
        m["value"], m["stderr"] = 3.4, 0.01
edited["verdict"] = "supported"
judgement = gate.judge(job.analysis, edited)
assert judgement.verdict == "refuted", judgement
constructed = copy.deepcopy(record)
constructed["id"] = "constructed-refuted"
constructed["execution"]["checks"] = edited
constructed["judgement"] = judgement.model_dump(mode="json")
constructed["verdict"] = judgement.verdict
constructed["verdict_claimed"] = "supported"
constructed["reproduction"] = reproduction.build(job.analysis, edited, job.spec_issues).model_dump(mode="json")

(OUT / "run.json").write_text(
    json.dumps(
        {
            "code": job.code,
            "stdout": job.execution.stdout,
            "stderr": job.execution.stderr,
            "duration_seconds": job.execution.duration_seconds,
            "analysis": job.analysis.model_dump(mode="json"),
            "summary": job.summary,
            "job": record,
        },
        indent=2,
    )
)
(OUT / "refuted.json").write_text(json.dumps(constructed, indent=2))
print("wrote", sorted(p.name for p in OUT.iterdir()))
print("judged:", job.verdict, "| claimed:", job.verdict_claimed, "| constructed:", judgement.verdict)
shutil.rmtree(WORK, ignore_errors=True)
