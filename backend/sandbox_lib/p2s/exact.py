"""High-precision reference values via mpmath. Results are mpmath mpf numbers;
``float()`` them (p2s.measure does this for you)."""

from __future__ import annotations

from collections.abc import Callable

import mpmath

_CONSTANTS = {
    "pi": lambda: mpmath.pi,
    "e": lambda: mpmath.e,
    "euler_gamma": lambda: mpmath.euler,
    "golden_ratio": lambda: mpmath.phi,
    "sqrt2": lambda: mpmath.sqrt(2),
    "ln2": lambda: mpmath.log(2),
    "zeta3": lambda: mpmath.zeta(3),
}


def value(name: str, digits: int = 30):
    """A named constant to ``digits`` decimal digits. Names: pi, e, euler_gamma,
    golden_ratio, sqrt2, ln2, zeta3."""
    if name not in _CONSTANTS:
        raise KeyError(f"unknown constant {name!r}; choose from {sorted(_CONSTANTS)}")
    with mpmath.workdps(digits):
        return +_CONSTANTS[name]()


def integrate(f: Callable, a, b, digits: int = 30):
    """Definite integral of f over [a, b] with mpmath.quad. f must use mpmath functions."""
    with mpmath.workdps(digits):
        return +mpmath.quad(f, [a, b])


def nsum(f: Callable, lo=1, hi=mpmath.inf, digits: int = 30):
    """Sum of f(n) for n from lo to hi (hi may be mpmath.inf)."""
    with mpmath.workdps(digits):
        return +mpmath.nsum(f, [lo, hi])
