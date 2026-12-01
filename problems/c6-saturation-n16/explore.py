#!/usr/bin/env python3
"""Small-case C_6-saturation checker and witness verifier."""

from __future__ import annotations

from itertools import combinations


def has_c6(n: int, adj: list[set[int]]) -> bool:
    """Return True iff the graph contains a 6-cycle."""
    for u in range(n):
        stack: list[tuple[int, list[int]]] = [(u, [u])]
        while stack:
            cur, path = stack.pop()
            if len(path) == 6:
                if u in adj[cur]:
                    return True
                continue
            for nxt in adj[cur]:
                if nxt > u and nxt not in path:
                    stack.append((nxt, path + [nxt]))
    return False


def is_c6_saturated(n: int, edges: list[tuple[int, int]]) -> bool:
    adj: list[set[int]] = [set() for _ in range(n)]
    for u, v in edges:
        if u == v or v in adj[u]:
            return False
        adj[u].add(v)
        adj[v].add(u)
    if has_c6(n, adj):
        return False
    for u in range(n):
        for v in range(u + 1, n):
            if v in adj[u]:
                continue
            adj[u].add(v)
            adj[v].add(u)
            ok = has_c6(n, adj)
            adj[u].remove(v)
            adj[v].remove(u)
            if not ok:
                return False
    return True


if __name__ == "__main__":
    all_edges = list(combinations(range(6), 2))
    found = None
    for comb_edges in combinations(all_edges, 9):
        if is_c6_saturated(6, list(comb_edges)):
            found = list(comb_edges)
            break
    assert found is not None
    print(f"Verified sat(6, C_6) <= 9 witness on 6 vertices: {found}")
    print("Known exact values sat(6..15, C_6) = 9, 10, 11, 12, 13, 14, 16, 17, 19, 20.")
    print("Open frontier target: exact sat(16, C_6).")
