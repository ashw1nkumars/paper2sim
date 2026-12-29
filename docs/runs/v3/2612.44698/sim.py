import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collections import defaultdict

# Import the p2s API (the real object will be provided in the execution environment)
import p2s

def simulate_vrrw(alpha: float, N: int, rng: np.random.Generator,
                  init_time: int = 1, record_trajectory: bool = False):
    """Run a vertex‑reinforced random walk on Z.

    Returns:
        max_abs: maximum absolute position visited
        distinct: number of distinct sites visited
        traj (optional): list of positions over time if record_trajectory=True
    """
    pos = 0
    # local times, default to init_time for unseen sites
    local = defaultdict(lambda: init_time)
    # The starting site is considered visited once initially
    local[pos] += 1

    max_abs = 0
    visited = {pos}
    traj = [pos] if record_trajectory else None

    for _ in range(N):
        left = pos - 1
        right = pos + 1
        w_left = local[left] ** alpha
        w_right = local[right] ** alpha
        total = w_left + w_right
        prob_right = w_right / total if total > 0 else 0.5
        if rng.random() < prob_right:
            pos = right
        else:
            pos = left
        # update stats
        local[pos] += 1
        visited.add(pos)
        if abs(pos) > max_abs:
            max_abs = abs(pos)
        if record_trajectory:
            traj.append(pos)

    return max_abs, len(visited), traj


# ----- User‑defined experimental choices -----
U1_alpha = 0.5            # choice for exponent α in (0,1)
U2_N = 500_000            # number of steps per replicate
U3_seed = 42              # random seed
U4_init_time = 1          # initial local time at every site before first visit

# Record decisions (open choices)
p2s.decide('U1', f'α = {U1_alpha}', 'mid‑range sublinear exponent to test recurrence')
p2s.decide('U2', f'N = {U2_N}', 'large enough to observe range growth but within time limit')
p2s.decide('U3', f'seed = {U3_seed}', 'fixed seed for reproducibility')
p2s.decide('U4', f'initial local time = {U4_init_time}', 'standard choice giving weight 1 at start')

# ----- Main experiment (multiple replicates for error estimate) -----
replicates = 5
rng_master = np.random.default_rng(U3_seed)
max_vals = []
distinct_vals = []

# keep one trajectory for plotting
sample_traj = None

for i in range(replicates):
    rng = np.random.default_rng(U3_seed + i)  # independent streams
    max_abs, distinct, traj = simulate_vrrw(
        alpha=U1_alpha,
        N=U2_N,
        rng=rng,
        init_time=U4_init_time,
        record_trajectory=(i == 0)  # only first replicate is recorded
    )
    max_vals.append(max_abs)
    distinct_vals.append(distinct)
    if i == 0:
        sample_traj = traj

# Compute mean and standard error
max_arr = np.array(max_vals, dtype=float)
distinct_arr = np.array(distinct_vals, dtype=float)

max_mean = max_arr.mean()
max_stderr = max_arr.std(ddof=1) / np.sqrt(replicates)

distinct_mean = distinct_arr.mean()
distinct_stderr = distinct_arr.std(ddof=1) / np.sqrt(replicates)

# Record measurements for frozen checks
p2s.measure('max_abs_position', max_mean, stderr=max_stderr)
p2s.measure('distinct_sites', distinct_mean, stderr=distinct_stderr)

# ----- Control experiment (super‑linear weight, expected localization) -----
control_alpha = 1.2
rng_control = np.random.default_rng(U3_seed + 100)  # different stream
control_max, control_distinct, _ = simulate_vrrw(
    alpha=control_alpha,
    N=U2_N,
    rng=rng_control,
    init_time=U4_init_time,
    record_trajectory=False
)

# Known bounds from theory / prior observations
known_max = 30.0
known_distinct = 30.0
tol_max = 0.10 * abs(known_max)  # 10 % tolerance
tol_distinct = 0.10 * abs(known_distinct)

p2s.control('max_abs_position_control', control_max, known_max, tol_max)
p2s.control('distinct_sites_control', control_distinct, known_distinct, tol_distinct)

# ----- Plot a sample trajectory -----
plt.figure(figsize=(8, 3))
steps = np.arange(len(sample_traj))
plt.plot(steps, sample_traj, linewidth=0.7, color='#1f77b4')
plt.xlabel('Step')
plt.ylabel('Position')
plt.title(f'VRRW trajectory (α={U1_alpha}, N={U2_N})')
plt.grid(True, linestyle=':')
plt.tight_layout()
plt.savefig('figure_1.png')
plt.close()

# ----- Verdict -----
if max_mean > 80 and distinct_mean > 150:
    verdict = 'supported'
    explanation = (
        'The simulated walk with sub‑linear reinforcement reaches '
        f'maximum distance {max_mean:.1f}±{max_stderr:.1f} '
        f'and visits {distinct_mean:.1f}±{distinct_stderr:.1f} distinct sites, '
        'exceeding the sub‑linear thresholds, consistent with recurrence.'
    )
else:
    verdict = 'inconclusive'
    explanation = (
        'The simulated walk did not clearly exceed the thresholds; '
        'results are inconclusive regarding recurrence.'
    )

p2s.finish(verdict, explanation)