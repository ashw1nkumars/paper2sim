"""Pydantic models shared by the API and the Celery worker."""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    queued = "queued"
    ingesting = "ingesting"
    analyzing = "analyzing"
    generating = "generating"
    executing = "executing"
    repairing = "repairing"
    summarizing = "summarizing"
    completed = "completed"
    failed = "failed"


TERMINAL_STATUSES = {JobStatus.completed, JobStatus.failed}


class Check(BaseModel):
    """One falsifiable check, with its tolerance fixed before any results exist."""

    id: str = ""
    statement: str = ""
    quantity: str = ""  # exact name the script must measure
    kind: str = "equals"  # equals | less_than | greater_than | between (linted)
    expected: float | None = None
    tolerance: float | None = None
    bounds: list[float] | None = None  # [lo, hi] for "between"
    null_value: float | None = None  # what we would see if the claim were false
    quote: str = ""  # verbatim paper text this check is based on


class ReportedNumber(BaseModel):
    """A number the paper states that a simulation could reproduce."""

    id: str = ""
    quantity: str = ""  # name the script must measure; may equal a check quantity
    value: float = 0.0
    unit: str = ""
    tolerance: float | None = None  # how close counts as a match; None = report default
    where: str = ""  # e.g. "abstract", "Table 2"
    quote: str = ""


class OpenChoice(BaseModel):
    """Something the paper leaves unspecified, which the simulation must decide."""

    id: str = ""
    question: str = ""
    quote: str = ""


class Analysis(BaseModel):
    """The paper's core claim and a plan for how to test it by simulation.

    Once frozen (see JobRecord.spec_hash) this is the spec the gate judges against."""

    claim: str = ""
    why_it_matters: str = ""
    simulation_plan: str = ""
    checks: list[Check] = Field(default_factory=list)
    control_hint: str = ""  # a case with a known answer the same code can run on
    reported_numbers: list[ReportedNumber] = Field(default_factory=list)
    open_choices: list[OpenChoice] = Field(default_factory=list)


FigureKind = Literal["input", "process", "model", "output", "data", "check"]


class FigureComponent(BaseModel):
    id: str = ""
    label: str = ""
    kind: FigureKind = "process"
    group: str | None = None
    quote: str = ""  # verbatim paper text this component comes from


class FigureRelation(BaseModel):
    source: str = ""
    target: str = ""
    label: str = ""


class FigureGroup(BaseModel):
    id: str = ""
    label: str = ""


class FigureSpec(BaseModel):
    """The paper's method as boxes and arrows. The renderer draws it; the LLM never does."""

    direction: Literal["LR", "TB"] = "LR"
    components: list[FigureComponent] = Field(default_factory=list)
    relations: list[FigureRelation] = Field(default_factory=list)
    groups: list[FigureGroup] = Field(default_factory=list)


class SpecIssue(BaseModel):
    severity: Literal["error", "warning"]
    check_id: str = ""
    message: str = ""


CheckStatus = Literal["pass", "fail", "underpowered", "borderline", "not_covered"]


class CheckRow(BaseModel):
    id: str
    statement: str = ""
    quantity: str = ""
    rule: str = ""  # human-readable, e.g. "= -0.5 +/- 0.15"
    status: CheckStatus
    measured: float | None = None
    stderr: float | None = None
    flags: list[str] = Field(default_factory=list)


class ControlRow(BaseModel):
    name: str
    measured: float | None = None
    known: float | None = None
    tol: float | None = None
    stderr: float | None = None
    passed: bool = False
    valid: bool = True
    flags: list[str] = Field(default_factory=list)


class Judgement(BaseModel):
    """The backend's verdict, computed from the frozen spec and measurements only."""

    verdict: Literal["supported", "refuted", "inconclusive"] = "inconclusive"
    reasons: list[str] = Field(default_factory=list)
    rows: list[CheckRow] = Field(default_factory=list)
    controls: list[ControlRow] = Field(default_factory=list)


ReproStatus = Literal["match", "mismatch", "unclear", "not_measured", "not_comparable"]


class ReproRow(BaseModel):
    """One reported number next to what the simulation measured."""

    id: str
    quantity: str = ""
    unit: str = ""
    where: str = ""
    paper_value: float = 0.0
    tolerance: float = 0.0
    default_tolerance: bool = False
    measured: float | None = None
    stderr: float | None = None
    diff: float | None = None
    rel_diff: float | None = None
    status: ReproStatus = "not_measured"
    untraced: bool = False
    note: str = ""


class ReproChoice(BaseModel):
    id: str
    question: str = ""
    decided: bool = False
    choice: str = ""
    reason: str = ""


class ReproDeviation(BaseModel):
    text: str = ""
    reason: str = ""
    comparable: bool = False


class Reproduction(BaseModel):
    """Paper-reported numbers vs measured, open choices vs decisions, deviations."""

    headline: str = ""
    rows: list[ReproRow] = Field(default_factory=list)
    choices: list[ReproChoice] = Field(default_factory=list)
    extra_decisions: list[ReproChoice] = Field(default_factory=list)
    deviations: list[ReproDeviation] = Field(default_factory=list)


class ExecutionResult(BaseModel):
    """Outcome of running one generated script in the sandbox."""

    returncode: int = -1
    stdout: str = ""
    stderr: str = ""
    duration_seconds: float = 0.0
    artifacts: list[str] = Field(default_factory=list)  # image paths relative to artifacts_dir
    scene: str | None = None  # path to an interactive 3D scene.json, if the run produced one
    result_json: dict[str, Any] | None = None
    checks: dict[str, Any] | None = None  # parsed checks.json written by p2s
    attempt: int = 1
    timed_out: bool = False


class JobRecord(BaseModel):
    """The full lifecycle record for one submission, persisted in Redis."""

    id: str
    status: JobStatus = JobStatus.queued
    source_kind: str  # "pdf" | "arxiv" | "text"
    source_ref: str = ""  # filename, arxiv id, or txt filename
    title: str = ""
    created_at: str
    updated_at: str
    llm_provider: str = ""

    error: str | None = None
    paper_excerpt: str = ""
    analysis: Analysis | None = None
    spec_hash: str = ""
    spec_frozen_at: str = ""
    spec_issues: list[SpecIssue] = Field(default_factory=list)
    code: str = ""
    execution: ExecutionResult | None = None
    verdict: str = ""
    verdict_claimed: str = ""  # what the script itself said; never used for the verdict
    judgement: Judgement | None = None
    reproduction: Reproduction | None = None
    summary: str = ""
    figure_spec: FigureSpec | None = None
    figure: str | None = None  # method figure path relative to artifacts_dir
    figure_issues: list[str] = Field(default_factory=list)
