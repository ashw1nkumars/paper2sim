"""Deterministic, offline LLM provider.

It keys off the ``TASK:`` line in each system prompt and returns a fixed, mutually
consistent set of responses built around one classic result: Monte Carlo
estimation of pi and the law of large numbers. The generated script always runs
successfully under the sandbox, so `docker compose up` yields a real, rendered
result with no API key required.
"""

from __future__ import annotations

_ANALYSIS_JSON = """{
  "claim": "Monte Carlo estimation of pi (here with a 3D variant of the paper's 2D setup) converges to the true value, with the error shrinking at a rate proportional to 1/sqrt(N) as the number of samples N grows.",
  "why_it_matters": "This O(1/sqrt(N)) rate is the backbone of randomized numerical methods in physics, finance, and machine learning, and it holds regardless of the dimension of the problem.",
  "simulation_plan": "Estimate pi by sampling N random points and measuring the fraction that land inside the unit ball (a 3D variant of the paper's quarter-circle setup). Measure the root-mean-square error over many independent replicates at log-spaced N, fit its decay on a log-log scale, and check that the exponent is close to -0.5 and that the estimate matches pi.",
  "checks": [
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
    },
    {
      "id": "C2",
      "statement": "The estimate converges to the true value of pi.",
      "quantity": "pi_estimate",
      "kind": "equals",
      "expected": 3.14159,
      "tolerance": 0.05,
      "bounds": null,
      "null_value": 3.3,
      "quote": "converges to the true value"
    }
  ],
  "control_hint": "Run the same sampling estimator on the 2D quarter circle, whose area pi/4 is known exactly.",
  "reported_numbers": [
    {
      "id": "R1",
      "quantity": "error_decay_exponent",
      "value": -0.5,
      "unit": "",
      "tolerance": 0.1,
      "where": "abstract",
      "quote": "the absolute error shrinking at a rate proportional to 1/sqrt(N)"
    }
  ],
  "open_choices": [
    {"id": "U1", "question": "The sample size N is not stated.", "quote": ""},
    {
      "id": "U2",
      "question": "The paper samples a 2D quarter circle; the dimension of the main estimator is left to the reproduction.",
      "quote": "counting those inside the quarter circle"
    }
  ]
}"""

# A self-contained script that only uses the allowlisted libraries and always
# produces figure_1.png, figure_2.gif, scene.json (interactive 3D), and RESULT_JSON.
_SIMULATION_CODE = '''import json

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.ticker import FuncFormatter, NullLocator

import p2s

rng = np.random.default_rng(0)
N = 100000
pts = rng.random((N, 3))
inside = (pts ** 2).sum(axis=1) <= 1.0
# The unit-cube octant (volume 1) contains the unit-sphere octant (volume pi/6).
pi_estimate, pi_se = p2s.mc_mean(6.0 * inside)

# --- Interactive 3D scene: the Monte Carlo point cloud ----------------------
scene_pts = pts[:4000]
scene_inside = inside[:4000]
inside_rgb, outside_rgb = [0.404, 0.91, 0.976], [0.294, 0.353, 0.42]
colors = np.where(scene_inside[:, None], inside_rgb, outside_rgb)
scene = {
    "type": "scene3d",
    "title": "Monte Carlo points: inside vs outside the unit sphere",
    "objects": [
        {
            "kind": "points",
            "points": scene_pts.round(4).tolist(),
            "colors": colors.round(3).tolist(),
            "size": 0.02,
        },
        {
            "kind": "solid",
            "v3d": "(sphere(r=1) |> at(0, 0, -1)) & (box(1, 1, 1) |> at(0.5, 0.5, 0))",
            "center": [0.5, 0.5, 0.5],
            "color": "#9ca3af",
            "opacity": 0.25,
            "label": "unit sphere octant",
        },
    ],
}
with open("scene.json", "w") as fh:
    json.dump(scene, fh)

# --- Figure 1: 3D scatter (static) ------------------------------------------
fig1 = plt.figure(figsize=(6, 6))
ax1 = fig1.add_subplot(111, projection="3d")
smp, sin = pts[:3000], inside[:3000]
ax1.scatter(smp[sin, 0], smp[sin, 1], smp[sin, 2], s=4, color="#2f4fd0", alpha=0.5, label="inside")
ax1.scatter(smp[~sin, 0], smp[~sin, 1], smp[~sin, 2], s=4, color="#22d3ee", alpha=0.25, label="outside")
ax1.set_title("Monte Carlo estimate of pi (3D unit sphere)")
ax1.legend(loc="upper left")
fig1.savefig("figure_1.png", dpi=120, bbox_inches="tight")
plt.close(fig1)

# --- Figure 2: animated convergence of one run to pi ------------------------
ns = np.unique(np.logspace(1, np.log10(N), 40).astype(int))
running = np.array([6.0 * inside[:n].mean() for n in ns])
fig2, ax2 = plt.subplots(figsize=(7, 4.5))
ax2.axhline(np.pi, color="#16a34a", lw=2, ls="--", label="true pi")
ax2.set_xscale("log")
# Plain labels and no minor ticks: both are redrawn on every frame and dominated the runtime.
ax2.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax2.xaxis.set_minor_locator(NullLocator())
ax2.set_xlim(ns.min(), ns.max())
ax2.set_ylim(2.6, 3.7)
ax2.set_xlabel("number of samples (log scale)")
ax2.set_ylabel("estimate of pi")
ax2.set_title("Law of large numbers: the estimate converges to pi")
(line,) = ax2.plot([], [], color="#2563eb", lw=2, marker="o", ms=3, label="running estimate")
ax2.legend(loc="upper right")


def _update(i):
    line.set_data(ns[: i + 1], running[: i + 1])
    return (line,)


anim = FuncAnimation(fig2, _update, frames=len(ns), interval=80, blit=True)
anim.save("figure_2.gif", writer=PillowWriter(fps=12), dpi=72)
plt.close(fig2)

# --- C1: RMS error over independent replicates at log-spaced N --------------
grid = np.unique(np.logspace(2, 4, 12).astype(int))
replicates = 300
rmse = []
for n in grid:
    errs = np.empty(replicates)
    for r in range(replicates):
        p = rng.random((n, 3))
        errs[r] = 6.0 * ((p ** 2).sum(axis=1) <= 1.0).mean() - np.pi
    rmse.append(float(np.sqrt(np.mean(errs ** 2))))
rmse = np.array(rmse)
slope, slope_se = p2s.fit_power_law(grid, rmse, n_boot=400, seed=1)

fig3, ax3 = plt.subplots(figsize=(6.5, 4.5))
ax3.loglog(grid, rmse, "o", color="#2563eb", label="RMS error (300 replicates)")
ax3.loglog(grid, rmse[0] * (grid / grid[0]) ** -0.5, "--", color="#16a34a", label="N^-0.5")
ax3.set_xlabel("number of samples N")
ax3.set_ylabel("RMS error of the pi estimate")
ax3.set_title(f"Fitted exponent {slope:.3f} +/- {slope_se:.3f}")
ax3.legend()
fig3.savefig("figure_3.png", dpi=120, bbox_inches="tight")
plt.close(fig3)

# --- Positive control: same estimator in 2D, known area pi/4 ---------------
q = rng.random((N, 2))
quarter = ((q ** 2).sum(axis=1) <= 1.0).astype(float)
ctrl, ctrl_se = p2s.mc_mean(quarter)

p2s.measure("error_decay_exponent", slope, stderr=slope_se)
p2s.measure("pi_estimate", pi_estimate, stderr=pi_se)
p2s.decide("U1", "N = 100000 samples", "large enough for an error bar well under the tolerance and fast in the sandbox")
p2s.decide("U2", "3D unit ball, scaled to pi", "the main estimate uses the unit ball in 3D; the 2D quarter circle is the control")
p2s.deviation(
    "3D unit-ball estimate of pi instead of the paper's 2D quarter circle",
    "still a Monte Carlo estimate of pi with the same 1/sqrt(N) error rate",
    comparable=True,
)
p2s.control("quarter_circle_area", ctrl, known=np.pi / 4, tol=0.02, stderr=ctrl_se)

print("Samples:", N)
print("Estimate of pi:", round(pi_estimate, 5), "+/-", round(pi_se, 5))
print("Fitted error-decay exponent (theory = -0.5):", round(slope, 3), "+/-", round(slope_se, 3))
print("Control, 2D quarter circle area:", round(ctrl, 5), "vs", round(np.pi / 4, 5))

claim = abs(pi_estimate - np.pi) < 0.05 and abs(slope + 0.5) < 0.15
p2s.finish(
    "supported" if claim else "inconclusive",
    "Monte Carlo integration converges to pi with error shrinking at the O(1/sqrt(N)) rate.",
)
'''

