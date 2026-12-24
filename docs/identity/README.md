# Identity reel

`reel.svg` is the motion identity of paper2sim: 10 scenes in 28 seconds, looping. It is drawn
in code (SVG and CSS, no video, no script), so GitHub plays it inline. `reel.mp4` is the same reel
at 2560x1440 and 30 fps for sharing, and `poster.png` is its closing frame. With reduced motion
turned on, the SVG shows the closing frame as a still.

Scenes:
1. From the page: the arXiv header and title of the math run typewrite on paper, the abstract collapses into points that fall into a histogram, and the `p2s` stamp lands on it.
2. Paper to lab: the semicircle-law claim, the four pipeline stages, a SUPPORTED stamp.
3. The three real runs (physics, math, CS) with their verdicts.
4. Monte Carlo pi, redrawn with seeded points; the estimate is computed from the dots shown.
5. The sandbox limits.
6. The `RESULT_JSON` output contract, typed.
7. `docker compose up --build` and the `curl` upload.
8. The job states.
9. The stack.
10. Figure 1: the semicircle density y = sqrt(4 - x^2) / (2 pi) over histogram bars of its exact bin averages, with `p2s`, the caption and the repo reference. This is the closing frame.

Every figure in the reel comes from this repository: the three runs, arXiv ids, providers and
verdicts from `README.md` (Real runs table), the claim text from `frontend/e2e/fixtures.mjs`, the
sandbox limits from `README.md` and `backend/core/config.py`, the output contract from `README.md`,
the job states from `backend/models/job.py`, and the stack from `README.md` and `docker-compose.yml`.
The intro and outro histograms are computed from the semicircle density, not from app output; the intro header is the real math run (arXiv 1904.00397, math.PR, from `README.md`). The Monte Carlo points are drawn for the reel and are not output of the app.

Type is Geist Mono (SIL Open Font License 1.1), converted to outlines.
