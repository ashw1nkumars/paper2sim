"""Job status endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

import store
from services.reproduction import render_markdown

router = APIRouter()


@router.get("/api/jobs")
def list_jobs() -> list[dict]:
    return [job.model_dump() for job in store.list_jobs()]


@router.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> dict:
    job = store.get_job(job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    return job.model_dump()


@router.get("/api/jobs/{job_id}/reproduction.md")
def get_reproduction(job_id: str) -> Response:
    job = store.get_job(job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    if job.analysis is None:
        raise HTTPException(409, "The job has no analysis yet")
    return Response(
        render_markdown(job),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="REPRODUCTION-{job_id}.md"'},
    )
