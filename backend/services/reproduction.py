"""Reproduction report: what the paper reports next to what the simulation measured,
the choices the paper leaves open next to the decisions taken, and the deviations.

Built from the frozen spec and checks.json only; it never changes the verdict."""

from __future__ import annotations

import math
from typing import Any

from models.job import (
    Analysis,
    JobRecord,
    ReportedNumber,
    ReproChoice,
    ReproDeviation,
    Reproduction,
    ReproRow,
    SpecIssue,
)

_Z = 2.0  # error bars are +/- 2 standard errors
_DEFAULT_REL_TOL = 0.05
_DEFAULT_ABS_TOL = 0.05

STATUS_TEXT = {
    "match": "match",
    "mismatch": "mismatch",
    "unclear": "unclear",
    "not_measured": "not measured",
    "not_comparable": "not comparable",
}


def _fnum(v: Any) -> float | None:
    if isinstance(v, bool) or not isinstance(v, int | float):
        return None
    return float(v) if math.isfinite(v) else None


def _tolerance(r: ReportedNumber) -> tuple[float, bool]:
    if r.tolerance is not None and r.tolerance > 0:
        return r.tolerance, False
    return (_DEFAULT_REL_TOL * abs(r.value) if r.value != 0 else _DEFAULT_ABS_TOL), True


def _names(text: str, r: ReportedNumber) -> bool:
    low = text.lower()
    return bool(r.quantity.strip() and r.quantity.lower() in low) or r.id.lower() in low


def _row(
    r: ReportedNumber,
    meas: dict[str, dict[str, Any]],
    devs: list[ReproDeviation],
    untraced_ids: set[str],
) -> ReproRow:
    tol, default = _tolerance(r)
    row = ReproRow(
        id=r.id,
        quantity=r.quantity,
        unit=r.unit,
        where=r.where,
        paper_value=r.value,
        tolerance=tol,
        default_tolerance=default,
        untraced=r.id in untraced_ids,
    )
    m = meas.get(r.quantity)
    value = _fnum(m.get("value")) if m else None
    if value is not None:
        exact = bool(m.get("exact"))
        stderr = _fnum(m.get("stderr"))
        row.measured = value
        row.stderr = 0.0 if exact else stderr
        s = 0.0 if exact or stderr is None else abs(stderr)
        row.diff = value - r.value
        row.rel_diff = row.diff / abs(r.value) if r.value != 0 else None
        d = abs(row.diff)
        # Same rule as the gate: an error bar wider than the tolerance cannot confirm a match.
        if _Z * s > tol:
            row.status = "mismatch" if d > tol + _Z * s else "unclear"
        else:
            row.status = "match" if d <= tol else "mismatch" if d > tol + _Z * s else "unclear"
        if stderr is None and not exact:
            row.note = "no error bar"
        elif _Z * s > tol:
            row.note = f"error bar 2s = {_Z * s:.3g} is wider than the tolerance"
    skipped = [x for x in devs if not x.comparable and _names(x.text, r)]
    if skipped:
        row.status = "not_comparable"
        row.note = "deviation: " + "; ".join(x.text for x in skipped)
    return row


def _plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _headline(rows: list[ReproRow], choices: list[ReproChoice]) -> str:
    parts: list[str] = []
    if rows:
        ok = sum(r.status == "match" for r in rows)
        text = f"{ok} of {_plural(len(rows), 'reported number')} reproduced"
        rest = [
            f"{n} {STATUS_TEXT[s]}"
            for s in ("mismatch", "unclear", "not_measured", "not_comparable")
            if (n := sum(r.status == s for r in rows))
        ]
        parts.append(text + (f" ({', '.join(rest)})" if rest else ""))
    else:
        parts.append("no reported numbers in the spec")
    if choices:
        undecided = sum(not c.decided for c in choices)
        if undecided:
            parts.append(f"{_plural(undecided, 'open choice')} undecided")
        else:
            n = len(choices)
            parts.append("1 open choice decided" if n == 1 else f"all {n} open choices decided")
    return "; ".join(parts)


def build(
    analysis: Analysis,
    checks_json: dict[str, Any] | None,
    issues: list[SpecIssue] | None = None,
) -> Reproduction:
    data = checks_json or {}
    meas = {str(m.get("name")): m for m in data.get("measurements") or [] if isinstance(m, dict)}
    devs = [
        ReproDeviation(
            text=str(d.get("text", "")),
            reason=str(d.get("reason", "")),
            comparable=bool(d.get("comparable", False)),
        )
        for d in data.get("deviations") or []
        if isinstance(d, dict)
    ]
    untraced = {i.check_id for i in issues or [] if i.message.startswith("untraced")}
    rows = [_row(r, meas, devs, untraced) for r in analysis.reported_numbers]

    decisions = {str(d.get("id")): d for d in data.get("decisions") or [] if isinstance(d, dict)}
    choices: list[ReproChoice] = []
    for u in analysis.open_choices:
        d = decisions.pop(u.id, None)
        choices.append(
            ReproChoice(
                id=u.id,
                question=u.question,
                decided=d is not None,
                choice=str(d.get("choice", "")) if d else "",
                reason=str(d.get("reason", "")) if d else "",
            )
        )
    extra = [
        ReproChoice(
            id=i, decided=True, choice=str(d.get("choice", "")), reason=str(d.get("reason", ""))
        )
        for i, d in decisions.items()
    ]
    return Reproduction(
        headline=_headline(rows, choices),
        rows=rows,
        choices=choices,
        extra_decisions=extra,
        deviations=devs,
    )


