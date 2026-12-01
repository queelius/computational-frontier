#!/usr/bin/env python3
"""Small-case memoized component-splitting Node-Kayles solver for P_3 x P_n (A316632)."""

from __future__ import annotations


def grid_neighbors(n: int) -> list[int]:
    """Closed neighborhood bitmasks for the 3 x n grid (vertex id = 3*c + r)."""
    nb = [0] * (3 * n)
    for c in range(n):
        for r in range(3):
            v = 3 * c + r
            mask = 1 << v
            for dc, dr in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nc, nr = c + dc, r + dr
                if 0 <= nc < n and 0 <= nr < 3:
                    mask |= 1 << (3 * nc + nr)
            nb[v] = mask
    return nb


def grundy_3xn(n: int) -> int:
    nb = grid_neighbors(n)
    adj = [nb[v] ^ (1 << v) for v in range(3 * n)]
    memo: dict[int, int] = {0: 0}

    def split_components(mask: int) -> list[int]:
        comps: list[int] = []
        rem = mask
        while rem:
            lsb = rem & -rem
            comp = lsb
            frontier = lsb
            while frontier:
                v = (frontier & -frontier).bit_length() - 1
                frontier ^= 1 << v
                nxt = adj[v] & rem & ~comp
                comp |= nxt
                frontier |= nxt
            comps.append(comp)
            rem ^= comp
        return comps

    def normalize(comp: int) -> int:
        # Shift leftmost occupied column to column 0
        min_col = ((comp & -comp).bit_length() - 1) // 3
        return comp >> (3 * min_col)

    def solve(mask: int) -> int:
        if mask in memo:
            return memo[mask]
        comps = split_components(mask)
        if len(comps) > 1:
            xor_val = 0
            for comp in comps:
                xor_val ^= solve(normalize(comp))
            memo[mask] = xor_val
            return xor_val
        norm = normalize(mask)
        if norm in memo:
            return memo[norm]
        reachable: set[int] = set()
        m = norm
        while m:
            v = (m & -m).bit_length() - 1
            m ^= 1 << v
            reachable.add(solve(norm & ~nb[v]))
        g = 0
        while g in reachable:
            g += 1
        memo[norm] = g
        return g

    return solve((1 << (3 * n)) - 1)


if __name__ == "__main__":
    expected = [2, 1, 1, 0, 3, 3, 2, 2, 2]
    for idx, exp in enumerate(expected, start=1):
        val = grundy_3xn(idx)
        assert val == exp, f"Mismatch at n={idx}: got {val}, expected {exp}"
        print(f"n={idx:2d}: g(P_3 x P_{idx}) = {val}")
    print("Published frontier reaches n=17 (a(17)=2). Open target: a(18) and periodicity.")
