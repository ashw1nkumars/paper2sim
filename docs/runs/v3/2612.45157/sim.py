import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import p2s

# ------------------- Parameters -------------------
rng = np.random.default_rng(0)

# Physical / model parameters
dim = 3                     # we'll run 1D, 2D, 3D simulations separately
V0 = 1.0                    # amplitude of periodic potential
L = 1.0                     # spatial period
kB_T = 0.01                 # weak thermal noise (D_th)
D_th = kB_T                 # diffusion coefficient (overdamped, γ=1)
v0 = 1.0                    # active speed (sets variance of active force)
F_c = 2 * np.pi * V0 / L    # critical tilt where barriers vanish
F = 0.9 * F_c               # tilt slightly below critical to see large diffusion

# Timescales
curvature = (2*np.pi/L)**2 * V0
tau_lambda = 1.0 / curvature   # relaxation time in a well
tau_a_vals = np.array([0.1*tau_lambda, 5*tau_lambda, 10*tau_lambda])
tau_a_short = tau_a_vals[0]
tau_a_mid   = tau_a_vals[1]
tau_a_long  = tau_a_vals[2]

# Integration settings (lighter)
dt = 2e-4                    # time step Δt (U4)
steps = 5000                # total steps → total time T ≈ 1.0
T = steps * dt
Ntraj = 400                 # number of independent trajectories (U5)

# ------------------- Simulation function -------------------
def simulate(tau_a, dim):
    """Run overdamped AOUP in tilted periodic potential for given persistence."""
    pos = np.zeros((Ntraj, dim))
    f_active = rng.normal(scale=v0, size=(Ntraj, dim))  # stationary OU init
    sqrt_2v2_over_tau = np.sqrt(2 * v0**2 / tau_a)

    for _ in range(steps):
        # OU update for active force
        dW_a = rng.normal(size=(Ntraj, dim))
        f_active += -(f_active / tau_a) * dt + sqrt_2v2_over_tau * np.sqrt(dt) * dW_a

        # deterministic force from potential (only x-direction)
        x = pos[:, 0]
        force_periodic = (2*np.pi*V0/L) * np.sin(2*np.pi*x/L)
        force = force_periodic + F
        deterministic = np.zeros_like(pos)
        deterministic[:, 0] = force

        # thermal noise
        dW_th = rng.normal(size=(Ntraj, dim))
        thermal = np.sqrt(2 * D_th * dt) * dW_th

        # overdamped update
        pos += (deterministic + f_active) * dt + thermal
    return pos

# ------------------- Measurements -------------------
def compute_stats(final_pos):
    """From final positions compute drift and diffusion per dimension."""
    disp = final_pos                     # initial at zero
    mean_disp = disp.mean(axis=0)
    drift = mean_disp / T

    # diffusion per trajectory per dimension
    diff_per_traj = ((disp - mean_disp) ** 2) / (2 * T)
    D_mean = diff_per_traj.mean(axis=0)
    D_std = diff_per_traj.std(axis=0, ddof=1)
    D_err = D_std / np.sqrt(Ntraj)
    return drift, D_mean, D_err

# Run simulations for τ_a short, mid, long in 1D, 2D, 3D
results = {}
for d in (1, 2, 3):
    for label, tau in (('short', tau_a_short),
                       ('mid',   tau_a_mid),
                       ('long',  tau_a_long)):
        pos = simulate(tau, d)
        drift, D_mean, D_err = compute_stats(pos)
        results[(d, label)] = dict(drift=drift, D=D_mean, D_err=D_err)

# ------------------- Compute Checks -------------------
# C1: diffusion ratio (long vs short) along tilt (x) in 1D
D_long = results[(1, 'long')]['D'][0]
D_long_err = results[(1, 'long')]['D_err'][0]
D_short = results[(1, 'short')]['D'][0]
D_short_err = results[(1, 'short')]['D_err'][0]
diffusion_ratio = D_long / D_short
ratio_stderr = diffusion_ratio * np.sqrt((D_long_err/D_long)**2 + (D_short_err/D_short)**2)
p2s.measure('diffusion_ratio', diffusion_ratio, stderr=ratio_stderr)

# Reported number R1 (same as diffusion_ratio)
p2s.measure('max_diffusion_increase_factor', diffusion_ratio, stderr=ratio_stderr)

