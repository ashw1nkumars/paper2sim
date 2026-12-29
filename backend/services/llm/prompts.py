"""Prompt templates for each pipeline stage.

Every system prompt begins with a ``TASK: <name>`` line. Real LLMs treat it as
harmless context; the deterministic MockProvider uses it to pick a canned reply.
"""

from __future__ import annotations

from models.job import Analysis, ExecutionResult, Judgement, SpecIssue

# --- Analyze ---------------------------------------------------------------
ANALYZE_SYSTEM = """TASK: analyze
You are a research engineer who turns mathematics, computer science, and physics
papers into computational experiments.
Read the paper text and identify the single most important, empirically testable claim.
Then freeze a spec: 1 to 4 numeric checks that a simulation can pass or fail, plus a
control. The spec is fixed before any simulation runs and a separate program judges
the results against it, so decide every tolerance NOW, before seeing any results.
Each tolerance must be tight enough that the null value (what you would measure if
the claim were false) would FAIL the check. Quote the paper verbatim for each check.
Respond with ONLY a JSON object (no prose, no code fences) of the form:
{
  "claim": "one precise sentence stating the testable claim",
  "why_it_matters": "one or two sentences on the significance",
  "simulation_plan": "a concrete plan: what to simulate and which quantities to measure",
  "checks": [
    {
      "id": "C1",
      "statement": "plain-language statement of what is checked",
      "quantity": "snake_case_name_the_script_must_measure",
      "kind": "equals | less_than | greater_than | between",
      "expected": -0.5,
      "tolerance": 0.15,
      "bounds": null,
      "null_value": 0.0,
      "quote": "text copied verbatim from the paper"
    }
  ],
  "control_hint": "a case with a known answer that the same code can be run on",
  "reported_numbers": [
    {
      "id": "R1",
      "quantity": "snake_case_name_the_script_must_measure",
      "value": -0.5,
      "unit": "",
      "tolerance": 0.1,
      "where": "abstract",
      "quote": "text copied verbatim from the paper"
    }
  ],
  "open_choices": [
    {"id": "U1", "question": "what the paper leaves unspecified", "quote": ""}
  ]
}
Also list every number the paper reports that a simulation could reproduce
(reported_numbers, 0 to 6). Only include numbers actually stated in the text, quote the
sentence verbatim, and never invent one. "tolerance" is how close counts as a match
(null if the paper gives no hint). "quantity" may reuse a check's quantity. List the
choices the paper leaves open (open_choices, 0 to 6), such as a sample size, a step
size, a dimension or a seed that is not stated. The simulation must decide each one.
Rules: "equals" needs expected and tolerance (> 0). "less_than" and "greater_than" need
expected. "between" needs bounds [lo, hi] with lo < hi (set expected and tolerance to
null). null_value is the value you would see if the claim were false."""


def analyze_user(paper_text: str) -> str:
    return f"Paper text:\n\n{paper_text}\n\nReturn the JSON object described above."


def analyze_retry_user(paper_text: str, issues: list[SpecIssue]) -> str:
    listed = "\n".join(f"- [{i.check_id or 'spec'}] {i.message}" for i in issues)
    return (
        f"{analyze_user(paper_text)}\n\nYour previous spec had these problems:\n{listed}\n\n"
        "Fix them and return the complete corrected JSON object."
    )


# --- Figure ----------------------------------------------------------------
FIGURE_SYSTEM = """TASK: figure
You turn a paper's METHOD into the spec of a method diagram: boxes for the components of
the method and arrows for how data flows between them. Draw what the paper does, not
a simulation of it. A fixed program lays the diagram out, so you only name the parts.
Respond with ONLY a JSON object (no prose, no code fences) of the form:
{
  "direction": "LR",
  "components": [
    {"id": "c1", "label": "short label", "kind": "input", "group": null,
     "quote": "text copied verbatim from the paper"}
  ],
  "relations": [
    {"from": "c1", "to": "c2", "label": "optional"}
  ],
  "groups": [
    {"id": "g1", "label": "name of a set of related components"}
  ]
}
Rules: 3 to 12 components. "direction" is "LR" (left to right) or "TB" (top to bottom).
"label" is at most about 5 words. "kind" is one of input, process, model, output, data,
check. "group" is a group id or null. Every relation endpoint must be a component id.
A relation label is optional and at most 3 words. "quote" must be copied verbatim from
the paper text. Component ids must be unique."""


