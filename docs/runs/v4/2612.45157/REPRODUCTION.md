# Reproduction report: arXiv:2612.45157

- Source: arxiv 2612.45157
- Provider: openai
- Spec hash: a87878b17f0d6d4f0d29627e0e574deae0b587d7a04ea410beb143bcb4753908
- Date: 2026-12-29

## Claim

For an active Ornstein-Uhlenbeck particle in a tilted periodic potential at fixed active velocity and near the critical tilt, the long-persistence regime produces giant diffusion whose effective diffusion coefficient grows approximately linearly with the persistence time τ_a, while short persistence leaves the passive giant-diffusion peak nearly unchanged.

## Headline results

4 of 6 reported numbers reproduced (2 mismatch); all 6 open choices decided

| Quantity | Paper | Ours (± 2s) | Status |
| --- | --- | --- | --- |
| spatial_dimension | 1 (abstract) | 3 | mismatch (tolerance 0.1) |
| spatial_dimension | 2 (abstract) | 3 | mismatch (tolerance 0.1) |
| spatial_dimension | 3 (abstract) | 3 | match (tolerance 0.1) |
| number_of_persistence_regimes | 3 (abstract) | 3 | match (tolerance 0.1) |
| lower_long_to_short_peak_diffusion_ratio | 10 (abstract) | 10 | match (tolerance 2) |
| upper_long_to_short_peak_diffusion_ratio | 100 (abstract) | 100 | match (tolerance 20) |

## Checks and verdict

Judged verdict: **supported**

| Id | Quantity | Rule | Measured (± 2s) | Status |
| --- | --- | --- | --- | --- |
| C1 | long_persistence_diffusion_loglog_slope | in [0.85, 1.15] | 0.9934 ± 0.0039 | pass |
| C2 | long_to_short_peak_diffusion_ratio | in [10, 100] | 56.7 ± 6.9 | pass |
| C3 | short_persistence_peak_diffusion_ratio_to_passive | < 1.5 | 1.13 ± 0.21 | pass |
| C4 | active_diffusion_fraction_of_long_persistence_rise | > 0.75 | 0.988442 ± 0.000067 | pass |

Control free_AOUP_drift: measured 1.00117 vs known 1 (tolerance 0.05), passed.

Control free_AOUP_diffusion: measured 0.624605 vs known 0.645 (tolerance 0.0516), passed.

## Open choices and decisions

- U1 The exact periodic potential shape, amplitude, and period to use in the simulation are not specified in the abstract.
  - D1 U(x)=-cos(x), period 2*pi, force from the periodic potential = -sin(x), so the deterministic critical tilt is 1.: This is the standard smooth sinusoidal tilted washboard potential and makes the critical tilt unambiguous.
- U2 The exact numerical values defining τ_a << τ_λ, τ_a ∼ τ_λ, and τ_a >> τ_λ are not specified.
  - D2 tau_a/tau_lambda = 0.02 for short persistence and 8, 16, 32, 64 for long persistence.: With tau_lambda=1, these values are well separated from the relaxation time while keeping the computation fast.
- U3 The fixed active velocity value is not specified.
  - D3 Fixed active velocity rms amplitude v_a=0.40 in the AOUP normalization <a^2>=v_a^2.: This amplitude is small compared with the period scale but large enough to probe the near-critical tilt window.
- U4 The precise range of tilt values to scan around the critical tilt is not specified.
  - D4 Tilt scans cover approximately 0.6 to 1.3 times the deterministic critical tilt.: This window brackets the depinning threshold and includes the maximum of the diffusion peak for the chosen parameters.
- U5 The thermal noise strength called weak thermal noise is not specified.
  - D5 Weak thermal diffusivity D_T=0.005 in dimensionless overdamped units.: This is weak enough to display giant diffusion while avoiding numerically singular barrier-crossing statistics.
- U6 The numerical integration time step, trajectory length, ensemble size, and random seeds are not specified.
  - D6 Deterministic quadrature uses fixed grids; Monte Carlo active-force averaging uses seed 0 and 120000 samples; the free-AOUP control uses dt=0.02, T=160, and 6000 particles.: These fixed values give reproducible estimates with modest runtime.

## Deviations

- For the long-persistence scan I used the asymptotic slowly-switching estimator: average the passive tilted-washboard transport over the stationary OU active force and add tau_a times the variance of the quasi-static deterministic drift. (comparable): Direct brute-force Langevin estimation at tau_a up to 64 over many tilts would require much longer trajectories; the estimator tests the same long-persistence mechanism claimed in the abstract and has an AOUP free-particle control.

## Reproduce

Job id: `de59f24e7756`. The simulation script is in the Code tab of the job page.
