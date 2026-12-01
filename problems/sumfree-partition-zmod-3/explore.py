#!/usr/bin/env python3
"""Small-case exact solver and witness verifier for OEIS A396816."""

from __future__ import annotations


def is_valid_coloring(n: int, coloring: list[int | None]) -> bool:
    if len(coloring) != n:
        return False
    classes: dict[int, set[int]] = {0: set(), 1: set(), 2: set()}
    for x, col in enumerate(coloring):
        if col is None:
            continue
        if col not in classes:
            return False
        classes[col].add(x)
    for S in classes.values():
        for a in S:
            for b in S:
                if (a + b) % n in S:
                    return False
    return True


def exact_small(n: int) -> tuple[int, list[int | None]]:
    """Exact branch-and-bound for small n <= 16."""
    best_cnt = 0
    best_col: list[int | None] = [None] * n
    cur: list[int | None] = [None] * n
    classes: list[set[int]] = [set(), set(), set()]

    def can_add(col: int, x: int) -> bool:
        S = classes[col]
        if (x + x) % n == x:
            return False
        for a in S:
            if (a + x) % n in S or (a + x) % n == x or (x + x) % n == a:
                return False
            for b in S:
                if (a + b) % n == x:
                    return False
        return True

    def dfs(x: int, cnt: int, used_colors: int) -> None:
        nonlocal best_cnt, best_col
        if cnt + (n - x) <= best_cnt:
            return
        if x == n:
            if cnt > best_cnt:
                best_cnt = cnt
                best_col = list(cur)
            return
        # Symmetry break color labels: only try colors 0..min(2, used_colors)
        for col in range(min(3, used_colors + 1)):
            if can_add(col, x):
                classes[col].add(x)
                cur[x] = col
                dfs(x + 1, cnt + 1, max(used_colors, col + 1))
                cur[x] = None
                classes[col].remove(x)
        dfs(x + 1, cnt, used_colors)

    # 0 can never be colored in a sum-free set
    dfs(1, 0, 0)
    return best_cnt, best_col


if __name__ == "__main__":
    expected = {2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 6, 8: 7, 9: 8, 10: 9, 15: 13}
    for n, exp in expected.items():
        if n <= 10:
            val, col = exact_small(n)
            assert val == exp and is_valid_coloring(n, col)
            print(f"n={n:2d}: a({n}) = {val}")
    print("Known published frontier: n=2..40 (a(40)=36). Open target: exact a(41).")
