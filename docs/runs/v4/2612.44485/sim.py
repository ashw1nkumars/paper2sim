import json
import math

import numpy as np
import scipy.stats as stats

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import p2s


def simulate_wishart_config(rng, omega_diag, n, p, total_draws, batch_size, threshold, hist_bins, scene_keep):
    mean_matrix = np.zeros((n, p), dtype=np.float64)
    for j in range(min(len(omega_diag), n, p)):
        mean_matrix[j, j] = math.sqrt(float(omega_diag[j]))

    count = 0
    trace_sum = 0.0
    trace_sumsq = 0.0
    tail_sum = 0
    eig_small_sum = 0.0
    eig_large_sum = 0.0
    hist_counts = np.zeros(len(hist_bins) - 1, dtype=np.int64)

    scene_points = []

    while count < total_draws:
        m = min(batch_size, total_draws - count)
        x = rng.standard_normal((m, n, p)) + mean_matrix[None, :, :]

        x0 = x[:, :, 0]
        x1 = x[:, :, 1]
        a = np.sum(x0 * x0, axis=1)
        c = np.sum(x1 * x1, axis=1)
        b = np.sum(x0 * x1, axis=1)

        trace = a + c
        discriminant = np.sqrt((a - c) * (a - c) + 4.0 * b * b)
        eig_large = 0.5 * (trace + discriminant)
        eig_small = 0.5 * (trace - discriminant)

        trace_sum += float(np.sum(trace))
        trace_sumsq += float(np.sum(trace * trace))
        tail_sum += int(np.sum(trace > threshold))
        eig_small_sum += float(np.sum(eig_small))
        eig_large_sum += float(np.sum(eig_large))
        hist_counts += np.histogram(trace, bins=hist_bins)[0]

        if len(scene_points) < scene_keep:
            take = min(scene_keep - len(scene_points), m)
            pts = np.column_stack((eig_small[:take], eig_large[:take], trace[:take]))
            scene_points.extend(pts.tolist())

        count += m

    mean_trace = trace_sum / count
    sample_var_trace = (trace_sumsq - count * mean_trace * mean_trace) / (count - 1)
    se_trace = math.sqrt(sample_var_trace / count)

    tail_prob = tail_sum / count
    se_tail = math.sqrt(max(tail_prob * (1.0 - tail_prob), 0.0) / count)

    return {
        "omega_diag": tuple(float(v) for v in omega_diag),
        "n": count,
        "mean_trace": mean_trace,
        "var_trace": sample_var_trace,
        "se_trace": se_trace,
        "tail_prob": tail_prob,
        "se_tail": se_tail,
        "eig_small_mean": eig_small_sum / count,
        "eig_large_mean": eig_large_sum / count,
        "hist_counts": hist_counts,
        "scene_points": scene_points,
    }


def diff_stderr(se_a, se_b):
    return math.sqrt(se_a * se_a + se_b * se_b)


