"""Reproduction report: row statuses, choices, markdown, and the download route."""

from fastapi.testclient import TestClient

import store as store_mod
from main import app
from models.job import (
    Analysis,
    ExecutionResult,
    JobRecord,
    Judgement,
    OpenChoice,
    ReportedNumber,
    SpecIssue,
)
from services import gate
from services.reproduction import build, render_markdown


def rn(**kw) -> ReportedNumber:
    base = dict(id="R1", quantity="q", value=1.0, tolerance=0.1, where="abstract")
    return ReportedNumber(**(base | kw))


def analysis(*rs: ReportedNumber, us=()) -> Analysis:
    return Analysis(claim="c", reported_numbers=list(rs), open_choices=list(us))


def checks(*ms, decisions=(), deviations=()):
    return {
        "measurements": [{"name": n, "value": v, "stderr": s, "exact": e} for n, v, s, e in ms],
        "decisions": list(decisions),
        "deviations": list(deviations),
    }


def status(r: ReportedNumber, measured, stderr=0.0, exact=False, deviations=()):
    rep = build(analysis(r), checks(("q", measured, stderr, exact), deviations=deviations))
    return rep.rows[0]


def test_match_within_tolerance_with_a_narrow_error_bar():
    row = status(rn(), 1.05, 0.04)
    assert row.status == "match"
    assert round(row.diff, 6) == 0.05 and round(row.rel_diff, 6) == 0.05


def test_mismatch_beyond_tolerance_plus_two_s():
    assert status(rn(), 1.5, 0.05).status == "mismatch"


def test_unclear_when_error_bar_straddles_tolerance():
    assert status(rn(), 1.2, 0.05).status == "unclear"  # 0.2 in (0.1, 0.2]? d=0.2 <= 0.1+0.1


def test_exact_measurement_has_zero_error_bar():
    row = status(rn(), 1.2, None, exact=True)
    assert row.status == "mismatch" and row.stderr == 0.0


def test_not_measured():
    rep = build(analysis(rn()), checks())
    assert rep.rows[0].status == "not_measured" and rep.rows[0].measured is None
    assert build(analysis(rn()), None).rows[0].status == "not_measured"


def test_not_comparable_by_quantity_or_id_case_insensitive():
    dev = [{"text": "Used a different Q definition", "reason": "r", "comparable": False}]
    assert status(rn(), 1.0, deviations=dev).status == "not_comparable"
    dev = [{"text": "r1 was rescaled", "reason": "r", "comparable": False}]
    assert status(rn(), 1.0, deviations=dev).status == "not_comparable"
    dev = [{"text": "q differs", "reason": "r", "comparable": True}]
    assert status(rn(), 1.0, deviations=dev).status == "match"
    dev = [{"text": "unrelated", "reason": "r", "comparable": False}]
    assert status(rn(), 1.0, deviations=dev).status == "match"


def test_default_tolerance_relative_and_absolute():
    row = status(rn(value=10.0, tolerance=None), 10.4)
    assert row.default_tolerance and row.tolerance == 0.5 and row.status == "match"
    row = status(rn(value=0.0, tolerance=None), 0.04)
    assert row.default_tolerance and row.tolerance == 0.05 and row.rel_diff is None
    assert row.status == "match"
    assert not status(rn(), 1.0).default_tolerance


def test_untraced_flag_comes_from_spec_issues():
    issues = [SpecIssue(severity="warning", check_id="R1", message="untraced: quote")]
    rep = build(analysis(rn()), checks(("q", 1.0, 0.0, False)), issues)
    assert rep.rows[0].untraced


