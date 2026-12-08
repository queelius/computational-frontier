#!/usr/bin/env python3
"""Frozen deterministic baseline predictor for CDC NHSN USA weekly flu admissions.

Model: persistence random walk on log-admissions with horizon-scaled Gaussian diffusion
integrated over the declared count bins. Pure Python standard library, deterministic,
and strictly causal (uses only `history` rows passed as-of the forecast origin).
"""

from __future__ import annotations

import math
from typing import Any


def _normal_cdf(x: float, mu: float, sigma: float) -> float:
    return 0.5 * (1.0 + math.erf((x - mu) / (sigma * math.sqrt(2.0))))


def predict(
    history: list[dict[str, Any]],
    horizons: list[int],
    bin_edges: list[float | None],
) -> dict[int, list[float]]:
    """Return a discrete probability distribution over bins for each requested horizon."""
    last_val = max(1.0, float(history[-1]["flu_admissions"]))
    mu = math.log(last_val)
    n_bins = len(bin_edges) - 1
    out: dict[int, list[float]] = {}

    for h in horizons:
        sigma = 0.35 * math.sqrt(float(h))
        probs: list[float] = []
        for idx in range(n_bins):
            lo, hi = bin_edges[idx], bin_edges[idx + 1]
            cdf_lo = 0.0 if lo is None or lo <= 0 else _normal_cdf(math.log(float(lo)), mu, sigma)
            cdf_hi = 1.0 if hi is None else _normal_cdf(math.log(float(hi)), mu, sigma)
            probs.append(max(0.0, cdf_hi - cdf_lo))
        total = sum(probs)
        if total <= 0.0:
            probs = [1.0 / n_bins] * n_bins
        else:
            probs = [p / total for p in probs]
        out[int(h)] = probs
    return out