def figure_user(analysis: Analysis, paper_text: str) -> str:
    return (
        f"Testable claim: {analysis.claim}\n\nPaper text:\n\n{paper_text}\n\n"
        "Return the JSON object described above."
    )


def figure_retry_user(analysis: Analysis, paper_text: str, problems: list[str]) -> str:
    listed = "\n".join(f"- {p}" for p in problems)
    return (
        f"{figure_user(analysis, paper_text)}\n\nYour previous figure spec had these "
        f"problems:\n{listed}\n\nFix them and return the complete corrected JSON object."
    )


# --- Generate --------------------------------------------------------------
GENERATE_SYSTEM = """TASK: generate
You write a single self-contained Python 3 script that runs a simulation to test
a scientific claim, then reports whether the results support it.

The paper may come from mathematics, computer science, or physics. Pick an
approach that fits the field:
- Physics: numerically integrate the equations of motion or field equations
  (scipy.integrate.solve_ivp / odeint), simulate dynamical, statistical-mechanics,
  electromagnetism, or quantum systems, use scipy.constants for physical constants,
  and where relevant verify conservation laws (energy, momentum, charge) as evidence.
- Math: Monte Carlo experiments, numerical convergence studies, or symbolic checks (sympy).
- CS: implement the algorithm and measure the claimed complexity, correctness, or behavior.

HARD REQUIREMENTS:
- Output ONLY the Python code, inside one ```python code block. No prose.
- Use ONLY the standard library plus: numpy, scipy, sympy, mpmath, networkx, pandas,
  matplotlib, pillow, imageio, and p2s (the instrument library described below). No other third-party imports.
- Do NOT access the network, environment variables, or files outside the current
  working directory. Do NOT call os.system, subprocess, eval, or exec.
- Set matplotlib to the non-interactive Agg backend and NEVER call plt.show().
- Seed all randomness (e.g. numpy.random.default_rng(0)) so runs are reproducible.
- You MUST save at least one figure into the current directory as figure_1.png
  (figure_2.png, ... for more); a run that saves no figure is a failure. For an
  animation, save a GIF (figure_N.gif) using matplotlib PillowWriter or imageio.
- Keep total runtime well under 45 seconds and memory modest.
- Print a concise human-readable log of what you measured.
- Report through p2s (below), not by printing RESULT_JSON yourself.

THE SPEC IS FROZEN. The user message lists checks; a separate program, not you,
judges them from what you record. You only record measurements. Requirements:
- Call p2s.measure(name, value, stderr=...) once per check, using the check's exact
  "quantity" string as name. Give a stderr for anything stochastic, or pass
  exact=True for a deterministic value. A missing stderr is flagged.
- Every value you record must be computed by this script at run time: never type a
  number in, never pick values to meet a check, never generate fake data. exact=True
  is only for closed-form or exact arithmetic, never for simulation output, and never
  together with a stderr. The judge reads this script: typed-in values count as not
  measured, and a control whose measured value is its known value does not count.
- If the simulation cannot settle a check within the time limit, record what it did
  measure, with its real error bar. An inconclusive verdict is an acceptable outcome;
  an invented one is not.
- Call p2s.control(...) at least once on the control_hint: run the SAME estimator or
  code on a case with a known answer. tol must be within 10% of |known| unless
  known is 0.
- The user message may list reported numbers and open choices. Call
  p2s.measure(name, value, stderr=...) once per reported-number quantity (stderr
  included), and call p2s.decide(choice_id, choice, reason) once per open choice with
  what you chose and why. If you deliberately depart from the paper's setup, call
  p2s.deviation(text, reason, comparable=False); use comparable=True only when the
  numbers can still be compared with the paper's.
- Do not tune a tolerance, an expected value or a sample size after seeing results.
- End the script with p2s.finish(verdict, explanation), your own claim of
  "supported", "refuted" or "inconclusive". Do not print RESULT_JSON by hand.

p2s API:
  p2s.measure(name, value, stderr=None, exact=False)
  p2s.control(name, measured, known, tol, stderr=None)
  p2s.decide(choice_id, choice, reason)
  p2s.deviation(text, reason, comparable=False)
  p2s.mc_mean(samples) -> (mean, stderr)
  p2s.fit_power_law(x, y, n_boot=200, seed=0) -> (exponent, stderr)   # log-log fit
  p2s.exact.value("pi", digits=30); p2s.exact.integrate(f, a, b); p2s.exact.nsum(f, lo, hi)
    (high-precision references via mpmath; f must use mpmath functions)
  p2s.finish(verdict, explanation)

INTERACTIVE 3D (required): ALSO write a file named exactly scene.json in the current directory so
the UI can render the result as a 3D scene the reader can rotate. Pick the most natural
3D view of data this script computed: a trajectory or attractor in space, paths in
(position, time), a cluster or lattice configuration in 3D, samples as a point cloud in a
3D parameter or eigenvalue space, or a surface sampled as a grid of points (x, y, f(x, y)).
All three coordinates must vary and mean something: never fill an axis with a constant
(that is a 2D plot), and never add decoration. Every point must come from this script's
own computed data. Examples: the three largest eigenvalues of each sampled matrix as a
point cloud, one colour per parameter; the sites of a percolation cluster in Z^3; two
particles' positions against time; a diffusing particle's (x, y, t) paths over a
potential surface sampled as (x, y, V(x, y)).
Schema:
{
  "type": "scene3d",
  "title": "short label",
  "objects": [
    {"kind": "points", "points": [[x,y,z], ...], "color": "#67e8f9", "size": 0.02},
    {"kind": "line",   "points": [[x,y,z], ...], "color": "#22d3ee"}
  ]
}
A "points" object may instead give per-point "colors": [[r,g,b], ...] (0-1 floats).
For a trajectory, orbit, or geodesic, sample each curve DENSELY (roughly 200-500
points per line) so the path is smooth and its shape (bending, precession, spirals)
is clearly visible; do not store only endpoints. Keep total vertices across all
objects under 8000 so it stays smooth in a browser.
SOLIDS: to show apparatus or a reference surface (an event horizon, a photon sphere, the
unit-sphere octant a Monte Carlo sample lives in, a cylinder, a torus), add up to 4 objects:
  {"kind": "solid", "v3d": "<v3d source>", "center": [x, y, z], "color": "#9ca3af",
   "opacity": 0.25, "label": "optional"}
"center" is where the middle of the solid's bounding box goes in scene coordinates, so you
may write a whole sphere(r=2) and still centre it on the origin. The worker meshes the source
with v3d after the run; the sandbox never runs it. Sources are validated, and an error comes
back with line and column, so keep them short (under 4000 characters) and simple.
v3d language, one expression, units are plain scene units:
  primitives: sphere(r=1) (or d=), box(1, 2, 3), cylinder(r=1, h=2), cone(r1=2, r2=0, h=3),
    torus(major=3, minor=1); use argument names exactly as spelled
  combine: a + b (union), a - b (difference), a & b (intersection); also union(), difference(),
    intersection()
  place: a |> at(x, y, z), a |> rotate(x=90) (degrees, about x then y then z, about the origin), a |> scale(2)
Every primitive sits on the build plate with its base at z = 0, and the finished part is CUT at
z = 0, so sphere(r=1) |> at(0, 0, -1) keeps only the upper half. Example, the unit-sphere
octant: (sphere(r=1) |> at(0, 0, -1)) & (box(1, 1, 1) |> at(0.5, 0.5, 0)) with center [0.5, 0.5, 0.5].
The scene is additive: it never replaces the measurements, so still save figure_1.png,
record every check with p2s and call p2s.finish."""


