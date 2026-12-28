"""Deterministic layered layout of a FigureSpec into an editable SVG. No LLM in here."""

from __future__ import annotations

import math
import re
from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from xml.sax.saxutils import escape

import networkx as nx

from models.job import FigureSpec

FONT = 13
EDGE_FONT = 11
LINE_H = 17
PAD_X = 14
PAD_Y = 10
GRID = 4
WRAP = 22
MAX_LINES = 3
MARGIN = 24
NODE_GAP = 28  # between boxes in one layer
GROUP_GAP = 64  # between boxes of different groups in one layer
GROUP_PAD = 16
GROUP_TOP = 30  # room for the group label
LAYER_GAP = 72
MIN_BOX = 96
DESC = "Boxes are the components of the method, arrows show how data flows between them."
FONT_STACK = "DejaVu Sans, Verdana, Geneva, sans-serif"

INK = "#191919"
FAINT = "#6b655a"
PAPER = "#faf8f3"
ACCENT = "#2f4fd0"
ACCENT_FILL = "#e9edfb"

# kind -> (fill, stroke, stroke-width, dasharray, corner radius, text colour)
_STYLE = {
    "input": ("#f3efe4", FAINT, 1.25, "", 6, INK),
    "process": ("#ffffff", INK, 1.25, "", 6, INK),
    "model": (ACCENT_FILL, ACCENT, 1.5, "", 6, "#1b2f8f"),
    "output": ("#ece7dc", INK, 1.75, "", 6, INK),
    "data": ("#ffffff", FAINT, 1.25, "", 16, INK),
    "check": (ACCENT_FILL, ACCENT, 1.5, "5 3", 6, "#1b2f8f"),
}

_BAD_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
_BAD_ID = re.compile(r"[^A-Za-z0-9_.-]")


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    def intersects(self, o: Rect, eps: float = 0.0) -> bool:
        return (
            self.x < o.right - eps
            and o.x < self.right - eps
            and self.y < o.bottom - eps
            and o.y < self.bottom - eps
        )


@dataclass
class EdgePath:
    source: str
    target: str
    n: int
    d: str
    label: str
    feedback: bool
    mid: tuple[float, float]


@dataclass
class Layout:
    width: int = 0
    height: int = 0
    boxes: dict[str, Rect] = field(default_factory=dict)
    lines: dict[str, list[str]] = field(default_factory=dict)
    truncated: set[str] = field(default_factory=set)
    edges: list[EdgePath] = field(default_factory=list)
    groups: dict[str, Rect] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def clean(text: str) -> str:
    return _BAD_XML.sub("", text)


def safe_id(raw: str) -> str:
    return _BAD_ID.sub("_", raw) or "_"


def snap(v: float) -> int:
    return int(math.ceil(v / GRID - 1e-9) * GRID)


def _num(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".") if v % 1 else str(int(v))


@lru_cache(maxsize=4)
def _font(size: int):
    from matplotlib import font_manager
    from matplotlib.ft2font import FT2Font

    f = FT2Font(font_manager.findfont("DejaVu Sans"))
    f.set_size(size, 72)
    return f


@lru_cache(maxsize=2048)
def text_width(text: str, size: int = FONT) -> float:
    if not text:
        return 0.0
    f = _font(size)
    f.set_text(text, 0.0)
    return f.get_width_height()[0] / 64.0


