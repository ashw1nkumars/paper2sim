"""The gate: plain, deterministic code that judges a run against the frozen spec.

The script only makes a claim. The verdict comes from the spec and the measured
numbers alone, with no LLM in the loop."""

from __future__ import annotations

import math
from typing import Any

from models.job import Analysis, Check, CheckRow, ControlRow, Judgement
from services import provenance

_Z = 2.0  # error bars are +/- 2 standard errors
_CONTROL_MAX_REL_TOL = 0.1


def _fnum(v: Any) -> float | None:
    if isinstance(v, bool) or not isinstance(v, int | float):
        return None
    return float(v) if math.isfinite(v) else None


def _fmt(x: float) -> str:
    return f"{x:.3g}"


def _exact(x: float) -> str:
    return f"{x:.6g}"


def _rule(c: Check) -> str:
    if c.kind == "equals":
        return f"= {_exact(c.expected or 0)} \u00b1 {_exact(c.tolerance or 0)}"
    if c.kind == "less_than":
        return f"< {_exact(c.expected or 0)}"
    if c.kind == "greater_than":
        return f"> {_exact(c.expected or 0)}"
    lo, hi = (c.bounds or [0, 0])[:2]
    return f"in [{_exact(lo)}, {_exact(hi)}]"


def _two_sided(m: float, s: float, e: float, t: float) -> str:
    if _Z * s > t:
        return "underpowered"
    d = abs(m - e)
    if d <= t:
        return "pass"
    if d > t + _Z * s:
        return "fail"
    return "borderline"


def _status(c: Check, m: float, s: float) -> str:
    if c.kind == "equals":
        return _two_sided(m, s, c.expected or 0.0, c.tolerance or 0.0)
    if c.kind == "between":
        lo, hi = (c.bounds or [0.0, 0.0])[:2]
        return _two_sided(m, s, (lo + hi) / 2, (hi - lo) / 2)
    e = c.expected or 0.0
    if c.kind == "less_than":
        if m + _Z * s < e:
            return "pass"
        return "fail" if m - _Z * s > e else "borderline"
    if m - _Z * s > e:
        return "pass"
    return "fail" if m + _Z * s < e else "borderline"


def _judge_check(
    c: Check, meas: dict[str, dict[str, Any]], prov: provenance.Provenance
) -> tuple[CheckRow, str | None]:
    row = CheckRow(
        id=c.id, statement=c.statement, quantity=c.quantity, rule=_rule(c), status="not_covered"
    )
    m = meas.get(c.quantity)
    value = _fnum(m.get("value")) if m else None
    if value is None:
        why = "was not measured" if m is None else "was recorded without a finite value"
        return row, f"{c.id} not covered: {c.quantity!r} {why}"

    exact = bool(m.get("exact"))
    stderr = _fnum(m.get("stderr"))
    row.measured = value
    if c.quantity in prov.typed:
        row.flags.append("typed_in")
        line = prov.typed[c.quantity]
        why = f"is typed into the script (line {line}), not measured"
        return row, f"{c.id} not covered: {c.quantity!r} {why}"
    if exact and stderr is not None and stderr != 0:
        # A value that carries an error bar is not exact, whatever the flag says.
        exact = False
        row.flags.append("exact_with_stderr")
    row.stderr = 0.0 if exact else stderr
    if stderr is None and not exact:
        row.flags.append("no_error_bar")
    s = 0.0 if exact or stderr is None else abs(stderr)
    row.status = _status(c, value, s)

    reason: str | None = None
    if row.status == "underpowered":
        reason = f"{c.id} underpowered: 2s = {_fmt(_Z * s)} > tolerance {_fmt(c.tolerance or 0)}"
        if c.kind == "between":
            lo, hi = (c.bounds or [0.0, 0.0])[:2]
            reason = f"{c.id} underpowered: 2s = {_fmt(_Z * s)} > half-width {_fmt((hi - lo) / 2)}"
    elif row.status == "fail":
        reason = f"{c.id} failed: measured {_fmt(value)} vs rule {row.rule}"
    elif row.status == "borderline":
        reason = (
            f"{c.id} borderline: measured {_fmt(value)} \u00b1 {_fmt(_Z * s)} straddles {row.rule}"
        )
    if "no_error_bar" in row.flags:
        extra = f"{c.id} has no error bar (judged with s = 0)"
        reason = f"{reason}; {extra}" if reason else extra
    return row, reason


