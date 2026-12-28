"""Spec lint, freezing, and defensive parsing."""

import json

from helpers.parsing import claimed_verdict, parse_analysis
from models.job import Analysis, Check, ExecutionResult, JobRecord, OpenChoice, ReportedNumber
from services.spec import lint_spec, spec_hash

PAPER = "The error shrinks   at a rate\nproportional to 1/sqrt(N)."


def ok(**kw) -> Check:
    base = dict(
        id="C1",
        quantity="k",
        kind="equals",
        expected=-0.5,
        tolerance=0.15,
        null_value=0.0,
        quote="error shrinks at a rate proportional to 1/sqrt(n)",
    )
    return Check(**(base | kw))


def lint(*checks: Check):
    return lint_spec(Analysis(claim="c", checks=list(checks)), PAPER)


def test_clean_spec_has_no_issues():
    assert lint(ok()) == []


def test_untraced_quote_is_a_warning():
    issues = lint(ok(quote="something the paper never says"))
    assert [i.severity for i in issues] == ["warning"]
    assert "untraced" in issues[0].message


def test_no_checks_is_an_error():
    assert lint()[0].severity == "error"


def test_duplicate_ids():
    issues = lint(ok(), ok(quantity="other"))
    assert any("duplicate" in i.message for i in issues)


def test_non_discriminating_tolerances_are_errors():
    assert any("non-discriminating" in i.message for i in lint(ok(null_value=-0.45)))
    lt = ok(kind="less_than", expected=1.0, tolerance=None, null_value=0.5)
    assert any("non-discriminating" in i.message for i in lint(lt))
    gt = ok(kind="greater_than", expected=1.0, tolerance=None, null_value=2.0)
    assert any("non-discriminating" in i.message for i in lint(gt))
    bt = ok(kind="between", expected=None, tolerance=None, bounds=[0.0, 1.0], null_value=0.5)
    assert any("non-discriminating" in i.message for i in lint(bt))


def test_missing_fields_and_unknown_kind():
    assert any("quantity" in i.message for i in lint(ok(quantity="")))
    assert any("unknown kind" in i.message for i in lint(ok(kind="roughly")))
    assert any("expected" in i.message for i in lint(ok(expected=None)))
    assert any("tolerance" in i.message for i in lint(ok(tolerance=None)))
    assert any("tolerance" in i.message for i in lint(ok(tolerance=0.0)))
    assert any("bounds" in i.message for i in lint(ok(kind="between", bounds=[2.0, 1.0])))


def test_parse_analysis_is_defensive():
    text = json.dumps(
        {
            "claim": "c",
            "checks": [
                {"id": "C1", "quantity": "k", "kind": "equals", "expected": -0.5, "tolerance": 0.1},
                "junk",
                {"quantity": "z", "kind": "between", "bounds": ["a", 2]},
                {"quantity": "w", "expected": float("nan"), "tolerance": True},
            ],
            "control_hint": "known case",
        }
    )
    a = parse_analysis(text)
    assert [c.id for c in a.checks] == ["C1", "C3", "C4"]
    assert a.checks[1].bounds is None and a.checks[2].expected is None
    assert a.checks[2].tolerance is None
    assert a.control_hint == "known case"
    assert parse_analysis('{"claim": "c", "checks": 7}').checks == []
    assert parse_analysis("not json at all").claim == "not json at all"


def test_spec_hash_is_stable_and_sensitive():
    a = Analysis(claim="c", checks=[ok()])
    assert spec_hash(a) == spec_hash(a.model_copy(deep=True))
    assert spec_hash(a) != spec_hash(Analysis(claim="c", checks=[ok(tolerance=0.2)]))


def test_old_job_record_still_validates():
    old = {
        "id": "j",
        "status": "completed",
        "source_kind": "text",
        "created_at": "t",
        "updated_at": "t",
        "analysis": {"claim": "c", "why_it_matters": "w", "simulation_plan": "p"},
        "execution": {"returncode": 0, "result_json": {"verdict": "supported"}},
        "verdict": "supported",
    }
    job = JobRecord.model_validate_json(json.dumps(old))
    assert job.analysis.checks == [] and job.judgement is None
    assert job.spec_hash == "" and job.verdict_claimed == "" and job.execution.checks is None


def test_claimed_verdict_prefers_checks_json():
    ex = ExecutionResult(
        returncode=0, checks={"verdict": "refuted"}, result_json={"verdict": "supported"}
    )
    assert claimed_verdict(ex) == "refuted"
    assert claimed_verdict(ExecutionResult(result_json={"verdict": "supported"})) == "supported"
    assert claimed_verdict(None) == ""


def _rep(**kw) -> ReportedNumber:
    base = dict(id="R1", quantity="k", value=-0.5, quote="error shrinks at a rate")
    return ReportedNumber(**(base | kw))


def lint_rep(rs=(), us=()):
    a = Analysis(claim="c", checks=[ok()], reported_numbers=list(rs), open_choices=list(us))
    return lint_spec(a, PAPER)


def test_clean_report_fields_have_no_issues():
    assert lint_rep([_rep()], [OpenChoice(id="U1", question="n not stated")]) == []


def test_report_lint_errors_and_warnings():
    issues = lint_rep(
        [_rep(), _rep(), _rep(id="R2", quantity=" "), _rep(id="R3", tolerance=0.0)],
        [
            OpenChoice(id="U1", question="q"),
            OpenChoice(id="U1", question="q"),
            OpenChoice(id="U2", question=""),
        ],
    )
    msgs = {(i.severity, i.check_id, i.message.split(":")[0]) for i in issues}
    assert ("error", "R1", "duplicate id 'R1'") in msgs
    assert ("error", "R2", "empty quantity") in msgs
    assert ("error", "R3", "tolerance must be greater than 0 when given") in msgs
    assert ("error", "U1", "duplicate id 'U1'") in msgs
    assert ("error", "U2", "empty question") in msgs


def test_untraced_reported_quote_is_only_a_warning():
    issues = lint_rep(
        [_rep(quote="made up sentence")], [OpenChoice(id="U1", question="q", quote="nope")]
    )
    assert [(i.severity, i.check_id) for i in issues] == [("warning", "R1"), ("warning", "U1")]


def test_reported_quantity_may_equal_a_check_quantity():
    assert lint_rep([_rep(quantity="k")]) == []


def test_parse_analysis_reads_reported_numbers_defensively():
    a = parse_analysis(
        json.dumps(
            {
                "claim": "c",
                "checks": [],
                "reported_numbers": [
                    {"quantity": "q", "value": 2, "tolerance": "x"},
                    {"quantity": "bad", "value": "NaN"},
                    "junk",
                ],
                "open_choices": [{"question": "n?"}, 3],
            }
        )
    )
    assert [(r.id, r.value, r.tolerance) for r in a.reported_numbers] == [("R1", 2.0, None)]
    assert [(u.id, u.question) for u in a.open_choices] == [("U1", "n?")]
    assert parse_analysis(json.dumps({"claim": "c", "reported_numbers": 5})).reported_numbers == []


def test_old_job_record_without_report_fields_validates():
    old = {"claim": "c", "why_it_matters": "", "simulation_plan": ""}
    assert Analysis.model_validate(old).reported_numbers == []
    job = JobRecord.model_validate(
        {"id": "x", "source_kind": "text", "created_at": "t", "updated_at": "t", "analysis": old}
    )
    assert job.reproduction is None
    assert job.analysis.open_choices == []
