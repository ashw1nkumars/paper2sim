"""Generate the placeholder figures used by the Playwright fixtures.

Run from frontend/e2e:  python3 make_figures.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

# Keep the placeholder plots on the cool side of the palette: no orange.
plt.rcParams["axes.prop_cycle"] = plt.cycler(color=["#1f5f99", "#7a3fb0", "#0e8f8f", "#6b7280"])

OUT = Path(__file__).parent / "figures"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(7)


def save(name: str) -> None:
    plt.tight_layout()
    plt.savefig(OUT / name, dpi=110)
    plt.close()


# Job 1: attention logit variance with and without 1/sqrt(d_k) scaling.
dks = np.array([8, 16, 32, 64, 128, 256, 512])
raw = np.array([np.std((rng.standard_normal((4000, d)) * rng.standard_normal((4000, d))).sum(1)) for d in dks])
plt.figure(figsize=(8, 5))
plt.loglog(dks, raw, "o-", label="unscaled q.k std")
plt.loglog(dks, raw / np.sqrt(dks), "s-", label="scaled by 1/sqrt(d_k)")
plt.loglog(dks, np.sqrt(dks), "--", color="gray", label="sqrt(d_k)")
plt.xlabel("d_k")
plt.ylabel("std of attention logits")
plt.title("Logit spread grows as sqrt(d_k) until scaled")
plt.legend()
plt.grid(alpha=0.3)
save("attn_variance.png")

plt.figure(figsize=(8, 5))
for d, c in [(16, "#1f5f99"), (128, "#7a3fb0"), (512, "#0e8f8f")]:
    mx = []
    for _ in range(600):
        q = rng.standard_normal(d)
        k = rng.standard_normal((32, d))
        z = (k * q).sum(1)
        e = np.exp(z - z.max())
        mx.append((e / e.sum()).max())
    plt.hist(mx, bins=30, alpha=0.6, color=c, label=f"d_k={d} (unscaled)")
plt.xlabel("max softmax weight")
plt.ylabel("count")
plt.title("Unscaled softmax saturates as d_k grows")
plt.legend()
save("attn_saturation.png")

# Job 2: sum of reciprocals of primes diverges like log log N.
N = 2_000_000
sieve = np.ones(N + 1, bool)
sieve[:2] = False
for i in range(2, int(N**0.5) + 1):
    if sieve[i]:
        sieve[i * i :: i] = False
p = np.nonzero(sieve)[0]
s = np.cumsum(1.0 / p)
plt.figure(figsize=(8, 5))
plt.semilogx(p, s, label="sum 1/p")
plt.semilogx(p, np.log(np.log(p)) + 0.2615, "--", label="log log N + M")
plt.axhline(3.0, color="gray", lw=1, label="claimed bound 3.0")
plt.xlabel("N")
plt.ylabel("partial sum")
plt.title("Prime reciprocal sum keeps growing")
plt.legend()
plt.grid(alpha=0.3)
save("prime_reciprocals.png")
print("wrote", sorted(p.name for p in OUT.iterdir()))
