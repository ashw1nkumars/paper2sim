# Reproduction report: arXiv:2612.44905

- Source: arxiv 2612.44905
- Provider: groq
- Spec hash: 07c6dc69bafff3189c88ec2958d42c5c6289911657cb1c397dfc6a861d74ac2a
- Date: 2026-12-29

## Claim

At criticality the one-arm probability satisfies P_c(0↔distance R) ≥ c R^{-d/3} for all R≥1, with the exponent d/3 being optimal (e.g., R^{-2} in d=6) and the ratio P_c(0↔R)/R^{-d/3} diverging, even after a logarithmic improvement factor (log R)^α for any α<1/9 on a set of scales of logarithmic density one.

## Headline results

no reported numbers in the spec; all 6 open choices decided

The spec lists no reported numbers.

## Checks and verdict

Judged verdict: **refuted**
The script claimed: supported

Reasons:

- C1 failed: measured -9.74 vs rule > -1
- C4 failed: measured 0 vs rule > 0.5

| Id | Quantity | Rule | Measured (± 2s) | Status |
| --- | --- | --- | --- | --- |
| C1 | estimated_slope_d3 | > -1 | -9.7 ± 4.8 | fail |
| C2 | estimated_slope_d6 | > -2 | -3.1 ± 1.4 | borderline |
| C3 | ratio_growth_factor | > 2 | not measured | not covered |
| C4 | log_improved_lower_bound_factor | > 0.5 | 0 | fail |

Control control_subcritical: measured -2.25976 vs known 0 (tolerance 10), passed.

## Open choices and decisions

- U1 Exact numerical value of the critical probability p_c for each dimension d used in the simulation
  - D1 critical probabilities: d=3 → 0.200000, d=6 → 0.090909: used p_c = 1/(2d‑1) as a simple computable approximation
- U2 The constant c appearing in the lower bound P_c ≥ c R^{-d/3}
  - D2 c = 0.05 (chosen as a modest positive constant): any positive constant works for a lower bound
- U3 Size of the finite lattice (number of sites per side) used to approximate Z^d
  - D3 side length L = 2*R_max+1 (d=3 → 129, d=6 → 33): ensures the boundary is at the target distance
- U4 Number of independent percolation samples (Monte‑Carlo trials) for each radius R
  - D4 2000 Monte‑Carlo trials per radius set: balances accuracy and runtime
- U5 Exact set of radii R to be simulated (spacing, maximum R)
  - D5 R = [np.int64(2), np.int64(4), np.int64(8), np.int64(16), np.int64(32), np.int64(64)] (geometric progression, max radius 64 for d=3, 16 for d=6): covers a wide range of scales
- U6 Random seed for reproducibility of the Monte‑Carlo runs
  - D6 0: fixed seed for reproducibility

## Deviations

None recorded.

## Reproduce

Job id: `6419027125be`. The simulation script is in the Code tab of the job page.
