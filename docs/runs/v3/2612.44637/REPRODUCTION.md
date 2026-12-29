# Reproduction report: arXiv:2612.44637

- Source: arxiv 2612.44637
- Provider: groq
- Spec hash: b40340d39dd6174a1bcad82922cbe30e548732c04ba904107d78b8c227ef74d6
- Date: 2026-12-29

## Claim

In the strong‑coupling regime, a disparity in self‑propulsion speeds of two attractively coupled run‑and‑tumble particles produces an emergent repulsion manifested by an effective potential that has a minimum at a finite interparticle separation.

## Headline results

no reported numbers in the spec; all 4 open choices decided

The spec lists no reported numbers.

## Checks and verdict

Judged verdict: **inconclusive**

Reasons:

- C1 borderline: measured 0.0449 ± 0.0515 straddles > 0
- C2 borderline: measured 7.71 ± 18.5 straddles > 0

| Id | Quantity | Rule | Measured (± 2s) | Status |
| --- | --- | --- | --- | --- |
| C1 | mode_separation | > 0 | 0.045 ± 0.052 | borderline |
| C2 | delta_potential | > 0 | 8 ± 18 | borderline |

Control mode_separation_control: measured 0.0748125 vs known 0 (tolerance 0.1), passed.

## Open choices and decisions

- U1 Value of the harmonic coupling constant k defining the strong‑coupling regime
  - D1 10.0: chosen strong coupling k >> 1/τ_eff
- U2 Self‑propulsion speeds v1 and v2 (must be different for the claim)
  - D2 v1=1.0, v2=0.5: asymmetric activity to test emergent repulsion
- U3 Persistence times τ1 and τ2 of the two RTPs
  - D3 tau1=0.5, tau2=0.5: identical persistence for simplicity
- U4 Numerical integration time step Δt and total simulation duration
  - D4 dt=0.005, T=200.0: time step small enough for stability, long run for stationarity

## Deviations

None recorded.

## Reproduce

Job id: `7b5a5087b508`. The simulation script is in the Code tab of the job page.
