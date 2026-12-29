# Reproduction report: arXiv:2612.44485

- Source: arxiv 2612.44485
- Provider: openai
- Spec hash: 4da96713b61a9bec93bc011d9e55c06763c1b7b17a901b66b311ba84bb32c28b
- Date: 2026-12-29

## Claim

For a noncentral Wishart matrix, the expectation of any nonconstant nondecreasing function of its eigenvalues strictly increases when any eigenvalue of the noncentrality parameter is increased.

## Headline results

no reported numbers in the spec; all 4 open choices decided

The spec lists no reported numbers.

## Checks and verdict

Judged verdict: **supported**

| Id | Quantity | Rule | Measured (± 2s) | Status |
| --- | --- | --- | --- | --- |
| C1 | mean_trace_increase_omega_10_vs_00 | = 1 ± 0.05 | 1.010 ± 0.013 | pass |
| C2 | mean_trace_increase_omega_11_vs_10 | = 1 ± 0.05 | 1.003 ± 0.014 | pass |
| C3 | tail_probability_trace_gt_15_increase_omega_10_vs_00 | > 0.04 | 0.0582 ± 0.0010 | pass |

Control central_trace_mean_matches_chi_square_df: measured 9.99008 vs known 10 (tolerance 0.1), passed.

Control central_trace_tail_gt_15_matches_chi_square_tail: measured 0.131671 vs known 0.132062 (tolerance 0.0066), passed.

## Open choices and decisions

- U1 The abstract does not specify the Wishart dimension, degrees of freedom, or covariance matrix to use in a computational experiment.
  - D1 p=2, n=5, covariance I_2: These are the dimensions, degrees of freedom, and covariance requested in the simulation plan; they are small enough for high-precision Monte Carlo.
- U2 The abstract does not specify which nonconstant nondecreasing function of the eigenvalues should be tested.
  - D2 trace of W and indicator(trace(W) > 15): Both are nonconstant nondecreasing functions of the eigenvalues; the indicator probes strict stochastic tail monotonicity.
- U3 The abstract does not specify the baseline noncentrality eigenvalues or the size of the eigenvalue increase.
  - D3 Omega diagonals (0,0), (1,0), and (1,1): This tests increasing each noncentrality eigenvalue by one while holding the other fixed as specified.
- U4 The abstract does not specify Monte Carlo sample size, random seed, or numerical precision for an empirical reproduction.
  - D4 1,000,000 draws per Omega, numpy default_rng seed 0, float64 arithmetic: This meets the requested minimum sample size while keeping runtime modest and fully reproducible.

## Deviations

None recorded.

## Reproduce

Job id: `e9a0a7d3ae17`. The simulation script is in the Code tab of the job page.
