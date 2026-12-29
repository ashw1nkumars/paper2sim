import json
import math

import numpy as np
import scipy.ndimage as ndi

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import p2s


def simulate_rtp_separation(
    v1,
    v2,
    gamma1,
    gamma2,
    lam,
    total_time,
    burn_time,
    sample_dt,
    rng,
    return_drive=False,
):
    sample_times = np.arange(burn_time, total_time, sample_dt, dtype=float)
    n = len(sample_times)
    xs = np.empty(n, dtype=float)
    drives = np.empty(n, dtype=float) if return_drive else None

    s1 = int(rng.choice(np.array([-1, 1])))
    s2 = int(rng.choice(np.array([-1, 1])))
    x = 0.0
    t = 0.0
    idx = 0
    total_rate = gamma1 + gamma2

    while idx < n:
        a = v1 * s1 - v2 * s2
        x_eq = a / lam
        dt_event = rng.exponential(1.0 / total_rate)
        t_event = t + dt_event
        seg_end = min(t_event, total_time)

        i1 = np.searchsorted(sample_times, seg_end, side="left")
        if i1 > idx:
            ts = sample_times[idx:i1]
            xs[idx:i1] = x_eq + (x - x_eq) * np.exp(-lam * (ts - t))
            if return_drive:
                drives[idx:i1] = x_eq
            idx = i1

        x = x_eq + (x - x_eq) * math.exp(-lam * (seg_end - t))
        t = seg_end

        if t_event >= total_time:
            break

        if rng.random() < gamma1 / total_rate:
            s1 = -s1
        else:
            s2 = -s2

    if idx < n:
        a = v1 * s1 - v2 * s2
        x_eq = a / lam
        ts = sample_times[idx:n]
        xs[idx:n] = x_eq + (x - x_eq) * np.exp(-lam * (ts - t))
        if return_drive:
            drives[idx:n] = x_eq

    if return_drive:
        return sample_times, xs, drives
    return xs


def estimate_from_samples(r_abs, bins, smooth_sigma_bins):
    counts, edges = np.histogram(r_abs, bins=bins, density=True)
    density = ndi.gaussian_filter1d(counts.astype(float), smooth_sigma_bins, mode="reflect")
    centers = 0.5 * (edges[:-1] + edges[1:])
    mode_idx = int(np.argmax(density))
    mode_r = float(centers[mode_idx])
    p0 = float(density[0])
    pmode = float(density[mode_idx])
    ratio = float(pmode / p0) if p0 > 0 else float("inf")
    mean_abs = float(np.mean(r_abs))
    u_eff = -np.log(np.maximum(density, np.max(density) * 1e-12))
    u_eff = u_eff - np.min(u_eff)
    return {
        "centers": centers,
        "density": density,
        "u_eff": u_eff,
        "mode_r": mode_r,
        "ratio": ratio,
        "mean_abs": mean_abs,
    }


def replicate_metrics(
    v1,
    v2,
    gamma1,
    gamma2,
    lam,
    n_reps,
    total_time,
    burn_time,
    sample_dt,
    bins,
    smooth_sigma_bins,
    seed0,
):
    all_r = []
    modes = []
    ratios = []
    means = []

    for rep in range(n_reps):
        rng = np.random.default_rng(seed0 + rep)
        xs = simulate_rtp_separation(
            v1, v2, gamma1, gamma2, lam, total_time, burn_time, sample_dt, rng
        )
        r = np.abs(xs)
        est = estimate_from_samples(r, bins, smooth_sigma_bins)
        all_r.append(r)
        modes.append(est["mode_r"])
        ratios.append(est["ratio"])
        means.append(est["mean_abs"])

    pooled_r = np.concatenate(all_r)
    pooled_est = estimate_from_samples(pooled_r, bins, smooth_sigma_bins)

    bin_width = float(bins[1] - bins[0])
    mode_stderr = float(np.std(modes, ddof=1) / math.sqrt(n_reps))
    mode_stderr = math.sqrt(mode_stderr * mode_stderr + (bin_width / math.sqrt(12.0)) ** 2)
    ratio_stderr = float(np.std(ratios, ddof=1) / math.sqrt(n_reps))
    mean_stderr = float(np.std(means, ddof=1) / math.sqrt(n_reps))

    return pooled_est, {
        "mode_stderr": mode_stderr,
        "ratio_stderr": ratio_stderr,
        "mean_stderr": mean_stderr,
        "rep_modes": np.array(modes),
        "rep_ratios": np.array(ratios),
        "rep_means": np.array(means),
        "pooled_r": pooled_r,
    }


