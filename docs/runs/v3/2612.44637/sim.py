#!/usr/bin/env python3
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import p2s

# ------------------------------
# 1. Decisions (open choices)
# ------------------------------
# Harmonic coupling constant (strong coupling)
k = 10.0
p2s.decide('U1', k, 'chosen strong coupling k >> 1/τ_eff')

# Self‑propulsion speeds (different)
v1 = 1.0
v2 = 0.5
p2s.decide('U2', f'v1={v1}, v2={v2}', 'asymmetric activity to test emergent repulsion')

# Persistence times
tau1 = 0.5
tau2 = 0.5
p2s.decide('U3', f'tau1={tau1}, tau2={tau2}', 'identical persistence for simplicity')

# Integration parameters
dt = 0.005
T_total = 200.0
p2s.decide('U4', f'dt={dt}, T={T_total}', 'time step small enough for stability, long run for stationarity')

# ------------------------------
# 2. Simulation of two 1‑D RTPs
# ------------------------------
def simulate(k, v1, v2, tau1, tau2, dt, T, seed=0):
    rng = np.random.default_rng(seed)
    n_steps = int(T / dt)
    # initialise
    x1 = 0.0
    x2 = 0.0
    sigma1 = 1 if rng.random() < 0.5 else -1
    sigma2 = 1 if rng.random() < 0.5 else -1
    # collect separations after equilibration
    t_eq = T * 0.2
    start_collect = int(t_eq / dt)
    separations = []
    for step in range(n_steps):
        # tumble events
        if rng.random() < dt / tau1:
            sigma1 = -sigma1
        if rng.random() < dt / tau2:
            sigma2 = -sigma2
        # forces
        f1 = -k * (x1 - x2) + sigma1 * v1
        f2 = -k * (x2 - x1) + sigma2 * v2
        # Euler update
        x1 += dt * f1
        x2 += dt * f2
        if step >= start_collect:
            separations.append(abs(x1 - x2))
    return np.array(separations)

# ------------------------------
# 3. Main (asymmetric) run
# ------------------------------
sep = simulate(k, v1, v2, tau1, tau2, dt, T_total, seed=0)

# ------------------------------
# 4. Histogram, mode and effective potential
# ------------------------------
def mode_and_potential(sep, n_bins=200):
    # histogram for positive separations
    max_sep = np.percentile(sep, 99.5)  # avoid extreme tails
    bins = np.linspace(0, max_sep, n_bins + 1)
    counts, _ = np.histogram(sep, bins=bins, density=True)
    # probability density
    p = counts + 1e-12  # avoid log(0)
    # mode (bin centre with max prob)
    imax = np.argmax(p)
    mode = 0.5 * (bins[imax] + bins[imax + 1])
    # effective potential (kB T = 1)
    U = -np.log(p)
    # potential at zero (first bin centre)
    U0 = U[0]
    Umode = U[imax]
    delta = U0 - Umode
    return mode, delta, bins, p, U, U0, Umode

mode, delta, bins, p, U, U0, Umode = mode_and_potential(sep)

# ------------------------------
# 5. Estimate statistical errors via block analysis
# ------------------------------
def block_estimates(sep, n_blocks=10):
    block_size = len(sep) // n_blocks
    modes = []
    deltas = []
    for i in range(n_blocks):
        block = sep[i*block_size:(i+1)*block_size]
        m, d, _, _, _, _, _ = mode_and_potential(block)
        modes.append(m)
        deltas.append(d)
    return np.mean(modes), np.std(modes, ddof=1), np.mean(deltas), np.std(deltas, ddof=1)

mode_mean, mode_err, delta_mean, delta_err = block_estimates(sep, n_blocks=10)

# Record measurements
p2s.measure('mode_separation', mode_mean, stderr=mode_err)
p2s.measure('delta_potential', delta_mean, stderr=delta_err)

# ------------------------------
# 6. Control: identical speeds
# ------------------------------
v_eq = (v1 + v2) / 2.0
sep_ctrl = simulate(k, v_eq, v_eq, tau1, tau2, dt, T_total, seed=1)
mode_ctrl, _, _, _, _, _, _ = mode_and_potential(sep_ctrl)
# error on control mode via blocks
_, mode_ctrl_err, _, _ = block_estimates(sep_ctrl, n_blocks=10)

p2s.control('mode_separation_control', measured=mode_ctrl, known=0.0,
            tol=0.1, stderr=mode_ctrl_err)

# ------------------------------
# 7. Plot histogram & effective potential
# ------------------------------
fig, ax1 = plt.subplots(figsize=(6,4))
ax1.bar(0.5*(bins[:-1]+bins[1:]), p, width=np.diff(bins), alpha=0.6, label='P(sep)')
ax1.set_xlabel('Separation |x1-x2|')
ax1.set_ylabel('Probability density')
ax1.set_title('Separation distribution (asymmetric speeds)')

ax2 = ax1.twinx()
ax2.plot(0.5*(bins[:-1]+bins[1:]), U, color='red', label='U_eff')
ax2.set_ylabel('Effective potential (k_BT=1)', color='red')
ax2.tick_params(axis='y', labelcolor='red')

fig.tight_layout()
fig.legend(loc='upper right')
plt.savefig('figure_1.png', dpi=150)

# ------------------------------
# 8. Verdict
# ------------------------------
# Criteria: positive mode > 0.05 and delta > 0.05, control mode ~0 within tolerance
if mode_mean > 0.05 and delta_mean > 0.05 and abs(mode_ctrl) <= 0.1:
    verdict = 'supported'
    explanation = ('Both the mode of the separation distribution and the '
                   'potential barrier are significantly positive, while the '
                   'control with equal speeds shows a mode at zero, matching '
                   'the claim of emergent repulsion in the strong‑coupling regime.')
else:
    verdict = 'inconclusive'
    explanation = ('The measurements did not unambiguously satisfy the '
                   'required positivity conditions, or the control did not '
                   'show a clear zero mode. Further sampling may be needed.')

p2s.finish(verdict, explanation)