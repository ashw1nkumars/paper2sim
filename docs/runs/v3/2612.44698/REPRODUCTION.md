# Reproduction report: arXiv:2612.44698

- Source: arxiv 2612.44698
- Provider: groq
- Spec hash: 83fb7914145d7f8de5573eddd346a8d4553cd5e6e26cccfdabc3fa1fe83ab01f
- Date: 2026-12-29

## Claim

Vertex‑reinforced random walk on \(\mathbb{Z}\) with power weights \(w(k)=k^{\alpha}\) is recurrent for every \(0\le \alpha <1\).

## Headline results

no reported numbers in the spec; all 4 open choices decided

The spec lists no reported numbers.

## Checks and verdict

Judged verdict: **inconclusive**

Reasons:

- C1 failed: measured 22.6 vs rule > 80
- C2 failed: measured 36.8 vs rule > 150
- control max_abs_position_control failed: measured 3 vs known 30
- control distinct_sites_control failed: measured 5 vs known 30

| Id | Quantity | Rule | Measured (± 2s) | Status |
| --- | --- | --- | --- | --- |
| C1 | max_abs_position | > 80 | 22.6 ± 8.9 | fail |
| C2 | distinct_sites | > 150 | 37 ± 10 | fail |

Control max_abs_position_control: measured 3 vs known 30 (tolerance 3), failed.

Control distinct_sites_control: measured 5 vs known 30 (tolerance 3), failed.

## Open choices and decisions

- U1 Which exponent α in the interval (0,1) to use for the main experiment?
  - D1 α = 0.5: mid‑range sublinear exponent to test recurrence
- U2 How many total steps N should the walk be simulated for?
  - D2 N = 500000: large enough to observe range growth but within time limit
- U3 What random seed to initialise the stochastic process?
  - D3 seed = 42: fixed seed for reproducibility
- U4 What initial local times (weights) at each site should be assigned before the walk starts?
  - D4 initial local time = 1: standard choice giving weight 1 at start

## Deviations

None recorded.

## Reproduce

Job id: `08d62dea6f26`. The simulation script is in the Code tab of the job page.