def write_scene(v1, v2, gamma1, gamma2, lam):
    rng = np.random.default_rng(12345)
    times, xs, drives = simulate_rtp_separation(
        v1,
        v2,
        gamma1,
        gamma2,
        lam,
        total_time=20.0,
        burn_time=0.0,
        sample_dt=0.05,
        rng=rng,
        return_drive=True,
    )
    points = [[float(t), float(x), float(d)] for t, x, d in zip(times, xs, drives)]
    scene = {
        "type": "scene3d",
        "title": "RTP separation trajectory: time, signed separation, instantaneous force-balance separation",
        "objects": [
            {"kind": "line", "points": points, "color": "#22d3ee"},
            {"kind": "points", "points": points[::10], "color": "#f97316", "size": 0.025},
        ],
    }
    with open("scene.json", "w", encoding="utf-8") as f:
        json.dump(scene, f)


def main():
    v1 = 1.0
    v2 = 3.0
    gamma1 = 1.0
    gamma2 = 1.0
    lam = 20.0

    n_reps = 10
    total_time = 2500.0
    burn_time = 200.0
    sample_dt = 0.025

    r_max = 0.25
    n_bins = 250
    bins = np.linspace(0.0, r_max, n_bins + 1)
    smooth_sigma_bins = 1.5

    p2s.decide(
        "U1",
        "v1=1 and v2=3",
        "The prompt's frozen simulation plan specifies unequal speeds v1=1 and v2=3.",
    )
    p2s.decide(
        "U2",
        "gamma1=gamma2=1",
        "The prompt's frozen simulation plan specifies equal symmetric tumble rates of 1.",
    )
    p2s.decide(
        "U3",
        "lambda=20 with mobility set to 1",
        "The prompt asks for the strong-coupling case with harmonic relaxation rate lambda=20.",
    )
    p2s.decide(
        "U4",
        f"{n_reps} independent event-driven runs, total_time={total_time}, burn_time={burn_time}, sample_dt={sample_dt}",
        "These fixed values give many post-burn-in samples while keeping the run short; the event-driven update avoids time-step integration bias.",
    )
    p2s.decide(
        "U5",
        f"fixed histogram on r in [0,{r_max}] with {n_bins} bins, Gaussian smoothing sigma={smooth_sigma_bins} bins",
        "A fixed histogram directly estimates P(r), and mild predeclared smoothing stabilizes the inferred effective potential minimum.",
    )

    particle_speeds = np.array([v1, v2], dtype=float)
    spatial_axes = np.array(["x"])
    limiting_regimes = ["weak coupling", "intermediate coupling", "strong coupling"]

    p2s.measure("number_of_particles", float(len(particle_speeds)), exact=True)
    p2s.measure("spatial_dimension", float(len(spatial_axes)), exact=True)
    p2s.measure("number_of_limiting_regimes", float(len(limiting_regimes)), exact=True)

    est, errs = replicate_metrics(
        v1,
        v2,
        gamma1,
        gamma2,
        lam,
        n_reps,
        total_time,
        burn_time,
        sample_dt,
        bins,
        smooth_sigma_bins,
        seed0=1000,
    )

    ctrl_est, ctrl_errs = replicate_metrics(
        2.0,
        2.0,
        gamma1,
        gamma2,
        lam,
        n_reps,
        total_time,
        burn_time,
        sample_dt,
        bins,
        smooth_sigma_bins,
        seed0=5000,
    )

    p2s.measure(
        "effective_potential_min_separation",
        est["mode_r"],
        stderr=errs["mode_stderr"],
    )
    p2s.measure(
        "density_ratio_mode_to_zero",
        est["ratio"],
        stderr=errs["ratio_stderr"],
    )
    p2s.measure(
        "mean_absolute_separation",
        est["mean_abs"],
        stderr=errs["mean_stderr"],
    )

    p2s.control(
        "equal_speed_control_effective_potential_min_separation",
        measured=ctrl_est["mode_r"],
        known=0.0,
        tol=0.04,
        stderr=ctrl_errs["mode_stderr"],
    )

    print("Run-and-tumble harmonic-coupling simulation")
    print(f"Unequal speeds: v1={v1}, v2={v2}, gamma1=gamma2={gamma1}, lambda={lam}")
    print(f"Samples per condition: {n_reps} replicates x {len(np.arange(burn_time, total_time, sample_dt))} samples")
    print(
        "Unequal-speed estimate: "
        f"r_mode={est['mode_r']:.6f} ± {errs['mode_stderr']:.6f}, "
        f"P(mode)/P(0)={est['ratio']:.3f} ± {errs['ratio_stderr']:.3f}, "
        f"<|x|>={est['mean_abs']:.6f} ± {errs['mean_stderr']:.6f}"
    )
    print(
        "Equal-speed control: "
        f"r_mode={ctrl_est['mode_r']:.6f} ± {ctrl_errs['mode_stderr']:.6f}, "
        f"P(mode)/P(0)={ctrl_est['ratio']:.3f}"
    )

    fig, axes = plt.subplots(2, 1, figsize=(7.2, 7.0), sharex=True)
    axes[0].plot(est["centers"], est["density"], color="#2563eb", lw=2.0, label="unequal speeds v1=1, v2=3")
    axes[0].plot(ctrl_est["centers"], ctrl_est["density"], color="#dc2626", lw=1.8, label="equal-speed control v1=v2=2")
    axes[0].axvline(est["mode_r"], color="#2563eb", ls="--", lw=1.2)
    axes[0].axvline(ctrl_est["mode_r"], color="#dc2626", ls="--", lw=1.2)
    axes[0].set_ylabel("estimated density P(r)")
    axes[0].legend(loc="best")
    axes[0].grid(alpha=0.25)

    axes[1].plot(est["centers"], est["u_eff"], color="#2563eb", lw=2.0)
    axes[1].plot(ctrl_est["centers"], ctrl_est["u_eff"], color="#dc2626", lw=1.8)
    axes[1].axvline(abs(v2 - v1) / lam, color="black", ls=":", lw=1.2, label=r"$|v_2-v_1|/\lambda$")
    axes[1].set_xlabel("absolute separation r")
    axes[1].set_ylabel(r"$U_{\rm eff}(r)-\min U_{\rm eff}$")
    axes[1].legend(loc="best")
    axes[1].grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig("figure_1.png", dpi=180)
    plt.close(fig)

    fig2, ax2 = plt.subplots(figsize=(7.0, 4.0))
    show_n = min(60000, len(errs["pooled_r"]))
    ax2.hist(errs["pooled_r"][:show_n], bins=bins, color="#60a5fa", alpha=0.75, density=True)
    ax2.set_xlabel("absolute separation r")
    ax2.set_ylabel("density from first pooled samples")
    ax2.set_title("Stationary absolute-separation histogram, unequal speeds")
    ax2.grid(alpha=0.25)
    fig2.tight_layout()
    fig2.savefig("figure_2.png", dpi=160)
    plt.close(fig2)

    write_scene(v1, v2, gamma1, gamma2, lam)

    mode = est["mode_r"]
    ratio = est["ratio"]
    mode_se = errs["mode_stderr"]
    ratio_se = errs["ratio_stderr"]

    supported = (
        mode - 2.0 * mode_se > 0.04
        and ratio - 2.0 * ratio_se > 2.0
        and 0.07 <= mode <= 0.13
        and ctrl_est["mode_r"] <= 0.04
    )

    if supported:
        verdict = "supported"
        explanation = (
            "The simulated stationary separation density has its effective-potential minimum "
            "at a nonzero separation near the strong-coupling force-balance value, with density "
            "at the mode well above the density near zero; the equal-speed control peaks at zero."
        )
    else:
        uncertain = (
            abs(mode - 0.04) <= 2.0 * mode_se
            or abs(ratio - 2.0) <= 2.0 * ratio_se
            or mode_se > 0.02
        )
        verdict = "inconclusive" if uncertain else "refuted"
        explanation = (
            "The measured mode, density ratio, or equal-speed control did not robustly satisfy "
            "all predeclared support criteria."
        )

    p2s.finish(verdict, explanation)


if __name__ == "__main__":
    main()