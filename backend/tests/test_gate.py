"""The gate decides the verdict from the frozen spec and the numbers, never from the script."""

from models.job import Analysis, Check
from services.gate import judge, preflight


def spec(*checks: Check) -> Analysis:
    return Analysis(claim="c", checks=list(checks), control_hint="h")


C1 = Check(id="C1", quantity="k", kind="equals", expected=-0.5, tolerance=0.15, null_value=0.0)


def m(name, value, stderr=None, exact=False):
    return {"name": name, "value": value, "stderr": stderr, "exact": exact}


def ctl(measured=1.0, known=1.0, tol=0.05, stderr=None, name="K"):
    return {"name": name, "measured": measured, "known": known, "tol": tol, "stderr": stderr}


def data(measurements, controls=None, verdict="supported"):
    return {
        "measurements": measurements,
        "controls": controls if controls is not None else [ctl()],
        "verdict": verdict,
    }


def test_supported_when_check_and_control_pass():
    j = judge(spec(C1), data([m("k", -0.49, 0.01)]))
    assert j.verdict == "supported" and j.reasons == []
    assert j.rows[0].status == "pass" and j.controls[0].passed


def test_script_claims_supported_but_check_fails_is_refuted():
    j = judge(spec(C1), data([m("k", 0.0, 0.01)], verdict="supported"))
    assert j.rows[0].status == "fail"
    assert j.verdict == "refuted"
    assert any("C1 failed" in r for r in j.reasons)


def test_missing_control_is_inconclusive():
    j = judge(spec(C1), data([m("k", -0.5, 0.01)], controls=[]))
    assert j.verdict == "inconclusive"
    assert "no control recorded" in j.reasons


def test_failing_check_without_valid_control_is_not_refuted():
    j = judge(spec(C1), data([m("k", 0.0, 0.01)], controls=[]))
    assert j.verdict == "inconclusive"


def test_underpowered_is_inconclusive_with_reason():
    j = judge(spec(C1), data([m("k", -0.5, 0.155)]))
    assert j.rows[0].status == "underpowered"
    assert j.verdict == "inconclusive"
    assert any("C1 underpowered: 2s = 0.31 > tolerance 0.15" in r for r in j.reasons)


def test_borderline():
    j = judge(spec(C1), data([m("k", -0.36, 0.03)]))  # d = 0.14 <= t
    assert j.rows[0].status == "pass"
    j = judge(spec(C1), data([m("k", -0.34, 0.03)]))  # t < d = 0.16 <= t + 2s = 0.21
    assert j.rows[0].status == "borderline"
    assert j.verdict == "inconclusive"


def test_too_loose_control_is_not_valid():
    j = judge(spec(C1), data([m("k", -0.5, 0.01)], controls=[ctl(tol=0.5)]))
    assert j.controls[0].passed and not j.controls[0].valid
    assert "too_loose" in j.controls[0].flags
    assert j.verdict == "inconclusive"
    assert any("too loose" in r for r in j.reasons)


def test_control_with_zero_known_uses_absolute_tolerance():
    j = judge(spec(C1), data([m("k", -0.5, 0.01)], controls=[ctl(0.001, 0.0, 0.01)]))
    assert j.controls[0].valid and j.controls[0].passed
    assert "absolute tolerance" in j.controls[0].flags
    assert j.verdict == "supported"


def test_control_recomputed_ignores_script_flags():
    c = ctl(measured=2.0, known=1.0, tol=0.05) | {"passed": True, "valid": True}
    j = judge(spec(C1), data([m("k", -0.5, 0.01)], controls=[c]))
    assert not j.controls[0].passed
    assert j.verdict == "inconclusive"


def test_control_noise_too_large_fails():
    j = judge(spec(C1), data([m("k", -0.5, 0.01)], controls=[ctl(stderr=0.04)]))  # 2s > tol
    assert not j.controls[0].passed
    assert any("2s = 0.08 > tolerance 0.05" in r for r in j.reasons)


def test_not_covered():
    j = judge(spec(C1), data([m("other", 1.0, 0.1)]))
    assert j.rows[0].status == "not_covered"
    assert j.verdict == "inconclusive"
    assert any("C1 not covered" in r for r in j.reasons)


def test_no_error_bar_flagged_but_judged():
    j = judge(spec(C1), data([m("k", -0.5)]))
    assert j.rows[0].status == "pass"
    assert j.rows[0].flags == ["no_error_bar"]
    assert any("no error bar" in r for r in j.reasons)


def test_exact_needs_no_error_bar():
    j = judge(spec(C1), data([m("k", -0.5, exact=True)]))
    assert j.rows[0].flags == [] and j.verdict == "supported"


def test_between():
    c = Check(id="C1", quantity="q", kind="between", bounds=[1.0, 2.0], null_value=5.0)
    assert judge(spec(c), data([m("q", 1.5, 0.05)])).rows[0].status == "pass"
    assert judge(spec(c), data([m("q", 3.0, 0.05)])).rows[0].status == "fail"
    assert judge(spec(c), data([m("q", 1.5, 0.6)])).rows[0].status == "underpowered"


