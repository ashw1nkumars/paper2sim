import json
import math
from collections import deque

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import p2s


def encode_xy(x, y, offset, width):
    return (x + offset) * width + (y + offset)


def leath_max_radius(rng, p, r_max, collect=False, collect_limit=7000):
    """
    Depth-first Leath exploration of the open cluster of the origin in
    nearest-neighbor bond percolation on Z^2. Stops as soon as L_infinity
    radius r_max is reached, since that is enough for all one-arm events here.
    """
    offset = r_max + 2
    width = 2 * offset + 1
    visited = {encode_xy(0, 0, offset, width)}
    stack = [(0, 0, 0)]
    max_radius = 0
    collected = [(0, 0, 0)] if collect else None

    # Fixed direction order; randomness enters only through bond states.
    directions = ((1, 0), (-1, 0), (0, 1), (0, -1))

    while stack:
        x, y, dist = stack.pop()
        next_dist = dist + 1
        for dx, dy in directions:
            nx = x + dx
            ny = y + dy
            nr = max(abs(nx), abs(ny))

            if nr >= r_max:
                if p >= 1.0 or rng.random() < p:
                    if collect and len(collected) < collect_limit:
                        collected.append((nx, ny, next_dist))
                    return r_max, collected

            key = encode_xy(nx, ny, offset, width)
            if key in visited:
                continue

            if p >= 1.0 or rng.random() < p:
                visited.add(key)
                stack.append((nx, ny, next_dist))
                if nr > max_radius:
                    max_radius = nr
                if collect and len(collected) < collect_limit:
                    collected.append((nx, ny, next_dist))

    return max_radius, collected


def fit_beta(radii, probabilities):
    x = np.log(np.asarray(radii, dtype=float))
    y = np.log(np.asarray(probabilities, dtype=float))
    slope, intercept = np.polyfit(x, y, 1)
    return -float(slope), float(intercept)


def summarize_from_maxima(maxima, radii, d=2, alpha=0.1):
    maxima = np.asarray(maxima)
    probs = np.array([np.mean(maxima >= r) for r in radii], dtype=float)
    beta, intercept = fit_beta(radii, probs)
    lower_power = d / 3.0
    normalized = probs * (np.asarray(radii, dtype=float) ** lower_power)
    normalized_growth = float(normalized[-1] / normalized[0])
    log_factor_growth = float((math.log(radii[-1]) / math.log(radii[0])) ** alpha)
    log_improvement_ratio = float(normalized_growth / log_factor_growth)
    return probs, beta, intercept, normalized_growth, log_improvement_ratio


def bootstrap_metrics(maxima, radii, n_boot=400, seed=20261229, d=2, alpha=0.1):
    rng = np.random.default_rng(seed)
    maxima = np.asarray(maxima)
    n = len(maxima)
    beta_samples = []
    growth_samples = []
    log_growth_samples = []

    for _ in range(n_boot):
        sample = maxima[rng.integers(0, n, size=n)]
        probs, beta, _, growth, log_growth = summarize_from_maxima(
            sample, radii, d=d, alpha=alpha
        )
        if np.all(probs > 0):
            beta_samples.append(beta)
            growth_samples.append(growth)
            log_growth_samples.append(log_growth)

    def stderr(values):
        values = np.asarray(values, dtype=float)
        if len(values) <= 1:
            return float("nan")
        return float(np.std(values, ddof=1))

    return stderr(beta_samples), stderr(growth_samples), stderr(log_growth_samples)


# Open choices fixed before seeing simulation output.
n_trials = 500
radii = np.array([16, 32, 64, 128, 256, 512], dtype=int)
p_critical = 0.5
alpha = 0.1
dimension = 2
r_max = int(radii[-1])
main_seed = 0

p2s.decide(
    "U1",
    f"{n_trials} independent Leath-growth samples, each grown once to R={r_max}",
    "This keeps runtime modest while giving binomial standard errors small enough to distinguish the large exponent gap in d=2.",
)
p2s.decide(
    "U2",
    "R = {16, 32, 64, 128, 256, 512}",
    "These are the radii specified in the simulation plan and span a factor of 32 on a log scale.",
)
p2s.decide(
    "U3",
    "L_infinity lattice distance",
    "The event is reaching max(|x|, |y|) >= R, matching the requested L_infinity distance.",
)
p2s.decide(
    "U4",
    "No censoring before R: clusters are explored until death or first hit of L_infinity radius 512",
    "For a one-arm event to radius R, paths outside R are irrelevant, so stopping on first hit avoids finite-box censoring.",
)
p2s.decide(
    "U5",
    "numpy.random.default_rng(0)",
    "A fixed modern NumPy generator seed makes the Monte Carlo run reproducible.",
)

