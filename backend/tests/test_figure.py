"""Method figure: layout, gate, mock output and pipeline integration."""

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from core.config import get_settings
from helpers.parsing import parse_figure
from models.job import (
    FigureComponent,
    FigureGroup,
    FigureRelation,
    FigureSpec,
    JobRecord,
    JobStatus,
)
from services import pipeline as tasks
from services.figure import gate
from services.figure.render import Layout, Rect, render
from services.llm.mock import _FIGURE_JSON
from tests.test_pipeline import PAPER, Scripted, _setup


def spec_of(ids, rels=(), direction="LR", groups=None, labels=None):
    groups = groups or {}
    return FigureSpec(
        direction=direction,
        components=[
            FigureComponent(id=i, label=(labels or {}).get(i, f"Step {i}"), group=groups.get(i))
            for i in ids
        ],
        relations=[FigureRelation(source=a, target=b) for a, b in rels],
        groups=[FigureGroup(id=g, label=f"Group {g}") for g in sorted(set(groups.values()))],
    )


def layout_of(spec):
    return render(spec)[1]


def centre(lay, i):
    r = lay.boxes[i]
    return r.x + r.w / 2, r.y + r.h / 2


def no_overlap(lay):
    rs = list(lay.boxes.values())
    return not any(a.intersects(b) for k, a in enumerate(rs) for b in rs[k + 1 :])


# --- layout -------------------------------------------------------------------


def test_chain_runs_left_to_right_on_one_line():
    lay = layout_of(spec_of("abc", [("a", "b"), ("b", "c")]))
    xs = [lay.boxes[i].x for i in "abc"]
    assert xs == sorted(xs) and len(set(xs)) == 3
    assert len({centre(lay, i)[1] for i in "abc"}) == 1


