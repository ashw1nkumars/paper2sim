import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import p2s


def make_M(n, p, omega_pair):
    M = np.zeros((n, p), dtype=float)
    M[0, 0] = math.sqrt(float(omega_pair[0]))
    M[1, 1] = math.sqrt(float(omega_pair[1]))
    return M


def simulate_condition(rng, omega_pair, n, p, N, threshold):
    M = make_M(n, p, omega_pair)
    Z = rng.standard_normal((N, n, p))
    X = Z + M[None, :, :]

    w11 = np.sum(X[:, :, 0] * X[:, :, 0], axis=1)
    w22 = np.sum(X[:, :, 1] * X[:, :, 1], axis=1)
    w12 = np.sum(X[:, :, 0] * X[:, :, 1], axis=1)

    tr = w11 + w22
    disc = np.sqrt((w11 - w22) ** 2 + 4.0 * w12 ** 2)
    lmax = 0.5 * (tr + disc)
    lmin = 0.5 * (tr - disc)
    tail = (lmax > threshold).astype(float)

    return {
        "omega": tuple(omega_pair),
        "trace": tr,
        "lmin": lmin,
        "lmax": lmax,
        "tail": tail,
    }


def mean_se(x):
    x = np.asarray(x, dtype=float)
    return float(np.mean(x)), float(np.std(x, ddof=1) / math.sqrt(x.size))


def prop_se(ind):
    ind = np.asarray(ind, dtype=float)
    count = float(np.sum(ind))
    N = float(ind.size)
    p_hat = count / N
    p_smooth = (count + 0.5) / (N + 1.0)
    se = math.sqrt(p_smooth * (1.0 - p_smooth) / N)
    return float(p_hat), float(se)


def diff_mean_se(a, b):
    ma, sea = mean_se(a)
    mb, seb = mean_se(b)
    return ma - mb, math.sqrt(sea * sea + seb * seb)


def diff_prop_se(a, b):
    pa, sea = prop_se(a)
    pb, seb = prop_se(b)
    return pa - pb, math.sqrt(sea * sea + seb * seb)