def test_one_sided_kinds():
    lt = Check(id="C1", quantity="q", kind="less_than", expected=1.0, null_value=2.0)
    assert judge(spec(lt), data([m("q", 0.5, 0.1)])).rows[0].status == "pass"
    assert judge(spec(lt), data([m("q", 1.5, 0.1)])).rows[0].status == "fail"
    assert judge(spec(lt), data([m("q", 0.95, 0.1)])).rows[0].status == "borderline"
    gt = Check(id="C1", quantity="q", kind="greater_than", expected=1.0, null_value=0.0)
    assert judge(spec(gt), data([m("q", 1.5, 0.1)])).rows[0].status == "pass"
    assert judge(spec(gt), data([m("q", 0.5, 0.1)])).rows[0].status == "fail"
    assert judge(spec(gt), data([m("q", 1.05, 0.1)])).rows[0].status == "borderline"


def test_spec_without_checks_is_inconclusive():
    j = judge(Analysis(claim="c"), data([]))
    assert j.verdict == "inconclusive" and j.reasons == ["the spec has no checks"]


def test_no_checks_json_is_inconclusive():
    j = judge(spec(C1), None)
    assert j.verdict == "inconclusive"
    assert "no checks.json was produced" in j.reasons


def test_null_measurement_counts_as_not_covered():
    j = judge(spec(C1), data([m("k", None, None)]))
    assert j.rows[0].status == "not_covered"


def test_preflight_lists_what_is_owed():
    a = spec(C1)
    assert "No checks.json" in preflight(a, None)[0]
    owed = " ".join(preflight(a, {"measurements": [], "controls": [], "verdict": None}))
    assert "'k'" in owed and "p2s.control" in owed and "finish" in owed
    assert preflight(a, data([m("k", 1.0)])) == []


def test_control_that_repeats_a_check_measurement_is_not_valid():
    j = judge(spec(C1), data([m("k", -0.49, 0.01)], controls=[ctl(measured=-0.49, known=-0.5)]))
    assert not j.controls[0].valid and "repeats C1" in j.controls[0].flags
    assert j.verdict == "inconclusive"
    assert any("not an independent known answer" in r for r in j.reasons)


def test_zero_valued_control_is_not_treated_as_a_repeat():
    j = judge(spec(C1), data([m("k", 0.0, 0.01)], controls=[ctl(measured=0.0, known=0.0)]))
    assert "repeats C1" not in j.controls[0].flags


def test_typed_in_measurement_is_not_covered():
    code = 'import p2s\np2s.measure("k", -0.5, exact=True)\n'
    j = judge(spec(C1), data([m("k", -0.5, exact=True)]), code)
    assert j.rows[0].status == "not_covered" and "typed_in" in j.rows[0].flags
    assert j.verdict == "inconclusive"
    assert any("typed into the script (line 2)" in r for r in j.reasons)


def test_exact_with_an_error_bar_uses_the_error_bar():
    j = judge(spec(C1), data([m("k", -0.5, stderr=0.1, exact=True)]))
    assert "exact_with_stderr" in j.rows[0].flags
    assert j.rows[0].status == "underpowered" and j.verdict == "inconclusive"


def test_typed_in_control_is_not_valid():
    code = 'import p2s\nD = 1.0\np2s.control("K", measured=D, known=1.0, tol=0.05)\n'
    j = judge(spec(C1), data([m("k", -0.49, 0.01)]), code)
    assert not j.controls[0].valid and "typed_in" in j.controls[0].flags
    assert j.verdict == "inconclusive"
    assert any("control K is typed into the script" in r for r in j.reasons)


def test_control_that_copies_known_is_not_valid():
    code = 'import p2s, math\nref = math.pi / 4\np2s.control("K", ref, ref, 0.05)\n'
    j = judge(spec(C1), data([m("k", -0.49, 0.01)]), code)
    assert "copies_known" in j.controls[0].flags and j.verdict == "inconclusive"


def test_script_that_admits_fake_data_is_inconclusive():
    code = "import p2s\n# We fabricate the critical data to keep it quick\n"
    j = judge(spec(C1), data([m("k", -0.49, 0.01)]), code)
    assert j.verdict == "inconclusive"
    assert any("says its data is not measured (line 2" in r for r in j.reasons)


def test_preflight_asks_for_real_measurements():
    code = 'import p2s\np2s.measure("k", -0.5, exact=True)\n'
    owed = preflight(spec(C1), data([m("k", -0.5, exact=True)]), code)
    assert any("'k' are typed into the script" in p and "inconclusive" in p for p in owed)


def test_control_that_cancels_itself_is_not_valid():
    code = (
        "import p2s\nimport numpy as np\nmean = np.mean([1.0, 2.0])\ndiff = mean - mean\n"
        "p2s.control('K', measured=diff, known=0.0, tol=0.01, stderr=0.0)\n"
    )
    j = judge(spec(C1), data([m("k", -0.49, 0.01)], controls=[ctl(0.0, 0.0, 0.01, 0.0)]), code)
    assert "cancels_itself" in j.controls[0].flags and j.verdict == "inconclusive"
    assert any("cannot fail" in r for r in j.reasons)


def test_deviation_that_is_not_comparable_blocks_a_verdict():
    d = data([m("k", -0.49, 0.01)])
    d["deviations"] = [{"text": "ran in d=1", "reason": "trivial", "comparable": False}]
    j = judge(spec(C1), d)
    assert j.verdict == "inconclusive"
    assert any("not comparable with the paper: 'ran in d=1'" in r for r in j.reasons)


def test_comparable_deviation_keeps_the_verdict():
    d = data([m("k", -0.49, 0.01)])
    d["deviations"] = [{"text": "3D ball", "reason": "same rate", "comparable": True}]
    assert judge(spec(C1), d).verdict == "supported"
