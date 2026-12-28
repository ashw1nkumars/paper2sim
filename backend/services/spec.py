"""Lint and freeze the analysis spec before any simulation runs."""

from __future__ import annotations

import hashlib
import json
import math
import re

from models.job import Analysis, SpecIssue

_KINDS = {"equals", "less_than", "greater_than", "between"}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def spec_hash(analysis: Analysis) -> str:
    canonical = json.dumps(analysis.model_dump(mode="json"), sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def lint_spec(analysis: Analysis, paper_text: str) -> list[SpecIssue]:
    issues: list[SpecIssue] = []

    def err(cid: str, msg: str) -> None:
        issues.append(SpecIssue(severity="error", check_id=cid, message=msg))

    if not analysis.checks:
        err("", "the spec has no checks")
        return issues

    paper = _norm(paper_text)
    _lint_report(analysis, paper, issues)
    seen: set[str] = set()
    for c in analysis.checks:
        if c.id in seen:
            err(c.id, f"duplicate check id {c.id!r}")
        seen.add(c.id)
        if not c.quantity.strip():
            err(c.id, "empty quantity")
        if c.kind not in _KINDS:
            err(c.id, f"unknown kind {c.kind!r}")
            continue

        e, t, nv = c.expected, c.tolerance, c.null_value
        if c.kind == "between":
            lo_hi = c.bounds if c.bounds and len(c.bounds) == 2 else None
            if lo_hi is None or not lo_hi[0] < lo_hi[1]:
                err(c.id, "between needs bounds [lo, hi] with lo < hi")
            elif nv is not None and lo_hi[0] <= nv <= lo_hi[1]:
                err(c.id, "non-discriminating: the null value lies inside the bounds")
        else:
            if e is None:
                err(c.id, f"{c.kind} needs an expected value")
            elif c.kind == "equals":
                if t is None or not t > 0:
                    err(c.id, "equals needs a tolerance greater than 0")
                elif nv is not None and abs(nv - e) <= t:
                    err(c.id, "non-discriminating: the null value is within the tolerance")
            elif nv is not None and (
                (c.kind == "less_than" and nv < e) or (c.kind == "greater_than" and nv > e)
            ):
                err(c.id, f"non-discriminating: the null value already satisfies {c.kind}")

        if c.quote and _norm(c.quote) not in paper:
            issues.append(
                SpecIssue(
                    severity="warning",
                    check_id=c.id,
                    message="untraced: the quote does not occur in the paper text",
                )
            )
    return issues


def _lint_report(analysis: Analysis, paper: str, issues: list[SpecIssue]) -> None:
    def add(severity: str, rid: str, msg: str) -> None:
        issues.append(SpecIssue(severity=severity, check_id=rid, message=msg))  # type: ignore[arg-type]

    def untraced(rid: str, quote: str) -> None:
        if quote and _norm(quote) not in paper:
            add("warning", rid, "untraced: the quote does not occur in the paper text")

    seen: set[str] = set()
    for r in analysis.reported_numbers:
        if r.id in seen:
            add("error", r.id, f"duplicate id {r.id!r}")
        seen.add(r.id)
        if not r.quantity.strip():
            add("error", r.id, "empty quantity")
        if not math.isfinite(r.value):
            add("error", r.id, "value is not finite")
        if r.tolerance is not None and not (math.isfinite(r.tolerance) and r.tolerance > 0):
            add("error", r.id, "tolerance must be greater than 0 when given")
        untraced(r.id, r.quote)
    seen = set()
    for u in analysis.open_choices:
        if u.id in seen:
            add("error", u.id, f"duplicate id {u.id!r}")
        seen.add(u.id)
        if not u.question.strip():
            add("error", u.id, "empty question")
        untraced(u.id, u.quote)


def errors(issues: list[SpecIssue]) -> list[SpecIssue]:
    return [i for i in issues if i.severity == "error"]