def test_branch_and_merge():
    lay = layout_of(spec_of("abcd", [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")]))
    assert lay.boxes["b"].x == lay.boxes["c"].x
    assert lay.boxes["a"].x < lay.boxes["b"].x < lay.boxes["d"].x
    assert no_overlap(lay)
    assert len(lay.edges) == 4


def test_cycle_still_lays_out_and_keeps_edge_direction():
    spec = spec_of("abc", [("a", "b"), ("b", "c"), ("c", "a")])
    svg, lay = render(spec)
    assert no_overlap(lay)
    by = {(e.source, e.target): e for e in lay.edges}
    assert set(by) == {("a", "b"), ("b", "c"), ("c", "a")}
    assert by[("c", "a")].feedback and not by[("a", "b")].feedback
    # the feedback path starts at c and ends at a (drawn in its original direction)
    start = by[("c", "a")].d.split()[1:3]
    end = by[("c", "a")].d.split()[-2:]
    cb, ab = lay.boxes["c"], lay.boxes["a"]
    assert float(start[0]) == pytest.approx(cb.x)  # leaves the left side of c
    assert float(end[0]) == pytest.approx(ab.right)  # enters the right side of a
    assert gate.errors(gate.check(spec, svg, lay)) == []


def test_isolated_nodes_are_placed():
    spec = spec_of("abcd", [("a", "b")])
    svg, lay = render(spec)
    assert set(lay.boxes) == set("abcd")
    assert no_overlap(lay)
    assert gate.errors(gate.check(spec, svg, lay)) == []


def test_groups_stay_adjacent_within_a_layer():
    ids = "rxyzq"
    rels = [("r", i) for i in "xyzq"]
    lay = layout_of(spec_of(ids, rels, groups={"x": "g", "z": "g"}))
    order = sorted("xyzq", key=lambda i: lay.boxes[i].y)
    pos = [order.index("x"), order.index("z")]
    assert abs(pos[0] - pos[1]) == 1
    assert lay.warnings == []


def test_group_around_non_adjacent_layers_is_one_rect():
    spec = spec_of("abc", [("a", "b"), ("b", "c")], groups={"a": "g", "c": "g"})
    lay = layout_of(spec)
    g = lay.groups["g"]
    assert g.x < lay.boxes["a"].x and g.right > lay.boxes["c"].right
    # b is pushed out of the group's rectangle, or the overlap is reported
    assert not g.intersects(lay.boxes["b"]) or any(
        "overlaps component b" in w for w in lay.warnings
    )


def test_lr_and_tb_swap_the_axes():
    rels = [("a", "b"), ("b", "c")]
    lr = layout_of(spec_of("abc", rels, "LR"))
    tb = layout_of(spec_of("abc", rels, "TB"))
    assert lr.boxes["a"].x < lr.boxes["b"].x and lr.boxes["a"].y == lr.boxes["b"].y
    assert tb.boxes["a"].y < tb.boxes["b"].y and tb.boxes["a"].x == tb.boxes["b"].x


def test_long_label_wraps_to_three_lines_without_truncation():
    spec = spec_of("ab", [("a", "b")], labels={"a": "one two three four five six seven eight nine"})
    lay = layout_of(spec)
    assert len(lay.lines["a"]) <= 3 and not lay.truncated


def test_label_that_cannot_fit_is_truncated_and_warned():
    long = " ".join(f"word{i:02d}" * 2 for i in range(30))
    spec = spec_of("ab", [("a", "b")], labels={"a": long})
    svg, lay = render(spec)
    assert "a" in lay.truncated and lay.lines["a"][-1].endswith("...")
    found = gate.check(spec, svg, lay)
    assert gate.errors(found) == []
    assert any("truncated" in i.message for i in found)


def test_rendering_escapes_llm_text():
    spec = spec_of("ab", [("a", "b")], labels={"a": 'x <script>alert("1")</script> & y'})
    spec.components[0].quote = "q </title><script>"
    svg, lay = render(spec)
    assert "<script" not in svg
    assert gate.errors(gate.check(spec, svg, lay)) == []
    assert ET.fromstring(svg) is not None


# --- gate ---------------------------------------------------------------------


def good():
    spec = parse_figure(_FIGURE_JSON)
    svg, lay = render(spec)
    return spec, svg, lay


def messages(issues, severity="error"):
    return [i.message for i in issues if i.severity == severity]


def test_gate_passes_the_mock_figure():
    spec, svg, lay = good()
    assert messages(gate.check(spec, svg, lay)) == []


def test_gate_rejects_a_missing_label():
    spec, svg, lay = good()
    svg = svg.replace("Test x^2 + y^2 &lt;= 1", "Something else")
    assert any("'c2'" in m and "not" in m for m in messages(gate.check(spec, svg, lay)))


def test_gate_rejects_a_missing_component():
    spec, svg, lay = good()
    svg = svg.replace('id="c-c4"', 'id="c-zz"')
    assert any("c4" in m and "missing" in m for m in messages(gate.check(spec, svg, lay)))


def test_gate_rejects_a_dangling_relation_and_unknown_group():
    spec, _, _ = good()
    spec.relations.append(FigureRelation(source="c1", target="nope"))
    spec.components[0].group = "ghost"
    found = messages(gate.check_spec(spec))
    assert any("'nope'" in m for m in found) and any("ghost" in m for m in found)


def test_gate_rejects_duplicate_ids_and_wrong_component_counts():
    spec = spec_of("aab")
    assert any("duplicate" in m for m in messages(gate.check_spec(spec)))
    assert any("at least" in m for m in messages(gate.check_spec(spec_of("a"))))
    big = spec_of([f"n{i}" for i in range(17)])
    assert any("maximum" in m for m in messages(gate.check_spec(big)))


def test_gate_rejects_an_overlap_in_the_layout():
    spec, svg, lay = good()
    a, b = lay.boxes["c1"], lay.boxes["c2"]
    lay.boxes["c2"] = Rect(a.x + 4, a.y + 4, b.w, b.h)
    assert any("overlap" in m for m in messages(gate.check(spec, svg, lay)))


def test_gate_rejects_an_overlap_in_the_svg():
    spec, svg, lay = good()
    r = lay.boxes["c2"]
    moved = lay.boxes["c1"]
    svg = svg.replace(f'x="{r.x:g}" y="{r.y:g}"', f'x="{moved.x:g}" y="{moved.y:g}"', 1)
    assert any("overlap" in m for m in messages(gate.check(spec, svg, lay)))


def test_gate_rejects_a_box_outside_the_viewbox():
    spec, svg, lay = good()
    svg = svg.replace(f'viewBox="0 0 {lay.width} {lay.height}"', 'viewBox="0 0 100 100"')
    assert any("outside the viewBox" in m for m in messages(gate.check(spec, svg, lay)))


@pytest.mark.parametrize(
    "bad",
    [
        "<script>alert(1)</script>",
        "<foreignObject><div/></foreignObject>",
        '<rect width="1" height="1" onclick="x()"/>',
        '<image href="http://example.com/a.png"/>',
    ],
)
def test_gate_rejects_active_content(bad):
    spec, svg, lay = good()
    svg = svg.replace("</svg>", f"{bad}</svg>")
    assert messages(gate.check(spec, svg, lay))


def test_gate_rejects_unparseable_svg():
    spec, _, lay = good()
    assert any("does not parse" in m for m in messages(gate.check(spec, "<svg", lay)))


def test_gate_warns_on_untraced_quotes_only():
    spec, svg, lay = good()
    spec.components[0].quote = "a sentence the paper never wrote"
    found = gate.check(spec, svg, lay, paper_text=PAPER)
    assert messages(found) == []
    assert any("c1" in m and "untraced" in m for m in messages(found, "warning"))


# --- mock output --------------------------------------------------------------


def test_mock_figure_parses_has_every_id_and_is_deterministic():
    spec = parse_figure(_FIGURE_JSON)
    assert 5 <= len(spec.components) <= 6 and spec.groups
    assert any(r.label for r in spec.relations)
    svg, lay = render(spec)
    root = ET.fromstring(svg)
    ids = {e.get("id") for e in root.iter() if e.get("id")}
    assert {f"c-{c.id}" for c in spec.components} <= ids
    assert "g-g1" in ids and any(i.startswith("e-c1-c2-") for i in ids)
    assert svg == render(parse_figure(_FIGURE_JSON))[0]
    assert "\u2014" not in svg and "\u2013" not in svg
    assert messages(gate.check(spec, svg, lay, paper_text=PAPER), "warning") == []


def test_parse_figure_is_defensive():
    assert parse_figure("not json").components == []
    assert parse_figure("[1, 2]").components == []
    spec = parse_figure(
        json.dumps(
            {
                "direction": "tb",
                "components": [{"label": "x", "kind": "weird"}, 7, {"id": "b", "group": ""}],
                "relations": [{"from": "c1"}, "nope"],
            }
        )
    )
    assert spec.direction == "TB"
    assert [c.id for c in spec.components] == ["c1", "b"]
    assert spec.components[0].kind == "process" and spec.components[1].group is None
    assert [(r.source, r.target) for r in spec.relations] == [("c1", "")]


# --- pipeline -----------------------------------------------------------------


def test_pipeline_writes_the_figure(monkeypatch):
    jobs = _setup(monkeypatch, "fig1")
    assert tasks.run_pipeline.apply(args=["fig1"]).get() == "completed"
    job = jobs["fig1"]
    assert job.figure == "fig1/method.svg"
    assert (Path(get_settings().artifacts_dir) / job.figure).is_file()
    assert job.figure_spec and len(job.figure_spec.components) >= 5
    assert [i for i in job.figure_issues if i.startswith("error")] == []


def test_garbage_figure_does_not_fail_the_job(monkeypatch):
    jobs = _setup(monkeypatch, "fig2")
    provider = Scripted(figure=["this is not json"])
    monkeypatch.setattr(tasks, "get_provider", lambda: provider)
    assert tasks.run_pipeline.apply(args=["fig2"]).get() == "completed"
    job = jobs["fig2"]
    assert job.status == JobStatus.completed and job.verdict == "supported"
    assert job.figure is None
    assert any("at least" in i for i in job.figure_issues)
    assert len([1 for t, _ in provider.calls if t == "figure"]) == 2


def test_provider_error_in_the_figure_step_is_recorded(monkeypatch):
    jobs = _setup(monkeypatch, "fig3")

    class Boom(Scripted):
        def complete(self, system, user):
            if system.startswith("TASK: figure"):
                raise RuntimeError("rate limited")
            return super().complete(system, user)

    monkeypatch.setattr(tasks, "get_provider", lambda: Boom())
    assert tasks.run_pipeline.apply(args=["fig3"]).get() == "completed"
    job = jobs["fig3"]
    assert job.figure is None and any("rate limited" in i for i in job.figure_issues)


def test_dangling_relation_is_repaired_on_the_re_ask(monkeypatch):
    jobs = _setup(monkeypatch, "fig4")
    broken = json.loads(_FIGURE_JSON)
    broken["relations"].append({"from": "c1", "to": "c99", "label": ""})
    provider = Scripted(figure=[json.dumps(broken), _FIGURE_JSON])
    monkeypatch.setattr(tasks, "get_provider", lambda: provider)
    assert tasks.run_pipeline.apply(args=["fig4"]).get() == "completed"
    job = jobs["fig4"]
    asks = [u for t, u in provider.calls if t == "figure"]
    assert len(asks) == 2 and "c99" in asks[1]
    assert job.figure == "fig4/method.svg"


def test_old_job_records_still_validate():
    job = JobRecord.model_validate(
        {"id": "x", "source_kind": "text", "created_at": "t", "updated_at": "t"}
    )
    assert job.figure is None and job.figure_spec is None and job.figure_issues == []


def test_empty_layout_defaults():
    assert Layout().width == 0
