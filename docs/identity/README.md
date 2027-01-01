# Identity reel

## v3.1 (current)

`v3.1/` is v3 with one correction: the spec sheet now says "6 hosted, plus an offline mock". paper2sim
gained an OpenAI provider on 2026-12-29 (anthropic, groq, cerebras, google, openrouter, openai, plus the
mock; `backend/services/llm/base.py`). Every other scene, number and timing is the same as v3, which is
kept unchanged below.

## v3

`v3/reel.svg` was the motion identity of paper2sim until v3.1: 11 scenes in 29.6 seconds, looping. It
follows the move to a judged verdict: the script only claims, and the backend's gate decides. Like
v2 it is drawn in code (SVG and CSS, no video, no script), so GitHub plays it inline. `v3/reel.mp4`
is the same reel at 2560x1440 and 30 fps for sharing, and `v3/poster.png` is its closing frame. With
reduced motion turned on, the SVG shows the closing frame as a still.

What changed from v2:
- The `RESULT_JSON` scene is gone, because that line no longer decides anything. The gate scene takes its place.
- Paper to lab shows the five stages up to the judged verdict. It no longer stamps the math paper SUPPORTED: that was the script's own claim under the old contract, and the judged re-run of that paper produced no result.
- The three runs show the judged re-run of 2026-12-28 instead of the first, self-reported verdicts.
- New scenes for the reproduction report, and for the method figure and a v3d solid.
- The job-states board is dropped to keep 11 scenes. Its split-flap effect moves to the gate's status column.

Scenes:
1. From the page: unchanged from v2.
2. Paper to lab: the semicircle-law claim, highlighted line by line, and the five pipeline stages with their job statuses: extract claim, freeze the spec, write simulation, run in sandbox, judge the verdict.
3. The gate: the script records `error_decay_exponent` and claims `supported`, and the claim line dims. The gate judges C1, C2 and the control against the frozen spec (sha256 `4f58c76a`), each PASS settles on a split-flap, and the SUPPORTED stamp lands.
4. Judged re-runs: physics inconclusive (the script claimed `True`, its control repeats check C1), math no result (the script came back cut off mid-line on all three attempts), CS inconclusive (the script claimed inconclusive, its control repeats check C1).
5. Monte Carlo pi: unchanged from v2.
6. Reproduction: the paper's -0.5 with its tolerance band of 0.1, ours at -0.493 ± 0.022 sliding in and settling inside it, MATCH on a split-flap, then U1 and U2 paired with D1 and D2, and the deviation.
7. Method and solid: the mock run's method figure redrawn to scale, box by box, then a unit sphere octant drawn in isometric view, its v3d source typed, and its mesh stats.
8. The sandbox limits.
9. `docker compose up --build` and the `curl` upload.
10. The stack, now with sympy, mpmath and v3dprinter.
11. Figure 1: unchanged from v2. This is the closing frame.

Every figure in v3 comes from this repository:
- pipeline stages and statuses: [how-it-works.md](../how-it-works.md) and `backend/models/job.py`;
- the gate's numbers, spec hash and claim: `frontend/e2e/mock-run/checks.json` and `frontend/e2e/mock-run/REPRODUCTION.md`, the real output of the offline mock run; the `p2s` calls from [verdict-gate.md](../verdict-gate.md) (The `p2s` instruments);
- the re-runs: [runs/README.md](../runs/README.md) (Re-run with the judged verdict);
- the reproduction numbers, choices and deviation: `frontend/e2e/mock-run/REPRODUCTION.md`;
- the method figure: `frontend/e2e/mock-run/method.svg`, box positions scaled by 1.29, labels set in Geist Mono, one label wrapped to two lines;
- the solid: its source from `frontend/e2e/mock-run/scene.json` (also in [3d-and-solids.md](../3d-and-solids.md), Solid bodies), its triangle count, watertightness and volume from `frontend/e2e/mock-run/scene.resolved.json` (volume 0.524; pi/6 = 0.5236);
- the stack: as in v2, plus `backend/requirements.txt` (sympy), [verdict-gate.md](../verdict-gate.md) (`p2s.exact` uses mpmath) and `backend/Dockerfile` (v3dprinter).

The Monte Carlo points and the intro and outro histograms are drawn for the reel, as in v2. The
octant's mesh lines are drawn for the reel; they are not the GLB's triangles.

## v2

`v2/reel.svg` was the motion identity before v3 of paper2sim: 10 scenes in 28 seconds, looping. It is
drawn in code (SVG and CSS, no video, no script), so GitHub plays it inline. `v2/reel.mp4` is the
same reel at 2560x1440 and 30 fps for sharing, and `v2/poster.png` is its closing frame. With
reduced motion turned on, the SVG shows the closing frame as a still.

Effects, from the Collect UI text-effect, loading and typography references: a marker sweep on the
claim lines, a split-flap board for the job states, glitch decode on the `RESULT_JSON` line, and an
odometer for the pi estimate.

Scenes:
1. From the page: the arXiv header and title of the math run typewrite on paper, the abstract collapses into points that fall into a histogram, and the `p2s` stamp lands on it.
2. Paper to lab: the semicircle-law claim, highlighted line by line, the four pipeline stages, a SUPPORTED stamp.
3. The three real runs (physics, math, CS) with their verdicts.
4. Monte Carlo pi, redrawn with seeded points; the estimate rolls in on an odometer and lands on the value computed from the dots shown.
5. The sandbox limits.
6. The `RESULT_JSON` output contract, decoded into place.
7. `docker compose up --build` and the `curl` upload.
8. The job states as a split-flap board.
9. The stack.
10. Figure 1: the semicircle density y = sqrt(4 - x^2) / (2 pi) over histogram bars of its exact bin averages, with `p2s`, the caption and the repo reference. This is the closing frame.

Every figure in the reel comes from this repository: the three runs, arXiv ids, providers and
verdicts from [runs/README.md](../runs/README.md) (Real runs table), the claim text from `frontend/e2e/fixtures.mjs`, the
sandbox limits from [security.md](../security.md) and `backend/core/config.py`, the output contract from [how-it-works.md](../how-it-works.md),
the job states from `backend/models/job.py`, and the stack from the [README](../../README.md) and `docker-compose.yml`.
The intro and outro histograms are computed from the semicircle density, not from app output; the intro header is the real math run (arXiv 1904.00397, math.PR, from [runs/README.md](../runs/README.md)). The Monte Carlo points are drawn for the reel and are not output of the app.


## First cut

`reel.svg`, `reel.mp4` (1920x1080) and `poster.png` in this folder are the first cut, kept unchanged:
11 scenes in 27.7 seconds, opening with the `p2s` wordmark and the paper and ink lockups, and
closing on the plain lockup.

Type is Geist Mono (SIL Open Font License 1.1), converted to outlines.
