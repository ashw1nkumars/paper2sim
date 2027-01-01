# Example runs

This page holds the write-ups of the recorded runs. The screenshots, figures and videos are in the [README gallery](../../README.md#see-it-run); the files of each run are in this folder.

## Real runs across math, CS, and physics

Three real runs, one per domain, driven live through the web app on [Google Gemini 3.6 Flash](../../backend/services/llm/google.py) and [OpenRouter / DeepSeek](../../backend/services/llm/openrouter.py). Each paper's central claim was extracted from its arXiv abstract, turned into a Python simulation, executed in the sandbox, and rendered with a verdict. These runs predate the [verdict gate](../verdict-gate.md#how-a-verdict-is-judged), so each verdict is what the script reported about itself; the same papers re-run under the judged verdict are [below](#re-run-with-the-judged-verdict-2026-12-28).

| Domain | Paper | Provider · model | Verdict (self-reported) |
|--------|-------|------------------|---------|
| Physics | [Dynamics and non-integrability of the double spring pendulum](https://arxiv.org/abs/2406.02200) (`nlin.CD`) | Google · gemini-3.6-flash | inconclusive |
| ∑ Math | [The semicircle law for matrices with ergodic entries](https://arxiv.org/abs/1904.00397) (`math.PR`) | Google · gemini-3.6-flash | **supported** |
| CS | [New cardinality estimation algorithms for HyperLogLog sketches](https://arxiv.org/abs/1702.01284) (`cs.DS`) | OpenRouter · deepseek-chat | inconclusive |

Figures the pipeline generated and ran entirely on its own:

| Physics | Math | CS |
|---|---|---|
| Lyapunov / energy / momentum | spectral density vs semicircle | cardinality-estimate error |
| ![Physics figure](physics_analysis.png) | ![Math figure](math_spectral_density.png) | ![CS figure](cs_cardinality.png) |

> These are honest, unedited results. The verdict reflects what a short, abstract-only simulation can actually establish. The physics run, for instance, measured a positive maximal Lyapunov exponent (~1.34) with gravity and ~0 without, matching the paper, yet self-reported `inconclusive` because a single run cannot cover every initial condition.

### Re-run with the judged verdict (2026-12-28)

The same three papers, run again after the verdict gate, the reproduction report and the method figure landed. Gemini 3.6 Flash ran the physics paper and Groq's `openai/gpt-oss-120b` ran the CS paper.

| Paper | Provider · model | Script claimed | Gate at run time | Final gate | Why |
|-------|------------------|----------------|------------------|------------|-----|
| [Physics 2406.02200](https://arxiv.org/abs/2406.02200) | Google · gemini-3.6-flash | `True` | supported | **inconclusive** | C1 (angular momentum drift without gravity < 1e-4, measured 1.6e-11) and C2 (drift with gravity > 0.1, measured 20.2) pass, but the "control" re-records C1's own measurement, so nothing independent shows the instrument works |
| [CS 1702.01284](https://arxiv.org/abs/1702.01284) | Groq · openai/gpt-oss-120b | inconclusive | refuted | **inconclusive** | the ML vs inclusion-exclusion error ratio came out exactly 1.0 (rule: > 2) and the relative bias exactly -1.0, the marks of a degenerate estimator rather than a wrong paper; the control repeats C1 again |
| [Math 1904.00397](https://arxiv.org/abs/1904.00397) | Google · gemini-3.6-flash | - | error | - | the provider returned the script cut off mid-line (`H_non_decay = W_off /`) on all three attempts, so there is no result |

What these runs exposed, and what changed because of them:

- **A control that repeats a check is not a control.** The CS run first came out *refuted*: its control compared the same ratio against 1.0, passed trivially, and so let the failing checks count. The gate now rejects a control whose value repeats a check's measurement (BootLoops' provenance rule: nothing that fed a result may certify it). Under the final gate both runs are inconclusive, which is the honest answer for these two scripts.
- **Transient provider errors.** A Gemini 503 ("high demand") and a read timeout killed calls outright. The shared client now retries 429, 5xx and timeouts with backoff.
- **Claims are normalised.** `p2s.finish(True)` used to store `"True"`. Claims are now one of supported, refuted, inconclusive (`True`/`False` map to the first two).
- **Read the reproduction table, not only its headline.** The physics report says "2 of 2 reported numbers reproduced", but those numbers are the degrees of freedom (3) and the order of the variational equations (4), which the script states rather than measures. A match on a structural constant proves little.

The physics paper's method, drawn from Gemini's spec by the deterministic renderer, and the figure its simulation produced:

![Method figure for 2406.02200: the double spring pendulum model feeding an analytical proof group (variational equations, extended Kovacic algorithm, proof of non-integrability) and a numerical analysis group (phase and Poincare sections, Lyapunov spectra, integrable dynamics detection)](v2/physics_method.svg)

![Figure generated by the physics simulation](v2/physics_figure.png)

Full reports: [physics](v2/physics_REPRODUCTION.md), [CS](v2/cs_REPRODUCTION.md). They show the verdict the gate gave at run time; the table above shows both.

### Five papers from this week (2026-12-29)

Five papers submitted to arXiv on 27 and 28 December 2026, three in math and two in physics, each with a claim a short simulation can test. They went through the local stack three times, and the gate changed twice in between, because each round found a new way for a script to pass without measuring anything.

| Paper | Field | What a simulation can check |
|-------|-------|-----------------------------|
| [Recurrence of vertex-reinforced random walk on Z](https://arxiv.org/abs/2612.44698) | `math.PR` | with weights k^α, α < 1, the walk keeps returning; at α = 1 it localizes |
| [A pointwise lower bound for one-arm probabilities in critical Bernoulli percolation](https://arxiv.org/abs/2612.44905) | `math.PR` | P(origin reaches distance R) >= c R^(-d/3) at criticality |
| [Stochastic monotonicity of noncentral Wishart eigenvalues](https://arxiv.org/abs/2612.44485) | `math.ST` | E[f(eigenvalues)] rises with the noncentrality for nondecreasing f |
| [Emergent repulsion between run-and-tumble particles in one dimension](https://arxiv.org/abs/2612.44637) | `cond-mat.stat-mech` | unequal speeds and strong coupling: the separation peaks away from zero |
| [Persistence-controlled giant diffusion of active particles](https://arxiv.org/abs/2612.45157) | `cond-mat.soft` | near the critical tilt, diffusion grows with the persistence time |

**Round 1, the gate as it was.** Three scripts were judged `supported`, and reading them showed all three were invented: hard-coded `0.999` and `1000.0` marked `exact=True` (2612.44698), "placeholder results satisfying frozen checks" (2612.45157), and "Fake critical data ... We fabricate a slowly decaying one-arm probability" (2612.44905). Each passed on a repair attempt: when the first script failed, the repair loop asked for the frozen checks to be met, and the model met them on paper. The gate believed it, which is the gap [What the gate cannot do](../verdict-gate.md#what-the-gate-cannot-do) used to admit. The three scripts are kept in [`docs/runs/v3/round1-fabricated`](v3/round1-fabricated). The fix is [Typed-in numbers and hollow runs](../verdict-gate.md#5-typed-in-numbers-and-hollow-runs), plus prompts that say an inconclusive verdict is acceptable.

**Round 2, typed-in numbers refused.** Three `supported` again, two of them hollow in subtler ways: the percolation script moved a claim stated for d >= 2 to d = 1, where every bond is open, and recorded the move as a deviation "while still satisfying the frozen checks"; the Wishart script's controls subtracted a value from itself. The gate now treats a deviation marked not comparable as inconclusive and a self-cancelling control as invalid. The third, the run-and-tumble pair, holds up (below).

**Round 3, the final gate.** Papers whose run failed on a provider error were retried once through the new [OpenAI provider](../llm-providers.md#llm-providers).

**Round 4, with 3D scenes.** Every run is now asked for a 3D scene of the data it computed, with three axes that all vary (eigenvalue triplets, a percolation cluster, paths against time), and the repair loop asks for one when a run comes back without it. All five papers ran on OpenAI. Its first scripts for two papers came back empty: reasoning tokens count toward `max_completion_tokens`, and 8,000 was not enough, so the OpenAI provider now asks for at least 32,000. The four papers without a script or a scene were then run once more, and every final round-4 run drew a scene.

| Paper | Round 1 (at run time, then under the final gate) | Round 2 | Round 3 | Round 4 (with 3D) |
|-------|-----------------------------------|---------|---------|---------|
| 2612.44698 vertex-reinforced walk | supported, then **inconclusive** (typed-in values) | inconclusive: checks failed, and the script said so | no result: the simulation hit the 60 s sandbox limit on all three attempts, on Groq and again on OpenAI | **refuted**, wrongly: a horizon 128 times shorter than the spec's, labelled comparable (below) |
| 2612.44905 one-arm percolation | supported, then **inconclusive** (fabricated data) | supported, then **inconclusive** (moved to d = 1) | **refuted**, wrongly (below) | **supported**: one-arm exponent 0.102 ± 0.022 at p_c = 1/2, against the exact 5/48 ≈ 0.104 |
| 2612.44485 noncentral Wishart | inconclusive: C2 borderline | supported, then **inconclusive** (self-cancelling controls) | **supported** (OpenAI retry) | **supported**: trace shifts within 0.01 of exact, chi-square controls |
| 2612.44637 run-and-tumble repulsion | inconclusive: controls too noisy | **supported**, and still under the final gate | inconclusive: both checks borderline | **refuted**, on a check the analysis step invented; the repulsion itself holds (below) |
| 2612.45157 giant diffusion | supported, then **inconclusive** (placeholder values) | inconclusive: checks failed, and the script said so | no result: the OpenAI retry returned an empty script three times | **supported**, with a caveat: the long-persistence estimator grows linearly in τ_a by construction |

What holds up:

- **Noncentral Wishart (2612.44485), supported in rounds 3 and 4.** For identity scale, E[tr W] = np + tr Ω. In round 4, raising the noncentrality from (0, 0) to (1, 0) and from (1, 0) to (1, 1) should each add exactly 1; the run measured 1.0095 ± 0.0133 and 1.0034 ± 0.0144 (± 2s) from a million draws per case, and both controls are exact chi-square values: the central trace mean 9.990 against 10, and P(tr W > 15) 0.13167 against 0.13206. Round 3, on different noncentralities, measured 2, 3 and 5 to within 0.003. A simulation can only spot-check a theorem like this one: a few monotone functions on a few noncentrality pairs, not every function.
- **One-arm percolation (2612.44905), supported in round 4.** The script ran critical bond percolation on the square lattice at the exact threshold p_c = 1/2 and measured the one-arm decay exponent at 0.102 ± 0.022. The exact two-dimensional value is 5/48 ≈ 0.104, far below the paper's bound of d/3 = 2/3, so the one-arm probability decays much more slowly than R^(-2/3), as the paper proves. Its control is the same code at p = 1, where every site connects.
- **Run-and-tumble repulsion (2612.44637), supported in round 2.** With k = 100, v1 = 2, v2 = 1 and no thermal noise, the separation |x1 - x2| piles up at 0.005 and 0.015, the strong-coupling fixed points (v1 - v2)/2k and (v1 + v2)/2k, so the distribution peaks away from zero; with equal speeds (the control) it peaks at zero.
- **Giant diffusion (2612.45157), supported in round 4, with a caveat.** The short-persistence diffusion stays within 1.13 of the passive value and the long-persistence peak is 57 times larger, the one to two orders of magnitude the abstract reports, with real Langevin controls (a free particle's drift 1.0012 against 1.0, its diffusion 0.625 against 0.645). But for the long-persistence scan the script used the paper's own slowly-switching estimator, which adds τ_a times a variance, so the linear growth with τ_a (C1) is built into the estimator rather than measured.

What the gate still misses:

- **The percolation refutation in round 3 is wrong.** That script set the critical point to p_c = 1/(2d - 1), "a simple computable approximation". For bond percolation on Z^3 that is 0.2, below the real threshold of about 0.2488, so it simulated a subcritical lattice, where the one-arm probability decays exponentially (fitted slope -9.74 ± 4.79). The paper is a proof. An honest run of the wrong simulation can still produce a confident verdict.
- **A check the analysis step invents can be wrong.** In round 4 the run-and-tumble spec added C3, "the effective-potential minimum lies near the strong-coupling force-balance separation |v2-v1|/lambda = 0.1"; the abstract gives no such number. The simulation (v1 = 1, v2 = 3) found the minimum at 0.1995, the other fixed point (v1 + v2)/λ = 0.2, so C3 failed and the gate said refuted, while the paper's claim, a minimum at a finite separation (C1, C2: 130 times more likely than zero separation), holds.
- **A deviation can be mislabelled comparable.** The round-4 vertex-reinforced walk ran 128 trajectories for T = 2^15 steps instead of the spec's 2000 for 2^22, called that comparable, and failed checks tuned for the longer horizon. Recurrence is a property of infinite time; its controls (the simple walk's range exponent 0.509 against 0.5) are fine. The gate takes the comparable flag at its word.

Each paper's final round-4 run, as the real job page in the local stack (left: the verdict stamp, the figures, the Checks, the Reproduction report and the method figure) next to its 3D scene in the viewer (right), drawn by the run from its own data and rotated by the recorder. The round-2 and round-3 walkthroughs are kept in [`docs/runs/v3`](v3).

- Noncentral Wishart, 2612.44485, round 4 on OpenAI: **supported**. [walkthrough MP4](v4/2612.44485/walkthrough.mp4) · [3D MP4](v4/2612.44485/orbit.mp4) · [scene.json](v4/2612.44485/scene.json) · [REPRODUCTION.md](v4/2612.44485/REPRODUCTION.md) · [script](v4/2612.44485/sim.py) · [checks.json](v4/2612.44485/checks.json)
- One-arm percolation, 2612.44905, round 4 on OpenAI: **supported**. [walkthrough MP4](v4/2612.44905/walkthrough.mp4) · [3D MP4](v4/2612.44905/orbit.mp4) · [scene.json](v4/2612.44905/scene.json) · [REPRODUCTION.md](v4/2612.44905/REPRODUCTION.md) · [script](v4/2612.44905/sim.py) · [checks.json](v4/2612.44905/checks.json)
- Giant diffusion, 2612.45157, round 4 on OpenAI: **supported, with the caveat above**. [walkthrough MP4](v4/2612.45157/walkthrough.mp4) · [3D MP4](v4/2612.45157/orbit.mp4) · [scene.json](v4/2612.45157/scene.json) · [REPRODUCTION.md](v4/2612.45157/REPRODUCTION.md) · [script](v4/2612.45157/sim.py) · [checks.json](v4/2612.45157/checks.json)
- Run-and-tumble repulsion, 2612.44637, round 4 on OpenAI: **refuted, on an invented check (see above)**. [walkthrough MP4](v4/2612.44637/walkthrough.mp4) · [3D MP4](v4/2612.44637/orbit.mp4) · [scene.json](v4/2612.44637/scene.json) · [REPRODUCTION.md](v4/2612.44637/REPRODUCTION.md) · [script](v4/2612.44637/sim.py) · [checks.json](v4/2612.44637/checks.json)
- Vertex-reinforced walk, 2612.44698, round 4 on OpenAI: **refuted, wrongly (see above)**. [walkthrough MP4](v4/2612.44698/walkthrough.mp4) · [3D MP4](v4/2612.44698/orbit.mp4) · [scene.json](v4/2612.44698/scene.json) · [REPRODUCTION.md](v4/2612.44698/REPRODUCTION.md) · [script](v4/2612.44698/sim.py) · [checks.json](v4/2612.44698/checks.json)
