# Maximum 3-Colorable Sum-Free Subset of `ℤ/nℤ` (`A396816`)

## Mathematical Statement

A subset `S ⊆ ℤ/nℤ` is **sum-free** if there are no elements `a, b, c ∈ S` (not necessarily
distinct) such that `a + b ≡ c (mod n)`. Notice that `0` can never belong to a sum-free set
since `0 + 0 ≡ 0`.

Let `a(n)` (OEIS [A396816](https://oeis.org/A396816)) denote the maximum size of a subset
`A ⊆ ℤ/nℤ` that can be partitioned into **3** sum-free sets `S₁ ∪ S₂ ∪ S₃ = A`.

## Known Frontier

Exact values for `n = 2..40` were computed by Alexander R. Towell and triple-verified using
Glucose4, CaDiCaL, and OR-Tools CP-SAT:

```text
n =  2..14:  1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13
n = 15..27: 13, 14, 14, 16, 16, 18, 18, 20, 20, 22, 22, 24, 24
n = 28..40: 26, 26, 27, 26, 28, 30, 29, 30, 33, 32, 33, 36, 36
```

### Structural Contrasts with `k = 2` ([A396815](https://oeis.org/A396815))

- **Upper bound:** `a(n) ≤ n - 1` (since `0 ∉ A`); equality holds for `n = 2..14`, first failing at `a(15) = 13`.
- **Divisor lift bound:** `a(n) ≥ (n / d) · a(d)` for every divisor `d ∣ n` (preimages of sum-free
  sets under `ℤ/nℤ → ℤ/dℤ` remain sum-free). For every `n ≤ 40` having a divisor `d ∈ [7, 14]`,
  this lift bound is attained.
- **Non-monotonicity:** `a(31) = 26 < a(30) = 27`, and `a(37) = 32 < a(36) = 33`.
- **Failure of order-invariance:** Unlike `k = 2` (which is order-invariant across all abelian
  groups of order `≤ 48`), for `k = 3` we already have `S(ℤ/9ℤ, 3) = 8 ≠ S(ℤ/3ℤ × ℤ/3ℤ, 3) = 7`.
- **No odd-bisection shortcut:** For `k = 2`, Zabolotskii's identity gives `A396815(n) = 2 · A211316(n)`
  for odd `n`; no analogous `3 · A211316(n)` identity holds for `k = 3`.

## Concrete Targets

1. **Next exact frontier term `a(41)`:** `41` is prime (no nontrivial divisor lift!). Exhibit an
   explicit optimal 3-color sum-free subset of `ℤ/41ℤ` AND a verified upper bound (LRAT/DRAT proof
   or formal Lean 4 refutation).
2. **General theory:** Prove a tight asymptotic density `lim sup a(p) / p` over primes `p`, or
   prove the divisor-lift lemma cleanly in Lean 4 as a warm-up helper.

## Quick Exploration

```bash
python3 problems/sumfree-partition-zmod-3/explore.py
```

## References

- OEIS [A396816](https://oeis.org/A396816) — Maximum size of a subset of `ℤ/nℤ` partitionable into three sum-free sets.
- OEIS [A396815](https://oeis.org/A396815) — Two sum-free sets companion sequence.
- [queelius/oeis `sequences/S-Zn-3`](https://github.com/queelius/oeis/tree/main/sequences/S-Zn-3).
