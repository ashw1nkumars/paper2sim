# Reproduction report: Pasted text

- Source: text pasted.txt
- Provider: mock
- Spec hash: 4f58c76aea05e7b5e286c5e4311275ce49d827292e67c0e86d0e1d804b2ae043
- Date: 2026-12-28

## Claim

Monte Carlo estimation of pi (here with a 3D variant of the paper's 2D setup) converges to the true value, with the error shrinking at a rate proportional to 1/sqrt(N) as the number of samples N grows.

## Headline results

1 of 1 reported number reproduced; all 2 open choices decided

| Quantity | Paper | Ours (± 2s) | Status |
| --- | --- | --- | --- |
| error_decay_exponent | -0.5 (abstract) | -0.493 ± 0.022 | match (tolerance 0.1) |

## Checks and verdict

Judged verdict: **supported**

| Id | Quantity | Rule | Measured (± 2s) | Status |
| --- | --- | --- | --- | --- |
| C1 | error_decay_exponent | = -0.5 ± 0.15 | -0.493 ± 0.022 | pass |
| C2 | pi_estimate | = 3.14159 ± 0.05 | 3.143 ± 0.019 | pass |

Control quarter_circle_area: measured 0.78345 vs known 0.785398 (tolerance 0.02), passed.

## Open choices and decisions

- U1 The sample size N is not stated.
  - D1 N = 100000 samples: large enough for an error bar well under the tolerance and fast in the sandbox
- U2 The paper samples a 2D quarter circle; the dimension of the main estimator is left to the reproduction.
  - D2 3D unit ball, scaled to pi: the main estimate uses the unit ball in 3D; the 2D quarter circle is the control

## Deviations

- 3D unit-ball estimate of pi instead of the paper's 2D quarter circle (comparable): still a Monte Carlo estimate of pi with the same 1/sqrt(N) error rate

## Reproduce

Job id: `mock-run`. The simulation script is in the Code tab of the job page.
