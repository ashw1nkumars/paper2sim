"""Pure text-parsing helpers for the pipeline: pull code out of an LLM response,
parse the analysis JSON (including its frozen-spec checks), and read the verdict a
script claimed. The claimed verdict is never the final one; see services/gate.py."""

from __future__ import annotations

import json
import math
import re

from models.job import Analysis, Check, ExecutionResult, OpenChoice, ReportedNumber

_CODE_FENCE = re.compile(r"```(?:python)?\s*\n?(.*?)```", re.DOTALL)
_CODE_FENCE_OPEN = re.compile(r"```(?:python)?\s*\n(.*)", re.DOTALL)
_JSON_OBJECT = re.compile(r"\{.*\}", re.DOTALL)


def extract_code(text: str) -> str:
    match = _CODE_FENCE.search(text)
    if match:
        return match.group(1).strip()
    # Tolerate a truncated response whose closing fence is missing.
    match = _CODE_FENCE_OPEN.search(text)
    if match:
        return match.group(1).strip()
    return text.strip()


def _float(v: object) -> float | None:
    if isinstance(v, bool) or not isinstance(v, int | float):
        return None
    return float(v) if math.isfinite(v) else None


def _parse_check(raw: object, index: int) -> Check | None:
    if not isinstance(raw, dict):
        return None
    bounds = raw.get("bounds")
    parsed_bounds = None
    if isinstance(bounds, list) and len(bounds) == 2:
        lo, hi = _float(bounds[0]), _float(bounds[1])
        if lo is not None and hi is not None:
            parsed_bounds = [lo, hi]
    return Check(
        id=str(raw.get("id") or f"C{index + 1}").strip(),
        statement=str(raw.get("statement", "")).strip(),
        quantity=str(raw.get("quantity", "")).strip(),
        kind=str(raw.get("kind", "equals")).strip().lower(),
        expected=_float(raw.get("expected")),
        tolerance=_float(raw.get("tolerance")),
        bounds=parsed_bounds,
        null_value=_float(raw.get("null_value")),
        quote=str(raw.get("quote", "")).strip(),
    )


def _parse_reported(raw: object, index: int) -> ReportedNumber | None:
    if not isinstance(raw, dict):
        return None
    value = _float(raw.get("value"))
    if value is None:
        return None
    return ReportedNumber(
        id=str(raw.get("id") or f"R{index + 1}").strip(),
        quantity=str(raw.get("quantity", "")).strip(),
        value=value,
        unit=str(raw.get("unit", "") or "").strip(),
        tolerance=_float(raw.get("tolerance")),
        where=str(raw.get("where", "") or "").strip(),
        quote=str(raw.get("quote", "") or "").strip(),
    )


def _parse_choice(raw: object, index: int) -> OpenChoice | None:
    if not isinstance(raw, dict):
        return None
    return OpenChoice(
        id=str(raw.get("id") or f"U{index + 1}").strip(),
        question=str(raw.get("question", "")).strip(),
        quote=str(raw.get("quote", "") or "").strip(),
    )


def _parse_list(raw: object, parser) -> list:
    items = raw if isinstance(raw, list) else []
    return [x for i, item in enumerate(items) if (x := parser(item, i)) is not None]


def parse_analysis(text: str) -> Analysis:
    match = _JSON_OBJECT.search(text)
    if match:
        try:
            data = json.loads(match.group(0))
            raw_checks = data.get("checks")
            checks = [
                c
                for i, raw in enumerate(raw_checks if isinstance(raw_checks, list) else [])
                if (c := _parse_check(raw, i)) is not None
            ]
            return Analysis(
                claim=str(data.get("claim", "")).strip(),
                why_it_matters=str(data.get("why_it_matters", "")).strip(),
                simulation_plan=str(data.get("simulation_plan", "")).strip(),
                checks=checks,
                control_hint=str(data.get("control_hint", "")).strip(),
                reported_numbers=_parse_list(data.get("reported_numbers"), _parse_reported),
                open_choices=_parse_list(data.get("open_choices"), _parse_choice),
            )
        except (json.JSONDecodeError, TypeError, AttributeError):
            pass
    # Fall back to using the raw text as the claim so the pipeline still proceeds.
    return Analysis(claim=text.strip()[:500])


def claimed_verdict(execution: ExecutionResult | None) -> str:
    """The verdict the script itself reported (checks.json first, RESULT_JSON as fallback)."""
    if execution is None:
        return ""
    for source in (execution.checks, execution.result_json):
        if source and source.get("verdict"):
            return str(source["verdict"])
    return ""
