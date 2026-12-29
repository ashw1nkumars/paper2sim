# Reproduction report: arXiv:2612.44905

- Source: arxiv 2612.44905
- Provider: openai
- Spec hash: 7e75b86187b971ad32ea1e1804eea417d2aa3402f736b3f8f23a4620e5beee3e
- Date: 2026-12-29

## Claim

At criticality, the one-arm probability in nearest-neighbor Bernoulli bond percolation on \(\mathbb Z^d\) is asymptotically larger than \(R^{-d/3}\), in particular it decays no faster than a constant times \(R^{-d/3}\).

## Headline results

6 of 6 reported numbers reproduced; all 5 open choices decided

| Quantity | Paper | Ours (± 2s) | Status |
| --- | --- | --- | --- |
| minimum_dimension_considered | 2 (abstract) | 2 | match (tolerance 0.1 default) |
| minimum_radius_for_bound | 1 (abstract) | 1 | match (tolerance 0.05 default) |
| lower_bound_power_per_dimension | 0.333333 (abstract) | 0.333333 | match (tolerance 0.0167 default) |
| dimension_with_predicted_power | 6 (abstract) | 6 | match (tolerance 0.3 default) |
| predicted_power_dimension_six | -2 (abstract) | -2 | match (tolerance 0.3) |
| logarithmic_alpha_upper_bound | 0.111111 (abstract) | 0.111111 | match (tolerance 0.00556 default) |

## Checks and verdict

Judged verdict: **supported**

| Id | Quantity | Rule | Measured (± 2s) | Status |
| --- | --- | --- | --- | --- |
| C1 | fitted_decay_exponent_d2 | < 0.666667 | 0.102 ± 0.022 | pass |
| C2 | normalized_ratio_growth_d2 | > 3 | 7.13 ± 0.52 | pass |
| C3 | log_improvement_ratio_d2_alpha_0_1 | > 2 | 6.57 ± 0.48 | pass |

Control p_equals_one_same_connectivity_code_decay_exponent: measured -0 vs known 0 (tolerance 1e-09), passed.

## Open choices and decisions

- U1 How many independent Monte Carlo samples should be used at each radius?
  - D1 500 independent Leath-growth samples, each grown once to R=512: This keeps runtime modest while giving binomial standard errors small enough to distinguish the large exponent gap in d=2.
- U2 Which finite set of radii should represent the asymptotic statement over all R?
  - D2 R = {16, 32, 64, 128, 256, 512}: These are the radii specified in the simulation plan and span a factor of 32 on a log scale.
- U3 Which lattice distance or norm should define the event of reaching distance R?
  - D3 L_infinity lattice distance: The event is reaching max(\|x\|, \|y\|) >= R, matching the requested L_infinity distance.
- U4 Which boundary padding or finite-box truncation should be used to avoid censoring paths before distance R?
  - D4 No censoring before R: clusters are explored until death or first hit of L_infinity radius 512: For a one-arm event to radius R, paths outside R are irrelevant, so stopping on first hit avoids finite-box censoring.
- U5 Which random seed or random-number generator should be used?
  - D5 numpy.random.default_rng(0): A fixed modern NumPy generator seed makes the Monte Carlo run reproducible.

## Deviations

- The numerical experiment tests the d=2 critical square-lattice case over finite radii rather than proving the all-dimensions asymptotic theorem. (comparable): The frozen checks are explicitly two-dimensional finite-scale Monte Carlo quantities.

## Reproduce

Job id: `23e847964b95`. The simulation script is in the Code tab of the job page.
