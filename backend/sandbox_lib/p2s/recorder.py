"""Collects measurements and controls and writes checks.json in the cwd."""

from __future__ import annotations

import atexit
import json
import math
from typing import Any

SCHEMA_VERSION = 2
CHECKS_FILE = "checks.json"

_measurements: list[dict[str, Any]] = []
_controls: list[dict[str, Any]] = []
_decisions: list[dict[str, str]] = []
_deviations: list[dict[str, Any]] = []
_final: dict[str, Any] = {"verdict": None, "explanation": ""}
_finished = False


def _num(value: Any, note_into: list[str], label: str) -> float | None:
    """Coerce numpy/mpmath/int scalars to float. NaN and inf become None with a note."""
    if value is None:
        return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        note_into.append(f"{label} was not a number ({type(value).__name__}); recorded as null")
        return None
    if not math.isfinite(out):
        note_into.append(f"{label} was {out}; recorded as null")
        return None
    return out


def measure(name: str, value: Any, stderr: Any = None, exact: bool = False) -> None:
    """Record a measurement. Use the spec check's quantity string as ``name``.

    Pass ``stderr`` for anything stochastic, or ``exact=True`` for a deterministic value.
    Recording the same name twice keeps the latest."""
    notes: list[str] = []
    row: dict[str, Any] = {
        "name": str(name),
        "value": _num(value, notes, "value"),
        "stderr": _num(stderr, notes, "stderr"),
        "exact": bool(exact),
    }
    if notes:
        row["note"] = "; ".join(notes)
    _measurements[:] = [m for m in _measurements if m["name"] != row["name"]]
    _measurements.append(row)


def control(name: str, measured: Any, known: Any, tol: Any, stderr: Any = None) -> None:
    """Record a positive control: the same code run on a case with a known answer."""
    notes: list[str] = []
    row: dict[str, Any] = {
        "name": str(name),
        "measured": _num(measured, notes, "measured"),
        "known": _num(known, notes, "known"),
        "tol": _num(tol, notes, "tol"),
        "stderr": _num(stderr, notes, "stderr"),
    }
    if notes:
        row["note"] = "; ".join(notes)
    _controls[:] = [c for c in _controls if c["name"] != row["name"]]
    _controls.append(row)


def decide(choice_id: str, choice: str, reason: str) -> None:
    """Record the decision taken for an open choice (U1, U2, ...). Latest wins per id."""
    row = {"id": str(choice_id), "choice": str(choice), "reason": str(reason)}
    _decisions[:] = [d for d in _decisions if d["id"] != row["id"]]
    _decisions.append(row)


def deviation(text: str, reason: str, comparable: bool = False) -> None:
    """Record a deliberate departure from the paper.

    comparable=False means the affected numbers should not be compared with the paper."""
    _deviations.append({"text": str(text), "reason": str(reason), "comparable": bool(comparable)})


def snapshot() -> dict[str, Any]:
    return {
        "version": SCHEMA_VERSION,
        "measurements": list(_measurements),
        "controls": list(_controls),
        "decisions": list(_decisions),
        "deviations": list(_deviations),
        "verdict": _final["verdict"],
        "explanation": _final["explanation"],
    }


def _write() -> None:
    try:
        with open(CHECKS_FILE, "w", encoding="utf-8") as fh:
            json.dump(snapshot(), fh)
    except OSError:
        pass


_VERDICTS = ("supported", "refuted", "inconclusive")


def _verdict(value: Any) -> str:
    if isinstance(value, bool):
        return "supported" if value else "refuted"
    text = str(value).strip().lower()
    return text if text in _VERDICTS else "inconclusive"


def finish(verdict: str, explanation: str = "") -> None:
    """Write checks.json and print the legacy final RESULT_JSON line.

    The claim is one of supported, refuted, inconclusive; True/False map to the first two
    and anything else becomes inconclusive."""
    global _finished
    _final["verdict"] = _verdict(verdict)
    _final["explanation"] = str(explanation)
    _finished = True
    _write()
    metrics = {m["name"]: m["value"] for m in _measurements}
    line = {"metrics": metrics, "verdict": _final["verdict"], "explanation": _final["explanation"]}
    print("RESULT_JSON: " + json.dumps(line), flush=True)


def _at_exit() -> None:
    # Partial measurements survive a script that never reached finish().
    if not _finished and (_measurements or _controls or _decisions or _deviations):
        _write()


def reset() -> None:
    """Clear all state (for tests)."""
    global _finished
    _measurements.clear()
    _controls.clear()
    _decisions.clear()
    _deviations.clear()
    _final.update(verdict=None, explanation="")
    _finished = False


atexit.register(_at_exit)