def _judge_control(raw: dict[str, Any]) -> ControlRow:
    measured, known, tol = (
        _fnum(raw.get("measured")),
        _fnum(raw.get("known")),
        _fnum(raw.get("tol")),
    )
    stderr = _fnum(raw.get("stderr"))
    row = ControlRow(
        name=str(raw.get("name", "")), measured=measured, known=known, tol=tol, stderr=stderr
    )
    if measured is None or known is None or tol is None or tol < 0:
        row.valid = False
        row.flags.append("incomplete")
        return row
    if known != 0 and tol > _CONTROL_MAX_REL_TOL * abs(known):
        row.valid = False
        row.flags.append("too_loose")
    if known == 0:
        row.flags.append("absolute tolerance")
    s = abs(stderr) if stderr is not None else 0.0
    row.passed = abs(measured - known) <= tol and _Z * s <= tol
    return row


def _flag_repeats(controls: list[ControlRow], rows: list[CheckRow]) -> None:
    # A control that reports a check's own measurement is not an independent known answer.
    for c in controls:
        if c.measured is None or c.measured == 0:
            continue
        for r in rows:
            if r.measured is not None and math.isclose(c.measured, r.measured, rel_tol=1e-9):
                c.valid = False
                c.flags.append(f"repeats {r.id}")
                break


def judge(
    analysis: Analysis, checks_json: dict[str, Any] | None, code: str | None = None
) -> Judgement:
    j = Judgement()
    prov = provenance.scan(code)
    if not analysis.checks:
        j.reasons.append("the spec has no checks")
        return j
    data = checks_json or {}
    meas = {str(m.get("name")): m for m in data.get("measurements") or [] if isinstance(m, dict)}
    if checks_json is None:
        j.reasons.append("no checks.json was produced")

    check_reasons: list[tuple[str, str]] = []  # (status, reason)
    for c in analysis.checks:
        row, reason = _judge_check(c, meas, prov)
        j.rows.append(row)
        if reason:
            check_reasons.append((row.status, reason))

    j.controls = [_judge_control(c) for c in data.get("controls") or [] if isinstance(c, dict)]
    for c in j.controls:
        if c.name in prov.control_typed:
            c.valid = False
            c.flags.append("typed_in")
        elif c.name in prov.control_copies_known:
            c.valid = False
            c.flags.append("copies_known")
        elif c.name in prov.control_cancels:
            c.valid = False
            c.flags.append("cancels_itself")
    _flag_repeats(j.controls, j.rows)
    control_reasons: list[str] = []
    for c in j.controls:
        repeat = next((f for f in c.flags if f.startswith("repeats ")), None)
        if repeat:
            control_reasons.append(
                f"control {c.name} {repeat}'s measurement, so it is not an independent known answer"
            )
        elif "typed_in" in c.flags:
            line = prov.control_typed[c.name]
            control_reasons.append(
                f"control {c.name} is typed into the script (line {line}), not measured"
            )
        elif "copies_known" in c.flags:
            line = prov.control_copies_known[c.name]
            control_reasons.append(
                f"control {c.name} passes its known value as the measurement (line {line})"
            )
        elif "cancels_itself" in c.flags:
            line = prov.control_cancels[c.name]
            control_reasons.append(
                f"control {c.name} subtracts or divides a value by itself (line {line}), "
                "so it cannot fail"
            )

        elif "too_loose" in c.flags:
            control_reasons.append(
                f"control {c.name} too loose: tolerance > 10% of the known value"
            )
        elif "incomplete" in c.flags:
            control_reasons.append(f"control {c.name} is incomplete")
        elif not c.passed:
            s = abs(c.stderr or 0.0)
            if _Z * s > (c.tol or 0.0):
                why = f"2s = {_fmt(_Z * s)} > tolerance {_fmt(c.tol or 0)}"
            else:
                why = f"measured {_fmt(c.measured or 0)} vs known {_fmt(c.known or 0)}"
            control_reasons.append(f"control {c.name} failed: {why}")
    control_ok = any(c.valid and c.passed for c in j.controls)
    if not j.controls:
        control_reasons.append("no control recorded")
    elif not control_ok and not control_reasons:
        control_reasons.append("no valid control passed")

    blockers = [
        f"the script says its data is not measured (line {n}: {t!r})" for n, t in prov.fake_comments
    ]
    blockers += [
        f"the run says its setup is not comparable with the paper: {d.get('text', '')!r}"
        for d in data.get("deviations") or []
        if isinstance(d, dict) and not d.get("comparable", False)
    ]
    statuses = [r.status for r in j.rows]
    if blockers:
        j.verdict = "inconclusive"
        j.reasons += blockers + [r for _, r in check_reasons] + control_reasons
    elif control_ok and "fail" in statuses:
        j.verdict = "refuted"
        j.reasons += [r for st, r in check_reasons if st == "fail"]
    elif control_ok and all(st == "pass" for st in statuses):
        j.verdict = "supported"
        j.reasons += [r for _, r in check_reasons]  # only no-error-bar notes can remain
    else:
        j.verdict = "inconclusive"
        j.reasons += [r for _, r in check_reasons] + control_reasons
    return j