def _greedy(words: list[str], width: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if cur and len(trial) > width:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    lines.append(cur)
    return lines


def wrap_label(label: str, width: int = WRAP) -> tuple[list[str], bool]:
    """Wrap to about `width` chars, balanced. Widens to 40 before truncating at MAX_LINES."""
    words = clean(label).split()
    if not words:
        return [""], False
    for w in range(width, 41, 6):
        lines = _greedy(words, w)
        if len(lines) <= MAX_LINES:
            # narrowest width that keeps the same line count gives even lines
            for n in range(1, w + 1):
                tight = _greedy(words, n)
                if len(tight) <= len(lines):
                    return tight, False
            return lines, False
    kept = _greedy(words, 40)[:MAX_LINES]
    kept[-1] = kept[-1].rstrip(".,;: ") + "..."
    return kept, True


# --- layering ---------------------------------------------------------------


def _break_cycles(ids: list[str], edges: list[tuple[str, str]]) -> set[int]:
    """Indexes of back edges found by a DFS from the sources, in spec order."""
    adj: dict[str, list[tuple[int, str]]] = defaultdict(list)
    indeg = dict.fromkeys(ids, 0)
    for i, (u, v) in enumerate(edges):
        adj[u].append((i, v))
        indeg[v] += 1
    state: dict[str, int] = {}
    back: set[int] = set()

    def visit(u: str) -> None:
        state[u] = 1
        for i, v in adj[u]:
            if v not in state:
                visit(v)
            elif state[v] == 1:
                back.add(i)
        state[u] = 2

    for n in [n for n in ids if indeg[n] == 0] + ids:
        if n not in state:
            visit(n)
    return back


def _barycenter_order(
    layers: list[list[str]], preds: dict[str, list[str]], succs: dict[str, list[str]], group: dict
) -> None:
    def pos_map() -> dict[str, float]:
        return {n: (i + 0.5) / len(layer) for layer in layers for i, n in enumerate(layer)}

    def reorder(layer: list[str], nbrs: dict[str, list[str]], pos: dict[str, float]) -> None:
        bary = {
            n: (sum(pos[m] for m in nbrs[n]) / len(nbrs[n]) if nbrs[n] else pos[n]) for n in layer
        }
        # blocks: members of one group stay together, ungrouped nodes stand alone
        blocks: dict[object, list[str]] = {}
        for n in layer:
            blocks.setdefault(group.get(n) or ("solo", n), []).append(n)
        keyed = sorted(
            blocks.values(),
            key=lambda b: sum(bary[n] for n in b) / len(b),
        )
        layer[:] = [n for b in keyed for n in sorted(b, key=lambda n: bary[n])]

    for _ in range(3):
        for li in range(1, len(layers)):
            reorder(layers[li], preds, pos_map())
        for li in range(len(layers) - 2, -1, -1):
            reorder(layers[li], succs, pos_map())


# --- the renderer -------------------------------------------------------------

DUMMY_GAP = 24
SEP_ROUNDS = 6


def _layout(spec: FigureSpec) -> Layout:
    lay = Layout()
    comps = []
    seen: set[str] = set()
    for c in spec.components:
        if c.id not in seen:
            seen.add(c.id)
            comps.append(c)
    ids = [c.id for c in comps]
    gids = {g.id for g in spec.groups}
    group = {c.id: c.group for c in comps if c.group in gids}
    tb = spec.direction == "TB"

    rels = [
        r for r in spec.relations if r.source in seen and r.target in seen and r.source != r.target
    ]
    back = _break_cycles(ids, [(r.source, r.target) for r in rels])
    dag = nx.DiGraph()
    dag.add_nodes_from(ids)
    chain_ends = []
    for i, r in enumerate(rels):
        a, b = (r.target, r.source) if i in back else (r.source, r.target)
        chain_ends.append((a, b))
        dag.add_edge(a, b)
    layer_of: dict[str, int] = {}
    for li, gen in enumerate(nx.topological_generations(dag)):
        for n in gen:
            layer_of[n] = li
    # a source sits just before its nearest successor, not pinned to the first layer
    for n in ids:
        if dag.in_degree(n) == 0 and dag.out_degree(n) > 0:
            layer_of[n] = min(layer_of[s] for s in dag.successors(n)) - 1
    used = sorted(set(layer_of.values()))
    layers: list[list[str]] = [[] for _ in used]
    for n in ids:
        layer_of[n] = used.index(layer_of[n])
        layers[layer_of[n]].append(n)

    # long edges get one dummy node per skipped layer so they are ordered and routed too
    rank = {n: i for i, n in enumerate(ids)}
    chains: list[list[str]] = []
    preds: dict[str, list[str]] = {n: [] for n in ids}
    succs: dict[str, list[str]] = {n: [] for n in ids}
    for i, (a, b) in enumerate(chain_ends):
        chain = [a]
        for li in range(layer_of[a] + 1, layer_of[b]):
            d = f"\0dummy{i}.{li}"
            rank[d] = len(rank)
            layer_of[d] = li
            layers[li].append(d)
            preds[d], succs[d] = [], []
            chain.append(d)
        chain.append(b)
        chains.append(chain)
        for u, v in zip(chain, chain[1:], strict=False):
            if v not in succs[u]:
                succs[u].append(v)
                preds[v].append(u)
    _barycenter_order(layers, preds, succs, group)

    # box sizes: one size per layer, so each row or column of boxes is uniform
    for c in comps:
        lay.lines[c.id], trunc = wrap_label(c.label)
        if trunc:
            lay.truncated.add(c.id)
    wid = {c.id: max(text_width(s) for s in lay.lines[c.id]) + 2 * PAD_X for c in comps}
    hei = {c.id: len(lay.lines[c.id]) * LINE_H + 2 * PAD_Y for c in comps}
    real = [[n for n in layer if n in wid] for layer in layers]
    layer_w = [snap(max([wid[n] for n in r] + [MIN_BOX])) for r in real]
    box_h = snap(max(list(hei.values()) + [LINE_H + 2 * PAD_Y]))
    layer_h = (
        [snap(max([hei[n] for n in r] + [LINE_H + 2 * PAD_Y])) for r in real]
        if tb
        else [box_h] * len(layers)
    )
    layer_flow = layer_h if tb else layer_w
    layer_cross = layer_w if tb else layer_h

    def size(n: str) -> float:
        return layer_cross[layer_of[n]] if n in wid else 0.0

    # gap after each layer, wide enough for the labels of the edges leaving it
    gaps = [LAYER_GAP] * max(len(layers) - 1, 0)
    if not tb:
        for i, r in enumerate(rels):
            if r.label:
                a = layer_of[chain_ends[i][0]]
                gaps[a] = max(gaps[a], snap(text_width(clean(r.label), EDGE_FONT) + 40))

    cc: dict[str, float] = {}

    def spacing(a: str, b: str) -> float:
        if a not in wid or b not in wid:
            return DUMMY_GAP if (a in wid or b in wid) else DUMMY_GAP * 2 / 3
        ga, gb = group.get(a), group.get(b)
        return GROUP_GAP if (ga or gb) and ga != gb else NODE_GAP

    def place(layer: list[str], desired: dict[str, float]) -> None:
        pos: list[float] = []
        for i, n in enumerate(layer):
            p = desired[n]
            if i:
                prev = layer[i - 1]
                p = max(p, pos[-1] + (size(prev) + size(n)) / 2 + spacing(prev, n))
            pos.append(p)
        shift = sum(desired[n] - p for n, p in zip(layer, pos, strict=True)) / len(layer)
        for n, p in zip(layer, pos, strict=True):
            cc[n] = p + shift

    for layer in layers:
        d, at = {}, 0.0
        for i, n in enumerate(layer):
            at += (size(layer[i - 1]) + size(n)) / 2 + spacing(layer[i - 1], n) if i else 0
            d[n] = at
        place(layer, d)
    for sweep in range(4):
        order = range(1, len(layers)) if sweep % 2 == 0 else range(len(layers) - 2, -1, -1)
        nbrs = preds if sweep % 2 == 0 else succs
        for li in order:
            layer = layers[li]
            place(
                layer,
                {
                    n: (sum(cc[m] for m in nbrs[n]) / len(nbrs[n]) if nbrs[n] else cc[n])
                    for n in layer
                },
            )

    # keep boxes that are not in a group out of that group's rectangle
    lo_pad, hi_pad = (GROUP_TOP, GROUP_PAD) if not tb else (GROUP_PAD, GROUP_PAD)
    for _ in range(SEP_ROUNDS):
        moved = False
        for g in spec.groups:
            members = [n for n in ids if group.get(n) == g.id]
            if not members:
                continue
            lo = min(cc[n] - size(n) / 2 for n in members) - lo_pad
            hi = max(cc[n] + size(n) / 2 for n in members) + hi_pad
            mid = (lo + hi) / 2
            for li in range(
                min(layer_of[n] for n in members), max(layer_of[n] for n in members) + 1
            ):
                layer = layers[li]
                want = dict(cc)
                hit = False
                for n in layer:
                    if n not in wid or group.get(n) == g.id:
                        continue
                    if cc[n] + size(n) / 2 > lo - 8 and cc[n] - size(n) / 2 < hi + 8:
                        hit = True
                        want[n] = (lo - 8 - size(n) / 2) if cc[n] < mid else (hi + 8 + size(n) / 2)
                if hit:
                    place(layer, {n: want[n] for n in layer})
                    moved = True
        if not moved:
            break

    # boxes in a local frame (flow axis first), then convert to x/y
    flow_at = []
    f = 0.0
    for i, fl in enumerate(layer_flow):
        flow_at.append(f)
        f += fl + (gaps[i] if i < len(gaps) else 0)
    for n in ids:
        li = layer_of[n]
        if tb:
            lay.boxes[n] = Rect(cc[n] - layer_w[li] / 2, flow_at[li], layer_w[li], layer_h[li])
        else:
            lay.boxes[n] = Rect(flow_at[li], cc[n] - layer_h[li] / 2, layer_w[li], layer_h[li])
    dummy_pts = {}
    for n in cc:
        if n not in wid:
            li = layer_of[n]
            fl = flow_at[li] + layer_flow[li] / 2
            dummy_pts[n] = (cc[n], fl) if tb else (fl, cc[n])

    for g in spec.groups:
        members = [n for n in ids if group.get(n) == g.id]
        if not members:
            continue
        rs = [lay.boxes[n] for n in members]
        x0 = min(r.x for r in rs) - GROUP_PAD
        y0 = min(r.y for r in rs) - GROUP_TOP
        x1 = max(r.right for r in rs) + GROUP_PAD
        y1 = max(r.bottom for r in rs) + GROUP_PAD
        x1 = max(x1, x0 + text_width(clean(g.label), EDGE_FONT) + 2 * GROUP_PAD)
        lay.groups[g.id] = Rect(x0, y0, x1 - x0, y1 - y0)
    for gid, gr in lay.groups.items():
        for n in ids:
            if group.get(n) != gid and gr.intersects(lay.boxes[n]):
                lay.warnings.append(f"group {gid} overlaps component {n}")
    gl = list(lay.groups)
    for i, a in enumerate(gl):
        for b in gl[i + 1 :]:
            if lay.groups[a].intersects(lay.groups[b]):
                lay.warnings.append(f"group {a} overlaps group {b}")
    lay.warnings.sort()

    # canvas: translate so everything sits inside the margin
    rects = list(lay.boxes.values()) + list(lay.groups.values())
    if rects:
        dx = snap(MARGIN - min(r.x for r in rects))
        dy = snap(MARGIN - min(r.y for r in rects))
        lay.boxes = {k: Rect(r.x + dx, r.y + dy, r.w, r.h) for k, r in lay.boxes.items()}
        lay.groups = {k: Rect(r.x + dx, r.y + dy, r.w, r.h) for k, r in lay.groups.items()}
        dummy_pts = {k: (p[0] + dx, p[1] + dy) for k, p in dummy_pts.items()}
        rects = list(lay.boxes.values()) + list(lay.groups.values())
        lay.width = snap(max(r.right for r in rects) + MARGIN)
        lay.height = snap(max(r.bottom for r in rects) + MARGIN)
    else:
        lay.width = lay.height = 2 * MARGIN

    _route_edges(lay, rels, back, chains, dummy_pts, tb)
    return lay


def _route_edges(lay: Layout, rels, back: set[int], chains, dummy_pts, tb: bool) -> None:
    def centre(n: str) -> tuple[float, float]:
        if n in lay.boxes:
            b = lay.boxes[n]
            return b.x + b.w / 2, b.y + b.h / 2
        return dummy_pts[n]

    def cross_of(p: tuple[float, float]) -> float:
        return p[0] if tb else p[1]

    # drawn node sequence per relation, from the original source to the target
    seqs = [list(reversed(c)) if i in back else list(c) for i, c in enumerate(chains)]
    sides = []
    for i in range(len(rels)):
        fwd = i not in back
        s, t = ("bottom", "top") if tb else ("right", "left")
        sides.append((s, t) if fwd else (t, s))

    ends: dict[tuple[str, str], list[tuple[float, int, int]]] = defaultdict(list)
    for i, r in enumerate(rels):
        seq = seqs[i]
        ends[(r.source, sides[i][0])].append((cross_of(centre(seq[1])), i, 0))
        ends[(r.target, sides[i][1])].append((cross_of(centre(seq[-2])), i, 1))
    offset: dict[tuple[int, int], float] = {}
    for (node, _side), items in ends.items():
        items.sort()
        box = lay.boxes[node]
        length = box.w if tb else box.h
        n = len(items)
        step = min(16.0, 0.6 * length / (n - 1)) if n > 1 else 0.0
        for k, (_o, i, which) in enumerate(items):
            offset[(i, which)] = (k - (n - 1) / 2) * step

    count: dict[tuple[str, str], int] = defaultdict(int)
    for i, r in enumerate(rels):
        seq = seqs[i]
        pts = [_port(lay.boxes[r.source], sides[i][0], offset[(i, 0)])]
        pts += [dummy_pts[n] for n in seq[1:-1]]
        pts.append(_port(lay.boxes[r.target], sides[i][1], offset[(i, 1)]))
        segs = []
        mid = (0.0, 0.0)
        for j, (p, q) in enumerate(zip(pts, pts[1:], strict=False)):
            c1, c2 = _bend(p, q, tb)
            segs.append(
                f"C {_num(c1[0])} {_num(c1[1])}, {_num(c2[0])} {_num(c2[1])}, "
                f"{_num(q[0])} {_num(q[1])}"
            )
            if j == 0:
                mid = (
                    (p[0] + 3 * c1[0] + 3 * c2[0] + q[0]) / 8,
                    (p[1] + 3 * c1[1] + 3 * c2[1] + q[1]) / 8,
                )
        d = f"M {_num(pts[0][0])} {_num(pts[0][1])} " + " ".join(segs)
        key = (r.source, r.target)
        lay.edges.append(
            EdgePath(r.source, r.target, count[key], d, clean(r.label), i in back, mid)
        )
        count[key] += 1


def _bend(p, q, tb: bool):
    """Control points that leave and enter along the flow axis."""
    if tb:
        k = (q[1] - p[1]) / 2
        return (p[0], p[1] + k), (q[0], q[1] - k)
    k = (q[0] - p[0]) / 2
    return (p[0] + k, p[1]), (q[0] - k, q[1])


def _port(b: Rect, side: str, off: float) -> tuple[float, float]:
    cx, cy = b.x + b.w / 2, b.y + b.h / 2
    return {
        "right": (b.right, cy + off),
        "left": (b.x, cy + off),
        "top": (cx + off, b.y),
        "bottom": (cx + off, b.bottom),
    }[side]


# --- SVG emission -------------------------------------------------------------


def _tx(s: str) -> str:
    return escape(clean(s))


def _svg(spec: FigureSpec, lay: Layout) -> str:
    comps = {}
    for c in spec.components:
        comps.setdefault(c.id, c)
    labels = [clean(c.label) for c in comps.values()]
    title = "Method figure: " + "; ".join(labels)
    out: list[str] = []
    w, h = lay.width, lay.height
    out.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'font-family="{FONT_STACK}">'
    )
    out.append(f"<title>{_tx(title)}</title>")
    out.append(f"<desc>{_tx(DESC)}</desc>")
    out.append("<defs>")
    out.append(
        f'<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" '
        f'markerHeight="9" markerUnits="userSpaceOnUse" orient="auto">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{INK}"/></marker>'
    )
    out.append("</defs>")
    out.append(f'<rect x="0" y="0" width="{w}" height="{h}" fill="{PAPER}"/>')

    gl = {g.id: g.label for g in spec.groups}
    for gid, r in lay.groups.items():
        out.append(
            f'<g class="group" id="g-{safe_id(gid)}">'
            f'<rect x="{_num(r.x)}" y="{_num(r.y)}" width="{_num(r.w)}" height="{_num(r.h)}" '
            f'rx="10" ry="10" fill="none" stroke="{FAINT}" stroke-width="1" '
            f'stroke-dasharray="6 4"/>'
            f'<text x="{_num(r.x + 10)}" y="{_num(r.y + 19)}" font-family="{FONT_STACK}" '
            f'font-size="{EDGE_FONT}" fill="{FAINT}">{_tx(gl.get(gid, ""))}</text></g>'
        )

    for e in lay.edges:
        eid = f"e-{safe_id(e.source)}-{safe_id(e.target)}-{e.n}"
        dash = ' stroke-dasharray="5 4"' if e.feedback else ""
        parts = [
            f'<g class="relation" id="{eid}">'
            f'<path d="{e.d}" fill="none" stroke="{INK}" stroke-width="1.25"{dash} '
            f'marker-end="url(#arrow)"/>'
        ]
        if e.label:
            tw = text_width(e.label, EDGE_FONT)
            mx, my = e.mid
            parts.append(
                f'<rect x="{_num(mx - tw / 2 - 5)}" y="{_num(my - 9)}" width="{_num(tw + 10)}" '
                f'height="18" rx="9" ry="9" fill="{PAPER}" stroke="none"/>'
                f'<text x="{_num(mx)}" y="{_num(my + 4)}" text-anchor="middle" '
                f'font-family="{FONT_STACK}" font-size="{EDGE_FONT}" fill="{FAINT}">'
                f"{_tx(e.label)}</text>"
            )
        parts.append("</g>")
        out.append("".join(parts))

    for cid, c in comps.items():
        r = lay.boxes[cid]
        fill, stroke, sw, dash, rx, ink = _STYLE[c.kind]
        dattr = f' stroke-dasharray="{dash}"' if dash else ""
        lines = lay.lines[cid]
        top = r.y + (r.h - len(lines) * LINE_H) / 2
        spans = "".join(
            f'<tspan x="{_num(r.x + r.w / 2)}" '
            f'y="{_num(top + LINE_H * (i + 0.5) + FONT * 0.35)}">{_tx(s)}</tspan>'
            for i, s in enumerate(lines)
        )
        tip = clean(c.label) + (f' - "{clean(c.quote)}"' if c.quote else "")
        out.append(
            f'<g id="c-{safe_id(cid)}" class="component kind-{c.kind}">'
            f"<title>{_tx(tip)}</title>"
            f'<rect x="{_num(r.x)}" y="{_num(r.y)}" width="{_num(r.w)}" height="{_num(r.h)}" '
            f'rx="{rx}" ry="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dattr}/>'
            f'<text text-anchor="middle" font-family="{FONT_STACK}" font-size="{FONT}" '
            f'fill="{ink}">{spans}</text></g>'
        )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def render(spec: FigureSpec) -> tuple[str, Layout]:
    """Lay the spec out and emit SVG text. Same spec, same bytes."""
    lay = _layout(spec)
    return _svg(spec, lay), lay


__all__ = ["EdgePath", "Layout", "Rect", "render", "safe_id", "wrap_label"]
