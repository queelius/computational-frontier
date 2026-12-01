# Sprague–Grundy Values of Node-Kayles on the `3 × n` Grid (`A316632`)

## Mathematical Statement

**Node-Kayles** is a normal-play impartial game played on a simple graph `G = (V, E)`:
- On a player's turn, they pick any remaining vertex `v ∈ V` and delete `v` together with its
  entire closed neighborhood `N[v] = {v} ∪ {u ∈ V : uv ∈ E}`.
- The first player unable to move (empty graph) loses.

By the Sprague–Grundy theorem, every finite graph `G` has a nim-value (Grundy number)
`g(G) = mex { g(G - N[v]) : v ∈ V(G) }`, and disjoint unions satisfy `g(G₁ ⊔ G₂) = g(G₁) ⊕ g(G₂)`.

OEIS [A316632](https://oeis.org/A316632) is `a(n) = g(P_3 □ P_n)`, the Sprague–Grundy value of
the `3 × n` rectangular grid graph.

## Known Frontier

```text
n    :  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15 16 17 18
a(n) :  2  1  1  0  3  3  2  2  2  3  3  5  2  4  1  3  2  ?
```

- `a(17) = 2` (51 vertices) was computed and published on OEIS (revision 57, July 2026) by
  Alexander R. Towell using an independent memoized component-splitting Node-Kayles solver.
- **Open frontier:** `a(18)` (54 vertices) and the structural question of whether `g(P_3 □ P_n)`
  is eventually periodic (as happens for `P_1 □ P_n` = Kayles and `P_2 □ P_n`).

## Concrete Targets

1. **Next exact term `a(18)`:** Compute `g(P_3 □ P_18)` with two independent canonical-component
   implementations (or a formal Lean 4 certificate of the nim-value tree).
2. **Warm-up in Lean 4:** Formally prove `g(P_3 □ P_1) = 2` and `g(P_3 □ P_4) = 0` (explicit
   winning second-player strategy for the `3 × 4` grid!).
3. **Theory:** Prove or refute eventual periodicity of `g(P_3 □ P_n)`.

## Quick Exploration

```bash
python3 problems/node-kayles-3xn-grid/explore.py
```

## References

- OEIS [A316632](https://oeis.org/A316632) — Sprague–Grundy value for Node-Kayles on the `3 × n` grid graph.
- [queelius/oeis `sequences/A316632`](https://github.com/queelius/oeis/tree/main/sequences/A316632).