def preflight(
    analysis: Analysis, checks_json: dict[str, Any] | None, code: str | None = None
) -> list[str]:
    """What a run still owes the gate. Empty means the run can be judged."""
    if checks_json is None:
        return [
            "No checks.json was written. Import p2s, record measurements with p2s.measure "
            "and p2s.control, and end the script with p2s.finish(verdict, explanation)."
        ]
    problems: list[str] = []
    measured = {m.get("name") for m in checks_json.get("measurements") or [] if isinstance(m, dict)}
    missing = [c.quantity for c in analysis.checks if c.quantity not in measured]
    if missing:
        names = ", ".join(repr(q) for q in missing)
        problems.append(
            f"These spec quantities were not measured: {names}. Call "
            "p2s.measure(<exact quantity string>, value, stderr=...) for each."
        )
    wanted = {r.quantity for r in analysis.reported_numbers if r.quantity.strip()}
    unmeasured = sorted(q for q in wanted - measured - {c.quantity for c in analysis.checks})
    if unmeasured:
        names = ", ".join(repr(q) for q in unmeasured)
        problems.append(
            f"These reported-number quantities were not measured: {names}. Call "
            "p2s.measure(<exact quantity string>, value, stderr=...) for each."
        )
    decided = {d.get("id") for d in checks_json.get("decisions") or [] if isinstance(d, dict)}
    undecided = [u.id for u in analysis.open_choices if u.id not in decided]
    if undecided:
        problems.append(
            f"These open choices were not decided: {', '.join(undecided)}. Call "
            "p2s.decide(<choice id>, choice, reason) for each."
        )
    if not checks_json.get("controls"):
        problems.append(
            "No p2s.control was recorded. Run the same code on a case with a known answer "
            "(the control hint) and call p2s.control(name, measured, known, tol, stderr)."
        )
    if checks_json.get("verdict") is None:
        problems.append(
            "p2s.finish(verdict, explanation) was never called (or the script crashed)."
        )
    prov = provenance.scan(code)
    typed = sorted(
        set(prov.typed)
        | set(prov.control_typed)
        | set(prov.control_copies_known)
        | set(prov.control_cancels)
    )
    if typed or prov.fake_comments:
        what = ", ".join(repr(t) for t in typed) or "some values"
        problems.append(
            f"{what} are typed into the script or copied from the known answer instead of "
            "measured. Compute every recorded value from the simulation in this script, with "
            "its real error bar. If the simulation cannot settle a check in time, record what "
            "it did measure: an inconclusive verdict is acceptable, an invented number is not."
        )
    return problems
