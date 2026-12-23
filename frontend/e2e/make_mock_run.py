"""Run the simulation script that the repo's deterministic mock provider generates.

This is the real output of the app for the offline mock provider: figure_1.png,
figure_2.gif, scene.json and the program's stdout. The Playwright fixtures serve these
files for the 3D, Code and Log tabs. Run from frontend/e2e:  python3 make_mock_run.py
"""

import importlib.util
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).parent
MOCK = HERE.parents[1] / "backend" / "services" / "llm" / "mock.py"
OUT = HERE / "mock-run"

spec = importlib.util.spec_from_file_location("mock_provider", MOCK)
mock = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mock)

OUT.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    Path(tmp, "sim.py").write_text(mock._SIMULATION_CODE)
    t0 = time.time()
    proc = subprocess.run([sys.executable, "sim.py"], cwd=tmp, capture_output=True, text=True, check=True)
    elapsed = round(time.time() - t0, 1)
    for name in ("figure_1.png", "figure_2.gif", "scene.json"):
        (OUT / name).write_bytes(Path(tmp, name).read_bytes())

(OUT / "run.json").write_text(
    json.dumps(
        {
            "code": mock._SIMULATION_CODE,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "duration_seconds": elapsed,
            "analysis": json.loads(mock._ANALYSIS_JSON),
            "summary": mock._SUMMARY,
        },
        indent=2,
    )
)
print("wrote", sorted(p.name for p in OUT.iterdir()), "in", elapsed, "s")