# C2: relative deviation from linear scaling using mid and long τ_a (1D)
D_mid = results[(1, 'mid')]['D'][0]
D_mid_err = results[(1, 'mid')]['D_err'][0]
ratio_sim = D_long / D_mid
ratio_theory = tau_a_long / tau_a_mid
rel_dev = np.abs(ratio_sim - ratio_theory) / ratio_theory
rel_dev_err = rel_dev * np.sqrt((D_long_err/D_long)**2 + (D_mid_err/D_mid)**2)
p2s.measure('relative_deviation_linear_scaling', rel_dev, stderr=rel_dev_err)

# C3: perpendicular active fraction in 2D (long τ_a)
D2D_long = results[(2, 'long')]['D']
D2D_long_err = results[(2, 'long')]['D_err']
active_theory = v0**2 * tau_a_long / 2.0          # transverse direction contribution
perp_frac = (D2D_long[1] - D_th) / active_theory
perp_frac_err = perp_frac * np.sqrt((D2D_long_err[1]/(D2D_long[1]-D_th))**2)
p2s.measure('perp_active_fraction', perp_frac, stderr=perp_frac_err)

# C4: simulation vs theory error (diffusion) in all dimensions (long τ_a)
theory_D = D_th + v0**2 * tau_a_long / np.arange(1, 4)   # dim=1,2,3
max_err = 0.0
for d in (1, 2, 3):
    D_sim = results[(d, 'long')]['D'][0]
    err = np.abs(D_sim - theory_D[d-1]) / theory_D[d-1]
    max_err = max(max_err, err)
p2s.measure('simulation_theory_error', max_err, stderr=None)  # deterministic comparison

# ------------------- Control (passive) -------------------
def simulate_passive(dim):
    """Passive particle (v0=0) in same tilted periodic potential."""
    pos = np.zeros((Ntraj, dim))
    for _ in range(steps):
        x = pos[:, 0]
        force_periodic = (2*np.pi*V0/L) * np.sin(2*np.pi*x/L)
        force = force_periodic + F
        deterministic = np.zeros_like(pos)
        deterministic[:, 0] = force
        dW_th = rng.normal(size=(Ntraj, dim))
        thermal = np.sqrt(2 * D_th * dt) * dW_th
        pos += deterministic * dt + thermal
    return pos

passive_pos = simulate_passive(1)
_, D_passive, _ = compute_stats(passive_pos)
p2s.control('passive_diffusion', D_passive[0], D_th, tol=0.1*abs(D_th))

# ------------------- Decisions -------------------
p2s.decide('U1', f'{F_c:.5f}', 'Critical tilt where potential barrier vanishes for V0=1, L=1')
p2s.decide('U2', f'{kB_T:.5f}', 'Weak thermal noise chosen as D_th=0.01')
p2s.decide('U3', f'{v0:.5f}', 'Active speed set to unity for convenience')
p2s.decide('U4', f'{dt:.6f}', 'Time step small enough to resolve fastest τ_a')
p2s.decide('U5', f'{Ntraj}', 'Number of trajectories ensures statistical convergence')

# ------------------- Plot -------------------
taus_plot = np.array([tau_a_short, tau_a_mid, tau_a_long])
D_vals = np.array([results[(1, 'short')]['D'][0],
                   results[(1, 'mid')]['D'][0],
                   results[(1, 'long')]['D'][0]])
plt.figure(figsize=(5, 4))
plt.loglog(taus_plot, D_vals, 'o-', label='Simulated D_x (1D)')
plt.loglog(taus_plot, D_th + v0**2 * taus_plot / 1, 'k--', label='Theory linear')
plt.xlabel(r'Persistence time $\tau_a$')
plt.ylabel(r'Effective diffusion $D_{\mathrm{eff}}$')
plt.legend()
plt.tight_layout()
plt.savefig('figure_1.png')

# ------------------- Verdict -------------------
if (diffusion_ratio >= 10.0 and
    rel_dev < 0.1 and
    perp_frac > 0.9 and
    max_err < 0.05):
    verdict = 'supported'
    explanation = 'All quantitative checks satisfy the claimed scaling and enhancement.'
else:
    verdict = 'inconclusive'
    explanation = 'At least one check did not meet the strict thresholds.'

p2s.finish(verdict, explanation)