def main():
    rng = np.random.default_rng(0)

    n = 5
    p = 2
    total_draws = 1_000_000
    batch_size = 100_000
    threshold = 15.0
    hist_bins = np.linspace(0.0, 40.0, 81)
    scene_keep = 600

    omega_00 = np.array([0.0, 0.0], dtype=np.float64)
    omega_10 = np.array([1.0, 0.0], dtype=np.float64)
    omega_11 = np.array([1.0, 1.0], dtype=np.float64)

    p2s.decide(
        "U1",
        "p=2, n=5, covariance I_2",
        "These are the dimensions, degrees of freedom, and covariance requested in the simulation plan; they are small enough for high-precision Monte Carlo.",
    )
    p2s.decide(
        "U2",
        "trace of W and indicator(trace(W) > 15)",
        "Both are nonconstant nondecreasing functions of the eigenvalues; the indicator probes strict stochastic tail monotonicity.",
    )
    p2s.decide(
        "U3",
        "Omega diagonals (0,0), (1,0), and (1,1)",
        "This tests increasing each noncentrality eigenvalue by one while holding the other fixed as specified.",
    )
    p2s.decide(
        "U4",
        "1,000,000 draws per Omega, numpy default_rng seed 0, float64 arithmetic",
        "This meets the requested minimum sample size while keeping runtime modest and fully reproducible.",
    )

    configs = {
        "omega_00": omega_00,
        "omega_10": omega_10,
        "omega_11": omega_11,
    }

    results = {}
    for label, omega in configs.items():
        results[label] = simulate_wishart_config(
            rng=rng,
            omega_diag=omega,
            n=n,
            p=p,
            total_draws=total_draws,
            batch_size=batch_size,
            threshold=threshold,
            hist_bins=hist_bins,
            scene_keep=scene_keep,
        )

    inc_10_vs_00 = results["omega_10"]["mean_trace"] - results["omega_00"]["mean_trace"]
    inc_11_vs_10 = results["omega_11"]["mean_trace"] - results["omega_10"]["mean_trace"]
    tail_inc_10_vs_00 = results["omega_10"]["tail_prob"] - results["omega_00"]["tail_prob"]

    se_inc_10_vs_00 = diff_stderr(results["omega_10"]["se_trace"], results["omega_00"]["se_trace"])
    se_inc_11_vs_10 = diff_stderr(results["omega_11"]["se_trace"], results["omega_10"]["se_trace"])
    se_tail_inc_10_vs_00 = diff_stderr(results["omega_10"]["se_tail"], results["omega_00"]["se_tail"])

    p2s.measure(
        "mean_trace_increase_omega_10_vs_00",
        float(inc_10_vs_00),
        stderr=float(se_inc_10_vs_00),
    )
    p2s.measure(
        "mean_trace_increase_omega_11_vs_10",
        float(inc_11_vs_10),
        stderr=float(se_inc_11_vs_10),
    )
    p2s.measure(
        "tail_probability_trace_gt_15_increase_omega_10_vs_00",
        float(tail_inc_10_vs_00),
        stderr=float(se_tail_inc_10_vs_00),
    )

    central_df = n * p
    known_mean_central = float(central_df)
    known_tail_central = float(stats.chi2.sf(threshold, df=central_df))

    p2s.control(
        "central_trace_mean_matches_chi_square_df",
        measured=float(results["omega_00"]["mean_trace"]),
        known=known_mean_central,
        tol=0.01 * known_mean_central,
        stderr=float(results["omega_00"]["se_trace"]),
    )
    p2s.control(
        "central_trace_tail_gt_15_matches_chi_square_tail",
        measured=float(results["omega_00"]["tail_prob"]),
        known=known_tail_central,
        tol=0.05 * known_tail_central,
        stderr=float(results["omega_00"]["se_tail"]),
    )

    print("Noncentral Wishart simulation: W = X^T X, p=2, n=5, covariance I_2")
    print(f"Draws per Omega: {total_draws:,}; threshold for tail event: trace(W) > {threshold:g}")
    for label in ["omega_00", "omega_10", "omega_11"]:
        r = results[label]
        print(
            f"{label} diag={r['omega_diag']}: "
            f"mean trace={r['mean_trace']:.6f} ± {r['se_trace']:.6f}, "
            f"P(trace>{threshold:g})={r['tail_prob']:.6f} ± {r['se_tail']:.6f}, "
            f"mean eigenvalues=({r['eig_small_mean']:.6f}, {r['eig_large_mean']:.6f})"
        )
    print(f"Trace increase omega_10 - omega_00: {inc_10_vs_00:.6f} ± {se_inc_10_vs_00:.6f}")
    print(f"Trace increase omega_11 - omega_10: {inc_11_vs_10:.6f} ± {se_inc_11_vs_10:.6f}")
    print(f"Tail probability increase omega_10 - omega_00: {tail_inc_10_vs_00:.6f} ± {se_tail_inc_10_vs_00:.6f}")
    print(f"Central chi-square controls: df={central_df}, exact tail={known_tail_central:.6f}")

    centers = 0.5 * (hist_bins[:-1] + hist_bins[1:])
    widths = np.diff(hist_bins)
    colors = {
        "omega_00": "#2563eb",
        "omega_10": "#dc2626",
        "omega_11": "#16a34a",
    }

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

    for label in ["omega_00", "omega_10", "omega_11"]:
        density = results[label]["hist_counts"] / (results[label]["n"] * widths)
        axes[0].plot(centers, density, label=label, color=colors[label], linewidth=1.8)
    axes[0].axvline(threshold, color="black", linestyle="--", linewidth=1.2, label="tail threshold")
    axes[0].set_xlabel("trace(W)")
    axes[0].set_ylabel("Monte Carlo density")
    axes[0].set_title("Trace distributions")
    axes[0].legend(fontsize=8)

    labels = ["omega_00", "omega_10", "omega_11"]
    means = [results[label]["mean_trace"] for label in labels]
    ses = [results[label]["se_trace"] for label in labels]
    axes[1].bar(labels, means, yerr=[1.96 * se for se in ses], color=[colors[label] for label in labels], alpha=0.78)
    axes[1].set_ylabel("mean trace(W)")
    axes[1].set_title("Mean trace with 95% Monte Carlo intervals")
    axes[1].tick_params(axis="x", rotation=20)

    fig.tight_layout()
    fig.savefig("figure_1.png", dpi=160)
    plt.close(fig)

    scene_objects = []
    for label in ["omega_00", "omega_10", "omega_11"]:
        scene_objects.append(
            {
                "kind": "points",
                "points": results[label]["scene_points"],
                "color": colors[label],
                "size": 0.045,
            }
        )

    scene = {
        "type": "scene3d",
        "title": "Wishart eigenvalue samples: (lambda_min, lambda_max, trace)",
        "objects": scene_objects,
    }
    with open("scene.json", "w", encoding="utf-8") as f:
        json.dump(scene, f)

    target_inc_10_vs_00 = float(np.sum(omega_10) - np.sum(omega_00))
    target_inc_11_vs_10 = float(np.sum(omega_11) - np.sum(omega_10))
    mean_tol = 0.05
    tail_required = 0.04

    c1_ok = abs(inc_10_vs_00 - target_inc_10_vs_00) <= mean_tol
    c2_ok = abs(inc_11_vs_10 - target_inc_11_vs_10) <= mean_tol
    c3_ok = tail_inc_10_vs_00 > tail_required

    if c1_ok and c2_ok and c3_ok:
        verdict = "supported"
        explanation = (
            "The Monte Carlo estimates show the expected unit increases in mean trace "
            "for both one-unit noncentrality eigenvalue increases, and the trace-tail "
            "probability increases by more than the specified threshold."
        )
    elif (abs(inc_10_vs_00 - target_inc_10_vs_00) > mean_tol + 3.0 * se_inc_10_vs_00 or
          abs(inc_11_vs_10 - target_inc_11_vs_10) > mean_tol + 3.0 * se_inc_11_vs_10 or
          tail_inc_10_vs_00 + 3.0 * se_tail_inc_10_vs_00 <= tail_required):
        verdict = "refuted"
        explanation = (
            "At least one frozen check is inconsistent with the simulated estimates "
            "even after accounting for Monte Carlo standard error."
        )
    else:
        verdict = "inconclusive"
        explanation = (
            "The simulation produced estimates near the requested comparisons, but "
            "one or more checks was not decisively settled relative to its tolerance."
        )

    p2s.finish(verdict, explanation)


if __name__ == "__main__":
    main()