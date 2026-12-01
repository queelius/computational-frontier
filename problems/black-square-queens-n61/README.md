# Black-Square Queens Maximum Placement on the 61×61 Board (`A352241`)

## Mathematical Statement

Color the cells `(r, c) ∈ {0, ..., n - 1}²` of an `n × n` chessboard so that `(r, c)` is a
**black square** when `r + c` is even (matching the convention on odd `n` that maximizes the
number of black squares, `(n² + 1) / 2`). Let `a(n)` (OEIS [A352241](https://oeis.org/A352241))
be the maximum cardinality of a set `Q` of black squares such that no two queens in `Q` share
a row, column, main diagonal (`r - c`), or anti-diagonal (`r + c`).

## Known Frontier

- Exact published DATA on [A352241](https://oeis.org/A352241) covers `n = 1..60`, ending at `a(60) = 47`.
- `a(62) = 48` is known via the even-board equivalence with OEIS [A352426](https://oeis.org/A352426).
- **`a(63) = 49`** was proved by Alexander R. Towell (OEIS revision 103, October 2026) via an
  explicit 49-queen placement and a finite rational line-cover dual certificate summing to
  `19761 / 398 < 50` (public finite proof: [a352241.txt](https://oeis.org/A352241/a352241.txt)).
- **`a(61)` remains the unique open gap below 63**, bounded tightly by:
  $$47 \le a(61) \le 48.$$

## What Has Already Been Tried

- Bounded SAT probes (including compact adder and binary-merge cardinality encodings) timed out
  without finding a 48-queen placement or proving UNSAT.
- Strengthening the standard line-cover LP with all 36,005 valid square/diamond cliques alongside
  the 244 board lines yields a verified fractional upper bound of `48.0691275...` (independently
  certified as `48069211 / 1000000`), just `0.069` above `48` — so standard clique-LP relaxations
  alone do not rule out `48`.

## Concrete Targets

1. **Positive resolution (`a(61) = 48`):** Construct an explicit set of 48 mutually non-attacking
   black-square queens on the `61 × 61` board and prove `target_a61_eq_48` in `Proof.lean`.
2. **Negative resolution (`a(61) = 47`):** Produce a machine-checkable upper-bound proof
   (e.g., stronger cutting-plane/integer duality, DRAT/LRAT certificate replayed in Lean, or
   structural decomposition) proving `target_a61_le_47` in `Proof.lean`.

## Quick Exploration

```bash
python3 problems/black-square-queens-n61/explore.py
```

## References

- OEIS [A352241](https://oeis.org/A352241) — Maximal number of nonattacking black-square queens on an `n × n` chessboard.
- A. R. Towell, Finite proof of `a(63) = 49`, [oeis.org/A352241/a352241.txt](https://oeis.org/A352241/a352241.txt).
- [queelius/oeis `sequences/A352241`](https://github.com/queelius/oeis/tree/main/sequences/A352241).
