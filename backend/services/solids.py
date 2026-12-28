"""Mesh the solids a simulation describes in scene.json, using the v3d CLI.

The sandbox never runs v3d; the worker does, after the run. Each solid's source is
validated and meshed to a GLB (v3d checks every mesh is a closed manifold). The
result is written to scene.resolved.json and ExecutionResult.scene points at it.

v3d works in mm with Z up, and the GLB's root node rotates and scales into glTF
conventions. The viewer ignores that node and reads raw vertices, so scene units
equal v3d units and the axes match the point clouds. Nothing here raises.
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
from pathlib import Path
from typing import Any

from core.config import get_settings
from models.job import ExecutionResult

MAX_SOLIDS = 4
MAX_SOURCE_CHARS = 4000
CALL_TIMEOUT = 20
PROBE_RESOLUTIONS = (100, 10, 1, 0.1, 0.01)
GRID = 64  # export resolution = longest side / GRID
NOT_INSTALLED = "solids need the v3d binary on the worker; not installed"


class _Failed(Exception):
    """A solid that cannot be meshed; the message is shown in the viewer."""


def _bin() -> str | None:
    return shutil.which(get_settings().v3d_bin)


def _run(binary: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            [binary, *args],
            capture_output=True,
            text=True,
            timeout=CALL_TIMEOUT,
            env={"PATH": "/usr/local/bin:/usr/bin:/bin"},
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise _Failed(f"v3d timed out after {CALL_TIMEOUT}s") from exc


def _diagnostics(stdout: str) -> str | None:
    try:
        items = json.loads(stdout)
    except ValueError:
        return None
    if not isinstance(items, list) or not items:
        return None
    parts = []
    for d in items[:3]:
        text = f"{d.get('message', 'error')} (line {d.get('line')}:{d.get('column')})"
        if d.get("hint"):
            text += f" - {d['hint']}"
        parts.append(text)
    return "; ".join(parts)


def _eval(binary: str, src: Path, resolution: float) -> dict[str, Any] | None:
    proc = _run(binary, ["eval", str(src), "--json", "--resolution", str(resolution)])
    if proc.returncode != 0:
        return None
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        return None
    return data if isinstance(data, dict) and "bbox" in data else None


def _center(value: Any) -> list[float] | None:
    if (
        isinstance(value, list)
        and len(value) == 3
        and all(isinstance(v, int | float) and math.isfinite(v) for v in value)
    ):
        return [float(v) for v in value]
    return None


def _mesh(binary: str, run_dir: Path, base: Path, k: int, obj: dict[str, Any]) -> None:
    source = obj.get("v3d")
    if not isinstance(source, str) or not source.strip():
        raise _Failed("the solid has no v3d source")
    if len(source) > MAX_SOURCE_CHARS:
        raise _Failed(f"the v3d source is {len(source)} chars; the limit is {MAX_SOURCE_CHARS}")

    src = run_dir / f"solid_{k}.v3d"
    src.write_text(source, encoding="utf-8")

    checked = _run(binary, ["check", str(src), "--json"])
    if checked.returncode != 0:
        why = _diagnostics(checked.stdout) or checked.stderr.strip()[:300]
        raise _Failed(why or "check failed")

    probe = next((m for r in PROBE_RESOLUTIONS if (m := _eval(binary, src, r))), None)
    if probe is None:
        raise _Failed("the part is empty: there is no volume to mesh")
    longest = max(probe["bbox"]["size"])
    if not longest or longest <= 0:
        raise _Failed("the part has no extent")
    resolution = longest / GRID

    glb = run_dir / f"solid_{k}.glb"
    exported = _run(binary, ["export", str(src), "-o", str(glb), "--resolution", str(resolution)])
    if exported.returncode != 0 or not glb.is_file():
        raise _Failed(exported.stderr.strip()[:300] or "export failed")
    final = _eval(binary, src, resolution) or probe

    lo, hi = final["bbox"]["min"], final["bbox"]["max"]
    mid = [(a + b) / 2 for a, b in zip(lo, hi, strict=True)]
    center = _center(obj.get("center")) or mid
    obj["glb"] = str(glb.relative_to(base))
    obj["offset"] = [round(c - m, 6) for c, m in zip(center, mid, strict=True)]
    obj["bounds"] = {  # in scene coordinates, so the viewer can frame the scene
        "min": [round(v + o, 6) for v, o in zip(lo, obj["offset"], strict=True)],
        "max": [round(v + o, 6) for v, o in zip(hi, obj["offset"], strict=True)],
    }
    obj["stats"] = {
        "volume": final.get("volume_mm3"),
        "surface_area": final.get("surface_area_mm2"),
        "triangles": final.get("triangles"),
        "watertight": final.get("watertight"),
    }


def resolve_scene(job_id: str, execution: ExecutionResult) -> None:
    """Mesh the scene's solids and repoint execution.scene at scene.resolved.json."""
    try:
        base = Path(get_settings().artifacts_dir)
        if not execution.scene:
            return
        scene_file = base / execution.scene
        scene = json.loads(scene_file.read_text(encoding="utf-8"))
        objects = scene.get("objects") if isinstance(scene, dict) else None
        if not isinstance(objects, list):
            return
        solids = [o for o in objects if isinstance(o, dict) and o.get("kind") == "solid"]
        if not solids:
            return

        keep = solids[:MAX_SOLIDS]
        if len(solids) > MAX_SOLIDS:
            scene["notes"] = [
                f"only the first {MAX_SOLIDS} solids are meshed; {len(solids) - MAX_SOLIDS} ignored"
            ]
            dropped = {id(o) for o in solids[MAX_SOLIDS:]}
            objects[:] = [o for o in objects if id(o) not in dropped]

        binary = _bin()
        run_dir = scene_file.parent
        for k, obj in enumerate(keep):
            if binary is None:
                obj["error"] = NOT_INSTALLED
                continue
            try:
                _mesh(binary, run_dir, base, k, obj)
            except _Failed as exc:
                obj["error"] = str(exc)
            except Exception as exc:  # noqa: BLE001 - a solid must never fail the job
                obj["error"] = f"{type(exc).__name__}: {exc}"

        resolved = scene_file.with_name("scene.resolved.json")
        resolved.write_text(json.dumps(scene), encoding="utf-8")
        execution.scene = str(resolved.relative_to(base))
    except Exception:  # noqa: BLE001 - solids are optional
        return