# --- Markdown ---------------------------------------------------------------
def _cell(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def _num(x: float | None, digits: int = 6) -> str:
    return "n/a" if x is None else f"{x:.{digits}g}"


def _with_error(value: float | None, stderr: float | None) -> str:
    if value is None:
        return "not measured"
    err = _Z * abs(stderr or 0.0)
    if not err > 0:
        return _num(value)
    decimals = min(10, max(0, 1 - math.floor(math.log10(err))))
    return f"{value:.{decimals}f} \u00b1 {err:.{decimals}f}"


def _table(head: list[str], body: list[list[str]]) -> list[str]:
    out = ["| " + " | ".join(head) + " |", "|" + "|".join(" --- " for _ in head) + "|"]
    out += ["| " + " | ".join(_cell(c) for c in r) + " |" for r in body]
    return out


def _paper_cell(r: ReproRow) -> str:
    unit = f" {r.unit}" if r.unit else ""
    where = f" ({r.where})" if r.where else ""
    return f"{_num(r.paper_value)}{unit}{where}"


def _status_cell(r: ReproRow) -> str:
    text = STATUS_TEXT[r.status]
    tol = f"tolerance {_num(r.tolerance, 3)}" + (" default" if r.default_tolerance else "")
    extras = [tol]
    if r.untraced:
        extras.append("untraced quote")
    if r.note:
        extras.append(r.note)
    return f"{text} ({', '.join(extras)})"


def render_markdown(job: JobRecord) -> str:
    analysis = job.analysis or Analysis()
    checks = job.execution.checks if job.execution else None
    rep = job.reproduction or build(analysis, checks, job.spec_issues)
    title = job.title or job.source_ref or job.id

    lines = [f"# Reproduction report: {_cell(title)}", ""]
    lines += [
        f"- Source: {job.source_kind} {job.source_ref}".rstrip(),
        f"- Provider: {job.llm_provider or 'unknown'}",
        f"- Spec hash: {job.spec_hash or 'not frozen'}",
        f"- Date: {job.created_at[:10]}",
        "",
        "## Claim",
        "",
        analysis.claim or "No claim was extracted.",
        "",
        "## Headline results",
        "",
        rep.headline,
        "",
    ]
    if rep.rows:
        lines += _table(
            ["Quantity", "Paper", "Ours (\u00b1 2s)", "Status"],
            [
                [r.quantity, _paper_cell(r), _with_error(r.measured, r.stderr), _status_cell(r)]
                for r in rep.rows
            ],
        )
    else:
        lines.append("The spec lists no reported numbers.")
    lines.append("")

    lines += ["## Checks and verdict", ""]
    j = job.judgement
    if j is None:
        lines.append("No verdict was produced for this run.")
    else:
        lines.append(f"Judged verdict: **{j.verdict}**")
        if job.verdict_claimed and job.verdict_claimed != j.verdict:
            lines.append(f"The script claimed: {job.verdict_claimed}")
        if j.reasons:
            lines += ["", "Reasons:", ""] + [f"- {_cell(x)}" for x in j.reasons]
        if j.rows:
            lines += [""] + _table(
                ["Id", "Quantity", "Rule", "Measured (\u00b1 2s)", "Status"],
                [
                    [
                        r.id,
                        r.quantity,
                        r.rule,
                        _with_error(r.measured, r.stderr),
                        r.status.replace("_", " "),
                    ]
                    for r in j.rows
                ],
            )
        for c in j.controls:
            ok = "passed" if c.passed else "failed"
            lines.append("")
            lines.append(
                f"Control {_cell(c.name)}: measured {_num(c.measured)} vs known "
                f"{_num(c.known)} (tolerance {_num(c.tol, 3)}), {ok}."
            )
    lines.append("")

    lines += ["## Open choices and decisions", ""]
    if not rep.choices and not rep.extra_decisions:
        lines.append("The spec lists no open choices.")
    for k, c in enumerate(rep.choices, 1):
        lines.append(f"- {c.id} {_cell(c.question)}")
        if c.decided:
            lines.append(f"  - D{k} {_cell(c.choice)}: {_cell(c.reason)}")
        else:
            lines.append(f"  - D{k} undecided")
    if rep.extra_decisions:
        lines += ["", "Extra decisions (no matching open choice):", ""]
        lines += [f"- {c.id}: {_cell(c.choice)}: {_cell(c.reason)}" for c in rep.extra_decisions]
    lines.append("")

    lines += ["## Deviations", ""]
    if not rep.deviations:
        lines.append("None recorded.")
    for d in rep.deviations:
        label = "comparable" if d.comparable else "not comparable"
        lines.append(f"- {_cell(d.text)} ({label}): {_cell(d.reason)}")
    lines.append("")

    lines += [
        "## Reproduce",
        "",
        f"Job id: `{job.id}`. The simulation script is in the Code tab of the job page.",
        "",
    ]
    return "\n".join(lines)
