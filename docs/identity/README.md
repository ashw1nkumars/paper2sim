# Identity reel

`reel.svg` is the motion identity of paper2sim: 11 scenes in 27.7 seconds, looping. It is drawn
in code (SVG and CSS, no video, no script), so GitHub plays it inline. `reel.mp4` is the same reel
at 1920x1080 and 30 fps for sharing, and `poster.png` is its closing frame. With reduced motion
turned on, the SVG shows the closing frame as a still.

Scenes:
1. The `p2s` mark types on.
2. The mark on paper and on ink.
3. Paper to lab: the semicircle-law claim, the four pipeline stages, a SUPPORTED stamp.
4. The three real runs (physics, math, CS) with their verdicts.
5. Monte Carlo pi, redrawn with seeded points; the estimate is computed from the dots shown.
6. The sandbox limits.
7. The `RESULT_JSON` output contract, typed.
8. `docker compose up --build` and the `curl` upload.
9. The job states.
10. The stack.
11. Closing lockup.

Every figure in the reel comes from this repository: the three runs, arXiv ids, providers and
verdicts from `README.md` (Real runs table), the claim text from `frontend/e2e/fixtures.mjs`, the
sandbox limits from `README.md` and `backend/core/config.py`, the output contract from `README.md`,
the job states from `backend/models/job.py`, and the stack from `README.md` and `docker-compose.yml`.
The Monte Carlo points are drawn for the reel and are not output of the app.

Type is Geist Mono (SIL Open Font License 1.1), converted to outlines.
