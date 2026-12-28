"""p2s: the instrument library generated simulations import.

A script records what it measured; it does not decide the verdict. The backend
reads ``checks.json`` and judges against a spec that was frozen beforehand.

    import p2s
    p2s.measure("error_decay_exponent", k, stderr=se)     # stochastic: give stderr
    p2s.measure("pi_exact_check", 3.14159, exact=True)    # deterministic
    p2s.control("2d_quarter_circle", est, known=0.785, tol=0.02, stderr=s)
    p2s.decide("U1", "N = 100000", "the paper does not state a sample size")
    p2s.deviation("3D estimate instead of 2D", "same estimator idea", comparable=True)
    p2s.finish("supported", "short explanation")
"""

from . import exact
from .recorder import control, decide, deviation, finish, measure
from .stats import fit_power_law, mc_mean

__all__ = [
    "measure",
    "control",
    "decide",
    "deviation",
    "finish",
    "mc_mean",
    "fit_power_law",
    "exact",
]