def main():
    rng = np.random.default_rng(0)

    p = 2
    n = 5
    N = 200000
    threshold = 50.0

    p2s.decide(
        "U1",
        "Use p=2, n=5, scale I_2.",
        "These are the dimensions, degrees of freedom, and scale specified in the simulation plan and make direct two-eigenvalue checks inexpensive.",
    )
    p2s.decide(
        "U2",
        "Use trace(lambda)=lambda_1+lambda_2 and the indicator 1{lambda_max>50}.",
        "Both are nonconstant coordinatewise nondecreasing functions of the ordered Wishart eigenvalues.",
    )
    p2s.decide(
        "U3",
        "Use Omega eigenvalue pairs (0,0), (2,0), (2,3), and (64,64).",
        "These are the frozen noncentrality cases requested for small mean shifts and a large-tail-power comparison.",
    )
    p2s.decide(
        "U4",
        "Use N=200000 Monte Carlo draws per condition and numpy.random.default_rng(0).",
        "This follows the simulation plan while keeping the run reproducible and fast.",
    )
    p2s.decide(
        "U5",
        "Use the rejection event lambda_max > 50.",
        "This is the frozen monotone eigenvalue rejection region for the tail-probability power check.",
    )

    omega_list = [(0.0, 0.0), (2.0, 0.0), (2.0, 3.0), (64.0, 64.0)]
    results = {}
    for omega in omega_list:
        results[omega] = simulate_condition(rng, omega, n, p, N, threshold)

    control_a = simulate_condition(rng, (2.0, 0.0), n, p, N, threshold)
    control_b = simulate_condition(rng, (2.0, 0.0), n, p, N, threshold)

    d_20_00, se_20_00 = diff_mean_se(results[(2.0, 0.0)]["trace"], results[(0.0, 0.0)]["trace"])
    d_23_20, se_23_20 = diff_mean_se(results[(2.0, 3.0)]["trace"], results[(2.0, 0.0)]["trace"])
    d_23_00, se_23_00 = diff_mean_se(results[(2.0, 3.0)]["trace"], results[(0.0, 0.0)]["trace"])
    tail_6464_00, se_tail_6464_00 = diff_prop_se(results[(64.0, 64.0)]["tail"], results[(0.0, 0.0)]["tail"])

    p2s.measure("mean_trace_diff_omega_2_0_vs_0_0", d_20_00, stderr=se_20_00)
    p2s.measure("mean_trace_diff_omega_2_3_vs_2_0", d_23_20, stderr=se_23_20)
    p2s.measure("mean_trace_diff_omega_2_3_vs_0_0", d_23_00, stderr=se_23_00)
    p2s.measure("tail_prob_lmax_gt_50_diff_omega_64_64_vs_0_0", tail_6464_00, stderr=se_tail_6464_00)

    ctrl_trace_diff, ctrl_trace_se = diff_mean_se(control_a["trace"], control_b["trace"])
    ctrl_tail_diff, ctrl_tail_se = diff_prop_se(control_a["tail"], control_b["tail"])
    central_trace_mean, central_trace_se = mean_se(results[(0.0, 0.0)]["trace"])

    p2s.control(
        "control_same_omega_2_0_mean_trace_diff",
        ctrl_trace_diff,
        0.0,
        tol=0.08,
        stderr=ctrl_trace_se,
    )
    p2s.control(
        "control_same_omega_2_0_tail_prob_diff_lmax_gt_50",
        ctrl_tail_diff,
        0.0,
        tol=0.01,
        stderr=ctrl_tail_se,
    )
    p2s.control(
        "control_central_wishart_trace_mean",
        central_trace_mean,
        float(n * p),
        tol=0.2,
        stderr=central_trace_se,
    )

    print("Noncentral Wishart eigenvalue monotonicity simulation")
    print(f"Setup: p={p}, n={n}, scale=I, N={N}, threshold lambda_max>{threshold:g}, seed=0")
    for omega in omega_list:
        tr_mean, tr_se = mean_se(results[omega]["trace"])
        lm_mean, lm_se = mean_se(results[omega]["lmax"])
        tail_p, tail_se = prop_se(results[omega]["tail"])
        print(
            f"Omega={omega}: mean(trace)={tr_mean:.5f}±{tr_se:.5f}, "
            f"mean(lambda_max)={lm_mean:.5f}±{lm_se:.5f}, "
            f"P(lambda_max>{threshold:g})={tail_p:.6f}±{tail_se:.6f}"
        )
    print(f"C1 trace diff (2,0)-(0,0): {d_20_00:.5f} ± {se_20_00:.5f}")
    print(f"C2 trace diff (2,3)-(2,0): {d_23_20:.5f} ± {se_23_20:.5f}")
    print(f"C3 trace diff (2,3)-(0,0): {d_23_00:.5f} ± {se_23_00:.5f}")
    print(f"C4 tail diff (64,64)-(0,0): {tail_6464_00:.6f} ± {se_tail_6464_00:.6f}")
    print(f"Control same-Omega trace diff: {ctrl_trace_diff:.5f} ± {ctrl_trace_se:.5f}")
    print(f"Control same-Omega tail diff: {ctrl_tail_diff:.6f} ± {ctrl_tail_se:.6f}")
    print(f"Control central trace mean: {central_trace_mean:.5f} ± {central_trace_se:.5f}")

    labels = ["(0,0)", "(2,0)", "(2,3)", "(64,64)"]
    trace_means = []
    trace_ses = []
    tail_probs = []
    tail_ses = []
    for omega in omega_list:
        m, s = mean_se(results[omega]["trace"])
        trace_means.append(m)
        trace_ses.append(s)
        q, qs = prop_se(results[omega]["tail"])
        tail_probs.append(q)
        tail_ses.append(qs)

    fig, axes = plt.subplots(1, 3, figsize=(14, 4))

    axes[0].bar(labels, trace_means, yerr=trace_ses, capsize=4, color=["#94a3b8", "#38bdf8", "#22c55e", "#f97316"])
    axes[0].set_title("Mean trace")
    axes[0].set_xlabel("Omega eigenvalues")
    axes[0].set_ylabel("E[trace(W)]")

    axes[1].bar(labels, tail_probs, yerr=tail_ses, capsize=4, color=["#94a3b8", "#38bdf8", "#22c55e", "#f97316"])
    axes[1].set_title(r"Tail probability")
    axes[1].set_xlabel("Omega eigenvalues")
    axes[1].set_ylabel(r"P($\lambda_{\max}>50$)")
    axes[1].set_ylim(0.0, 1.05)

    bins = np.linspace(0.0, 150.0, 90)
    for omega, label in zip(omega_list, labels):
        axes[2].hist(
            results[omega]["lmax"],
            bins=bins,
            density=True,
            histtype="step",
            linewidth=1.4,
            label=label,
        )
    axes[2].axvline(threshold, color="black", linestyle="--", linewidth=1.0, label="threshold")
    axes[2].set_title(r"Distribution of $\lambda_{\max}$")
    axes[2].set_xlabel(r"$\lambda_{\max}$")
    axes[2].set_ylabel("density")
    axes[2].legend(fontsize=8)

    fig.tight_layout()
    fig.savefig("figure_1.png", dpi=160)
    plt.close(fig)

    c1_ok = abs(d_20_00 - 2.0) <= 0.08
    c2_ok = abs(d_23_20 - 3.0) <= 0.10
    c3_ok = abs(d_23_00 - 5.0) <= 0.12
    c4_ok = tail_6464_00 > 0.9

    if c1_ok and c2_ok and c3_ok and c4_ok:
        verdict = "supported"
        explanation = (
            "The simulated trace increases match the noncentrality increases, and the monotone "
            "lambda_max tail event becomes much more likely under Omega=(64,64). Controls were near their known values."
        )
    elif (not c1_ok) or (not c2_ok) or (not c3_ok) or (not c4_ok):
        verdict = "refuted"
        explanation = (
            "At least one frozen numerical check failed under this Monte Carlo run, despite using the requested Wishart setup."
        )
    else:
        verdict = "inconclusive"
        explanation = "The Monte Carlo run did not decisively settle all frozen checks."

    p2s.finish(verdict, explanation)


if __name__ == "__main__":
    main()