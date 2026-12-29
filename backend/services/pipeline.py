"""The Celery task that drives a submission through every stage:

    ingest -> analyze -> generate -> execute (with a repair loop) -> summarize

Each stage writes progress back to the Redis job record so the UI can follow
along in real time.
"""

from __future__ import annotations

from pathlib import Path

import store
from core.config import get_settings
from helpers.parsing import claimed_verdict, extract_code, parse_analysis, parse_figure
from models.job import ExecutionResult, JobRecord, JobStatus, Judgement
from services import gate, reproduction, solids, spec
from services.figure import gate as figure_gate
from services.figure.render import render
from services.ingest import get_text
from services.llm import get_provider, prompts
from services.sandbox import run_code
from worker import celery_app

_settings = get_settings()


def _build_figure(provider, job: JobRecord, analysis, paper_text: str) -> None:
    """Draw the paper's method. Never raises: a figure problem must not fail the job."""
    try:
        fig = parse_figure(
            provider.complete(prompts.FIGURE_SYSTEM, prompts.figure_user(analysis, paper_text))
        )
        problems = figure_gate.errors(figure_gate.check_spec(fig))
        if problems:
            fig = parse_figure(
                provider.complete(
                    prompts.FIGURE_SYSTEM,
                    prompts.figure_retry_user(analysis, paper_text, [p.message for p in problems]),
                )
            )
            problems = figure_gate.errors(figure_gate.check_spec(fig))
        job.figure_spec = fig
        if problems:
            job.figure_issues = [str(p) for p in problems]
            return
        svg, layout = render(fig)
        found = figure_gate.check_artifact(fig, svg, layout, paper_text)
        job.figure_issues = [str(i) for i in found]
        if figure_gate.errors(found):
            return
        out = Path(_settings.artifacts_dir) / job.id / "method.svg"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(svg, encoding="utf-8")
        job.figure = f"{job.id}/method.svg"
    except Exception as exc:  # noqa: BLE001 - the figure is optional
        job.figure = None
        job.figure_issues.append(f"error: the figure step failed: {type(exc).__name__}: {exc}")


@celery_app.task(name="pipeline.run", bind=True)
def run_pipeline(self, job_id: str) -> str:  # noqa: ARG001 (self required by bind=True)
    job = store.get_job(job_id)
    if job is None:
        return "missing"

    provider = get_provider()
    job.llm_provider = provider.name

    try:
        # 1. Ingest ----------------------------------------------------------
        store.set_status(job, JobStatus.ingesting)
        paper_text = get_text(job)
        job.paper_excerpt = paper_text[:4000]
        store.save_job(job)

        # 2. Analyze, lint, freeze ------------------------------------------
        store.set_status(job, JobStatus.analyzing)
        analysis = parse_analysis(
            provider.complete(prompts.ANALYZE_SYSTEM, prompts.analyze_user(paper_text))
        )
        issues = spec.lint_spec(analysis, paper_text)
        if spec.errors(issues):
            analysis = parse_analysis(
                provider.complete(
                    prompts.ANALYZE_SYSTEM,
                    prompts.analyze_retry_user(paper_text, spec.errors(issues)),
                )
            )
            issues = spec.lint_spec(analysis, paper_text)
        job.analysis = analysis
        job.spec_issues = issues
        job.spec_hash = spec.spec_hash(analysis)
        job.spec_frozen_at = store.now_iso()
        store.save_job(job)

        # 2b. Method figure (optional, never fails the job) -----------------
        _build_figure(provider, job, analysis, paper_text)
        store.save_job(job)

        # 3. Generate --------------------------------------------------------
        store.set_status(job, JobStatus.generating)
        code = extract_code(
            provider.complete(prompts.GENERATE_SYSTEM, prompts.generate_user(analysis, paper_text))
        )
        job.code = code
        store.save_job(job)

        # 4. Execute, with a repair loop ------------------------------------
        # A run only counts as done if it exits cleanly, produced a figure, and
        # gave the gate what it needs (every quantity measured, a control, finish).
        execution: ExecutionResult | None = None
        for attempt in range(1, _settings.max_repair_attempts + 1):
            store.set_status(job, JobStatus.executing if attempt == 1 else JobStatus.repairing)
            execution = run_code(job_id, code, attempt)
            job.code = code
            job.execution = execution
            store.save_job(job)
            ran = execution.returncode == 0
            owed = gate.preflight(analysis, execution.checks, code) if ran else []
            if ran and not execution.scene:
                owed.append(
                    "No scene.json was written. Keep everything else in the script as it is and "
                    "add a scene.json of data this script computed, with three varying axes."
                )
            if execution.returncode == 0 and execution.artifacts and not owed:
                break
            if attempt < _settings.max_repair_attempts:
                if execution.returncode != 0:
                    feedback = execution.stderr.strip()
                    if not feedback:
                        # A resource-limit kill (e.g. SIGXCPU, rc -24) leaves no
                        # traceback, so tell the model to make the code faster/lighter.
                        feedback = (
                            f"The script was killed (exit code {execution.returncode}) with no "
                            "output, almost certainly for exceeding the CPU-time or memory limit. "
                            "Make it dramatically faster and lighter: shrink sample sizes, replace "
                            "Python loops with vectorized numpy, avoid O(n^2) work, and keep total "
                            "runtime well under 40 seconds. Still save figure_1.png and end with "
                            "the p2s.finish(...) call."
                        )
                else:
                    parts = []
                    if not execution.artifacts:
                        parts.append(
                            "The script exited successfully but saved no figures. You MUST "
                            "save at least one figure to the current directory as figure_1.png "
                            "(use matplotlib with the Agg backend)."
                        )
                    parts += owed
                    feedback = " ".join(parts)
                code = extract_code(
                    provider.complete(
                        prompts.REPAIR_SYSTEM, prompts.repair_user(code, feedback, analysis)
                    )
                )

        # 4b. Mesh the scene's solids (optional, never fails the job) --------
        if execution is not None and execution.returncode == 0:
            solids.resolve_scene(job_id, execution)
            job.execution = execution
            store.save_job(job)

        # 5. Judge, then summarize -----------------------------------------
        store.set_status(job, JobStatus.summarizing)
        if execution is not None and execution.returncode == 0:
            if spec.errors(issues):
                bad = "; ".join(i.message for i in spec.errors(issues))
                judgement = Judgement(reasons=[f"the frozen spec is invalid: {bad}"])
            else:
                judgement = gate.judge(analysis, execution.checks, job.code)
            job.judgement = judgement
            job.reproduction = reproduction.build(analysis, execution.checks, issues)
            job.verdict_claimed = claimed_verdict(execution)
            job.verdict = judgement.verdict
            job.summary = provider.complete(
                prompts.SUMMARIZE_SYSTEM, prompts.summarize_user(analysis, execution, judgement)
            ).strip()
        else:
            job.verdict = "error"
            job.summary = (
                "The generated simulation could not be executed successfully after "
                f"{_settings.max_repair_attempts} attempt(s). See the error output."
            )

        succeeded = execution is not None and execution.returncode == 0
        final = JobStatus.completed if succeeded else JobStatus.failed
        store.set_status(job, final)
        return final.value

    except Exception as exc:  # noqa: BLE001 - record any failure on the job
        job.error = f"{type(exc).__name__}: {exc}"
        job.verdict = "error"
        store.set_status(job, JobStatus.failed)
        raise
