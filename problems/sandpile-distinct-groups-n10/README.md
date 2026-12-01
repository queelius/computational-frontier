# Number of Distinct Sandpile Groups of Connected 10-Vertex Graphs (`A395521`)

## Mathematical Statement

For a connected simple graph `G` on `n` vertices, let `L(G)` be its combinatorial Laplacian and
`L̃(G)` its `(n - 1) × (n - 1)` **reduced Laplacian** obtained by deleting any one row and
corresponding column. The **sandpile group** (also called the critical group or graph Jacobian)
is the finite abelian cokernel:
$$K(G) \cong \mathbb{Z}^{n-1} / \operatorname{im}(\tilde{L}(G)).$$
By Kirchhoff's Matrix-Tree Theorem, `|K(G)| = det(L̃(G))` equals the number of spanning trees
of `G`. Two sandpile groups are isomorphic iff their reduced Laplacians have the same nontrivial
Smith Normal Form (SNF) invariant factors `(d₁, ..., d_r)` with `1 < d₁ ∣ d₂ ∣ ... ∣ d_r`.

OEIS [A395521](https://oeis.org/A395521) counts `a(n)`, the number of **non-isomorphic**
sandpile groups realized across all connected simple graphs on `n` vertices.

## Known Frontier

```text
n           :  2   3   4    5     6      7       8        9          10
A001349(n)  :  1   2   6   21   112    853   11117   261080    11716571
A395521(n)  :  1   2   5   16    71    461    4855    76953           ?
ratio a/c   :  1   1  .83  .76   .63    .54     .44      .29          ?
```

- `a(9) = 76953` was verified over all `261,080` connected 9-vertex graphs (matched between fresh
  `geng` and McKay inventories, cross-checked with two independent SNF algorithms at distinct
  roots and exact Bareiss determinants) and archived on Zenodo at
  [10.5281/zenodo.23528939](https://doi.org/10.5281/zenodo.23528939) (OEIS revision 15).
- Companion sequence [A401195](https://oeis.org/A401195) (count of connected graphs whose
  sandpile group is cyclic) has been computed through `n = 10` (`8,454,052`), but the exact
  number of distinct isomorphism classes `A395521(10)` across all `11,716,571` connected
  10-vertex graphs remains open.

## Concrete Targets

1. **Exact `A395521(10)`:** Compute the exact count of distinct invariant-factor tuples across
   all `11,716,571` connected unlabeled 10-vertex graphs with two independent SNF implementations
   (guarding carefully against intermediate integer coefficient blowup in pivot swaps!) and
   determinant cross-checks.
2. **Asymptotic / structural bounds:** Prove rigorous upper or lower bounds on `a(n) / A001349(n)`
   (note the steady decay from `0.83` at `n=4` down to `0.295` at `n=9` — does `a(n) / A001349(n) → 0`?).
3. **Warm-up in Lean 4:** Formalize `a(4) = 5` (explicit witnesses realizing `{1, ℤ/3, ℤ/4, ℤ/8, ℤ/4 × ℤ/4}`).

## Quick Exploration

```bash
python3 problems/sandpile-distinct-groups-n10/explore.py
```

## References

- OEIS [A395521](https://oeis.org/A395521) — Number of distinct sandpile groups of connected graphs on `n` vertices.
- A. R. Towell, *Sandpile groups of connected nine-vertex graphs*, Zenodo [10.5281/zenodo.23528939](https://doi.org/10.5281/zenodo.23528939).
- J. Clancy, N. Kaplan, T. Leake, S. Payne, M. M. Wood, *On a Cohen–Lenstra heuristic for Jacobians of random graphs*, J. Algebraic Combinatorics 42 (2015).
