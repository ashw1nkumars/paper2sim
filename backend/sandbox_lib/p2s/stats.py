"""Small statistics helpers that return an estimate together with its standard error."""

from __future__ import annotations

import numpy as np


def mc_mean(samples) -> tuple[float, float]:
    """Mean of i.i.d. samples and its standard error (sample std / sqrt(n))."""
    x = np.asarray(samples, dtype=float).ravel()
    if x.size < 2:
        raise ValueError("mc_mean needs at least 2 samples")
    return float(x.mean()), float(x.std(ddof=1) / np.sqrt(x.size))


def fit_power_law(x, y, n_boot: int = 200, seed: int = 0) -> tuple[float, float]:
    """Fit y ~ c * x**k by least squares on log-log axes. Returns (k, stderr).

    The stderr is the standard deviation of the slope over ``n_boot`` bootstrap
    resamples of the (x, y) points, so it reflects scatter around the line."""
    with np.errstate(invalid="ignore", divide="ignore"):
        lx = np.log(np.asarray(x, dtype=float).ravel())
        ly = np.log(np.asarray(y, dtype=float).ravel())
    if lx.size != ly.size or lx.size < 3:
        raise ValueError("fit_power_law needs at least 3 matching points")
    if not (np.isfinite(lx).all() and np.isfinite(ly).all()):
        raise ValueError("fit_power_law needs positive, finite x and y")

    def slope(a, b) -> float:
        return float(np.polyfit(a, b, 1)[0])

    k = slope(lx, ly)
    rng = np.random.default_rng(seed)
    n = lx.size
    boots = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if np.unique(lx[idx]).size < 2:
            continue
        boots.append(slope(lx[idx], ly[idx]))
    se = float(np.std(boots, ddof=1)) if len(boots) > 1 else float("nan")
    return k, se
