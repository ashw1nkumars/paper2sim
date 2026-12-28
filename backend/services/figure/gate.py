"""Hard checks on the method figure: the spec first, then the SVG against the spec."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Literal

from models.job import FigureSpec
from services.figure.render import Layout, Rect, safe_id
from services.spec import _norm

MIN_COMPONENTS = 2
MAX_COMPONENTS = 16
_FORBIDDEN = {"script", "foreignobject", "image", "iframe", "use"}
_NUM = re.compile(r"-?\d+(?:\.\d+)?")


@dataclass(frozen=True)
class Issue:
    severity: Literal["error", "warning"]
    message: str

    def __str__(self) -> str:
        return f"{self.severity}: {self.message}"


def errors(issues: list[Issue]) -> list[Issue]:
    return [i for i in issues if i.severity == "error"]


def check_spec(spec: FigureSpec) -> list[Issue]:
    """Structural errors that make a spec unrenderable or unfaithful."""
    out: list[Issue] = []
    n = len(spec.components)
    if n < MIN_COMPONENTS:
        out.append(
            Issue("error", f"the figure needs at least {MIN_COMPONENTS} components, got {n}")
        )
    if n > MAX_COMPONENTS:
        out.append(
            Issue("error", f"the figure has {n} components, the maximum is {MAX_COMPONENTS}")
        )
    seen: set[str] = set()
    for c in spec.components:
        if c.id in seen:
            out.append(Issue("error", f"duplicate component id {c.id!r}"))
        elif not c.id:
            out.append(Issue("error", "a component has an empty id"))
        seen.add(c.id)
        if not c.label.strip():
            out.append(Issue("error", f"component {c.id!r} has an empty label"))
    group_ids = {g.id for g in spec.groups}
    for c in spec.components:
        if c.group is not None and c.group not in group_ids:
            out.append(Issue("error", f"component {c.id!r} refers to unknown group {c.group!r}"))
    for r in spec.relations:
        for end in (r.source, r.target):
            if end not in seen:
                out.append(
                    Issue(
                        "error", f"relation {r.source!r} -> {r.target!r} has no component {end!r}"
                    )
                )
    return out


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _float(v: str | None) -> float | None:
    if v is None:
        return None
    m = _NUM.fullmatch(v.strip())
    return float(m.group(0)) if m else None


def check_artifact(
    spec: FigureSpec, svg_text: str, layout: Layout, paper_text: str | None = None
) -> list[Issue]:
    out: list[Issue] = []
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as exc:
        return [Issue("error", f"the SVG does not parse: {exc}")]

    for el in root.iter():
        name = _local(el.tag)
        if name in _FORBIDDEN:
            out.append(Issue("error", f"the SVG contains a forbidden <{name}> element"))
        for attr, val in el.attrib.items():
            a = _local(attr)
            if a.startswith("on"):
                out.append(Issue("error", f"the SVG has an event attribute {a!r}"))
            if a == "href" and not val.startswith("#"):
                out.append(Issue("error", "the SVG has an external link"))

    vb = (root.get("viewBox") or "").split()
    box = [_float(v) for v in vb]
    if len(box) != 4 or any(v is None for v in box):
        return [*out, Issue("error", "the SVG has no valid viewBox")]
    vx, vy, vw, vh = box  # type: ignore[misc]

    groups = {el.get("id"): el for el in root.iter() if _local(el.tag) == "g" and el.get("id")}
    svg_rects: dict[str, Rect] = {}
    for c in spec.components:
        g = groups.get(f"c-{safe_id(c.id)}")
        if g is None:
            out.append(Issue("error", f"component {c.id!r} is missing from the SVG"))
            continue
        want = " ".join(c.label.split())
        if c.id in layout.truncated:
            out.append(Issue("warning", f"label of {c.id!r} was truncated to fit 3 lines"))
            want = None
        texts = [t for t in g.iter() if _local(t.tag) == "text"]
        got = " ".join(
            " ".join("".join(s.itertext()).split())
            for t in texts[:1]
            for s in (t.findall("{*}tspan") or [t])
        ).strip()
        if want is not None and got != want:
            out.append(Issue("error", f"label of {c.id!r} is {got!r} in the SVG, not {want!r}"))
        rects = [r for r in g.iter() if _local(r.tag) == "rect"]
        if len(rects) != 1:
            out.append(Issue("error", f"component {c.id!r} must hold exactly one rect"))
            continue
        vals = [_float(rects[0].get(k)) for k in ("x", "y", "width", "height")]
        if any(v is None for v in vals):
            out.append(Issue("error", f"the rect of {c.id!r} has bad geometry"))
            continue
        svg_rects[c.id] = Rect(*vals)  # type: ignore[arg-type]

    canvas = Rect(vx, vy, vw, vh)
    for cid, r in svg_rects.items():
        if r.x < canvas.x or r.y < canvas.y or r.right > canvas.right or r.bottom > canvas.bottom:
            out.append(Issue("error", f"component {cid!r} lies outside the viewBox"))
    for source in (svg_rects, layout.boxes):
        ids = [i for i in source if i in {c.id for c in spec.components}]
        for a, i in enumerate(ids):
            for j in ids[a + 1 :]:
                if source[i].intersects(source[j]):
                    msg = f"components {i!r} and {j!r} overlap"
                    if all(msg != o.message for o in out):
                        out.append(Issue("error", msg))

    for w in layout.warnings:
        out.append(Issue("warning", w))
    if paper_text is not None:
        paper = _norm(paper_text)
        for c in spec.components:
            if c.quote and _norm(c.quote) not in paper:
                out.append(Issue("warning", f"untraced: the quote of {c.id!r} is not in the paper"))
    return out


def check(
    spec: FigureSpec, svg_text: str, layout: Layout, paper_text: str | None = None
) -> list[Issue]:
    return check_spec(spec) + check_artifact(spec, svg_text, layout, paper_text)
