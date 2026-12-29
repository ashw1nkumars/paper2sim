"""End-to-end pipeline runs using the offline mock provider and an in-memory store."""

import json
import shutil
from pathlib import Path

import pytest

import store as store_mod
from core.config import get_settings
from models.job import JobRecord, JobStatus
from services import pipeline as tasks
from services.llm.mock import _ANALYSIS_JSON, _SIMULATION_CODE, MockProvider

PAPER = (
    "We claim that estimating pi by sampling random points in the unit square and "
    "counting those inside the quarter circle converges to the true value, with the "
    "absolute error shrinking at a rate proportional to 1/sqrt(N)."
)


def _setup(monkeypatch, job_id: str, text: str = PAPER) -> dict[str, JobRecord]:
    settings = get_settings()
    jobs: dict[str, JobRecord] = {}

    monkeypatch.setattr(store_mod, "get_job", lambda jid: jobs.get(jid))
    monkeypatch.setattr(store_mod, "save_job", lambda job: jobs.__setitem__(job.id, job))

    def _set_status(job, status):
        job.status = status
        jobs[job.id] = job
        return job

    monkeypatch.setattr(store_mod, "set_status", _set_status)

    uploads = Path(settings.uploads_dir)
    uploads.mkdir(parents=True, exist_ok=True)
    (uploads / f"{job_id}.txt").write_text(text)

    now = store_mod.now_iso()
    jobs[job_id] = JobRecord(
        id=job_id,
        status=JobStatus.queued,
        source_kind="text",
        source_ref=f"{job_id}.txt",
        title="test",
        created_at=now,
        updated_at=now,
    )
    return jobs


def run(jobs: dict[str, JobRecord], job_id: str) -> str:
    """Run the pipeline; a failed run reports why instead of a bare status."""
    outcome = tasks.run_pipeline.apply(args=[job_id]).get()
    job = jobs[job_id]
    ex = job.execution
    assert outcome == "completed", (
        f"{job_id} ended {outcome}: error={job.error!r} attempt={ex and ex.attempt} "
        f"rc={ex and ex.returncode} timed_out={ex and ex.timed_out} "
        f"stderr={(ex.stderr[-800:] if ex else '')!r}"
    )
    return outcome


class Scripted(MockProvider):
    """The mock, with per-task overrides and a call log."""

    name = "scripted"

    def __init__(self, **responses):
        self.responses = {k: list(v) for k, v in responses.items()}
        self.calls: list[tuple[str, str]] = []

    def complete(self, system: str, user: str) -> str:
        task = system.splitlines()[0].replace("TASK:", "").strip().lower()
        self.calls.append((task, user))
        queue = self.responses.get(task)
        if queue:
            return queue.pop(0) if len(queue) > 1 else queue[0]
        return super().complete(system, user)


def test_pipeline_end_to_end_with_mock(monkeypatch):
    jobs = _setup(monkeypatch, "job1")

    outcome = tasks.run_pipeline.apply(args=["job1"]).get()
    final = jobs["job1"]

    assert outcome == "completed"
    assert final.status == JobStatus.completed
    assert final.analysis and final.analysis.claim
    assert final.code
    assert final.execution and final.execution.returncode == 0
    assert any(a.endswith(".gif") for a in final.execution.artifacts)
    assert not any(a.endswith(("checks.json", "_launch.py")) for a in final.execution.artifacts)
    assert final.execution.scene and final.execution.scene.endswith("scene.resolved.json")
    assert final.verdict == "supported"
    assert final.verdict_claimed == "supported"
    assert len(final.spec_hash) == 64 and final.spec_frozen_at
    assert final.spec_issues == []
    assert [c.id for c in final.analysis.checks] == ["C1", "C2"]
    assert final.execution.checks and final.execution.checks["version"] == 2
    j = final.judgement
    assert j and j.verdict == "supported"
    assert [r.status for r in j.rows] == ["pass", "pass"]
    assert j.controls and j.controls[0].passed and j.controls[0].valid
    assert final.summary
    rep = final.reproduction
    assert rep and [r.id for r in rep.rows] == ["R1"]
    assert rep.rows[0].status == "match" and rep.rows[0].measured is not None
    assert [(c.id, c.decided) for c in rep.choices] == [("U1", True), ("U2", True)]
    assert rep.extra_decisions == []
    assert [d.comparable for d in rep.deviations] == [True]


def test_pipeline_repairs_a_script_that_omits_a_check(monkeypatch):
    jobs = _setup(monkeypatch, "job2")
    lines = [ln for ln in _SIMULATION_CODE.splitlines() if 'p2s.measure("pi_estimate"' not in ln]
    broken = "```python\n" + "\n".join(lines) + "\n```"
    provider = Scripted(generate=[broken])
    monkeypatch.setattr(tasks, "get_provider", lambda: provider)

    run(jobs, "job2")
    final = jobs["job2"]

    repairs = [u for t, u in provider.calls if t == "repair"]
    assert len(repairs) == 1
    assert "pi_estimate" in repairs[0] and "not measured" in repairs[0]
    assert final.execution.attempt == 2
    assert final.verdict == "supported"