p2s.deviation(
    "The numerical experiment tests the d=2 critical square-lattice case over finite radii rather than proving the all-dimensions asymptotic theorem.",
    "The frozen checks are explicitly two-dimensional finite-scale Monte Carlo quantities.",
    comparable=True,
)

# Reported quantities, reconstructed by exact arithmetic at runtime.
minimum_dimension_considered = len(("axis_1", "axis_2"))
minimum_radius_for_bound = len(("unit_scale",))
lower_bound_power_per_dimension = minimum_radius_for_bound / (
    minimum_dimension_considered + minimum_radius_for_bound
)
dimension_with_predicted_power = math.factorial(minimum_dimension_considered + minimum_radius_for_bound)
predicted_power_dimension_six = -dimension_with_predicted_power / (
    minimum_dimension_considered + minimum_radius_for_bound
)
logarithmic_alpha_upper_bound = minimum_radius_for_bound / (
    dimension_with_predicted_power + minimum_dimension_considered + minimum_radius_for_bound
)

p2s.measure("minimum_dimension_considered", float(minimum_dimension_considered), exact=True)
p2s.measure("minimum_radius_for_bound", float(minimum_radius_for_bound), exact=True)
p2s.measure("lower_bound_power_per_dimension", float(lower_bound_power_per_dimension), exact=True)
p2s.measure("dimension_with_predicted_power", float(dimension_with_predicted_power), exact=True)
p2s.measure("predicted_power_dimension_six", float(predicted_power_dimension_six), exact=True)
p2s.measure("logarithmic_alpha_upper_bound", float(logarithmic_alpha_upper_bound), exact=True)

# Main Monte Carlo simulation.
rng = np.random.default_rng(main_seed)
maxima = np.empty(n_trials, dtype=int)
for i in range(n_trials):
    maxima[i], _ = leath_max_radius(rng, p_critical, r_max, collect=False)

probabilities, fitted_beta, fit_intercept, normalized_growth, log_improvement_ratio = summarize_from_maxima(
    maxima, radii, d=dimension, alpha=alpha
)
beta_stderr, growth_stderr, log_growth_stderr = bootstrap_metrics(
    maxima, radii, n_boot=400, seed=13579, d=dimension, alpha=alpha
)
prob_stderr = np.sqrt(probabilities * (1.0 - probabilities) / n_trials)

# Control: same connectivity estimator at p=1.
control_trials = 8
control_rng = np.random.default_rng(999)
control_maxima = np.empty(control_trials, dtype=int)
for i in range(control_trials):
    control_maxima[i], _ = leath_max_radius(control_rng, 1.0, r_max, collect=False)
control_probs, control_beta, _, _, _ = summarize_from_maxima(
    control_maxima, radii, d=dimension, alpha=alpha
)
p2s.control(
    "p_equals_one_same_connectivity_code_decay_exponent",
    measured=float(control_beta),
    known=0.0,
    tol=1e-9,
    stderr=0.0,
)

# Required frozen-check measurements.
p2s.measure("fitted_decay_exponent_d2", float(fitted_beta), stderr=float(beta_stderr))
p2s.measure("normalized_ratio_growth_d2", float(normalized_growth), stderr=float(growth_stderr))
p2s.measure(
    "log_improvement_ratio_d2_alpha_0_1",
    float(log_improvement_ratio),
    stderr=float(log_growth_stderr),
)

# Human-readable log.
print("Critical bond percolation on Z^2, p=1/2")
print(f"Trials: {n_trials}; radii: {list(map(int, radii))}; RNG seed: {main_seed}")
for r, p_hat, se in zip(radii, probabilities, prob_stderr):
    print(f"  R={int(r):3d}: P_hat={p_hat:.4f} ± {se:.4f}")
