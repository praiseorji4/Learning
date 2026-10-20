"""Statistics for binary-outcome robot evaluations.

Conventions: a policy is run for a *fixed* number of trials n (decided before
running), each trial is success (1) or failure (0). Report k/n, the Wilson 95% CI,
and for comparisons the difference in rates with a CI plus an effect size.

Rule of thumb: with n=20 the Wilson CI half-width is ~0.15-0.2, so differences
below ~0.25 between two policies are rarely distinguishable. Plan n accordingly.
"""
from __future__ import annotations

import math
from statistics import NormalDist
from typing import Sequence

import numpy as np
from scipy import stats as _st


def _z(conf: float) -> float:
    return NormalDist().inv_cdf(0.5 + conf / 2)


def wilson_ci(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion k/n."""
    if n <= 0:
        raise ValueError("n must be positive")
    if not 0 <= k <= n:
        raise ValueError(f"k={k} outside [0, n={n}]")
    z = _z(conf)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    lo = 0.0 if k == 0 else max(0.0, centre - half)
    hi = 1.0 if k == n else min(1.0, centre + half)
    return lo, hi


def newcombe_diff_ci(k1: int, n1: int, k2: int, n2: int, conf: float = 0.95) -> tuple[float, float, float]:
    """Newcombe (1998, method 10) hybrid-score CI for p1 - p2. Returns (diff, lo, hi).

    Built from the two Wilson intervals; well behaved at small n and at 0 or n successes.
    """
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson_ci(k1, n1, conf)
    l2, u2 = wilson_ci(k2, n2, conf)
    d = p1 - p2
    lo = d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return d, max(-1.0, lo), min(1.0, hi)


def bootstrap_diff_ci(
    x1: Sequence[int],
    x2: Sequence[int],
    n_boot: int = 10_000,
    conf: float = 0.95,
    seed: int = 0,
    paired: bool = False,
) -> tuple[float, float, float]:
    """Percentile bootstrap CI for mean(x1) - mean(x2). Returns (diff, lo, hi).

    paired=True resamples trial indices jointly (use when trial i of both policies
    shares the same initial condition / object placement).
    """
    a = np.asarray(x1, dtype=float)
    b = np.asarray(x2, dtype=float)
    if a.size == 0 or b.size == 0:
        raise ValueError("empty sample")
    rng = np.random.default_rng(seed)
    if paired:
        if a.size != b.size:
            raise ValueError("paired bootstrap needs equal-length samples")
        idx = rng.integers(0, a.size, size=(n_boot, a.size))
        diffs = a[idx].mean(1) - b[idx].mean(1)
    else:
        diffs = (
            a[rng.integers(0, a.size, size=(n_boot, a.size))].mean(1)
            - b[rng.integers(0, b.size, size=(n_boot, b.size))].mean(1)
        )
    alpha = 1 - conf
    lo, hi = np.quantile(diffs, [alpha / 2, 1 - alpha / 2])
    return float(a.mean() - b.mean()), float(lo), float(hi)


def cohens_h(p1: float, p2: float) -> float:
    """Effect size for two proportions: 2*asin(sqrt p1) - 2*asin(sqrt p2).

    |h| ~ 0.2 small, 0.5 medium, 0.8 large (Cohen 1988).
    """
    return 2 * math.asin(math.sqrt(p1)) - 2 * math.asin(math.sqrt(p2))


def describe_h(h: float) -> str:
    a = abs(h)
    if a < 0.2:
        return "negligible"
    if a < 0.5:
        return "small"
    if a < 0.8:
        return "medium"
    return "large"


def fisher_exact_p(k1: int, n1: int, k2: int, n2: int) -> float:
    """Two-sided Fisher exact test for independent samples."""
    return float(_st.fisher_exact([[k1, n1 - k1], [k2, n2 - k2]]).pvalue)


def mcnemar_exact_p(x1: Sequence[int], x2: Sequence[int]) -> float:
    """Two-sided exact McNemar test for paired binary outcomes (same trial conditions)."""
    a = np.asarray(x1, dtype=int)
    b = np.asarray(x2, dtype=int)
    if a.shape != b.shape:
        raise ValueError("paired samples must have equal length")
    n10 = int(np.sum((a == 1) & (b == 0)))
    n01 = int(np.sum((a == 0) & (b == 1)))
    if n10 + n01 == 0:
        return 1.0
    return float(_st.binomtest(n10, n10 + n01, 0.5).pvalue)
