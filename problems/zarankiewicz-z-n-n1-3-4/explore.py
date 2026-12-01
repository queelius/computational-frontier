#!/usr/bin/env python3
"""Small-case verifier and KST upper-bound calculator for z(n, n+1; 3, 4)."""

from __future__ import annotations

from itertools import combinations
from math import comb


def has_k34(rows: list[int]) -> bool:
    """Each row is a bitmask of columns. True iff 3 rows share >= 4 columns."""
    for a, b, c in combinations(rows, 3):
        if (a & b & c).bit_count() >= 4:
            return True
    return False


def kst_upper_bound(m: int, n: int, s: int = 3, t: int = 4) -> int:
    """Convexity/double-counting upper bound on z(m, n; s, t):
    sum_i C(d_i, t) <= (s - 1) * C(n, t) via Jensen on integer degree sequences."""
    rhs = (s - 1) * comb(n, t)
    for k in range(m * n, -1, -1):
        q, r = divmod(k, m)
        lhs = r * comb(q + 1, t) + (m - r) * comb(q, t)
        if lhs <= rhs:
            return k
    return 0


def verify_matrix(mat: list[list[int]]) -> tuple[bool, int]:
    masks = [sum(bit << j for j, bit in enumerate(row)) for row in mat]
    ones = sum(sum(row) for row in mat)
    return (not has_k34(masks)), ones


if __name__ == "__main__":
    known_z = {3: 11, 4: 17, 5: 25, 6: 32, 7: 40, 8: 50, 9: 60, 10: 72, 11: 84}
    print(f"{'n':>3} | {'dim':>7} | {'known z':>7} | {'KST ub':>6}")
    print("-" * 34)
    for n in range(3, 13):
        ub = kst_upper_bound(n, n + 1, 3, 4)
        kz = str(known_z[n]) if n in known_z else "OPEN"
        print(f"{n:3d} | {n:2d}x{n+1:<3d} | {kz:>7} | {ub:6d}")

    # Verify a trivial optimal 3x4 witness (11 ones)
    w34 = [[1, 1, 1, 1], [1, 1, 1, 1], [1, 1, 1, 0]]
    ok, ones = verify_matrix(w34)
    assert ok and ones == 11
    print("\nVerified 3x4 witness: 11 ones, K_{3,4}-free.")