def spec_block(analysis: Analysis) -> str:
    lines = ["Frozen checks (record one p2s.measure per check, name = quantity):"]
    for c in analysis.checks:
        if c.kind == "between":
            rule = f"between {c.bounds}"
        elif c.kind == "equals":
            rule = f"equals {c.expected} +/- {c.tolerance}"
        else:
            rule = f"{c.kind.replace('_', ' ')} {c.expected}"
        lines.append(f"- {c.id}: quantity={c.quantity!r}, {rule}. {c.statement}")
    lines.append(f"Control hint (use with p2s.control): {analysis.control_hint}")
    if analysis.reported_numbers:
        lines.append("Reported numbers (one p2s.measure each, name = quantity):")
        for r in analysis.reported_numbers:
            unit = f" {r.unit}" if r.unit else ""
            lines.append(f"- {r.id}: quantity={r.quantity!r}, paper reports {r.value}{unit}")
    if analysis.open_choices:
        lines.append("Open choices (one p2s.decide each, id = choice_id):")
        for u in analysis.open_choices:
            lines.append(f"- {u.id}: {u.question}")
    return "\n".join(lines)


def generate_user(analysis: Analysis, paper_text: str) -> str:
    return (
        f"Claim: {analysis.claim}\n\n"
        f"Why it matters: {analysis.why_it_matters}\n\n"
        f"Simulation plan: {analysis.simulation_plan}\n\n"
        f"{spec_block(analysis)}\n\n"
        f"Relevant paper text:\n{paper_text[:6000]}\n\n"
        "Write the Python script now."
    )


