#!/usr/bin/env python3
"""Small-case explorer and placement verifier for A352241 (black-square queens)."""

from __future__ import annotations


def is_valid_black_queens(n: int, queens: list[tuple[int, int]]) -> bool:
    rows, cols, d1, d2 = set(), set(), set(), set()
    for r, c in queens:
        if not (0 <= r < n and 0 <= c < n):
            return False
        if (r + c) % 2 != 0:
            return False
        if r in rows or c in cols or (r - c) in d1 or (r + c) in d2:
            return False
        rows.add(r)
        cols.add(c)
        d1.add(r - c)
        d2.add(r + c)
    return True


def exact_small(n: int) -> tuple[int, list[tuple[int, int]]]:
    """Exact backtracking search for small n <= 9."""
    best: list[tuple[int, int]] = []
    used_c: set[int] = set()
    used_d1: set[int] = set()
    used_d2: set[int] = set()
    cur: list[tuple[int, int]] = []

    def dfs(r: int) -> None:
        nonlocal best
        if len(cur) + (n - r) <= len(best):
            return
        if r == n:
            if len(cur) > len(best):
                best = list(cur)
            return
        for c in range(r % 2, n, 2):
            if c not in used_c and (r - c) not in used_d1 and (r + c) not in used_d2:
                used_c.add(c)
                used_d1.add(r - c)
                used_d2.add(r + c)
                cur.append((r, c))
                dfs(r + 1)
                cur.pop()
                used_c.remove(c)
                used_d1.remove(r - c)
                used_d2.remove(r + c)
        dfs(r + 1)

    dfs(0)
    return len(best), best


if __name__ == "__main__":
    expected = {1: 1, 2: 1, 3: 1, 4: 2, 5: 3, 6: 4, 7: 5, 8: 5, 9: 6, 10: 7}
    for n, exp in expected.items():
        val, witness = exact_small(n)
        assert val == exp and is_valid_black_queens(n, witness)
        print(f"n={n}: a({n}) = {val}  witness={witness}")
    print("Open frontier: a(60)=47, a(61) in {47, 48}, a(62)=48, a(63)=49.")