def test_gate_overrides_a_script_that_claims_too_much(monkeypatch):
    jobs = _setup(monkeypatch, "job3")
    # A computed (not typed-in) value that contradicts the claim.
    lying = _SIMULATION_CODE.replace(
        'p2s.measure("error_decay_exponent", slope, stderr=slope_se)',
        'p2s.measure("error_decay_exponent", 0.0 * slope, stderr=0.01)',
    ).replace("claim = abs(", "claim = True or abs(")
    monkeypatch.setattr(
        tasks, "get_provider", lambda: Scripted(generate=[f"```python\n{lying}\n```"])
    )

    run(jobs, "job3")
    final = jobs["job3"]
    assert final.verdict_claimed == "supported"
    assert final.verdict == "refuted"
    assert final.judgement.rows[0].status == "fail"


def test_typed_in_measurement_is_sent_back_then_not_covered(monkeypatch):
    jobs = _setup(monkeypatch, "job3b")
    typed = _SIMULATION_CODE.replace(
        'p2s.measure("error_decay_exponent", slope, stderr=slope_se)',
        'p2s.measure("error_decay_exponent", -0.5, exact=True)',
    )
    reply = f"```python\n{typed}\n```"
    provider = Scripted(generate=[reply], repair=[reply])
    monkeypatch.setattr(tasks, "get_provider", lambda: provider)

    run(jobs, "job3b")
    final = jobs["job3b"]
    repairs = [u for t, u in provider.calls if t == "repair"]
    assert repairs and "typed into the script" in repairs[0]
    assert final.verdict == "inconclusive"
    assert "typed_in" in final.judgement.rows[0].flags


def test_run_without_a_scene_is_asked_for_one(monkeypatch):
    jobs = _setup(monkeypatch, "job3c")
    no_scene = _SIMULATION_CODE.replace(
        'with open("scene.json", "w") as fh:\n    json.dump(scene, fh)', "pass"
    )
    assert no_scene != _SIMULATION_CODE
    provider = Scripted(generate=[f"```python\n{no_scene}\n```"])
    monkeypatch.setattr(tasks, "get_provider", lambda: provider)

    run(jobs, "job3c")
    repairs = [u for t, u in provider.calls if t == "repair"]
    assert repairs and "No scene.json was written" in repairs[0]
    assert jobs["job3c"].execution.scene  # the mock's repair writes the scene


def test_bad_spec_is_re_asked_once_then_frozen(monkeypatch):
    jobs = _setup(monkeypatch, "job4")
    bad = json.loads(_ANALYSIS_JSON)
    bad["checks"][0]["null_value"] = -0.45  # inside the tolerance: cannot fail
    provider = Scripted(analyze=[json.dumps(bad), _ANALYSIS_JSON])
    monkeypatch.setattr(tasks, "get_provider", lambda: provider)

    run(jobs, "job4")
    final = jobs["job4"]

    asks = [u for t, u in provider.calls if t == "analyze"]
    assert len(asks) == 2
    assert "non-discriminating" in asks[1]
    assert final.analysis.checks[0].null_value == 0.0
    assert final.spec_issues == []


def test_invalid_spec_that_stays_invalid_is_inconclusive(monkeypatch):
    jobs = _setup(monkeypatch, "job5")
    bad = json.loads(_ANALYSIS_JSON)
    bad["checks"] = []
    provider = Scripted(analyze=[json.dumps(bad)])
    monkeypatch.setattr(tasks, "get_provider", lambda: provider)

    tasks.run_pipeline.apply(args=["job5"]).get()
    final = jobs["job5"]
    assert len([1 for t, _ in provider.calls if t == "analyze"]) == 2
    assert final.verdict == "inconclusive"
    assert any(i.severity == "error" for i in final.spec_issues)


def test_repair_asks_for_undecided_choices_and_unmeasured_reported_numbers(monkeypatch):
    jobs = _setup(monkeypatch, "job6")
    lines = [ln for ln in _SIMULATION_CODE.splitlines() if "p2s.decide(" not in ln]
    broken = "```python\n" + "\n".join(lines) + "\n```"
    provider = Scripted(generate=[broken])
    monkeypatch.setattr(tasks, "get_provider", lambda: provider)

    run(jobs, "job6")
    repairs = [u for t, u in provider.calls if t == "repair"]
    assert len(repairs) == 1 and "open choices were not decided: U1, U2" in repairs[0]
    assert "Open choices (one p2s.decide each" in repairs[0]
    assert jobs["job6"].verdict == "supported"


@pytest.mark.v3d
def test_pipeline_meshes_the_mock_octant(monkeypatch):
    if shutil.which(get_settings().v3d_bin) is None:
        pytest.skip("the v3d binary is not available")
    jobs = _setup(monkeypatch, "job_v3d")
    run(jobs, "job_v3d")
    final = jobs["job_v3d"]
    assert final.verdict == "supported"
    assert final.execution.scene.endswith("scene.resolved.json")
    scene = json.loads((Path(get_settings().artifacts_dir) / final.execution.scene).read_text())
    (solid,) = [o for o in scene["objects"] if o["kind"] == "solid"]
    assert solid["glb"].endswith(".glb") and "error" not in solid
