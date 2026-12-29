# Reproduction report: arXiv:2612.44485

- Source: arxiv 2612.44485
- Provider: openai
- Spec hash: 58f7eda2c2c1f52deee1b0ee62f15ecc64ae23e95568822422d299ba23f0567c
- Date: 2026-12-29

## Claim

For a noncentral Wishart matrix with fixed degrees of freedom and scale, increasing the eigenvalues of the noncentrality matrix strictly increases the expectation of any nonconstant coordinatewise nondecreasing function of the Wishart eigenvalues.

## Headline results

no reported numbers in the spec; all 5 open choices decided

The spec lists no reported numbers.

## Checks and verdict

Judged verdict: **supported**

| Id | Quantity | Rule | Measured (± 2s) | Status |
| --- | --- | --- | --- | --- |
| C1 | mean_trace_diff_omega_2_0_vs_0_0 | = 2 ± 0.08 | 1.997 ± 0.031 | pass |
| C2 | mean_trace_diff_omega_2_3_vs_2_0 | = 3 ± 0.1 | 2.999 ± 0.037 | pass |
| C3 | mean_trace_diff_omega_2_3_vs_0_0 | = 5 ± 0.12 | 4.997 ± 0.035 | pass |
| C4 | tail_prob_lmax_gt_50_diff_omega_64_64_vs_0_0 | > 0.9 | 0.99405 ± 0.00034 | pass |

Control control_same_omega_2_0_mean_trace_diff: measured -0.0263098 vs known 0 (tolerance 0.08), passed.

Control control_same_omega_2_0_tail_prob_diff_lmax_gt_50: measured 0 vs known 0 (tolerance 0.01), passed.

Control control_central_wishart_trace_mean: measured 9.99655 vs known 10 (tolerance 0.2), passed.

## Open choices and decisions

- U1 The paper text does not specify the Wishart dimension, degrees of freedom, or scale matrix for a numerical experiment.
  - D1 Use p=2, n=5, scale I_2.: These are the dimensions, degrees of freedom, and scale specified in the simulation plan and make direct two-eigenvalue checks inexpensive.
- U2 The paper text does not specify which nonconstant nondecreasing eigenvalue function should be used in a simulation.
  - D2 Use trace(lambda)=lambda_1+lambda_2 and the indicator 1{lambda_max>50}.: Both are nonconstant coordinatewise nondecreasing functions of the ordered Wishart eigenvalues.
- U3 The paper text does not specify the actual noncentrality eigenvalues or the size of the increase to test.
  - D3 Use Omega eigenvalue pairs (0,0), (2,0), (2,3), and (64,64).: These are the frozen noncentrality cases requested for small mean shifts and a large-tail-power comparison.
- U4 The paper text does not specify a Monte Carlo sample size or random seed.
  - D4 Use N=200000 Monte Carlo draws per condition and numpy.random.default_rng(0).: This follows the simulation plan while keeping the run reproducible and fast.
- U5 The paper text does not specify a numerical monotone rejection region or threshold for testing power monotonicity.
  - D5 Use the rejection event lambda_max > 50.: This is the frozen monotone eigenvalue rejection region for the tail-probability power check.

## Deviations

None recorded.

## Reproduce

Job id: `d452feee5e06`. The simulation script is in the Code tab of the job page.
