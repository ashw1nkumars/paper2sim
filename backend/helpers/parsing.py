"""Pure text-parsing helpers for the pipeline: pull code out of an LLM response,
parse the analysis JSON (including its frozen-spec checks), and read the verdict a
script claimed. The claimed verdict is never the final one; see services/gate.py."""

from __future__ import annotations

import json
import math
import re

from models.job import (
    Analysis,
    Check,
    ExecutionResult,
    FigureComponent,
    FigureGroup,
    FigureRelation,
    FigureSpec,
    OpenChoice,
    ReportedNumber,
)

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


_FIGURE_KINDS = {"input", "process", "model", "output", "data", "check"}


def _text(v: object) -> str:
    return "" if v is None else str(v).strip()


def _parse_component(raw: object, index: int) -> FigureComponent | None:
    if not isinstance(raw, dict):
        return None
    kind = _text(raw.get("kind")).lower()
    return FigureComponent(
        id=_text(raw.get("id")) or f"c{index + 1}",
        label=_text(raw.get("label")),
        kind=kind if kind in _FIGURE_KINDS else "process",  # type: ignore[arg-type]
        group=_text(raw.get("group")) or None,
        quote=_text(raw.get("quote")),
    )


def _parse_relation(raw: object, _index: int) -> FigureRelation | None:
    if not isinstance(raw, dict):
        return None
    return FigureRelation(
        source=_text(raw.get("from")), target=_text(raw.get("to")), label=_text(raw.get("label"))
    )


def _parse_group(raw: object, index: int) -> FigureGroup | None:
    if not isinstance(raw, dict):
        return None
    return FigureGroup(id=_text(raw.get("id")) or f"g{index + 1}", label=_text(raw.get("label")))


def parse_figure(text: str) -> FigureSpec:
    """Parse the figure task's JSON. Anything unusable yields an empty spec for the gate."""
    match = _JSON_OBJECT.search(text)
    if not match:
        return FigureSpec()
    try:
        data = json.loads(match.group(0))
        if not isinstance(data, dict):
            return FigureSpec()
        direction = _text(data.get("direction")).upper()
        return FigureSpec(
            direction="TB" if direction == "TB" else "LR",
            components=_parse_list(data.get("components"), _parse_component),
            relations=_parse_list(data.get("relations"), _parse_relation),
            groups=_parse_list(data.get("groups"), _parse_group),
        )
    except (json.JSONDecodeError, TypeError, AttributeError, ValueError):
        return FigureSpec()


def claimed_verdict(execution: ExecutionResult | None) -> str:
    """The verdict the script itself reported (checks.json first, RESULT_JSON as fallback)."""
    if execution is None:
        return ""
    for source in (execution.checks, execution.result_json):
        if source and source.get("verdict"):
            return str(source["verdict"])
    return ""
