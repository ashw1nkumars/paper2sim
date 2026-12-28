# Reproduction report: arXiv:2406.02200

- Source: arxiv 2406.02200
- Provider: google
- Spec hash: 50b730c38558c24069cd6080a12f2690d0943468bbab215ca0da49a62d808fac
- Date: 2026-12-28

## Claim

In the absence of gravitational potential, the double spring pendulum exhibits S1 rotational symmetry, conserving total angular momentum as an additional first integral.

## Headline results

2 of 2 reported numbers reproduced; all 2 open choices decided

| Quantity | Paper | Ours (± 2s) | Status |
| --- | --- | --- | --- |
| degrees_of_freedom | 3 (abstract) | 3 | match (tolerance 0.1) |
| variational_equation_order | 4 (abstract) | 4 | match (tolerance 0.1) |

## Checks and verdict

Judged verdict: **supported**
The script claimed: True

| Id | Quantity | Rule | Measured (± 2s) | Status |
| --- | --- | --- | --- | --- |
| C1 | angular_momentum_drift_zero_g | < 0.0001 | 1.59335e-11 | pass |
| C2 | angular_momentum_drift_gravity | > 0.1 | 20.2449 | pass |

Control angular_momentum_drift_control: measured 1.59335e-11 vs known 0 (tolerance 0.001), passed.

## Open choices and decisions

- U1 Specific values for masses, spring stiffness constants, and un-stretched spring lengths
  - D1 m=1.0, k=10.0, L0=1.0: Standard physical parameters for spring pendulum analysis
- U2 Integration algorithm, step size, and duration for Lyapunov exponent computation
  - D2 RK4 integrator with dt=0.005, duration T=20.0s for dynamics and Benettin algorithm for MLE: Fourth-order Runge-Kutta scheme providing numerical stability and high precision

## Deviations

None recorded.

## Reproduce

Job id: `0adcc58a12dc`. The simulation script is in the Code tab of the job page.
