#!/usr/bin/env python3
"""Small-case exact sandpile group census for n = 2..5 (OEIS A395521), pure stdlib."""

from __future__ import annotations

from itertools import combinations


def is_connected(n: int, edges: list[tuple[int, int]]) -> bool:
    adj: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    seen = {0}
    stack = [0]
    while stack:
        cur = stack.pop()
        for nxt in adj[cur]:
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return len(seen) == n


def reduced_laplacian(n: int, edges: list[tuple[int, int]]) -> list[list[int]]:
    m = n - 1
    L = [[0] * m for _ in range(m)]
    for u, v in edges:
        if u > 0:
            L[u - 1][u - 1] += 1
        if v > 0:
            L[v - 1][v - 1] += 1
        if u > 0 and v > 0:
            L[u - 1][v - 1] -= 1
            L[v - 1][u - 1] -= 1
    return L


def snf_invariant_factors(mat: list[list[int]]) -> tuple[int, ...]:
    """Exact integer Smith Normal Form returning nontrivial invariant factors (> 1)."""
    A = [row[:] for row in mat]
    m = len(A)
    for k in range(m):
        while True:
            # Find smallest nonzero absolute value in submatrix A[k:, k:]
            piv = None
            for i in range(k, m):
                for j in range(k, m):
                    val = abs(A[i][j])
                    if val > 0 and (piv is None or val < piv[0]):
                        piv = (val, i, j)
            assert piv is not None, "Disconnected graph (singular reduced Laplacian)"
            _, pi, pj = piv
            A[k], A[pi] = A[pi], A[k]
            for r in range(m):
                A[r][k], A[r][pj] = A[r][pj], A[r][k]
            if A[k][k] < 0:
                A[k] = [-x for x in A[k]]

            # Eliminate row k and column k
            changed = False
            for i in range(k + 1, m):
                if A[i][k] != 0:
                    q = A[i][k] // A[k][k]
                    for j in range(k, m):
                        A[i][j] -= q * A[k][j]
                    if A[i][k] != 0:
                        changed = True
            for j in range(k + 1, m):
                if A[k][j] != 0:
                    q = A[k][j] // A[k][k]
                    for i in range(k, m):
                        A[i][j] -= q * A[i][k]
                    if A[k][j] != 0:
                        changed = True
            if changed:
                continue

            # Ensure A[k][k] divides every entry in submatrix A[k+1:, k+1:]
            bad = None
            for i in range(k + 1, m):
                for j in range(k + 1, m):
                    if A[i][j] % A[k][k] != 0:
                        bad = i
                        break
                if bad is not None:
                    break
            if bad is not None:
                for j in range(k, m):
                    A[k][j] += A[bad][j]
                continue
            break
    return tuple(A[i][i] for i in range(m) if A[i][i] > 1)


def distinct_sandpile_groups(n: int) -> set[tuple[int, ...]]:
    all_edges = list(combinations(range(n), 2))
    groups: set[tuple[int, ...]] = set()
    for r in range(n - 1, len(all_edges) + 1):
        for edges in combinations(all_edges, r):
            if is_connected(n, list(edges)):
                groups.add(snf_invariant_factors(reduced_laplacian(n, list(edges))))
    return groups


if __name__ == "__main__":
    expected = {2: 1, 3: 2, 4: 5, 5: 16}
    for n, exp in expected.items():
        sigs = distinct_sandpile_groups(n)
        assert len(sigs) == exp, f"n={n}: got {len(sigs)}, expected {exp}"
        print(f"n={n}: A395521({n}) = {len(sigs)}  (sample={sorted(sigs)[:6]})")
    print("Published frontier: a(2..9) = 1, 2, 5, 16, 71, 461, 4855, 76953. Open target: a(10).")
