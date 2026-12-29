"""Static checks on a generated script: numbers typed in instead of measured.

The gate judges what a script records through p2s, but it cannot see how a number
was produced. This module reads the script itself and finds the cheap forgeries:
a measurement whose value is a literal (or a name only ever bound to literals), a
control whose measured value is its known value or cancels itself (`x - x`), and
comments in which the script says its data is fake or was chosen to meet the checks.
"""

from __future__ import annotations

import ast
import io
import re
import tokenize
from dataclasses import dataclass, field

_FAKE = re.compile(
    r"fabricat|\bfake\b|\bmade[- ]up\b|\binvent(?:ed)?\b (?:value|number|result|data)"
    r"|placeholder (?:value|result|number|data|measurement)"
    r"|chosen to (?:fulfil|fulfill|satisfy|meet|pass)"
    r"|(?:to|that|which) satisf(?:y|ies) the (?:frozen )?(?:check|spec|control|threshold)"
    r"|not derived from (?:a |any |the )?(?:full |real |actual )?simulation",
    re.IGNORECASE,
)
_CASTS = {"float", "int", "np.float64", "numpy.float64", "np.float32", "numpy.float32"}


@dataclass
class Provenance:
    typed: dict[str, int] = field(default_factory=dict)  # measurement name -> line
    control_typed: dict[str, int] = field(default_factory=dict)  # control name -> line
    control_copies_known: dict[str, int] = field(default_factory=dict)
    control_cancels: dict[str, int] = field(default_factory=dict)  # `x - x`, `x / x`
    fake_comments: list[tuple[int, str]] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not (
            self.typed
            or self.control_typed
            or self.control_copies_known
            or self.control_cancels
            or self.fake_comments
        )


def _dotted(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_dotted(node.value)}.{node.attr}"
    return ""


class _Bindings(ast.NodeVisitor):
    """Where each name is bound. Anything but a plain `name = expr` makes it computed."""

    def __init__(self) -> None:
        self.values: dict[str, list[ast.AST]] = {}
        self.computed: set[str] = set()

    def visit_Assign(self, node: ast.Assign) -> None:
        for t in node.targets:
            if isinstance(t, ast.Name):
                self.values.setdefault(t.id, []).append(node.value)
            else:
                self._mark(t)
        self.visit(node.value)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if isinstance(node.target, ast.Name) and node.value is not None:
            self.values.setdefault(node.target.id, []).append(node.value)
        else:
            self._mark(node.target)
        if node.value is not None:
            self.visit(node.value)

    def visit_Name(self, node: ast.Name) -> None:
        # Every other binding (for-targets, augmented assignment, unpacking, with-as,
        # walrus, comprehension variables) means the value is computed.
        if isinstance(node.ctx, ast.Store):
            self.computed.add(node.id)

    def visit_arg(self, node: ast.arg) -> None:
        self.computed.add(node.arg)

    def _mark(self, target: ast.AST) -> None:
        for n in ast.walk(target):
            if isinstance(n, ast.Name):
                self.computed.add(n.id)


def _is_typed(node: ast.AST, b: _Bindings, seen: frozenset[str] = frozenset()) -> bool:
    """True when the expression only ever evaluates to numbers written in the source."""
    if isinstance(node, ast.Constant):
        return isinstance(node.value, int | float) and not isinstance(node.value, bool)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub | ast.UAdd):
        return _is_typed(node.operand, b, seen)
    if isinstance(node, ast.BinOp):
        return _is_typed(node.left, b, seen) and _is_typed(node.right, b, seen)
    if isinstance(node, ast.Call) and _dotted(node.func) in _CASTS and len(node.args) == 1:
        return _is_typed(node.args[0], b, seen)
    if isinstance(node, ast.Name):
        name = node.id
        if name in seen or name in b.computed or name not in b.values:
            return False
        return all(_is_typed(v, b, seen | {name}) for v in b.values[name])
    return False


def _resolve(node: ast.AST, b: _Bindings) -> ast.AST:
    """Follow `a = b` aliases to the expression a name stands for."""
    seen: set[str] = set()
    while isinstance(node, ast.Name) and node.id not in seen and node.id not in b.computed:
        vals = b.values.get(node.id) or []
        if len(vals) != 1:
            break
        seen.add(node.id)
        node = vals[0]
    return node


def _cancels(node: ast.AST, b: _Bindings) -> bool:
    """`x - x` or `x / x`: constant by construction, whatever x is."""
    node = _resolve(node, b)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Sub | ast.Div):
        return ast.dump(_resolve(node.left, b)) == ast.dump(_resolve(node.right, b))
    return False


def _arg(call: ast.Call, pos: int, kw: str) -> ast.AST | None:
    for k in call.keywords:
        if k.arg == kw:
            return k.value
    return call.args[pos] if len(call.args) > pos else None


def scan(code: str | None) -> Provenance:
    prov = Provenance()
    if not code:
        return prov
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return prov
    b = _Bindings()
    b.visit(tree)

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if _dotted(node.func) not in ("p2s.measure", "p2s.control"):
            continue
        name_node = _arg(node, 0, "name")
        if not (isinstance(name_node, ast.Constant) and isinstance(name_node.value, str)):
            continue
        name = name_node.value
        if _dotted(node.func) == "p2s.measure":
            value = _arg(node, 1, "value")
            if value is not None and _is_typed(value, b):
                prov.typed.setdefault(name, node.lineno)
            continue
        measured, known = _arg(node, 1, "measured"), _arg(node, 2, "known")
        if measured is None:
            continue
        if _is_typed(measured, b):
            prov.control_typed.setdefault(name, node.lineno)
        elif _cancels(measured, b):
            prov.control_cancels.setdefault(name, node.lineno)
        elif known is not None and ast.dump(_resolve(measured, b)) == ast.dump(_resolve(known, b)):
            prov.control_copies_known.setdefault(name, node.lineno)

    try:
        for tok in tokenize.generate_tokens(io.StringIO(code).readline):
            if tok.type == tokenize.COMMENT and _FAKE.search(tok.string):
                prov.fake_comments.append((tok.start[0], tok.string.lstrip("# ").strip()[:120]))
    except (tokenize.TokenError, IndentationError):
        pass
    return prov
