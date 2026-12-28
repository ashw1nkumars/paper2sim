"""Solids in scene.json: meshing with the v3d CLI (skipped without the binary)."""

import json
import os
import shutil
from pathlib import Path

import pytest

from core.config import get_settings
from models.job import ExecutionResult
from services import solids
from services.llm.mock import _ANALYSIS_JSON  # noqa: F401 - keeps mock import side effects aligned

OCTANT = "(sphere(r=1) |> at(0, 0, -1)) & (box(1, 1, 1) |> at(0.5, 0.5, 0))"

_have_v3d = shutil.which(os.environ.get("V3D_BIN") or "v3d") is not None
needs_v3d = pytest.mark.skipif(not _have_v3d, reason="the v3d binary is not available")


def _scene(job_id: str, objects: list[dict]) -> ExecutionResult:
    base = Path(get_settings().artifacts_dir)
    run_dir = base / job_id / "run_1"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "scene.json").write_text(
        json.dumps({"type": "scene3d", "objects": objects}), encoding="utf-8"
    )
    return ExecutionResult(returncode=0, scene=f"{job_id}/run_1/scene.json")


def _solid(src: str, center=(0, 0, 0)) -> dict:
    return {"kind": "solid", "v3d": src, "center": list(center)}


def _resolved(ex: ExecutionResult) -> list[dict]:
    path = Path(get_settings().artifacts_dir) / ex.scene
    return [o for o in json.loads(path.read_text())["objects"] if o["kind"] == "solid"]


def test_missing_binary_keeps_solids_with_an_error(monkeypatch):
    monkeypatch.setattr(get_settings(), "v3d_bin", "/nonexistent/v3d")
    ex = _scene("s_missing", [_solid(OCTANT)])
    solids.resolve_scene("s_missing", ex)
    assert ex.scene.endswith("scene.resolved.json")
    (obj,) = _resolved(ex)
    assert obj["error"] == solids.NOT_INSTALLED
    assert "glb" not in obj


def test_scene_without_solids_is_untouched():
    ex = _scene("s_none", [{"kind": "points", "points": [[0, 0, 0]]}])
    solids.resolve_scene("s_none", ex)
    assert ex.scene.endswith("scene.json") and not ex.scene.endswith("resolved.json")


@pytest.mark.v3d
def test_oversized_source_is_rejected():
    ex = _scene("s_long", [_solid("sphere(r=1)" + " " * solids.MAX_SOURCE_CHARS)])
    solids.resolve_scene("s_long", ex)
    if _have_v3d:
        assert "limit" in _resolved(ex)[0]["error"]


@pytest.mark.v3d
@needs_v3d
def test_octant_meshes_to_glb():
    ex = _scene("s_octant", [_solid(OCTANT, (0.5, 0.5, 0.5))])
    solids.resolve_scene("s_octant", ex)
    (obj,) = _resolved(ex)
    assert "error" not in obj, obj
    glb = Path(get_settings().artifacts_dir) / obj["glb"]
    assert glb.read_bytes()[:4] == b"glTF"
    assert all(abs(v) < 0.01 for v in obj["offset"])
    assert obj["stats"]["volume"] == pytest.approx(0.524, abs=0.02)
    assert obj["stats"]["watertight"] is True
    assert obj["bounds"]["min"] == pytest.approx([0, 0, 0], abs=0.01)
    assert obj["bounds"]["max"] == pytest.approx([1, 1, 1], abs=0.01)


@pytest.mark.v3d
@needs_v3d
def test_bad_source_records_a_diagnostic():
    ex = _scene("s_bad", [_solid("sphere(radius=1)")])
    solids.resolve_scene("s_bad", ex)
    (obj,) = _resolved(ex)
    assert "line 1:8" in obj["error"] and "glb" not in obj


@pytest.mark.v3d
@needs_v3d
def test_centred_sphere_offset():
    ex = _scene("s_sphere", [_solid("sphere(r=2)", (0, 0, 0))])
    solids.resolve_scene("s_sphere", ex)
    (obj,) = _resolved(ex)
    assert obj["offset"] == pytest.approx([0, 0, -2], abs=0.05)


@pytest.mark.v3d
@needs_v3d
def test_only_four_solids_are_kept():
    ex = _scene("s_many", [_solid("sphere(r=1)", (i, 0, 0)) for i in range(6)])
    solids.resolve_scene("s_many", ex)
    assert len(_resolved(ex)) == solids.MAX_SOLIDS
    scene = json.loads((Path(get_settings().artifacts_dir) / ex.scene).read_text())
    assert "ignored" in scene["notes"][0]
