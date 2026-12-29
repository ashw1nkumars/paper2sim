# Reproduction report: arXiv:2612.44637

- Source: arxiv 2612.44637
- Provider: openai
- Spec hash: 05838cf7fdce77def39ca31f643e09d99ca82937d9952d90632af46ac539e14f
- Date: 2026-12-29

## Claim

In the strong-coupling regime, two one-dimensional attractively harmonically coupled run-and-tumble particles with unequal self-propulsion speeds exhibit an emergent repulsion: the stationary effective potential of their separation has its minimum at nonzero separation rather than at zero.

## Headline results

3 of 3 reported numbers reproduced; all 5 open choices decided

| Quantity | Paper | Ours (± 2s) | Status |
| --- | --- | --- | --- |
| number_of_particles | 2 (abstract) | 2 | match (tolerance 0.1) |
| spatial_dimension | 1 (abstract) | 1 | match (tolerance 0.1) |
| number_of_limiting_regimes | 3 (abstract) | 3 | match (tolerance 0.1) |

## Checks and verdict

Judged verdict: **refuted**

Reasons:

- C3 failed: measured 0.2 vs rule in [0.07, 0.13]

| Id | Quantity | Rule | Measured (± 2s) | Status |
| --- | --- | --- | --- | --- |
| C1 | effective_potential_min_separation | > 0.04 | 0.19950 ± 0.00058 | pass |
| C2 | density_ratio_mode_to_zero | > 2 | 129.5 ± 6.9 | pass |
| C3 | effective_potential_min_separation | in [0.07, 0.13] | 0.19950 ± 0.00058 | fail |

Control equal_speed_control_effective_potential_min_separation: measured 0.0005 vs known 0 (tolerance 0.04), passed.

## Open choices and decisions

- U1 The abstract does not state the numerical self-propulsion speeds to simulate.
  - D1 v1=1 and v2=3: The prompt's frozen simulation plan specifies unequal speeds v1=1 and v2=3.
- U2 The abstract does not state the tumble rates or persistence times.
  - D2 gamma1=gamma2=1: The prompt's frozen simulation plan specifies equal symmetric tumble rates of 1.
- U3 The abstract does not state the harmonic coupling strength or relaxation time.
  - D3 lambda=20 with mobility set to 1: The prompt asks for the strong-coupling case with harmonic relaxation rate lambda=20.
- U4 The abstract does not state the simulation duration, burn-in time, time step, or sampling frequency.
  - D4 10 independent event-driven runs, total_time=2500.0, burn_time=200.0, sample_dt=0.025: These fixed values give many post-burn-in samples while keeping the run short; the event-driven update avoids time-step integration bias.
- U5 The abstract does not specify the density-estimation method used to infer the stationary distribution and effective potential.
  - D5 fixed histogram on r in [0,0.25] with 250 bins, Gaussian smoothing sigma=1.5 bins: A fixed histogram directly estimates P(r), and mild predeclared smoothing stabilizes the inferred effective potential minimum.

## Deviations

None recorded.

## Reproduce

Job id: `81a592305992`. The simulation script is in the Code tab of the job page.
