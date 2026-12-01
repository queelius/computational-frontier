# Minimum Non-Incidence Rectangle Cover of `PG(2, 4)`

## Mathematical Statement

Let `PG(2, q)` be the Desarguesian projective plane of prime-power order `q`, with
`N = q² + q + 1` points and `N` lines, each line containing `q + 1` points. For `q = 4`,
`PG(2, 4)` has `N = 21` points and `21` lines, realized explicitly by the Singer difference set
$$D = \{0, 1, 4, 14, 16\} \subset \mathbb{Z}/21\mathbb{Z},$$
where point `p ∈ ℤ/21ℤ` lies on line `l ∈ ℤ/21ℤ` iff `(p - l) mod 21 ∈ D`.

A **non-incidence rectangle** (monochromatic `0`-rectangle of the incidence matrix, or biclique
in the non-incidence bipartite graph) is a pair `(A, B)` with `A, B ⊆ Fin 21` such that **no**
point `p ∈ A` lies on **any** line `l ∈ B`.

The **non-incidence rectangle cover number** `c₀(PG(2, 4))` is the minimum number `k` of
non-incidence rectangles `(A₁, B₁), ..., (A_k, B_k)` whose union covers all `21 × 16 = 336`
non-incident point-line pairs `(p, l)`.

## Motivation & Public Attribution

Projective-plane incidence matrices are canonical extremal benchmarks in communication
complexity (nondeterministic 0-cover number vs. fooling sets / rank) and monotone circuit
complexity (where maximal non-incidence rectangles correspond to maximal false inputs of the
incidence function — cf. `PEqualNP.GenericRejection` and `PEqualNP.BicliqueBlockCost` in the
public Apache-2.0 repository [`open-goat/pequalnp-proofs`](https://github.com/open-goat/pequalnp-proofs)).

## Known Bounds & Small Cases

- **Trivial upper bound:** `c₀(PG(2, q)) ≤ q² + q + 1` (take one rectangle `{p} × miss(p)` per
  point `p`), so `c₀(PG(2, 4)) ≤ 21`.
- **Blocking-set / maximal-rectangle structure:** Every maximal non-incidence rectangle `(A, B)`
  pairs a point set `A` with the set `B = miss(A)` of lines avoiding `A`. By Bruen's theorem on
  blocking sets and point-line duality in `PG(2, q)`, large rectangles force tight tradeoffs
  between `|A|` and `|B|`.
- **Small planes (`explore.py`):** Run `explore.py` to inspect all maximal non-incidence
  rectangles of `PG(2, 2)` (Fano plane, `7 × 7`), `PG(2, 3)` (`13 × 13`), and `PG(2, 4)` (`21 × 21`).

## Concrete Targets

1. **Exact `c₀(PG(2, 4))`:** Determine the exact minimum non-incidence rectangle cover number
   of `PG(2, 4)` — exhibit an optimal cover of size `k` AND prove in Lean 4 that no cover of
   size `k - 1` exists.
2. **Warm-up in Lean 4:** Prove exact `c₀(PG(2, 2))` (Fano plane) or prove an explicit
   non-trivial lower bound `c₀(PG(2, 4)) ≥ b` via a fooling set or dual LP weight certificate!

## Quick Exploration

```bash
python3 problems/pg24-nonincidence-rect-cover/explore.py
```

## References & Attribution

- Adapted from public Apache-2.0 complexity benchmarks at [`open-goat/pequalnp-proofs`](https://github.com/open-goat/pequalnp-proofs) ([pequalnp.com](https://pequalnp.com)). See repository [`NOTICE`](../../NOTICE).
- J. Jukna, *Boolean Function Complexity: Advances and Frontiers* (Springer, 2012), Chapter on rectangle covers and projective-plane incidence matrices.