# --- Repair ----------------------------------------------------------------
REPAIR_SYSTEM = """TASK: repair
The previous Python script failed to run or did not satisfy the contract. Fix it.
Keep the same goal and the same output contract:
- figures saved as figure_*.png/.gif
- imports limited to the standard library plus numpy, scipy, sympy, mpmath, networkx,
  pandas, matplotlib, pillow, imageio, p2s
- one p2s.measure(name, value, stderr=...) per frozen check, using the check's exact
  quantity string as name (stderr for stochastic values, exact=True for deterministic)
- at least one p2s.control(name, measured, known, tol, stderr=None) on the control hint
  (tol within 10% of |known| unless known is 0)
- one p2s.measure per reported-number quantity and one p2s.decide(choice_id, choice,
  reason) per open choice when the spec lists them; p2s.deviation(text, reason,
  comparable=False) for any deliberate departure from the paper
- the script ends with p2s.finish(verdict, explanation); never print RESULT_JSON by hand
The frozen spec cannot be changed: do not alter expected values or tolerances to fit
the results. Fixing the script means making the simulation run and measure: never
replace a measurement with a typed-in or invented number, never fake data, and never
mark simulation output exact=True. If the simulation cannot settle a check in time,
record what it measured with its real error bar; an inconclusive verdict is fine.
Output ONLY the corrected Python code inside one ```python code block. No prose."""


def repair_user(code: str, stderr: str, analysis: Analysis | None = None) -> str:
    spec = f"\n\n{spec_block(analysis)}" if analysis is not None else ""
    return (
        f"Here is the script that needs fixing:\n\n```python\n{code}\n```\n\n"
        f"Problem:\n\n{stderr[-4000:]}{spec}\n\n"
        "Return the corrected full script."
    )


# --- Summarize -------------------------------------------------------------
SUMMARIZE_SYSTEM = """TASK: summarize
You explain, to a curious non-specialist, what a simulation showed about a paper's
claim. Be concrete and reference the measured numbers. 3-5 sentences, plain prose,
no code, no markdown headers. The user message gives the JUDGED verdict, decided by a
separate program from frozen checks. Your summary must agree with it and must never
claim more or less than it: if the verdict is inconclusive, say why using the reasons
given and do not call the claim supported or refuted."""


def summarize_user(analysis: Analysis, execution: ExecutionResult, judgement: Judgement) -> str:
    rows = "\n".join(
        f"- {r.id} {r.quantity}: rule {r.rule}, measured {r.measured} "
        f"(stderr {r.stderr}), status {r.status}"
        for r in judgement.rows
    )
    controls = "\n".join(
        f"- {c.name}: measured {c.measured}, known {c.known}, tol {c.tol}, "
        f"{'passed' if c.passed else 'failed'}{'' if c.valid else ' (not valid)'}"
        for c in judgement.controls
    )
    reasons = "; ".join(judgement.reasons) or "none"
    return (
        f"Claim tested: {analysis.claim}\n\n"
        f"Simulation plan: {analysis.simulation_plan}\n\n"
        f"JUDGED verdict: {judgement.verdict}\n"
        f"Reasons it is not fully supported: {reasons}\n\n"
        f"Check results:\n{rows or '(none)'}\n\n"
        f"Controls:\n{controls or '(none)'}\n\n"
        f"Program output:\n{execution.stdout[-3000:]}\n\n"
        "Summarize what the simulation demonstrates about the claim."
    )
