#!/usr/bin/env python3
"""Explore the pinned <3,3,3> rank-23 integer baseline and test random matrix products."""

from __future__ import annotations

import json
import random
from pathlib import Path

from verify import BASELINE_PATH, verify_scheme


def matmul_from_scheme(scheme: dict, A: list[int], B: list[int]) -> list[int]:
    out = [0] * 9
    for term in scheme["terms"]:
        u_dot = sum(c * x for c, x in zip(term["u"], A))
        v_dot = sum(c * x for c, x in zip(term["v"], B))
        prod = u_dot * v_dot
        for idx, w in enumerate(term["w"]):
            if w:
                out[idx] += prod * w
    return out


def matmul_naive(A: list[int], B: list[int]) -> list[int]:
    return [
        sum(A[3 * i + k] * B[3 * k + j] for k in range(3))
        for i in range(3)
        for j in range(3)
    ]


def main() -> None:
    scheme = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    ok, errs, summary = verify_scheme(scheme)
    if not ok:
        raise SystemExit(f"Baseline failed verification: {errs}")
    rng = random.Random(2026)
    for _ in range(50):
        A = [rng.randint(-50, 50) for _ in range(9)]
        B = [rng.randint(-50, 50) for _ in range(9)]
        if matmul_from_scheme(scheme, A, B) != matmul_naive(A, B):
            raise SystemExit("Randomized check failed!")
    print("Verified <3,3,3> integer baseline:", json.dumps(summary))
    print("Randomized integer 3x3 checks passed: 50/50")
    print("Open target: find an exact integer decomposition with rank <= 22.")


if __name__ == "__main__":
    main()
