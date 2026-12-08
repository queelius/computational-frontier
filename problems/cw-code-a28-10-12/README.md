# Binary Constant-Weight Code Lower Bound $A(28, 10, 12)$

## Problem Statement

Let $A(n, d, w)$ denote the maximum cardinality of a binary code of length $n$, constant Hamming weight $w$, and minimum pairwise Hamming distance at least $d$.

In October 2026, Christopher Dzoba ([`arXiv:2610.24025`](https://arxiv.org/abs/2610.24025)) raised eight cells of Brouwer's $A(n, 6, w)$ table via maximum-weight independent set search on prescribed-automorphism orbit conflict graphs. Meanwhile, several nearby $d = 10$ cells in Brouwer's table exhibit striking cliffs—most notably:

- **$A(28, 10, 12)$:** currently bounded by $390 \le A(28, 10, 12) \le 1977$ (sitting next to $A(28, 10, 13) \ge 756$ and $A(28, 10, 14) \ge 828$).
- **Open target:** Exhibit an explicit set of $M \ge 391$ distinct 28-bit vectors of exact Hamming weight 12 with pairwise Hamming distance at least 10 passing `verify.py --require-improvement`.

## Verification Contract (`executable-verifier`, `tier1-machine`)

- **Verifier:** [`verify.py`](verify.py) checks exact length $n = 28$, exact Hamming weight $w = 12$, uniqueness, and exhaustive all-pairs Hamming distance $\ge 10$.
- **Metric:** `code_size`, direction `maximize`, baseline `390`, target `391`.

## Quickstart

```bash
python3 problems/cw-code-a28-10-12/verify.py --self-test
```

## References

- C. Dzoba (2026), *New lower bounds for binary constant-weight codes from prescribed-automorphism search, and two quantum codes meeting their upper bounds*, [`arXiv:2610.24025`](https://arxiv.org/abs/2610.24025).
- A. E. Brouwer, *Bounds for binary constant weight codes* (`Andw.html`), [win.tue.nl/~aeb/codes/Andw.html](https://www.win.tue.nl/~aeb/codes/Andw.html).
