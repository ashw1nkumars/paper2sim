# Reproduction report: arXiv:2612.45157

- Source: arxiv 2612.45157
- Provider: groq
- Spec hash: 507d0854c5b65f60f9eaf6087b1cac0f9ba02e15d10207c6cd64d8ab7bb3ea84
- Date: 2026-12-29

## Claim

In the regime of long persistence (τ_a ≫ τ_λ) the effective diffusion coefficient of an active Ornstein‑Uhlenbeck particle in a tilted periodic potential grows linearly with τ_a, producing a giant enhancement of diffusion near the critical tilt that can be one to two orders of magnitude larger than for short persistence.

## Headline results

0 of 1 reported number reproduced (1 unclear); all 5 open choices decided

| Quantity | Paper | Ours (± 2s) | Status |
| --- | --- | --- | --- |
| max_diffusion_increase_factor | 10 (abstract) | 29 ± 20 | unclear (tolerance 0.5 default, error bar 2s = 19.6 is wider than the tolerance) |

## Checks and verdict

Judged verdict: **inconclusive**

Reasons:

- C1 borderline: measured 29.2 ± 19.6 straddles > 10
- C2 failed: measured 0.311 vs rule < 0.1
- C4 failed: measured 2.11 vs rule < 0.05; C4 has no error bar (judged with s = 0)
- control passive_diffusion failed: measured 0.00168 vs known 0.01

| Id | Quantity | Rule | Measured (± 2s) | Status |
| --- | --- | --- | --- | --- |
| C1 | diffusion_ratio | > 10 | 29 ± 20 | borderline |
| C2 | relative_deviation_linear_scaling | < 0.1 | 0.311 ± 0.068 | fail |
| C3 | perp_active_fraction | > 0.9 | 1.33 ± 0.20 | pass |
| C4 | simulation_theory_error | < 0.05 | 2.11407 | fail |

Control passive_diffusion: measured 0.00167869 vs known 0.01 (tolerance 0.001), failed.

## Open choices and decisions

- U1 Exact value of the critical tilt at which the diffusion peak occurs
  - D1 6.28319: Critical tilt where potential barrier vanishes for V0=1, L=1
- U2 Numerical value defining "weak thermal noise" (e.g., temperature or D_th)
  - D2 0.01000: Weak thermal noise chosen as D_th=0.01
- U3 Active speed v_0 used in the simulations (the claim fixes it only qualitatively)
  - D3 1.00000: Active speed set to unity for convenience
- U4 Time step Δt for the Langevin integrator
  - D4 0.000200: Time step small enough to resolve fastest τ_a
- U5 Number of independent trajectories required for statistical convergence
  - D5 400: Number of trajectories ensures statistical convergence

## Deviations

None recorded.

## Reproduce

Job id: `6599811fe1e6`. The simulation script is in the Code tab of the job page.