def test_choices_undecided_and_extra_decisions_and_headline():
    a = analysis(
        rn(),
        rn(id="R2", quantity="q2"),
        rn(id="R3", quantity="q3"),
        us=[OpenChoice(id="U1", question="n?"), OpenChoice(id="U2", question="dim?")],
    )
    c = checks(
        ("q", 1.0, 0.0, False),
        ("q2", 1.0, 0.0, False),
        ("q3", 9.0, 0.0, False),
        decisions=[
            {"id": "U1", "choice": "N=5", "reason": "fast"},
            {"id": "U9", "choice": "x", "reason": "y"},
        ],
    )
    rep = build(a, c)
    assert [(x.id, x.decided, x.choice) for x in rep.choices] == [
        ("U1", True, "N=5"),
        ("U2", False, ""),
    ]
    assert [x.id for x in rep.extra_decisions] == ["U9"]
    assert (
        rep.headline == "2 of 3 reported numbers reproduced (1 mismatch); 1 open choice undecided"
    )


def _job(**kw) -> JobRecord:
    a = analysis(
        rn(quantity="rate|x", unit="s"),
        us=[OpenChoice(id="U1", question="size | unknown")],
    )
    a.claim = "A claim"
    c = checks(
        ("rate|x", 0.98, 0.02, False),
        decisions=[{"id": "U1", "choice": "N=1|0", "reason": "because"}],
        deviations=[{"text": "3D | variant", "reason": "cheap", "comparable": True}],
    )
    j = Judgement(verdict="supported", reasons=[])
    j.rows = gate.judge(a, c).rows
    base = dict(
        id="job9",
        source_kind="text",
        source_ref="p.txt",
        title="T",
        created_at="2026-12-28T10:00:00+00:00",
        updated_at="x",
        llm_provider="mock",
        analysis=a,
        spec_hash="ab" * 32,
        judgement=j,
        verdict_claimed="supported",
        execution=ExecutionResult(returncode=0, checks=c),
    )
    return JobRecord(**(base | kw))


def test_render_markdown_key_lines_and_pipe_escaping():
    md = render_markdown(_job())
    assert md.startswith("# Reproduction report: T\n")
    assert "- Provider: mock" in md and f"- Spec hash: {'ab' * 32}" in md
    assert "- Date: 2026-12-28" in md
    assert "## Headline results" in md and "1 of 1 reported number reproduced" in md
    assert "| Quantity | Paper | Ours (\u00b1 2s) | Status |" in md
    assert "| rate\\|x | 1 s (abstract) | 0.980 \u00b1 0.040 | match (tolerance 0.1) |" in md
    assert "Judged verdict: **supported**" in md
    assert "- U1 size \\| unknown" in md and "  - D1 N=1\\|0: because" in md
    assert "- 3D \\| variant (comparable): cheap" in md
    assert "Job id: `job9`" in md
    assert render_markdown(_job()) == md
    assert "\u2014" not in md and "\u2013" not in md


def test_render_markdown_without_reproduction_or_judgement():
    job = _job(judgement=None, execution=None)
    md = render_markdown(job)
    assert "No verdict was produced" in md and "not measured" in md


def _client(monkeypatch, job):
    monkeypatch.setattr(store_mod, "get_job", lambda jid: job if jid == "job9" else None)
    return TestClient(app)


def test_route_serves_markdown_attachment(monkeypatch):
    resp = _client(monkeypatch, _job()).get("/api/jobs/job9/reproduction.md")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "text/markdown; charset=utf-8"
    assert resp.headers["content-disposition"] == 'attachment; filename="REPRODUCTION-job9.md"'
    assert resp.text.startswith("# Reproduction report")


def test_route_404_and_409(monkeypatch):
    client = _client(monkeypatch, _job())
    assert client.get("/api/jobs/nope/reproduction.md").status_code == 404
    client = _client(monkeypatch, _job(analysis=None))
    assert client.get("/api/jobs/job9/reproduction.md").status_code == 409


def test_wide_error_bar_cannot_confirm_a_match():
    row = status(rn(), 1.0, 0.2)  # exactly on the paper value, but 2s = 0.4 > tol 0.1
    assert row.status == "unclear"
    assert "wider than the tolerance" in row.note
