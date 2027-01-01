# Reproduction report

Besides pass or fail, each run answers a second question: **how close is this to what the paper reports?** The analysis lists the numbers the paper states that a simulation could reproduce (`reported_numbers`, each with a verbatim quote and where it appears) and the choices the paper leaves open (`open_choices`, such as a sample size or a dimension). The script measures the former with `p2s.measure` and records its answer to the latter with `p2s.decide`; any deliberate departure from the paper goes in `p2s.deviation`. [`services/reproduction.py`](../backend/services/reproduction.py) then builds the report from the frozen spec and `checks.json` alone, and it never changes the verdict.

The report has four parts:

- **Reported vs measured.** One row per reported number: the paper's value, ours with a 2s error bar, the difference, and a status: `match`, `mismatch`, `unclear` (the error bar straddles the tolerance), `not measured`, or `not comparable` (a recorded deviation says the numbers should not be compared). A number with no stated tolerance uses a default of 5% of its value (0.05 when the value is 0) and says so. The rule is the gate's: an error bar wider than the tolerance cannot confirm a match.
- **Open choices and decisions.** Each choice the paper leaves open (`U1`, `U2`, ...) next to the decision the simulation took (`D1`, `D2`, ...) and why. Undecided choices are listed as such.
- **Deviations.** What the simulation did differently from the paper, with a reason and whether the numbers stay comparable.
- **Headline**, for example `1 of 1 reported number reproduced; all 2 open choices decided`.

![The Reproduction tab of the mock run: the headline, a paper-vs-measured table with one match, two open choices with decisions and one deviation](img/v2/reproduction-desktop.png)

The tab has a **Download REPRODUCTION.md** link, backed by `GET /api/jobs/{id}/reproduction.md`. This is the mock run's real file (the full one is in [`frontend/e2e/mock-run`](../frontend/e2e/mock-run/REPRODUCTION.md)), shortened to the parts above:

```markdown
# Reproduction report: Pasted text

- Source: text pasted.txt
- Provider: mock

## Headline results

1 of 1 reported number reproduced; all 2 open choices decided

| Quantity | Paper | Ours (± 2s) | Status |
| --- | --- | --- | --- |
| error_decay_exponent | -0.5 (abstract) | -0.493 ± 0.022 | match (tolerance 0.1) |

## Open choices and decisions

- U1 The sample size N is not stated.
  - D1 N = 100000 samples: large enough for an error bar well under the tolerance and fast in the sandbox
- U2 The paper samples a 2D quarter circle; the dimension of the main estimator is left to the reproduction.
  - D2 3D unit ball, scaled to pi: the main estimate uses the unit ball in 3D; the 2D quarter circle is the control

## Deviations

- 3D unit-ball estimate of pi instead of the paper's 2D quarter circle (comparable): still a Monte Carlo estimate of pi with the same 1/sqrt(N) error rate
```

The real file also repeats the claim, the checks table with the verdict and the control, and the spec hash.
