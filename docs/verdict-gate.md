# How a verdict is judged

The idea: **the environment judges, the script only claims.** A model that writes the experiment and also grades it will tend to grade itself kindly, so the grading moved out of the script.

## 1. The frozen spec

The analysis step returns, besides the claim, a list of **checks**. Each is a numeric rule with its tolerance fixed *before any simulation exists*, the null value (what you would see if the claim were false) and a verbatim quote from the paper. This is the mock provider's first check, as the model returns it:

```json
{
  "id": "C1",
  "statement": "The RMS error of the estimate decays as N to the power -0.5.",
  "quantity": "error_decay_exponent",
  "kind": "equals",
  "expected": -0.5,
  "tolerance": 0.15,
  "bounds": null,
  "null_value": 0.0,
  "quote": "the absolute error shrinking at a rate proportional to 1/sqrt(N)"
}
```

`kind` is `equals` (expected +/- tolerance), `less_than`, `greater_than` or `between` (`bounds: [lo, hi]`). The spec also carries a `control_hint`, the `reported_numbers` the paper states, and the `open_choices` it leaves unspecified (both feed the [reproduction report](reproduction-report.md#reproduction-report)).

Before it is frozen, [`lint_spec`](../backend/services/spec.py) rejects a spec that has no checks, duplicate ids, an empty quantity, an unknown kind, a `between` without `lo < hi`, or a **non-discriminating** check: one where the null value would already pass. Quotes that do not occur in the paper text are flagged as **untraced** warnings. If the lint finds errors the model is asked **once** to fix them; if errors remain, the run is judged `inconclusive` with the reason. The surviving spec is hashed (sha256 of its canonical JSON) and the hash and timestamp are stored on the job, shown in the Checks tab as `spec frozen`.

## 2. The `p2s` instruments

Generated scripts import `p2s` ([`backend/sandbox_lib/p2s`](../backend/sandbox_lib/p2s)), a small tested library. It records; it never decides:

```python
import p2s

est, se = p2s.mc_mean(6.0 * inside)                    # estimate plus its standard error
k, k_se = p2s.fit_power_law(grid, rmse, n_boot=400)    # log-log slope plus a bootstrap error

p2s.measure("error_decay_exponent", k, stderr=k_se)    # name = the check's exact quantity string
p2s.measure("pi_exact_check", 3.14159, exact=True)     # deterministic values say so
p2s.control("quarter_circle_area", ctrl, known=0.785398, tol=0.02, stderr=ctrl_se)
p2s.decide("U1", "N = 100000 samples", "fast enough for the sandbox")   # an open choice
p2s.deviation("3D ball instead of 2D", "same error rate", comparable=True)
p2s.finish("supported", "short explanation")           # the script's CLAIM
```

`p2s.exact` adds high-precision references via `mpmath` (`value`, `integrate`, `nsum`). On `finish` (or at exit, so partial measurements survive a crash) p2s writes `checks.json` into the run directory. `RESULT_JSON: {...}` is **still printed** as the last line for compatibility, and the old `result_json` field is still filled, but the verdict no longer comes from it.

## 3. What the gate decides, per check

Every number carries an error bar of **2 standard errors** (`exact=True` means 0, unless the same measurement also records a `stderr`: then the error bar is used and the row is flagged `exact_with_stderr`). [`gate.judge`](../backend/services/gate.py) gives each check one status:

| Status | Rule (`s` = standard error, `tol` = tolerance, `e` = expected) |
|--------|------------------------------------------------------------------|
| **pass** | `equals` / `between`: `2s <= tol` and the measured value is within `tol` of `e` (for `between`, `e` is the midpoint and `tol` the half-width). `less_than`: `m + 2s < e`. `greater_than`: `m - 2s > e`. |
| **fail** | `equals` / `between`: `2s <= tol` and the distance to `e` exceeds `tol + 2s`. `less_than`: `m - 2s > e`. `greater_than`: `m + 2s < e`. |
| **borderline** | The error bar straddles the rule: neither a pass nor a fail can be claimed. |
| **underpowered** | `equals` / `between` only: the error bar is wider than the tolerance (`2s > tol`), so the test could not have told pass from fail however the value fell. The reason says by how much. |
| **not covered** | The spec's quantity was never measured, was recorded without a finite value, or its value is typed into the script (see [Typed-in numbers and hollow runs](#5-typed-in-numbers-and-hollow-runs)). A dropped check is never silently ignored. |

A stochastic value recorded without a `stderr` is judged with `s = 0` and flagged `no_error_bar`.

## 4. Controls

A **positive control** is the same code run on a case with a known answer (the `control_hint`; in the mock run, the same estimator on the 2D quarter circle, whose area is pi/4). It proves the pipeline *can* measure the truth, so a failed check means something. A control is **valid** only if its tolerance is at most **10% of `|known|`** (an absolute tolerance is allowed when `known` is 0); a looser one is flagged `too_loose`. A control whose nonzero value repeats a check's measurement is flagged `repeats C1` (or whichever check) and is not valid either: it is the result checking itself, not an independent known answer. It **passes** when `|measured - known| <= tol` and `2s <= tol`.

## 5. Typed-in numbers and hollow runs

The gate also reads the script. [`services/provenance.py`](../backend/services/provenance.py) parses it and finds the cheap forgeries, the ones that turned up when [this week's papers](runs/README.md#five-papers-from-this-week-2026-12-29) went through the pipeline:

- a `p2s.measure` whose value is a literal, or a name only ever bound to literals (`ratio = 2.0`): that check is **not covered**, flagged `typed_in`;
- a `p2s.control` whose measured value is typed in (`typed_in`), is the very expression passed as `known` (`copies_known`), or subtracts or divides a value by itself (`x - x`, `cancels_itself`): that control is **not valid**, because it cannot fail;
- a comment in which the script says its data is not measured ("we fabricate", "fake data", "chosen to satisfy the thresholds", "not derived from a simulation"): the verdict is **inconclusive**, with the line quoted;
- a `p2s.deviation(..., comparable=False)`: by its own account the run tested a different setup from the paper's (one script moved a percolation claim stated for d >= 2 to d = 1, where every bond is open), so it can neither support nor refute the claim, and the verdict is **inconclusive**.

In the repair loop the typed-in and copied values go back to the model as a problem to fix (deviations do not, so a script is never pushed to relabel one as comparable), with the instruction that an inconclusive verdict is acceptable and an invented number is not. The generate and repair prompts say so up front.

## 6. The verdict

| Judged verdict | When |
|----------------|------|
| **supported** | At least one valid control passed and **every** check is `pass`. |
| **refuted** | At least one valid control passed and **at least one** check is `fail`. |
| **inconclusive** | Anything else: no valid passing control, or a check is `borderline`, `underpowered` or `not covered`, or the frozen spec was invalid. |

Every verdict carries its **reasons** (for example `C1 failed: measured -0.02 vs rule = -0.5 ± 0.15`, or `C2 underpowered: 2s = <error bar> > tolerance <tolerance>`), shown in the Checks tab. The job stores the script's own `p2s.finish` claim in `verdict_claimed` and the judged result in `verdict`; the paper sheet's stamp shows the judged verdict and, when the script disagreed, a `script claimed: ...` line.

## Claimed vs judged

![The Checks tab of a constructed example: a REFUTED stamp with 'script claimed: supported', and two failed checks](img/v2/checks-claimed-vs-judged-desktop.png)

> This is a **constructed example**, not a real run. It takes the mock run's real output, edits two measurements (`error_decay_exponent` to -0.02 and `pi_estimate` to 3.4), keeps the script's claim of `supported`, and feeds the result through the real `gate.judge` (see [`make_mock_run.py`](../frontend/e2e/make_mock_run.py)). The gate refutes it because the control still passes and both checks fail.

The unedited mock run, with the same spec and a pass on both checks, looks like this:

![The Checks tab of the mock run: SUPPORTED, two passing checks and a passing control](img/v2/checks-desktop.png)

## What the gate cannot do

The gate stops a script from grading itself, from moving the goalposts after seeing results (the tolerances are frozen and hashed), from quietly dropping a check (`not covered`), and from declaring victory on a test too noisy to tell either way (`underpowered`). Since 2026-12-29 it also refuses numbers typed into the script, controls that copy their known value or cancel themselves, scripts that say their data is fake, and runs that declare their setup not comparable with the paper ([Typed-in numbers and hollow runs](#5-typed-in-numbers-and-hollow-runs)). It still **cannot catch every fabrication**: a number computed from invented data, with no comment admitting it, looks like any other computation, and the measurements still come from model-written code. The positive control makes honest mistakes visible (a broken estimator fails its own control), and the spec and the code are there to read, but a careful forgery of a plausible measurement would pass. Treat a `supported` stamp as "the recorded measurements satisfy a spec fixed in advance", not as proof the code is right. A second implementation, or independently computed reference values, would be needed to close that gap.
