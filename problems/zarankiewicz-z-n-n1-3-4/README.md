# Zarankiewicz Number `z(12, 13; 3, 4)` (`A006622`)

## Mathematical Statement

The **Zarankiewicz number** `z(m, n; s, t)` is the maximum number of `1`s in an `m × n` binary
matrix that contains no `s × t` all-ones submatrix (equivalently, the maximum number of edges
in a bipartite graph `G ⊆ K_{m, n}` containing no ordered `K_{s, t}` with `s` vertices on the
`m`-side and `t` vertices on the `n`-side).

OEIS [A006622](https://oeis.org/A006622) tabulates `a(n) = z(n, n + 1; 3, 4) + 1`, the least
number of `1`s forcing an all-ones `3 × 4` submatrix in an `n × (n + 1)` binary matrix.

## Known Frontier

```text
n         :  3   4   5   6   7   8   9  10  11  12
z(n,n+1)  : 11  17  25  32  40  50  60  72  84   ?
A006622(n): 12  18  26  33  41  51  61  73  85   ?
```

- Extensions `a(9) = 61`, `a(10) = 73`, and `a(11) = 85` (`z = 60, 72, 84`) were established by
  Alexander R. Towell via SAT lower-bound witnesses and double-lex symmetry-broken UNSAT proofs
  independently cross-checked by Kissat and CaDiCaL (archived at
  [Zenodo 10.5281/zenodo.19985042](https://doi.org/10.5281/zenodo.19985042); witness for
  `z(9, 10; 3, 4) = 60` deposited as [House of Graphs 56652](https://houseofgraphs.org/graphs/56652)).
- The next exact value `z(12, 13; 3, 4)` (equivalently `A006622(12)`) is open.

## Why It Is Hard

- Row and column symmetries (`12! × 13! ≈ 3 × 10^{18}`) explode naive SAT search; even with
  double-lex symmetry breaking (lexicographically ordered rows and columns), the cardinality
  threshold at `12 × 13` strains single-core CDCL solvers.
- The Kövári–Sós–Turán (KST) / double-counting inequality gives a clean polynomial upper bound
  (warm-up target in `Statement.lean`), but bridging the gap between KST and exact integrality
  requires structural degree-sequence case splits or certified cube-and-conquer SAT solving.

## Concrete Targets

1. **Exact `z(12, 13; 3, 4)`:** Construct a `K_{3,4}`-free `12 × 13` binary matrix of maximal
   weight `k` AND certify (via DRAT/LRAT + Lean checker or degree-sequence case analysis) that
   no `K_{3,4}`-free `12 × 13` matrix has `k + 1` ones.
2. **Warm-up in Lean 4:** Formalize the exact `z(3, 4; 3, 4) = 11` base case or the general
   double-counting upper bound.

## Quick Exploration

```bash
python3 problems/zarankiewicz-z-n-n1-3-4/explore.py
```

## References

- OEIS [A006622](https://oeis.org/A006622) — `z(n, n + 1; 3, 4) + 1`.
- A. R. Towell, *Three new Zarankiewicz numbers z(m,n;3,4)*, Zenodo [10.5281/zenodo.19985042](https://doi.org/10.5281/zenodo.19985042).
- House of Graphs [56652](https://houseofgraphs.org/graphs/56652).
