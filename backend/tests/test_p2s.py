"""p2s on planted truth, plus the checks.json contract."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import p2s
import pytest
from p2s import recorder

LIB = str(Path(__file__).resolve().parents[1] / "sandbox_lib")


@pytest.fixture(autouse=True)
def _clean(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    recorder.reset()
    yield
    recorder.reset()


def test_mc_mean_interval_covers_true_mean():
    rng = np.random.default_rng(7)
    covered = 0
    for _ in range(200):
        m, se = p2s.mc_mean(rng.normal(2.0, 3.0, 400))
        covered += abs(m - 2.0) <= 2 * se
    assert covered / 200 > 0.9  # nominal 95%


def test_fit_power_law_recovers_planted_exponent():
    rng = np.random.default_rng(1)
    x = np.logspace(1, 4, 15)
    y = 3.0 * x**-0.5 * np.exp(rng.normal(0, 0.03, x.size))
    k, se = p2s.fit_power_law(x, y, seed=3)
    assert abs(k + 0.5) <= 2 * se
    assert 0 < se < 0.05


def test_fit_power_law_rejects_bad_input():
    with pytest.raises(ValueError):
        p2s.fit_power_law([1, 2], [1, 2])
    with pytest.raises(ValueError):
        p2s.fit_power_law([1, 2, 3], [1, -2, 3])


def test_finish_writes_checks_json_and_legacy_line(capsys):
    p2s.measure("a", np.float64(1.5), stderr=np.float32(0.25))
    p2s.measure("b", 2, exact=True)
    p2s.control("c", np.int64(3), known=3.0, tol=0.1)
    p2s.finish("supported", "ok")
    data = json.loads(Path("checks.json").read_text())
    assert data["version"] == 2
    assert data["decisions"] == [] and data["deviations"] == []
    assert data["measurements"][0] == {"name": "a", "value": 1.5, "stderr": 0.25, "exact": False}
    assert data["measurements"][1]["exact"] is True
    assert data["controls"][0]["measured"] == 3.0
    assert data["verdict"] == "supported"
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert last.startswith("RESULT_JSON: ")
    legacy = json.loads(last[len("RESULT_JSON: ") :])
    assert legacy["metrics"] == {"a": 1.5, "b": 2.0}
    assert legacy["verdict"] == "supported"


def test_nan_and_inf_become_null_with_note():
    p2s.measure("x", float("nan"), stderr=float("inf"))
    p2s.finish("inconclusive", "")
    row = json.loads(Path("checks.json").read_text())["measurements"][0]
    assert row["value"] is None and row["stderr"] is None
    assert "recorded as null" in row["note"]


def test_non_numeric_value_is_null_not_a_crash():
    p2s.measure("x", "about 3", stderr=[1, 2])
    p2s.finish("inconclusive", "")
    row = json.loads(Path("checks.json").read_text())["measurements"][0]
    assert row["value"] is None and row["stderr"] is None
    assert "not a number" in row["note"]


def test_remeasure_keeps_latest():
    p2s.measure("x", 1.0)
    p2s.measure("x", 2.0)
    p2s.finish("supported", "")
    rows = json.loads(Path("checks.json").read_text())["measurements"]
    assert [r["value"] for r in rows] == [2.0]


def test_exact_helpers():
    import mpmath

    assert abs(float(p2s.exact.value("pi", digits=30)) - np.pi) < 1e-15
    area = p2s.exact.integrate(lambda t: mpmath.sqrt(1 - t**2), 0, 1)
    assert abs(float(area) - np.pi / 4) < 1e-15
    basel = p2s.exact.nsum(lambda n: 1 / n**2)
    assert abs(float(basel) - np.pi**2 / 6) < 1e-15
    with pytest.raises(KeyError):
        p2s.exact.value("nope")


def test_atexit_keeps_partial_measurements(tmp_path):
    script = (
        f"import sys\nsys.path.insert(0, {LIB!r})\nimport p2s\n"
        "p2s.measure('q', 1.0, exact=True)\n"
    )
    (tmp_path / "s.py").write_text(script)
    subprocess.run([sys.executable, "-I", "s.py"], cwd=tmp_path, check=True)
    data = json.loads((tmp_path / "checks.json").read_text())
    assert data["verdict"] is None
    assert data["measurements"][0]["name"] == "q"


def test_decide_latest_wins_and_deviation_recorded():
    p2s.decide("U1", "N = 10", "first")
    p2s.decide("U2", "3D", "why")
    p2s.decide("U1", "N = 1000", "second")
    p2s.deviation("3D instead of 2D", "cheaper", comparable=True)
    p2s.deviation("other seed", "none")
    p2s.finish("supported", "ok")
    data = json.loads(Path("checks.json").read_text())
    assert data["version"] == 2
    assert data["decisions"] == [
        {"id": "U2", "choice": "3D", "reason": "why"},
        {"id": "U1", "choice": "N = 1000", "reason": "second"},
    ]
    assert data["deviations"] == [
        {"text": "3D instead of 2D", "reason": "cheaper", "comparable": True},
        {"text": "other seed", "reason": "none", "comparable": False},
    ]


def test_atexit_keeps_decisions_without_measurements(tmp_path):
    script = f"import sys\nsys.path.insert(0, {LIB!r})\nimport p2s\n" "p2s.decide('U1', 'a', 'b')\n"
    (tmp_path / "s.py").write_text(script)
    subprocess.run([sys.executable, "-I", "s.py"], cwd=tmp_path, check=True)
    data = json.loads((tmp_path / "checks.json").read_text())
    assert data["decisions"][0]["id"] == "U1"


@pytest.mark.parametrize(
    "given, stored",
    [(True, "supported"), (False, "refuted"), (" Refuted ", "refuted"), ("maybe", "inconclusive")],
)
def test_finish_normalises_the_claimed_verdict(given, stored):
    p2s.finish(given, "")
    assert json.loads(Path("checks.json").read_text())["verdict"] == stored