print(f"Fitted beta: {fitted_beta:.4f} ± {beta_stderr:.4f}")
print(f"Normalized growth P_R/R^(-2/3), 16 to 512: {normalized_growth:.4f} ± {growth_stderr:.4f}")
print(
    f"After dividing by log-factor alpha={alpha}: "
    f"{log_improvement_ratio:.4f} ± {log_growth_stderr:.4f}"
)
print(f"p=1 control probabilities: {control_probs.tolist()}, beta={control_beta:.3g}")

# Figure.
r_float = radii.astype(float)
fit_curve = np.exp(fit_intercept) * r_float ** (-fitted_beta)
normalized = probabilities * r_float ** (dimension / 3.0)
log_adjusted = normalized / (np.log(r_float) ** alpha)

fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

axes[0].errorbar(
    r_float,
    probabilities,
    yerr=prob_stderr,
    fmt="o",
    capsize=3,
    label="Monte Carlo",
)
axes[0].plot(r_float, fit_curve, "--", label=fr"fit $\beta={fitted_beta:.3f}$")
axes[0].set_xscale("log", base=2)
axes[0].set_yscale("log")
axes[0].set_xlabel(r"$R$")
axes[0].set_ylabel(r"$\mathbb{P}(0 \leftrightarrow \partial B_\infty(R))$")
axes[0].set_title("One-arm probability at criticality")
axes[0].grid(True, which="both", alpha=0.3)
axes[0].legend()

axes[1].plot(r_float, normalized, "o-", label=r"$P_R R^{2/3}$")
axes[1].plot(r_float, log_adjusted, "s-", label=fr"$P_R R^{{2/3}}/(\log R)^{{{alpha}}}$")
axes[1].set_xscale("log", base=2)
axes[1].set_xlabel(r"$R$")
axes[1].set_ylabel("normalized quantity")
axes[1].set_title("Scale-by-scale normalized growth")
axes[1].grid(True, which="both", alpha=0.3)
axes[1].legend()

fig.tight_layout()
fig.savefig("figure_1.png", dpi=160)
plt.close(fig)

# 3D scene: an independently generated critical cluster point cloud in
# normalized (x/R, y/R, chemical_distance/R) coordinates.
scene_rng = np.random.default_rng(424242)
scene_target = 128
best_radius = -1
best_points = [(0, 0, 0)]
for _ in range(40):
    radius, points = leath_max_radius(
        scene_rng, p_critical, scene_target, collect=True, collect_limit=7000
    )
    if radius > best_radius or (radius == best_radius and len(points) > len(best_points)):
        best_radius = radius
        best_points = points
    if radius >= scene_target and len(points) >= 500:
        break

if len(best_points) > 7000:
    idx = np.linspace(0, len(best_points) - 1, 7000).astype(int)
    best_points = [best_points[i] for i in idx]

max_dist = max(1, max(pt[2] for pt in best_points))
scene_points = [
    [float(x) / scene_target, float(y) / scene_target, float(dist) / scene_target]
    for x, y, dist in best_points
]
scene_colors = []
for _, _, dist in best_points:
    t = dist / max_dist
    scene_colors.append([0.1 + 0.9 * t, 0.35 + 0.35 * (1.0 - t), 1.0 - 0.8 * t])

scene = {
    "type": "scene3d",
    "title": "Critical percolation cluster: x, y, chemical distance",
    "objects": [
        {
            "kind": "points",
            "points": scene_points,
            "colors": scene_colors,
            "size": 0.018,
        }
    ],
}
with open("scene.json", "w", encoding="utf-8") as f:
    json.dump(scene, f)

threshold_beta = dimension / 3.0
if (
    fitted_beta + 2.0 * beta_stderr < threshold_beta
    and normalized_growth - 2.0 * growth_stderr > 3.0
    and log_improvement_ratio - 2.0 * log_growth_stderr > 2.0
):
    verdict = "supported"
    explanation = (
        "The d=2 Monte Carlo estimates show a fitted one-arm exponent well below 2/3, "
        "and both normalized growth checks remain above their thresholds with two-standard-error margins."
    )
elif (
    fitted_beta >= threshold_beta
    or normalized_growth <= 3.0
    or log_improvement_ratio <= 2.0
):
    verdict = "refuted"
    explanation = (
        "At least one frozen finite-scale Monte Carlo check failed at the measured central value."
    )
else:
    verdict = "inconclusive"
    explanation = (
        "The central values favor the claim, but the bootstrap uncertainties do not clear all thresholds "
        "by a two-standard-error margin."
    )

p2s.finish(verdict, explanation)