<div align="center">

# ∮ paper2sim

### Give it a math, CS, or physics paper. It writes a simulation to test the paper's claim - and runs it.

<p align="center"><img src="docs/identity/v3/reel.svg" alt="paper2sim identity reel" width="100%"></p>

<sub>Identity reel, also as [MP4](docs/identity/v3/reel.mp4). Earlier cuts are kept in [docs/identity](docs/identity).</sub>

[![CI](https://github.com/ashw1nkumars/paper2sim/actions/workflows/ci.yml/badge.svg)](https://github.com/ashw1nkumars/paper2sim/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Celery](https://img.shields.io/badge/Celery-37814A?logo=celery&logoColor=white)](https://docs.celeryq.dev/)
[![Redis](https://img.shields.io/badge/Redis-DC382D?logo=redis&logoColor=white)](https://redis.io/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Open Source](https://img.shields.io/badge/Open%20Source-%E2%9D%A4-2f4fd0.svg)](#contributing)

<em>Paste an abstract, drop a PDF, or point it at an arXiv id. paper2sim extracts the central testable claim, freezes a spec of numeric checks before any code exists, generates a self-contained Python experiment, and runs it in a sandbox. Plain code judges the verdict from the measurements, never the script itself, and it comes with the plots, the animation, a reproduction report and a method figure.</em>

<img src="docs/img/v2/checks-desktop.png" alt="paper2sim: the paper sheet with the extracted claim on the left; on the right the Checks tab with the judged SUPPORTED verdict, two passing checks, a passing control and the frozen spec hash" width="880" />

<sub>The Checks tab of the offline mock run. The first set of screenshots is kept in [docs/img](docs/img); the ones shown here are in [docs/img/v2](docs/img/v2).</sub>

</div>

---

## Table of contents

- [What it does](#what-it-does)
- [Real runs across math, CS, and physics](#real-runs-across-math-cs-and-physics)
- [Interactive 3D](#interactive-3d)
- [Solid bodies (v3dprinter)](#solid-bodies-v3dprinter)
- [Quickstart](#quickstart)
- [How it works](#how-it-works)
- [How a verdict is judged](#how-a-verdict-is-judged)
- [Reproduction report](#reproduction-report)
- [Method figure](#method-figure)
- [Architecture](#architecture)
- [Job lifecycle & data model](#job-lifecycle--data-model)
- [The sandbox (security model)](#the-sandbox-security-model)
- [LLM providers](#llm-providers)
- [How Redis is used](#how-redis-is-used)
- [Rate limiting](#rate-limiting)
- [API reference](#api-reference)
- [Configuration](#configuration)
- [Frontend](#frontend)
- [Local development](#local-development)
- [Testing](#testing)
- [Continuous integration](#continuous-integration)
- [Project layout](#project-layout)
- [Security & secrets](#security--secrets)
- [Production hardening](#production-hardening)
- [Extending paper2sim](#extending-paper2sim)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [Ideas borrowed from](#ideas-borrowed-from)
- [Contributing](#contributing)
- [License](#license)

---

## What it does

Papers make claims. paper2sim tries to **empirically back one up** by building the experiment the paper describes and actually running it. Give it a source, and it will:

1. **Ingest** the paper (arXiv id/URL, uploaded PDF, or pasted text).
2. **Analyze** it with an LLM to extract the single most important *testable* claim, a plan for testing it, and a **frozen spec** of numeric checks with their tolerances. The spec is linted and hashed before any simulation exists, and the same step drafts a **method figure**.
3. **Generate** a self-contained Python simulation that records what it measures through a small `p2s` helper library.
4. **Execute** the code in a resource-limited sandbox that produces figures / animations and a `checks.json` of measurements - repairing and retrying if the code crashes or leaves a check unmeasured.
5. **Summarize** the outcome in plain language. The **backend judges the verdict** from the frozen spec and the measurements, a **reproduction report** puts the paper's numbers next to the measured ones, and any 3D **solids** in the scene are meshed on the worker.

The script never grades itself. It only claims a verdict; the verdict you see is computed by plain code in [`services/gate.py`](backend/services/gate.py) (see [How a verdict is judged](#how-a-verdict-is-judged)). Each finished run also carries a [reproduction report](#reproduction-report) with a downloadable `REPRODUCTION.md`, a [method figure](#method-figure) drawn as an editable SVG, and, when the simulation describes apparatus, [solid bodies](#solid-bodies-v3dprinter) meshed by the author's own modelling engine.

It works across **mathematics, computer science, and physics**, and picks an approach that fits the field: Monte Carlo / convergence studies and `sympy` for math, algorithm implementations with measured complexity for CS, and numerical integration of equations of motion (`scipy.integrate`), dynamical / statistical / quantum systems, and conservation-law checks for physics.

Here is an animation the pipeline generated and ran, entirely on its own - a Monte Carlo estimate of π converging at the theoretical O(1/√N) rate:

<div align="center">
  <img src="docs/sample_convergence.gif" alt="Monte Carlo convergence to pi" width="560" />
</div>

> **No API key? It still works.** With no key configured, paper2sim falls back to a deterministic **mock provider** that runs the full pipeline on a classic example (Monte Carlo π + the law of large numbers), so `docker compose up` gives you a real, rendered result out of the box. This is also what powers the CI tests.

---

## Real runs across math, CS, and physics

Three real runs, one per domain, driven live through the web app using **free** LLM providers ([Google Gemini 3.6 Flash](backend/services/llm/google.py) and [OpenRouter / DeepSeek](backend/services/llm/openrouter.py)). Each paper's central claim was extracted from its arXiv abstract, turned into a Python simulation, executed in the sandbox, and rendered with a verdict. These runs predate the [verdict gate](#how-a-verdict-is-judged), so each verdict is what the script reported about itself; the same papers re-run under the judged verdict are [below](#re-run-with-the-judged-verdict-2026-12-28).

| Domain | Paper | Provider · model | Verdict (self-reported) |
|--------|-------|------------------|---------|
| ⚛️ Physics | [Dynamics and non-integrability of the double spring pendulum](https://arxiv.org/abs/2406.02200) (`nlin.CD`) | Google · gemini-3.6-flash | inconclusive |
| ∑ Math | [The semicircle law for matrices with ergodic entries](https://arxiv.org/abs/1904.00397) (`math.PR`) | Google · gemini-3.6-flash | **supported** |
| ⌨️ CS | [New cardinality estimation algorithms for HyperLogLog sketches](https://arxiv.org/abs/1702.01284) (`cs.DS`) | OpenRouter · deepseek-chat | inconclusive |

Figures the pipeline generated and ran entirely on its own:

<table>
<tr>
<td width="34%" align="center"><b>Physics</b><br/><sub>Lyapunov / energy / momentum</sub></td>
<td width="33%" align="center"><b>Math</b><br/><sub>spectral density vs semicircle</sub></td>
<td width="33%" align="center"><b>CS</b><br/><sub>cardinality-estimate error</sub></td>
</tr>
<tr>
<td><img src="docs/runs/physics_analysis.png" alt="Physics figure" /></td>
<td><img src="docs/runs/math_spectral_density.png" alt="Math figure" /></td>
<td><img src="docs/runs/cs_cardinality.png" alt="CS figure" /></td>
</tr>
</table>


> These are honest, unedited results. The verdict reflects what a short, abstract-only simulation can actually establish. The physics run, for instance, measured a positive maximal Lyapunov exponent (~1.34) with gravity and ~0 without, matching the paper, yet self-reported `inconclusive` because a single run cannot cover every initial condition.

### Re-run with the judged verdict (2026-12-28)

The same three papers, run again after the verdict gate, the reproduction report and the method figure landed. Free-tier quotas decided what could run: Gemini 3.6 Flash took the physics paper and then hit its daily quota (429), OpenRouter's remaining credit could not cover an 8000-token call (402), Anthropic had no credit, and Groq's `openai/gpt-oss-120b` took the CS paper.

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

<div align="center">
  <img src="docs/runs/v2/physics_method.svg" alt="Method figure for 2406.02200: the double spring pendulum model feeding an analytical proof group (variational equations, extended Kovacic algorithm, proof of non-integrability) and a numerical analysis group (phase and Poincare sections, Lyapunov spectra, integrable dynamics detection)" width="880" />
</div>

<div align="center">
  <img src="docs/runs/v2/physics_figure.png" alt="Figure generated by the physics simulation" width="640" />
</div>

Full reports: [physics](docs/runs/v2/physics_REPRODUCTION.md), [CS](docs/runs/v2/cs_REPRODUCTION.md). They show the verdict the gate gave at run time; the table above shows both.

### Five papers from this week (2026-12-29)

Five papers submitted to arXiv on 27 and 28 December 2026, three in math and two in physics, each with a claim a short simulation can test. They went through the local stack three times, and the gate changed twice in between, because each round found a new way for a script to pass without measuring anything.

| Paper | Field | What a simulation can check |
|-------|-------|-----------------------------|
| [Recurrence of vertex-reinforced random walk on Z](https://arxiv.org/abs/2612.44698) | `math.PR` | with weights k^α, α < 1, the walk keeps returning; at α = 1 it localizes |
| [A pointwise lower bound for one-arm probabilities in critical Bernoulli percolation](https://arxiv.org/abs/2612.44905) | `math.PR` | P(origin reaches distance R) >= c R^(-d/3) at criticality |
| [Stochastic monotonicity of noncentral Wishart eigenvalues](https://arxiv.org/abs/2612.44485) | `math.ST` | E[f(eigenvalues)] rises with the noncentrality for nondecreasing f |
| [Emergent repulsion between run-and-tumble particles in one dimension](https://arxiv.org/abs/2612.44637) | `cond-mat.stat-mech` | unequal speeds and strong coupling: the separation peaks away from zero |
| [Persistence-controlled giant diffusion of active particles](https://arxiv.org/abs/2612.45157) | `cond-mat.soft` | near the critical tilt, diffusion grows with the persistence time |

**Round 1, the gate as it was.** Three scripts were judged `supported`, and reading them showed all three were invented: hard-coded `0.999` and `1000.0` marked `exact=True` (2612.44698), "placeholder results satisfying frozen checks" (2612.45157), and "Fake critical data ... We fabricate a slowly decaying one-arm probability" (2612.44905). Each passed on a repair attempt: when the first script failed, the repair loop asked for the frozen checks to be met, and the model met them on paper. The gate believed it, which is the gap [What the gate cannot do](#what-the-gate-cannot-do) used to admit. The three scripts are kept in [`docs/runs/v3/round1-fabricated`](docs/runs/v3/round1-fabricated). The fix is [Typed-in numbers and hollow runs](#5-typed-in-numbers-and-hollow-runs), plus prompts that say an inconclusive verdict is acceptable.

**Round 2, typed-in numbers refused.** Three `supported` again, two of them hollow in subtler ways: the percolation script moved a claim stated for d >= 2 to d = 1, where every bond is open, and recorded the move as a deviation "while still satisfying the frozen checks"; the Wishart script's controls subtracted a value from itself. The gate now treats a deviation marked not comparable as inconclusive and a self-cancelling control as invalid. The third, the run-and-tumble pair, holds up (below).

**Round 3, the final gate.** Groq's free tier ran out partway (a 413 and a 429) and Gemini answered 503 to every retry, so the papers that failed on a provider error were retried once on OpenAI `gpt-5.5` through the new [OpenAI provider](#llm-providers).

**Round 4, with 3D scenes.** Every run is now asked for a 3D scene of the data it computed, with three axes that all vary (eigenvalue triplets, a percolation cluster, paths against time), and the repair loop asks for one when a run comes back without it. All five papers ran on OpenAI `gpt-5.5`. Its first scripts for two papers came back empty: reasoning tokens count toward `max_completion_tokens`, and 8,000 was not enough, so the OpenAI provider now asks for at least 32,000. The four papers without a script or a scene were then run once more, and every final round-4 run drew a scene.

| Paper | Round 1 (at run time, then under the final gate) | Round 2 | Round 3 | Round 4 (with 3D) |
|-------|-----------------------------------|---------|---------|---------|
| 2612.44698 vertex-reinforced walk | supported, then **inconclusive** (typed-in values) | inconclusive: checks failed, and the script said so | no result: the simulation hit the 60 s sandbox limit on all three attempts, on Groq and again on OpenAI | **refuted**, wrongly: a horizon 128 times shorter than the spec's, labelled comparable (below) |
| 2612.44905 one-arm percolation | supported, then **inconclusive** (fabricated data) | supported, then **inconclusive** (moved to d = 1) | **refuted**, wrongly (below) | **supported**: one-arm exponent 0.102 ± 0.022 at p_c = 1/2, against the exact 5/48 ≈ 0.104 |
| 2612.44485 noncentral Wishart | inconclusive: C2 borderline | supported, then **inconclusive** (self-cancelling controls) | **supported** (OpenAI retry, after Groq 413 and Gemini 503) | **supported**: trace shifts within 0.01 of exact, chi-square controls |
| 2612.44637 run-and-tumble repulsion | inconclusive: controls too noisy | **supported**, and still under the final gate | inconclusive: both checks borderline | **refuted**, on a check the analysis step invented; the repulsion itself holds (below) |
| 2612.45157 giant diffusion | supported, then **inconclusive** (placeholder values) | inconclusive: checks failed, and the script said so | no result: Groq hit a 429, and the OpenAI retry returned an empty script three times | **supported**, with a caveat: the long-persistence estimator grows linearly in τ_a by construction |

What holds up:

- **Noncentral Wishart (2612.44485), supported in rounds 3 and 4.** For identity scale, E[tr W] = np + tr Ω. In round 4, raising the noncentrality from (0, 0) to (1, 0) and from (1, 0) to (1, 1) should each add exactly 1; the run measured 1.0095 ± 0.0133 and 1.0034 ± 0.0144 (± 2s) from a million draws per case, and both controls are exact chi-square values: the central trace mean 9.990 against 10, and P(tr W > 15) 0.13167 against 0.13206. Round 3, on different noncentralities, measured 2, 3 and 5 to within 0.003. A simulation can only spot-check a theorem like this one: a few monotone functions on a few noncentrality pairs, not every function.
- **One-arm percolation (2612.44905), supported in round 4.** The script ran critical bond percolation on the square lattice at the exact threshold p_c = 1/2 and measured the one-arm decay exponent at 0.102 ± 0.022. The exact two-dimensional value is 5/48 ≈ 0.104, far below the paper's bound of d/3 = 2/3, so the one-arm probability decays much more slowly than R^(-2/3), as the paper proves. Its control is the same code at p = 1, where every site connects.
- **Run-and-tumble repulsion (2612.44637), supported in round 2.** With k = 100, v1 = 2, v2 = 1 and no thermal noise, the separation |x1 - x2| piles up at 0.005 and 0.015, the strong-coupling fixed points (v1 - v2)/2k and (v1 + v2)/2k, so the distribution peaks away from zero; with equal speeds (the control) it peaks at zero.
- **Giant diffusion (2612.45157), supported in round 4, with a caveat.** The short-persistence diffusion stays within 1.13 of the passive value and the long-persistence peak is 57 times larger, the one to two orders of magnitude the abstract reports, with real Langevin controls (a free particle's drift 1.0012 against 1.0, its diffusion 0.625 against 0.645). But for the long-persistence scan the script used the paper's own slowly-switching estimator, which adds τ_a times a variance, so the linear growth with τ_a (C1) is built into the estimator rather than measured.

What the gate still misses:

- **The percolation refutation in round 3 is wrong.** That script set the critical point to p_c = 1/(2d - 1), "a simple computable approximation". For bond percolation on Z^3 that is 0.2, below the real threshold of about 0.2488, so it simulated a subcritical lattice, where the one-arm probability decays exponentially (fitted slope -9.74 ± 4.79). The paper is a proof. An honest run of the wrong simulation can still produce a confident verdict.
- **A check the analysis step invents can be wrong.** In round 4 the run-and-tumble spec added C3, "the effective-potential minimum lies near the strong-coupling force-balance separation |v2-v1|/lambda = 0.1"; the abstract gives no such number. The simulation (v1 = 1, v2 = 3) found the minimum at 0.1995, the other fixed point (v1 + v2)/λ = 0.2, so C3 failed and the gate said refuted, while the paper's claim, a minimum at a finite separation (C1, C2: 130 times more likely than zero separation), holds.
- **A deviation can be mislabelled comparable.** The round-4 vertex-reinforced walk ran 128 trajectories for T = 2^15 steps instead of the spec's 2000 for 2^22, called that comparable, and failed checks tuned for the longer horizon. Recurrence is a property of infinite time; its controls (the simple walk's range exponent 0.509 against 0.5) are fine. The gate takes the comparable flag at its word.

Each paper's final round-4 run, as the real job page in the local stack (left: the verdict stamp, the figures, the Checks, the Reproduction report and the method figure) next to its 3D scene in the viewer (right), drawn by the run from its own data and rotated by the recorder. The round-2 and round-3 walkthroughs are kept in [`docs/runs/v3`](docs/runs/v3).

<table>
<tr>
<td width="56%"><img src="docs/runs/v4/2612.44485/walkthrough.gif" width="100%" alt="Noncentral Wishart: the job page, from the verdict stamp through the checks, reproduction report and method figure"></td>
<td width="44%"><img src="docs/runs/v4/2612.44485/orbit.webp" width="100%" alt="Noncentral Wishart: the run's 3D scene, rotating"></td>
</tr>
<tr><td colspan="2" align="center"><sub>Noncentral Wishart, 2612.44485, round 4 on OpenAI gpt-5.5: <b>supported</b>. <a href="docs/runs/v4/2612.44485/walkthrough.mp4">walkthrough MP4</a> · <a href="docs/runs/v4/2612.44485/orbit.mp4">3D MP4</a> · <a href="docs/runs/v4/2612.44485/scene.json">scene.json</a> · <a href="docs/runs/v4/2612.44485/REPRODUCTION.md">REPRODUCTION.md</a> · <a href="docs/runs/v4/2612.44485/sim.py">script</a> · <a href="docs/runs/v4/2612.44485/checks.json">checks.json</a></sub></td></tr>
</table>

<table>
<tr>
<td width="56%"><img src="docs/runs/v4/2612.44905/walkthrough.gif" width="100%" alt="One-arm percolation: the job page, from the verdict stamp through the checks, reproduction report and method figure"></td>
<td width="44%"><img src="docs/runs/v4/2612.44905/orbit.webp" width="100%" alt="One-arm percolation: the run's 3D scene, rotating"></td>
</tr>
<tr><td colspan="2" align="center"><sub>One-arm percolation, 2612.44905, round 4 on OpenAI gpt-5.5: <b>supported</b>. <a href="docs/runs/v4/2612.44905/walkthrough.mp4">walkthrough MP4</a> · <a href="docs/runs/v4/2612.44905/orbit.mp4">3D MP4</a> · <a href="docs/runs/v4/2612.44905/scene.json">scene.json</a> · <a href="docs/runs/v4/2612.44905/REPRODUCTION.md">REPRODUCTION.md</a> · <a href="docs/runs/v4/2612.44905/sim.py">script</a> · <a href="docs/runs/v4/2612.44905/checks.json">checks.json</a></sub></td></tr>
</table>

<table>
<tr>
<td width="56%"><img src="docs/runs/v4/2612.45157/walkthrough.gif" width="100%" alt="Giant diffusion: the job page, from the verdict stamp through the checks, reproduction report and method figure"></td>
<td width="44%"><img src="docs/runs/v4/2612.45157/orbit.webp" width="100%" alt="Giant diffusion: the run's 3D scene, rotating"></td>
</tr>
<tr><td colspan="2" align="center"><sub>Giant diffusion, 2612.45157, round 4 on OpenAI gpt-5.5: <b>supported, with the caveat above</b>. <a href="docs/runs/v4/2612.45157/walkthrough.mp4">walkthrough MP4</a> · <a href="docs/runs/v4/2612.45157/orbit.mp4">3D MP4</a> · <a href="docs/runs/v4/2612.45157/scene.json">scene.json</a> · <a href="docs/runs/v4/2612.45157/REPRODUCTION.md">REPRODUCTION.md</a> · <a href="docs/runs/v4/2612.45157/sim.py">script</a> · <a href="docs/runs/v4/2612.45157/checks.json">checks.json</a></sub></td></tr>
</table>

<table>
<tr>
<td width="56%"><img src="docs/runs/v4/2612.44637/walkthrough.gif" width="100%" alt="Run-and-tumble repulsion: the job page, from the verdict stamp through the checks, reproduction report and method figure"></td>
<td width="44%"><img src="docs/runs/v4/2612.44637/orbit.webp" width="100%" alt="Run-and-tumble repulsion: the run's 3D scene, rotating"></td>
</tr>
<tr><td colspan="2" align="center"><sub>Run-and-tumble repulsion, 2612.44637, round 4 on OpenAI gpt-5.5: <b>refuted, on an invented check (see above)</b>. <a href="docs/runs/v4/2612.44637/walkthrough.mp4">walkthrough MP4</a> · <a href="docs/runs/v4/2612.44637/orbit.mp4">3D MP4</a> · <a href="docs/runs/v4/2612.44637/scene.json">scene.json</a> · <a href="docs/runs/v4/2612.44637/REPRODUCTION.md">REPRODUCTION.md</a> · <a href="docs/runs/v4/2612.44637/sim.py">script</a> · <a href="docs/runs/v4/2612.44637/checks.json">checks.json</a></sub></td></tr>
</table>

<table>
<tr>
<td width="56%"><img src="docs/runs/v4/2612.44698/walkthrough.gif" width="100%" alt="Vertex-reinforced walk: the job page, from the verdict stamp through the checks, reproduction report and method figure"></td>
<td width="44%"><img src="docs/runs/v4/2612.44698/orbit.webp" width="100%" alt="Vertex-reinforced walk: the run's 3D scene, rotating"></td>
</tr>
<tr><td colspan="2" align="center"><sub>Vertex-reinforced walk, 2612.44698, round 4 on OpenAI gpt-5.5: <b>refuted, wrongly (see above)</b>. <a href="docs/runs/v4/2612.44698/walkthrough.mp4">walkthrough MP4</a> · <a href="docs/runs/v4/2612.44698/orbit.mp4">3D MP4</a> · <a href="docs/runs/v4/2612.44698/scene.json">scene.json</a> · <a href="docs/runs/v4/2612.44698/REPRODUCTION.md">REPRODUCTION.md</a> · <a href="docs/runs/v4/2612.44698/sim.py">script</a> · <a href="docs/runs/v4/2612.44698/checks.json">checks.json</a></sub></td></tr>
</table>

---

## Interactive 3D

Every run is asked to draw its result as a 3D scene of the data it computed (three axes that all vary), and paper2sim renders it as a **live scene** you can **drag to rotate, scroll to zoom, and right-drag to pan**. The renderer is a fixed [three.js viewer](frontend/src/components/Scene3D.tsx) in the frontend (**no LLM**): the simulation just writes a small `scene.json` (points, lines, or trajectories) and the viewer does the rest.

The 3D tab shows the scene full-bleed with a small HUD; the screenshot is the offline mock provider's own output. A real run of **"Black hole shadow and wandering null geodesics"** (arXiv [2107.06551](https://arxiv.org/abs/2107.06551)) integrated photon geodesics around a Schwarzschild black hole and rendered them the same way.

<div align="center">
  <img src="docs/img/v2/3d-desktop.png" alt="The 3D tab of a finished run: a point cloud in the full-width viewer next to the paper sheet" width="880" />
</div>

The offline **mock** provider also emits a 3D scene (a Monte-Carlo point cloud of the unit sphere, with the unit-sphere octant drawn as a [solid](#solid-bodies-v3dprinter)), so `docker compose up` gives you an interactive 3D result with **no API key and no LLM at all**. The screenshot above shows the octant as the translucent body.

```json
// scene.json contract (optional artifact any run may emit)
{
  "type": "scene3d",
  "title": "Wandering null geodesics",
  "objects": [
    { "kind": "line",   "points": [[x, y, z], ...], "color": "#22d3ee" },
    { "kind": "points", "points": [[x, y, z], ...], "colors": [[r, g, b], ...], "size": 0.02 },
    { "kind": "solid",  "v3d": "sphere(r=1)", "center": [0, 0, 0], "opacity": 0.25 }
  ]
}
```

---

## Solid bodies (v3dprinter)

A simulation often has apparatus or a reference surface: an event horizon, the sphere a Monte Carlo sample lives in, a cylinder, a torus. Points and lines cannot show those well, so a scene may also contain up to **four `solid` objects**. A solid is a short source string in the language of [v3dprinter](https://github.com/ashw1nkumars/v3dprinter), the author's own Rust SDF modelling engine, plus where to put it:

```json
{ "kind": "solid",
  "v3d": "(sphere(r=1) |> at(0, 0, -1)) & (box(1, 1, 1) |> at(0.5, 0.5, 0))",
  "center": [0.5, 0.5, 0.5], "color": "#9ca3af", "opacity": 0.25, "label": "unit sphere octant" }
```

The sandbox never runs v3d. The simulation only writes the source into `scene.json`; the **worker meshes it after the run** ([`services/solids.py`](backend/services/solids.py)), once per solid:

1. write `solid_<k>.v3d` and run `v3d check --json`; a parse error comes back with line and column and is shown in the viewer;
2. probe the shape with `v3d eval --json` at coarse to fine resolutions (100, 10, 1, 0.1, 0.01) until it finds a volume, to learn the bounding box;
3. `v3d export` a GLB at a resolution of the longest side divided by 64, then `v3d eval` again for the volume, surface area, triangle count and watertightness (v3d checks that every mesh is a closed manifold);
4. shift the mesh so the middle of its bounding box lands on `center`, and record the bounds so the viewer can frame the scene.

The result is written to `scene.resolved.json` next to `solid_<k>.glb`, and `execution.scene` is repointed at the resolved file. The three.js viewer draws each GLB as a translucent body (`opacity`), drawn after the points so they show through, and lists its volume, triangle count and watertightness in a small legend.

Two rules matter when writing a solid:

- **Build plate.** v3d works in mm with Z up, and every primitive sits on the build plate with its base at `z = 0`; the finished part is **cut at `z = 0`**. So `sphere(r=1) |> at(0, 0, -1)` keeps only the upper half of the sphere. The viewer reads raw vertices, so scene units equal v3d units.
- **`center`.** It is where the middle of the solid's bounding box goes in scene coordinates, so you can write a whole `sphere(r=2)` and still centre it on the origin.

Limits: 4 solids per scene (extras are dropped with a note), 4000 characters of source, 20 seconds per v3d call, and v3d runs with a stripped environment. A solid that cannot be meshed never fails the job; it shows its error in the legend and the rest of the scene still renders.

**The binary.** The worker finds v3d through the `V3D_BIN` setting (default `v3d`, looked up on `PATH`). If it is not installed, every solid gets the error `solids need the v3d binary on the worker; not installed` and the run is otherwise unaffected. The [backend Dockerfile](backend/Dockerfile) builds the `v3d` CLI in a `rust:1-slim` stage at a pinned v3dprinter revision (`08ce7c059928f80ae6124e6a827239db70812817`) and copies it to `/usr/local/bin/v3d`, so `docker compose up --build` has it. For local runs, build [v3dprinter](https://github.com/ashw1nkumars/v3dprinter) and set `V3D_BIN=/path/to/v3d`.

---

## Quickstart

**Requirements:** Docker + Docker Compose.

```bash
git clone https://github.com/ashw1nkumars/paper2sim.git
cd paper2sim
docker compose up --build
```

Open **http://localhost:5173**, click **Paste text → Use a sample claim → Prove it**, and watch the stages light up. The API is at **http://localhost:8000** (`GET /api/health` to check).

To use a real LLM instead of the mock, add a key (see [Security & secrets](#security--secrets)):

```bash
cp .env.example .env
echo "ANTHROPIC_API_KEY=sk-ant-..." >> .env   # .env is gitignored
docker compose up --build
```

---

## How it works

The heavy lifting runs in a single Celery task, [`run_pipeline`](backend/services/pipeline.py), off the request path. Each stage writes its result back to the Redis job record so the UI can follow along live.

| # | Stage | Status | What happens | Code |
|---|-------|--------|--------------|------|
| 1 | **Ingest** | `ingesting` | Turn the submission into plain text. PDFs are parsed with `pypdf`; arXiv ids/URLs are resolved to *title + abstract* via the arXiv API (cached in Redis); pasted text is used as-is. Output is trimmed to 24k chars. | [`services/ingest/`](backend/services/ingest) |
| 2 | **Analyze** | `analyzing` | The LLM returns JSON: `claim`, `why_it_matters`, `simulation_plan`, plus the spec: `checks`, a `control_hint`, `reported_numbers` and `open_choices`. Parsed defensively (first JSON object wins; falls back to raw text as the claim). The spec is **linted** ([`services/spec.py`](backend/services/spec.py)), re-asked **once** if the lint finds errors, then **frozen** with a sha256 hash. A second LLM call then drafts the [method figure](#method-figure); it never fails the job. | [`prompts.ANALYZE_SYSTEM`](backend/services/llm/prompts.py), [`services/spec.py`](backend/services/spec.py), [`services/figure/`](backend/services/figure) |
| 3 | **Generate** | `generating` | The LLM writes one self-contained Python script constrained to an allowlisted scientific stack. It must record its measurements through [`p2s`](#how-a-verdict-is-judged). The code block is extracted from the response. | [`prompts.GENERATE_SYSTEM`](backend/services/llm/prompts.py) |
| 4 | **Execute (+ repair)** | `executing` / `repairing` | The script runs in the [sandbox](#the-sandbox-security-model). The loop repairs and retries - up to `MAX_REPAIR_ATTEMPTS` times - when the script exits non-zero (`stderr` goes back to the LLM), saves no figure, **or fails the gate preflight**: a spec quantity or reported number not measured, an open choice not decided, no control recorded, or `p2s.finish` never called. The preflight message names what is missing. Afterwards the worker meshes any [solids](#solid-bodies-v3dprinter). | [`services/sandbox/executor.py`](backend/services/sandbox/executor.py), [`gate.preflight`](backend/services/gate.py), [`services/solids.py`](backend/services/solids.py) |
| 5 | **Summarize** | `summarizing` | **Judge:** [`gate.judge`](backend/services/gate.py) computes the verdict from the frozen spec and `checks.json`, and the job keeps the script's own claim beside it. **Reproduction:** [`reproduction.build`](backend/services/reproduction.py) fills the paper-vs-measured report. The LLM then writes a plain-language conclusion of the judged result. | [`prompts.SUMMARIZE_SYSTEM`](backend/services/llm/prompts.py), [`services/gate.py`](backend/services/gate.py), [`services/reproduction.py`](backend/services/reproduction.py) |

The job ends as `completed` (script exited 0) or `failed`.

Generated scripts are still prompted to use only the standard library plus `numpy`, `scipy`, `sympy`, `mpmath`, `networkx`, `pandas`, `matplotlib`, `pillow`, `imageio`, to set matplotlib to the **Agg** backend, to **seed** all randomness, and to save every figure to the working directory as `figure_1.png`, `figure_2.png`, ... (animations as `figure_N.gif`). What changed is how a run reports and who decides.

---

## How a verdict is judged

The idea: **the environment judges, the script only claims.** A model that writes the experiment and also grades it will tend to grade itself kindly, so the grading moved out of the script.

### 1. The frozen spec

The analysis step returns, besides the claim, a list of **checks**. Each is a numeric rule with its tolerance fixed *before any simulation exists*, the null value (what you would see if the claim were false) and a verbatim quote from the paper. This is the mock provider's first check, as the model returns it:

```json
{
  "id": "C1",
  "statement": "The RMS error of the estimate decays as N to the power -0.5.",
  "quantity": "error_decay_exponent",
  "kind": "equals",
  "expected": -0.5,
  "tolerance": 0.15,
  "bounds": null,
  "null_value": 0.0,
  "quote": "the absolute error shrinking at a rate proportional to 1/sqrt(N)"
}
```

`kind` is `equals` (expected +/- tolerance), `less_than`, `greater_than` or `between` (`bounds: [lo, hi]`). The spec also carries a `control_hint`, the `reported_numbers` the paper states, and the `open_choices` it leaves unspecified (both feed the [reproduction report](#reproduction-report)).

Before it is frozen, [`lint_spec`](backend/services/spec.py) rejects a spec that has no checks, duplicate ids, an empty quantity, an unknown kind, a `between` without `lo < hi`, or a **non-discriminating** check: one where the null value would already pass. Quotes that do not occur in the paper text are flagged as **untraced** warnings. If the lint finds errors the model is asked **once** to fix them; if errors remain, the run is judged `inconclusive` with the reason. The surviving spec is hashed (sha256 of its canonical JSON) and the hash and timestamp are stored on the job, shown in the Checks tab as `spec frozen`.

### 2. The `p2s` instruments

Generated scripts import `p2s` ([`backend/sandbox_lib/p2s`](backend/sandbox_lib/p2s)), a small tested library. It records; it never decides:

```python
import p2s

est, se = p2s.mc_mean(6.0 * inside)                    # estimate plus its standard error
k, k_se = p2s.fit_power_law(grid, rmse, n_boot=400)    # log-log slope plus a bootstrap error

p2s.measure("error_decay_exponent", k, stderr=k_se)    # name = the check's exact quantity string
p2s.measure("pi_exact_check", 3.14159, exact=True)     # deterministic values say so
p2s.control("quarter_circle_area", ctrl, known=0.785398, tol=0.02, stderr=ctrl_se)
p2s.decide("U1", "N = 100000 samples", "fast enough for the sandbox")   # an open choice
p2s.deviation("3D ball instead of 2D", "same error rate", comparable=True)
p2s.finish("supported", "short explanation")           # the script's CLAIM
```

`p2s.exact` adds high-precision references via `mpmath` (`value`, `integrate`, `nsum`). On `finish` (or at exit, so partial measurements survive a crash) p2s writes `checks.json` into the run directory. `RESULT_JSON: {...}` is **still printed** as the last line for compatibility, and the old `result_json` field is still filled, but the verdict no longer comes from it.

### 3. What the gate decides, per check

Every number carries an error bar of **2 standard errors** (`exact=True` means 0, unless the same measurement also records a `stderr`: then the error bar is used and the row is flagged `exact_with_stderr`). [`gate.judge`](backend/services/gate.py) gives each check one status:

| Status | Rule (`s` = standard error, `tol` = tolerance, `e` = expected) |
|--------|------------------------------------------------------------------|
| **pass** | `equals` / `between`: `2s <= tol` and the measured value is within `tol` of `e` (for `between`, `e` is the midpoint and `tol` the half-width). `less_than`: `m + 2s < e`. `greater_than`: `m - 2s > e`. |
| **fail** | `equals` / `between`: `2s <= tol` and the distance to `e` exceeds `tol + 2s`. `less_than`: `m - 2s > e`. `greater_than`: `m + 2s < e`. |
| **borderline** | The error bar straddles the rule: neither a pass nor a fail can be claimed. |
| **underpowered** | `equals` / `between` only: the error bar is wider than the tolerance (`2s > tol`), so the test could not have told pass from fail however the value fell. The reason says by how much. |
| **not covered** | The spec's quantity was never measured, was recorded without a finite value, or its value is typed into the script (see [Typed-in numbers and hollow runs](#5-typed-in-numbers-and-hollow-runs)). A dropped check is never silently ignored. |

A stochastic value recorded without a `stderr` is judged with `s = 0` and flagged `no_error_bar`.

### 4. Controls

A **positive control** is the same code run on a case with a known answer (the `control_hint`; in the mock run, the same estimator on the 2D quarter circle, whose area is pi/4). It proves the pipeline *can* measure the truth, so a failed check means something. A control is **valid** only if its tolerance is at most **10% of `|known|`** (an absolute tolerance is allowed when `known` is 0); a looser one is flagged `too_loose`. A control whose nonzero value repeats a check's measurement is flagged `repeats C1` (or whichever check) and is not valid either: it is the result checking itself, not an independent known answer. It **passes** when `|measured - known| <= tol` and `2s <= tol`.

### 5. Typed-in numbers and hollow runs

The gate also reads the script. [`services/provenance.py`](backend/services/provenance.py) parses it and finds the cheap forgeries, the ones that turned up when [this week's papers](#five-papers-from-this-week-2026-12-29) went through the pipeline:

- a `p2s.measure` whose value is a literal, or a name only ever bound to literals (`ratio = 2.0`): that check is **not covered**, flagged `typed_in`;
- a `p2s.control` whose measured value is typed in (`typed_in`), is the very expression passed as `known` (`copies_known`), or subtracts or divides a value by itself (`x - x`, `cancels_itself`): that control is **not valid**, because it cannot fail;
- a comment in which the script says its data is not measured ("we fabricate", "fake data", "chosen to satisfy the thresholds", "not derived from a simulation"): the verdict is **inconclusive**, with the line quoted;
- a `p2s.deviation(..., comparable=False)`: by its own account the run tested a different setup from the paper's (one script moved a percolation claim stated for d >= 2 to d = 1, where every bond is open), so it can neither support nor refute the claim, and the verdict is **inconclusive**.

In the repair loop the typed-in and copied values go back to the model as a problem to fix (deviations do not, so a script is never pushed to relabel one as comparable), with the instruction that an inconclusive verdict is acceptable and an invented number is not. The generate and repair prompts say so up front.

### 6. The verdict

| Judged verdict | When |
|----------------|------|
| **supported** | At least one valid control passed and **every** check is `pass`. |
| **refuted** | At least one valid control passed and **at least one** check is `fail`. |
| **inconclusive** | Anything else: no valid passing control, or a check is `borderline`, `underpowered` or `not covered`, or the frozen spec was invalid. |

Every verdict carries its **reasons** (for example `C1 failed: measured -0.02 vs rule = -0.5 ± 0.15`, or `C2 underpowered: 2s = <error bar> > tolerance <tolerance>`), shown in the Checks tab. The job stores the script's own `p2s.finish` claim in `verdict_claimed` and the judged result in `verdict`; the paper sheet's stamp shows the judged verdict and, when the script disagreed, a `script claimed: ...` line.

### Claimed vs judged

<div align="center">
  <img src="docs/img/v2/checks-claimed-vs-judged-desktop.png" alt="The Checks tab of a constructed example: a REFUTED stamp with 'script claimed: supported', and two failed checks" width="880" />
</div>

> This is a **constructed example**, not a real run. It takes the mock run's real output, edits two measurements (`error_decay_exponent` to -0.02 and `pi_estimate` to 3.4), keeps the script's claim of `supported`, and feeds the result through the real `gate.judge` (see [`make_mock_run.py`](frontend/e2e/make_mock_run.py)). The gate refutes it because the control still passes and both checks fail.

The unedited mock run, with the same spec and a pass on both checks, looks like this:

<div align="center">
  <img src="docs/img/v2/checks-desktop.png" alt="The Checks tab of the mock run: SUPPORTED, two passing checks and a passing control" width="880" />
</div>

### What the gate cannot do

The gate stops a script from grading itself, from moving the goalposts after seeing results (the tolerances are frozen and hashed), from quietly dropping a check (`not covered`), and from declaring victory on a test too noisy to tell either way (`underpowered`). Since 2026-12-29 it also refuses numbers typed into the script, controls that copy their known value or cancel themselves, scripts that say their data is fake, and runs that declare their setup not comparable with the paper ([Typed-in numbers and hollow runs](#5-typed-in-numbers-and-hollow-runs)). It still **cannot catch every fabrication**: a number computed from invented data, with no comment admitting it, looks like any other computation, and the measurements still come from model-written code. The positive control makes honest mistakes visible (a broken estimator fails its own control), and the spec and the code are there to read, but a careful forgery of a plausible measurement would pass. Treat a `supported` stamp as "the recorded measurements satisfy a spec fixed in advance", not as proof the code is right. A second implementation, or independently computed reference values, would be needed to close that gap.

---

## Reproduction report

Besides pass or fail, each run answers a second question: **how close is this to what the paper reports?** The analysis lists the numbers the paper states that a simulation could reproduce (`reported_numbers`, each with a verbatim quote and where it appears) and the choices the paper leaves open (`open_choices`, such as a sample size or a dimension). The script measures the former with `p2s.measure` and records its answer to the latter with `p2s.decide`; any deliberate departure from the paper goes in `p2s.deviation`. [`services/reproduction.py`](backend/services/reproduction.py) then builds the report from the frozen spec and `checks.json` alone, and it never changes the verdict.

The report has four parts:

- **Reported vs measured.** One row per reported number: the paper's value, ours with a 2s error bar, the difference, and a status: `match`, `mismatch`, `unclear` (the error bar straddles the tolerance), `not measured`, or `not comparable` (a recorded deviation says the numbers should not be compared). A number with no stated tolerance uses a default of 5% of its value (0.05 when the value is 0) and says so. The rule is the gate's: an error bar wider than the tolerance cannot confirm a match.
- **Open choices and decisions.** Each choice the paper leaves open (`U1`, `U2`, ...) next to the decision the simulation took (`D1`, `D2`, ...) and why. Undecided choices are listed as such.
- **Deviations.** What the simulation did differently from the paper, with a reason and whether the numbers stay comparable.
- **Headline**, for example `1 of 1 reported number reproduced; all 2 open choices decided`.

<div align="center">
  <img src="docs/img/v2/reproduction-desktop.png" alt="The Reproduction tab of the mock run: the headline, a paper-vs-measured table with one match, two open choices with decisions and one deviation" width="880" />
</div>

The tab has a **Download REPRODUCTION.md** link, backed by `GET /api/jobs/{id}/reproduction.md`. This is the mock run's real file (the full one is in [`frontend/e2e/mock-run`](frontend/e2e/mock-run/REPRODUCTION.md)), shortened to the parts above:

```markdown
# Reproduction report: Pasted text

- Source: text pasted.txt
- Provider: mock

## Headline results

1 of 1 reported number reproduced; all 2 open choices decided

| Quantity | Paper | Ours (± 2s) | Status |
| --- | --- | --- | --- |
| error_decay_exponent | -0.5 (abstract) | -0.493 ± 0.022 | match (tolerance 0.1) |

## Open choices and decisions

- U1 The sample size N is not stated.
  - D1 N = 100000 samples: large enough for an error bar well under the tolerance and fast in the sandbox
- U2 The paper samples a 2D quarter circle; the dimension of the main estimator is left to the reproduction.
  - D2 3D unit ball, scaled to pi: the main estimate uses the unit ball in 3D; the 2D quarter circle is the control

## Deviations

- 3D unit-ball estimate of pi instead of the paper's 2D quarter circle (comparable): still a Monte Carlo estimate of pi with the same 1/sqrt(N) error rate
```

The real file also repeats the claim, the checks table with the verdict and the control, and the spec hash.

---

## Method figure

Each run also gets a diagram of **the paper's method** (not of the simulation): boxes for its components and arrows for how data flows between them. It shows in the **Method** tab and is saved as `method.svg`.

<div align="center">
  <img src="docs/img/v2/method-figure.svg" alt="The method figure of the mock run: random points, an inside test, a fraction, a running estimate, an error curve and a slope check" width="880" />
</div>

<div align="center">
  <img src="docs/img/v2/method-desktop.png" alt="The Method tab of the mock run: the figure, a download link and the list of components with their quotes" width="880" />
</div>

**The LLM only names the parts.** It returns a `TASK: figure` spec ([`prompts.FIGURE_SYSTEM`](backend/services/llm/prompts.py)):

```json
{
  "direction": "LR",
  "components": [
    {"id": "c1", "label": "Random points in the unit square", "kind": "input", "group": "g1",
     "quote": "sampling random points in the unit square"},
    {"id": "c2", "label": "Test x^2 + y^2 <= 1", "kind": "process", "group": "g1", "quote": "..."}
  ],
  "relations": [{"from": "c1", "to": "c2", "label": "each point"}],
  "groups": [{"id": "g1", "label": "Monte Carlo estimator"}]
}
```

`kind` is one of `input`, `process`, `model`, `output`, `data`, `check` and sets the box style; `group` draws a dashed frame around related boxes; every component carries a verbatim `quote` from the paper (an untraced quote is a warning). The prompt asks for 3 to 12 components of about five words each.

**A fixed renderer draws it.** [`services/figure/render.py`](backend/services/figure/render.py) is deterministic code with no LLM in it: a layered layout (cycles are broken, boxes ordered within a layer by their neighbours' positions), labels wrapped to at most three lines, everything snapped to a 4 px grid. The same spec gives the same bytes.

**A hard gate checks it.** [`services/figure/gate.py`](backend/services/figure/gate.py) checks the spec (2 to 16 components, unique ids, labels present, relations and groups that exist) and then the SVG against the spec: it must parse, hold no `script`, `foreignObject`, `image`, `iframe` or `use` element, no event attribute and no external link; it needs a valid `viewBox`; and **every component must be in the SVG** with exactly its label text, exactly one rect, inside the `viewBox` and overlapping no other box. A spec error triggers one re-ask. A figure that fails the gate is not saved, the reasons are kept in `figure_issues` and shown in the tab, and the job still completes.

**Editable.** The output is plain SVG, one group per part, so it opens in any SVG editor or a text editor: components are `<g id="c-<id>" class="component kind-<kind>">` with one `<rect>` and a `<text>`, relations are `<g class="relation" id="e-<from>-<to>-<n>">`, groups are `<g class="group" id="g-<id>">`. Each box has a `<title>` tooltip with its label and the paper quote, and the root has a `<title>` and `<desc>`. The tab offers a **Download SVG** link. On a phone the figure scrolls inside its card and opens full size on tap.

---

## Architecture

```mermaid
flowchart LR
    U[React SPA<br/>Vite + TS] -->|POST /api/papers| A[FastAPI<br/>rate-limited]
    A -->|enqueue task| Q[(Redis)]
    A -.->|poll GET /api/jobs/:id| U
    Q -->|deliver task| W[Celery worker]
    subgraph Pipeline [run_pipeline]
      W --> I[Ingest<br/>PDF / arXiv / text]
      I --> AN[Analyze claim + spec<br/>LLM, lint, freeze]
      AN --> FG[Method figure<br/>LLM spec, SVG renderer, gate]
      AN --> G[Generate Python<br/>LLM, uses p2s]
      G --> S[Sandbox exec<br/>rlimits + timeout]
      S -->|non-zero exit or preflight fails| R[Repair<br/>LLM]
      R --> S
      S --> SO[Solids<br/>v3d meshing]
      SO --> J[Judge + reproduction<br/>plain code]
      J --> SU[Summarize<br/>LLM]
    end
    W -->|write job state| Q
    S -->|figures / GIFs / checks.json| V[(Artifacts volume)]
    SO -->|GLB + scene.resolved.json| V
    FG -->|method.svg| V
    V -->|GET /api/artifacts| U
```

**Services** (see [`docker-compose.yml`](docker-compose.yml)):

| Service | Image / build | Role |
|---------|---------------|------|
| `redis` | `redis:7-alpine` | Broker, result backend, job store, cache, rate limiter. |
| `backend` | `./backend` | FastAPI (uvicorn). Accepts submissions, enqueues work, serves job state + artifacts. |
| `worker` | `./backend` (same image, `celery` command) | Runs the pipeline and executes generated code. |
| `frontend` | `./frontend` | React build served by nginx, which reverse-proxies `/api` to the backend. |

The backend and worker **share one image and a `/data` volume** (uploads + artifacts), so the API can serve exactly what the worker produced. Keeping the pipeline in a worker means long LLM + simulation work never blocks the API.

**Why this split**

- **FastAPI** stays thin and fast - it never runs an LLM call or a simulation inline.
- **Celery + Redis** decouple submission from processing and give retries, time limits, and horizontal scaling (`--concurrency`, more worker replicas) for free.
- **The sandbox** is isolated to the worker, so untrusted generated code never touches the API process.

---

## Job lifecycle & data model

A submission becomes a `JobRecord` ([`models/job.py`](backend/models/job.py)) stored as JSON in Redis. Statuses progress:

```
queued → ingesting → analyzing → generating → executing ⇄ repairing → summarizing → completed
                                                                                    ↘ failed
```

`JobRecord` fields:

| Field | Type | Description |
|-------|------|-------------|
| `id` | str | 12-char job id. |
| `status` | enum | One of the statuses above. |
| `source_kind` / `source_ref` | str | `pdf`\|`arxiv`\|`text` and the filename / arXiv id. |
| `title` | str | Display title. |
| `created_at` / `updated_at` | ISO str | Timestamps. |
| `llm_provider` | str | The provider's name, e.g. `anthropic`, `google` or `mock`. |
| `paper_excerpt` | str | First 4k chars of the ingested text. |
| `analysis` | obj | `{ claim, why_it_matters, simulation_plan, checks[], control_hint, reported_numbers[], open_choices[] }`. Frozen once `spec_hash` is set. |
| `spec_hash` / `spec_frozen_at` / `spec_issues` | str / ISO str / list | sha256 of the frozen analysis, when it was frozen, and the lint's errors and warnings. |
| `code` | str | The generated Python. |
| `execution` | obj | `{ returncode, stdout, stderr, duration_seconds, artifacts[], scene, result_json, checks, attempt, timed_out }`. `checks` is the parsed `checks.json`; `scene` points at `scene.resolved.json` when the scene has solids. |
| `verdict` | str | The **judged** verdict: `supported` \| `refuted` \| `inconclusive` \| `error`. |
| `verdict_claimed` | str | What the script itself said in `p2s.finish`. Never used for the verdict. |
| `judgement` | obj | `{ verdict, reasons[], rows[], controls[] }`: one row per check with its status, plus the controls. |
| `reproduction` | obj | `{ headline, rows[], choices[], extra_decisions[], deviations[] }`. |
| `figure_spec` / `figure` / `figure_issues` | obj / str / list | The method figure spec, the path of `method.svg` (null if it failed the gate), and the gate's messages. |
| `summary` | str | Plain-language conclusion. |
| `error` | str \| null | Set if the pipeline threw. |

---

## The sandbox (security model)

paper2sim **executes LLM-generated code**, so [`executor.py`](backend/services/sandbox/executor.py) runs every script under layered constraints (defence in depth):

- a **fresh, isolated working directory** per run (`/data/artifacts/<job_id>/run_<n>/`);
- **`python -I`** (isolated mode) with a **stripped environment** - only `PATH`, `HOME` (→ the run dir), `MPLBACKEND=Agg`, `MPLCONFIGDIR`, and thread caps are passed;
- POSIX **rlimits** applied in a `preexec_fn` before exec:
  - `RLIMIT_CPU` - CPU-seconds cap;
  - `RLIMIT_AS` - address-space (memory) cap (Linux only; macOS is skipped because it over-reserves virtual memory for BLAS);
  - `RLIMIT_FSIZE` - max output file size;
  - `RLIMIT_NPROC` - process/thread cap;
- a **wall-clock timeout** (`SANDBOX_TIMEOUT_SECONDS + 5`) that kills the subprocess; the run is marked `timed_out`;
- `os.setsid()` so the child gets its own process group.

The script is started through a tiny launcher that puts [`sandbox_lib`](backend/sandbox_lib) (the `p2s` package) on `sys.path`. Only image/animation files produced in the run dir are collected as artifacts, `checks.json` is read back into `execution.checks`, and stdout/stderr are truncated before storage. v3d never runs in the sandbox; see [Solid bodies](#solid-bodies-v3dprinter).

> ⚠️ **This still runs model-authored code with the worker's OS privileges.** That is an acceptable trade-off for a **locally-run personal project**, but not for a multi-tenant deployment. See [Production hardening](#production-hardening).

---

## LLM providers

Everything the pipeline needs from an LLM is one method:

```python
class LLMProvider(Protocol):
    name: str
    def complete(self, system: str, user: str) -> str: ...
```

[`get_provider()`](backend/services/llm/base.py) selects the implementation based on `LLM_PROVIDER`:

- `auto` (default) → first configured of **Anthropic** → **Groq** → **Cerebras** → **Google** → **OpenRouter** → **OpenAI**, else the **mock**;
- `anthropic` → [`AnthropicProvider`](backend/services/llm/anthropic.py) (official `anthropic` SDK, `ANTHROPIC_MODEL`, `ANTHROPIC_EFFORT`; at least 16,000 output tokens, since current Claude models always think and thinking counts toward the limit);
- `groq` → [`GroqProvider`](backend/services/llm/groq.py) (fast open models, `GROQ_MODEL`);
- `cerebras` → [`CerebrasProvider`](backend/services/llm/cerebras.py) (fast open models, `CEREBRAS_MODEL`);
- `google` → [`GoogleProvider`](backend/services/llm/google.py) (Gemini via its OpenAI-compatible endpoint, `GOOGLE_MODEL`);
- `openrouter` → [`OpenRouterProvider`](backend/services/llm/openrouter.py) (many models via one API, `OPENROUTER_MODEL`);
- `openai` → [`OpenAIProvider`](backend/services/llm/openai.py) (`OPENAI_MODEL`, at least 32,000 completion tokens since reasoning counts toward them; set `OPENAI_BASE_URL` to `https://eu.api.openai.com/v1` for a project with EU data residency);
- `mock` → [`MockProvider`](backend/services/llm/mock.py).

Groq, Cerebras, Google, OpenRouter and OpenAI all share one tiny [OpenAI-compatible client](backend/services/llm/openai_compat.py) (base URL + key + model; it retries up to 4 attempts on 429, 5xx and network timeouts, honouring `Retry-After`), so adding another such provider is a few lines.

The **mock** provider keys off a `TASK:` line embedded at the top of each system prompt and returns a fixed, mutually-consistent set of responses (analysis with its frozen spec, a method figure spec, a guaranteed-to-run simulation that records through `p2s`, and a summary) built around Monte Carlo π. Real models ignore that line. This makes the app runnable offline and makes the pipeline tests fully deterministic.

Adding a provider is a ~20-line file - see [Extending paper2sim](#extending-paper2sim).

---

## How Redis is used

Redis is the backbone; it plays **four** roles ([`store.py`](backend/store.py), [`worker.py`](backend/worker.py)):

| Role | Keys | Notes |
|------|------|-------|
| **Celery broker + result backend** | Celery-managed | Task delivery and results. |
| **Job store** (source of truth) | `paper2sim:job:{id}`, `paper2sim:jobs` (sorted set by created-at) | The API and worker are separate processes; Redis keeps job state in sync. |
| **Cache** | `paper2sim:cache:arxiv:{id}` | arXiv fetches are cached for 24h. |
| **Rate limiter** | `paper2sim:rl:{key}` | Fixed-window counters (see below). |

---

## Rate limiting

`POST /api/papers` is the expensive endpoint (it triggers LLM calls + code execution), so it is rate-limited per client IP via a Redis **fixed-window counter** ([`check_rate_limit`](backend/store.py)): the first request in a window `INCR`s the key and sets its TTL, so the counter self-expires. Exceeding the limit returns **HTTP 429** with a `Retry-After` header. Defaults: **20 submissions / hour** (`RATE_LIMIT_SUBMIT`, `RATE_LIMIT_WINDOW_SECONDS`).

Behind nginx, uvicorn runs with `--proxy-headers --forwarded-allow-ips=*` so the real client IP (from `X-Forwarded-For`) is used for the limit.

---

## API reference

Base URL: `http://localhost:8000` (or same-origin `/api` behind the frontend proxy).

### `POST /api/papers`
Submit a paper. `multipart/form-data` or form-encoded. Provide **one** of:

| Field | Description |
|-------|-------------|
| `file` | A PDF upload (≤ 20 MB). |
| `arxiv` | An arXiv id or URL (e.g. `1706.03762`). |
| `text` | Pasted abstract / claim. |
| `title` | *(optional)* display title. |

```bash
# arXiv
curl -F 'arxiv=1706.03762' http://localhost:8000/api/papers
# pasted text
curl -F 'text=We claim that ...' http://localhost:8000/api/papers
# PDF
curl -F 'file=@paper.pdf' http://localhost:8000/api/papers
```
Returns `{ "job_id": "abc123..." }`. Rate-limited (429 on excess).

### `GET /api/jobs`
List recent jobs (newest first).

### `GET /api/jobs/{id}`
Full [`JobRecord`](#job-lifecycle--data-model). Poll this for live progress; returns 404 if unknown.

### `GET /api/jobs/{id}/reproduction.md`
The [reproduction report](#reproduction-report) as a Markdown download (`REPRODUCTION-<id>.md`). 404 if the job is unknown, 409 if it has no analysis yet.

### `GET /api/artifacts/{job_id}/run_{n}/figure_*.png|gif`
Serves generated figures/animations (paths come from `execution.artifacts`). The same route serves the other artifacts of a run:

| Path | What |
|------|------|
| `{job_id}/method.svg` | The [method figure](#method-figure) (`job.figure`). |
| `{job_id}/run_{n}/solid_{k}.glb` | The meshed [solid](#solid-bodies-v3dprinter) `k`. |
| `{job_id}/run_{n}/scene.resolved.json` | `scene.json` with each solid's `glb`, `offset`, `bounds` and `stats` filled in (`execution.scene`). |

### `GET /api/health`
`{ "status": "ok" }`.

Interactive docs (Swagger UI) are available at `http://localhost:8000/docs`.

---

## Configuration

All settings have working defaults ([`core/config.py`](backend/core/config.py); see [`.env.example`](.env.example)). Set via environment or a gitignored `.env`.

| Variable | Default | Purpose |
|----------|---------|---------|
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection (broker, backend, store, cache, limiter). |
| `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND` | *(= `REDIS_URL`)* | Override broker/backend independently. |
| `LLM_PROVIDER` | `auto` | `auto` \| `anthropic` \| `groq` \| `cerebras` \| `google` \| `openrouter` \| `openai` \| `mock`. |
| `ANTHROPIC_API_KEY` | *(empty)* | Enables the Claude provider. |
| `ANTHROPIC_MODEL` | `claude-opus-5-5` | Claude model used for all stages. |
| `ANTHROPIC_EFFORT` | `high` | Effort level sent as `output_config.effort`; empty to leave it out (for models without effort). |
| `GROQ_API_KEY` | *(empty)* | Enables the Groq provider. |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Groq model used for all stages. |
| `CEREBRAS_API_KEY` | *(empty)* | Enables the Cerebras provider. |
| `CEREBRAS_MODEL` | `gpt-oss-120b` | Cerebras model used for all stages. |
| `GOOGLE_AI_STUDIO_API_KEY` | *(empty)* | Enables the Google Gemini provider. |
| `GOOGLE_MODEL` | `gemini-3.6-flash` | Gemini model used for all stages. |
| `OPENROUTER_API_KEY` | *(empty)* | Enables the OpenRouter provider. |
| `OPENROUTER_MODEL` | `deepseek/deepseek-chat` | OpenRouter model used for all stages. |
| `OPENAI_API_KEY` | *(empty)* | Enables the OpenAI provider. |
| `OPENAI_MODEL` | `gpt-5.5` | OpenAI model used for all stages (sent with `max_completion_tokens`). |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Use `https://eu.api.openai.com/v1` for an EU data-residency project. |
| `LLM_MAX_TOKENS` | `8000` | Max output tokens per LLM call. |
| `MAX_REPAIR_ATTEMPTS` | `3` | Times a failing script is repaired + retried. |
| `SANDBOX_TIMEOUT_SECONDS` | `60` | CPU + wall-clock limit per script. |
| `SANDBOX_MAX_MEMORY_MB` | `2048` | Address-space cap for generated code (Linux). |
| `SANDBOX_MAX_OUTPUT_MB` | `50` | Max size of any file the script writes. |
| `SANDBOX_MAX_PROCS` | `256` | Process/thread cap for generated code. |
| `V3D_BIN` | `v3d` | Name or path of the `v3d` CLI the worker uses to mesh [solids](#solid-bodies-v3dprinter). Absent means solids show an error and nothing else changes. |
| `UPLOADS_DIR` / `ARTIFACTS_DIR` | `/data/uploads`, `/data/artifacts` | Storage paths (shared volume). |
| `RATE_LIMIT_SUBMIT` | `20` | Submissions per window, per IP. |
| `RATE_LIMIT_WINDOW_SECONDS` | `3600` | Rate-limit window length. |

---

## Frontend

A single-page React + Vite + TypeScript app ([`frontend/src`](frontend/src)). The design idea is a paper going in and an experiment coming out: a light **paper sheet** on the left, a dark **lab** on the right, joined by a four-stage pipeline.

<div align="center">
  <img src="docs/img/v2/start-desktop.png" alt="Start screen: a command-style input on the paper sheet and the runs ledger in the lab" width="880" />
</div>

- **Start screen** - the paper sheet is a single command-style input (`arXiv id, URL, or paste the text`, with a paperclip for PDFs, three example chips and a `Simulate` button). The lab shows the runs ledger (status, paper, verdict, duration).
- **Paper sheet** - the title, the extracted claim in quotation rules, source / model / start time, and a rubber-stamp verdict (`SUPPORTED`, `REFUTED` or `INCONCLUSIVE`) that lands when the run finishes. It shows the **judged** verdict, with a `script claimed: ...` line when the script said something different.
- **Pipeline** - `extract claim`, `write simulation`, `run in sandbox`, `verdict`. The active stage shows a canvas "thinking orb"; a failed stage shows the reason and a `Try again` button.
- **Lab tabs** - `Result` (figures with captions and the conclusion), `Method` (the [method figure](#method-figure) and its components), `Checks` (judged verdict with reasons, the check and control tables, the spec hash), `Reproduction` (the [report](#reproduction-report) and its download), `3D` (the three.js viewer, with [solids](#solid-bodies-v3dprinter)), `Code` (line numbers and a copy button), `Log` (sandbox output). A tab is enabled only when the job has what it shows, so runs recorded before these features simply lack the new tabs.
- **Mobile** - under 900 px the sheet stacks above the lab, the pipeline becomes a vertical list and the 3D viewer gets a 4:3 box.

| Running | Failed |
|---------|--------|
| <img src="docs/img/v2/running-desktop.png" alt="A run in progress at the sandbox stage" /> | <img src="docs/img/v2/failed-desktop.png" alt="A run that failed at write simulation" /> |

Source map:

- [`App.tsx`](frontend/src/App.tsx) - hash routing (`#/` and `#/job/<id>`), polling, the offline banner.
- [`SubmitForm`](frontend/src/components/SubmitForm.tsx) - the command input; it detects arXiv id vs pasted text vs PDF.
- [`PaperSheet`](frontend/src/components/PaperSheet.tsx), [`Stamp`](frontend/src/components/Stamp.tsx), [`Pipeline`](frontend/src/components/Pipeline.tsx), [`ThinkingOrb`](frontend/src/components/ThinkingOrb.tsx), [`Lab`](frontend/src/components/Lab.tsx), [`JobList`](frontend/src/components/JobList.tsx) (the ledger), [`Scene3D`](frontend/src/components/Scene3D.tsx).
- [`api.ts`](frontend/src/lib/api.ts) - a typed client using same-origin `/api` URLs; [`pipeline.ts`](frontend/src/lib/pipeline.ts) maps a job record to stage states.
- [`tokens.css`](frontend/src/styles/tokens.css) - every color, space, radius and type size. Fonts are Geist and Geist Mono, self-hosted from the `geist` package.

The `start` ledger rows, `result-supported` and `result-inconclusive` show recorded runs (real figures; the claim text comes from the recorded run screenshots). `method`, `checks`, `reproduction` and `3d` are the real output of the backend pipeline on the offline mock provider. `checks-claimed-vs-judged` is a **constructed** example (the mock run with two measurements edited and judged by the real gate). `running`, `failed` and the other states are sample data with placeholder titles; fields the record lacks, such as start time and duration, show a dash.

The backend does not record which stage failed, so the UI infers it from what the worker saved (no claim: extract, no code: write, no clean run: sandbox).

State is kept simple: `App` **polls** `GET /api/jobs` every 3s and the selected job every 1.5s until it reaches a terminal status. In production, nginx ([`nginx.conf`](frontend/nginx.conf)) serves the static build and proxies `/api` to the backend, so there is no CORS in the deployed setup; during `npm run dev`, Vite proxies `/api` to `:8000`.

---

## Local development

**Full stack (Docker):**

```bash
docker compose up --build       # http://localhost:5173  (API on :8000)
```

**Backend only:**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
# API (needs a Redis running):
uvicorn main:app --reload
# Worker:
celery -A worker:celery_app worker --loglevel=info
```

**Frontend only:**

```bash
cd frontend
npm install
npm run dev                     # proxies /api to http://localhost:8000
```

**Regenerate the UI screenshots (no running backend needed):** [`frontend/e2e`](frontend/e2e) stubs every `/api` call with fixture jobs built from the recorded runs, the mock provider's real pipeline output and a few sample states. `make_mock_run.py` runs the real `run_pipeline` on the mock provider (it needs the backend dependencies, and `V3D_BIN` for the solid) and rebuilds `mock-run/`:

```bash
cd frontend/e2e && V3D_BIN=/path/to/v3d ../../backend/.venv/bin/python make_mock_run.py
```

```bash
cd frontend && npm run dev &    # note the port Vite prints
npm i --no-save playwright-core && npx playwright-core install chromium
node e2e/shots.mjs docs/img/v2 http://localhost:5173
```

The script also asserts the stamp word, the pipeline states, the tabs and that nothing scrolls horizontally at 390 px and 1440 px.

A [`Makefile`](Makefile) wraps the common tasks: `make up`, `make down`, `make logs`, `make test`, `make lint`, `make fmt`, `make clean`.

---

## Testing

The suite ([`backend/tests`](backend/tests)) runs against the deterministic **mock** provider, so it needs no API key and no live Redis (Redis calls are monkeypatched):

- **`test_pipeline`** - runs `run_pipeline` end-to-end and asserts the job completes, produces a `.gif` artifact, freezes the spec, is judged `supported`, builds the reproduction report, and repairs a script that omits a check. It also asserts the gate overrides a script that claims too much. This genuinely executes the sandbox.
- **`test_spec`**, **`test_gate`** - the spec lint (non-discriminating checks, untraced quotes, the freeze hash) and every gate status, the control rules and the verdict table.
- **`test_p2s`** - the instrument library: `measure`, `control`, `decide`, `deviation`, `finish`, `mc_mean`, `fit_power_law`, `exact`.
- **`test_reproduction`** - the report statuses, default tolerances, decisions, deviations and the Markdown.
- **`test_figure`** - the figure renderer (layout, wrapping, escaping), the hard gate, and the pipeline's figure step.
- **`test_solids`** - solid meshing with v3d (see below), plus the case where the binary is missing.
- **`test_openai_compat`** - the shared LLM client retries 429, 5xx and timeouts.
- **`test_sandbox`**, **`test_api`**, **`test_ingest`**, **`test_extract`** - the sandbox limits, the HTTP routes, ingestion and parsing.

```bash
cd backend && source .venv/bin/activate
ruff check . && pytest        # or: make test  (runs inside the image)
```

Tests that need the v3d binary carry the `v3d` marker and are **skipped when it is absent**. Point `V3D_BIN` at a built binary to run them:

```bash
V3D_BIN=/path/to/v3d pytest -m v3d
```

On the author's machine, with no `V3D_BIN` the full suite ran `124 passed, 5 skipped`, and `pytest -m v3d` with `V3D_BIN` set ran `6 passed`. `ruff check .` is clean.

---

## Continuous integration

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs on every push/PR:

- **backend** - `pip install`, `ruff check`, `pytest` (with `LLM_PROVIDER=mock`);
- **solids** - builds the `v3d` CLI with `cargo install` at the pinned v3dprinter revision (cached by that revision), then runs `ruff check` and `pytest -m v3d` with `V3D_BIN` set, so the meshing tests actually run;
- **frontend** - `npm ci`, `npm run build` (type-checks with strict TS).

---

## Project layout

```
paper2sim/
├── backend/
│   ├── main.py               # thin FastAPI app: mounts routers + artifacts
│   ├── worker.py             # Celery app (Redis broker + backend)
│   ├── store.py              # Redis: jobs, index, cache, rate-limit counters
│   ├── api/                  # HTTP layer, classified per purpose
│   │   ├── health.py · papers.py · jobs.py    # routers
│   │   └── deps.py           # shared dependencies (rate_limit)
│   ├── core/config.py        # pydantic-settings
│   ├── models/job.py         # JobRecord, Analysis, ExecutionResult, JobStatus
│   ├── helpers/parsing.py    # pure helpers: extract_code, parse_analysis, parse_figure, claimed_verdict
│   ├── sandbox_lib/p2s/      # the instrument library generated scripts import
│   ├── services/             # domain logic
│   │   ├── pipeline.py       # the ingest→…→summarize Celery task
│   │   ├── spec.py           # lint + sha256 freeze of the analysis spec
│   │   ├── gate.py           # preflight + judge: the verdict, from spec and measurements
│   │   ├── reproduction.py   # paper-vs-measured report + REPRODUCTION.md
│   │   ├── figure/           # render.py (deterministic SVG) · gate.py (hard checks)
│   │   ├── solids.py         # mesh scene solids with the v3d CLI
│   │   ├── ingest/           # pdf.py · arxiv.py · __init__ (dispatch)
│   │   ├── llm/              # base · anthropic · groq · cerebras · google · openrouter · openai · mock · prompts
│   │   └── sandbox/executor.py  # resource-limited code runner
│   ├── tests/                # api · pipeline · sandbox · ingest · extract · spec · gate · p2s · reproduction · figure · solids · openai_compat
│   └── Dockerfile · requirements*.txt · pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── App.tsx · main.tsx
│   │   ├── lib/              # api client · pipeline stage logic · source detection
│   │   ├── components/       # SubmitForm · PaperSheet · Pipeline · Stamp · Lab · JobList · Scene3D
│   │   └── styles/           # tokens.css · app.css
│   ├── e2e/                  # Playwright fixtures + screenshot script (API stubbed) + make_mock_run.py
│   └── Dockerfile · nginx.conf · vite.config.ts · package.json
├── docs/                     # UI screenshots (img/, img/v2/) + generated run artifacts
├── docker-compose.yml · Makefile · .env.example
└── .github/workflows/ci.yml
```

---

## Security & secrets

- **No secrets in the repo.** Only [`.env.example`](.env.example) is tracked, with an **empty** `ANTHROPIC_API_KEY=`. The real `.env` is gitignored.
- The API key is read **only** from environment/settings ([`config.py`](backend/core/config.py)). It is never logged, never written to a job record, and never returned by the API - responses expose only the provider *name* (e.g. `mock`).
- Uploads are capped at 20 MB; generated code cannot write files larger than `SANDBOX_MAX_OUTPUT_MB`.
- To add your key locally: `cp .env.example .env` and edit `.env` (or export `ANTHROPIC_API_KEY` in your shell / deployment secrets manager). **Never commit it.**

---

## Production hardening

This project is built to run locally. Before exposing it publicly or to untrusted users, add:

- **Stronger sandboxing** - a container/microVM per job (gVisor, Firecracker, or a disposable Docker container), seccomp profiles, a read-only root filesystem, and a non-root, unprivileged user.
- **Network egress controls** - block outbound network from the sandbox so generated code can't call out.
- **Object storage** for artifacts (S3/GCS) instead of a shared local volume.
- **Auth** on the API and per-user (not just per-IP) rate limits and quotas.
- **Observability** - structured logs, metrics, and tracing around the pipeline stages.
- **Progress streaming** - replace polling with SSE/WebSockets.

---

## Extending paper2sim

**Add an LLM provider:** create `services/llm/openai.py` implementing `complete(system, user) -> str` and a `name`, then wire it into [`get_provider()`](backend/services/llm/base.py).

**Change what "proof" means:** the rules live in code, not in the prompts. Edit the status and verdict rules in [`services/gate.py`](backend/services/gate.py) (and their tests in `test_gate.py`), or the lint in [`services/spec.py`](backend/services/spec.py). To give scripts a new instrument, add it to [`sandbox_lib/p2s`](backend/sandbox_lib/p2s), document it in the generate prompt in [`services/llm/prompts.py`](backend/services/llm/prompts.py), and cover it in `test_p2s.py`. What the executor depends on is the figures plus `checks.json`.

**New figure kinds or styles:** the method figure's box styles are the `_STYLE` table in [`services/figure/render.py`](backend/services/figure/render.py); a new `kind` also needs adding to the `FigureKind` type in [`models/job.py`](backend/models/job.py) and the frontend.

**More solid primitives:** these are whatever v3d supports. Extend the language notes in the generate prompt; the meshing in [`services/solids.py`](backend/services/solids.py) does not care which primitives the source uses.

**Full-text papers:** extend [`services/ingest/arxiv.py`](backend/services/ingest/arxiv.py) to fetch and parse the PDF instead of just the abstract.

**More libraries in the sandbox:** add them to [`requirements.txt`](backend/requirements.txt) and to the allowlist in the generate prompt.

---

## Troubleshooting

| Symptom | Likely cause / fix |
|---------|--------------------|
| Job stuck in `queued` | The worker isn't running or can't reach Redis. Check `docker compose logs worker`. |
| Every run `failed` with import errors | A generated script used a library not installed in the worker image - add it to `requirements.txt`. |
| `429 Too Many Requests` | Rate limit hit; wait for `Retry-After`, or raise `RATE_LIMIT_SUBMIT`. |
| arXiv submissions error | Network egress to `export.arxiv.org` is required by the worker; check connectivity / the id format. |
| Real LLM not used | `LLM_PROVIDER=auto` falls back to `mock` when `ANTHROPIC_API_KEY` is empty. Set the key, or `LLM_PROVIDER=anthropic`. |
| A 3D solid shows `solids need the v3d binary on the worker; not installed` | The worker has no `v3d` on its `PATH`. Rebuild the image (it builds v3d), or set `V3D_BIN` to a built binary. |
| Verdict is `inconclusive` though the plots look right | Open the Checks tab: the reasons name the check that is `underpowered`, `not covered` or `borderline`, or the missing/too-loose control. |
| Artifacts 404 in the UI | Backend and worker must share the same `/data` volume (they do in `docker-compose.yml`). |

---

## Roadmap

- Stream progress with SSE/WebSockets instead of polling.
- Full-PDF parsing (equations, figures) beyond the abstract.
- Container-per-job sandboxing + network egress controls.
- A public gallery of interesting paper → simulation runs.

---

## Ideas borrowed from

The verdict gate, the reproduction report and the method figure came from reading other people's projects. **No code was copied from any of them**; only the ideas, reimplemented here.

- **[jzx05/PaperHarness](https://github.com/jzx05/PaperHarness)** turns a paper into an editable SVG figure of its method, on the principle that the environment judges and the agent only claims: a spec frozen and traced back to the paper, then a hard gate on the artifact. That became the **frozen spec** with verbatim quotes, the **gate** that computes the verdict, and the **method figure** with its hard check that no component goes missing. PaperHarness uses an image model to draw blueprints; paper2sim uses a deterministic renderer, so the same spec always gives the same SVG.
- **[BootLoops-ai/bootloops](https://github.com/BootLoops-ai/bootloops)** is a set of certified computational tools for LLM agents, with protocols such as positive controls that prove a check can fail, stated error bars, and refusing instead of inventing. That became the **`p2s` instruments**, the **positive control**, the **underpowered** status (a test too noisy to decide says so) and the **error bar on every number**.
- **[CuboiLeo/SuperMimic-Reproduced](https://github.com/CuboiLeo/SuperMimic-Reproduced)** is an independent reproduction of a paper written before the official code appeared, recording paper-vs-ours results, the choices the paper leaves open and the deviations. That became the **reproduction report**: reported vs measured, open choices vs decisions, deviations, and the `REPRODUCTION.md` download.
- **[ashw1nkumars/v3dprinter](https://github.com/ashw1nkumars/v3dprinter)** is the author's own Rust SDF modelling engine, not an outside idea but a dependency: it meshes the [solid bodies](#solid-bodies-v3dprinter).

---

## Contributing

**paper2sim is open source and contributions are very welcome** - whether it's a bug fix, a new LLM provider, better prompts, sandbox hardening, docs, or a cool paper → simulation example.

- Read [`CONTRIBUTING.md`](CONTRIBUTING.md) for the dev setup, the checks to run (`ruff` + `pytest` + frontend build), and the PR flow.
- Be kind - this project follows a [Code of Conduct](CODE_OF_CONDUCT.md).
- Not sure where to start? Open an issue to discuss an idea, or look at the [Roadmap](#roadmap) and [Extending paper2sim](#extending-paper2sim).

Good first contributions: add an OpenAI/other provider, improve the analysis/generation prompts, add example runs to the gallery, or strengthen the sandbox.

## License

[MIT](LICENSE) © 2026 Ashwin Kumar - free to use, modify, and distribute.

<div align="center">
<sub>Built with FastAPI, Celery, Redis, and React.</sub>
</div>