_FIGURE_JSON = """{
  "direction": "LR",
  "components": [
    {"id": "c1", "label": "Random points in the unit square", "kind": "input", "group": "g1",
     "quote": "sampling random points in the unit square"},
    {"id": "c2", "label": "Test x^2 + y^2 <= 1", "kind": "process", "group": "g1",
     "quote": "counting those inside the quarter circle"},
    {"id": "c3", "label": "Fraction inside, times 4", "kind": "process", "group": "g1",
     "quote": "estimating pi"},
    {"id": "c4", "label": "Running estimate as N grows", "kind": "output", "group": null,
     "quote": "converges to the true value"},
    {"id": "c5", "label": "Error vs N on log-log axes", "kind": "data", "group": null,
     "quote": "the absolute error"},
    {"id": "c6", "label": "Fit slope, expect -0.5", "kind": "check", "group": null,
     "quote": "a rate proportional to 1/sqrt(N)"}
  ],
  "relations": [
    {"from": "c1", "to": "c2", "label": "each point"},
    {"from": "c2", "to": "c3", "label": ""},
    {"from": "c3", "to": "c4", "label": ""},
    {"from": "c3", "to": "c5", "label": ""},
    {"from": "c5", "to": "c6", "label": ""}
  ],
  "groups": [{"id": "g1", "label": "Monte Carlo estimator"}]
}"""

_SUMMARY = (
    "The simulation reconstructs the paper's claim from scratch: it scatters tens of "
    "thousands of random points inside a unit cube and counts how many fall within the "
    "unit sphere. That fraction, scaled to the sphere's volume, estimates pi to within a "
    "few thousandths, and the animated convergence plot shows the running estimate homing "
    "in on the true value as more samples arrive. You can rotate and zoom the 3D point "
    "cloud to see the sphere emerge. Fitting the shrinking error on a log-log scale "
    "recovers a slope near -0.5, exactly the O(1/sqrt(N)) rate the claim predicts. The "
    "evidence supports the claim."
)


class MockProvider:
    name = "mock"

    def complete(self, system: str, user: str) -> str:
        task = system.splitlines()[0].replace("TASK:", "").strip().lower() if system else ""
        if task == "analyze":
            return _ANALYSIS_JSON
        if task in ("generate", "repair"):
            return f"```python\n{_SIMULATION_CODE}```"
        if task == "figure":
            return _FIGURE_JSON
        if task == "summarize":
            return _SUMMARY
        return _SUMMARY
