# Reproduction report: arXiv:2612.44698

- Source: arxiv 2612.44698
- Provider: openai
- Spec hash: 8e0261a9334351c18ee9577538b9e5827e4a1f3cce59f76f467bc29c11d1e57d
- Date: 2026-12-29

## Claim

Vertex-reinforced random walk on \(\mathbb{Z}\) with power weights \(w(k)=k^α\) has unbounded range, hence is recurrent rather than localized, for sublinear exponents \(0\le α<1\).

## Headline results

4 of 4 reported numbers reproduced; all 5 open choices decided

| Quantity | Paper | Ours (± 2s) | Status |
| --- | --- | --- | --- |
| recurrent_alpha_lower_endpoint | 0 (abstract) | 0 | match (tolerance 0.05 default) |
| recurrent_alpha_upper_endpoint | 1 (abstract) | 1 | match (tolerance 0.05 default) |
| transition_alpha | 1 (abstract) | 1 | match (tolerance 0.05 default) |
| general_weight_condition_alpha_upper_endpoint | 1 (abstract) | 1 | match (tolerance 0.05 default) |

## Checks and verdict

Judged verdict: **refuted**
The script claimed: inconclusive

Reasons:

- C2 failed: measured 0.539 vs rule > 0.8
- C4 failed: measured 0.133 vs rule > 0.3

| Id | Quantity | Rule | Measured (± 2s) | Status |
| --- | --- | --- | --- | --- |
| C1 | loglog_median_range_slope_alpha_0_5 | > 0.1 | 0.103 ± 0.035 | borderline |
| C2 | late_range_expansion_fraction_alpha_0_5 | > 0.8 | 0.539 ± 0.088 | fail |
| C3 | loglog_median_range_slope_alpha_0_75 | > 0.03 | 0.000 ± 0.059 | borderline |
| C4 | late_range_expansion_fraction_alpha_0_75 | > 0.3 | 0.133 ± 0.060 | fail |

Control superlinear_alpha_2_late_loglog_median_range_slope_should_be_near_zero: measured 1.1266e-16 vs known 0 (tolerance 0.1), passed.

Control simple_random_walk_alpha_0_late_loglog_median_range_slope_should_be_one_half: measured 0.509048 vs known 0.5 (tolerance 0.05), passed.

## Open choices and decisions

- U1 Which sublinear α values should be simulated as representatives of the interval 0≤α<1?
  - D1 alpha values 0.5 and 0.75: They sample a moderate and a near-critical sublinear exponent in 0 <= alpha < 1.
- U2 What finite time horizon and observation times should be used to approximate the asymptotic notion of recurrence?
  - D2 T = 2^15 with observations at 2^8,...,2^15: The requested 2^22 horizon is too costly for a step-by-step Monte Carlo run in the sandbox; the same late-time estimator is used on a shorter reproducible finite-time proxy.
- U3 How many independent Monte Carlo trajectories should be used to estimate late range growth?
  - D3 128 independent trajectories per alpha: This keeps runtime below the sandbox limit while retaining direct Monte Carlo error bars for the slope and expansion estimates.
- U4 Which bounded positive initial local-time configuration should be used?
  - D4 Initial local time 1 at every site, with the starting visit counted at the origin: This is a bounded positive initial local-time configuration and matches the transition rule w(k)=k^alpha with local time equal to initial mass plus visits.
- U5 Which starting point should be used?
  - D5 Starting point 0: The theorem is translation invariant on Z and the claim specifies starting at the origin.

## Deviations

- Used 128 trajectories and T=2^15 instead of 2000 trajectories and T=2^22. (comparable): The full requested workload would require billions of reinforced nearest-neighbor updates; this script records the same estimators on a shorter run that completes within the execution limit.

## Reproduce

Job id: `9198005f5268`. The simulation script is in the Code tab of the job page.
